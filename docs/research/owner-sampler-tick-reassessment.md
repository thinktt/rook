# Owner sampler: evidence for a slower control period

2026-11-03, imp2, following an independent Sol source/metadata review. The initial reassessment was source/metadata only. The subsequent synthetic10ms
control below is a separate executed admission; it does not revise the failed1ms
result. No engine has been sampled.

The historical [1ms control](../../experiments/multicore-feasibility/owner-sampler/report.md)
remains failed. Each owner-CPU phase lasted about1.00001s but delivered250 samples,
with748/754 reported overruns. Missing expirations have no observed PC and must
never weight the PCs that arrived. Owner sleep produced no samples while its two
helpers consumed about1 CPU second each, supporting the intended thread targeting.

New metadata makes a distinct explanation plausible. The configuration matching
the running6.12.107+deb13-cloud-amd64 kernel explicitly has CONFIG_HZ=250,
CONFIG_HIGH_RES_TIMERS=y and CONFIG_POSIX_CPU_TIMERS_TASK_WORK=y. This is not an
inference from CLK_TCK. The sampler created CLOCK_THREAD_CPUTIME_ID on owner
TID10943 and targeted that same TID with SIGEV_THREAD_ID. Requested and read-back
intervals both remain1,000,000ns. Observed deliveries were about4ms apart,
predominantly with si_overrun=3. This strongly fits tick-batched expiry/delivery;
it does not establish that timer_settime rounded the stored interval or prove the
kernel's precise checking path. Clock precision and delivery cadence differ.

The existing collector is a process-local optional preload; it does not require
rewriting Rook bytes. Its original control also built a Rust smoke executable,
but that life was never reached. Current evidence therefore admits neither
unchanged-Rook attribution nor Rust signal/alternate-stack compatibility.

One worthwhile later discriminator is a fresh synthetic10ms owner-CPU timer
control, above the observed4ms cadence, with counts, overruns, targeting and
interarrival criteria declared before execution. Reuse unchanged collector/control
bytes if their identities still match. Stop on failure; no interval sweep or
profiling follows automatically. A passing C control would still require the
previously unexecuted Rust runtime control before any engine observation.

This does not repair gprofng. Its separate zero-period warning/zero-sample control
cannot be explained or admitted by the250Hz observation alone. No PMU permission,
host setting, installed software or global security configuration was changed.

A follow-up source/artifact read found that the old46,184-byte control-pie and
50,664-byte sampler library already accept a10,000us request without rebuilding.
Their saved hashes are6345d15c6cccd7c495e2066adf50dbe0757b4f8282c8059306294d380c102c25
and ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786.
The existing analyzer's hard floors are rate-specific:200 busy samples cannot
fit a1s/10ms phase, and10 recursive samples is a boundary-sensitive minimum for
100ms/10ms. A separate prospective policy could use80/8 while preserving all
targeting, readback, loss and expiration-accounting rules and reporting actual
gaps (8/12ms is compatible with the hypothesis). This is not a new pass or a
revision of1ms evidence. One armed life could admit delivery only; fresh overhead
would need a contemporaneous control. Rust and engine attribution stay unselected.

Evidence: running-kernel configuration at
[/boot/config-6.12.107+deb13-cloud-amd64](/boot/config-6.12.107+deb13-cloud-amd64),
the [collector/control setup](../../experiments/multicore-feasibility/owner-sampler/plan.md),
and original [phase endpoints](/home/legolas/rook2-experiments/owner-sampler-20261101-01/armed-1000/stdout.txt)
and [raw notifications](/home/legolas/rook2-experiments/owner-sampler-20261101-01/armed-1000/samples.jsonl).

The later [two-life10ms C control](../../experiments/multicore-feasibility/owner-sampler-10ms-control/report.md)
passes on the retained artifacts without rebuilding: collector-free then armed,
7.184s within60s. Both one-second busy phases deliver100 samples, with no
nonblocked overruns and all within-phase gaps in the prospective6–14ms band.
Fourteen overruns are confined to intentional masking tests and never weight PCs;
negative sleep/I/O, actual owner/creator/recipient, mapping, recursion, pending
notification/EINTR and gross contemporaneous overhead checks pass. All processes
exit and H8 affinity is restored before release. This admits the coarse C route
only. The subsequent [single retained Rust smoke](../../experiments/multicore-feasibility/owner-sampler-10ms-rust-smoke/report.md)
passes in0.439/60s:29 samples,28 in the main ELF, zero overruns/errors and normal
exit. Owner/helper alternate stacks are distinct8192-byte allocations on CPU14;
all3 recorded PID/TIDs exit and H8 is restored. This covers the existing
panic=abort Rust runtime's initialization and normal teardown, not unwinding,
stack overflow, profiling accuracy or exact-engine compatibility. The [subsequent six-life exact-Rook observation](../../experiments/multicore-feasibility/owner-sampler-rook-observation/report.md)
then passes:70 original posts and594 whole-armed-owner samples, zero missing
overruns/errors, all native and tool waits0 in14.516/600s. Native-only preload
and actual DSO/role/env gating preserve unloaded supervisors and unchanged4c6
bytes. All42 owned PIDs/TIDs are gone/H8 restored before release. This remains
three-case macro-projection evidence, not universal engine safety or search-only
component timing. A [separate saved inline-context pass](owner-sampler-rook-attribution.md)
resolves132/594 samples into completion-wait code, including all114 generic
comparison samples. It adds no engine run and does not turn the remaining main
PCs into exposed-work or critical-path fractions.
