//! Fixed epoch input and independently owned color outputs for FULL calls.
//!
//! One initialized input is written by the single coordinator and read directly
//! by all three helpers. Matching done epochs retire every input access. Control
//! parks helpers and records cold failure state. The exclusive owner retains
//! Flight, nesting and observations in one cold-start allocation. Successful
//! calls allocate no storage or threads.
//! The 4096-spin/512-sample policies and inherited affinity remain unchanged.
//! Scheduling delays never constitute an engine wall-time abort.

use crate::activity::{self, SideActivity};
use crate::evaluator_worker::ActivityShelter;
use crate::influence::Influence;
use crate::position::{Phase, Position};
use crate::shelter;
use crate::pawn_structure::{self, PawnCacheCore};
use crate::pawn_chain::{self, PawnOutput};
use crate::types::Color;
use std::cell::UnsafeCell;
use std::fmt::Write;
use std::hint::spin_loop;
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicU8, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::thread::{self, JoinHandle};
use std::time::Instant;

const STARTING: u8 = 0;
const IDLE: u8 = 1;
const FAILED: u8 = 4;
const STOPPED: u8 = 5;
const PARKED: u8 = 6;
const COMPLETION_SPINS: usize = 4096;
const SAMPLE_STRIDE: u64 = 512;

#[cfg(test)]
std::thread_local! {
    static FORCED_READINESS: std::cell::Cell<Option<bool>> = const {
        std::cell::Cell::new(None)
    };
    static READINESS_PROBES: std::cell::Cell<usize> = const {
        std::cell::Cell::new(0)
    };
}

#[cfg(test)]
pub(crate) fn readiness_probe_count() -> usize {
    READINESS_PROBES.with(|value| value.get())
}

/// Test coordinator only: pending is conservative; ready still requires real
/// matching done epochs. Neither override acknowledges work or reads outputs.
#[cfg(test)]
pub(crate) fn with_forced_readiness<R>(ready: bool, f: impl FnOnce() -> R) -> R {
    struct Restore(Option<bool>);
    impl Drop for Restore {
        fn drop(&mut self) {
            FORCED_READINESS.with(|value| value.set(self.0));
        }
    }
    let previous = FORCED_READINESS.with(|value| value.replace(Some(ready)));
    let _restore = Restore(previous);
    f()
}

#[derive(Clone, Copy)]
pub(crate) struct DispatchToken {
    generation: u64,
    sampled: bool,
}

/// Concrete initialized storage, never a fabricated or zeroed Position.
struct Packet {
    generation: u64,
    position: Position,
    influence: Influence,
    published: Option<Instant>,
    pawn: PawnRequest,
}

#[derive(Clone, Copy)]
pub(crate) struct PawnRequest {
    pub fresh: bool,
    pub material: i32,
    pub phase: Phase,
    pub structure_weights: [i32; 2],
    pub progress_weights: [i32; 2],
}

#[derive(Clone, Copy, Default)]
struct PawnResult { generation: u64, value: PawnOutput }

#[repr(C, align(64))]
struct PawnRegion { output: UnsafeCell<PawnResult>, done: AtomicU64 }

#[derive(Clone, Copy)]
struct SideOutput {
    generation: u64,
    activity: SideActivity,
    opposite_shelter: i32,
    ready_ns: u64,
    kernel_ns: u64,
    copy_ns: u64,
}

impl SideOutput {
    fn initial() -> Self {
        Self {
            generation: 0, activity: SideActivity::default(), opposite_shelter: 0,
            ready_ns: 0, kernel_ns: 0, copy_ns: 0,
        }
    }
}

// Fixed 64-byte separation hypothesis; no inference from guest cache inventory.
#[repr(C, align(64))]
struct RequestRegion {
    request: AtomicU64,
}

#[repr(C, align(64))]
struct PacketRegion {
    value: UnsafeCell<Packet>,
}

#[repr(C, align(64))]
struct SideRegion {
    output: UnsafeCell<SideOutput>,
    done: AtomicU64,
}

#[repr(C)]
struct Cells {
    input: PacketRegion,
    sides: [SideRegion; 2],
    pawn: PawnRegion,
}

// SAFETY: See ownership-proof.md written before this extension. The sole owner
// writes Packet only in Flight::None. None requires ALL THREE matching done
// Acquires and ended scalar output reads, or all three real parked/exited acks.
// Request Release/Acquire publishes one initialized Packet to three lexical
// readers. Each ends all Packet accesses before its distinct output/done Release.
// Done Acquires both publish outputs and retire input borrows. A later request
// carries the reverse edge before any subsequent output write. Color-pair-only
// readiness grants no packet/output ownership. Discarding waits for all THREE
// real retirements; terminal flags alone retire nobody. No whole Cells/Shared
// mutable reference is formed. The cache is not in these payload cells.
unsafe impl Sync for Cells {}

impl Cells {
    fn output(&self, side: usize) -> &UnsafeCell<SideOutput> {
        if side == 0 { &self.sides[0].output } else { &self.sides[1].output }
    }
}

#[repr(C)]
struct Reader {
    state: AtomicU8,
    failed_generation: AtomicU64,
}

impl Reader {
    fn new() -> Self {
        Self {
            state: AtomicU8::new(STARTING),
            failed_generation: AtomicU64::new(0),
        }
    }
}

#[derive(Clone, Copy)]
struct Metadata {
    generation: u64,
    material: i32,
    mobility_weights: [i32; 2],
    shelter_weights: [i32; 2],
    phase: Phase,
    published: Option<Instant>,
    owner_ready_ns: Option<u64>,
}

#[derive(Clone, Copy, Default)]
enum Flight {
    #[default]
    None,
    Published(Metadata),
    Discarding(Metadata),
}

#[derive(Default)]
struct Control {
    active: bool,
    closing: bool,
    shutdown: bool,
    failures: [Option<String>; 3],
    cache_slot: Option<PawnCacheCore>,
    cache_command: u8,
    cache_sequence: u64,
    cache_ack: u64,
    cache_installed: bool,
    owner_failure: Option<String>,
}

/// Ordinary fields accessed only through the exclusive original worker. Helpers
/// cannot observe or retire a Flight, change nesting, or update observations.
#[derive(Default)]
struct OwnerState {
    generation: u64,
    depth: usize,
    flight: Flight,
    readiness: Readiness,
    // Monotone: once all three real joins finish, saved positive depths are obsolete.
    drained: bool,
    cache_recovered: bool,
}

#[repr(C, align(64))]
struct LifecycleRegion {
    readers: [Reader; 3],
    stop: AtomicBool,
    active_scopes: AtomicUsize,
}

#[repr(C, align(64))]
struct LatchRegion {
    waiting: AtomicBool,
}

#[repr(C, align(64))]
struct WaitRegion {
    wake: Condvar,
    // Exactly one coordinator completion waiter. Never held with Control.
    sleep: Mutex<()>,
    completed: Condvar,
}

#[repr(C, align(64))]
struct ControlRegion {
    value: Mutex<Control>,
}

#[repr(C)]
struct Shared {
    publication: RequestRegion,
    cells: Cells,
    lifecycle: LifecycleRegion,
    latch: LatchRegion,
    waits: WaitRegion,
    owner: ControlRegion,
    #[cfg(test)]
    tests: TestHooks,
}

#[derive(Clone, Copy, Default)]
struct Startup {
    #[cfg(test)]
    fail_spawn: Option<usize>,
    #[cfg(test)]
    fail_entry: Option<usize>,
    #[cfg(test)]
    stop_entry: Option<usize>,
    #[cfg(test)]
    panic_entry: Option<usize>,
    #[cfg(test)]
    stop_after_request: Option<usize>,
    #[cfg(test)]
    fail_activation: Option<usize>,
}

pub(crate) struct CachePeerWorker {
    shared: Arc<Shared>,
    threads: [Option<JoinHandle<()>>; 3],
    owner: Box<OwnerState>,
    close_error_reported: bool,
}

impl CachePeerWorker {
    pub(crate) fn start() -> Result<Self, String> {
        #[cfg(test)]
        if FAIL_NEXT_START.with(|flag| flag.replace(false)) {
            return Self::start_with(Startup { fail_spawn: Some(2), ..Startup::default() });
        }
        Self::start_with(Startup::default())
    }

    fn start_with(startup: Startup) -> Result<Self, String> {
        let position = Position::from_fen(
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        ).map_err(|error| format!("cannot initialize colors input: {error}"))?;
        let influence = Influence::build(&position);
        let shared = Arc::new(Shared {
            publication: RequestRegion { request: AtomicU64::new(0) },
            cells: Cells {
                input: PacketRegion {
                    value: UnsafeCell::new(Packet { generation: 0, position, influence, published: None,
                        pawn: PawnRequest { fresh: false, material: 0, phase: position.phase(), structure_weights: [0; 2], progress_weights: [0; 2] } }),
                },
                sides: [
                    SideRegion { output: UnsafeCell::new(SideOutput::initial()), done: AtomicU64::new(0) },
                    SideRegion { output: UnsafeCell::new(SideOutput::initial()), done: AtomicU64::new(0) },
                ],
                pawn: PawnRegion { output: UnsafeCell::new(PawnResult::default()), done: AtomicU64::new(0) },
            },
            lifecycle: LifecycleRegion {
                readers: [Reader::new(), Reader::new(), Reader::new()],
                stop: AtomicBool::new(false),
                active_scopes: AtomicUsize::new(0),
            },
            latch: LatchRegion { waiting: AtomicBool::new(false) },
            waits: WaitRegion {
                wake: Condvar::new(), sleep: Mutex::new(()), completed: Condvar::new(),
            },
            owner: ControlRegion { value: Mutex::new(Control::default()) },
            #[cfg(test)]
            tests: TestHooks::new(startup),
        });
        #[cfg(not(test))]
        let _ = startup;
        let mut worker = Self {
            shared, threads: [None, None, None], owner: Box::new(OwnerState::default()),
            close_error_reported: false,
        };
        for side in 0..3 {
            #[cfg(test)]
            if startup.fail_spawn == Some(side) {
                worker.failed_spawn(side, "controlled colors spawn failure".into());
                let failure = worker.failure();
                let _ = worker.shutdown();
                return Err(failure);
            }
            let worker_shared = Arc::clone(&worker.shared);
            let handle = thread::Builder::new()
                .name(match side { 0 => "rook2-eval-white", 1 => "rook2-eval-black", _ => "rook2-eval-pawn" }.into())
                .spawn(move || {
                    // The assertion applies only to this concrete loop. Its
                    // Packet reference is confined to compute_input's lexical
                    // block; unwinding drops it before this terminal handler.
                    // Partial output never gets a successful done publication.
                    // The actual mutable core lives OUTSIDE the caught kernel.
                    let mut core: Option<PawnCacheCore> = None;
                    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(
                        || if side == 2 { run_pawn(&worker_shared, &mut core) } else { run_active(&worker_shared, side) },
                    ));
                    let failure = match result {
                        Ok(Ok(())) => None,
                        Ok(Err(error)) => Some(error),
                        Err(_) => Some(format!("{} colors reader panicked", side_name(side))),
                    };
                    if side == 2 {
                        // No reader uses core now. Recovery takes it only after join.
                        if let Some(core) = core { control_lock(&worker_shared).cache_slot = Some(core); }
                    }
                    publish_terminal(&worker_shared, side, failure);
                });
            match handle {
                Ok(handle) => worker.threads[side] = Some(handle),
                Err(error) => {
                    worker.failed_spawn(side, format!("cannot start {} colors reader: {error}", side_name(side)));
                    let failure = worker.failure();
                    let _ = worker.shutdown();
                    return Err(failure);
                }
            }
        }
        let mut control = control_lock(&worker.shared);
        while !all_state(&worker.shared, PARKED) && !terminal(&worker.shared) {
            control = wait_control(&worker.shared, control);
        }
        let parked = all_state(&worker.shared, PARKED) && !terminal(&worker.shared);
        drop(control);
        if parked { Ok(worker) } else {
            let failure = worker.failure();
            let _ = worker.shutdown();
            Err(failure)
        }
    }

    fn failed_spawn(&self, side: usize, failure: String) {
        // Only genuinely unstarted readers may be declared retired here.
        publish_terminal(&self.shared, side, Some(failure));
        for unstarted in side + 1..3 {
            publish_terminal(&self.shared, unstarted, None);
        }
    }

    pub(crate) fn activation_depth(&self) -> usize { self.owner.depth }

    /// The enclosing entry saves depth before opening and always restores this
    /// same original worker, including an error or unwind during partial opening.
    pub(crate) fn activate(&mut self) -> Result<(), String> {
        if self.owner.drained || terminal(&self.shared) { return Err(self.failure()); }
        let depth = self.owner.depth.checked_add(1)
            .ok_or("colors activation depth exhausted")?;
        if self.owner.depth != 0 {
            self.owner.depth = depth;
            return Ok(());
        }
        let mut control = control_lock(&self.shared);
        if control.shutdown || control.closing || terminal(&self.shared) {
            return Err(failure_in(&control));
        }
        self.owner.depth = depth;
        control.active = true;
        self.shared.lifecycle.active_scopes.store(1, Ordering::Release);
        self.shared.waits.wake.notify_all();
        while !all_state(&self.shared, IDLE) && !terminal(&self.shared) {
            control = wait_control(&self.shared, control);
        }
        if terminal(&self.shared) { Err(failure_in(&control)) } else { Ok(()) }
    }

    pub(crate) fn restore_activation(&mut self, saved_depth: usize) -> Result<(), String> {
        // Terminal shutdown supersedes all enclosing saved depths. In particular,
        // inner exhaustion can drain at depth two before either cleanup runs.
        if self.owner.drained {
            self.owner.depth = 0;
            return Ok(());
        }
        if terminal(&self.shared) {
            let failure = self.failure();
            let drain = self.shutdown();
            return Err(drain.err().unwrap_or(failure));
        }
        if saved_depth > self.owner.depth {
            return Err("colors activation restoration exceeds current depth".into());
        }
        if saved_depth == self.owner.depth { return Ok(()); }
        self.owner.depth = saved_depth;
        if saved_depth != 0 { return Ok(()); }
        claim_discard(&mut self.owner);
        let mut control = control_lock(&self.shared);
        control.active = false;
        control.closing = true;
        self.shared.lifecycle.active_scopes.store(0, Ordering::Release);
        // The request publication precedes this cold-mutex release. Readers
        // recheck request/seen under that mutex before acknowledging PARKED.
        // Failure/stop alone never retires a peer's input or output accesses.
        while !quiescent(&self.shared) { control = wait_control(&self.shared, control); }
        if terminal(&self.shared) {
            let failure = failure_in(&control);
            drop(control);
            let drain = self.shutdown();
            return Err(drain.err().unwrap_or(failure));
        }
        retire_flight(&mut self.owner, false);
        control.closing = false;
        self.shared.waits.wake.notify_all();
        Ok(())
    }

    pub(crate) fn dispatch(
        &mut self,
        position: &Position,
        influence: &Influence,
        material: i32,
        mobility_weights: [i32; 2],
        shelter_weights: [i32; 2],
        pawn: PawnRequest,
    ) -> Result<DispatchToken, String> {
        #[cfg(test)]
        test_pause(&self.shared, &self.shared.tests.before_dispatch);
        if self.owner.depth == 0 || self.owner.drained || terminal(&self.shared) {
            return Err(self.failure());
        }
        if !matches!(self.owner.flight, Flight::None) {
            return Err("colors dispatch while a flight is still owned".into());
        }
        let Some(generation) = self.owner.generation.checked_add(1) else {
            let error = "colors epoch exhausted".to_string();
            {
                let mut control = control_lock(&self.shared);
                control.owner_failure = Some(error.clone());
                self.shared.lifecycle.stop.store(true, Ordering::Release);
                control.closing = true;
                self.shared.waits.wake.notify_all();
            }
            signal_completion(&self.shared);
            // Exhaustion is terminal, never a reset or fabricated completion.
            let _ = self.shutdown();
            return Err(error);
        };
        let sampled = generation % SAMPLE_STRIDE == 0;
        let phase = position.phase();
        // SAFETY: The enclosing operation retains this exclusive original owner.
        // Local Flight::None proves both old input readers and output reads ended.
        unsafe {
            self.shared.cells.input.value.get().write(Packet {
                generation, position: *position, influence: *influence, published: None, pawn,
            });
        }
        #[cfg(test)]
        if self.shared.tests.fail_before_publish.swap(false, Ordering::SeqCst) {
            // The initialized input is private and no new request was released.
            // Flight stays None and the epoch/statistics do not advance.
            return Err("controlled colors failure before publication".into());
        }
        self.owner.readiness.dispatches += 1;
        if sampled { self.owner.readiness.sampled_dispatches += 1; }
        let published = if sampled { Some(Instant::now()) } else { None };
        // SAFETY: Still unpublished and exclusively coordinator-owned. Timing
        // is installed immediately before publication, after the packet copy.
        unsafe {
            std::ptr::addr_of_mut!((*self.shared.cells.input.value.get()).published).write(published);
        }
        self.owner.flight = Flight::Published(Metadata {
            generation, material, mobility_weights, shelter_weights, phase,
            published, owner_ready_ns: None,
        });
        // Nothing fallible lies between installing Published and this release.
        self.shared.publication.request.store(generation, Ordering::Release);
        self.owner.generation = generation;
        Ok(DispatchToken { generation, sampled })
    }

    pub(crate) fn owner_ready(&mut self, token: DispatchToken) -> Result<(), String> {
        if !token.sampled { return Ok(()); }
        let ready = Instant::now();
        let Flight::Published(ref mut metadata) = self.owner.flight else {
            return Err("colors owner-ready has no published flight".into());
        };
        if metadata.generation != token.generation {
            return Err("colors owner-ready generation mismatch".into());
        }
        if metadata.owner_ready_ns.is_some() {
            return Err("colors owner-ready recorded twice".into());
        }
        let published = metadata.published.ok_or("colors sampled flight lacks publication time")?;
        metadata.owner_ready_ns = Some(elapsed_ns(published, ready));
        Ok(())
    }

    /// Scheduling hint only. Does not claim Flight, acquire scalar outputs,
    /// retire input, or acknowledge either reader. complete remains authority.
    pub(crate) fn is_complete_now(&self, token: DispatchToken) -> Result<bool, String> {
        #[cfg(test)]
        READINESS_PROBES.with(|value| value.set(value.get() + 1));
        if token.generation == 0 || token.generation != self.owner.generation {
            return Err("colors readiness token is not the current epoch".into());
        }
        if terminal(&self.shared) { return Err(self.failure()); }
        #[cfg(test)]
        if let Some(ready) = FORCED_READINESS.with(|value| value.get()) {
            if !ready { return Ok(false); }
            loop {
                if terminal(&self.shared) { return Err(self.failure()); }
                if both_done(&self.shared, token.generation) { return Ok(true); }
                spin_loop();
            }
        }
        Ok(both_done(&self.shared, token.generation))
    }

    pub(crate) fn complete(&mut self) -> Result<(ActivityShelter, PawnOutput), String> {
        let generation = self.owner.generation;
        if generation == 0 { return Err("colors complete without a dispatch".into()); }
        let join_started = if generation % SAMPLE_STRIDE == 0 { Some(Instant::now()) } else { None };
        // No Control mutex may span spinning or the Sleep wait.
        if wait_completion(&self.shared, generation).is_err() {
            return Err(self.failure());
        }
        if terminal(&self.shared) { return Err(self.failure()); }
        let metadata = match self.owner.flight {
            Flight::Published(metadata) if metadata.generation == generation
                && self.owner.depth != 0 => metadata,
            _ => return Err("colors completion lost ownership of its flight".into()),
        };
        // Matching done Acquires remain the only completion authority. The
        // exclusive owner cannot close while this method is consuming outputs.
        if !all_done(&self.shared, generation) {
            return Err("cache-peer completion before all three matching done epochs".into());
        }
        #[cfg(test)]
        test_pause(&self.shared, &self.shared.tests.consuming);
        // SAFETY: ALL3 done Acquire loads publish these separate initialized
        // scalar outputs and retire their input borrows. Local Published plus
        // the enclosing exclusive borrow excludes close. These Copy reads end
        // here, before Flight::None and the next request Release permitting
        // either writer's next write.
        let (white, black) = unsafe {
            (
                self.shared.cells.sides[0].output.get().read(),
                self.shared.cells.sides[1].output.get().read(),
            )
        };
        if white.generation != generation || black.generation != generation {
            return Err("colors completion generation mismatch".into());
        }
        if terminal(&self.shared) { return Err(self.failure()); }
        if metadata.published.is_some() {
            let join_ns = join_started.map(|start| duration_ns(start.elapsed())).unwrap_or(0);
            self.owner.readiness.record_complete(white, black, metadata.owner_ready_ns, join_ns);
        }
        // ALL3 done acquired above retires this third input/output access.
        let pawn = unsafe { self.shared.cells.pawn.output.get().read() };
        if pawn.generation != generation { return Err("pawn completion generation mismatch".into()); }
        if terminal(&self.shared) { return Err(self.failure()); }
        self.owner.flight = Flight::None;
        // Composition reads coordinator metadata and scalar locals, not input.
        Ok((ActivityShelter {
            activity: activity::combine_sides(
                [white.activity, black.activity], metadata.material,
                metadata.mobility_weights, metadata.phase,
            ),
            shelter: shelter::combine_sides(
                [black.opposite_shelter, white.opposite_shelter],
                metadata.material, metadata.shelter_weights,
            ),
        }, pawn.value))
    }

    pub(crate) fn check_running(&self) -> Result<(), String> {
        if terminal(&self.shared) { Err(self.failure()) } else { Ok(()) }
    }

    fn failure(&self) -> String { failure_in(&control_lock(&self.shared)) }

    // Cold commands use Control only with no live flight; no FULL acquires it.
    fn cache_command(&mut self, command: u8) -> Result<(), String> {
        if self.owner.depth != 0 || !matches!(self.owner.flight, Flight::None)
            || !all_state(&self.shared, PARKED) || terminal(&self.shared) {
            return Err("cache command requires parked, healthy readers".into());
        }
        let mut control = control_lock(&self.shared);
        control.cache_sequence = control.cache_sequence.checked_add(1).ok_or("cache command epoch exhausted")?;
        let sequence = control.cache_sequence;
        control.cache_command = command;
        self.shared.waits.wake.notify_all();
        while control.cache_ack != sequence && !terminal(&self.shared) {
            control = wait_control(&self.shared, control);
        }
        if terminal(&self.shared) { Err(failure_in(&control)) } else { Ok(()) }
    }

    pub(crate) fn install_cache(&mut self, core: &mut Option<PawnCacheCore>) -> Result<(), String> {
        // Caller retains this worker even on error and must joined-recover it.
        {
            // This new worker has never received a core. Deposit BEFORE every
            // fallible/terminal check, including a concurrent startup failure.
            let mut control = control_lock(&self.shared);
            // A duplicate caller retains its incoming core. The one legitimate
            // transfer deposits actual state before terminal/parked checks.
            if control.cache_installed || control.cache_slot.is_some() {
                return Err("duplicate cache installation".into());
            }
            control.cache_slot = core.take();
        }
        self.cache_command(1)
    }

    pub(crate) fn reset_cache(&mut self) -> Result<(), String> {
        let depth = self.owner.depth;
        self.restore_activation(0)?;
        self.cache_command(2)?;
        for _ in 0..depth { self.activate()?; }
        Ok(())
    }

    pub(crate) fn take_joined_cache(&mut self) -> Option<PawnCacheCore> {
        if !self.owner.drained { return None; }
        let core = control_lock(&self.shared).cache_slot.take();
        if core.is_some() { self.owner.cache_recovered = true; }
        core
    }

    pub(crate) fn readiness_report(&self) -> String {
        let mut report = self.owner.readiness.json();
        report.pop();
        let done = [self.shared.cells.sides[0].done.load(Ordering::Acquire),
            self.shared.cells.sides[1].done.load(Ordering::Acquire), self.shared.cells.pawn.done.load(Ordering::Acquire)];
        write!(report, ",\"cachePeerFour\":{{\"enabled\":true,\"joined\":{},\"actualReaderCount\":3,\"requestEpoch\":{},\"doneEpochs\":[{},{},{}],\"cacheRecovered\":{}}}}}",
            self.owner.drained, self.owner.generation, done[0], done[1], done[2],
            self.owner.cache_recovered).unwrap();
        report
    }

    pub(crate) fn shutdown(&mut self) -> Result<(), String> {
        if self.owner.drained {
            let control = control_lock(&self.shared);
            return if has_failure(&control) { Err(failure_in(&control)) } else { Ok(()) };
        }
        self.owner.depth = 0;
        claim_discard(&mut self.owner);
        {
            let mut control = control_lock(&self.shared);
            control.shutdown = true;
            control.active = false;
            control.closing = true;
            self.shared.lifecycle.active_scopes.store(0, Ordering::Release);
            self.shared.lifecycle.stop.store(true, Ordering::Release);
            self.shared.waits.wake.notify_all();
        }
        // Terminal publication always participates in the SC latch chain, even
        // if no waiter appears registered. Control has already been released.
        signal_completion(&self.shared);
        for side in 0..3 {
            if let Some(handle) = self.threads[side].take() {
                if handle.join().is_err() {
                    publish_terminal(&self.shared, side, Some(format!(
                        "{} colors reader exited with an uncaught panic", side_name(side),
                    )));
                }
            }
        }
        let mut control = control_lock(&self.shared);
        // All started readers have actually joined; unstarted readers were
        // marked retired by failed_spawn. No cleanup path mutates the cells.
        debug_assert!(quiescent(&self.shared));
        retire_flight(&mut self.owner, has_failure(&control));
        self.owner.drained = true;
        control.closing = false;
        self.shared.waits.wake.notify_all();
        if has_failure(&control) {
            self.close_error_reported = true;
            return Err(failure_in(&control));
        }
        Ok(())
    }

    #[cfg(test)]
    pub(crate) fn test_observer(&self) -> CachePeerWorkerObserver {
        CachePeerWorkerObserver { shared: Arc::clone(&self.shared) }
    }

    #[cfg(test)]
    pub(crate) fn is_parked(&self) -> bool {
        let control = control_lock(&self.shared);
        all_state(&self.shared, PARKED) && self.owner.depth == 0 && !control.active
            && !control.closing && matches!(self.owner.flight, Flight::None)
    }
}

/// Passive test observation: this handle cannot open, close or access payloads.
#[cfg(test)]
pub(crate) struct CachePeerWorkerObserver {
    shared: Arc<Shared>,
}

#[cfg(test)]
impl CachePeerWorkerObserver {
    pub(crate) fn is_parked(&self) -> bool {
        let control = control_lock(&self.shared);
        all_state(&self.shared, PARKED) && !control.active && !control.closing
            && self.shared.lifecycle.active_scopes.load(Ordering::Acquire) == 0
    }
}

impl Drop for CachePeerWorker {
    fn drop(&mut self) {
        let reported = self.close_error_reported;
        if let Err(error) = self.shutdown() {
            if reported { return; }
            if thread::panicking() {
                eprintln!("colors worker shutdown failed during unwind: {error}");
            } else {
                panic!("colors worker shutdown failed: {error}");
            }
        }
    }
}

fn run_active(shared: &Shared, side: usize) -> Result<(), String> {
    #[cfg(test)]
    {
        if shared.tests.startup.fail_entry == Some(side) {
            return Err("controlled colors startup failure".into());
        }
        if shared.tests.startup.stop_entry == Some(side) { return Ok(()); }
        if shared.tests.startup.panic_entry == Some(side) { panic!("controlled colors startup panic"); }
    }
    let mut seen = 0;
    park(shared, side, seen);
    #[cfg(test)]
    if shared.tests.startup.fail_activation == Some(side) {
        return Err("controlled colors partial activation failure".into());
    }
    let reader = &shared.cells.sides[side];
    loop {
        if terminal(shared) { return Ok(()); }
        let generation = shared.publication.request.load(Ordering::Acquire);
        if generation != seen {
            if generation == 0 || generation < seen {
                return Err("colors reader observed a nonincreasing epoch".into());
            }
            let access_started = if generation % SAMPLE_STRIDE == 0 { Some(Instant::now()) } else { None };
            #[cfg(test)]
            {
                test_reader_gate(shared, &shared.tests.input[side], side)?;
                if shared.tests.startup.stop_after_request == Some(side) { return Ok(()); }
            }
            // SAFETY: This exact request Acquire publishes the initialized input.
            // No next input write is possible before our done or actual exit.
            let output = unsafe { compute_input(shared, side, generation, access_started)? };
            // compute_input has returned scalar values; ALL input references,
            // including published Instant accesses, have ended before this write.
            // SAFETY: Only this reader writes its concrete output. The acquired
            // new request also orders the coordinator's prior output reads
            // before this overwrite; no whole-array mutable borrow is formed.
            unsafe { shared.cells.output(side).get().write(output); }
            #[cfg(test)]
            test_reader_gate(shared, &shared.tests.before_done[side], side)?;
            reader.done.store(generation, Ordering::Release);
            seen = generation;
            #[cfg(test)]
            test_pause(shared, &shared.tests.before_latch[side]);
            // Every normal publisher exchanges, unconditionally. Descheduling
            // after done but before this exchange can delay a cold waiter.
            signal_completion(shared);
            continue;
        }
        if shared.lifecycle.active_scopes.load(Ordering::Acquire) == 0 {
            park(shared, side, seen);
        } else {
            spin_loop();
        }
    }
}

// This loop borrows the core variable retained outside catch_unwind in startup.
fn run_pawn(shared: &Shared, core: &mut Option<PawnCacheCore>) -> Result<(), String> {
    #[cfg(test)]
    {
        if shared.tests.startup.fail_entry == Some(2) { return Err("controlled pawn startup failure".into()); }
        if shared.tests.startup.stop_entry == Some(2) { return Ok(()); }
        if shared.tests.startup.panic_entry == Some(2) { panic!("controlled pawn startup panic"); }
    }
    let mut seen = 0;
    pawn_park(shared, core, seen)?;
    #[cfg(test)]
    if shared.tests.startup.fail_activation == Some(2) { return Err("controlled pawn partial activation failure".into()); }
    loop {
        if terminal(shared) { return Ok(()); }
        let generation = shared.publication.request.load(Ordering::Acquire);
        if generation != seen {
            if generation == 0 || generation < seen { return Err("pawn reader observed a nonincreasing epoch".into()); }
            #[cfg(test)]
            {
                test_reader_gate(shared, &shared.tests.input[2], 2)?;
                if shared.tests.startup.stop_after_request == Some(2) { return Ok(()); }
            }
            // SAFETY: request Acquire publishes Packet. ALL3 retirement prevents
            // its mutation until this block, including test gates, has ended.
            let value = {
                let packet = unsafe { &*shared.cells.input.value.get() };
                if packet.generation != generation { return Err("pawn input generation mismatch".into()); }
                let request = packet.pawn;
                let selected = if request.fresh {
                    pawn_structure::Selection { structure: pawn_structure::fresh(&packet.position, &packet.influence, [1024; 2]), reused: false }
                } else {
                    core.as_mut().ok_or("pawn core missing")?.select(&packet.position, &packet.influence)
                };
                #[cfg(test)]
                test_reader_gate(shared, &shared.tests.in_input[2], 2)?;
                pawn_chain::compute(&packet.position, &packet.influence, request.phase, request.material,
                    request.structure_weights, request.progress_weights, selected)
            };
            // SAFETY: only pawn reader writes this slot; its Packet borrow ended.
            // Acquired next request carries prior owner output-read reverse edge.
            unsafe { shared.cells.pawn.output.get().write(PawnResult { generation, value }); }
            #[cfg(test)]
            test_reader_gate(shared, &shared.tests.before_done[2], 2)?;
            shared.cells.pawn.done.store(generation, Ordering::Release);
            seen = generation;
            #[cfg(test)]
            test_pause(shared, &shared.tests.before_latch[2]);
            signal_completion(shared);
            continue;
        }
        if shared.lifecycle.active_scopes.load(Ordering::Acquire) == 0 {
            pawn_park(shared, core, seen)?;
        } else { spin_loop(); }
    }
}

fn pawn_park(shared: &Shared, core: &mut Option<PawnCacheCore>, seen: u64) -> Result<(), String> {
    let mut control = control_lock(shared);
    if terminal(shared) || shared.publication.request.load(Ordering::Acquire) != seen { return Ok(()); }
    loop {
        if terminal(shared) { return Ok(()); }
        // Cold commands are admitted only after PARKED acknowledgment. A command
        // leaves no live Packet borrow and publishes acknowledgment under Control.
        match control.cache_command {
            1 => {
                if core.is_some() { return Err("duplicate pawn installation".into()); }
                *core = Some(control.cache_slot.take().ok_or("missing installation core")?);
                control.cache_installed = true;
                control.cache_command = 0;
                control.cache_ack = control.cache_sequence;
                shared.waits.wake.notify_all();
            }
            2 => {
                core.as_mut().ok_or("reset without pawn core")?.clear();
                control.cache_command = 0;
                control.cache_ack = control.cache_sequence;
                shared.waits.wake.notify_all();
            }
            _ => {}
        }
        if control.active {
            if core.is_none() { return Err("activation without pawn core".into()); }
            shared.lifecycle.readers[2].state.store(IDLE, Ordering::Release);
            shared.waits.wake.notify_all();
            return Ok(());
        }
        shared.lifecycle.readers[2].state.store(PARKED, Ordering::Release);
        shared.waits.wake.notify_all();
        control = wait_control(shared, control);
    }
}

/// Caller must have acquired request(g) and own reader side. The only borrowed
/// Packet lives in this lexical block; the return type contains scalar Copies.
unsafe fn compute_input(
    shared: &Shared, side: usize, generation: u64, access_started: Option<Instant>,
) -> Result<SideOutput, String> {
    let output = {
        // SAFETY: The caller's request Acquire and the done/retirement protocol
        // exclude input mutation for this entire block.
        let packet = unsafe { &*shared.cells.input.value.get() };
        if packet.generation != generation { return Err("colors input generation mismatch".into()); }
        let kernel_started = packet.published.map(|_| Instant::now());
        // Existing field name/timer positions remain: this now observes input
        // access setup, with no packet memcpy or input mutex. Actual direct
        // packet cache traffic occurs inside the following kernel interval.
        let copy_ns = match (access_started, kernel_started) {
            (Some(start), Some(end)) => elapsed_ns(start, end), _ => 0,
        };
        let color = if side == 0 { Color::White } else { Color::Black };
        let activity = activity::compute_side(&packet.position, &packet.influence, color);
        let opposite_shelter = shelter::compute_side(
            &packet.position, &packet.influence, color.opponent(), activity.pressure,
        );
        #[cfg(test)]
        test_reader_gate(shared, &shared.tests.in_input[side], side)?;
        let kernel_ns = kernel_started.map(|start| duration_ns(start.elapsed())).unwrap_or(0);
        // Last Packet access, sampled or otherwise. There is no output mutex;
        // the same ready clock sits immediately before output publication.
        let ready_ns = packet.published.map(|start| duration_ns(start.elapsed())).unwrap_or(0);
        SideOutput { generation, activity, opposite_shelter, ready_ns, kernel_ns, copy_ns }
    };
    Ok(output)
}

fn side_name(side: usize) -> &'static str { match side { 0 => "white", 1 => "black", _ => "pawn" } }

fn all_state(shared: &Shared, state: u8) -> bool {
    shared.lifecycle.readers.iter().all(|reader| reader.state.load(Ordering::Acquire) == state)
}

fn quiescent(shared: &Shared) -> bool {
    shared.lifecycle.readers.iter().all(|reader| matches!(reader.state.load(Ordering::Acquire), PARKED | FAILED | STOPPED))
}

fn all_terminal(shared: &Shared) -> bool {
    shared.lifecycle.readers.iter().all(|reader| matches!(reader.state.load(Ordering::Acquire), FAILED | STOPPED))
}

fn terminal(shared: &Shared) -> bool { shared.lifecycle.stop.load(Ordering::Acquire) }

fn both_done(shared: &Shared, generation: u64) -> bool {
    shared.cells.sides.iter().all(|reader| reader.done.load(Ordering::Acquire) == generation)
}

fn all_done(shared: &Shared, generation: u64) -> bool {
    both_done(shared, generation) && shared.cells.pawn.done.load(Ordering::Acquire) == generation
}

fn has_failure(control: &Control) -> bool {
    control.owner_failure.is_some() || control.failures.iter().any(Option::is_some)
}

fn failure_in(control: &Control) -> String {
    control.owner_failure.clone().or_else(|| control.failures.iter().find_map(Clone::clone))
        .unwrap_or_else(|| "colors worker entered an invalid or stopped state".into())
}

fn control_lock(shared: &Shared) -> MutexGuard<'_, Control> {
    shared.owner.value.lock().unwrap_or_else(|error| error.into_inner())
}

/// All normal and terminal publishers participate in the SAME SC RMW chain.
/// If this consumes registration, Sleep makes notification follow the waiter's
/// predicate recheck and atomic unlock/sleep. Never called while holding Control.
fn signal_completion(shared: &Shared) {
    if shared.latch.waiting.swap(false, Ordering::SeqCst) {
        let _sleep = shared.waits.sleep.lock().unwrap_or_else(|error| error.into_inner());
        shared.waits.completed.notify_all();
    }
}

fn wait_completion(shared: &Shared, generation: u64) -> Result<(), String> {
    for _ in 0..COMPLETION_SPINS {
        if terminal(shared) { return Err("colors completion stopped".into()); }
        if all_done(shared, generation) { return Ok(()); }
        spin_loop();
    }
    let mut sleep = shared.waits.sleep.lock().unwrap_or_else(|error| error.into_inner());
    loop {
        #[cfg(test)]
        test_pause(shared, &shared.tests.before_registration);
        // A prior publisher's SC exchange precedes this one and carries its
        // done publication to our Acquire recheck. A later publisher either
        // consumes true and owes a Sleep-coordinated wake, or another does.
        shared.latch.waiting.swap(true, Ordering::SeqCst);
        #[cfg(test)]
        {
            shared.tests.registrations.fetch_add(1, Ordering::SeqCst);
            test_pause(shared, &shared.tests.after_registration);
        }
        let stopped = terminal(shared);
        let done = all_done(shared, generation);
        if stopped || done {
            shared.latch.waiting.swap(false, Ordering::SeqCst);
            drop(sleep);
            return if stopped { Err("colors completion stopped".into()) } else { Ok(()) };
        }
        sleep = shared.waits.completed.wait(sleep).unwrap_or_else(|error| error.into_inner());
        // Re-register on EVERY spurious/early wake before checking/sleeping.
    }
}

fn publish_terminal(shared: &Shared, side: usize, failure: Option<String>) {
    {
        let mut control = control_lock(shared);
        let reader = &shared.lifecycle.readers[side];
        if let Some(error) = failure {
            control.failures[side] = Some(error);
            reader.failed_generation.store(shared.publication.request.load(Ordering::Acquire), Ordering::Relaxed);
            reader.state.store(FAILED, Ordering::Release);
        } else if reader.state.load(Ordering::Acquire) != FAILED {
            reader.state.store(STOPPED, Ordering::Release);
        }
        // This handler runs only after that reader's concrete loop has exited,
        // including unwind. It never acknowledges or mutates its peer's cells.
        shared.lifecycle.stop.store(true, Ordering::Release);
        shared.waits.wake.notify_all();
    }
    signal_completion(shared);
}

fn claim_discard(owner: &mut OwnerState) {
    if let Flight::Published(metadata) = owner.flight {
        owner.flight = Flight::Discarding(metadata);
    }
}

fn retire_flight(owner: &mut OwnerState, failed: bool) {
    let metadata = match owner.flight {
        Flight::None => return,
        Flight::Published(metadata) | Flight::Discarding(metadata) => metadata,
    };
    if metadata.published.is_some() {
        if failed { owner.readiness.failed_samples += 1; }
        else { owner.readiness.discarded_samples += 1; }
    }
    owner.flight = Flight::None;
}

/// No cell access here. Under Control an unseen published epoch must be handled
/// by the reader loop before PARKED, unless the reader actually exits instead.
fn park(shared: &Shared, side: usize, seen: u64) {
    let mut control = control_lock(shared);
    if terminal(shared) || shared.publication.request.load(Ordering::Acquire) != seen { return; }
    if control.active { return; }
    shared.lifecycle.readers[side].state.store(PARKED, Ordering::Release);
    shared.waits.wake.notify_all();
    while !control.active && !terminal(shared) {
        control = wait_control(shared, control);
    }
    if !terminal(shared) {
        shared.lifecycle.readers[side].state.store(IDLE, Ordering::Release);
        shared.waits.wake.notify_all();
    }
}

fn wait_control<'a>(shared: &'a Shared, control: MutexGuard<'a, Control>) -> MutexGuard<'a, Control> {
    shared.waits.wake.wait(control).unwrap_or_else(|error| error.into_inner())
}

fn duration_ns(duration: std::time::Duration) -> u64 {
    duration.as_nanos().min(u64::MAX as u128) as u64
}

fn elapsed_ns(start: Instant, end: Instant) -> u64 { duration_ns(end.duration_since(start)) }

/// Fixed-size sparse observations. Each bucket is zero for duration 0, or the
/// positive duration's bit length capped at 63 (1ns -> 1, 2..3ns -> 2, ...).
struct Metric {
    count: u64,
    sum_ns: u128,
    min_ns: u64,
    max_ns: u64,
    log2_ns: [u64; 64],
}

impl Default for Metric {
    fn default() -> Self {
        Self { count: 0, sum_ns: 0, min_ns: 0, max_ns: 0, log2_ns: [0; 64] }
    }
}

impl Metric {
    fn record(&mut self, ns: u64) {
        if self.count == 0 { self.min_ns = ns; } else { self.min_ns = self.min_ns.min(ns); }
        self.max_ns = self.max_ns.max(ns);
        self.count += 1;
        self.sum_ns += ns as u128;
        let bucket = if ns == 0 { 0 } else { (64 - ns.leading_zeros() as usize).min(63) };
        self.log2_ns[bucket] += 1;
    }

    fn write_json(&self, output: &mut String) {
        write!(output, "{{\"count\":{},\"sum_ns\":{},\"min_ns\":{},\"max_ns\":{},\"log2_ns\":[",
            self.count, self.sum_ns, self.min_ns, self.max_ns).unwrap();
        for (index, count) in self.log2_ns.iter().enumerate() {
            if index != 0 { output.push(','); }
            write!(output, "{count}").unwrap();
        }
        output.push_str("]}");
    }
}

#[derive(Default)]
struct Readiness {
    dispatches: u64,
    sampled_dispatches: u64,
    completed_samples: u64,
    discarded_samples: u64,
    failed_samples: u64,
    owner_missing_samples: u64,
    paired_samples: u64,
    owner_ready_at_or_after_both: u64,
    sides_after_owner: u64,
    white_last: u64,
    black_last: u64,
    sides_tied: u64,
    white_ready: Metric,
    black_ready: Metric,
    owner_ready: Metric,
    white_kernel: Metric,
    black_kernel: Metric,
    white_copy: Metric,
    black_copy: Metric,
    join_wait: Metric,
    owner_after_sides: Metric,
    reader_imbalance: Metric,
    join_elapsed: Metric,
}

impl Readiness {
    fn record_complete(&mut self, white: SideOutput, black: SideOutput, owner: Option<u64>, join_ns: u64) {
        self.completed_samples += 1;
        self.white_ready.record(white.ready_ns);
        self.black_ready.record(black.ready_ns);
        self.white_kernel.record(white.kernel_ns);
        self.black_kernel.record(black.kernel_ns);
        self.white_copy.record(white.copy_ns);
        self.black_copy.record(black.copy_ns);
        self.reader_imbalance.record(white.ready_ns.abs_diff(black.ready_ns));
        self.join_elapsed.record(join_ns);
        if let Some(owner) = owner {
            self.paired_samples += 1;
            self.owner_ready.record(owner);
            let latest = white.ready_ns.max(black.ready_ns);
            if owner >= latest { self.owner_ready_at_or_after_both += 1; } else { self.sides_after_owner += 1; }
            if white.ready_ns > black.ready_ns { self.white_last += 1; }
            else if black.ready_ns > white.ready_ns { self.black_last += 1; }
            else { self.sides_tied += 1; }
            self.join_wait.record(latest.saturating_sub(owner));
            self.owner_after_sides.record(owner.saturating_sub(latest));
        } else { self.owner_missing_samples += 1; }
    }

    fn json(&self) -> String {
        let mut output = String::new();
        write!(output, "{{\"schema\":\"rook2-colors-readiness-v1\",\"enabled\":true,\"sample_stride\":{SAMPLE_STRIDE},\"storage\":\"fixed_log2_histograms\",\"histogram_bucket_rule\":\"zero_else_bit_length_capped_63\",\"samples_capped\":0,\"dispatches\":{},\"sampled_dispatches\":{},\"completed_samples\":{},\"discarded_samples\":{},\"failed_samples\":{},\"owner_missing_samples\":{},\"paired_samples\":{},\"owner_ready_at_or_after_both\":{},\"sides_after_owner\":{},\"white_last\":{},\"black_last\":{},\"sides_tied\":{},\"metrics\":{{",
            self.dispatches, self.sampled_dispatches, self.completed_samples, self.discarded_samples,
            self.failed_samples, self.owner_missing_samples, self.paired_samples,
            self.owner_ready_at_or_after_both, self.sides_after_owner, self.white_last,
            self.black_last, self.sides_tied).unwrap();
        let metrics = [
            ("white_ready", &self.white_ready), ("black_ready", &self.black_ready),
            ("owner_ready", &self.owner_ready), ("white_kernel", &self.white_kernel),
            ("black_kernel", &self.black_kernel), ("white_copy", &self.white_copy),
            ("black_copy", &self.black_copy), ("join_wait", &self.join_wait),
            ("owner_after_sides", &self.owner_after_sides), ("reader_imbalance", &self.reader_imbalance),
            ("join_elapsed", &self.join_elapsed),
        ];
        for (index, (name, metric)) in metrics.iter().enumerate() {
            if index != 0 { output.push(','); }
            write!(output, "\"{name}\":").unwrap();
            metric.write_json(&mut output);
        }
        output.push_str("}}");
        output
    }
}

#[cfg(test)]
#[derive(Default)]
struct TestGate {
    blocked: bool,
    entered: bool,
    fail: bool,
    panic: bool,
}

#[cfg(test)]
struct TestHooks {
    startup: Startup,
    input: [Mutex<TestGate>; 3],
    in_input: [Mutex<TestGate>; 3],
    before_done: [Mutex<TestGate>; 3],
    before_latch: [Mutex<TestGate>; 3],
    before_registration: Mutex<TestGate>,
    after_registration: Mutex<TestGate>,
    consuming: Mutex<TestGate>,
    before_dispatch: Mutex<TestGate>,
    wake: Condvar,
    registrations: AtomicUsize,
    fail_before_publish: AtomicBool,
}

#[cfg(test)]
impl TestHooks {
    fn new(startup: Startup) -> Self {
        Self {
            startup,
            input: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            in_input: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            before_done: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            before_latch: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            before_registration: Mutex::new(TestGate::default()),
            after_registration: Mutex::new(TestGate::default()),
            consuming: Mutex::new(TestGate::default()),
            before_dispatch: Mutex::new(TestGate::default()),
            wake: Condvar::new(),
            registrations: AtomicUsize::new(0),
            fail_before_publish: AtomicBool::new(false),
        }
    }
}

#[cfg(test)]
fn test_pause(shared: &Shared, mutex: &Mutex<TestGate>) {
    let mut gate = mutex.lock().unwrap();
    gate.entered = true;
    shared.tests.wake.notify_all();
    while gate.blocked { gate = shared.tests.wake.wait(gate).unwrap(); }
}

#[cfg(test)]
fn test_reader_gate(shared: &Shared, mutex: &Mutex<TestGate>, side: usize) -> Result<(), String> {
    test_pause(shared, mutex);
    let gate = mutex.lock().unwrap();
    if gate.panic { panic!("controlled {} colors reader panic", side_name(side)); }
    if gate.fail { Err(format!("controlled {} colors reader failure", side_name(side))) } else { Ok(()) }
}


#[cfg(test)]
std::thread_local! { static FAIL_NEXT_START: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
#[cfg(test)]
pub(crate) fn fail_next_start() { FAIL_NEXT_START.with(|flag| flag.set(true)); }

#[cfg(test)]
mod cache_peer_tests;
