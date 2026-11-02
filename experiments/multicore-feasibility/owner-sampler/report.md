# Owner-thread sampler control: admission failed

Do not use this 1ms sampler for c242 attribution. In two distinct one-second
owner-only busy phases it delivered250 samples per phase, with748 and754 reported
overruns, against about1000 expected expirations. Most delivered samples reported
three overruns. Those overruns are missing observations; do not assign their PCs
to the samples that were delivered. The predeclared owner-a delivery check failed.
The roughly4ms delivery pattern is an observation, not an established root cause.

The owner-sleep phase delivered zero samples while the two helpers accumulated
about1s CPU each. The forced pending-notification I/O phase recorded one EINTR and
51 overruns. The collector reported no wrong-TID signals, buffer overflow, unexpected
signals, clock errors or handler replacement. These controls support basic targeting
and loss visibility; they do not validate 1ms attribution, unperturbed behavior,
Rust compatibility or the actual engine. No Rook binary or search was run.

The build produced both C artifacts and the Rust smoke image; all three builds
and seven metadata steps exited0. Compiled handler admission found87 instructions,
only `__errno_location` and `clock_gettime` calls, and BIND_NOW. The unloaded,
disarmed and armed-1000 C processes each exited0; the runner then exited1 on the
frozen validity gate. It stopped before the armed-1370 and Rust smoke lives. No
successful life was repeated, no rate was changed and no host setting was modified.
The full stage took13.334s; all owned native PIDs are terminal and housekeeping
affinity was restored.

The independently read raw records and retained c242/profile hashes were checked
after the run. Source pins, actual phase times, PID bindings, the signal-handler
assembly receipt, raw output hashes and the failure remain bound in
[closure.json](closure.json) and the external raw directory. This is an admission
failure of this control, not evidence that all possible owner profilers fail.
The next diagnostic may use a deliberately different instrumented source variant,
with its own attribution and perturbation limits.
