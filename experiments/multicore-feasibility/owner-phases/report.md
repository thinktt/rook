# Profile-35 owner-side diagnostic

The isolated generic derivative completed its eight focused tests and all three
original profile-35 replays. Each replay produced the same 13 posts, move d8c8,
N=3,746,843 and R=10,506,351. The observed coordinator was on CPU 14 and the
two helpers on CPUs 6 and 4. The build, all native lives and the terminal audit
exited successfully; 59 saved raw files were independently hash-checked.

This image derives from the retained leader's source but has different code and
no PGO. In one observation per mode, its search wall time was 3.754 seconds
with observation off, 3.817 seconds with counters, and 3.868 seconds with
timing. The latter two were 1.67% and 3.03% slower than off in these single
lives; these differences are not repeatability estimates.

The timed life sampled every 256th call in each family. Multiplying the sampled
mean by the call count gives the following *rough work-pool indicators*, not
measured exclusive wall totals or percentages of c242:

| Owner operation | Calls | Samples | Mean sampled span | Weighted indicator |
| --- | ---: | ---: | ---: | ---: |
| Coherent Influence build | 2,086,736 | 8,151 | 216 ns | 450 ms |
| Child construction | 3,908,267 | 15,266 | 109 ns | 427 ms |
| Null-child construction | 102,944 | 402 | 29 ns | 3 ms |
| TT probe | 1,661,201 | 6,489 | 112 ns | 185 ms |
| TT store | 1,476,322 | 5,766 | 37 ns | 54 ms |
| Ordinary priority scores | 741,244 | 2,895 | 477 ns | 353 ms |
| Ordinary ordering mechanics | 741,244 | 2,895 | 449 ns | 333 ms |
| Q priority scores | 1,210,009 | 4,726 | 83 ns | 101 ms |
| Q ordering mechanics | 1,210,009 | 4,726 | 76 ns | 92 ms |

Ordinary ordering inventories averaged 37.2 moves in the counted life; 560,681
of 741,244 contained at least 32. Q inventories averaged 3.5 and about 97%
contained at most seven. On sampled ordering calls, keys were materialized
once before the original ordered permutation, so the separate spans include
different locality and key-delivery costs. TT spans exclude caller-side group
selection and request construction. Child construction also includes Q
screening and does not establish the cost of removable copies or entered edges.

The empty wall-clock bracket averaged 22.6 ns in a cold calibration. No
subtraction was applied. Timed spans can include interruption; fixed-stride
aliasing, changed code layout, cache effects and the existing readiness-based
inventory hooks can affect them. Existing helper readiness is useful context,
but cannot be added to these estimates to claim available overlap. These
results identify places to investigate; they do not establish a speedup,
qualification or the retained image's time breakdown.

The concise [results](results.json) and [closure](closure.json) bind the
[source patch](source.patch), [preparation](preparation.json), image and raw
audit. Raw output and build products remain in
`/home/legolas/rook2-experiments/owner-phases-20261101-01`.
