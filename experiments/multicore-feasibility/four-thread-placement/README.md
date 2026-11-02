# Four-thread external placement adapter (source only)

Write ownership: only this NEW directory. All old placement/wire/accounting tools
remain frozen. This agent has performed source/metadata work only; the parent
separately ran the controls identified below. Current source helpers and the
prospective four-thread window both use H0,1,8-13. No engine, build, Git, binutils
or freeze operation was part of this preparation.

Files:

- `account_threads.py`: narrow source adapter of frozen
  `../colors-three/account_threads.py`, guarded by its existing frozen SHA256
  `ba8e5aa5b0e526b6a9cb6ea3a9e63bad1449422ae61decb817ed11bca0b6f478`.
- `placement_gate.mjs`: matching3/4 first-input role/name check, same ready/gate
  JSON schemas and first-write digest protocol.
- `tap_wire.mjs`: loads this gate and the unchanged released wire tap.
- `controls.py`: ten pure controls, passed once under the parent.
- `collect.py`, `audit.py`: bounded single-life collection and independent raw
  replay/placement audit, with separate ownership and cold-report checks.
- `map_report.py`, `map_report_controls.py`: prototype report and mandatory
  campaign exact N/R parity checks, plus seven proposed pure controls.

Both control3 and candidate4 supervisors must inherit exactly
`H={0,1,8,9,10,11,12,13}`. The old H is deliberately rejected at native launch.
Worker CPU2 and sibling3 are excluded from H; owner/helper siblings15/7/5 remain
unassigned. Child pre-exec native masks are exactly3:`{4,6,14}` and
4:`{2,4,6,14}`. Linux child affinity can expand within the actual cgroup cpuset;
no requirement is made that target CPUs occur in inherited H. A clipped/denied
mask fails inside the child before exec. Apply/restore housekeeping externally
with the existing helper and the same new H for both configurations. No global
or host isolation/security settings are changed.

Before first protocol input, actual roles are:

| Role | Identity | Singleton CPU |
|---|---|---:|
| owner | native process leader TID==PID, recorded actual comm |14|
| white | unique exact `rook2-eval-whit` |6|
| black | unique exact `rook2-eval-blac` |4|
| map (candidate4 only) | unique exact `rook2-map-child` |2|

Owner comm varies with the exact image filename, so the owner is identified by
native leader PID; helper roles use unique exact Linux comm names across all
TIDs. Reserved helper names cannot be the owner's comm. Numeric/TID creation
order is only a receipt formatting order and never determines CPU assignment.
Wrong count, missing/duplicate/unknown names never release input; incomplete
startup naming can settle only inside the inherited10-second startup deadline.
The Python adapter checks the complete names before any affinity mutation, pins
by role, resnapshots tasks/names, and checks exact singleton masks. Any changed
snapshot or affinity operation failure aborts placement. The JS gate independently
checks all identities/names/masks, count, pre-exec mask and process group before
forwarding the first byte. It retains the existing12-second first-input cap.

**Eager-thread seam:** the parent prototype must spawn one retained map thread
with `std::thread::Builder` name exactly `rook2-map-child` (15bytes, no Linux comm
truncation), before returning to the input wait and before the external placement
gate can complete. It must stay alive while parked and join on normal shutdown.
Creating it only after a Search/go input cannot pass this gate. No map job or
canonical state need be published before input. The engine flag/lifecycle is
parent-owned; this adapter does not invent it or change engine source.

`--thread-budget` describes actual OS TIDs:3 or4. It does not assume engine
`--threads=4` exists. The source-ready prototype explicitly uses `--threads=4
--experimental-actual-child-map` to add the worker while its color component
remains3. Prototype3 uses `--threads=3`; retained d71 requests no cold map report. Both configurations request the existing inventory flags as the
parent experiment specifies. Old epoch/color audit helpers hardcode H10 and
maximum3 or numeric helper order; they must not be used unchanged to admit4.
Parent collection should bind `validate_snapshot(...)`/the new role contract in
its independent native/placement audit, and validate the unchanged color report
as evaluator3 rather than pretending there are4 color workers. The minimal
single-life collector and its ownership/audit controls are described in
[integration-plan.md](integration-plan.md).

The original fork/exec pipes, signal forwarding, failure-only native kill before
wait4 reaping, direct wait4 CPU/user/system/wall/RSS/fault/context-switch receipt,
exit propagation, report file policy and before/after image hashes remain the
frozen body. Receipt schemas stay `rook2-native-wait4-v1`,
`rook2-external-placement-ready-v1`, and `rook2-placement-input-gate-v1`.
`launcher_sha256` names this adapter; parent freeze must additionally pin its
frozen dependency, JS gate and unchanged released tap. No numerical CPU/RSS
projection is substituted, and no process-group killer or process probe loop is
added beyond the original finite startup placement. Point placement is not a
continuous host-exclusivity or scheduler-interference claim.

Parent integration paths: supervisor is `account_threads.py`; Node `--import`
uses `tools/tap_wire.mjs` for collector/full-stream audit integration. Existing external config/argv protocol is unchanged:

```
/usr/bin/python3 NEW/account_threads.py --engine ABS_IMAGE --record ABS_NATIVE_JSON --known-single-process --thread-budget 3 ENGINE_ARGS
/usr/bin/python3 NEW/account_threads.py --engine ABS_IMAGE --record ABS_NATIVE_JSON --known-single-process --thread-budget 4 ENGINE_ARGS
```

Launch each through the existing detached-session tap/supervisor protocol on new
H, not as an unowned shell child. No executable/native control is run here.

The ten source-level controls passed once under the parent, exact selectors
under `PlacementControls` (`python3 controls.py -v`):

1. `test_control3_uses_names_when_helper_tid_order_is_reversed`.
2. `test_candidate4_uses_names_with_map_tid_between_color_tids`.
3. `test_missing_duplicate_unexpected_or_reserved_names_fail`.
4. `test_owner_and_task_name_keys_are_exact`.
5. `test_role_specific_wrong_affinity_fails`.
6. `test_cpu2_and_sibling3_are_out_of_housekeeping`.
7. `test_clipped_preexec_mask_fails_before_exec` (pure mask validation).
8. `test_unadmitted_name_set_changes_no_affinity` (all OS methods mocked).
9. `test_name_change_during_pinning_fails` (all OS methods mocked).
10. `test_frozen_body_adapts_without_invoking_it` (compile/admit only, no fork).

Prospective native controls, parent-owned and not executed/authorized by this
source task: one finite control3 and candidate4 startup/normal-exit smoke through
the real gate, proving actual names/masks/first-byte chronology and clean wait4;
wrong/missing/duplicate-role candidate fixtures must produce no ready/input-gate
release and fail with preserved native receipts. A clipped pre-exec cpuset/mask
must fail before exec; an abnormal native exit must retain real wait status/CPU/
RSS and propagate failure. Do not alter global cpusets to create this control;
use a scoped existing test seam or mocked pre-exec check, or leave it unrun and
report the limit. A real full Search/oracle trial remains a separately frozen
parent plan, not part of this adapter task.

Implemented integration and ownership controls are described in [integration-plan.md](integration-plan.md). Use `tools/tap_wire.mjs` for the unchanged full-stream auditor ROOT/tools contract. The original ten role controls, six ownership controls and synthetic Node-SIGKILL
fault probe passed separately under the parent. The five audit and seven report
controls are source-ready for separate parent execution; no Rook life is implied.
