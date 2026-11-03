# Early-child TT own-PGO/full54: preserve a modest option

Exact `28f989df` is preserved as a modest measured research option. It is not a qualified replacement or adoption; canonical/qualified `4c6` and all baselines remain unchanged. Matching new/current search changes for modes 1–4 were −0.011%, −0.274%, −0.439% and −0.185%. One observation per cell does not establish significance or isolated-prefetch causality. No repeat, qualification or combination is selected.

| Config | Search s | Whole wall s | Whole CPU s | Max RSS KiB |
|---|---:|---:|---:|---:|
| serial1 | 68.861385 | 69.289434 | 68.939383 | 68796 |
| current1 | 67.711822 | 68.145688 | 67.789797 | 68848 |
| new1 | 67.704224 | 68.137253 | 67.778999 | 68864 |
| current2 | 62.590345 | 63.093944 | 125.224566 | 68928 |
| new2 | 62.418636 | 62.925091 | 124.882837 | 69084 |
| current3 | 56.285173 | 56.794129 | 168.876598 | 69004 |
| new3 | 56.038349 | 56.547165 | 168.134484 | 68980 |
| current4 | 54.904927 | 55.421452 | 219.598898 | 68976 |
| new4 | 54.803257 | 55.319958 | 219.189255 | 68920 |

`new1` was 1.680% below accepted serial `5cf` in search wall. Within the same new image, mode 4 saved 2.204% search wall versus mode 3 while consuming 30.365% more whole CPU. Full 1–4 scaling and memory ranges/means are retained in [results.json](results.json). Historical 54.655s is a separate window; this lane's fresh matched 4c6 total was 54.905s. These windows are not pooled.

| Mode | Faster/slower | Largest absolute gain | Largest absolute loss | Best/worst relative case |
|---|---:|---|---|---|
| 1 | 29/25 | 23 -18.724ms | 04 +13.064ms | 39 -1.574% / 33 +2.056% |
| 2 | 39/15 | 35 -34.481ms | 51 +20.214ms | 36 -2.763% / 51 +1.426% |
| 3 | 38/16 | 17 -32.216ms | 40 +21.305ms | 29 -2.286% / 03 +5.181% |
| 4 | 32/22 | 14 -23.473ms | 42 +13.050ms | 29 -2.598% / 08 +2.897% |

The mode 3 worst relative loss is short case 03: +1.671ms, +5.181%; mode 4's largest absolute loss is 42 (+13.050ms), while 08 loses 2.897% (+8.801ms). Full outliers include CPU deltas. Single-case noise and differing source/profile/layout remain; these are complete variant comparisons without causal subtraction.

The 76-file source, READY `f9ab33f6`, stayed unchanged from generic admission. Its 13 numerical/compiler controls and 64-life generic evidence were reused. One instrumented build trained 216 lives on 54 cases × budgets 1–4, both hooks, TT prefetch OFF in mode 1 and ON in modes 2–4, the same mix as current `4c6`. One canonical merge plus one actual same-order independent remerge were byte-identical; one use-build consumed profile `1e6a39b0`. Final audits reused that remerge receipt; no third merge ran. The phase prototype and source reserves were untouched.

The comparison contained 486 searches and 9 idle probes. Together with 216 training lives, this yielded 711 native lives and 5616 comparison posts. Nine configs rotated over 54 cases, each slot exactly 6 times. All 208 fixed 52-case guards and four weighted 54 aggregates passed. Cases 03/12 remained unadjusted and excluded from per-life guards; all 9 idle probes were inapplicable and recorded zero CPU ticks.

All six stage exits and both actual joined controller/terminal waits were 0. Pipeline state ended 1595.434s after main entry; its saved audit after restoration (`reconciled.json`) ended 1607.937s; the standalone terminal supervisor ended 1651.401s, all inside the original 3000s clock. Imports precede main. All 3122 selected PID/TIDs were absent, recorded in [joined-controller-observation.json](/home/legolas/rook2-experiments/actual-child-early-tt-prefetch-paired-own-pgo-20261103-01/joined-controller-observation.json); H8 was restored with 240 pipeline and 241 comparison restoration entries. [closure.json](closure.json) binds exact waits, raw audits, source/profile/build identities, 235 frozen and 294 reused bindings, and root's arithmetic-only proof `5cb9711b`.

Whole native metrics include the forked Python pre-exec prefix, which can dominate ru_maxrss; peaks are not allocation sizes or additive memory. Idle startup/reply and shutdown/supervisor values are controller intervals, non-additive with native lifetime. Fidelity is original streams/posts/macro work projection, without an independent final N/R ledger or per-PGO opcode trace. Full maps/table/raw records remain external.
