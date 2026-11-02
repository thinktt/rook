//! Standalone Rust-std runtime smoke, not engine or performance qualification.
//! No crates. Linux x86-64 only. Compile with /usr/bin/rustc --edition=2021
//! -C opt-level=2 -C debuginfo=1 -C panic=abort -C target-cpu=x86-64
//! -C relocation-model=pic -C link-arg=-pie, into a fresh output path.
//! The runner places the owner on CPU14; this source only observes affinity.
//! std initializes its fault handlers/alternate stack before main and before
//! the helper closure. This program queries sigaltstack; it never changes it
//! or any signal disposition. Ordinary return exercises runtime cleanup.

#[cfg(not(all(target_os = "linux", target_arch = "x86_64")))]
compile_error!("This isolated smoke control requires Linux x86-64.");

use std::ffi::{c_int, c_long, c_void};
use std::io;
use std::process::ExitCode;

const CLOCK_MONOTONIC: c_int = 1;
const CLOCK_THREAD_CPUTIME_ID: c_int = 3;
const SS_DISABLE: c_int = 2;

#[repr(C)]
struct Timespec {
    tv_sec: c_long,
    tv_nsec: c_long,
}

// Linux x86-64 stack_t: pointer at0, int at8, native size_t at16.
#[repr(C)]
struct StackT {
    ss_sp: *mut c_void,
    ss_flags: c_int,
    ss_size: usize,
}
const _: [(); 24] = [(); std::mem::size_of::<StackT>()];
const _: [(); 8] = [(); std::mem::align_of::<StackT>()];
const _: [(); 8] = [(); std::mem::offset_of!(StackT, ss_flags)];
const _: [(); 16] = [(); std::mem::offset_of!(StackT, ss_size)];
const _: [(); 16] = [(); std::mem::size_of::<Timespec>()];

extern "C" {
    fn getpid() -> c_int;
    fn gettid() -> c_int;
    fn sched_getcpu() -> c_int;
    fn sched_getaffinity(pid: c_int, size: usize, mask: *mut c_void) -> c_int;
    fn sigaltstack(new: *const StackT, old: *mut StackT) -> c_int;
    fn clock_gettime(clock: c_int, result: *mut Timespec) -> c_int;
}

fn clock_ns(clock: c_int) -> io::Result<u64> {
    let mut t = Timespec { tv_sec: 0, tv_nsec: 0 };
    // SAFETY: result points to a correctly aligned Linux x86-64 timespec.
    if unsafe { clock_gettime(clock, &mut t) } != 0 {
        return Err(io::Error::last_os_error());
    }
    if t.tv_sec < 0 || !(0..1_000_000_000).contains(&t.tv_nsec) {
        return Err(io::Error::other("invalid clock result"));
    }
    (t.tv_sec as u64)
        .checked_mul(1_000_000_000)
        .and_then(|seconds| seconds.checked_add(t.tv_nsec as u64))
        .ok_or_else(|| io::Error::other("clock result overflow"))
}

fn runtime_report(role: &str) -> io::Result<()> {
    // 1024 CPU bits, eight-byte alignment; insufficient kernel mask size fails
    // explicitly rather than truncating an affinity result.
    let mut mask = [0_u64; 16];
    // SAFETY: buffer is writable, aligned, and has the declared byte size.
    if unsafe { sched_getaffinity(0, std::mem::size_of_val(&mask), mask.as_mut_ptr().cast()) } != 0 {
        return Err(io::Error::last_os_error());
    }
    let cpus: Vec<usize> = (0..1024)
        .filter(|&cpu| mask[cpu / 64] & (1_u64 << (cpu % 64)) != 0)
        .collect();
    // SAFETY: these no-argument Linux queries have no pointer preconditions.
    let (pid, tid, cpu) = unsafe { (getpid(), gettid(), sched_getcpu()) };
    if pid <= 0 || tid <= 0 || cpu < 0 || cpus.is_empty() {
        return Err(io::Error::other("invalid process/thread/CPU identity"));
    }
    let mut stack = StackT { ss_sp: std::ptr::null_mut(), ss_flags: 0, ss_size: 0 };
    // SAFETY: null first argument queries only; second points to correct stack_t.
    if unsafe { sigaltstack(std::ptr::null(), &mut stack) } != 0 {
        return Err(io::Error::last_os_error());
    }
    println!(
        "{{\"type\":\"rust_runtime\",\"version\":1,\"role\":\"{}\",\"pid\":{},\"tid\":{},\"cpu\":{},\"affinity_cpus\":{:?},\"altstack_sp\":{},\"altstack_size\":{},\"altstack_flags\":{}}}",
        role, pid, tid, cpu, cpus, stack.ss_sp as usize, stack.ss_size, stack.ss_flags
    );
    if stack.ss_flags & SS_DISABLE != 0 || stack.ss_sp.is_null() || stack.ss_size == 0 {
        return Err(io::Error::other("std alternate signal stack is not enabled"));
    }
    Ok(())
}

#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_owner_busy(mut value: u64) -> u64 {
    for _ in 0..10_000 {
        value = value.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1)
            ^ (value >> 19);
    }
    value
}

fn endpoint(event: &str, work_units: u64, checksum: u64) -> io::Result<()> {
    let mono = clock_ns(CLOCK_MONOTONIC)?;
    let cpu = clock_ns(CLOCK_THREAD_CPUTIME_ID)?;
    println!(
        "{{\"type\":\"rust_phase\",\"phase\":\"rust_owner_busy\",\"event\":\"{}\",\"mono_ns\":{},\"owner_cpu_ns\":{},\"work_units\":{},\"checksum\":{}}}",
        event, mono, cpu, work_units, checksum
    );
    Ok(())
}

fn run() -> io::Result<()> {
    if std::env::args_os().len() != 1 {
        return Err(io::Error::other("no CLI arguments supported"));
    }
    runtime_report("owner")?;
    let mut checksum = 1_u64;
    let mut work_units = 0_u64;
    endpoint("begin", work_units, checksum)?;
    let deadline = clock_ns(CLOCK_THREAD_CPUTIME_ID)?
        .checked_add(300_000_000)
        .ok_or_else(|| io::Error::other("CPU deadline overflow"))?;
    loop {
        checksum = rust_owner_busy(checksum);
        work_units += 1;
        if clock_ns(CLOCK_THREAD_CPUTIME_ID)? >= deadline {
            break;
        }
    }
    endpoint("end", work_units, checksum)?;
    let helper = std::thread::Builder::new()
        .name("owner-sampler-runtime-smoke".into())
        .spawn(move || -> io::Result<u64> {
            runtime_report("helper")?;
            Ok(rust_owner_busy(checksum ^ 17))
        })?;
    let helper_checksum = helper.join()
        .map_err(|_| io::Error::other("helper panicked"))??;
    println!(
        "{{\"type\":\"rust_complete\",\"ok\":true,\"checksum\":{},\"helper_checksum\":{}}}",
        checksum, helper_checksum
    );
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("OWNER_RUST_CONTROL_ERROR {error}");
            ExitCode::FAILURE
        }
    }
}
