# Original-demand priority split: standalone kernel parked

The tested two-thread priority split was slower than native serial ordering on
this fixed, warm kernel. It does not justify integrating this transport into
Search. This result does not rule out other batch sizes, protocols or parallel
work; none was tested here. The retained three-thread c242 image is unchanged.

One generic source69 derivative built a standalone binary, with no Search change
or PGO. All six focused tests passed. Twelve fresh lives (three per mode, rotated)
validated exact ordered inventories and matching digests. Each life warmed 10,000
orders and timed 200,000. Of the 54 released profiling requests, 26 actual final
roots had at least 32 legal moves; the selected lists had 34–52 moves and came
from 12 distinct supplied move histories. Root parameters were bound to the
actual side; learning and alternating legal hints were synthetic. The same roots,
maps and learning state were reused throughout each life.

| Mode | Wall ns/order, median (range) | Process CPU ns/order, median (range) |
|---|---:|---:|
| Native serial ordering | 496.203 (493.455–499.786) | 496.008 (493.330–499.724) |
| Refactored serial split algorithm | 495.616 (494.544–501.555) | 495.494 (494.473–501.472) |
| Refactored serial, idle spinning helper | 505.865 (504.963–507.469) | 1007.176 (1004.014–1026.139) |
| Owner-prefix/helper-suffix split | 518.193 (511.757–519.591) | 1038.109 (1011.221–1039.416) |

The split median is 4.432% above native, 4.555% above refactored serial, and
2.437% above the same algorithm with its helper spinning idle. Its three wall
observations exceed the ranges for native and idle in this run. These are three
short observations, not confidence intervals or a Search speed prediction.
Process CPU includes both threads. Whole-life wait4 peak RSS ranged from 19,032
to 20,428 KiB across all lives; this includes the direct fork/exec prefix and
is not an isolated measurement of worker storage.

Every timed order resets its actual used move slice. The split publishes a
fresh borrowed-input descriptor, runs the owner's prefix and helper's suffix,
acquires real completion, consumes suffix priorities in original order and
executes the native gap-6/1 ordering. Each mode also folds the ordered list into
an order-sensitive digest, so the reported time is the complete measured loop,
not priority calculation or transport alone. Setup, exact cold validation,
helper startup and joined shutdown are outside the timed loop but inside the
whole-life receipts. Repeated hot contexts, synthetic learning, the digest, lack
of Search/TT updates, no existing color helpers, and a dedicated spinning helper
all limit generalization. Test-build unwind controls demonstrate scoped drain;
the release build uses panic=abort, which terminates the process instead.

Owner CPU 14 and helper CPU 6 were verified by each driver; their siblings 15
and 7 were left outside the specified housekeeping mask. Housekeeping used
0–3,8–13 and was restored by the supervisor. This guest placement is not proof
of uninterrupted host exclusivity. The single 900-second supervised pipeline
completed in 32.735 seconds; its two test stages, build and all 12 lives exited
zero, with no retry. A separate saved-raw audit reproduced the original audit
byte for byte.

The frozen [plan](plan.md), [source patch](source.patch),
[preparation](preparation.json), and [closure](closure.json) bind the setup,
image, exact workload, receipts and audit. Raw evidence remains at
`/home/legolas/rook2-experiments/priority-batch-probe-20261101-01/`. The image
SHA256 is `b2ed4269654fdfc915d004eb32d0d95b127602cfe56351ae77fff81ed1d8856a`.
No PGO, full-search performance, qualification, adoption or release follows.
