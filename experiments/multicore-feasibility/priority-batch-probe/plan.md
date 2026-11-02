# Priority-batch kernel discriminator

This is a small pre-integration test of the original-demand split described in
[the source assessment](../../../docs/research/ordinary-priority-batch.md).
It does not change or run Search. Preserve the c242 leader and source69. The
probe uses an isolated source copy and an additional standalone binary.

Materialize the 54 released profiling root requests after their supplied move
histories, using the existing session/move code. Retain every root with at least
32 generated legal moves; fail rather than invent a case if none qualify. Bind
the fixture identity, material settings, root IDs and inventory lengths before
interpreting timing. Seed learning deterministically through native learning
operations to provide nontrivial keys; it is synthetic, not a reconstruction
of mid-search learning. Setup, maps and root contexts are outside timed loops.

For each selected list, compare exact output from native `tactical::order_by`
with a fixed half split: the coordinator scores and partitions the prefix while
one helper scores the suffix into a reusable fixed slot. After joining, the
coordinator consumes suffix keys in original order and performs the original
gap6/1 permutation and copies. Use the same pure native priority arithmetic.
Test mixed/tied keys, boundary sizes and actual generated moves. Every measured
mode must produce the same output digest; any mismatch stops the run.

Use four modes: native ordering with no helper, the refactored split algorithm
entirely on the owner, the same owner algorithm with an idle spinning helper,
and the actual owner/helper split. The helper is persistent within a life. Each
job publishes a fresh descriptor for the actual per-call input list and current
fixture state, and the enclosing call drains the helper before the borrows end,
including on unwind. Root and synthetic-learning fixtures remain repeated and
warm. The probe still omits actual search/TT/learning dependencies, dynamic
position history, real FULL/color-helper contention and an integrated fourth
worker's lifecycle. It is a discriminator for this kernel, not a bound on every
implementation.

Use 10,000 warmup and 200,000 measured orders per life, cycling the same
selected roots in input order. Use three fresh observations per mode, rotated
in three rounds; report each root, samples, median and range, timed wall and
process CPU, whole-life peak RSS, actual owner14/helper6 affinity and digest.
Do not sweep split sizes or admission thresholds. A bounded
supervisor owns timeouts and cleans up its processes. Preserve all failed lives
and do not silently repeat successes.

The single helper's slot needs a narrow ownership proof: release request after
job publication; acquire before worker reads; release completion after the last
input read/output write; acquire before owner consumes; a later request orders
output reuse after those reads. No forgettable borrowed job may escape the
enclosing operation. Owner panic/failure must drain the real job and stop/join
the worker before the scope ends. The repeated fixture corpus outlives both
threads; the per-call move list does not. This proof is not an integrated Search
lifetime proof.

An apparent win here authorizes no adoption or PGO claim: it only supports a
later actual-search design that prices fresh state, lifecycle and all effects.
A loss weakens this specific pre-shared split, but atomics, cache locality,
synthetic learning and implementation details keep it from ruling out all
priority or multicore approaches.
