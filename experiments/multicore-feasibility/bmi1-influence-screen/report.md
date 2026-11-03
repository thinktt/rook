# Direct BMI1 generic screen

All72 lives/840 posts,72 actual-engine environment gates,36 CPU/wall guards and both saved audits passed without repairs, retries or filtering. BMI1 versus matching generic search wall was **−0.300% in mode1** and **−0.388% in mode4**, using sums of three case medians. Each mode was lower in two cases and higher in one. This is a small descriptive generic signal, not qualification or adoption; no follow-on is automatically authorized.

| Config | Search wall (s) | Whole wall (s) | Whole CPU (s) | Peak RSS (KiB) |
|---|---:|---:|---:|---:|
| old1 | 8.150897 | 8.178137 | 8.155182 | 19708 |
| old4 | 7.077338 | 7.108514 | 28.309799 | 19780 |
| generic1 | 8.158295 | 8.186199 | 8.162312 | 19708 |
| generic4 | 7.049710 | 7.080930 | 28.196318 | 19792 |
| bmi1 | 8.133812 | 8.160420 | 8.137335 | 19732 |
| bmi4 | 7.022335 | 7.054633 | 28.084835 | 19812 |

Wall/CPU columns sum the three case medians, each from three measured observations; RSS is the highest single-life peak including warmups and is not additive.

| Original case | BMI/generic mode1 search | BMI/generic mode4 search |
|---|---:|---:|---:|
| profile-35 | -0.618222% | -0.463832% |
| profile-08 | -0.515947% | +0.227755% |
| profile-43 | +0.139324% | -0.372401% |

Measured search wall: median [min,max], seconds.

| Config | Original35 | Original08 | Original43 |
|---|---:|---:|---:|
| old1 | 4.386602 [4.380490,4.438398] | 0.384649 [0.384444,0.388422] | 3.379646 [3.372816,3.384301] |
| old4 | 3.517074 [3.514699,3.540367] | 0.348743 [0.346058,0.350314] | 3.211521 [3.195860,3.227417] |
| generic1 | 4.400966 [4.362382,4.415191] | 0.383203 [0.376531,0.385466] | 3.374127 [3.373806,3.393103] |
| generic4 | 3.505201 [3.488208,3.515628] | 0.347053 [0.342490,0.349515] | 3.197456 [3.179119,3.197654] |
| bmi1 | 4.373758 [4.349506,4.401957] | 0.381226 [0.380309,0.385686] | 3.378828 [3.362747,3.389519] |
| bmi4 | 3.488943 [3.475825,3.503651] | 0.347844 [0.347211,0.348626] | 3.185549 [3.183041,3.212355] |

[results.json](results.json) preserves all18 measured cells’ samples/min/median/max for search wall, whole wall/all-thread CPU, non-search wall and RSS, plus18 separate warmup rows,72 selected-key witnesses and36 guard rows.

Matching generic/old complete pointer/dispatch/constructor/code/layout drift was +0.091% search wall in mode1 and −0.390% in mode4. BMI/old was −0.210% / −0.777%. BMI/generic whole wall was −0.315% / −0.371%, and whole CPU −0.306% / −0.395%. These comparisons do not support causal subtraction of common drift.

Mode4/mode1 search wall changed −13.171% old, −13.588% matching generic and −13.665% BMI, with whole CPU +247.139%, +245.445% and +245.136%. These are descriptive workload/placement ratios, not hardware-efficiency or causal scaling claims.

All72 lives used 435.808387s native whole CPU and 182.988796559s summed whole-native wall;54 measured CPU was 327.258984s, maximum RSS 19812KiB. All36 mode1 guards passed against0.80, range [0.980300269,0.998348165]. Each completed row/cursor was saved before the guard, without sample replacement. Passing the guard and [fresh preflight](/home/legolas/rook2-experiments/bmi1-influence-exclusive-preflight-20261102-01.json) `39151b97f0dc4aa2ca657cdb1c5ef27856a5d5564821bd6617d7ee1797a19d0f` do not prove absence of interference.

The existing first-input named-role gate captured ONLY ROOK2_INFLUENCE_ISA from the actual native process’s /proc/PID/environ:48 generic values and24 bmi1 values. Actual ELF/parent/PID/startticks and ready/input chronology were bound before releasing first protocol input. No other environment value or whole-environment hash was recorded. The selected key is added after controller sanitation, inherited unchanged through released replay→tap→supervisor→execv; expected label/parentenv alone never establishes the witness.

Runtime entry support combines that actual-engine key with fixed direct cold constructor/capability source, advertised BMI1 metadata on2/4/6/14 and the admitted actual enabled-path unit witness. It is not a per-life instruction trace or count of specialized calls. Old images receive explicit generic; matching generic/BMI share the exact same94b7 ELF. Every configuration requests both hooks and TTprefetchON, with dormant hooks in mode1.

Fixed one-warmup+three-measured cells on original35/08/43 use stride2 rotation, matching old/generic/BMI measured slot histograms within each thread budget/case; three distinct slots per cell, not all six. Actual roles/masks verified owner14 and mode4 white6/black4/pawn2; H8=[0,1,8–13], siblings15/7/5/3 idle. Existing validated go-to-move clocks and native wait4 whole wall/CPU/RSS remain separate. Whole wall includes the cold environment gate. Existing unconditional readiness sampling remains; only cold color-report serialization/readback is omitted. No new engine observer/row census, per-life cacheRecovered claim or independent cold final N/R ledger.

The separate600s pipeline completed at 251.909088304s, independent terminal audit at 259.522547140s. [Terminal](/home/legolas/rook2-experiments/bmi1-influence-screen-20261102-01/terminal-audit.json) SHA256 `4dfddf07f90b402bc6dcce4ddf5c359dbbcf90327f5c787ce9bdf799a06e4db1`; [preparation](/home/legolas/rook2-experiments/bmi1-influence-screen-preparation-20261102-01.json) SHA256 `889f88ddb5a2dc0e4fa102998fb0af4834311523eb1fe2355fd91edf5e001201`;371 frozen pins including321 direct-admission pins. Setup `b811f3a38d6a6d4a835606ca12ca2b1f3acf70eb`, direct closeout commit6335dc89. Owner376312/start13270374 is absent, no children remain and H8 is restored.

Exact preserved image42135 and direct image94b7/source50c81ffa, matched generic flags except crate identity fields, successful direct admission02f57850/21controls and strict original wire/work projection are bound in results/closure. V1 failures/clarification remain historical provenance only, with no waiver used for the direct image. No source/image/build/profile changes, tests, PGO or retune occurred. Three observations on three cases support no significance, full54/game extrapolation, production/performance qualification, adoption or automatic follow-on. Earlier timings, including the contended lazy screen, remain separate and unpooled. Raw products stay [external](/home/legolas/rook2-experiments/bmi1-influence-screen-20261102-01).
