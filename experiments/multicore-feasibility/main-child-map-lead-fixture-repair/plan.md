# Independent test-fixture repair trial

Both earlier attempts remain failed and immutable. Raw -01 compiled the
original observer test harness, passed six module controls, then overflowed the
seventh debug-test thread; the eighth was unstarted. Raw -02 reused that ELF
with16MiB test-thread stack and failed the seventh control: settled9 versus1.
Neither produced a candidate build or replay. This trial runs all eight controls
afresh under a new clock; it does not complete or extend the expired attempts.
`fixture-repair.json` in the new workspace binds both states, logs, housekeeping,
the prior ELF and test-stack evidence. The saved raw auditor separately verifies
both previous housekeeping restorations.

The only difference among the72 source files is a test-only TT request window
in `src/ordinary/main_child_map_lead_tests.rs`, documented in FIXTURE_REPAIR.md.
Native `Record::consider` returns a stored score only when it cuts off the
request window, even when its flags are Exact. Stored123 inside[-10000,10000]
therefore correctly continued search and produced descendant MAIN activations.
Only the TT fixture Request.upper becomes123; the broad store window, score123
and all settled/result/path/lifecycle assertions remain. No TT or observer
production semantics change. The new source-ready record and preparation must
bind this different test source; old preparation cannot admit it.

The independent trial starts only after parent schedules it following the PGO
lane. No source freeze, test, compiler, engine, profiler or Git operation has
been performed for this setup. Commands below are proposed for that later
schedule, from this setup directory on housekeeping CPUs0-3,8-13.

```text
taskset -c 0-3,8-13 /usr/bin/python3 freeze_source.py
taskset -c 0-3,8-13 /usr/bin/python3 pipeline.py --preparation preparation.json --output /home/legolas/rook2-experiments/main-child-map-lead-fixture-repair-20261101-01
```

The first command is source freeze only. The second owns the fresh900s clock,
exact eight-control stage, generic build, original eight replay lives and
independent raw audit. It retains every failure and has no resumption/retry.
Afterward saved-raw audit may be reissued with `reconcile.py RAW_ROOT` subject
to the frozen auditor's original in-deadline rule. There is no actor, worker,
queue, PGO, retuning, qualification or comparison significance claim.

# MAIN-child / first-map lead diagnostic: proposed measurement setup

This new setup is source only and has not been frozen or executed. Parent review
and scheduling are required before its source freeze or any test/build/replay.
It reuses the existing collector, supervisor, strict wire checker and raw auditor;
there is no new measurement framework.
The observer workspace is
`/home/legolas/rook2-experiments/workspaces/main-child-map-lead-20261101-02`.
Its `source-ready.json` binds the exact69 baseline,72 derivative source files,
the eight focused controls and `MAIN_CHILD_MAP_LEAD.md`. The workspace is not
modified by this setup. Preserve d71, c242/profile1a81 and all previous evidence.

The fixed schedule is original35 followed by original08. For each case run
preserved generic d71, derivative OFF, counters, then timed: eight fresh lives,
one observation per cell, no warmup/repetition, retry, retune, PGO or adoption.
All request `--threads=3 --owner-local-inventory --q-owner-local-inventory`;
the released checker adds its original KingWCR work-clock options. OFF retains
the derivative's inactive seams/code shape; d71 is the source69 generic control.

The first stage runs exactly the eight declared `--lib main_child_map_lead`
controls, with a300s cap and RUST_MIN_STACK=16777216 only in the test-stage
child environment (Cargo forwards it to libtest; Rust test threads use16MiB).
The runner itself must have no RUST_MIN_STACK and RLIMIT_STACK soft8388608;
record/check the unchanged limit at stage and comparator launch boundaries.
Explicitly remove RUST_MIN_STACK from generic build, observer and all life
environments, without changing any limit. These finite inheritance records
are not native post-exec limit measurements. Larger debug-test-thread stacks
do not establish production stack safety; all normal-stack engine replays
must independently pass. Then build one generic ordinary `rook2` with the
existing colors-three build adapter (300s cap). Verify actual verbose rustc
options for library and binary using the epoch checker, source-before/after and
tool hashes, generic x86-64/opt3/ThinLTO/oneCGU/debug1/panic-abort/noPGO. Copy
only the exact `binary_output.path` reported by the builder. Bind that actual
path/hash and the preserved builder's actual path/hash; reject a missing saved
output before starting tests instead of restoring/rebuilding it automatically.

Use one NEW independent900s monotonic pipeline clock, including cleanup/audit, and at
most180s per replay. All output is fresh under
`/home/legolas/rook2-experiments/main-child-map-lead-fixture-repair-20261101-01` (or another
explicitly selected fresh external root). A failed attempt remains immutable;
there is no resume or repeat mechanism in this setup.

Reuse the released strict replay, original pipe tap, ready-before-first-input
gate and direct native wait4 supervisor. Verify actual owner14/helpers6,4,
native identities, named helper TIDs and clean joined exits before accepting a
row. Housekeeping is0-3,8-13; siblings15,7,5 are unassigned by this setup.
Record separate nested observation and pipeline placement/restoration ledgers.
Guest point affinity does not establish continuous guest/host exclusivity.
The bounded fallback reuses the reviewed PID/start-time/process-group cleanup;
its snapshot cannot certify continuous descendant ownership. Any missing close
receipt or failed cleanup invalidates the affected pipeline.

Cold controls are `ROOK2_MAIN_CHILD_MAP_LEAD_MODE=off|counters|timed` and
`ROOK2_MAIN_CHILD_MAP_LEAD_REPORT=<fresh absolute per-life path>`; no observer
environment is supplied to d71. Every life retains its existing `colors.json`.
The observer report is `main-child-map-lead.json`, outside wire stdout/stderr.
The report is created only on normal quit. Keep raw Node/native stdout/stderr,
stdin capture, ready/gate/native receipts, launch declarations and exact hashes.
The pinned tap captures write() setup/go, not end(data) quit; the original
checker and complete native output/exit independently check shutdown.

Reparse all original ordered posts/PV/move/work for each of the eight lives.
For each case require the derivative OFF/counters/timed native outcomes,
including final N/R, to agree exactly. Preserved d71 has no final-N/R observer:
do not claim its final N/R was independently recounted. Historical08 census
N614127/R20903 came from another instrumented image and is not a hard authority
for this trial. Single-cell wall/CPU/RSS comparisons are descriptive only.

The observer's owned linear activation pairs one MAIN first attempt with its
own first scratch-None ensure and actual map builder. Sampling is every256th
ordinary-bound first attempt, not a different frame's next event. Zero-demand
selections contribute zero benefit and no invented L/M pair. Q, retries,
frontier skips and return/error reasons retain separate counts. Source proof
and the eight controls establish pairing/domain assurance; wire events do not
independently recount the internal census or reconstruct timestamps.

Require clean initialized/closed/valid state, owner TID, zero sticky errors and
in-flight tickets, expected default features, complete count partitions,
retirements and error arrays. Check64-bin distribution counts/min/max/sums,
64x64 joint lead-row/map-column marginals, minimum-bin histograms, and
`sum(Lpre)=sum(child)+sum(Lowned)`. Retain rejected selected demands explicitly;
do not reclassify them as no-demand zeroes. Raw bracket calibration is reported
without subtraction. Report counts/reasons, Lpre/Lowned/map/min distributions,
both joint histograms, native Position/map sizes and all lifecycle evidence.

Report256 times each *actual paired min sum*, with no-demand contribution0,
as an optimistic observed-policy indicator. It assumes zero publication,
reconstruction, pickup, backlog, output-copy and retirement cost and equal
local/remote map service. It is neither a c242 time/bound nor a readiness rate,
READY-only saving, uncertainty estimate or speedup prediction. Lpre starts
before child construction; it does not price an admitted transition mirror.
Physical source/layout/inlining, clocks, fixed-stride aliasing, interruptions,
counter traffic and readiness-sensitive inventory hooks may alter the observed
spans/distribution. No actor, queue or new search work is implemented here.

After review/freeze, the CLI is:

```text
/usr/bin/python3 pipeline.py --preparation preparation.json --output FRESH_EXTERNAL_ROOT
/usr/bin/python3 reconcile.py FRESH_EXTERNAL_ROOT
```

The frozen preparation schema is
`rook2-main-child-map-lead-preparation-v1`: candidate/control crate and source
maps, declared changes/additions, focused8 test contract, cases/modes/options,
900/180s limits, protected artifacts, and input/reused-evidence hash maps.
Bind all setup code (including the future reviewed freeze script), this plan,
policy, source-ready/proof, released replay inputs/tools and saved generic build
evidence. Source freezing does not authorize a compiler, engine or profiler run.
