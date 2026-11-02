# Exact-image cache-peer mirrored repeat

New4 retained a small aggregate search-wall gain with higher CPU in both passes. Across two passes it used **1.593% less search wall and 31.191% more lifetime CPU than CCC3**, and **2.158% less wall and 30.434% more CPU than new3**. New3/CCC3 drift was +0.578%. This supports the positive generic option; it does not establish adoption, qualification or a new research leader.

All 324 fresh lives and 3,744 original ordered posts passed the strict original wire/work-projection and native-role checks. No warmup, idle, retry, test, build, training or merge ran. Pipeline and independent terminal audits passed; terminal reparse finished at 722.632628s of the separate 1200s clock (pipeline 706.038799s). PID 165941/startTicks 9742357 exited, no owned children remained, and H8 was restored.

| Pass | Configuration | Search wall s | Lifetime CPU s | Whole wall s | Non-search wall s | RSS range KiB |
|---|---|---:|---:|---:|---:|---:|
| 1 | ccc3on | 56.783754420 | 170.365129 | 57.294670429 | 0.510916009 | 19408–68836 |
| 1 | new3on | 57.096262974 | 171.310271 | 57.615788325 | 0.519525351 | 19472–68868 |
| 1 | new4on | 55.942277268 | 223.756750 | 56.460570469 | 0.518293201 | 19504–68840 |
| 2 | ccc3on | 57.049512516 | 171.160918 | 57.559809869 | 0.510297353 | 19360–68844 |
| 2 | new3on | 57.394426939 | 172.199530 | 57.910317115 | 0.515890176 | 19436–68896 |
| 2 | new4on | 56.077821504 | 224.296207 | 56.597236343 | 0.519414839 | 19496–68972 |

| Comparison | Pass1 wall / CPU change | Pass2 wall / CPU change | Pooled wall / CPU change | Pooled faster/slower cases | Both faster/slower/mixed |
|---|---:|---:|---:|---:|---:|
| new3_vs_CCC3_drift | +0.550% / +0.555% | +0.605% / +0.607% | +0.578% / +0.581% | 11/43 | 2/34/18 |
| new4_vs_CCC3 | -1.482% / +31.340% | -1.703% / +31.044% | -1.593% / +31.191% | 39/15 | 36/11/7 |
| new4_vs_new3 | -2.021% / +30.615% | -2.294% / +30.254% | -2.158% / +30.434% | 46/8 | 40/7/7 |

There were no ties. New4/CCC3 per-pass breadth was 38/16 then 41/13; new4/new3 was 43/11 then 44/10. The pooled per-case ratios sum each case’s two observations before division; the both/mixed categories retain the two individual pass signs. All per-case metrics are in [full54.csv](full54.csv), with exact totals, CPU/RSS distributions and outliers in [results.json](results.json).

Case 35 remained the largest aggregate gain versus CCC3 (−323.851023ms over two passes, −4.970%). Case 43 remained the largest absolute loss (+201.014809ms, +3.780%); case 22 was the worst relative loss (+4.825%, +48.531895ms). New4/new3 also lost most absolute wall on 43 (+131.203736ms, +2.435%) and most relative wall on 22 (+3.614%). These case-specific losses preclude a universal gain claim.

Total native lifetime CPU was 1133.088805s, whole wall 343.438392550s and search wall 340.344055621s across all 324 lives. Pooled RSS min/median/max KiB: CCC3 19360/19614/68844; new3 19436/19686/68896; new4 19496/19730/68972. RSS peaks are per process and are not additive. Lifetime CPU includes all native threads; search wall and non-search lifetime wall have separate boundaries.

The original single-observation own-PGO study remains separate: new4/CCC3 wall −1.632%, CPU +31.132%, 38/16 cases; new4/new3 wall −2.166%, CPU +30.423%, 47/7 cases; new3/CCC3 drift +0.546%. Its original final audit/pipeline exit 1 is retained; corrected saved H8 audit `49ef126c` establishes complete raw evidence. Those observations are not pooled with this repeat. The original 900s attempt remains incomplete with zero searches, and the 600s generic measurement and 3600s PGO clocks remain separate.

Pass1 used original case order and a three-way case-index rotation. Pass2 reversed the entire schedule. H8=[0,1,8–13]; owner 14, white 6, black 4 and mode 4 pawn 2; siblings 15/7/5/3 idle. The measurement-owned H8 housekeeping/wait4/role/wire bodies were reused. Native placement is observed, without a host-exclusivity claim.

Admission preserved exact source03 (`73bb3a6b`), image `450e0bc5`/profile `eedd051f`, CCC image `cccfd4a0`/profile `3b1d574b`, lowered optimization flags and all 50 protected artifacts. Preparation `306b357f` pins 260 inputs; terminal audit SHA `84f3d36db4b9905c7d8afd6ef2f621bb69bd539e1a5ae014100e2358d24391e7`. [closure.json](closure.json) binds full hashes and external raw paths. No build or remerge was repeated.

Two mirrored observations per cell support descriptive sums, breadth and outliers, with no significance claim. CCC versus candidate includes complete source/refactor/profile/layout drift; new3/new4 share one image/profile. There is no serial rerun or independent cold final N/R ledger. Strict original posts/work projection and 38 reused focused N/R/state controls remain separate evidence; no all-work qualification or adoption is claimed.
