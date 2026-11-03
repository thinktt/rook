# Paired Influence generic screen

**Positive bounded generic result; no automatic follow-on or adoption.** New/old sums of case search medians were1.625% lower at1 thread and2.539% lower at4, with whole CPU1.621%/2.541% lower. All3 case medians were lower at both budgets;35/43 had separated measured ranges, while08 overlapped.

| Config | Sum search medians (s) | Sum whole-wall medians (s) | Sum CPU medians (s) | Active peakRSS range (KiB) |
|---|---:|---:|---:|---:|
| old1 | 8.223297 | 8.247583 | 8.226712 | 19508–19696 |
| old4 | 7.084046 | 7.111853 | 28.334379 | 19528–19944 |
| new1 | 8.089640 | 8.113623 | 8.093346 | 19468–19748 |
| new4 | 6.904165 | 6.933002 | 27.614282 | 19516–19888 |

Each metric sums the three case medians of FOUR measured observations. RSS range includes all active lives (warmups retained); RSS is a per-lifetime process peak, not additive allocated memory. Exact raw4 samples, CPU/wall/RSS distributions and schedules are in [results.json](results.json).

| Case/budget | Old search median [min–max] (ms) | New search median [min–max] (ms) | Change | Ranges |
|---|---:|---:|---:|---|
| profile-35/1 | 4425.332 [4419.550–4435.593] | 4319.929 [4298.391–4329.903] | -2.382% | separated |
| profile-35/4 | 3521.047 [3512.380–3532.215] | 3396.109 [3387.369–3423.581] | -3.548% | separated |
| profile-08/1 | 391.715 [387.316–397.939] | 387.722 [386.341–388.322] | -1.019% | overlap |
| profile-08/4 | 350.576 [348.814–352.223] | 348.144 [344.082–349.330] | -0.694% | overlap |
| profile-43/1 | 3406.251 [3405.548–3443.843] | 3381.989 [3356.886–3385.375] | -0.712% | separated |
| profile-43/4 | 3212.423 [3197.595–3217.228] | 3159.913 [3148.079–3169.389] | -1.635% | separated |

New4/new1 search was14.654% lower with241.197% more CPU; old4/old1 was13.854% lower with244.419% more CPU. These comparisons include budget/TT/helper policy differences. This screen prices the complete paired-ray/helper/table/ABI/layout change; static smaller frame/symbol findings are not a speed bound or causal explanation. Four observations per cell do not establish significance or broad workload performance.

The fixed64 native lives comprise60 searches (12 warmups/48 measured) plus four250ms idle probes. Original35/08/43 each run `[old1,old4,new1,new4]` once per round; warm offset=caseIndex and measured rounds1–4 offset=(caseIndex+round−1)%4. Every config occupies every measured slot once per case. Both hooks are requested (dormant1), TTprefetchOFF1/ON4. All700 strict original ordered posts/work projections matched. No tests, builds, training, PGO, extra warmup, retry or filtering occurred.

All30 mode1 CPU/whole-wall>=0.80 guards passed after row/cursor save, including warmups; minimum0.982854. Four deliberate idle probes were guard-inapplicable and retained unadjusted. All four reported0 idle CPU ticks, a tick-resolution observation. Whole-native idle CPU ranged2.328–3.160ms and lifetime wall260.236–262.927ms (including250ms idle). Controller startup-through-reply42.332–44.735ms and quit-through-supervisor-exit20.968–21.731ms use different boundaries and are not additive with native lifetime. Idle RSS11568–11696KiB.

All60 search lives used360.764992s CPU/151.830970s whole-native wall; measured48 CPU289.107239s. Four idle lives added0.010952s CPU/1.044855s wall. Whole-native wait4 includes joined helpers; go-to-move search endpoints use the existing validated capture. Controller/audit/setup time is outside native lifetime.

Native owner14/helpers white6/black4/pawn2 and exact1/4 thread roles/masks were verified before first input; siblings15/7/5/3 stayed reserved and housekeeping usedH8. Fresh preflight83bd3ee2 and existing runtime guards are coarse resource evidence, not proof of future guest or host isolation. Existing unconditional readiness sampling remains unchanged; only cold colors serialization/readback was omitted. No new observer/row census, per-life cacheRecovered claim or independent cold final N/R ledger.

Exact retained image `42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5`; candidate `9eeb6461b91ff5dc9e33a9b915ddfedd162468500c8afe7070f83a2d36c7862e`. Unchanged paired76/source-ready58f8d9ce versus retained75/source03; six numeric controls, actual generic codegen and saved parent GOT/caller/ABI admission are reused. Generic x86-64 opt3/thinLTO/cgu1/debug1/panicabort commands match except metadata/extra-filename identities. The admission collector’s accepted=false remains preserved; owner acceptance is recorded separately in closure2a1ae3e3. Canonical source and established450e/CCC artifacts remain unchanged.

The ORIGINAL600s clock began at RUN MAIN ENTRY (imports precede main). Joined setsid --wait launcher404316/controller exited0 at191.099190787s; the independent terminal supervisor finished at231.346469507s within that same deadline, with actual audit wait0. Controller404321/start14277516 and192 recorded owned PIDs were observed absent;64 H8 applications/243 restorations are recorded. No failure, repair, clock reset or successful-life repeat. Parent received release-ready before report polish.

Setup commit `1acbcca8395527926860106e7bd822837d365bfe`; preparation `6837de6c291d86ea095f268ea5c7bba42f2ee1bc76993a6d66d171aea92c568d`. [Terminal audit](/home/legolas/rook2-experiments/paired-influence-screen-20261103-01/terminal-audit.json) SHA `9e54b0b893aae72f7075c1d212d233823207237305ea58d64950197f7e1f5e40`; [actual wait receipt](/home/legolas/rook2-experiments/paired-influence-screen-20261103-01/terminal-audit-attempt.json) SHA `7e82eef4fd5fb140b8d9c8eba2f96ef5163ca8a174e520ac793ccf8cc573fbe7`. Admission closure binds126 evidence files; final guarded setup366pins/Node syntax passed. [closure.json](closure.json) binds sources, tools, admission, preflight and saved evidence. Raw products stay [external](/home/legolas/rook2-experiments/paired-influence-screen-20261103-01).

Earlier generic/qualification/PGO timings remain separate and unpooled. No full54/regular12/production/performance qualification, significance, adoption, new research leader, automatic PGO/repeat or following native lane is selected.
