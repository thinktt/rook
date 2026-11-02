# Fixed actual-Search TT read-prefetch screen

Source-only preparation, November1 2026. Parent reviewed the final derivative;
native work must wait for the separate regular12 quiet-window release. This is
a generic Search screen, not a new retained leader or a qualification.

The isolated crate is
`/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01`.
The source owner changed only `src/bin/rook2.rs`, `src/engine.rs`,
`src/ordinary.rs`, `src/remembered.rs`, `src/session.rs` and added
`src/ordinary/tt_prefetch_tests.rs` to the retained69-file source.
This setup owns only this new experiment directory. Neither the setup nor its
freeze edits the crate, prior experiment files, c242 image or profile.

The default-off `--tt-prefetch` issues two x86 read-T0 hints to byte offsets0/47
of the live TT group for the already-created actual MAIN child, before history
push and the original ordinary recursion. The authoritative child handoff gate
is repeated; direct IIO, Q, mate, null and retry sites have no added hook. An
actual MAIN frame dynamically reached inside IIO still uses the MAIN hook.
No TT value is read by the hint operation; ordinary probe/store/ordering/stop
remain authoritative. `branch-transactions` and non-x86 builds issue no hints.

The fixed cases are original `profile-35`, `profile-08`, `profile-43`. The six
cells are preserved generic d71 inline1/owner3 and one new generic image in
off1/on1/off3/on3. Every cell uses `--owner-local-inventory` and
`--q-owner-local-inventory`; only on1/on3 add `--tt-prefetch`. Every case receives
one warmup/cell in the listed order and three measured rounds, rotating the
cell order left by0/1/2:72 lives,18 warmups,54 measurements. There is no idle
rerun, sweep, PGO, retry, continuation, qualification or gain threshold.

Runner/helper mask H is `{0,1,2,3,8,9,10,11,12,13}`. Search coordinator is14;
owner3 white/black helpers are6/4; siblings15/7/5 stay idle. Actual external
placement and thread identities must pass before first replay input. Do not
require14/6/4 in the runner's inherited H mask: child affinity may expand within
the actual cgroup cpuset, and the existing placement supervisor fails closed.
The reused housekeeping helper applies H before each stage/life and restores
recorded task masks afterward, with PID/TID/start-time identities preserved.
No host/global isolation or privileged settings are changed.

One1800-second monotonic deadline begins at pipeline entry and bounds all
focused checks, one generic build, lowering admission, cold controls,72 lives,
raw audit and restoration. Each replay has a180-second deadline,8MiB wire
and comparator stdout caps and1MiB comparator stderr cap. Pipeline stages have
64MiB stdout/stderr caps and at most300 seconds for each test/build,60 seconds
for lowering/audit and45 seconds for cold controls, clipped to the original
deadline. There are no automatic retries or replacement lives. Failures and
all commands/outputs are kept in the fresh external raw directory. SIGINT or
SIGTERM invokes the existing failure-only identity-checked group cleanup;
normal stages/native lives are joined by their direct parent. The initial
receipt records runner PID and `/proc/self/stat` start-time ticks for STOP.

Two `cargo test --lib ... tt_prefetch -- --test-threads=1` rows run the exact
seven newly supplied tests, default and `branch-transactions`,14 executions.
The feature row is a bounded relevant fallback subset of broader existing
controls: all seven new TT controls, not the full existing feature suite.
Existing inventory/color/transport checks are reused through preserved evidence
and unchanged source pins. Finite startup checks verify the option and both
thread budgets. Tests are not timing observations.

One build uses the preserved generic Rust/LLVM recipe through the existing
adapter: target x86-64, opt3, ThinLTO, oneCGU, panicabort, debug1, no PGO. The
candidate and d71 receipts must match toolchain/effective options, preserve
before/after source/tool hashes, and bind the exact copied candidate bytes.
The actual optimized image is disassembled once before lives. Hints in real
ordinary `visit_ordinary_impl` bodies must be read `prefetcht0` memory operands,
with a nonzero even count per admitted instantiation. Unrelated prefetch sites
are reported separately and do not by themselves fail admission. Full
body contexts, nm symbols, tool hashes and raw disassembly are retained. Cloned
inline sites may give multiple pairs; register syntax is unconstrained. Pinned
source establishes group endpoint provenance; this check establishes lowering,
not dynamic execution frequency or cache geometry. Absent/unexplained lowering
stops before lives; the parent can inspect the saved alternate shape. No native
lives are repeated to repair an admission failure.

The collector reuses the original strict replay-check, native wait4 supervisor,
input gate, wire tap and comparator. `reconcile.py` independently reparses all
saved raw streams using the existing full-stream auditor: ordered posts/PV,
selected move and logical N/R must match the original oracle; native PIDs,
thread masks/names, input gates, exact argv/images, clean exit/join, raw hashes,
readiness reports and housekeeping restoration must reconcile. No idle code is
called. Source, tool, protected image/profile and raw inputs are rehashed after
collection and final audit. Protected retained artifacts are never replaced.

Descriptive output includes per-case ranges/medians and summed case medians for
Search wall, whole-life CPU/wall, non-Search wall and RSS. on/off ratios estimate
the flag effect within one image; off/preserved ratios disclose layout drift.
The screen has three observations/cell and no cache-hit or issued-hint census.
Generic results are not c242 timing, a proof of latency hiding, a significance
claim or an optimization/adoption threshold.

After the parent has reviewed final source/setup, the source-only freeze is:

```
/usr/bin/python3 experiments/multicore-feasibility/tt-prefetch/freeze_source.py --reviewed-source
```

After the quiet window is explicitly released, the parent may run once from the
repository root, using a fresh output directory:

```
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/tt-prefetch/pipeline.py --preparation experiments/multicore-feasibility/tt-prefetch/preparation.json --output /home/legolas/rook2-experiments/tt-prefetch-20261101-01
```

Standalone source/raw review CLI is `reconcile.py RAW --output FRESH_JSON`.
It creates no engine but requires the recorded1800-second clock still open;
terminal reconciliation is already performed inside the pipeline. A later
historical re-audit would need an explicitly scoped clock-policy change, not
silently reset the experimental deadline.
