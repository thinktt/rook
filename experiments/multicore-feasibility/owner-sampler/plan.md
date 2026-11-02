# Independent owner-thread sampler: control-stage plan

The current research question is where the coordinator of the retained three-thread
engine spends exposed execution time. Existing exact-image readiness data do not
partition map, search/TT/order, child-state and owner evaluation. The installed
gprofng route was previously unreliable even on a separate busy control; its
old launcher also forced all threads to CPU14. See
[critical-path assessment](../../../docs/research/retained-owner-critical-path.md).

Investigate a separate, small Linux-only mechanism before choosing an engine
experiment. A native-only optional preload creates a CPU timer on the owner thread,
targets the same kernel TID with `SIGEV_THREAD_ID`, and records interrupted PC,
monotonic observation time and overrun metadata to fixed bounded storage. It does
not use PMU events, alter engine bytes, install fault handlers, or replace the
Rust runtime's alternate signal stack. It never unwinds, formats, allocates, locks
or blocks from a signal handler. Profiler setup is conditional, error-reporting
and limited to the selected process; absent configuration leaves it disabled.

First use only a small synthetic three-thread control. Compare a collector-free
life, loaded/disarmed life, and armed lives at two distinct fixed intervals. Known
owner CPU regions, owner sleep and I/O wait while helpers are busy, targeted TID,
blocked-signal/overrun behavior and recursive stack use should expose gross timer,
identity, attribution, delivery and signal-interference problems. Record actual
owner/helper placement, bounded process exits and per-thread CPU/wall context.
The preselected timer periods are1000 and1370 microseconds. After those C
controls, one separate armed Rust-std smoke life checks actual runtime alternate-
stack initialization and normal teardown; it is not an engine search or benchmark.
The whole control stage is capped at180s, with20s per synthetic life.

The creator of the measured CPU clock and signal recipient must both be the owner.
Timestamp is signal observation, not expiry. Overruns denote missing events and
must never weight the delivered PC. Store handler-safe records without reentrant
writers; detect buffer overflow and invalid signals. On teardown block the selected
signal, disarm/delete the timer and retain its handler/storage until process exit,
because pending-signal treatment is not a general retirement guarantee. Check
existing signal disposition/mask, startup and final ownership, and preserve errno.
No `SA_NODEFER` or alternate stack is installed. Validity also requires honest
handling of blocked/off-CPU time, signal delivery delay, PIE load bias, library/
unknown PCs, compiler inlining, periodic aliasing and measurement perturbation.

Before running, review source/handler lowering, freeze source and control identities,
expected checks, CPU allocation and deadlines. Use an isolated output directory;
the runner must capture failures and stop without repeating successful lives.
Use the last known coordinator14/helpers6,4 and housekeeping0-3,8-13 arrangement
only after checking actual guest placement. The original host isolation was a
user-reported configuration; a guest check alone cannot re-attest its current state.
Preserve all retained artifacts and raw controls. This synthetic admission provides
no estimate of c242 performance or King qualification.

If controls fail or results are ambiguous, stop this route rather than tuning it
until it appears successful. If controls pass, separately define the smallest
unchanged-c242 observation and its actual wire/placement/overhead checks before
running it. The fallback is the explicitly different, bounded sampled source69
variant described in the critical-path assessment; it cannot claim c242 percentages.
No main adoption, external delivery, 3288-game gate, PGO sweep or release follows.

References: [Linux per-thread timer creation](https://man7.org/linux/man-pages/man2/timer_create.2.html),
[async-signal safety](https://man7.org/linux/man-pages/man7/signal-safety.7.html),
[timer deletion and pending notifications](https://man7.org/linux/man-pages/man2/timer_delete.2.html),
and the [Rust 1.85.1 Unix stack-overflow runtime](https://raw.githubusercontent.com/rust-lang/rust/1.85.1/library/std/src/sys/pal/unix/stack_overflow.rs).
