# Actual-child map: fixed generic protocol parked

**Park this owned single-slot ready-only protocol; do not proceed to PGO.** Its complete finite generic comparison increased Search sum-of-case-medians by **7.586% against the same image at three threads** and **8.884% against retained d71**. This is a result for these exact variants, workload and host window, not a fundamental limit on other map-overlap designs. No adoption or qualification follows.

The fixed schedule completed **36 original replays: nine warmups and 27 measured lives**, plus **three explicit startup/idle/quit processes first**. Cases35/08/43 each have one warmup and three measured lives per configuration. Case and configuration slots rotate as frozen; no retries, sweep, rebuild or PGO occurred within the campaign. All 39 native processes exited 0, with 420 original ordered posts and exact wire/work/moves. All 76 supervised stages, including the final auditor, have real successful terminal receipts.

All configurations enable both inventory hooks. Retained3 uses generic d71; candidate3 and candidate4 use the same 3177 image, with only candidate4 adding `--threads=4 --experimental-actual-child-map`. Color evaluation remains three threads; the candidate adds one map thread. Named singleton placement before first input was owner 14/white 6/black 4/map 2, with H0,1,8–13 and siblings 3/5/7/15 unassigned. **Host housekeeping remains allowed on CPU2/4 host cores; guest affinity does not establish dedicated host cores or absence of interference.**

Search wall, whole-native CPU and peak RSS below are median [minimum,maximum] across three measured lives. Full native wall/CPU/RSS and per-round records remain external.

| Case | Configuration | Search wall s | Joined native CPU s | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: |
| 35 | retained3 | 3.768506 [3.718552,3.772920] | 11.305160 [11.153497,11.317364] | 19596 [19488,19652] |
| 35 | candidate3 | 3.832484 [3.783181,3.871320] | 11.496862 [11.349012,11.613568] | 19604 [19508,19676] |
| 35 | candidate4 | 4.068761 [4.067097,4.113551] | 16.273239 [16.267052,16.452844] | 19616 [19432,19728] |
| 08 | retained3 | 0.366610 [0.366029,0.371011] | 1.100654 [1.098936,1.113915] | 19584 [19412,19620] |
| 08 | candidate3 | 0.372350 [0.372166,0.374432] | 1.117914 [1.117356,1.124098] | 19836 [19668,19920] |
| 08 | candidate4 | 0.425531 [0.423839,0.433933] | 1.702310 [1.694393,1.736205] | 19748 [19652,19780] |
| 43 | retained3 | 3.200030 [3.195921,3.223753] | 9.600433 [9.588024,9.671135] | 19644 [19544,19672] |
| 43 | candidate3 | 3.218837 [3.206906,3.238943] | 9.654938 [9.620758,9.717032] | 19576 [19560,19616] |
| 43 | candidate4 | 3.492529 [3.471340,3.505900] | 13.968766 [13.884340,14.021539] | 19720 [19608,19772] |

| Configuration | Sum case-median Search s | Three round-total Search range s | Sum case-median native CPU s | Sum case-median native wall s |
| --- | ---: | ---: | ---: | ---: |
| retained3 | 7.335146 | [7.284611,7.367684] | 22.006247 | 7.363651 |
| candidate3 | 7.423671 | [7.364519,7.482614] | 22.269714 | 7.451558 |
| candidate4 | 7.986821 | [7.972371,8.031611] | 31.944315 | 8.014672 |

The range column describes three observed round sums; it is not an uncertainty interval for the sum of case medians. Candidate4 was slower than candidate3 in every measured case/round. Its per-case median penalties were 6.165%/14.282%/8.503% (35/08/43); versus retained they were 7.968%/16.072%/9.140%. Whole-native CPU sums rose 43.443% versus candidate3 and 45.160% versus retained. This includes actual transport, fallback duplication, active spinning, fourth-core and cache/scheduling effects; it does not identify their separate causes.

Same-image exact final native work agreed in all four candidate3 and four candidate4 lives per case, including warmups: **35 N3,746,843/R10,506,351; 08 N614,127/R20,903; 43 N4,463,030/R550,379**. Retained d71 has no corresponding final-N/R cold report; its released exact wire/work check is separately scoped.

Map counters below sum the three measured candidate4 lives per case. Ready maps were actually consumed into that frame’s owner scratch; busy attempts did not submit. No-map/discard counts cover accepted jobs, not every searched edge.

| Case | Eligible | Submitted | Busy | Ready/used | Late demand | No map | Discarded | Ready/submitted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 4,917,057 | 4,540,420 | 376,637 | 169,222 | 4,001,121 | 370,077 | 4,371,198 | 3.727% |
| 08 | 1,274,235 | 1,032,392 | 241,843 | 237,317 | 338,921 | 456,154 | 795,075 | 22.987% |
| 43 | 6,068,418 | 4,990,840 | 1,077,578 | 1,378,211 | 1,713,018 | 1,899,611 | 3,612,629 | 27.615% |

All jobs completed and were used or discarded; supplied-map count and final outstanding count were 0, maximum outstanding 1, and every worker report was valid/closed with errors 0. Busy occupancy selects a timing-dependent accepted subset. These rates neither predict saved time nor turn the earlier derivative overlap indicators into attained savings.

All three idle windows lasted at least 250ms and observed **zero whole-process tick increments at 100Hz**. Candidate3/4 reported N=R=0; candidate4 reported zero jobs/activity. This is tick-resolution startup-idle evidence, not zero CPU consumption or between-search parking. Whole lifetime startup/shutdown CPU was 0.003136/0.002819/0.003076s (retained3/candidate3/candidate4).

Preserve the failed evidence: v1 default compilation exited 101 because the raw result receiver broke public Search Sync. A separate v2 changed receiver storage to Mutex<Receiver> with exclusive get_mut, without unsafe Sync. V2 passed 19 default and 14 transaction tests, then its standalone child-preparation libtest compilation failed 101 on the unchanged baseline SearchHistory test traits. Follow-up production child-only typechecking and 14 combined-feature focused tests passed: **47 executions, 19 names; standalone child-only runtime tests remain unavailable**. Combined tests do not replace them. Libtest requested 16MiB stacks; the explicit map helper uses 256KiB. These controls do not prove production stack sufficiency. [Focused closure](focused-closure.json) retains the exact limits.

The first synthetic setup failed before any case spawned (FileNotFoundError); it remains failed. A separate corrected ten-case negative suite withheld input and closed owned processes. The separately recorded Node-SIGKILL control’s source hashes were taken after execution, not independently before. Neither synthetic controls nor the two earlier startup replays are extra measured campaign repetitions.

Exact candidate image SHA256: `3177eafd18df237cd40f2edf24ad52d3e19a5e350d3d9698ce3d1623f73b3065`; retained generic image: `d71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d`. Candidate source-ready SHA256: `8317655839b9c987022a40c08a1ce2716175e5623af162f8771b0c085bfc0bdf` (72 versus 69 retained inputs); source-v2.patch SHA256: `00233076424fab03f42907a4dc8110ab751d5b1ac39a145254fbc95632c2ada9`. Campaign preparation SHA256: `fa8879bf29782f69f6682fa7d5691a7e4b91eae34001ece2103076928452905c`. Exact setup/build/source bindings are in [results](results.json).

The saved terminal audit was independently reproduced exactly with process launching disabled, including all 39 lives and 76 terminal stages. Its SHA256 is **`28eb8622be4f06c38bd8f9baf079529ddfdec006282e501019b0b661db48af6e`**. The in-pipeline audit was explicitly provisional until real exit 0; the default terminal audit verifies that final receipt. All 377 frozen inputs, focused 245-file reconciliation and the external campaign receipt/hash catalog were checked. No frozen source, failed receipt or prior raw byte was rewritten. The original replay tap captures setup/go writes but not end(data) quit; shutdown evidence is the unchanged comparator and actual native/ownership waits.

Three measured observations per cell, selected cases, source/layout drift and host/cache/order effects limit inference. This parks this complete finite generic variant; it makes no c242/2bf PGO attribution, universal parallelism bound, production qualification or external-gate claim. No new build, test, engine, profiler or Git operation occurred during closeout. Bulk data stays at `/home/legolas/rook2-experiments/actual-child-map-campaign-20261102-01/`; [closure](closure.json) binds the external terminal audit and compact results.
