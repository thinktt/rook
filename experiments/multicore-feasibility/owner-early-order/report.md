# Early ordinary ordering: no retained-build gain

Park this variant. Across three generic cases, early ordering was 0.346% faster
than the same new image with the option off, but 0.550% slower than the retained
generic build. The same-image effect is small, and the new build's off mode was
0.899% slower than the retained build. These measurements do not establish why.
The retained c242/profile 1a81 research leader is unchanged; no PGO or adoption
is selected on this evidence.

Each cell is the median of three measured search-wall observations, in seconds;
one warmup per cell is excluded. The sum is across these three cases, not a
full54 result.

| Case | Retained 1 | Retained 3 | New 1 | New off 3 | New on 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 35 | 4.441513 | 3.700426 | 4.466554 | 3.732828 | 3.721725 |
| 08 | 0.387424 | 0.363284 | 0.388751 | 0.367885 | 0.365889 |
| 43 | 3.467454 | 3.189442 | 3.457250 | 3.217647 | 3.205408 |
| Sum | 8.296391 | 7.253152 | 8.312555 | 7.318360 | 7.293023 |

On/off ranges were separated only for case 35; cases 08 and 43 overlapped.
On mode lost to retained 3 by median in all three cases, with separated losing
ranges on 43. New 1 was 0.195% slower than retained 1 by summed median. Summed
joined CPU medians were 8.300870/21.758065/8.317054/21.955035/21.879449 seconds
in the table's order. Across measured lives, individual peak RSS values ranged
from 19,248 to 19,780 KiB. Three observations per cell do not establish
statistical significance or host exclusivity.

The candidate runs the unchanged ordinary sorter in the existing owner-local
generation hook only when the list has at least 32 moves, the pair still looks
pending, root values pass a conservative bound, and the checked/depth guard
precludes an intervening recursive null search. Otherwise it sorts at the
original demand. Original accounting and later IIO stay in place; the optional
branch-transactions feature always takes the original ordering path. Tests force
the new path, but there is no timed-life activation-frequency witness. A pending
hint, short join or small same-image difference therefore cannot be attributed
to useful overlap or any particular instruction.

An independent source-only adviser challenge found no intervening priority
input mutation under the literal no-null guard, and identified arbitrary
public root values as a speculative-arithmetic hazard. The trial's root-value
fallback addresses that concern. The challenge reviewed the proposal, not the
final implementation, and did not establish a performance benefit.

Fifty focused controls passed, including the new tests both normally and with
branch-transactions enabled. Two cold thread-configuration checks passed. The
60 original protocol replays produced 700 exact ordered posts; a separate
saved-raw audit verified native and replay exits and observed owner14/helpers6,4
placement. Five fresh idle probes subsequently passed; each observed zero
process ticks during about 250ms at 100Hz, not proof of zero CPU use.

The original one-pass collector remains **incomplete**: after all 60 searches,
its first idle attempt failed before input because an adapter omitted an import.
The failed supervisor exited after cleanup; its native and supervisor PIDs were
absent afterward. The five idle checks ran separately with the missing helper
bound in memory; no search, successful test or successful build was repeated.
Earlier, the first test compile failed on a private helper call and was repaired
in test code only. After the successful tests/build, admission also found an
archived control output missing; one exact file was restored from the preserved
byte-identical d71 image, verified against its receipt and archive manifest.
Both failures, the restoration and distinct CPU-placement windows remain in the
raw record; all work stayed under the original deadline.

The concise [results](results.json) and [closure](closure.json) bind the
[source patch](source.patch), [preparation](preparation.json), separately
validated idle follow-up, and preserved failures. Raw output is under
`/home/legolas/rook2-experiments/owner-early-order-20261101-01` and `-02`.
This is a bounded research result, not c242 qualification or a release.
