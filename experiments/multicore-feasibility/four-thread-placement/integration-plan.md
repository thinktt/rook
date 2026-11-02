# Minimal3/4-thread lifetime integration

Source-only implementation; no new control, kernel probe, engine, build, Git or
binutils execution by this agent. The parent separately ran the original ten
pure placement controls once and reported all passing at
`/home/legolas/rook2-experiments/four-thread-placement-pure-controls-20261102-01/receipt.json`.
Their pinned `account_threads.py` and `controls.py` bytes remain unchanged.
Earlier source commands used0-3,8-13; current commands use0,1,8-13 as directed
for the corrected four-thread focused compile/test quiet window.

## Concrete reused seams and gap

`epoch-colors/collect.py::run_lifetime` launches one Node comparator session,
uses `child.poll()` (which reaps it), and asserts nonzero exits outside its cleanup
try. `tools/compare_ordinary.py::stop_owned` snapshots only current Node children,
TERM-signals them and returns once Node exits. A detached supervisor/native can
survive. `owner-phases/pipeline.py::cleanup_stage` adds start-time witnesses and a
bounded late tree snapshot, but cannot discover/reap a group already orphaned
before that snapshot.

`tt-prefetch-behavior/{short,regular12}/run.py` already supplies the process-local
Linux child-subreaper and TERM3/KILL5 pattern. Its `ownedGroups` records stage
PGIDs only; gate-replay async sessions are not detached, while released
`conformance/profiling/replay-check.mjs:30` explicitly spawns the placement
supervisor `detached:true`. Therefore the behavioral primitives are reusable,
but its stage-group registry alone does not close this profiling gap. A
nonblocking orphan reap cannot terminate a still-live detached child.

## Implemented small integration

`collect.py` owns exactly one original replay life in a fresh process. It requires
new H8=`0,1,8-13`, creates one fresh raw directory, records exact image/command/
source/tool identities and launches the same Node replay through
`tools/tap_wire.mjs`. There is no training/build/idle/retry or general collector.
The caller supplies the separately reviewed engine bytes/flags, case and actual
thread budget3/4. Both inventory hooks are parent-plan inputs. `--thread-budget4` is actual OS
thread count; the source-ready prototype explicitly requests `--threads=4
--experimental-actual-child-map` while retaining the color component at3.

`ownership.py` reuses the behavioral local subreaper and3+5-second phases. It
requires no initial children and launches only one Node tree. It observes its
Node child using `waitid(...WNOWAIT)`, never `poll()`/early reap. New direct
children adopted after Node death can only belong to that exclusive lifetime,
including a supervisor/native orphaned before a ready file or PID journal.
No global `/proc` scan or late-discovery-only dependency is used.

Failure first TERM-signals the owned Node, then any adopted own supervisor/native;
ignored TERM escalates within the same bounded phase to KILL. All signals target
only direct **unreaped owned PIDs**, verifying parent/start-time identity. No
cached numeric `killpg` is used after a group leader can be reaped. Reparented
natives are collected on the next bounded sweep. Exact `wait4` rows account for
adopted processes; the Node's real return status is retained. The process-local
subreaper flag is restored only after all owned children are reaped. Failure to
reap by the cap is explicitly incomplete/unresolved, never successful cleanup.
The mechanism must run in the actual single-life owner, not rely on an outer
subreaper or allow unrelated concurrent children.

Normal native wait4/CPU/RSS/image/exit receipts still come from the untouched
frozen supervisor body. Failure emergency waits are a separate `cleanup.json`;
they never replace missing/partial `native.json` or become timing evidence.
The lifetime limit is10..180 seconds, default180, with8 seconds reserved for
TERM3/KILL5. Repeated external TERM/INT during cleanup is recorded without
interrupting cleanup. An external SIGKILL of the collector itself or an OS
unkillable task cannot be promised a normal close; unresolved status is a failure.

`placement_gate.mjs` now TERM-signals the still-live ChildProcess on missing-pipe,
JSON/identity/name/mask/chronology/first-write errors and rethrows the original
error. This encourages the existing supervisor to forward/reap/write its real
receipt. It is not the sole cleanup mechanism; Node SIGKILL still bypasses it.
The released tap records attempted bytes outside the inner gate: a rejected
input may exist in `wire/stdin.raw`. A negative control must establish no gate
release and no engine-side received input, not assume the attempted raw capture
must be empty.

`audit.py` narrowly adapts the frozen epoch native and placement auditors: H8,
pre-exec3:`4,6,14`/4:`2,4,6,14`, complete names/tasks and exact singleton CPU
roles via `validate_snapshot`. It removes only the old numeric helper-order
assertion; all native argv/image/hash/wait4/CPU/RSS/exit/ready/gate checks remain.
Both native3 and4 validate the unchanged color reporter as **evaluator3**.
The original full-stream `lifetime` auditor is reused with new ACCOUNT and
ROOT pointing here. The additional conventional `tools/tap_wire.mjs` path keeps
its exact launch assertion intact. Original stdin/stdout/stderr/posts/PV/move/N/R,
Search boundaries and raw hash checks remain. Parent aggregation can call this
same single-life saved auditor; it must not use the frozen H10/maximum3 validator.

## Controls supplied, not run by this agent

`ownership_controls.py` has six pure mocked selectors under `OwnershipControls`:

- `test_node_sigkill_after_spawn_before_ready_adopts_detached_supervisor`;
- `test_node_sigkill_with_already_reaped_supervisor_reaps_native`;
- `test_ignored_term_kills_node_then_adopted_supervisor_and_native`;
- `test_recycled_or_nonchild_identity_is_never_signaled`;
- `test_normal_completion_retains_real_wait_and_never_signals`;
- `test_preexisting_child_rejects_before_subreaper_or_spawn`.

`audit_controls.py` has five pure mocked selectors under `NativeAuditControls`:

- `test_h8_control3_accepts_reversed_color_tid_order`;
- `test_h8_candidate4_accepts_map_tid_between_colors`;
- `test_old_h10_is_rejected`;
- `test_map_wrong_cpu_or_duplicate_name_is_rejected`;
- `test_actual_exit_and_real_cpu_fields_are_not_relaxed`.

Remaining proposed pure command (run later from this directory; the six
ownership controls have already passed separately under the parent):

```
taskset -c 0-1,8-13 /usr/bin/python3 -B -m unittest audit_controls map_report_controls -v
```

`ownership_fault_probe.py` is an explicit12-second kernel fault control,
subsequently passed once under the parent as recorded below:
real Node spawns a detached Python supervisor and one parked child, both ignoring
TERM. No ready/input-gate is ever produced. It SIGKILLs Node after both spawns,
then requires actual subreaper adoption, KILL escalation and exact reaping of all
three PIDs, truthful statuses and no survivors. It runs no Rook/build/profile.
It still creates real processes and requires a separately reviewed quiet window:

```
taskset -c 0-1,8-13 /usr/bin/python3 ownership_fault_probe.py --output /home/legolas/rook2-experiments/four-thread-ownership-fault-20261102-01
```

Still-required parent integration negatives before measurement: malformed ready,
missing/duplicate/wrong role/mask, gate error before first write, Node nonzero exit
and SIGKILL before ready, and supervisor/native abnormal exit. Require no admitted
input/performance row, bounded terminal own-tree cleanup and preserved real
failure receipts. Pure mocks cover logic, not actual kernel adoption or future
engine startup/lifecycle; the explicit kernel fault control tests that gap.

## Parent CLI after source/control review

All commands below are prospective and unexecuted. Run housekeeping.apply(H8)
for the whole parent window and restore it afterward. Both control3/candidate4
use the same H8; current source-only preparation also stays on H8.

```
taskset -c 0-1,8-13 /usr/bin/python3 collect.py --engine ABS_IMAGE --expected-sha256 HEX --output FRESH_RAW --case profile-08 --thread-budget 3 -- --threads=3 --owner-local-inventory --q-owner-local-inventory
taskset -c 0-1,8-13 /usr/bin/python3 collect.py --engine ABS_PROTO_IMAGE --expected-sha256 HEX --output PROTO3_RAW --case profile-08 --thread-budget 3 --actual-child-map-report -- --threads=3 --owner-local-inventory --q-owner-local-inventory
taskset -c 0-1,8-13 /usr/bin/python3 collect.py --engine ABS_PROTO_IMAGE --expected-sha256 HEX --output PROTO4_RAW --case profile-08 --thread-budget 4 --actual-child-map-report -- --threads=4 --experimental-actual-child-map --owner-local-inventory --q-owner-local-inventory
taskset -c 0-1,8-13 /usr/bin/python3 audit.py FRESH_RAW --output FRESH_SAVED_AUDIT_JSON
```

The last command is saved-data-only and forbids subprocess creation. Successful
collection already invokes the same independent raw-reparse function inline;
a parent campaign should additionally run its standalone form or equivalent
saved-data aggregation without another native life. No live trial or freeze is
performed by this source task.


## Explicit cold report and campaign-level exact work gate

`collect.py --actual-child-map-report` is an explicit opt-in for prototype3/4,
never retained d71. It sets only the fresh absolute
`ROOK2_ACTUAL_CHILD_MAP_REPORT=RAW/actual-child-map.json` after stripping inherited
ROOK2 variables. `environment.json` and its input hash bind that env/path separately
from the original launch/wait4/wire receipt domains. The report's hash/payload
is a separate row field, leaving the original six raw SHA entries and profileEnv
shape unchanged. Missing/partial/symlink/oversized report or early fatal return
cannot be accepted. No report means no invented disabled prototype or N/R values.

The schema is `rook2-actual-child-map-v1` from the source-ready Sync repair
`actual-child-map-20261101-02/source-ready.json`, SHA
`8317655839b9c987022a40c08a1ce2716175e5623af162f8771b0c085bfc0bdf`.
This binding records source provenance, not a claim that the source was compiled
or qualified by this agent. Parent source review/build admission remains required.
The failed -01 Sync compile/source are preserved by its separate repair record.

Prototype3 must have exactly schema/enabled:false/owner_pid/native_work:{N,R};
owner_pid matches the actual native PID and both work counters are typed u64.
Prototype4 additionally requires enabled/valid/closed true,errors0,outstanding0,
requested/configured4,position160B/map128B,helper_name rook2-map-child and the
same helper TID/CPU2/singleton mask seen by the name gate. Counter identities:

- eligible=submitted+busy;
- submitted=completed=used+discarded;
- submitted=demand_ready+demand_late+no_map+supplied;
- worker_started=worker_completed=completed;
- used=demand_ready;max_outstanding<=1 and consistent with any submission.

All counters are typed u64; exact schema keys prevent silent field drift. Color
readiness remains component3, independently of actual total4.

Optional paired `--expect-n N --expect-r R` verifies a separately supplied exact
ledger, without passing it to the engine. The released oracle's rounded work
posts cannot supply an exact N/R reference, so absence of these options is never
claimed as reference parity. The single-life audit reports typed owner N/R,
`explicitNativeWorkReferenceVerified`, and campaign acceptance pending.

**Mandatory campaign acceptance:** the parent saved-data campaign auditor must
call `map_report.validate_campaign_work(life_audits, expected_cases)` before
accepting any result. It requires prototype3 and4 for every prospectively selected
case, the same prototype image, and exact N/R equality for all same-case lives,
regardless of whether4 ran before3. Retained no-report3 lives remain separate.
The helper returns `campaignNativeWorkParityVerified:true` only after this check;
individual audits always leave that bit false. This necessary gate supplements
rather than replaces the campaign's schedule/full-oracle/placement/hash audit.

`map_report_controls.py` supplies seven further unrun pure controls: exact disabled3
schema/typed ledger; enabled4 retirement/count/helper/expected-ledger checks;
wrong lifecycle/count/helper/owner/size rejection; retained no-report separation;
requested path/env/hash/schema binding;4-before3 same-case parity; and mismatch/
missing-peer/mixed-image rejection. No live job, profile or raw evidence is changed.


The parent subsequently reported the six pure ownership controls passing at
`/home/legolas/rook2-experiments/four-thread-ownership-pure-controls-20261102-01/receipt.json`
and the real synthetic Node-SIGKILL control passing with all three PIDs reaped at
`/home/legolas/rook2-experiments/four-thread-ownership-fault-20261102-01/result.json`.
`ownership.py`, `ownership_controls.py` and `ownership_fault_probe.py` have remained
unchanged since those results and must be bound with those receipts by the later
campaign setup. No Rook life was part of those ownership controls.
