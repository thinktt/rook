# Exact-image Q entry-position-borrow repeat

Both fixed passes have slightly lower total search wall for cccf than checker 9287; breadth is limited, so retain 9287 as the established comparison rather than confidently replacing the leader. Two-round mean full54 search wall is **57.386202111 s versus 57.448182742 s (−0.107890%)**.

| Pass | Previous / new search wall s | Change | Previous / new native CPU s | Lower / higher cases |
|---|---:|---:|---:|---:|
| 1 | 57.263509221 / 57.179300733 | -0.147054% | 171.806160 / 171.549741 | 29 / 25 |
| 2 | 57.632856263 / 57.593103488 | -0.068976% | 172.912302 / 172.792982 | 30 / 24 |

Pooled search wall is 114.772404221 s versus 114.896365484 s (−123.961 ms); native whole wall is 115.766128567 s versus 115.882371933 s. CPU is 344.342723 s versus 344.718462 s (−0.108999%). New is lower in 59/108 observations and 27/54 pooled cases. Thirteen cases are lower in both passes, eight higher in both, and 33 change direction. No significance or broad-win claim follows.

Pass 1’s largest saving/loss are case 04 (−27.820 ms)/case 51 (+22.304 ms); pass 2’s are case 35 (−18.321 ms)/case 04 (+32.166 ms), illustrating a sign reversal. Largest pooled saving/loss are case 17 (−33.158 ms)/case 27 (+17.390 ms). Complete per-case drift, CPU/RSS and relative/absolute outliers remain external; [results.json](results.json) keeps compact selections.

Mean lifetime peak RSS (previous/new) is 22353.6/22326.9 KiB in pass 1 and 22385.0/22360.4 KiB in pass 2. Across both passes, ranges are 19416–68820 KiB previous and 19360–68908 KiB new. RSS is lifetime peak, not allocation size.

All 216 fresh native lives passed strict original wire/work projection, exact images/options, actual owner 14/helpers 6,4 placement, exits and enabled budget3 readiness audit. Pass 1 alternates config order over original 54; pass 2 exactly reverses the entire 108-life first pass. Each config occupies each slot 27 times per pass. The planned independent collection auditor and preselected saved terminal audit both exited 0; 216 housekeeping applications restored 200 tasks without failure. Native pipeline ended in 359.684 s; terminal reparse also finished before the same original 1800 s deadline.

Exact previous image SHA `9287c579635cc224c84449fc59a74f632db0d2859110cb561935cd88bca5348b`; new SHA `cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf`. Both use threads 3, both inventory hooks and TT-prefetch ON. Preserved profiles are `84c8606ec0c336e9f8f7bec52fc6f3d193236cec8c9887049a40d0224f68072b` and `3b1d574bc58e22c91ca50bc9009b45de4a3dbd41022588b89ce0b871e1243b17`. Preparation `5e6f1ec18af1bfe3daeec598ef2b269dbc809879c629dcd2faeb561031d12e0f` binds prior closed 702-life audit, source 71/proof, final PGO record and protected artifacts. No build, training, profile, merge, warmup, idle, retry or native follow-on occurred.

A model-capacity error affected monitoring sampling only: original exec 6865/PID 117964/startTicks 7107783 continued uninterrupted. Start 71080552978957/deadline 72880552978957 were preserved; no native relaunch, reset or successful-life replacement occurred.

Scope is two prospective observations/cell of fixed bytes in one window. Small differences, mixed breadth, host/order/cache carryover, source/profile/layout and the mirrored midpoint limit interpretation. Exact semantic wire/work projection is not an independent cold final-N/R ledger or causal mechanism proof; serial/other budgets were not measured here. Prior regular12/mandatory results do not transfer to cccf. No significance, general speed/strength, qualification or adoption claim is made.

Original collection audit stays unchanged at SHA `3ab8c93b5ae0ca6a1fa16d5c914ac265a2762633903b68094f252ac518f9d22b`. Separate terminal saved audit SHA `1dd7039305215e3e17b87aa804bfe5d2e2cb4fbebbab44f44a962c946eae37d7` verifies final pipeline/audit-child receipts. Closure binds both truthfully; bulk maps stay external.
