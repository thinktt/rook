# Cache-peer4 own-PGO/full54: complete raw evidence

New4 reduces total search wall **1.632% versus CCC3** with **31.132% more joined
native CPU**, winning 38/54 cases. Against matched new3 it reduces wall 2.166%, with
CPU +30.423%, winning 47/54. These results support the selected exact-image mirrored
repeat. Qualification and adoption remain open.

| Config | Search wall s | Whole native wall s | Native CPU s | Peak RSS KiB min–max (mean) |
|---|---:|---:|---:|---:|
|serial1|67.699281725|68.130978707|67.778801|19,404–68,796 (22,296.8)|
|ccc1off|68.051269961|68.493419774|68.132050|19,452–68,928 (22,342.1)|
|ccc2on|63.457352406|63.963597134|126.964535|19,468–68,840 (22,391.5)|
|ccc3on|57.159564501|57.677593066|171.505269|19,460–68,948 (22,392.2)|
|new1off|68.196831236|68.640896681|68.280153|19,460–68,888 (22,341.7)|
|new2on|63.533045682|64.044126359|127.116658|19,496–68,936 (22,443.9)|
|new3on|57.471729476|57.989635636|172.437809|19,452–68,956 (22,407.7)|
|new4on|56.227001797|56.747443883|224.897755|19,448–68,984 (22,413.7)|

| Pair | Search change | CPU change | Faster/slower |
|---|---:|---:|---:|
|new1offVsccc1off|+0.214%|+0.217%|20/34|
|new2onVsccc2on|+0.119%|+0.120%|19/35|
|new3onVsccc3on|+0.546%|+0.544%|6/48|
|new4onVsccc3on|-1.632%|+31.132%|38/16|
|new4onVsnew3on|-2.166%|+30.423%|47/7|
|new1offVsserial1|+0.735%|+0.740%|6/48|
|new3onVsserial1|-15.107%|+154.413%|54/0|
|new4onVsserial1|-16.946%|+231.811%|54/0|

New1 is 0.735% slower than accepted serial. New1/2/3 are respectively 0.214%, 0.119%
and 0.546% slower than CCC1/2/3, with new3 losing 48/54. Source/refactor/profile/layout
drift is present. New4 uses 3.318× accepted-serial CPU for 16.946% less search wall;
its extra core is priced in the whole-native CPU totals. Scaling ratios and every
case's exact five metrics appear in [results.json](results.json) and
[full54.csv](full54.csv). Mode1 is prefetch OFF, modes2/3/4 are prefetch ON, so scaling
is a comparison of those exact requested configurations.

Versus CCC3, new4 wins 38/loses 16; versus same-image new3 it wins 47/loses 7. The
largest absolute loss is 43: **+132.102 ms/+4.956%** versus CCC3 and
+102.248 ms/+3.794% versus new3. The worst relative CCC3 loss is 22:
**+5.302%/+26.772 ms**. Largest CCC3 gains are35 (−158.590 ms), 17 (−84.580 ms),
49 (−62.168 ms), 52 (−62.025 ms) and 27 (−60.823 ms). The total CCC3 gain is 932.563 ms,
so the result is broader than the three-case generic screen, while retaining
meaningful losses. Single observations are descriptive, without significance or
confidence claims.

One unchanged 75-file source03 image trained original 54 in exactly 8 joint modes,
prefetch OFF/ON×threads 1/2/3/4 with both hooks requested: 432 fresh native profiles.
One unweighted canonical merge and one actual independent byte-identical remerge
fed one use build with the original generic profile-use/ext-TSP recipe. Full54 then
used eight fixed configs once each: 432 searches and 8 separate 250 ms idle probes.
Training and comparison each passed 4,992 exact original posts. All 8 idle windows
observed zero process CPU ticks at the recorded tick resolution. No source,
selector, profile weighting, compiler option, transport or successful native life
was retuned/repeated. 38 focused controls were reused.

Mode4 cold joined/cache-recovered witnesses, actual pre-input owner 14/helpers 6/4/2,
standalone 2 helper 6, H 0–1,8–13, native exits/waits and finite housekeeping restore
passed. Serial readiness is absent; modes1/2 disabled and modes3/4 enabled records
were validated without zero imputation. Pair timing is not pawn readiness.
Whole native CPU includes every joined thread; RSS peaks are not additive memory.
Guest placement does not prove continuous host exclusivity. Exact posts/work
projection and reused actual focused N/R parity are separate evidence; no cold
final-N/R ledger or broad qualification is claimed.

The native study completed under its original 3600 s clock; corrected saved audit
ended at 2250.607208193 s. **The frozen orchestrator and comparison-audit exited 1**:
their final housekeeping helper retained legacy H10 globals. All five preceding
stages exited 0. The accepted pure saved repair clones only that helper's globals
to H8, preserves legacy baselines, reparses the same 872 lives and saved merge
receipts, and performs no native/build/merge again. Original scripts, streams and
failure remain intact; there is no all-six-stages-0 claim. The older failed 900 s
attempt and separately successful 600 s generic screen remain separate records.

Candidate image `450e0bc5097c55a685b5e6dc37bee66a075877279c35a1b165798a0ce36c4d87`
uses joint profile `eedd051f3cda8bb01689e3d8da43cc8cd8f492bbb9f754db17ce2567dd464705`.
CCC remains `cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf`,
with its original 6-mode profile. Source/image/profile/layout drift, lowered flags,
50 protected artifact identities and the [corrected audit](/home/legolas/rook2-experiments/full-cache-peer-four-own-pgo-20261102-01/reconciled-h8.json)
are bound through [closure.json](closure.json). Raw data remain external.
