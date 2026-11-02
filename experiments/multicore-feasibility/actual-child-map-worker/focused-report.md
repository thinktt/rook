# Actual-child map focused evidence

The frozen v2 source has **19 default**, **14 branch-transactions**, and **14
combined child-preparation + branch-transactions** focused passes. Standalone
child-preparation production `cargo check --lib --bin rook2` also passed.
This is47 passing test executions across feature contexts, representing19
selector names—not47 distinct tests. There is no performance or qualification
claim. [Results](focused-results.json) and [closure](focused-closure.json) bind
all saved records; bulk source/hash/selector maps remain external.

| Attempt | Stage/configuration | Exit | Result |
|---|---|---:|---|
| V1 | Default libtest compilation |101|Receiver<Done> made Search !Sync; no tests ran.|
| V2 | Default focused tests |0|19 passed,0 failed/ignored.|
| V2 | branch-transactions focused tests |0|14 passed,0 failed/ignored.|
| V2 | child-preparation-only libtest compilation |101|Baseline SearchHistory test feature mismatch; no tests ran.|
| Follow-up | child-preparation-only production check |0|Library and rook2 binary typechecked; no tests ran.|
| Follow-up | child-preparation + branch-transactions focused tests |0|14 passed,0 failed/ignored.|

Both original attempts remain **failed and immutable**. V1's prototype contract
regression was repaired in a separate sibling: Mutex<Receiver<Done>> restores
standard-library Sync while exclusive owner get_mut avoids a new hot mutex lock
or unsafe Sync. Only src/actual_child_map.rs differs; the other71 source files,
all tests and public Send+Sync assertions are unchanged. V2's successful test
compilations include those assertions.

The child-only failure is a separate, unchanged baseline test issue:
SearchHistory derives Clone/Debug/PartialEq/Eq only with branch-transactions,
while the child-preparation cfg(test) module unconditionally calls ha.clone()
and assert_eq!(ha,hb). The compiler reported E0599 before test execution. The
follow-up leaves frozen source untouched. Production cargo check excludes that
cfg(test) harness; combined features provide its required traits. Combined14
passes exercise the selected fallback controls, **not standalone child-only
runtime tests**, and do not execute the unselected baseline child-pool tests.
The new opt-in guard uses cfg(any(feature...)), but branch-specific derives and
journal code mean the combined configuration cannot certify all child-only
behavior. That runtime coverage remains unavailable.

All libtest-stage environments requested RUST_MIN_STACK=16777216, including the
two compile-failed attempts whose harnesses never started. The production
child-check stage explicitly removed it. This is runner/receipt-bound environment
evidence, not an independent measurement of actual thread stacks. Explicit
helper stack sizes remain configured separately (the map helper256KiB). Larger
libtest stacks do not establish normal production-main-stack safety.

Exact stage argv, exits, output hashes, selector sets, test summaries, prep and
runner pins, both independently reconstructed patches, baseline69/both72-file
snapshots, Sync-repair lineage and failed receipts were checked. Successful
stderr retains compiler warnings; it is not represented as empty or warning-free.
V1/V2 each retained their own900s window and300s stage caps; the follow-up records
its separate600s window with300s caps. No stage or clock was merged into a
fictional successful original pipeline, and no passed stage was repeated here.

These are debug controls and a production-code typecheck. They establish no
optimized release image/lowering, default CLI/gated owner14-white6-black4-map2
replay, readiness, engine timing, speedup, adoption or qualification. Stage elapsed
includes compilation/harness work. No compiler, test, engine, profiler, merge or
Git command was run while producing this reconciliation, and no frozen/raw file
was edited.
