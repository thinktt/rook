# Direct BMI1 own-PGO/full54

**Preserve exact af96 as a small mixed research result; keep checked450e/CCC as established options.** Matching BMI/generic full54 search wall was **+0.084% at1 thread, +0.015% at3, −0.116% at4**. BMI4/current450e4 was −0.127%. All982 native lives and audits passed without native failure, repair or successful replay. No automatic repeat, qualification, adoption or new research leader is selected.

`serial1` is accepted serial5cf; `ccc3on` is the previous three-thread cccfd4a0
build; `current4on` is checked four-thread450e. All `generic`/`bmi` rows use the
same new af96 image. Their suffix is the thread count; `bmi` selects the BMI1
kernel, rather than a different binary.

| Config | Search wall (s) | Whole wall (s) | Whole CPU (s) | Peak RSS range (KiB) |
|---|---:|---:|---:|---:|
| serial1 | 67.672436 | 68.149005 | 67.755227 | 19408–68680 |
| ccc3on | 57.264909 | 57.831210 | 171.833509 | 19416–68836 |
| current4on | 56.202591 | 56.771923 | 224.814447 | 19500–68956 |
| generic1 | 67.901806 | 68.384161 | 67.986201 | 19484–68816 |
| bmi1 | 67.958880 | 68.441085 | 68.043388 | 19480–68876 |
| bmi2 | 63.686817 | 64.242583 | 127.423121 | 19520–68880 |
| generic3 | 57.494892 | 58.057195 | 172.517214 | 19444–68876 |
| bmi3 | 57.503351 | 58.063655 | 172.535801 | 19472–69056 |
| generic4 | 56.196466 | 56.765313 | 224.791402 | 19508–69056 |
| bmi4 | 56.131170 | 56.701551 | 224.528302 | 19504–68840 |

Each row sums54 cases with ONE observation/config/case, no warmup. RSS is per-lifetime process peak across joined threads, not additive allocation size. [results.json](results.json) contains the complete54×10 table for search wall, whole CPU/wall, non-search wall and RSS, exact schedules/options and all per-pair outliers.

| Matched pair | Search change | CPU change | Lower/higher/tied cases | Largest relative loss | Largest absolute loss |
|---|---:|---:|---:|---|---|
| bmi1Vsgeneric1 | +0.084055% | +0.084116% | 30/24/0 | profile-14 +1.658% | profile-43 +29.962ms |
| bmi3Vsgeneric3 | +0.014714% | +0.010774% | 29/25/0 | profile-18 +4.018% | profile-17 +19.776ms |
| bmi4Vsgeneric4 | -0.116192% | -0.117042% | 32/22/0 | profile-39 +1.921% | profile-50 +10.732ms |

BMI4’s largest matched absolute win was35 (−34.026ms); matching BMI1 lost43 by29.962ms and BMI3 lost17 by19.776ms. These mixed per-case values and small totals are descriptive, not confidence or significance evidence.

Generic1/default was +0.338941% search versus accepted serial5cf; BMI1/serial was +0.423281%. BMI3/CCC3 was +0.416385%. Matching generic4/current450e4 was -0.010899%, while BMI4/current4 was -0.127079% with36 lower/18 higher cases. Its largest current4 loss was42 (+16.205ms);39 was the worst relative (+1.897%). Source/profile/layout and dispatch drift are priced together; do not causally subtract a common control.

BMI4/CCC3 search was -1.979815% with CPU +30.666192% and43 lower/11 higher cases. Established current450e4/CCC3 was -1.855093% search/CPU +30.832716%. AgainstCCC, BMI4 lost43 by123.338ms (+4.641%) and won35 by145.347ms. PeakRSS maxima:CCC68836/current4 68956/BMI4 68840KiB.

BMI2/1,3/1,4/1 search scaling was -6.286%, -15.385%, -17.404%, with CPU +87.267%, +153.567%, +229.978%. Budget2 includes helper/TT policy changes; generic2 was trained but intentionally not measured, so no isolated BMI effect at2. All scaling is workload/placement-specific descriptive cost.

All ten250ms idle probes reported0 CPU ticks (tick-resolution observation, not proof of zero work). Whole-native idle CPU ranged2.037–3.424ms; native lifetime wall259.099–262.911ms includes the250ms idle interval. Controller startup-through-reply ranged41.957–49.789ms and quit-through-supervisor-exit20.851–21.716ms. These controller boundaries differ from the native lifetime and are not additive with it. PeakRSS was11512–11676KiB. Exact per-config values are retained in results.

Resource accounting: instrumented training used 2379.013291s native CPU/947.710007s summed native wall; these are NOT production timings. Comparison used 1522.228612s CPU/613.407681s native wall. All982 lives used 3901.268544s CPU/1563.728068s native wall; maximum lifetime RSS 69268KiB. Pipeline wall also includes compilation, controllers, validation and audits.

Exact candidate image `af9658e0049d962f1d7b5566e80e4e5d29251d40a3fd5d44626d1d75c9802fe9`; canonical profile `73b0f00f3c983f6558bb9874b93dfff3e796475bf30978f4677f05f6cf852bf6`; instrumented image1089e6ae. Source77/ready50c81ffa unchanged;21 actual controls and generic94b7 screen reused, not rerun. One instrumented build,432 training lives (generic/BMI×budgets1–4), one canonical merge and one actual equal remerge with the SAME frozen sorted input order, one use build. Final audits consumed that recorded remerge; no third merge or arbitrary-order commutativity claim. Actual x86-64 opt3/thinLTO/cgu1/debug1/panicabort plus declared generate/use/ext-TSP flags, full source/profile/image/tool bindings and baseline profiles are recorded.

Training rotates8 modes/case; comparison rotates10 configs/case. Both hooks requested (dormant1), TTprefetchOFF new1/ON2–4; accepted serial retains original empty arguments. All982 actual-engine key-only /proc environment witnesses passed before first input; no whole environment or secrets were persisted/hashed. This supports requested entry with fixed constructor/capability source, advertised CPU metadata and actual unit witness; no per-PGO-image opcode trace or specialized-call census. All ordered original streams/work projections matched. Existing readiness sampling stayed unconditional; cold colors reports were omitted, with no per-life cacheRecovered or independent cold final N/R ledger.

All260 fixed52-case mode1 per-life guards passed (minimum 0.950441); all five weighted full54 aggregates passed (minimum 0.994181). Profile03/12’s ten active observations and all ten intentional idle observations were guard-inapplicable yet retained unadjusted. Aggregates include ALL54 cases, including03/12. No post-data duration selection, sample filtering or retries. Fresh preflightf93c703e and guards are coarse resource evidence, not proof of host isolation.

The clock starts at MAIN ENTRY; Python imports precede main. The pipeline post-restoration saved audit (`reconciled.json`) completed at 2477.903034799s and independent terminal audit at 2521.053805244s, within the ORIGINAL3600s deadline; no reset. [Final terminal](/home/legolas/rook2-experiments/bmi1-influence-direct-own-pgo-20261103-01/terminal-audit.json) SHA256 `254721761ec4a56a9c58c6f7fcfc4ef8d58078d0441125f63c2cd4cdaa13293e`. [Preparation](/home/legolas/rook2-experiments/bmi1-influence-direct-own-pgo-preparation-20261103-01.json) SHA256 `8b1860dba047e12f7819e1bb65061553a943e72ef03e7ba8b7e5e9dd18933d54`; setup4e2f44c52289958cb768a104c6dc57803ccc0622. All six stages exited0; owner380911/start13649165, recorded stages/native/supervisors are gone and original housekeeping/H8 is restored. Parent released the resource window before polish.

This is one descriptive full54 production-image comparison, with no performance/production qualification, King/Bee/general claim, significance, full3288 inference, new leader or adoption. Earlier generic/qualification timings remain separate and unpooled. Existing450e/CCC artifacts remain established options. Pair-ray work is a separate future preparation, outside this result. Raw files remain [external](/home/legolas/rook2-experiments/bmi1-influence-direct-own-pgo-20261103-01).
