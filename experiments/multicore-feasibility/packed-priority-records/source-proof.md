# Packed preferred records: source checkpoint

This selected source-only prototype derives from exact paired76 at
`/home/legolas/rook2-experiments/workspaces/paired-influence-20261102-01`.
Its isolated compiler inputs are at
`/home/legolas/rook2-experiments/workspaces/packed-priority-records-20261104-01`.
Only Cargo inputs and src were copied. Canonical/main/reference and all prior
artifacts remain outside write ownership. No Rust import, syntax/AST check,
compilation, test, binutils, engine, timing or Git command ran. Parent owns any
later native discriminator after the current copy screen.

## Fixed representation and domain

`OrderingScratch` now contains one `[u64; MOVE_CAPACITY]`, with capacity still512.
It has4096B nominal payload instead of3072B and u64 alignment (8 on x86-64)
instead of4. No allocation, field in Node/Position, mode, flag, score function,
learning rule or logical charge is added. Preferred records contain the complete
u32 priority in bits32..63 and the complete Move u16 in bits0..15; bits16..31 are
zero. Construction/extraction is integer conversion, not unsafe padding access.
Low records keep the Move and discard their unused priority, as the old owner did.

`MoveList::as_slice` still validates len before the first callback. For every
valid n<=512, after t processed items, low+(512-first)=t. A low write uses the
next unused prefix cell; a preferred write decrements first into an unused tail
cell. Thus the regions never overlap, including all512 low or all512 preferred.
Every consumed scratch record was written in this call; stale cells do not enter
sorting or output. All callbacks execute once in original input order before
any output-list write. A callback panic leaves the full original list untouched.

The private `priority_record_sequence` executes the original gaps6 then1 and
insertion indices. It loads the previous whole record once in source and shifts
it only when its extracted high32 priority is strictly lower than the pivot's.
The cursor guard makes subtraction/indexing valid. Equal keys never compare Move
bits, padding or a new tie-break. Preferred reversal and the stable0/1 suffix are
unchanged. Two final unpack loops write exactly n Moves, preserve all16 bits and
leave len and the unused list tail untouched. All-low calls still partition and
unpack; no lazy-low shortcut is included.

Public `priority_sequence` is literally identical, retaining its original
parallel-slice API, unsigned values, unequal-length and panic behavior. The
entire existing tactical tests module is byte-identical.

## All workspace consumers and prospective controls

Field-use review found old moves/priorities accessed only by tactical::order_by.
The new records field is likewise private to that owner and its constructor.
Ordinary900 and Q373–379 borrow Search.ordering; branch journal92 owns a local
workspace; public tactical::order owns a local workspace. Search embeds it at
engine68 and initializes it in new247/research_clone177. These paths retain their
source signatures and ownership, while their actual layout/initialization/frame
costs may change. No persistent per-ply workspace was introduced.

Exactly one new independent test declaration exercises the ACTUAL order_by,
not only the unchanged public sorter. Its reference reverses preferred indices,
stably sorts modulo-six classes, then stably sorts the combined classes and
appends original-order low indices. It covers every valid length0..512 with
all0/all1/all2/mixed unsigned keys, an explicit non-original-stable tie fixture,
duplicate callback traces, every16-bit Move value in bounded512-entry blocks,
full arrays/tails, scratch reuse and unwind-only callback interruption/reuse.
Size/alignment assertions are drafted, not observed.

The exact enclosing module and selector are:

`tactical::packed_priority_record_tests::packed_order_by_matches_prescribed_partition_and_permutation`

Prospective default selection is `cargo test --lib <that exact selector> -- --exact`;
branch selection adds `--features branch-transactions` before the selector.
The source-ready record lists literal argv arrays and expected full names for
both, plus all seven preserved `tactical::tests::` names. No command was run.

## Costs and historical disposition

Whole-record shifting may consolidate separate Move/key memory operations, but
comparison can instead become a key load followed by another record load. Key
extraction,8B versus6B preferred traffic, potentially8B versus2B low stores,
strided final Move unpacking instead of two memcpy routes,4096B initialization,
embedded Search/Session layout and public local-workspace frames remain costs.
No removed-copy, bounds-check, stack-neutrality or speed claim is made without
actual lowering. The unchanged public routine's tests alone cannot validate the
new compiled production consumer.

The [prior packed triage](../../../evidence/packed-ordering-source-triage-20261019-01/review.md)
deferred this exact mechanism without measurement after correcting256 to512.
E49 changed slice geometry; E54/E55 and the six-chain trial changed permutation
machinery/entry. This prototype chooses none of their algorithms or shortcuts.
Old sample-family totals do not price record shifts or provide a savings bound.
