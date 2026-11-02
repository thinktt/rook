# TT-prefetch matched PGO repeat

Candidate `2bf44c` with profile `cd2261` and **`--threads=3 --owner-local-inventory --q-owner-local-inventory --tt-prefetch`** is the provisional research leader. ON Search wall was **0.6708% lower than retained c242 in round 1 and 0.4350% lower in round 2**. This is a local research designation, not qualification, canonical adoption or release. Preserve c242/profile1a81 unchanged.

The fixed repeat passed 324 fresh native lives and 3,744 ordered posts across original 54, with two observations per case/configuration and no warmups, retries, training, build, profile merge or idle probes. Round 1 rotated retained/OFF/ON by original case index; round2 exactly reversed the entire 162-life sequence. Each configuration occupied each within-case slot 18 times per round. All 324 native PIDs were distinct; original replay, raw streams, exact options/images, actual owner 14 and white 6/black 4 placement before input, readiness reports, clean exits and housekeeping restoration passed.

Each table row sums the 54 independent case observations in that round. CPU is whole-native lifetime across all joined threads; RSS is per-process peak KiB, shown as mean [minimum, maximum]. These are not per-case timing confidence intervals. Full case data remain external.

| Round | Configuration | Search wall s | Whole-native wall s | Whole-native CPU s | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | retained3 | 58.316911 | 58.812439 | 174.959666 | 22371.5 [19456, 68992] |
| 1 | off3 | 58.359787 | 58.860077 | 175.092286 | 22338.5 [19416, 68836] |
| 1 | on3 | 57.925693 | 58.420568 | 173.791617 | 22346.1 [19412, 68912] |
| 2 | retained3 | 58.601237 | 59.093695 | 175.819104 | 22341.3 [19348, 68804] |
| 2 | off3 | 58.808462 | 59.309664 | 176.441505 | 22336.1 [19408, 68760] |
| 2 | on3 | 58.346332 | 58.841380 | 175.057002 | 22365.0 [19412, 68944] |

| Search-wall comparison | Round 1 ratio; faster cases | Round 2 ratio; faster cases | Both rounds pooled |
| --- | ---: | ---: | ---: |
| on3Vsretained3 | 0.993291515; 44/54 | 0.995650177; 40/54 | 0.994473714 |
| on3Vsoff3 | 0.992561751; 44/54 | 0.992141780; 43/54 | 0.992350961 |
| off3Vsretained3 | 1.000735232; 25/54 | 1.003536185; 12/54 | 1.002139114 |

Same-image ON/OFF Search wall improved 0.7438%/0.7858%; whole CPU improved 0.7428%/0.7847%. OFF/retained Search wall drifted +0.0735%/+0.3536%, exposing source/profile/layout differences. ON/retained whole CPU improved 0.6676%/0.4335%. Pooling both rounds gives ON/retained Search wall −0.5526%, ON/OFF −0.7649%, and OFF/retained +0.2139%; the corresponding whole-CPU sums are 348.848619s, 351.533791s and 350.778770s for ON/OFF/retained.

ON beat retained in both rounds on 35 cases, lost both on 5 (03,26,44,45,46), and changed direction on 14; pooled case totals favored ON on 42/54. ON/OFF was lower in both rounds on 37 cases, higher both on 4, and mixed on 13; pooled totals favored ON on 49/54. Thus the aggregate advantage is repeated, while individual cases are not uniformly improved.

Worst ON/retained relative losses were +1.4353% on 03 in round1 and +2.4218% on 06 in round2; largest absolute losses were 17.041745ms on 05 and 20.119386ms on 43. The worst pooled relative loss was 03 at +1.7882%. Same-image ON/OFF worst losses were +0.4364% on 26 and +1.2466% on 06; pooled worst was 26 at +0.7286%. All losses are retained.

The prior own-PGO original pipeline remains failed at `comparison-audit` exit 1 with `KeyError('dispatches')`. The first saved-audit repair also remains failed at its AST admission (`summaries.changes==1`), before data auditing. The passing v2 [saved audit](/home/legolas/rook2-experiments/tt-prefetch-own-pgo-saved-audit-20261101-02/result.json), SHA256 `80859994d751d33a3160c1ff6989ca15d7e7db405e72c29bece6f601733d4f98`, independently closes that prior 864-life evidence without rerunning native work. The repeat reused its exact image/profile/use-build/source identities; no original status was rewritten.

The repeat's actual final auditor child command/PID/identity, joined exit 0, stdout/stderr hashes and 120s stage cap are bound in the completed pipeline. The independent [terminal audit](/home/legolas/rook2-experiments/tt-prefetch-repeat-20261101-01/terminal-audit.json) SHA256 is `d5183dd9a235d68527e832cef8fe9ce6300ee6c47491d0c9643e344aada199fc`. Closeout reconsumed all 324 saved lifetime/placement/readiness bindings and 80 input hashes, prior failure/v2 links, image hashes and arithmetic without rerunning the deadline-bound pipeline CLI or any native program. [Results](results.json) and [closure](closure.json) retain compact summaries and external evidence links.

Exact provisional image SHA256: `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`; profile: `cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b`. Retained image remains `c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da`. The prior source.patch and use-build receipt are hash-bound; bulk sources, profiles, binaries and per-life data remain external.

Two mirrored observations describe this window, not statistical significance. Round 2 Search totals rose 0.4876% retained, 0.7688% OFF and 0.7262% ON. Order reversal balances slots but does not remove host drift or cache carryover; profile 54 OFF occurs back-to-back at the midpoint in separate processes. The candidate's joint training profile differs from c242's, and source/profile/code-layout effects remain in cross-image comparisons. Same-image ratios share one profile but retain order/host effects. No fresh PGO lowering, dynamic hint count, cache-hit/cause proof, matched external performance result or gameplay qualification follows. No frozen setup, existing raw evidence or retained artifact changed during closeout.
