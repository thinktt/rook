# Paired regular12 game cost

New4 used **0.914% less whole-native wall time and 32.106% more CPU than preserved CCC3**: 5.205720623s less wall for 548.185008s extra CPU across the 12 games. It was faster in 10 games and slower in 2. Main and Openings improved modestly; Switching was essentially flat. This is descriptive evidence from one paired observation/game/configuration, with no official performance qualification or adoption claim.

| Configuration | Whole-native wall s | All-thread CPU s | RSS min/median/max KiB |
|---|---:|---:|---:|
| ccc3on | 569.851015778 | 1707.432898 | 19532/19774/85344 |
| new4on | 564.645295155 | 2255.617906 | 19752/19934/85600 |

| Family | CCC3 wall s | New4 wall s | Wall change | CPU change | Faster/slower games |
|---|---:|---:|---:|---:|---:|
| main | 152.091212432 | 149.447279899 | -1.738% | +31.006% | 4/0 |
| openings | 165.077038703 | 162.459986334 | -1.585% | +31.216% | 3/1 |
| switching | 252.682764643 | 252.738028922 | +0.022% | +33.349% | 3/1 |

The two wall regressions were switching-000 (+1.788192011s,+1.739%) and opening-048 (+0.029035015s,+0.064%). Switching’s four-game sum increased 55.264279ms (+0.022%). The largest wall saving was opening-024 (−1.212860818s,−2.389%). Per-game raw values and ratios are in [games12.csv](games12.csv); exact family/total CPU, user/system CPU and RSS summaries are in [results.json](results.json). RSS is per-process peak memory and is not additive.

All 24 fresh native lives, 1264 searches and 11602 original posts passed unchanged released selected-game comparisons and the existing independent byte/seed/move/result/native-role checks. Literal combine.mjs confirmed each configuration’s complete 12/632 coverage. Those reports retain completeFocusedReplay=false: no continuity, test, build, training, idle, warmup, observer or successful retry was added. There was one complete fresh native process/game/configuration, preserving every within-game search and all game state through clean quit. Pair order alternated by game index, so each configuration led six games and trailed six.

The terminal audit passed at 1287.257002s of the new 1800s entry clock (pipeline 1278.652993s), including runtime admission/setup, 24 lives, two offline combines, cleanup and saved/terminal audits. Every game retained its 300s cap including 8s cleanup; 120s was reserved for audits. PID 197098/startTicks 10284597 exited, no owned children remained and H8 was restored.

The boundary is actual native whole lifetime: native startup/configuration, all in-game protocol and search gaps, searches and quit/join. wait4 CPU includes every native thread; user/system values are retained separately. The frozen capture has no validated search endpoint clock. These numbers are not search-wall measurements. Earlier exact-mode4 regular12 qualification timings were planning evidence only, are unchanged, and were not pooled. The earlier 54 profiling cases have different state/history/workload and search-wall boundaries; their gains are not interchangeable with these lifetime ratios.

Both configurations requested both inventory hooks and TT prefetch. Exact CCC image `cccfd4a0`/profile `3b1d574b` ran budget3; exact candidate image `450e0bc5`/profile `eedd051f` ran budget4. Candidate source03 (`73bb3a6b`,75 files) and all preserved artifacts stayed unchanged. CCC versus candidate includes complete source/refactor/profile/layout drift; this comparison does not isolate only the fourth helper.

H8=[0,1,8–13] throughout; actual owner14, white6/black4 and mode4 pawn2 singleton roles were verified before first input. Siblings15/7/5/3 were idle. Existing capture, first-input gate, wait4 and exclusive ownership bodies were reused. Affinity observations do not establish host exclusivity. Strict original semantic posts/work projection and prior typed N/R controls remain distinct; no independent cold final N/R ledger, significance, universal gain, full3288, official performance/resource qualification or adoption is claimed.

Setup `e68f903d3df1a63d815443ef94bd29c7ef50d3ce`, preparation `aba5cb20` (248 pins), exact source/profile/image bindings, earlier qualification/repair records and raw links are in [closure.json](closure.json). Terminal audit SHA `7dec0770973532e2fffe6d2e4048063f05e4bd06831f9ffb480f72637cdb89b7`. Prior qualification and original failed attempts remain unchanged; bulk raw/native streams stay external.
