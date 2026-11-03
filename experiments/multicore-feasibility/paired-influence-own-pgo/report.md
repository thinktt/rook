# Paired Influence own-PGO/full54

The new image improves the matched search total at every thread count. Retain
`4c6bea27`/own profile `d5eb63bb` as the provisional research performance leader;
keep its source76 isolated and all previous artifacts preserved. Behavioral
qualification is separate and has not transferred from450e.

| Config | Search wall (s) | Whole-native wall (s) | Whole CPU (s) | PeakRSS range (KiB) |
|---|---:|---:|---:|---:|
| serial1 | 67.647064 | 68.073761 | 67.721981 | 19372–68764 |
| ccc3on | 57.280853 | 57.788630 | 171.857003 | 19412–68788 |
| current1 | 68.368039 | 68.808515 | 68.442516 | 19440–68820 |
| new1 | 66.775200 | 67.208716 | 66.851192 | 19476–68856 |
| current2 | 63.922793 | 64.433192 | 127.892545 | 19496–68780 |
| new2 | 62.470375 | 62.979621 | 124.983735 | 19512–68768 |
| current3 | 57.697762 | 58.205930 | 173.107813 | 19536–68964 |
| new3 | 56.020238 | 56.529083 | 168.080733 | 19432–68960 |
| current4 | 56.345021 | 56.859479 | 225.366869 | 19484–68984 |
| new4 | 54.655357 | 55.170663 | 218.606150 | 19492–68848 |

Each total sums54 cases, one observation per configuration/case, no warmup.
CPU covers all native threads over process lifetime; search wall is go-to-move.
RSS is a lifetime peak, not additive allocation. These are descriptive results.

| New/current budget | Search change | CPU change | Lower/higher/tied | All losing cases (search delta) |
|---|---:|---:|---:|---|
| 1 | -2.330% | -2.325% | 53/1/0 | 12 +0.021ms |
| 2 | -2.272% | -2.274% | 52/2/0 | 03 +0.756ms, 12 +0.915ms |
| 3 | -2.907% | -2.904% | 52/2/0 | 12 +0.049ms, 53 +3.624ms |
| 4 | -2.999% | -3.000% | 51/3/0 | 12 +0.074ms, 29 +2.330ms, 42 +27.576ms |

Case04 gives the largest absolute matched gain at every budget. The largest
matched4 loss is42 (+27.576ms,+1.582%); short12 is the worst relative2 loss
(+3.607%,+0.915ms). All losses are retained. New1 is1.289% below accepted
serial, with43/54 cases lower; one observation does not establish a universal
serial bound. New3 is2.201% below CCC3; new4 is4.584% below CCC3 for27.202%
more CPU. Against accepted serial, new4 saves19.205% search time for3.228x CPU.

Same-image new4/new1 saves18.150% wall for3.270x CPU. New4/new3 saves2.436%
for30.060% more CPU, with43/54 cases lower;43 is the largest absolute loss
(+70.217ms) and32 the worst relative (+3.196%). Both options remain useful.

216 joint training lives (54×budgets1–4) fed one canonical merge, one actual
same-sorted-input/equal-weight byte-identical independent remerge and one use
build. Both inventory hooks are requested; TT is off1/on2–4. The historical450e
mix instead trained432 mode-major off/on lives and serialized cold colors
reports. Source, profile population/order, serialization and layout effects
remain combined. The numerical-builder gain is also seen with one thread;
this experiment does not isolate it from those changes.

All766 native lives passed:216 training,540 comparisons and10 idle probes.
Strict original comparison streams include6,240 posts; training includes2,496.
Six numerical controls and generic64 evidence were reused. All208 fixed per-life
and4 aggregate availability guards passed (minimum per-life ratio0.953475).
Short03/12 remain in results and weighted totals. All10 idle probes record0 CPU
ticks, at tick resolution. Actual roles/affinities14/6/4/2 and pre-input gates
passed with H8 housekeeping; this is not proof of host isolation.

All6 stages and actual joined controller/auditor waits exited0; no native repair,
retry, new source variant or extra merge occurred. In the original3000s clock,
pipeline state was written after restoration at1739.410s, its in-process final
saved audit ended1754.517s, and independent terminal supervision ended1796.264s.
The state timestamp is not the controller exit time; that exact time was not
recorded. Recorded owned PIDs were absent and affinity restored before release.

[results.json](results.json) contains the concise totals, artifact identities,
per-case brief changes and loss summaries. Its hash-bound external detailed
record retains the full54×10 table, exact schedule, all ratios and native/audit
metadata. [closure.json](closure.json) binds the full manifests, terminal audit
and actual wait receipt. Full raw data and bulk records remain outside Git.
Setup is `ee4727259bb122918bae12afce439b79fbaefd51`; terminal audit SHA is
`9ddfa1fdf8e42a22c965e2e270df5219c4d7d653af2725db914d48029287875c`.

The owner selected separate exact-image local behavioral preparation. No following
native lane has started. No significance, independent cold final N/R ledger,
King/Bee/full3288, production/performance qualification, source adoption or release
approval is claimed. Prior timings remain separate and unpooled.
