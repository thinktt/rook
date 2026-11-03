# Paired early-child TT screen: retain unchanged

Candidate `300fe6d9` versus retained `9eeb` reduced summed case medians by 0.458% search wall/0.459% whole CPU in mode1 and 0.701%/0.704% in mode4. Root retains the exact generic for one unchanged own-PGO/full54 continuation; preparation is selected, native execution is not yet authorized. No source/hint retune or adoption follows.

| Sum of case medians | Search s | Whole wall s | Whole CPU s |
|---|---:|---:|---:|
| old1 | 8.106458 | 8.130242 | 8.110406 |
| new1 | 8.069344 | 8.093238 | 8.073199 |
| old4 | 6.898049 | 6.926302 | 27.590502 |
| new4 | 6.849674 | 6.876789 | 27.396251 |

Mode4 changed −0.916%/+0.650%/−0.618% on 35/08/43. Only 35's four-sample ranges separate; 08 regresses and 43's gain overlaps. All mode1 ranges overlap. TT-OFF1 also improves: these complete variants do not isolate a prefetch effect. No causal subtraction, significance or PGO/full54 gain forecast is made.

All 64 lives passed: 12 warmups, 48 measured searches, four 250ms idle probes, 700 original posts. Each configuration occupied every measured slot once per case. All 30 saved-row mode1 guards passed (minimum CPU/wall 0.9826); idle ticks were 0. [results.json](results.json) retains raw four/ranges/medians for all 12 search/CPU/whole-wall cells and RSS summaries. Peak RSS 19,784KiB includes a forked Python pre-exec prefix that can dominate ru_maxrss; it is not allocation attribution. Idle controller intervals are non-additive with native lifetime.

Controller, pipeline saved audit and sole terminal auditor exited 0. State/terminal elapsed 190.836/205.679s within the original 600s main-entry clock; imports precede main. All 290 selected PID/TIDs were absent; H8 and 240 housekeeping entries restored. [closure.json](closure.json) binds actual joins/waits, root checks, 112 external pins, source76/13-test admission and protected artifacts.

Fidelity remains original streams/posts/macro work projection, without an independent final N/R ledger. Existing readiness sampling remains. No performance qualification, new observer, engine/source change or automatic qualification occurred.
