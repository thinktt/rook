# Ordinary six-chain merge generic screen

The fixed winner-tree variant is parked. The sum of case search medians increased **1.1340% in mode1** and **2.7763% in mode3** against the original generic TT-prefetch image. All six case/mode median comparisons were slower. This closes this implementation and fixed screen; it does not bound other ordering algorithms or multicore designs.

All 48 fresh native lives passed the released original replay and actual placement checks: 12 warmups plus 36 measured lives, three observations per case/configuration, 560 ordered posts, and no retry. Owner14 was singleton-pinned before search input; mode3 also verified the named white6/black4 helpers. Every native/replay process exited0 and was reaped; the actual in-pipeline saved auditor exited0. The independent terminal saved audit and a closeout saved-only reparse agree. Frozen inputs, terminal receipts, restoration and 180s/life/1800s overall bounds passed. Housekeeping used CPUs0–3,8–13; this is not exclusive-host isolation.

Each image used `--owner-local-inventory --q-owner-local-inventory --tt-prefetch`, with `--threads=1` or `--threads=3`. There were no idle lives, PGO build, policy/threshold sweep, qualification or adoption.

Values below are median [minimum,maximum] across the three measured lives. Search and whole-native wall/CPU are seconds; RSS is Linux maximum KiB.

| Case | Variant | Search wall s | Whole wall s | Whole CPU s | RSS KiB |
|---|---|---:|---:|---:|---:|
| 35 | original1 | 4.543985 [4.380939,4.575563] | 4.551645 [4.388927,4.584068] | 4.544699 [4.382496,4.576786] | 19548 [19480,19596] |
| 35 | candidate1 | 4.570679 [4.522610,4.599137] | 4.579285 [4.530074,4.607091] | 4.572428 [4.523468,4.600543] | 19488 [19396,19500] |
| 35 | original3 | 3.698381 [3.682593,3.720977] | 3.707087 [3.691603,3.730935] | 11.094717 [11.047298,11.161737] | 19504 [19500,19580] |
| 35 | candidate3 | 3.860639 [3.835912,3.878155] | 3.870083 [3.844709,3.887903] | 11.580312 [11.507102,11.633892] | 19648 [19564,19696] |
| 08 | original1 | 0.391988 [0.386457,0.393914] | 0.398564 [0.394353,0.400758] | 0.394012 [0.388247,0.395509] | 19440 [19420,19512] |
| 08 | candidate1 | 0.396947 [0.394120,0.397401] | 0.405077 [0.402454,0.405803] | 0.399365 [0.396547,0.399481] | 19412 [19272,19508] |
| 08 | original3 | 0.360212 [0.359148,0.360326] | 0.369648 [0.368431,0.369653] | 1.081097 [1.078379,1.081596] | 19560 [19544,19624] |
| 08 | candidate3 | 0.370521 [0.369852,0.372982] | 0.379163 [0.379083,0.382610] | 1.112486 [1.110547,1.118458] | 19560 [19492,19588] |
| 43 | original1 | 3.435142 [3.432211,3.447135] | 3.443443 [3.439949,3.453725] | 3.436807 [3.433374,3.448490] | 19456 [19428,19584] |
| 43 | candidate1 | 3.498418 [3.451142,3.521271] | 3.506236 [3.458938,3.529005] | 3.499921 [3.452418,3.522597] | 19392 [19368,19648] |
| 43 | original3 | 3.175620 [3.158805,3.186710] | 3.185379 [3.167462,3.195435] | 9.526922 [9.474653,9.560092] | 19608 [19544,19732] |
| 43 | candidate3 | 3.203898 [3.203796,3.216181] | 3.213103 [3.212176,3.226244] | 9.611468 [9.610133,9.647370] | 19496 [19424,19660] |

| Sum of case medians | Search s | Whole wall s | Whole CPU s |
|---|---:|---:|---:|
| original1 | 8.371115516 | 8.393651953 | 8.375518 |
| candidate1 | 8.466043647 | 8.490598266 | 8.471714 |
| original3 | 7.234212255 | 7.262114116 | 21.702736 |
| candidate3 | 7.435058158 | 7.462349437 | 22.304266 |

Whole-native CPU increased 1.1485% in mode1 and 2.7717% in mode3; whole wall increased 1.1550% and 2.7573%. Search-median losses for35/08/43 were respectively 0.5875%/1.2650%/1.8420% in mode1 and 4.3873%/2.8620%/0.8905% in mode3. RSS is not summed. CPU includes all joined native threads and the released small preexec wrapper scope.

The preserved original is `a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e`; candidate is `21bc34bbc40f56c5f4b3ed6e2a76a0d84fdadf0713aba527ef4eec4a225a424f`. Source-v2 is bound by `47fc10224a00f03943a1ebbb3b2a03f9120b0a89d4aa65b18ca61c18b97c4ed4`; its zero/one-preferred fast path was present before execution. The source changes ordinary permutation only: 68 baseline files stay identical, two change, and one test module is added (70→71 files). Public/common/Q ordering remains original. The 8 default,9 branch-transactions and7 TT-prefetch focused executions plus one generic build remain separately bound in [focused-report.md](focused-report.md) and [focused-closure.json](focused-closure.json). Original v1 manifests/patches and aliases are preserved unchanged.

Both generic builds have matching actual toolchain/effective options (x86-64, opt3, thin LTO, CGU1, debug1, panic abort, no PGO). The ELF sizes differ by6,552 bytes (7,934,576→7,941,128). This whole-image result includes source/compiler/layout drift; it does not isolate tree bookkeeping, shifts, cache behavior or a dynamic cause.

Three observations per cell and three rotations across four configurations give descriptive medians/ranges, not a fully balanced design or confidence intervals. No causal attribution follows from the visible losses. The released checker validates exact original semantic posts/work projection, **not an independent cold final N/R ledger**. The tap omits cleanup `end(data)` quit; original checker success, native wait4 and joined ownership supply shutdown evidence. No broader behavioral or gameplay qualification is inferred.

Raw evidence: `/home/legolas/rook2-experiments/ordinary-six-merge-screen-20261102-01`. Terminal audit SHA256 `bb8a56d11024f5e529a350d38d1734a4c9f3758632376fd4146c0d9a16325f8c`; preparation SHA256 `8e8e1cd1add2c74de5aad627efd4c2146d382ccd884735929ec59db736f775c3`. [results.json](results.json) contains compact statistics/bindings; [closure.json](closure.json) binds this closeout. All 1,031 saved-file/input hashes remain in external `/home/legolas/rook2-experiments/ordinary-six-merge-screen-20261102-01/closeout-hashes.json` (SHA256 `c2d9cdfd7b9e173ef86d80cb1d2a9728682123002c53fad954d022d311b699ba`), rather than inline repo data.
