# Owner sampler: evidence for a slower control period

2026-11-03, imp2, following an independent Sol source/metadata review. No timer,
sampler, engine or profiling probe was run for this reassessment. The current
paired own-PGO stream remains the only native job.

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

Evidence: running-kernel configuration at
[/boot/config-6.12.107+deb13-cloud-amd64](/boot/config-6.12.107+deb13-cloud-amd64),
the [collector/control setup](../../experiments/multicore-feasibility/owner-sampler/plan.md),
and original [phase endpoints](/home/legolas/rook2-experiments/owner-sampler-20261101-01/armed-1000/stdout.txt)
and [raw notifications](/home/legolas/rook2-experiments/owner-sampler-20261101-01/armed-1000/samples.jsonl).
