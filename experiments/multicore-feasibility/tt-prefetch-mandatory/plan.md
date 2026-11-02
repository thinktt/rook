# Same-source TT-prefetch mandatory companion

Source-only preparation. The Python files were syntax-parsed without executing
them. Parent review and selection of a native window are required before
preparation/freeze or execution; neither has run.
Only this new setup directory is written; canonical engine/adapter source and
all existing images/raw evidence remain unchanged.

The ordinary research artifact remains
`/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01/rook2-pgo`,
SHA256 `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`,
profile `cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b`.
This lane does not rebuild, launch, retrain or change that ordinary image.

After review, from this experiment directory:

```sh
taskset -c 0-3,8-13 /usr/bin/python3 prepare.py --output /home/legolas/rook2-experiments/tt-prefetch-mandatory-20261102-01
taskset -c 0-3,8-13 /usr/bin/python3 run_lane.py /home/legolas/rook2-experiments/tt-prefetch-mandatory-20261102-01
```

Preparation starts no native process. It copies exactly the 70 engine inputs
from the frozen ordinary `use-build/source-before` archive into a fresh external
`source/` directory, comparing the immutable build receipt and retained source
workspace. It copies the 43 diagnostic adapter inputs from the repository only
after proving them byte-identical to the previously accepted configured-FULL
adapter. The adapter's Cargo path dependency points to this isolated engine
copy, not canonical source. All engine/adapter/fixture/tool inputs are pinned;
raw plans, source copies, binaries, build intermediates and request streams
remain external.

Three bounded stages run once:

1. **Companion build:** one offline/locked generic release `rook2-diag` build,
   target x86_64-unknown-linux-gnu, target-cpu x86-64, Rust1.85.1/LLVM19.1.7 recipe,
   opt3/ThinLTO/one CGU/debug1/panic abort, no PGO. The expected binary is inside
   the new raw root. Cargo's actual executable and dependent native-library
   manifest/source paths are checked. No unit-test build/run is selected.
2. **Mandatory fixtures:** invoke the unchanged released
   `/home/legolas/king-spec/conformance/run.mjs` once with repeated literal
   `--fixtures` arguments for the current mandatory subset: 115 files,
   7,673 cases, 117 operations. Exclude only `output.analysisCandidateReport`
   and `search.analysisRootSequence` (66 optional cases in two files). Each
   request uses a fresh synchronous diagnostic process and must exit0 with
   the exact expected JSON response and empty stderr. No retry or partial-union
   completion is admitted.
3. **Saved audit:** use the narrow copy of the accepted configured-FULL
   mandatory reconciler. Its complete fixture/request/response/native-exit
   assertions are retained; unrelated library/diagnostic/development unit-test
   stages are removed. It checks current inventory/hashes, actual Cargo
   artifact/library binding, all raw bytes, 7,673 distinct native identities,
   stage receipts and reversible housekeeping. It launches no engine.

The companion remains **default requested1/configured1**, with both inventory
options and TT-prefetch off. The source check rejects adapter setters for
those options or thread configuration. This is a same-source public diagnostic
pass on a **distinct generic artifact**, not internal instrumentation of 2bf,
not mode3 mandatory coverage, and not an option-on component pass. The exact
mode3 option-on ordinary evidence remains its separate completed replay and
behavioral lane.

Reuse the original accepted synchronous capture and a copy of its native
launcher changing only housekeeping H to0–3,8–13. Every diagnostic child is
pinned to CPU14 before exec. Input is eager; short-lived post-exec snapshots
may be absent and are reported, while successful exec/pre-exec placement,
literal complete bytes and native exits remain required. No worker placement
or pre-first-input observation is claimed for this default1 interface.
Siblings5/7/15 remain unused by this plan; point affinity is not host isolation.

One 1800s monotonic clock starts before source validation/housekeeping and
includes build, requests, gaps, restoration, audit and cleanup. Stage caps are
300s build, 1200s fixtures and120s audit, capped by the remaining aggregate.
Released per-request timeout and synchronous stream limits remain unchanged;
capture retains a1MiB per-request ceiling. Stage output/files are capped at
512MiB and process address space at8GiB. The supervisor becomes a subreaper,
owns each stage process group, kills/reaps survivors on failure, restores
reversible user-owned housekeeping and records the auditor's actual terminal
receipt. A final closeout must reconsume that receipt/outcome, since an auditor
cannot validate its own still-running terminal status.

Reuse without rerun:

- The exact-source70 seven default TT controls and seven
  `branch-transactions` fallback controls in
  `/home/legolas/rook2-experiments/tt-prefetch-20261101-01/`. Their real stage
  exits, names and stream hashes are bound; the original later lowering-check
  failure remains failed. This is 14 focused executions, not a full unit suite.
- The matched original replay evidence and the exact2bf mode3 short
  continuity8/seed11/persistence3/wire8/24 plus regular12/632/5801-post evidence,
  including the literal same-image combine. Setup pins their compact closures
  and underlying bindings. No completed ordinary life is repeated.

The old configured-FULL mandatory pass is historical support for the unchanged
adapter/checker, not transferred evidence for source70: its engine had61 inputs
and 13 common files differ. The new companion may expose API/build or fixture
issues; on failure retain every source/log/request and stop. Do not repair
canonical source, silently change selection, reuse an old diagnostic executable
or rebuild ordinary2bf as a fallback.

Success would close the finite current mandatory adapter inventory at default1.
It does not run the two optional analysis operations, a new full unit-test
complement, mode3 enabled-observer qualification, production/specification-owner
review, the six focused formatter controls or external3,288-game gate. Existing
54-workload replay is separate from the six formatter controls. Production
review must still supply the normative requirement-to-implementation/test map.
No timing, promotion, adoption, release or complete gameplay qualification claim
is selected.
