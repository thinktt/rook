# Demand-only cache generic screen

**Park this exact unchanged cache policy; no PGO, retune or adoption.** ON/OFF sums of case search medians rose0.259% at1 thread and1.203% at4; CPU rose0.258%/1.201%. All three ON/OFF medians rose at both budgets. Every measured ON/OFF range overlaps. Complete ON/old ranges separate only on08 at both budgets;35/43 overlap.

| Config | Search median-sum (s) | CPU median-sum (s) | Whole-wall median-sum (s) | Active peakRSS KiB |
|---|---:|---:|---:|---:|
| old1 | 8.209684 | 8.213553 | 8.236701 | 19464–19696 |
| off1 | 8.228886 | 8.233087 | 8.257543 | 19488–19748 |
| on1 | 8.250179 | 8.254364 | 8.276733 | 19484–19804 |
| old4 | 6.976966 | 27.906856 | 7.008625 | 19380–19892 |
| off4 | 6.990097 | 27.959369 | 7.021748 | 19476–19804 |
| on4 | 7.074163 | 28.295226 | 7.105830 | 19412–19856 |

| Case/budget | OFF median [min–max] ms | ON median [min–max] ms | Search change |
|---|---:|---:|---:|
| profile-35/1 | 4394.817 [4351.454–4434.478] | 4403.674 [4356.515–4446.140] | +0.202% |
| profile-35/4 | 3425.572 [3399.893–3478.044] | 3467.762 [3434.840–3505.553] | +1.232% |
| profile-08/1 | 399.743 [393.318–403.875] | 403.767 [397.739–409.311] | +1.007% |
| profile-08/4 | 358.337 [352.248–362.117] | 362.515 [360.647–363.132] | +1.166% |
| profile-43/1 | 3434.326 [3406.599–3499.203] | 3442.739 [3386.915–3467.499] | +0.245% |
| profile-43/4 | 3206.188 [3187.179–3234.443] | 3243.886 [3209.755–3252.647] | +1.176% |

Each config/case has six measured fresh processes, occupying all six slots once; medians average the middle pair. Eighteen warmups remain retained, excluded from medians. OFF/old search drift is+0.234%/+0.188% at1/4; complete ON/old is+0.493%/+1.393%, with CPU+0.497%/+1.392%. [results.json](results.json) retains all per-case effects and18 compact median/range cells; full six-sample arrays are hash-referenced externally. These distinct comparisons do not support causal subtraction or a general rejection of demand caching.

All132 lives/1470 original posts passed:126 searches plus six250ms idle probes. All63 mode1 guards passed (minimum0.965767); idle guards are inapplicable. All132 actual PID/exe/argv/key witnesses passed before first input; labels are not hit counts. Internal readiness sampling stayed unchanged; cold colors serialization alone was omitted. No new observer/census,hit-rate claim or instruction trace.

Idle ticks were0 throughout. Native idle wall259.818–261.906ms includes250ms idle; CPU2.069–3.210ms. Controller startup43.222–44.769ms and shutdown20.902–21.542ms have different, non-additive boundaries. RSS peaks are per lifetime, not allocation sizes. Native CPU/wall totals remain separate from median-sums.

The ORIGINAL900s main-entry clock (imports precede main) contained collection401.060563s,state403.528094s and joined independent-auditor finish449.982356s. Actual controller/auditor waits were0; root observed396 selected PIDs absent/H8 restored with240 entries. Resources were released before polish.

Unrun prep01/final01 and the pre-data owned-deadline adapter fix are preserved. Root corrected a case-label-only metadata calculation; no data, native retry or clock changed.

Exact5bc89 cache78 versus retained9eeb paired76 remain immutable; checked4c6/d5eb/1f3 stay protected. Setupe7bca01e/prep198825c3 binds290 external inputs. Terminal450bc00e/actual-wait850b567f/root-check receipts are hash-bound in [closure.json](closure.json); full raw/maps stay [external](/home/legolas/rook2-experiments/demanded-influence-cache-screen-20261103-01). No full54/regular12/qualification,source promotion or following lane is selected.
