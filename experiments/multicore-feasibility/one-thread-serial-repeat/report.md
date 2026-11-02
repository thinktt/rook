# One-thread overhead against accepted serial

Candidate cccf retains positive aggregate one-thread overhead in both mirrored original54 passes: **+0.752635%** and **+0.497185%**, pooled **+0.625010%** search wall. The earlier single pass was +0.735797%. These fixed-image observations support close net performance on this 54-case suite, with visible pass and case variation. They do not establish an exact future within 1% bound, causal threading overhead, significance or qualification.

Accepted serial 5cf uses its original empty options. Candidate cccf uses exactly `--threads=1 --owner-local-inventory --q-owner-local-inventory`, TT prefetch OFF. Exact paths/SHA identities and the closed prior 702-life evidence are bound in preparation and results. No build, retraining, warmup, idle probe, retry, replacement life or native follow-on occurred.

| Pass | Config | Search wall s | Whole CPU s | Whole wall s | RSS mean / max KiB |
|---|---|---:|---:|---:|---:|
| 1 | serial1 | 68.402420107 | 68.541138 | 68.881544535 | 22214.741 / 68744 |
| 1 | new1 | 68.917240988 | 69.060843 | 69.399728420 | 22246.000 / 68732 |
| 2 | serial1 | 68.295279759 | 68.395028 | 68.734768227 | 22177.407 / 68640 |
| 2 | new1 | 68.634833331 | 68.730207 | 69.064660479 | 22280.074 / 68684 |
| Pooled | serial1 | 136.697699866 | 136.936166 | 137.616312762 | 22196.074 / 68744 |
| Pooled | new1 | 137.552074319 | 137.791050 | 138.464388899 | 22263.037 / 68732 |

Whole-CPU overhead is +0.758238% / +0.490063%, pooled +0.624294%; whole-wall overhead is +0.752283% / +0.479950%, pooled +0.616261%. Candidate search is higher in 46/54 and 40/54 cases, lower in 8 and 14, with no ties. 34 cases are higher in both passes, 2 lower in both, 18 change direction; pooled per-case search is higher in 47/54. Pass2 search wall changes by −0.156632% for serial and −0.409778% for candidate relative to pass1. The two pass overheads differ by 0.255451 percentage points.

Largest absolute candidate savings are profile-17 in both passes (23.763 ms / 26.695 ms). Largest losses are profile-49 in pass1 (44.907 ms) and profile-04 in pass2 (70.985 ms). Full paired effects, relative outliers, raw/hash maps and native argument bindings remain in the external terminal audit.

All 216 fresh lives (216 unique native IDs) and 2496 ordered posts passed the original strict semantic wire/work and placement audit. The mirrored order has 27 occurrences/config/pair-slot/pass. Both configurations have one native task pinned to CPU 14 before input; inherited pre-exec affinity remains the original `[6,14]`. There are no helper threads. H0-3,8-13 housekeeping applied 216 times and restored 208 identity-matched tasks. All 108 serial colors reports are absent; all 108 candidate reports are disabled budget 1; no missing fields were imputed.

Pipeline session 89748, PID 130296/startTicks 8556694, exited 0. Its supervised saved audit exited 0; the terminal saved-data audit also exited 0. Collection, restoration and terminal audit completed in 411.251s under the original 1800s deadline. No relaunch or clock reset. Quiet window released to parent before report preparation.

CPU is whole joined-native CPU; RSS is lifetime peak usage, not allocation size. Exact wire/work projection is not an independent cold final-N/R ledger. Guest affinity does not establish exclusive host isolation; host, order and cache drift remain. No fresh PGO lowering/cause, significance, broad speed/strength, qualification or adoption conclusion. Prior mandatory/regular 12 evidence does not transfer to cccf.

Terminal authority: `/home/legolas/rook2-experiments/one-thread-serial-repeat-20261102-01/terminal-audit.json`, SHA256 `87c6d54dd98f9f33da37d56d22254024cbe6dc0fc2bba3de495ea8abe25cdf33`. Pass/pooled memory min/max/mean and peak sums, exact images/options, operational clock and compact outcomes are in `results.json`. Normal speed policy applies; tool controls do not verify live runtime speed.
