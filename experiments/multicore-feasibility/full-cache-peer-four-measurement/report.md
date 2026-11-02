# Generic cache-peer4: positive option for own-PGO/full54

The separate measurement passed all 60 searches, 5 idle lives and independent
terminal audit. New4 improves the sum of case-median search wall by **1.188% versus
matched new3**, with **31.741% more joined native CPU**. Versus preserved fa49
old3, search wall improves 0.560% and CPU rises 32.572%. This positive generic option
merits an unchanged own-PGO/full54 comparison. The current research leader and
adoption status remain unchanged.

| Case | New4/new3 search change | CPU change | Median search delta ms | Observed search ranges |
|---|---:|---:|---:|---|
|35|-4.661%|+27.113%|-172.938|Separated, gain|
|08|-2.304%|+30.333%|-8.331|Separated, gain|
|43|+3.046%|+37.375%|+95.595|Separated, loss|

35 supplies 172.938 ms of gain and 08 supplies 8.331 ms;43 loses 95.595 ms, leaving
85.674 ms net over the three case medians. Every matched new3/new4 observed range
is separated, including the loss on 43. Three observations per cell do not
establish significance or generalize to 54 cases. The aggregate is dominated by 35.

Fa49 refactor/layout drift is visible: new1/old1 search wall +0.581%, new3/old3
+0.636% (CPU +0.581%/+0.630%). The common pawn chain moves inline Activity relative
to pawn terms/structure/progress, so those old/new differences price the complete
refactor/code layout. New3/new4 share the exact admitted image. New4/new1 serial
search wall changes −13.141%, with CPU +247.224%; this is a generic source-local
baseline, not the accepted serial image. Mode4's copied transport remains
explicit research debt.

Medians below have observed min–max ranges; search is ms, joined whole-native CPU
is seconds, and RSS is per-life peak KiB. Each row has three measured samples.

| Case/config | Search ms median [range] | CPU s median [range] | RSS KiB median [range] |
|---|---:|---:|---:|
|35/old1|4387.233 [4381.906–4420.300]|4.388275 [4.382334–4.421226]|19,576 [19,484–19,584]|
|35/old3|3691.826 [3676.631–3710.134]|11.075145 [11.029396–11.129853]|19,536 [19,424–19,696]|
|35/new1|4414.345 [4401.904–4434.936]|4.415297 [4.402647–4.435871]|19,564 [19,504–19,604]|
|35/new3|3710.437 [3708.193–3771.456]|11.130659 [11.124147–11.314353]|19,600 [19,540–19,772]|
|35/new4|3537.499 [3534.898–3585.652]|14.148539 [14.138402–14.341344]|19,452 [19,424–19,568]|
|08/old1|385.566 [378.767–387.362]|0.387387 [0.380463–0.389141]|19,440 [19,432–19,652]|
|08/old3|356.162 [355.756–358.116]|1.069052 [1.068190–1.074496]|19,652 [19,640–19,652]|
|08/new1|386.589 [385.126–387.190]|0.388427 [0.386382–0.388753]|19,532 [19,456–19,648]|
|08/new3|361.593 [361.468–364.504]|1.084312 [1.084244–1.094322]|19,588 [19,544–19,664]|
|08/new4|353.261 [353.153–355.432]|1.413221 [1.412998–1.422062]|19,692 [19,672–19,800]|
|43/old1|3382.351 [3372.542–3412.477]|3.383582 [3.373850–3.413710]|19,592 [19,488–19,696]|
|43/old3|3116.727 [3099.671–3120.232]|9.350135 [9.299022–9.360394]|19,580 [19,512–19,604]|
|43/new1|3401.627 [3376.340–3411.365]|3.402907 [3.377890–3.412626]|19,500 [19,464–19,564]|
|43/new3|3138.270 [3136.927–3138.982]|9.414837 [9.410842–9.417022]|19,588 [19,440–19,592]|
|43/new4|3233.865 [3229.003–3235.542]|12.933607 [12.915153–12.941228]|19,660 [19,532–19,712]|

The fixed stream was 15 warmups+45 measured lives, then five idle probes; 700
original exact posts passed. Every config requested both inventory hooks and
TT-prefetch ON. Actual roles were gated before input at owner 14, white 6, black 4,
plus pawn 2 for mode4; H 0–1,8–13 applied/restored over 65 lives, with no owned child
remaining. All mode4 cold activation/join/cache-recovery witnesses passed. Existing
color-pair timing does not imply pawn readiness. Every 250 ms idle window observed
zero process CPU ticks at the recorded tick resolution.

The 60 search lifetimes consumed 351.252483 s native CPU (264.327743 s for 45 measured
lives); their summed whole wall was 151.618386092s. Idle native CPU totaled 0.013811 s.
Maximum per-life RSS was 19,800 KiB; peaks are not additive. Raw native/wire/ownership
receipts remain external. The 38 actual focused controls and compiled image were
reused; no new test, build, retune, replacement or extra retry life ran.

Strict original posts/work projection and reused focused actual final N/R parity
remain separate evidence. These images have no independent cold final-N/R ledger;
rounded projections are never substituted. No all-work qualification, current-PGO
gain, full54 result, cache cause or adoption follows from this screen. Finite guest
placement does not certify continuous host exclusivity.

This measurement has its own 600 s clock: pipeline 181.797235108 s; independent
terminal audit 194.808705419 s, both before its deadline. The original 900 s attempt
remains failed and its saved admission was post-deadline; the two jobs are not
combined into a successful 900 s pipeline.

Source03 and generic image
`42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5`
remain unchanged. [results.json](results.json) retains exact distributions,
lifetime metrics, ratios and scope; [closure.json](closure.json) binds preparation,
source/image identity, the old failed attempt and [terminal audit](/home/legolas/rook2-experiments/full-cache-peer-four-measurement-20261102-01/terminal-audit.json).
