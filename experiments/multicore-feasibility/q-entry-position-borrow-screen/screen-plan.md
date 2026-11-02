# Generic Q entry-position-borrow screen

Source-only setup for parent review. Do not freeze or execute until released after compiler-evidence review. Only this new setup directory is owned; preserve all existing source, image, profile and raw bytes. No root-doc or Git work.

Use exactly two existing generic x86-64 images: reference checker `362f6081b8848e5fa75a25c6302ee62d959f4e2eb7b12df5fcbc4357aeaf9da0` from `q-checker-handoff-focused-20261102-01/rook2-candidate`, and candidate `fa49d19c5662edf7bbbf4e3acf16d5cfded0a64c3226260b85f7556e260eba9d` from `q-entry-position-borrow-focused-20261102-01/rook2-candidate`. Bind candidate source/proof/patch, complete 51 affected controls and compiler closure `b314f6a9c74787673c51848b902d42283b78bf6e2681fa8bdc3227acaeb9297c`, plus the reference's closed 60 controls/backend evidence. No controls or generic build repeat. The candidate changes only `src/quiescence.rs` relative to checker v2; this compares its existing Q entry borrow, not another Q prototype or a source combination.

Fixed config order is `[old1,old3,new1,new3]`. Every config requests both inventory hooks and `--tt-prefetch`, with exact `--threads=1` or `--threads=3`; each image serves both modes. In rounds0–4, visit cases in fixed `[profile-35,profile-08,profile-43]` order, rotating config order left by `(case_index+round)%4`. Round0 is one warmup observation per cell; rounds1–4 are four measured observations per cell. This is exactly60 fresh native lives:12 warmups and48 measured. Each measured case/config occupies all four slots exactly once. No automatic retries, replacement observations, thresholds, tuning, idle probes, tests, builds, profile generation or merges.

Reuse the shared-Q `screen.py`/`screen_life.py`/saved auditor and the same exclusive subreaper/supervisor/placement gate. One1800s absolute monotonic pipeline includes collection, restoration and the separately supervised pure-file audit; each life is capped180s, with the original cleanup/audit reservations. Actual owner14, white6/black4 are gated before protocol input; H is0-3,8-13. Housekeeping masks apply per life and restore by PID/start-time identity. Native whole CPU/wall/peak RSS come from joined wait4 receipts. Native launch clears profile, preload, Node and test-stack environment overrides. Signal/deadline/error cleanup owns only this life and is terminal; preserve every attempted directory and failure, with no clock reset.

Strict original replay validates exact semantic posts/work projection, ordering/PV/final move, image/options and actual per-TID placement. The independent auditor reparses all60 raw lifetimes, ownership/join receipts and hashes. It validates30 exact disabled mode1 reports and30 enabled mode3 reports, including warmups; absent mode1 counter fields are never imputed as zero or passed to an enabled-only summarizer. These are the existing readiness reports, with no new observer or cold final-N/R ledger.

Saved output includes all per-life measurements, per-case min/median/max for search wall, joined CPU/whole wall/non-search wall and peak RSS, plus sums of case medians and candidate/reference percentages at each mode. Each four-sample median averages its middle pair. Slot balance is checked independently, not inferred from labels. Native RSS is a lifetime peak, not allocation size; sums of case medians are descriptive summaries rather than a wall-time partition.

This is one generic screen on three released cases, not full54/PGO or a confidence, significance, chess-strength, qualification or adoption claim. Warmup, host/order/cache effects and source/layout changes remain. Actual guest affinity is finite placement evidence, not exclusive host isolation. Compiler removal of the Q entry snapshot is prior mechanism evidence, not measured elapsed cost.

After explicit parent review/release, source/image freeze (NOT performed yet):

```sh
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/q-entry-position-borrow-screen/screen.py prepare --output /home/legolas/rook2-experiments/q-entry-position-borrow-screen-preparation-20261102-01.json
```

Only after the parent announces the native quiet window, launch once:

```sh
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/q-entry-position-borrow-screen/screen.py run --preparation /home/legolas/rook2-experiments/q-entry-position-borrow-screen-preparation-20261102-01.json --output /home/legolas/rook2-experiments/q-entry-position-borrow-screen-20261102-01
```

The pipeline's in-collection auditor writes `audit.json`; `audit-terminal.json` and final `result.json` truthfully record its later wait/exit and terminal status. The existing saved-only auditor also supports terminal reparse to a fresh output, without native processes. Bulk raw/hash maps stay outside the repository. No preparation or raw run directory is created during this source-ready stage.
