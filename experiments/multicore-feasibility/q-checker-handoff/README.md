# Exact Q checker-result handoff: source-only prototype

The isolated workspace is
`/home/legolas/rook2-experiments/workspaces/q-checker-handoff-20261102-01`.
It derives from the exact 70-file TT-prefetch source70. Only `movegen.rs` and
`quiescence.rs` change, plus one new test module (71 source inputs). This does
not compose the separate Q caller-owned-child prototype. Existing child return,
Option storage, parent snapshot, Position and Node::child remain unchanged.
No build, test, engine, binutils, profile or execution freeze has run.

The original Q projection already calls ordered_attackers::<2> to classify
checking and the special direct-plus-discovered bypass. The new private
ProjectedCheckers token retains its exact two squares and a u8 count (three
bytes), with private fields and query-only construction. Its flags preserve
the original definition; false special-double does **not** imply one checker.
A moved-to third route remains absent from the capped pair.

Only coherent private Search with DIAGNOSTICS=false and an unobserved Q caller
can hand off that token. Branch-transactions and child-preparation feature
builds conservatively retain original discovery. The handoff is consumed only
at the existing nonrepeated reply-probe call, after unchanged Node::child,
history push and repetition. Normal standalone/session/public/diagnostic/observed
paths still call legal_replies_up_to_two without a token. Session adjudication
at session.rs:274 remains byte-identical.

Both APIs reach one source generation body. It still clears the row, looks up
the actual child king, then either consumes the supplied pair or performs the
original ordered query. The entire remainder from EP prefix through castling,
GenerationSafety, king-early capped witnesses, pawn prefixes and all piece loops
is literal baseline text. Thus a 0/1 result leaves the same complete reusable
row; a result2 retains the same bounded witness ordering and original rejection.
No query, generation, policy, history or safety operation moves earlier.

The private API precondition binds the token to this exact projected child,
king and attacking side. Its compact value is not a general checked-state cache
or an identity-validated public object. The source call site supplies it for
the same movement and child within one lexical iteration; there is no queue,
cross-child reuse, persistent field or worker transfer.

For an admitted native move, maintained parent planes and projected replacement
produce the same placement as the child's original apply_unchecked. Ordinary
captures have identical final from/to tags; promotion, EP and legal castling
also match their special replacements. Ordered piece-list, identity, rights,
EP and halfmove updates remain in the actual child and are still consumed by
reply generation. The opposing king queried in Q is unchanged in the child,
and child.side.opponent() equals parent.side. Ordered discovery depends only
on those equal planes, king and color, so it returns the same ordered capped
pair, including pawn/knight/ray/adjacent-king order. Own-king-unsafe ordinary
pseudo-candidates need no legality assumption for this placement equality;
their original later safety check remains. Special EP/promotions are forced
and do not enter this Q probe arm. No king-victim continuation is admitted by
Node::child: its original panic happens before any handoff consumer.

Removing that second pure query changes no N/R charge, diagnostic counter,
reply lease, history pop, observer event or stop boundary. Original malformed
and public paths retain discovery; the ordinary row-clear/king-lookup panic
ordering remains. The token adds no assertion or new validation/panic site.
This is a scoped source argument, not universal support for forged private tokens
or arbitrary mutation after a Search coherence seal.

Six focused controls are written, unexecuted:

- Enumerate all legal moves on fixed both-color/start/castle/EP/promotion roots;
  compare projected and played planes, king/color, exact pair and capped row.
- Preserve exact first-two order for moved-to third-route and unsafe-king
  pre-legality fixtures, including saturated-two with special-double=false.
- Compare complete output/tail and discovery counts for fixed reply0/1/2,
  sole nonking evasion and joined nonpawn-EP double-check witnesses.
- Actual private non-diagnostic Q at budgets1/3 compares forced original
  discovery with the new path: same owner/history/retained/work/PV/rows and
  actual reply facts, with nonempty reuse and zero duplicate discovery calls.
- Actual public, diagnostic and observed Q must retain nonempty original
  discovery and identical effects. Optional feature builds also assert fallback.
- Actual stop/history parity and malformed standalone clear-before-king-lookup
  panic; token size remains at most three bytes.

The unusual third-route/unsafe/joined fixtures are explicit structural cases,
not orthodox reachability claims. Existing movegen13, attacks7, Q9 (including
ply64) and Q-inventory6 declarations/bodies remain literal and are listed for
reuse. The focused selector is `--lib q_checker_handoff` (six names). Existing
standalone child-preparation libtests have the previously identified baseline
SearchHistory derive limitation; no repair to that baseline is composed here.

The prior-history search covered current research/decision documents and
evidence READMEs. Decision0010 adopted ordered bitplane discovery and one
projected Q view for classification plus final safety; it explicitly introduced
no child-plane handoff. That is not reuse of the returned checker result in
the capped producer. The old known-unchecked ordinary-prefix proposal and
generation-safety census are also different. No equivalent trial was found
in that search. E66/E67 and the parked Q storage prototype concern copies;
the parked early-safety shortcut changes admission. None supplies a speed claim.

Historical original35 early-safety census recorded284017 eligible occurrences,
including50 repetitions and283967 actual reply probes. That is another
instrumented source69/image, not an exact a38 count or cost. Parent's existing
a38 lowering identified Q ordered_attackers at0x4aec5, capped producer's second
query at0x2df66, and Q's producer call at0x4b172 after repetition. These supplied
static observations establish the duplicate call path, not elapsed expense.

The next discriminator, only after parent admission, is focused fidelity plus
one generic backend comparison of the actual private fast Q path **and** the
standalone/fallback generation body. Verify one fewer discovery at the eligible
call while accounting for the common body's size/sharing, token transport across
Node::child/history, frame growth, spills, branches and possible compiler clones.
The query is small; carrying three bytes can still cost more than it saves.
No timing, threshold choice, PGO or adoption is selected by this source packet.
