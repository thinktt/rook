# Depth3 packet census: completed count discriminator

Both fixed count-only lives passed. The original replay audit verified25 posts (35:13,43:12), actual owner14/white6/black4 placement before search input, real native and Node exits0, joined ownership, colors-readiness accounting, all v2 partitions/histograms and restored affinities. The in-pipeline saved auditor actually exited0; the independent terminal audit and a closeout saved-only reparse agree. No warmup, retry, worker, policy change or speed comparison ran.

This census does not select a producer. The historical optimistic proxy is only **17.32122ms on35** and **27.22230ms on43**, while a blindly supplied three-child packet would address many identities never used at the counted direct demand. This is a judgment about this fixed screening policy, not a limit on other designs.

| Count domain |35|43|
|---|---:|---:|
|Attempted|27,326|107,326|
|Admitted packets|23,992|80,805|
|Held ancestor excluded|3,181|21,155|
|Insufficient eligible identities|153|5,366|
|Selected identities (3/admitted)|71,976|242,415|
|Entered selected children|27,766|62,397|
|Untouched selected children|44,210|180,018|
|Cutoff parents|17,521|61,309|
|Untouched because of cutoff|44,210|180,018|
|First admitted direct map M|22,692|29,970|
|First admitted direct FULL|17,937|29,898|
|FULL after coherent map, pairedF|17,937|29,898|

Every reservation completed normally. Untouched-normal, untouched-partial, partial-stop, unwind, duplicate-selected, parent-IIO, error and overflow counts are0. The selected-child joint cells [neither admitted demand,map only,FULL only,both] are35 `[5074,4755,0,17937]` and43 `[32427,72,0,29898]`. Admitted FULL equals pairedF in these lives; pairedF remains the only F used for the paired opportunity proxy.

All five explicit direct-Q exclusion counters are0 here (`selected_direct_q_first`, `first_child_direct_q_first`, `direct_q_retry_handoffs`, `excluded_q_maps/full`). V2 still excludes direct ordinary→Q handoffs from opportunity/map-FULL lead. The last two counters can include first/unselected direct children; they are not selected-only. `entered_no_admitted_map/full` are35 5,074/9,829 and43 32,427/32,499, and include Q exclusions by definition; they never prove no actual Q demand. The unrun v1 and its known stale-Q logical-N issue remain preserved in the original source/patch/proof.

Retry attempts while reserved are723/258; selected retries56/17; direct retry map/FULL calls88/88 and37/37. First-child retries are0. Deeper IIO has0/289 entries and0/1,182 map/FULL calls; unexpected parent IIO is0. These domains are separate from selected ordinary first-attempt demand. First direct-child map/FULL calls22,629/22,448 and56,615/56,604, unselected direct calls192,839/120,510 and76,480/75,851, and deeper descendant calls1,679,127/1,259,718 and2,220,245/2,134,910 are also excluded from M/pairedF.

| Logical-work series |Case|Count|Sum N|Sum R|N min–max|
|---|---:|---:|---:|---:|---:|
|First-child group|35|23,992|1,098,990|2,984,878|1–2,513|
|First-map lead|35|22,692|856,043|2,208,368|2–2,875|
|First-FULL lead|35|17,937|705,797|1,826,279|2–2,868|
|First-child group|43|80,805|2,126,602|266,653|1–3,927|
|First-map lead|43|29,970|1,264,624|164,235|2–7,023|
|First-FULL lead|43|29,898|1,264,223|164,157|2–7,023|

These are exact logical N/R distances, not timestamps. First-child group includes its descendants/retry; each target lead starts at reservation admission and ends at that same selected direct ordinary first demand. Lead spans overlap and must not be added as exclusive work, CPU slack or saved time. All six64-bin N/R axes per case were independently reconciled; raw histograms stay external.

One admitted reservation could request a packet of three identities:23,992 packets/71,976 potential child identities on35, and80,805/242,415 on43. Actual counted map demand is22,692/29,970 (31.53%/12.36% of selected identities); paired FULL demand is17,937/29,898 (24.92%/12.33%). The IDs are not materialized Positions or executed numerical jobs. There is no evidence here that packet reconstruction, publication, transport, result storage, scheduling, cancellation or actual retirement is free, nor that any result could arrive before demand. The screen samples only this exact depth3/coherent/post-order policy; it excludes earlier returns, other depths, nonselected and other-frame work. FULL means the direct numerical FULL-prefix demand, not the full recursive subtree or all mutable search work.

Historical calculation: `M×0.21µs + pairedF×0.70µs` gives35 `22692×0.21 +17937×0.70 =17321.22µs`, and43 `29970×0.21 +29898×0.70 =27222.30µs`. The coefficients are prior-kernel proxies, not newly measured costs. This intentionally optimistic heuristic is **not a bound, measured gain, readiness estimate, throughput model or current leader timing**; it excludes unused computation and all producer costs/dependencies.

Cold derivative `Search.work` matches35 N=3,746,843/R=10,506,351 and43 N=4,463,030/R=550,379. The reference is independently audited source69/prefetch-absent control3 evidence; this derivative is source72 with explicit prefetch, supported by the seven focused TT-prefetch invariance controls. It is a cross-source/cross-prefetch check. Original semantic post/work projection is independently required and is not itself a cold final N/R ledger.

Exact image SHA `904e3c30fe314f4588512a187c47acc19b968524826e2b2964d453e1f2ad981b`; source-ready-v2 SHA `3037fadb3c0eafa3eca4c5e2df4b7f502f126685d66a8af9aff64b842ae96c1e`. The generic build compiled only `depth3-packet-census` (x86-64,opt3,thin LTO,CGU1,debug1,panic abort; no PGO). The10 census+7 TT controls passed on16MiB test stacks; the build and two real lives did not inherit that override. Both lives used `--threads=3 --owner-local-inventory --q-owner-local-inventory --tt-prefetch --depth3-packet-census`. Reports are3,083/3,085 bytes, within64KiB; fixed state is within16KiB. Each supports exactly one owned sequence.

The frozen lane allowed180s/life and600s overall including cleanup/restoration/auditor, used H0–3,8–13 and no new clocks in the census. Existing colors readiness stays separate. Its compiled observer/layout and ordinary generic image differ from a current leader; recorded whole-native resource figures in results are accounting only. Affinity is not continuous host isolation. The released tap omits cleanup `end(data)` quit; original checker plus actual native/Node waits provide shutdown evidence. No PGO, qualification, adoption or other-policy claim follows.

Raw: `/home/legolas/rook2-experiments/depth3-packet-census-counts-20261102-01`. Terminal SHA `3ba5f6fc5d53396f0ea6b45fde55da2b53915cad1d7ab42e616cec22742da5ef`; preparation SHA `1688eb99ace1ebe382097d38bc011fd4d99f1d084cf5095ebd8fbe12e0e85685`. [results.json](results.json) has compact counters/series and bindings; [closure.json](closure.json) binds this closeout. The 402 exact hashes are external in `/home/legolas/rook2-experiments/depth3-packet-census-counts-20261102-01/closeout-hashes.json` (SHA `0ae9834c3683571996a6288eccb5d263c46c87e57a1001ae74c4aab0db421395`); old setup/source/raw bytes are unchanged.
