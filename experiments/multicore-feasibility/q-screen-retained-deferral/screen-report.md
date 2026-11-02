# Two independent Q variants: shared generic screen

The fixed 72-life screen passed. Against shared a38, retained deferral changes the sum of search medians by **−0.1333% in mode 1 / −0.5255% in mode 3**; checker handoff changes it by **−0.8791% /−0.5788%**. Checker is the stronger next candidate, especially in mode 1; the parent selected its own-PGO continuation separately. Retained deferral is preserved unchanged. No combined source, PGO result, qualification or adoption follows.

All 72 original replay/native lives pass (18 warmups, 54 measured, 840 posts). Owner 14 and named white 6 / black 4 in mode 3 were actually singleton-pinned before search input; mode 1 had the sole owner. Real native/Node/in-pipeline-auditor waits exited 0, ownership drained, frozen hashes/deadlines and finite identity-based affinity restoration passed. The independent terminal saved auditor exited 0 and a closeout reparse matches it. No life was retried.

Search seconds are median [min,max] across three measured observations. Each candidate is compared separately with shared a38; negative percentages mean lower elapsed.

|Case|Mode|a38 search s|Deferral search s|Deferral/a38|Checker search s|Checker/a38|
|---|---:|---:|---:|---:|---:|---:|
|35|1|4.382285 [4.375350,4.384924]|4.422654 [4.381998,4.430936]|+0.9212%|4.386002 [4.366636,4.393261]|+0.0848%|
|35|3|3.710174 [3.700438,3.735955]|3.690006 [3.683628,3.702838]|-0.5436%|3.695824 [3.673386,3.701414]|-0.3868%|
|08|1|0.384726 [0.383017,0.385207]|0.384467 [0.383827,0.385400]|-0.0674%|0.381110 [0.380144,0.381235]|-0.9398%|
|08|3|0.362443 [0.358755,0.364467]|0.359376 [0.358249,0.364830]|-0.8463%|0.355049 [0.354248,0.357446]|-2.0402%|
|43|1|3.428556 [3.404377,3.461226]|3.377525 [3.367585,3.418112]|-1.4884%|3.356405 [3.347815,3.358672]|-2.1044%|
|43|3|3.153898 [3.144335,3.170375]|3.139160 [3.124603,3.153554]|-0.4673%|3.133818 [3.125600,3.134124]|-0.6367%|

|Variant|Sum search medians s|Sum whole wall medians s|Sum whole CPU medians s|
|---|---:|---:|---:|
|original1|8.195566984|8.219534825|8.200230|
|deferral1|8.184645217|8.206929125|8.188463|
|checker1|8.123516425|8.147915094|8.127917|
|original3|7.226515183|7.254013270|21.677668|
|deferral3|7.188541896|7.216462567|21.566390|
|checker3|7.184690194|7.211711031|21.553973|

Whole-native CPU sums change −0.1435%/−0.5133% for deferral modes1/3 and−0.8818%/−0.5706% for checker. Whole-wall changes are−0.1534%/−0.5177% and−0.8713%/−0.5832%. Per-case CPU/wall/RSS medians and ranges are in [screen-results.json](screen-results.json); measured maximum-RSS observations span 19,252–19,720 KiB. RSS is not summed. CPU includes joined threads and the small released preexec-wrapper scope.

Checker mode 3 medians are lower on all three cases: 08 and 43 ranges lie wholly below a38, while 35 overlaps by 0.976 ms. Deferral mode 3 medians are also lower on all three, with overlapping ranges in every case. Mode1 has a case 35 regression for each candidate (+0.9212% deferral, +0.0848% checker); checker 08/43 ranges are below a38. These are descriptive finite observations, not significance claims or confidence intervals. Three measured rotations do not fully balance six slots. Host/cache/order/layout effects remain; guest masks do not establish exclusive-host isolation.

Exact common flags: --owner-local-inventory --q-owner-local-inventory --tt-prefetch, with --threads=1 or --threads=3. Generic images: a38 a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e; deferral 429a5c84cf06dba969f40e1d804fcdfafc6d8ad788334f62d349f9a100aa4ad9; checker 362f6081b8848e5fa75a25c6302ee62d959f4e2eb7b12df5fcbc4357aeaf9da0. Each source derives separately from source 70. Actual generic toolchain/options and archived/current source/build bindings matched; no source combination was built.

[Deferral backend admission](backend-report.md) preserves its branch compilation exit 101 test-domain repair and metadata selector failure, 42 focused executions and one generic build. V2 changes only a test cfg guard; production bytes match V1. Private pre-probe arithmetic disappears, but an extra outlined helper, enum/post-probe transports, Q code growth and ordinary-frame growth remain. Scout retry retains first-visit state rather than restoring inherited; the independent conservative 11,468,800 nonking bound and frozen-proof clarification are recorded there.

[Checker backend admission](../q-checker-handoff/focused-backend-report.md) binds 60 controls and V2 source. Parent review found that its fast arm skips the second ordered-attacker discovery in one shared bounded generator; Q grows 173 B and generator 22 B. No exact screen image has an activation-frequency census or dynamic cause attribution. Focused actual-owned-root parity and static lowering are separate evidence, not this screen work ledger.

The released replay checks complete original semantic posts/work projection. **None of the three exact images supplies an independent cold final N/R ledger.** No instrumented image was substituted to claim one. The old tap omits cleanup end(data) quit; original checker success and real native/Node waits/joined ownership provide shutdown evidence. No interrupted-wire, mandatory, external-game or gameplay qualification is inferred.

The screen completed in 207.647 s inside one 1800 s budget (180 s/life with 8 s cleanup reserve; 120 s auditor reserve), H0–3,8–13 with experiment-idle siblings 15/7/5. No warmup expansion, retry, retune, idle probe or PGO ran. This agent starts no follow-on native lane. Raw: /home/legolas/rook2-experiments/q-private-shared-screen-20261102-01; terminal SHA 4df7ddeb0004c7e5d525e30da680f998218525fdcf71120bc32d0e2fdda27f0f. [screen-closure.json](screen-closure.json) binds this record. All 1,711 file/input hashes stay external in /home/legolas/rook2-experiments/q-private-shared-screen-20261102-01/closeout-hashes.json (SHA e9e468b6a8850e970fd538e62568569e42064da364f254d421405ef9bf660f87).
