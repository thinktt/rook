# Prospective 10ms synthetic C control — unexecuted source preparation

One fresh collector-free (`unloaded`) life, then one fresh `armed` 10000us life,
using the exact old `control-pie` and `owner-sampler.so` in
`/home/legolas/rook2-experiments/owner-sampler-20261101-01`. Their saved hashes
are respectively `6345d15c6cccd7c495e2066adf50dbe0757b4f8282c8059306294d380c102c25`
and `ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786`.
The old raw result hash `4c58298c68871de4379aacd22f17bbed754dd6610e971572aa5a63018f5776c0`
binds those artifact identities and the saved symbol/ELF text used for PC mapping.
No binary is copied or rebuilt. Old 1ms failure, source, policy and raw records
remain immutable. The initial preparation performed no imports or native work; subsequent parent guarded-import/AST checks passed with zero native launches or affinity mutations. The fresh guest preflight passed separately. Both synthetic controls remain unrun before freeze.

Parent review must precede any execution. If selected, the sole invocation is
`adapter.py --output <fresh-absolute-directory>`; it permits exactly those two
lives, stops on any failure, and has no resume/retry or follow-on path. The parent has selected these two synthetic timer controls after source review;
Rust smoke and engine profiling remain unselected. The
[tick reassessment](../../../docs/research/owner-sampler-tick-reassessment.md)
is motivation, not proof of the kernel mechanism or a new admission result.

The pinned original `owner-sampler/control_runner.py` helper source has SHA256
`ac5c0bbb9f3d9f3a6bc38eef422cbd202a92affd2fe9e7f877bcd9abe023b355`.
The adapter reads/hashes its text once, loads a separate in-memory namespace,
and removes its `main`: the old build/sweep/Rust entry cannot run through this
adapter. Exactly one literal assertion changes from recursive minimum10 to8;
the separate namespace's busy minimum is80 rather than200. Its H is separately
overridden from0–3,8–13 to H8={0,1,8–13}; this is a prospective affinity adaptation,
not a revision of the old result. The original file and 1ms gate are unchanged.
All watcher, join, validation and overhead helper bodies otherwise remain literal.
This narrow adaptation is necessary because the recursive floor is hardcoded,
while the existing analyzer already accepts `interval_us=10000`.

Existing `run_command` owns process groups, WNOWAIT/reaping, kill-on-failure,
bounded streams and receipts; `validate_control`, `validate_sampler`,
`elf_description` and `overhead_summary` are reused. No new watcher is added.
The standalone `internal-split/housekeeping.py` Placement source is pinned to
`4132258a7e016079bd9609636380331e0423d67f4c6bb7450a175c1b22fa976a` and loaded
in its own namespace, without the old common/import chain. Its already authorized
reversible user-owned affinity applies H8 once before both lives. Apply rows,
original PID/TID/startTicks/affinities and leader identities persist in
`placement-apply.json`, including partial apply on error. Restore runs in finally;
its rows or explicit restoration error persist in `placement-restore.json` and
the final result even when control/validation fails. The adapter's own initial
affinity is restored separately. No host/global setting is changed.
If Placement itself raises mid-method, the adapter retains its already collected
local rows from that exact method's traceback plus the error; it does not alter
the helper or claim that an incomplete restoration succeeded.

Both native launches start on14 before preload; the unchanged control verifies
owner14/helpers6,4. The single60s clock starts at main entry, before argument/input
preparation, and covers apply, both lives, validation and restoration. The reused watcher allows20s work/watch per life and up to2s of failure reaping; these are not an extra whole-clock allowance.
Result records original start/deadline/ended monotonic nanoseconds and adapter
PID/startTicks; there is no cap reset or extra life. Original stream/directory/
report limits remain. Guest placement is not host exclusivity. Parent scheduling/
preflight remains external to this file.

The policy is fixed before either life and saved in `plan.json`:

- Busy phases each consume at least950ms owner CPU, deliver at least80 samples,
  retain the original delivery ratio0.5–1.5 and correct-region fraction≥0.5.
- Recursive minimum8; all exact owner/creator/recipient, timer10000000ns readback,
  signal-error, PC/PIE mapping, wrong-TID, overflow and sequence guards remain.
- Owner sleep≤2 samples, owner CPU≤50ms and both helpers≥500ms; original ordinary
  I/O and genuinely pending-notification/EINTR guards remain.
- Nonblocked overruns/sample≤1%, intentional blocked overruns remain required,
  and delivered plus overruns must reconcile with measured owner-CPU expirations
  within the original max(3,1%) margin. Overruns never weight delivered PCs.
- New cadence check uses consecutive notifications wholly inside each busy
  phase: every gap positive, at least95% in6–14ms, and owner CPU/wall≥0.95.
  All gaps are retained. This accepts8/12ms tick-compatible spacing; exact10ms
  delivery is not required. Failure stops the control rather than changing a band.
- Contemporaneous armed/unloaded whole-wall ratio≤1.25 and both useful-work/CPU
  rate ratios≥0.80, using the unchanged helper. Joined CPU ratio is also reported.
  Two finite observations establish only gross perturbation checks.

Every receipt and any failure is retained; original artifact/helper identities
are checked before and after. A C pass establishes only this coarse synthetic
delivery/targeting/overhead admission. It proves neither Rust signal-stack
compatibility, gprofng repair, unchanged-engine attribution nor profiling accuracy.
There is no rate sweep, global setting change, automatic Rust life or engine run.

SIGTERM/SIGINT/SIGHUP enter the same cooperative cleanup path. A force-killed adapter cannot promise lexical affinity restoration; its external owner remains responsible for genuine process cleanup. No signal handler or timer is installed by source checks.
