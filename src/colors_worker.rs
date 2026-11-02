//! Fixed epoch input and independently owned color outputs for FULL calls.
//!
//! One initialized input is written by the single coordinator and read directly
//! by both helpers. Matching done epochs retire every input access. Control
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
}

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
}

// SAFETY: This private implementation covers only these three concrete cells.
// Input and each output+done live in separate aligned concrete regions; the
// atomics stay outside UnsafeCell. No whole-region mutable reference or copy is
// formed while readers can poll done. Only the three payload cells are written.
// The single &mut ColorsWorker coordinator writes input only with local
// Flight::None. None follows either both matching done Acquire loads plus ended
// output reads, or BOTH real parked/exited acknowledgments. A request Release,
// acquired by each reader before borrowing input, publishes the initialized
// packet. Each reader's lexical Packet borrow (including sampled Instant reads)
// ends BEFORE its output write and done Release. Matching done Acquire loads
// therefore retire both input borrows and publish the separate scalar outputs.
//
// Only reader i writes output_i. Complete reads it only after matching done,
// requiring local Published(g). Those Copy reads end before Flight becomes None.
// A later request Release, acquired by reader i, carries this reverse edge before
// its next output write. Exclusive owner closure claims local Discarding and never
// reads/writes cells. The enclosing entry retains the original exclusive worker
// borrow through completion and cleanup; no independent closing token exists.
// Closure holds Discarding until BOTH readers are parked/exited; terminal
// observation alone cannot retire a peer.
// No mutable reference to Shared, Cells, or both output cells is ever formed.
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
    failures: [Option<String>; 2],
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
    // Monotone: once both real joins finish, saved positive depths are obsolete.
    drained: bool,
}

#[repr(C, align(64))]
struct LifecycleRegion {
    readers: [Reader; 2],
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

pub(crate) struct ColorsWorker {
    shared: Arc<Shared>,
    threads: [Option<JoinHandle<()>>; 2],
    owner: Box<OwnerState>,
    close_error_reported: bool,
}

impl ColorsWorker {
    pub(crate) fn start() -> Result<Self, String> {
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
                    value: UnsafeCell::new(Packet { generation: 0, position, influence, published: None }),
                },
                sides: [
                    SideRegion { output: UnsafeCell::new(SideOutput::initial()), done: AtomicU64::new(0) },
                    SideRegion { output: UnsafeCell::new(SideOutput::initial()), done: AtomicU64::new(0) },
                ],
            },
            lifecycle: LifecycleRegion {
                readers: [Reader::new(), Reader::new()],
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
            shared, threads: [None, None], owner: Box::new(OwnerState::default()),
            close_error_reported: false,
        };
        for side in 0..2 {
            #[cfg(test)]
            if startup.fail_spawn == Some(side) {
                worker.failed_spawn(side, "controlled colors spawn failure".into());
                let failure = worker.failure();
                let _ = worker.shutdown();
                return Err(failure);
            }
            let worker_shared = Arc::clone(&worker.shared);
            let handle = thread::Builder::new()
                .name(if side == 0 { "rook2-eval-white" } else { "rook2-eval-black" }.into())
                .spawn(move || {
                    // The assertion applies only to this concrete loop. Its
                    // Packet reference is confined to compute_input's lexical
                    // block; unwinding drops it before this terminal handler.
                    // Partial output never gets a successful done publication.
                    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(
                        || run_active(&worker_shared, side),
                    ));
                    let failure = match result {
                        Ok(Ok(())) => None,
                        Ok(Err(error)) => Some(error),
                        Err(_) => Some(format!("{} colors reader panicked", side_name(side))),
                    };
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
        for unstarted in side + 1..2 {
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
                generation, position: *position, influence: *influence, published: None,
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

    pub(crate) fn complete(&mut self) -> Result<ActivityShelter, String> {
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
        if !both_done(&self.shared, generation) {
            return Err("colors completion before both matching done epochs".into());
        }
        #[cfg(test)]
        test_pause(&self.shared, &self.shared.tests.consuming);
        // SAFETY: Both done Acquire loads publish these separate initialized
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
        self.owner.flight = Flight::None;
        // Composition reads coordinator metadata and scalar locals, not input.
        Ok(ActivityShelter {
            activity: activity::combine_sides(
                [white.activity, black.activity], metadata.material,
                metadata.mobility_weights, metadata.phase,
            ),
            shelter: shelter::combine_sides(
                [black.opposite_shelter, white.opposite_shelter],
                metadata.material, metadata.shelter_weights,
            ),
        })
    }

    pub(crate) fn check_running(&self) -> Result<(), String> {
        if terminal(&self.shared) { Err(self.failure()) } else { Ok(()) }
    }

    fn failure(&self) -> String { failure_in(&control_lock(&self.shared)) }

    /// Cold opt-in startup projection of this actual production allocation.
    /// No search/counter path calls this. TestHooks make cfg(test) Shared larger;
    /// the external admission requires testBuild=false from the measured image.
    pub(crate) fn layout_projection(&self) -> Result<String, String> {
        use std::mem::{align_of, offset_of, size_of};
        let control = control_lock(&self.shared);
        if self.owner.generation != 0 || self.owner.depth != 0 || control.active || control.closing
            || !matches!(self.owner.flight, Flight::None)
            || terminal(&self.shared) || !all_state(&self.shared, PARKED)
        {
            return Err("colors layout projection requires initial parked helpers".into());
        }
        let cells = offset_of!(Shared, cells);
        let input = cells + offset_of!(Cells, input);
        let sides = cells + offset_of!(Cells, sides);
        let regions = [
            ("request", offset_of!(Shared, publication), size_of::<RequestRegion>(), align_of::<RequestRegion>()),
            ("packet", input, size_of::<PacketRegion>(), align_of::<PacketRegion>()),
            ("white", sides, size_of::<SideRegion>(), align_of::<SideRegion>()),
            ("black", sides + size_of::<SideRegion>(), size_of::<SideRegion>(), align_of::<SideRegion>()),
            ("lifecycle", offset_of!(Shared, lifecycle), size_of::<LifecycleRegion>(), align_of::<LifecycleRegion>()),
            ("latch", offset_of!(Shared, latch), size_of::<LatchRegion>(), align_of::<LatchRegion>()),
            ("wait", offset_of!(Shared, waits), size_of::<WaitRegion>(), align_of::<WaitRegion>()),
            ("control", offset_of!(Shared, owner), size_of::<ControlRegion>(), align_of::<ControlRegion>()),
        ];
        let mut out = String::new();
        write!(out, "{{\"schema\":\"rook2-single-owner-activation-layout-v1\",\"layoutDesign\":\"single-owner\",\"testBuild\":{},\"parked\":true,\"shared\":{{\"size\":{},\"align\":{},\"addressMod64\":{}}},\"ownerState\":{{\"size\":{},\"align\":{}}},\"regions\":[",
            cfg!(test), size_of::<Shared>(), align_of::<Shared>(),
            (Arc::as_ptr(&self.shared) as usize) % 64,
            size_of::<OwnerState>(), align_of::<OwnerState>()).unwrap();
        for (i, (name, offset, size, align)) in regions.iter().enumerate() {
            if i != 0 { out.push(','); }
            write!(out, "{{\"name\":\"{name}\",\"offset\":{offset},\"size\":{size},\"align\":{align}}}").unwrap();
        }
        out.push_str("],\"slots\":[");
        for (i, name) in ["white", "black"].iter().enumerate() {
            if i != 0 { out.push(','); }
            let offset = sides + i * size_of::<SideRegion>();
            write!(out, "{{\"name\":\"{name}\",\"offset\":{offset},\"size\":{},\"align\":{},\"outputOffset\":{},\"outputBytes\":{},\"doneOffset\":{},\"doneBytes\":{}}}",
                size_of::<SideRegion>(), align_of::<SideRegion>(),
                offset + offset_of!(SideRegion, output), size_of::<SideOutput>(),
                offset + offset_of!(SideRegion, done), size_of::<AtomicU64>()).unwrap();
        }
        write!(out, "],\"types\":{{\"packetBytes\":{},\"sideOutputBytes\":{},\"controlMutexBytes\":{},\"lifecycleBytes\":{},\"waitBytes\":{},\"cellsBytes\":{},\"ownerStateBytes\":{},\"ownerFlightBytes\":{}}}}}",
            size_of::<Packet>(), size_of::<SideOutput>(), size_of::<Mutex<Control>>(),
            size_of::<LifecycleRegion>(), size_of::<WaitRegion>(), size_of::<Cells>(),
            size_of::<OwnerState>(), size_of::<Flight>()).unwrap();
        Ok(out)
    }

    pub(crate) fn readiness_report(&self) -> String {
        self.owner.readiness.json()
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
        for side in 0..2 {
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
    pub(crate) fn test_observer(&self) -> ColorsWorkerObserver {
        ColorsWorkerObserver { shared: Arc::clone(&self.shared) }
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
pub(crate) struct ColorsWorkerObserver {
    shared: Arc<Shared>,
}

#[cfg(test)]
impl ColorsWorkerObserver {
    pub(crate) fn is_parked(&self) -> bool {
        let control = control_lock(&self.shared);
        all_state(&self.shared, PARKED) && !control.active && !control.closing
            && self.shared.lifecycle.active_scopes.load(Ordering::Acquire) == 0
    }
}

impl Drop for ColorsWorker {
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

fn side_name(side: usize) -> &'static str { if side == 0 { "white" } else { "black" } }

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
        if both_done(shared, generation) { return Ok(()); }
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
        let done = both_done(shared, generation);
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
    input: [Mutex<TestGate>; 2],
    in_input: [Mutex<TestGate>; 2],
    before_done: [Mutex<TestGate>; 2],
    before_latch: [Mutex<TestGate>; 2],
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
            input: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            in_input: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            before_done: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
            before_latch: [Mutex::new(TestGate::default()), Mutex::new(TestGate::default())],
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
mod lifecycle_tests {
    use super::*;
    use std::sync::mpsc;

    struct Fixture {
        position: Position,
        influence: Influence,
        material: i32,
        mobility_weights: [i32; 2],
        shelter_weights: [i32; 2],
    }

    fn packet() -> Fixture {
        let position = Position::from_fen(
            "r3k2r/pp1n1p2/2b1q1p1/3pP3/2BN1P2/1Q3N2/PP4PP/R3K2R w KQkq - 0 1",
        ).unwrap();
        Fixture {
            position, influence: Influence::build(&position), material: 193,
            mobility_weights: [2017, 633], shelter_weights: [997, 3101],
        }
    }

    fn dispatch(worker: &mut ColorsWorker, packet: &Fixture) -> DispatchToken {
        worker.dispatch(&packet.position, &packet.influence, packet.material,
            packet.mobility_weights, packet.shelter_weights).unwrap()
    }

    fn assert_output(actual: ActivityShelter, packet: &Fixture) {
        let expected = crate::evaluator_worker::compute(
            &packet.position, &packet.influence, packet.material,
            packet.mobility_weights, packet.shelter_weights,
        );
        assert_eq!(actual.activity, expected.activity);
        assert_eq!(actual.shelter, expected.shelter);
    }

    fn block_at(mutex: &Mutex<TestGate>) {
        let mut gate = mutex.lock().unwrap();
        *gate = TestGate { blocked: true, ..TestGate::default() };
    }

    fn entered_at(shared: &Shared, mutex: &Mutex<TestGate>) {
        let mut gate = mutex.lock().unwrap();
        while !gate.entered { gate = shared.tests.wake.wait(gate).unwrap(); }
    }

    fn release_at(shared: &Shared, mutex: &Mutex<TestGate>, fail: bool) {
        let mut gate = mutex.lock().unwrap();
        gate.blocked = false;
        gate.fail = fail;
        shared.tests.wake.notify_all();
    }

    fn block(shared: &Shared, side: usize) { block_at(&shared.tests.input[side]); }
    fn entered(shared: &Shared, side: usize) { entered_at(shared, &shared.tests.input[side]); }
    fn release(shared: &Shared, side: usize, fail: bool) {
        release_at(shared, &shared.tests.input[side], fail);
    }

    fn wait_done(shared: &Shared, side: usize, generation: u64) {
        while shared.cells.sides[side].done.load(Ordering::Acquire) != generation { thread::yield_now(); }
    }

    fn wait_state(shared: &Shared, side: usize, state: u8) {
        while shared.lifecycle.readers[side].state.load(Ordering::Acquire) != state { thread::yield_now(); }
    }

    fn registered(shared: &Shared, count: usize) {
        while shared.tests.registrations.load(Ordering::SeqCst) < count { thread::yield_now(); }
    }

    fn closing(shared: &Shared) {
        while !control_lock(shared).closing { thread::yield_now(); }
    }

    fn no_flight(worker: &ColorsWorker) {
        assert!(matches!(worker.owner.flight, Flight::None));
    }

    fn activate(worker: &mut ColorsWorker) -> usize {
        let saved = worker.activation_depth();
        worker.activate().unwrap();
        saved
    }

    #[test]
    fn colors_writer_regions_are_aligned_and_projection_requires_parked_startup() {
        use std::mem::{align_of, offset_of, size_of};
        assert_eq!(size_of::<SideRegion>(), 64);
        assert_eq!(align_of::<SideRegion>(), 64);
        assert_eq!(offset_of!(SideRegion, output), 0);
        assert_eq!(offset_of!(SideRegion, done), 56);
        assert_eq!(size_of::<LifecycleRegion>(), 64);
        assert_eq!(size_of::<WaitRegion>(), 64);
        for offset in [offset_of!(Shared, publication), offset_of!(Shared, cells),
            offset_of!(Shared, lifecycle), offset_of!(Shared, latch),
            offset_of!(Shared, waits), offset_of!(Shared, owner)] {
            assert_eq!(offset % 64, 0);
        }
        let mut worker = ColorsWorker::start().unwrap();
        let projection = worker.layout_projection().unwrap();
        assert!(projection.contains("\"testBuild\":true"));
        assert!(projection.contains("\"addressMod64\":0"));
        let scope = activate(&mut worker);
        assert!(worker.layout_projection().is_err());
        worker.restore_activation(scope).unwrap();
        assert!(worker.layout_projection().is_ok());
        worker.shutdown().unwrap();
        assert!(worker.layout_projection().is_err());
    }

    #[test]
    fn colors_readiness_pending_actual_reader_then_ready_and_tls_restore() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        let packet = packet();
        block_at(&worker.shared.tests.in_input[0]);
        let token = dispatch(&mut worker, &packet);
        entered_at(&worker.shared, &worker.shared.tests.in_input[0]);
        let probes = readiness_probe_count();
        assert!(!worker.is_complete_now(token).unwrap());
        assert_eq!(readiness_probe_count(), probes + 1);
        assert_eq!(worker.shared.cells.sides[0].done.load(Ordering::Acquire), 0);
        let shared = Arc::clone(&worker.shared);
        let (started, beginning) = mpsc::channel();
        let (sent, received) = mpsc::channel();
        let ready = thread::spawn(move || {
            with_forced_readiness(true, || {
                started.send(()).unwrap();
                assert!(worker.is_complete_now(token).unwrap());
                // A forced-ready hint still requires actual acknowledgments.
                assert!(both_done(&worker.shared, token.generation));
                sent.send(()).unwrap();
            });
            worker
        });
        beginning.recv().unwrap();
        assert!(received.try_recv().is_err());
        assert_eq!(shared.cells.sides[0].done.load(Ordering::Acquire), 0);
        release_at(&shared, &shared.tests.in_input[0], false);
        received.recv().unwrap();
        let mut worker = ready.join().unwrap();
        assert!(worker.is_complete_now(token).unwrap());
        with_forced_readiness(false, || {
            assert!(!worker.is_complete_now(token).unwrap());
            with_forced_readiness(true, || assert!(worker.is_complete_now(token).unwrap()));
            assert!(!worker.is_complete_now(token).unwrap());
            let unwind = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                with_forced_readiness(true, || panic!("test readiness override unwind"));
            }));
            assert!(unwind.is_err());
            assert!(!worker.is_complete_now(token).unwrap());
            assert_eq!(thread::spawn(|| FORCED_READINESS.with(|value| value.get()))
                .join().unwrap(), None);
        });
        assert!(worker.is_complete_now(token).unwrap());
        // The hint left Flight and outputs for the original complete authority.
        assert!(matches!(worker.owner.flight,
            Flight::Published(metadata) if metadata.generation == token.generation));
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_readiness_rejects_zero_future_and_stale_scalar_tokens() {
        let mut worker = ColorsWorker::start().unwrap();
        let invalid = DispatchToken { generation: 0, sampled: false };
        assert!(worker.is_complete_now(invalid).is_err());
        assert!(worker.is_complete_now(DispatchToken { generation: 1, sampled: false }).is_err());
        let scope = activate(&mut worker);
        let packet = packet();
        let prior = dispatch(&mut worker, &packet);
        assert_output(worker.complete().unwrap(), &packet);
        block_at(&worker.shared.tests.in_input[0]);
        let current = dispatch(&mut worker, &packet);
        entered_at(&worker.shared, &worker.shared.tests.in_input[0]);
        assert!(worker.is_complete_now(prior).is_err());
        assert!(worker.is_complete_now(invalid).is_err());
        assert!(worker.is_complete_now(DispatchToken {
            generation: current.generation + 1, sampled: current.sampled,
        }).is_err());
        assert!(!worker.is_complete_now(current).unwrap());
        release_at(&worker.shared, &worker.shared.tests.in_input[0], false);
        for side in 0..2 { wait_done(&worker.shared, side, current.generation); }
        assert!(worker.is_complete_now(current).unwrap());
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_readiness_terminal_preserves_failure_and_never_acknowledges_peer() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block_at(&worker.shared.tests.in_input[side]); }
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered_at(&worker.shared, &worker.shared.tests.in_input[side]); }
        release_at(&worker.shared, &worker.shared.tests.in_input[0], true);
        wait_state(&worker.shared, 0, FAILED);
        // Taking Control waits for terminal publication to finish, including stop.
        let failure = worker.failure();
        assert_eq!(worker.is_complete_now(token).err().unwrap(), failure);
        for forced in [false, true] {
            let error = with_forced_readiness(forced, || worker.is_complete_now(token))
                .err().unwrap();
            assert_eq!(error, failure);
        }
        assert_eq!(worker.shared.cells.sides[0].done.load(Ordering::Acquire), 0);
        assert_eq!(worker.shared.cells.sides[1].done.load(Ordering::Acquire), 0);
        assert!(matches!(worker.owner.flight,
            Flight::Published(metadata) if metadata.generation == token.generation));
        release_at(&worker.shared, &worker.shared.tests.in_input[1], false);
        assert!(worker.restore_activation(scope).is_err());
        assert!(worker.shutdown().is_err());
        no_flight(&worker);
    }

    #[test]
    fn colors_startup_standalone_nested_activation_and_reuse() {
        let mut worker = ColorsWorker::start().unwrap();
        assert!(worker.is_parked());
        let packet = packet();
        assert!(worker.dispatch(&packet.position, &packet.influence, packet.material,
            packet.mobility_weights, packet.shelter_weights).is_err());
        for _ in 0..3 {
            let outer = activate(&mut worker);
            let inner = activate(&mut worker);
            assert_eq!(worker.activation_depth(), 2);
            worker.restore_activation(inner).unwrap();
            assert_eq!(worker.activation_depth(), 1);
            assert!(!worker.is_parked());
            assert_eq!(worker.shared.lifecycle.active_scopes.load(Ordering::Acquire), 1);
            let token = dispatch(&mut worker, &packet);
            worker.owner_ready(token).unwrap();
            assert_output(worker.complete().unwrap(), &packet);
            worker.restore_activation(outer).unwrap();
            assert!(worker.is_parked());
            no_flight(&worker);
        }
        let call = activate(&mut worker);
        dispatch(&mut worker, &packet);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(call).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_delayed_each_reader_retains_packet_and_completion_predicate() {
        for delayed in 0..2 {
            let mut worker = ColorsWorker::start().unwrap();
            let scope = activate(&mut worker);
            let packet = packet();
            block(&worker.shared, delayed);
            let token = dispatch(&mut worker, &packet);
            entered(&worker.shared, delayed);
            wait_done(&worker.shared, 1 - delayed, token.generation);
            let shared = Arc::clone(&worker.shared);
            let (sent, received) = mpsc::channel();
            let waiter = thread::spawn(move || {
                wait_completion(&shared, token.generation).unwrap();
                sent.send(()).unwrap();
            });
            registered(&worker.shared, 1);
            assert!(matches!(worker.owner.flight,
                Flight::Published(metadata) if metadata.generation == token.generation));
            assert!(received.try_recv().is_err());
            assert_eq!(worker.shared.cells.sides[delayed].done.load(Ordering::Acquire), 0);
            release(&worker.shared, delayed, false);
            waiter.join().unwrap();
            // Done already precedes complete: no future notification required.
            assert_output(worker.complete().unwrap(), &packet);
            worker.restore_activation(scope).unwrap();
            worker.shutdown().unwrap();
        }
    }

    #[test]
    fn colors_discard_close_waits_for_both_readers_before_packet_reuse() {
        let mut worker = ColorsWorker::start().unwrap();
        let saved = activate(&mut worker);
        let packet = packet();
        for side in 0..2 { block(&worker.shared, side); }
        let token = dispatch(&mut worker, &packet);
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let (sent, received) = mpsc::channel();
        // The whole exclusive owner moves; there is no independent close token.
        let close = thread::spawn(move || {
            worker.restore_activation(saved).unwrap();
            sent.send(()).unwrap();
            worker
        });
        closing(&shared);
        release(&shared, 0, false);
        wait_state(&shared, 0, PARKED);
        assert!(received.try_recv().is_err());
        assert_eq!(shared.cells.sides[1].done.load(Ordering::Acquire), 0);
        release(&shared, 1, false);
        let mut worker = close.join().unwrap();
        received.recv().unwrap();
        assert!(worker.is_parked());
        no_flight(&worker);
        assert!(worker.complete().is_err());
        let next = activate(&mut worker);
        assert!(worker.complete().is_err());
        let new = dispatch(&mut worker, &packet);
        assert_eq!(new.generation, token.generation + 1);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(next).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_reader_failure_notifies_completion_and_drains_sibling() {
        for failing in 0..2 {
            let mut worker = ColorsWorker::start().unwrap();
            let saved = activate(&mut worker);
            let packet = packet();
            for side in 0..2 { block(&worker.shared, side); }
            let token = dispatch(&mut worker, &packet);
            for side in 0..2 { entered(&worker.shared, side); }
            let shared = Arc::clone(&worker.shared);
            let waiter_shared = Arc::clone(&shared);
            let waiter = thread::spawn(move || wait_completion(&waiter_shared, token.generation).is_err());
            registered(&shared, 1);
            release(&shared, failing, true);
            assert!(waiter.join().unwrap());
            assert_eq!(shared.lifecycle.readers[failing].failed_generation.load(Ordering::Acquire), token.generation);
            assert!(worker.dispatch(&packet.position, &packet.influence, packet.material,
                packet.mobility_weights, packet.shelter_weights).is_err());
            let (sent, received) = mpsc::channel();
            let close = thread::spawn(move || {
                sent.send(worker.restore_activation(saved)).unwrap();
                worker
            });
            closing(&shared);
            assert!(received.try_recv().is_err());
            assert_eq!(shared.cells.sides[1 - failing].done.load(Ordering::Acquire), 0);
            release(&shared, 1 - failing, false);
            let mut worker = close.join().unwrap();
            assert!(received.recv().unwrap().is_err());
            let failure = worker.shutdown().unwrap_err();
            assert_eq!(worker.shutdown().unwrap_err(), failure);
            assert!(worker.check_running().is_err());
            assert!(worker.threads.iter().all(Option::is_none));
            assert!(worker.owner.drained);
            no_flight(&worker);
        }
    }

    #[test]
    fn colors_shutdown_joins_both_delayed_readers_before_idempotent_restore() {
        let mut worker = ColorsWorker::start().unwrap();
        let saved = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let (sent, received) = mpsc::channel();
        let shutdown = thread::spawn(move || {
            worker.shutdown().unwrap();
            sent.send(()).unwrap();
            worker
        });
        while !shared.lifecycle.stop.load(Ordering::Acquire) { thread::yield_now(); }
        release(&shared, 0, false);
        wait_state(&shared, 0, STOPPED);
        assert!(received.try_recv().is_err());
        assert_eq!(shared.cells.sides[1].done.load(Ordering::Acquire), 0);
        release(&shared, 1, false);
        let mut worker = shutdown.join().unwrap();
        received.recv().unwrap();
        worker.restore_activation(saved).unwrap();
        worker.restore_activation(saved).unwrap();
        assert_eq!(worker.activation_depth(), 0);
        assert_eq!(shared.lifecycle.active_scopes.load(Ordering::Acquire), 0);
        assert!(worker.threads.iter().all(Option::is_none));
        assert!(all_terminal(&shared));
        no_flight(&worker);
    }

    #[test]
    fn colors_normal_terminal_stop_notifies_blocked_completion_and_drains_other_reader() {
        let mut worker = ColorsWorker::start_with(Startup {
            stop_after_request: Some(0), ..Startup::default()
        }).unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let waiter = thread::spawn(move || wait_completion(&shared, token.generation).is_err());
        registered(&worker.shared, 1);
        release(&worker.shared, 0, false);
        assert!(waiter.join().unwrap());
        assert_eq!(worker.shared.lifecycle.readers[0].state.load(Ordering::Acquire), STOPPED);
        assert_eq!(worker.shared.cells.sides[0].done.load(Ordering::Acquire), 0);
        release(&worker.shared, 1, false);
        assert!(worker.restore_activation(scope).is_err());
        worker.shutdown().unwrap();
        assert!(all_terminal(&worker.shared));
        no_flight(&worker);
    }

    #[test]
    fn colors_enclosing_unwind_restores_original_owner_and_parks_both() {
        let mut worker = ColorsWorker::start().unwrap();
        let saved = worker.activation_depth();
        let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            worker.activate().unwrap();
            dispatch(&mut worker, &packet());
            panic!("intentional colors enclosing unwind");
        }));
        worker.restore_activation(saved).unwrap();
        assert!(unwound.is_err());
        assert!(worker.is_parked());
        no_flight(&worker);
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_partial_opening_failure_restoration_joins_without_reopening() {
        for side in 0..2 {
            let mut worker = ColorsWorker::start_with(Startup {
                fail_activation: Some(side), ..Startup::default()
            }).unwrap();
            let saved = worker.activation_depth();
            let opening = worker.activate();
            // Opening may see both IDLE just before the controlled failure.
            if opening.is_ok() {
                while !terminal(&worker.shared) { thread::yield_now(); }
            }
            assert!(worker.restore_activation(saved).is_err());
            assert!(worker.owner.drained);
            assert!(worker.threads.iter().all(Option::is_none));
            assert!(all_terminal(&worker.shared));
            worker.restore_activation(saved).unwrap();
            assert_eq!(worker.activation_depth(), 0);
            assert!(worker.activate().is_err());
            no_flight(&worker);
        }
    }

    #[test]
    fn colors_startup_failure_or_early_stop_joins_both() {
        for side in 0..2 {
            assert_eq!(ColorsWorker::start_with(Startup {
                fail_entry: Some(side), ..Startup::default()
            }).err().unwrap(), "controlled colors startup failure");
            assert!(ColorsWorker::start_with(Startup {
                stop_entry: Some(side), ..Startup::default()
            }).is_err());
            assert!(ColorsWorker::start_with(Startup {
                panic_entry: Some(side), ..Startup::default()
            }).is_err());
            assert_eq!(ColorsWorker::start_with(Startup {
                fail_spawn: Some(side), ..Startup::default()
            }).err().unwrap(), "controlled colors spawn failure");
        }
    }

    #[test]
    fn colors_sparse_counts_partition_completed_discarded_and_failed_samples() {
        let mut worker = ColorsWorker::start().unwrap();
        let packet = packet();
        let scope = activate(&mut worker);
        for generation in 1..=SAMPLE_STRIDE {
            let token = dispatch(&mut worker, &packet);
            assert_eq!(token.sampled, generation == SAMPLE_STRIDE);
            worker.owner_ready(token).unwrap();
            assert_output(worker.complete().unwrap(), &packet);
        }
        worker.restore_activation(scope).unwrap();
        assert!(worker.is_parked());
        worker.owner.generation = 2 * SAMPLE_STRIDE - 1;
        let scope = activate(&mut worker);
        dispatch(&mut worker, &packet);
        worker.restore_activation(scope).unwrap();
        assert!(worker.is_parked());
        worker.owner.generation = 3 * SAMPLE_STRIDE - 1;
        let scope = activate(&mut worker);
        block(&worker.shared, 0);
        dispatch(&mut worker, &packet);
        entered(&worker.shared, 0);
        release(&worker.shared, 0, true);
        assert!(worker.complete().is_err());
        assert!(worker.restore_activation(scope).is_err());
        assert!(worker.shutdown().is_err());
        let stats = &worker.owner.readiness;
        assert_eq!(stats.dispatches, SAMPLE_STRIDE + 2);
        assert_eq!(stats.sampled_dispatches, 3);
        assert_eq!(stats.completed_samples, 1);
        assert_eq!(stats.discarded_samples, 1);
        assert_eq!(stats.failed_samples, 1);
        assert_eq!(stats.paired_samples, 1);
        assert_eq!(stats.owner_missing_samples, 0);
        assert_eq!(stats.white_ready.log2_ns.iter().sum::<u64>(), 1);
        assert_eq!(stats.join_elapsed.count, 1);
    }

    #[test]
    fn colors_histogram_zero_and_positive_bucket_boundaries() {
        let mut metric = Metric::default();
        for ns in [0, 1, 2, 3, 4, u64::MAX] { metric.record(ns); }
        assert_eq!(metric.count, 6);
        assert_eq!(metric.min_ns, 0);
        assert_eq!(metric.max_ns, u64::MAX);
        assert_eq!(metric.log2_ns[0], 1);
        assert_eq!(metric.log2_ns[1], 1);
        assert_eq!(metric.log2_ns[2], 2);
        assert_eq!(metric.log2_ns[3], 1);
        assert_eq!(metric.log2_ns[63], 1);
    }

    #[test]
    fn colors_whole_owner_migration_retains_exclusive_dispatch_and_close() {
        fn send_sync<T: Send + Sync>() {}
        send_sync::<ColorsWorker>();
        let mut worker = ColorsWorker::start().unwrap();
        let saved = activate(&mut worker);
        block_at(&worker.shared.tests.before_dispatch);
        let shared = Arc::clone(&worker.shared);
        let dispatching = thread::spawn(move || {
            let packet = packet();
            let token = dispatch(&mut worker, &packet);
            assert_eq!(token.generation, 1);
            assert_output(worker.complete().unwrap(), &packet);
            worker.restore_activation(saved).unwrap();
            worker
        });
        entered_at(&shared, &shared.tests.before_dispatch);
        assert_eq!(shared.publication.request.load(Ordering::Acquire), 0);
        assert!(control_lock(&shared).active);
        // A passive observer cannot close the moved exclusive owner.
        release_at(&shared, &shared.tests.before_dispatch, false);
        let mut worker = dispatching.join().unwrap();
        assert_eq!(worker.owner.generation, 1);
        assert!(worker.is_parked());
        no_flight(&worker);
        let saved = activate(&mut worker);
        let packet = packet();
        dispatch(&mut worker, &packet);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(saved).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_unpublished_failure_rolls_back_without_advancing_or_busy_flight() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        let packet = packet();
        worker.shared.tests.fail_before_publish.store(true, Ordering::SeqCst);
        assert!(worker.dispatch(&packet.position, &packet.influence, packet.material,
            packet.mobility_weights, packet.shelter_weights).is_err());
        assert_eq!(worker.owner.generation, 0);
        assert_eq!(worker.shared.publication.request.load(Ordering::Acquire), 0);
        assert_eq!(worker.owner.readiness.dispatches, 0);
        no_flight(&worker);
        let token = dispatch(&mut worker, &packet);
        assert_eq!(token.generation, 1);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_output_write_is_not_retirement_until_done_release() {
        for delayed in 0..2 {
            let mut worker = ColorsWorker::start().unwrap();
            let saved = activate(&mut worker);
            block_at(&worker.shared.tests.before_done[delayed]);
            let token = dispatch(&mut worker, &packet());
            entered_at(&worker.shared, &worker.shared.tests.before_done[delayed]);
            wait_done(&worker.shared, 1 - delayed, token.generation);
            assert_eq!(worker.shared.cells.sides[delayed].done.load(Ordering::Acquire), 0);
            let shared = Arc::clone(&worker.shared);
            let (sent, received) = mpsc::channel();
            let close = thread::spawn(move || {
                sent.send(worker.restore_activation(saved)).unwrap();
                worker
            });
            closing(&shared);
            assert!(received.try_recv().is_err());
            assert_eq!(shared.cells.sides[delayed].done.load(Ordering::Acquire), 0);
            release_at(&shared, &shared.tests.before_done[delayed], false);
            let mut worker = close.join().unwrap();
            assert!(received.recv().unwrap().is_ok());
            assert!(worker.is_parked());
            no_flight(&worker);
            let saved = activate(&mut worker);
            let packet = packet();
            dispatch(&mut worker, &packet);
            assert_output(worker.complete().unwrap(), &packet);
            worker.restore_activation(saved).unwrap();
            worker.shutdown().unwrap();
        }
    }

    #[test]
    fn colors_packet_borrow_including_sampled_timing_blocks_discard_and_reuse() {
        let mut worker = ColorsWorker::start().unwrap();
        assert!(worker.is_parked());
        worker.owner.generation = SAMPLE_STRIDE - 1;
        let saved = activate(&mut worker);
        for side in 0..2 { block_at(&worker.shared.tests.in_input[side]); }
        let packet = packet();
        let token = dispatch(&mut worker, &packet);
        assert!(token.sampled);
        for side in 0..2 { entered_at(&worker.shared, &worker.shared.tests.in_input[side]); }
        let shared = Arc::clone(&worker.shared);
        let (sent, received) = mpsc::channel();
        let close = thread::spawn(move || {
            sent.send(worker.restore_activation(saved)).unwrap();
            worker
        });
        closing(&shared);
        release_at(&shared, &shared.tests.in_input[0], false);
        wait_state(&shared, 0, PARKED);
        assert!(received.try_recv().is_err());
        assert_eq!(shared.cells.sides[1].done.load(Ordering::Acquire), 0);
        release_at(&shared, &shared.tests.in_input[1], false);
        let mut worker = close.join().unwrap();
        assert!(received.recv().unwrap().is_ok());
        assert!(worker.is_parked());
        no_flight(&worker);
        assert_eq!(worker.owner.readiness.discarded_samples, 1);
        let saved = activate(&mut worker);
        dispatch(&mut worker, &packet);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(saved).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_output_consumption_and_close_follow_the_same_owner() {
        let mut worker = ColorsWorker::start().unwrap();
        let saved = activate(&mut worker);
        let packet = packet();
        block_at(&worker.shared.tests.consuming);
        dispatch(&mut worker, &packet);
        let shared = Arc::clone(&worker.shared);
        let (sent, received) = mpsc::channel();
        let complete = thread::spawn(move || {
            assert_output(worker.complete().unwrap(), &packet);
            worker.restore_activation(saved).unwrap();
            sent.send(()).unwrap();
            worker
        });
        entered_at(&shared, &shared.tests.consuming);
        assert!(received.try_recv().is_err());
        assert!(control_lock(&shared).active);
        assert!(!control_lock(&shared).closing);
        release_at(&shared, &shared.tests.consuming, false);
        let mut worker = complete.join().unwrap();
        received.recv().unwrap();
        assert!(worker.is_parked());
        no_flight(&worker);
        let saved = activate(&mut worker);
        let mut next = self::packet();
        next.material = -193;
        next.mobility_weights = [0, 10240];
        dispatch(&mut worker, &next);
        assert_output(worker.complete().unwrap(), &next);
        worker.restore_activation(saved).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_prior_epoch_latch_delay_allows_safe_output_reuse() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        block_at(&worker.shared.tests.before_latch[0]);
        let packet = packet();
        let first = dispatch(&mut worker, &packet);
        entered_at(&worker.shared, &worker.shared.tests.before_latch[0]);
        wait_done(&worker.shared, 1, first.generation);
        assert_output(worker.complete().unwrap(), &packet);
        let second = dispatch(&mut worker, &packet);
        assert_eq!(second.generation, first.generation + 1);
        wait_done(&worker.shared, 1, second.generation);
        assert_eq!(worker.shared.cells.sides[0].done.load(Ordering::Acquire), first.generation);
        release_at(&worker.shared, &worker.shared.tests.before_latch[0], false);
        assert_output(worker.complete().unwrap(), &packet);
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_completion_before_waiter_registration_uses_sc_predicate_chain() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        block_at(&worker.shared.tests.before_registration);
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let waiter = thread::spawn(move || wait_completion(&shared, token.generation));
        entered_at(&worker.shared, &worker.shared.tests.before_registration);
        for side in 0..2 { release(&worker.shared, side, false); }
        for side in 0..2 { wait_done(&worker.shared, side, token.generation); }
        release_at(&worker.shared, &worker.shared.tests.before_registration, false);
        waiter.join().unwrap().unwrap();
        assert!(!worker.shared.latch.waiting.load(Ordering::SeqCst));
        worker.complete().unwrap();
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_completion_during_waiter_registration_and_spurious_wake() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let waiter = thread::spawn(move || wait_completion(&shared, token.generation));
        registered(&worker.shared, 1);
        // Sleep excludes a notification slipping into the predicate/wait gap.
        {
            let _sleep = worker.shared.waits.sleep.lock().unwrap();
            worker.shared.waits.completed.notify_all();
        }
        registered(&worker.shared, 2);
        for side in 0..2 { release(&worker.shared, side, false); }
        waiter.join().unwrap().unwrap();
        worker.complete().unwrap();
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();

        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        block_at(&worker.shared.tests.after_registration);
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let waiter = thread::spawn(move || wait_completion(&shared, token.generation));
        entered_at(&worker.shared, &worker.shared.tests.after_registration);
        for side in 0..2 { release(&worker.shared, side, false); }
        for side in 0..2 { wait_done(&worker.shared, side, token.generation); }
        release_at(&worker.shared, &worker.shared.tests.after_registration, false);
        waiter.join().unwrap().unwrap();
        worker.complete().unwrap();
        worker.restore_activation(scope).unwrap();
        worker.shutdown().unwrap();
    }

    #[test]
    fn colors_terminal_during_registration_wakes_without_fabricating_peer_done() {
        let mut worker = ColorsWorker::start().unwrap();
        let scope = activate(&mut worker);
        for side in 0..2 { block(&worker.shared, side); }
        block_at(&worker.shared.tests.after_registration);
        let token = dispatch(&mut worker, &packet());
        for side in 0..2 { entered(&worker.shared, side); }
        let shared = Arc::clone(&worker.shared);
        let waiter = thread::spawn(move || wait_completion(&shared, token.generation));
        entered_at(&worker.shared, &worker.shared.tests.after_registration);
        release(&worker.shared, 0, true);
        wait_state(&worker.shared, 0, FAILED);
        release_at(&worker.shared, &worker.shared.tests.after_registration, false);
        assert!(waiter.join().unwrap().is_err());
        assert_eq!(worker.shared.cells.sides[1].done.load(Ordering::Acquire), 0);
        release(&worker.shared, 1, false);
        assert!(worker.restore_activation(scope).is_err());
        assert!(worker.shutdown().is_err());
        no_flight(&worker);
    }

    #[test]
    fn colors_reader_unwind_before_done_drains_both_without_output_consumption() {
        for inside_input in [false, true] {
            let mut worker = ColorsWorker::start().unwrap();
            let scope = activate(&mut worker);
            let shared = Arc::clone(&worker.shared);
            let pause = if inside_input { &shared.tests.in_input[0] }
                else { &shared.tests.before_done[0] };
            block_at(pause);
            block(&shared, 1);
            dispatch(&mut worker, &packet());
            entered_at(&shared, pause);
            entered(&shared, 1);
            {
                let mut gate = pause.lock().unwrap();
                gate.panic = true;
                gate.blocked = false;
                shared.tests.wake.notify_all();
            }
            wait_state(&shared, 0, FAILED);
            assert_eq!(shared.cells.sides[0].done.load(Ordering::Acquire), 0);
            release(&shared, 1, false);
            assert!(worker.restore_activation(scope).is_err());
            assert!(worker.shutdown().is_err());
            no_flight(&worker);
        }
    }

    #[test]
    fn colors_inner_failure_unwind_retires_sample_once_before_outer_restore() {
        let mut worker = ColorsWorker::start().unwrap();
        worker.owner.generation = SAMPLE_STRIDE - 1;
        let outer = activate(&mut worker);
        let inner = activate(&mut worker);
        for side in 0..2 { block_at(&worker.shared.tests.in_input[side]); }
        let token = dispatch(&mut worker, &packet());
        assert!(token.sampled);
        for side in 0..2 { entered_at(&worker.shared, &worker.shared.tests.in_input[side]); }
        release_at(&worker.shared, &worker.shared.tests.in_input[0], true);
        wait_state(&worker.shared, 0, FAILED);
        release_at(&worker.shared, &worker.shared.tests.in_input[1], false);
        // Model the enclosing unwind policy: drain and preserve the body panic,
        // even though first terminal cleanup itself returns the worker failure.
        let original = std::panic::catch_unwind(|| panic!("original nested body panic"))
            .unwrap_err();
        let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            assert!(worker.restore_activation(inner).is_err());
            std::panic::resume_unwind(original);
        })).unwrap_err();
        assert_eq!(unwound.downcast_ref::<&str>(), Some(&"original nested body panic"));
        assert!(worker.owner.drained);
        assert_eq!(worker.owner.readiness.failed_samples, 1);
        let before = worker.readiness_report();
        worker.restore_activation(outer).unwrap();
        worker.restore_activation(inner).unwrap();
        assert_eq!(worker.activation_depth(), 0);
        assert_eq!(worker.readiness_report(), before);
        assert!(worker.threads.iter().all(Option::is_none));
        assert!(worker.shutdown().is_err());
        no_flight(&worker);
    }

    #[test]
    fn colors_inner_epoch_exhaustion_drains_before_both_saved_depth_restorations() {
        let mut worker = ColorsWorker::start().unwrap();
        assert!(worker.is_parked());
        worker.owner.generation = u64::MAX - 1;
        let outer = activate(&mut worker);
        let inner = activate(&mut worker);
        assert_eq!(inner, 1);
        let packet = packet();
        let token = dispatch(&mut worker, &packet);
        assert_eq!(token.generation, u64::MAX);
        assert_output(worker.complete().unwrap(), &packet);
        assert_eq!(worker.shared.publication.request.load(Ordering::Acquire), u64::MAX);
        assert!(both_done(&worker.shared, u64::MAX));
        let error = worker.dispatch(&packet.position, &packet.influence, packet.material,
            packet.mobility_weights, packet.shelter_weights).err().unwrap();
        assert_eq!(error, "colors epoch exhausted");
        assert_eq!(worker.shared.publication.request.load(Ordering::Acquire), u64::MAX);
        assert!(both_done(&worker.shared, u64::MAX));
        assert!(worker.threads.iter().all(Option::is_none));
        assert!(all_terminal(&worker.shared));
        no_flight(&worker);
        let before = worker.readiness_report();
        worker.restore_activation(inner).unwrap();
        worker.restore_activation(outer).unwrap();
        worker.restore_activation(inner).unwrap();
        assert_eq!(worker.activation_depth(), 0);
        assert_eq!(worker.shared.lifecycle.active_scopes.load(Ordering::Acquire), 0);
        assert_eq!(worker.readiness_report(), before);
        assert!(worker.activate().is_err());
        assert!(worker.shutdown().is_err());
    }
}
