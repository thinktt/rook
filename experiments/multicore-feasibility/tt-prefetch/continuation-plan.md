# Transparent continuation of the outlined-lowering admission failure

Source-only addition. All originally pinned source, plans, scripts,
`preparation.json`, and failed raw evidence remain unchanged. No new compiler,
tests, binutils, cold controls or Search lives have been executed by this source
stage. The parent independently reviews the actual outlined proof before launch.

The original pipeline at
`/home/legolas/rook2-experiments/tt-prefetch-20261101-01` passed both seven-test
rows and the generic build. It stopped at the lowering admission, which
incorrectly required inlining. The failed pipeline/result and every stage's
attempt/stdout/stderr are retained and pinned. It started no cold controls or
comparison lives. This continuation never repeats passed tests, rebuilds the
image, reruns objdump/nm, or repeats a started native life.

The exact image SHA256 is
`a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e`.
The source remains70 files, original preparation SHA256
`febe2f9b006841daec7c49073b9a5746a7f50b1e684977f89e32247a5250da39`.
Fresh root is fixed to
`/home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01`.
It copies only the exact built image, minimal build receipt/stderr/source-before
archive, and saved disassembly/nm output. Every copy is independently rehashed
and recorded. Build receipts continue to disclose their original output paths;
this is reuse of the original build, not a newly generated build receipt.

The continuation retains the original monotonic start40319351517455 and absolute
deadline42119351517455 (1800 seconds total). Time spent on the failure and repair
is included. No reset, retry or extension is permitted. Expiry stops before any
next stage. The only stages are outlined lowering (60 seconds), original cold
controls (45 seconds), original72 replay collector (1800 seconds clipped to the
original deadline), and independent raw audit (60 seconds). Existing per-life,
output, placement, process cleanup and housekeeping restoration bounds remain.
Each stage and final reconciliation rechecks original/new pins and preserves
the original lowering failure explicitly in the continuation receipt.

The new lowering proof uses the already saved objdump/nm output and one new
bounded `/usr/bin/readelf -rW IMAGE` receipt. It independently validates:

- nm bounds for outlined `RememberedTable::prefetch_position` at39ab0, size76hex,
  and actual ordinary visit at525c0, size27c4hex;
- every parsed helper/ordinary instruction byte against the bound ELF text,
  including objdump's wrapped continuation bytes;
- the two helper read-T0 instructions at39b0c/39b10, addressing the same live
  group base/48-byte stride and endpoint displacement47;
- actual ordinary indirect call at541bc: its encoded RIP displacement resolves
  to GOT slotfdb90, whose R_X86_64_RELATIVE relocation addend is39ab0;
- the five saved flag/depth/ply/table guard branches bypass that actual call to
 541c2, with their full bytes retained. Source pins supply field semantics.

No register-shape portability is claimed: this is a deliberately exact proof
for the archived image. Full helper/guard context and new relocation receipt
are saved. It does not observe TT values or claim dynamic hint frequency, cache
hits or performance. Any mismatch stops before cold/Search lives.

The original frozen `pipeline.cold` and `collect.py` are reused unchanged. The
six cells,72 lives,18 warmups,54 measured observations, rotations, original35/08/43,
both inventory flags, owner14/helpers6/4, H mask and no-idle policy remain exactly
as frozen. The original strict full-stream/placement/native auditor is also
reused unchanged for all72 rows. A narrow adapter replaces only stage topology,
preparation binding and outlined-lowering admission; it rechecks the archived14
test passes, original build/failure, every reused byte, original clock and H
restoration. The fresh pipeline carries the original schema for the unchanged
collector and an explicit `continuation` record; final audit has a distinct
continuation schema and reports0 new tests/builds.

Parent commands, after source review (not executed during preparation):

```
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/tt-prefetch/continue_freeze.py
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/tt-prefetch/continue_pipeline.py --preparation experiments/multicore-feasibility/tt-prefetch/continuation-preparation.json --output /home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01
```

The first command performs only source/receipt hashing and forbids subprocess
creation. The second is the sole continuation launch. It requires the fresh
root absent and original deadline still open. Source changes or mismatches need
an explicit preserved repair; no completed native life is automatically rerun.
