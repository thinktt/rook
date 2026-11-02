# Checker-handoff own-PGO/full54 result

New 9287 is the latest provisional measured leader; prior 2bf remains the preserved, better-qualified baseline. At matched three-thread prefetch-ON, new search wall totals 57.475545437s versus 57.731043303s: −255.498ms (−0.442566%), with 31/54 cases lower and 23 higher. This is one observation per cell; new 9287 has **not** inherited prior regular12 or mandatory results.

| Config | Search wall s | Native whole wall s | Native CPU s | Mean/max lifetime peak RSS KiB |
|---|---:|---:|---:|---:|
| serial1 | 68.071602007 | 68.498178249 | 68.160887 | 22201.3/68740 |
| previous1 | 68.758531506 | 69.183009255 | 68.849829 | 22275.3/68720 |
| previous2 | 63.730937741 | 64.218826855 | 127.505397 | 22426.2/68820 |
| previous3 | 57.731043303 | 58.228894279 | 173.205687 | 22363.3/68916 |
| off1 | 68.656014912 | 69.080407452 | 68.745360 | 22237.1/68836 |
| on1 | 68.183356474 | 68.611223300 | 68.272444 | 22255.0/68760 |
| off2 | 64.020422537 | 64.513438391 | 128.087125 | 22415.3/68908 |
| on2 | 63.678970808 | 64.169534125 | 127.400486 | 22412.1/68960 |
| off3 | 57.677069553 | 58.176588662 | 173.039720 | 22381.1/68828 |
| on3 | 57.475545437 | 57.977796706 | 172.437069 | 22398.0/68984 |

Serial1 is accepted 5cf1 with original empty options. Previous1/2/3 use preserved 2bf, prefetch OFF/ON/ON; off/on1/2/3 use one new 9287 image. Previous and candidate configs all request both inventory hooks. Primary matched pairs:

| New / previous | Search wall change | Lower / higher | Native CPU change |
|---|---:|---:|---:|
| off1 / previous1 | -0.149097% | 35/19 | -0.104469s (-0.151735%) |
| on2 / previous2 | -0.081541% | 32/22 | -0.104911s (-0.082280%) |
| on3 / previous3 | -0.442566% | 31/23 | -0.768618s (-0.443760%) |

For on3, case 07 supplies 117.505ms of the 255.498ms total saving (~46%); case 51 supplies 56.171ms. The largest absolute loss is case 23 (+22.294ms); the largest relative loss is case 39 (+3.087%, +4.091ms). Off1’s largest saving/loss are case 35 (−32.487ms)/case 42 (+25.046ms); on2’s are case 22 (−36.232ms)/case 07 (+30.156ms). Complete per-case outcomes and outliers remain in the external audited JSON; compact selections are in [results.json](results.json).

All 864 fresh native lives passed: original 54 training once in each OFF/ON × budgets1/2/3 (324), then ten configs × 54 (540). One canonical merge and one actual byte-identical independent remerge fed one use-build. All six stages exited0 and joined; source/protected inputs stayed pinned, actual owner 14/helpers 6,4 placement and native/replay exits were admitted, and housekeeping restored. Final audit completed in 2125.192s under the original 3600s deadline. No focused/generic reruns, warmups, idle probes or retries occurred in this lane.

The NEW auditor validates 54 absent serial and 324 disabled budget1/2 readiness reports, and summarizes 162 enabled budget3 reports. No absent fields become zero; saved-data missing-field checks rejected every required enabled counter/metrics omission. The previous lane’s real failed audit and saved-only repair remain disclosed in the frozen preparation.

Exact source 71: checker v2, production identical to v1; manifest SHA 3420fa2f3c45939dcbb2fdcfabcb0ac05001e26466d7a2a5f7b84dda25ddc364. Image SHA 9287c579635cc224c84449fc59a74f632db0d2859110cb561935cd88bca5348b; profile SHA 84c8606ec0c336e9f8f7bec52fc6f3d193236cec8c9887049a40d0224f68072b. The 60 reused controls and generic mechanism/screen evidence remain separate from this PGO timing record.

Fidelity is finite: strict original semantic wire/work projections, with no independent cold final-N/R ledger; one observation/config/case and imperfect ten-slot balance; source/profile/layout and host drift; joined whole CPU and lifetime peak RSS rather than allocation measurements. Training timing and generic static lowering do not establish PGO call counts or mechanism costs. These small descriptive differences establish no significance, broad speed, game strength, qualification or adoption claim.

Terminal authority: `/home/legolas/rook2-experiments/q-checker-handoff-own-pgo-20261102-01/reconciled.json`, SHA `f331b3f5d4360002777e8c9c93b915397e0b44bfb068d2d45a199fd6f2ae4066`. Closure binds the report/results and immutable evidence; bulky maps stay external.
