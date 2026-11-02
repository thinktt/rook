# Cache-peer4 admission: original attempt incomplete

The original 900 s attempt failed before its first search. It supplies 38 passing
focused executions and one successfully compiled generic image, admitted later
from saved files. It supplies no search or idle observations, timings, CPU/serial
drift/RSS comparison, performance conclusion or completed benchmark. The saved
admission and terminal reparse occurred after the original deadline. None of the
three failed pipeline records is relabeled successful.

| Attempt | Retained result |
|---|---|
|01 / source-v1|Worker 8, evaluator 9 and branch 2 passed; child-preparation compilation failed E0599 on a stale test fixture's SearchHistory.clone. Zero child tests or engine lives.|
|02 / source-v2|Those 19 passes reused; independent history construction exposed stale fixture equality requiring absent PartialEq/Debug (E0369/E0277). Zero new test executions or engine lives.|
|03 / source-v3|Exact cfg-child history snapshots repaired equality without production derives or weaker checks. Remaining 19 controls passed;38 accepted executions total. Actual Cargo release build succeeded. Frozen helper then exited1 because its subprocess imported common01 and rejected the actual source03 identity. Zero engine lives.|

The two source repairs affect only the cfg(test && child-preparation) history
fixture and exact private-state snapshot accessor. The default/branch effective
bodies and every production body remain unchanged, supporting reuse of the 19
accepted executions. All original snapshots, manifests, patches, failed streams,
receipts, nine frozen tools and earlier continuation adapters remain intact.
There were 15 Cargo test invocations, two compile failures, 38 passing test-function
executions and one actual generic build. No successful search was repeated.

The retained image is
`42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5`.
[Saved-image admission](/home/legolas/rook2-experiments/full-cache-peer-four-20261102-03/saved-image-admission.json) independently
verifies the actual 75-file source03 before/after/archive, Cargo/rustc commands,
empty features, generic x86-64 target, toolchain and output. The original receipt
still records source01 in baselineBefore/After; actual --crate and source snapshots
are source03. That discrepancy and original adapter exit1 remain visible.

All real compiler settings match the preserved fa49 generic recipe: opt-level 3,
codegen-units 1, debuginfo 1, panic=abort, thin LTO for the binary, linker-plugin-LTO
for the library and target-cpu=x86-64, with no PGO. Crate `metadata` and
`extra-filename` values differ and are retained explicitly as crate/link identity
fields; they are excluded only from the codegen-setting equality check. No
compiler setting was retuned and no image was rebuilt for admission.

The [terminal failed-attempt audit](/home/legolas/rook2-experiments/full-cache-peer-four-20261102-03/terminal-failure-audit.json)
confirms all three pipeline owners absent, finite housekeeping restored and no
owned child or search/idle life. Native owners ended before the original deadline;
the later pure saved-file audit is explicitly post-deadline. The parent's
prospective audit-reserve amendment from 120 s to 60 s preceded any search, changed
no total deadline or workload, and yielded no measurement window. The original
900 s study remains incomplete and unaccepted.

A separately declared measurement-only job may reuse this exact image and the
never-started fixed 60-search+5-idle schedule. Its separate clock will not be
combined with the failed 900 s attempt or presented as that attempt's completion.
[admission-closure.json](admission-closure.json) binds the source, controls,
failures, compiler artifact and post-deadline admission. No new native work or Git
operation ran during this closeout.
