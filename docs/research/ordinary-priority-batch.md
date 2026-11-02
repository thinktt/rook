# Original-demand ordinary priority split: standalone test parked

The [owner-side diagnostic](../../experiments/multicore-feasibility/owner-phases/report.md)
found ordinary lists averaging 37.2 moves in one generic profile-35 life. Its
fixed-stride indicators separated approximately 477ns of priority calculation
from 449ns of ordering mechanics per call. Those are perturbed derivative
measurements, not c242 timings. The subsequent [early-order trial](../../experiments/multicore-feasibility/owner-early-order/report.md)
found no retained-build gain and did not measure timed-path activation.

One distinct possibility is to split **already demanded** ordinary priority
work at the original ordering point. The coordinator would score and partition
an initial contiguous part while one existing color helper scores the remaining
moves into its private preallocated key slot. After joining that helper, the
coordinator would consume the remaining keys in original input order, then run
the native gap-6/gap-1 ordering and copies. Both halves use the current position,
map, root, learning, ply and saved TT hint. This is neither speculative child
execution nor a promise that the final ordering mechanics can run in parallel.
Q's much shorter measured inventories are excluded from the initial hypothesis.

The first discriminator was a standalone persistent-helper kernel with a fresh
per-call input descriptor and an enclosing synchronous drain. It will compare
native and refactored owner ordering with a helper-split path on released root
positions; root/learning fixtures remained warm and the latter were synthetic.
The [completed test](../../experiments/multicore-feasibility/priority-batch-probe/report.md)
found the split median 4.432% slower than native serial, while consuming roughly
twice the CPU. Park this implementation without integrating it into Search. The
result is limited to the tested half split, warm roots and helper protocol.

The input list must remain immutable until the
helper's real read retirement; the owner alone owns partition scratch. The
native low-priority handling, reverse insertion of preferred moves and equal-key
ordering must remain exact. The synchronous private call must not return or
unwind while a helper can still read borrowed state, and no recursive search,
learning mutation or later IIO ordering can start before completion. A helper
failure requires actual retirement and the existing error policy, not a guessed
fallback result. Public/custom callers and incompatible optional features need
an explicit original path.

Reusing a color helper saves a fourth active thread but needs a second private
job kind and a sound interaction with the existing single-waiter, notification,
parking and terminal rules. It may also tax every FULL even when no priority
job runs. A separate fourth helper isolates that protocol but adds CPU and
another lifecycle. An owned per-job copy of all learning/root state could cost
more than the work; borrowing adds a strict lexical-lifetime obligation.
Historical empty roundtrip (~160ns) and half of the derivative's priority span
(~239ns) illustrate the narrow margin, not a lower bound or speed forecast.
The borrowed-FULL, inventory-worker and speculative-child negatives remain
relevant complete-cost warnings, but did not test this demand-time split.

The source contract had an independent Sol challenge; the helper mailbox was
implemented separately from Search. Any future integrated experiment
must preserve the existing leader, price disabled/common
paths, observe real job activation, use focused parity/lifetime controls and
compare complete search wall/CPU/RSS. It must not infer benefit from worker
utilization or treat a source-level arithmetic split as a speedup.
