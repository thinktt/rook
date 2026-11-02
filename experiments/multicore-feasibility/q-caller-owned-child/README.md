# Q caller-owned child payload: source-only discriminator

The isolated candidate is
`/home/legolas/rook2-experiments/workspaces/q-caller-owned-child-20261102-01`.
It derives from the exact 70-file TT-prefetch source at
`/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01`.
The 71-file candidate changes only `src/quiescence.rs` and adds the test module
`src/quiescence/q_child_storage_tests.rs`. `source-ready.json` binds both source
maps and the compact `source.patch`. All baselines remain untouched. Nothing
has been compiled, tested, run, frozen for execution or inspected with binutils.

The first original Q child-construction point now inserts `node.child(...)`
directly into the iteration's existing `Option<Node>` and borrows its payload
for repetition and bounded reply probing. After the unchanged eligibility and
safety screens, `get_or_insert_with` constructs only if that Option is empty.
Recursion borrows the payload through `&mut Node`, rather than extracting an
owned Node with `unwrap_or_else`. A reply2 rejection still constructs once for
the original screen and then discards it; an earlier rejection still constructs
nothing. Every iteration begins with an empty Option, so searched retained
state cannot leak to the next sibling.

`Node::child`, Position application, public interfaces, ordinary search,
TT-prefetch, flags, features and thread behavior remain byte-identical. Both
history push/pop sequences, repetition ordering, reply-row lease, final own-king
safety, observer parent/arrival/stage/leave events and pop-before-stop propagation
remain at their original boundaries. The parent remains distinct and immutable
during child construction. No new production allocation, unsafe code, eager
transition, alternate policy, helper or persistent storage is introduced.

This is narrower than E66: it does not introduce its private unit-return child
application or attempt to remove Node::child's internal Position return copy.
It also leaves the entry parent snapshot intact, unlike E67. The parked early-Q
safety shortcut changed the admission order; this prototype preserves it.

Six focused source-only controls use the actual Q owner and compare against a
test-only legacy `take().unwrap_or_else` owned-local route. That control shares
the original numerical body and the new early insertion; it is not an independent
copy of the entire baseline Q implementation. At each witnessed construction,
the child is independently compared with unchanged `Node::child`. The controls
cover screened reuse at the same payload address, checked and special direct
construction (EP/promotion/rights), initial rejection and reply2 discard, actual
node-limit stops, exact observer event streams, owner retained/learning/work/PV,
candidate rows and history restoration. The unobserved control covers budgets
one and three with both inventory hooks and forced existing readiness. Under
branch transactions, history's full derived equality is additionally checked.
All route switches, extra constructions for expected values, addresses and
allocating witnesses are `cfg(test)` only.

These controls deliberately supply selected legal root rows through the existing
`replies_available` test entry to isolate each route. Such rows can be subsets;
they do not prove production complete-reply admission. The screened child's own
reply probe and reuse are real native paths. The eight inherited Q tests and six
Q-inventory tests remain literal and are listed for reuse, including normal
producer recursion, observed/plain equivalence and stops. Fixture assertions are
unverified until parent admission; no test pass is claimed.

After parent admission, the focused selector is `--lib q_child_storage` (six
tests), with inherited `--lib quiescence::tests::` and
`--lib quiescence::q_inventory_tests::` controls and existing `--lib tt_prefetch`.
No runner or timing recipe is activated here.

The later backend discriminator must inspect the actual consumed generic Q
owner and public Node::child for the retained a38 and candidate images. Parent
inspection identified baseline `visit_q_impl` at `0x4a0a0`, size `0x15f1`, and
`Node::child` at `0x238f0`. Parent source mapping attributes a `0x88` memcpy near
`0x4b1b4` to baseline Q line 487 (`prepared_child = Some(child)`) and another
near `0x4b3b6` to line 504 (`Option::unwrap_or_else`). The separate parent snapshot
near `0x4a119` maps to line 281 and is outside this change. These are supplied
baseline observations, not binutils work performed in this source task. Debug
line attribution alone does not establish full transport size, dynamic count or
cost. Candidate addresses and copy identities are not inferred from the source.

Require evidence that the screened-to-Option and Option-to-recursion transports
disappear or shrink without moving elsewhere, and disclose remaining child
return copies, frame size, stack traffic, branches, spills and code growth from
keeping the Option live across recursion. Park if actual lowering removes no
meaningful transport. E66's 0.287% and E67's 0.078% own-PGO changes make the
economic case weak. Owner-phases' child indicator includes all construction
arithmetic and Q screening; it is a candidate pool, not removable cost or a speed
bound. No timing, PGO, qualification or broader redesign is selected here.
