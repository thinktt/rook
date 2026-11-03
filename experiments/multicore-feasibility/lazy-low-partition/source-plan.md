# Lazy low-prefix materialization: source prototype

The selected source changes only shared `tactical::order_by` on exact paired76.
Canonical source, binaries, profiles and previous experiments remain untouched.
The isolated workspace is
`/home/legolas/rook2-experiments/workspaces/lazy-low-partition-20261103-01`.
This is source ready, uncompiled and untested; parent owns later admission.

The original single loop and single `priority_for(movement)` callsite remain.
While `first == MOVE_CAPACITY`, low moves only increment `low`. At the first
preferred move, a nonempty original low prefix is copied once to scratch;
the original reversed preferred write then executes. Subsequent low writes,
gap6/gap1 sorting and final copies remain native. If every score is <=1, return
only after every callback has executed. No types, workspace layout, CLI, score
function, map production, learning or worker change is included.

All callbacks see the original moves once in original order. Before the first
preferred move, input positions `[..low]` are exactly the stable low subsequence;
copying them reproduces the old scratch prefix. Thereafter the old partition
invariant applies. Preferred+low never exceeds n<=512, so the prefix and reversed
tail cannot overlap. The all-low result is the unchanged input. Mixed results
use the original preferred reversal, <=1 stable suffix, unsigned priorities and
strict-comparison modulo-six/final-pass ties. No priority, relation charge,
history read, supplied-map authority or candidate visitation moves earlier.

Scratch cells read by a later call are written by that call: every used low
move is copied/appended and every used preferred move/key is stored. Unused
stale cells are private and irrelevant. A callback panic occurs before either
version copies output into the list; the full list remains unchanged. The
unwind-only control also reuses scratch after that panic. No arbitrary unsafe
aliasing or private scratch byte-equality promise is added.

Seven focused declarations compare the actual owner against a literal frozen
paired76 `order_by` body: all-low and deterministic mixed lengths0..512; first
preferred0/1/6/255/511 and all512 preferred; max-u32/0/1/ties; duplicate opaque
Move callback traces; full arrays including unused tails; mixed/all-low/empty
scratch reuse; and callback panic/list preservation/reuse under unwind. A
separate explicit nine-item fixture derives its gap6 tie permutation from the
released contract, without the frozen loop oracle. Existing tests are unchanged.
These are drafted checks, not passing results. Parent may run the focused tests
and inspect actual lowering before selecting any engine comparison; no native,
PGO, sweep or automatic follow-on is authorized by this file.

This removes scratch and final-list writes for all-low lists. On mixed calls,
the original prefix is still written: scalar stores become one bulk copy,
with an extra not-yet-materialized check and first-prefix copy cost. No event
frequency, exposed-time bound or speed claim follows from owner samples.

Historical distinctions: [E49](../../../evidence/ordering-equal-length-source-preparation-20261019-01/review.md)
changed workspace slice geometry to reduce bounds checks; its
[own-PGO decision](../../../evidence/ordering-equal-length-pgo-decision-20261019-01/README.md)
parked a0.182% gain. [E54](../../../docs/decisions/0039-six-stream-ordering.md)
replaced the final permutation pass with six-stream merging.
[E55](../../../docs/decisions/0040-small-ordering-entry.md) avoided that helper's
entry setup for <=6 preferred moves while keeping partition and copying.
The later [six-chain variant](../ordinary-six-merge/report.md) also retained
partitioning. This prototype changes only when the original low prefix is
materialized; it does not revive those sorters or their small-list routes.

The external source map binds76 baseline members to77 candidate members:
75 unchanged, `src/tactical.rs` changed, one focused-test module added, none
removed. The source-ready record binds that map, this plan and the forward patch.
