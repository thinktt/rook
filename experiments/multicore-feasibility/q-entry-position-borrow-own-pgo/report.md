# Q entry-position-borrow own-PGO/full54

The new exact own-PGO image cccf has small candidate gains pending repeat. Keep checker 9287 as the established comparison rather than confidently replacing the leader: at matched mode3, search wall is **57.606186718 s versus 57.665119599 s (−0.102198%, −58.933 ms)**, with 30/54 cases lower and 24 higher. No significance, qualification or adoption claim follows.

| Config | Search wall s | Native whole wall s | Native CPU s | Mean/max lifetime peak RSS KiB |
|---|---:|---:|---:|---:|
| serial1 | 69.009386937 | 69.433718007 | 69.094689 | 22191.8/68696 |
| previous1 | 69.604300653 | 70.025138556 | 69.691178 | 22294.6/68780 |
| previous2 | 64.253983364 | 64.745338252 | 128.551571 | 22376.8/68880 |
| previous3 | 57.665119599 | 58.156462331 | 173.015085 | 22363.0/68748 |
| new1 | 69.517156233 | 69.944207645 | 69.603276 | 22254.1/68716 |
| new2 | 64.054403237 | 64.547702023 | 128.158742 | 22409.4/68820 |
| new3 | 57.606186718 | 58.100748579 | 172.834716 | 22365.6/68720 |

Serial1 is accepted 5cf1 with its original empty options. Previous1/2/3 use exact checker 9287; new1/2/3 use one new cccf image. All previous/new configs request both inventory hooks, with prefetch OFF at 1 and ON at 2/3. Primary matched pairs:

| New / previous | Search wall change | Lower / higher | Native CPU change |
|---|---:|---:|---:|
| new1 / previous1 | -0.125200% | 32/22 | -0.087902 s (-0.126131%) |
| new2 / previous2 | -0.310611% | 41/13 | -0.392829 s (-0.305581%) |
| new3 / previous3 | -0.102198% | 30/24 | -0.180369 s (-0.104250%) |

Mode1 saves 87.144 ms in total; its largest saving/loss are case 51 (−27.107 ms)/case 13 (+17.112 ms). Mode2 saves 199.580 ms; case 54 saves 24.030 ms and case 07 loses 20.931 ms. Mode3 saves 58.933 ms; case 45 saves 13.475 ms, while case 04 loses 22.181 ms and case 17 loses 16.544 ms. Complete 54-case outcomes, relative extremes and outliers remain in the external audit; [results.json](results.json) keeps compact selections.

Serial costs remain explicit: new1 is +0.735797% search wall versus accepted serial; new2 is −7.180159% at 1.854828× whole CPU; new3 is −16.524129% at 2.501418× CPU. These compare different source/profile/options, not an isolated branch cost. RSS is a whole-lifetime peak, not allocation size.

All 702 fresh native lives passed: original 54 once in each OFF/ON × threads1/2/3 (324 training), then seven fixed configs × 54 (378 comparisons). One canonical merge and one actual independent byte-identical remerge fed one use-build. All six supervised stages exited 0/joined. Actual owner 14/helpers 6,4 placement, native/replay exits and strict original wire/work projection passed; housekeeping restored with no failure. The final independent audit finished in 1711.062 s under the unchanged 3600 s ceiling. Slot counts are imperfect: five slots 8 and two slots 7 per config.

The observer boundary remains truthful: 108 enabled budget3 summaries, 216 exact disabled budget1/2 reports, 54 absent serial reports; absent fields are never imputed as zero. Reused 51 affected controls/compiler proof and the closed 60-life generic screen did not execute again. No new uninstrumented generic build, warmup, idle, native retry or native follow-on occurred.

Actual source identity is unchanged source 71 and source-ready SHA `8cdfe7865c20f8883b07737618894e6aba752eb0ae49dea6f3102d95378e9c76`; historical recipe checkpoint 19a1 is not a current-HEAD claim. Own-PGO image SHA `cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf`; canonical/remerge profile SHA `3b1d574bc58e22c91ca50bc9009b45de4a3dbd41022588b89ce0b871e1243b17`. Preparation SHA `9e74cc45b4e0d07251b787db0466973851b6368e3032e1a08de55b279ad75c73` preserves all 45 protected artifacts, including 9287/2bf/c242/practical/serial images and existing profiles.

An agent-monitor capacity error was operational only: standalone PID 105984/startTicks 6760364 continued uninterrupted, with original monotonic start 67605908896210/deadline 71205908896210. No pipeline relaunch, clock reset, native retry or successful-life replacement occurred.

This is one observation per cell, with source/profile/layout and host/order/cache drift, no independent cold final-N/R ledger and no fresh PGO lowering/call-count proof. Training timing and generic compiler proof do not explain measured elapsed costs. Prior regular12/mandatory results do not transfer to cccf; the small candidate gain awaits repeat. No broad speed/strength, significance, qualification or adoption claim is made.

Closed authority: `/home/legolas/rook2-experiments/q-entry-position-borrow-own-pgo-20261102-01/reconciled.json`, SHA `3dbf7576b9ec6af87e4e1141a005ccd8a6dac120c0080cc9e6c7be8792d1d7ad`. Bulk source/raw/profile maps remain external and are bound by the closure.
