# Pawn helper followed by ordinary inventory

Source-only reserve reviewed by Imp2. Unimplemented and unmeasured.

**Distinct, source-feasible unpriced reserve.** The targeted history does not
show this exact graph. [Whole-FULL+inventory3](after-colors-dataflow-choice.md)
was a separate FULL consumer plus inventory consumer; inventory4 added a third
color-packet consumer while pawn work remained local. Cache-peer4 already has
a pawn reader. Appending G adds no reader/thread/pickup. Cache-peer notes explicitly
retain owner-local inventory, not pawn→G.

The seam is private `full_ordinary_inventory` (`evaluator.rs:837–851`), with
coherent row[p] permission. The packet already owns
the complete Position required by unchanged `generate_legal`; no root, TT,
learning or extra Position publication is needed. It lacks an optional inventory
request/destination loan and activation-local completion receipt. Public/Q/FRESH/
observed calls must not acquire that private row permission implicitly.

In `run_pawn:842–861`, select the actual cache and compute the pawn chain, then
generate before ending that reader's access and publishing pawn.done. A direct
row write requires a lexical exclusive loan that drains real pawn-reader access
on every return/unwind before row reuse. Existing Flight/stop bits
alone do not encode that loan. No owner-local generator may concurrently write
the assigned row; that winning hook must be suppressed for the assigned flight.
Generation failure cannot trigger local pawn reselection: preserve/recover the
actual mutated cache or poison the evaluator.

Settle before FULL returns. Parent bounds/null handling precedes original G
(`ordinary.rs:823–882`); descendants use higher rows. A local prepared receipt,
not row length/latest epoch, survives null continuation. Original generated
charges, terminal tests, ordering and extension setup stay at demand; discarded
lists earn no logical G credit.

Strongest objection: moving G onto a busy helper creates P+G on the join,
while current owner G can overlap P and colors. It helps only with sufficient
paired slack/start advantage; it can extend FULL before later cutoffs discard
the list and displace useful owner work. Historical190–370ns G and76–98% demand
do not price current pawn tails. Inventory4 lost despite near-total readiness.

The bounded adviser challenge confirms a narrower necessary condition. Let P be
pawn completion, O the owner's hook entry, C the color-pair completion and G the
same generation cost on either lane. When the owner hook runs, baseline join is
`max(C,P,O+G)` and the proposal is `max(C,P+G,O)`. For P>=O the proposal cannot
improve that join. Color completion alone is insufficient: P<O is necessary for
start advantage, and G must not already be hidden. Unequal lane costs, original
demand and complete transport/loan costs remain unpriced. Positive-depth
activation restoration is not a drain of a lent destination row.

Retain this as a reserve, not immediate implementation priority. A bounded read
of existing same-epoch readiness records may establish whether P/O were actually
observed; it authorizes no new observation or inference from unrelated medians.

That existing-evidence check is now closed: `PawnResult`/`run_pawn` have no pawn
producer-end timestamp. The existing owner marker and readiness histograms pair
the owner with WHITE/BLACK, without an ordinary-participant tag. Cold done epochs
prove retirement, not P/O timing. Valid paired counts and a P<O distribution are
unavailable, not zero. No new collector or census was built.

If selected, the smallest decisive discriminator is one matched mode4
whole-search comparison against unchanged owner hooks, pricing loan/code changes,
elapsed time and joined CPU with exact replay/work/state controls. No new slack
observer or policy is selected. No implementation/runtime work occurred.
