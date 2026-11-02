# Unchecked-Q early safety: an unmeasured possibility

The native unchecked-Q loop applies capture estimates and other effects,
checks eligibility, and may build a child and test repetition and replies
before rejecting a move that exposes its own king. The released
`SEARCH-QUIESCENCE-TREE` describes those decisions in that order. Moving the
safety check globally would also change diagnostic reply-probe and unsafe-move
counters, so it is not a semantics-neutral general rewrite.

For a coherent, private, non-diagnostic and unobserved search path, a narrower
as-if optimization may be possible after the original estimate and eligibility
effects: reject an unsafe move before its child/repetition/reply preparation.
The inspected prefix has no search-work charge, Host poll, TT update or
learning update. A scratch-row lifetime review found no later valid consumer
of the discarded reply list. These are source conclusions, not executed
fidelity evidence, and other callers and diagnostic paths must keep their
original observable behavior.

There is no existing count of unsafe moves crossed with the two-reply result.
Early safety also adds work for moves that are safe but already rejected by
the original greater-than-one-reply test. Before considering an implementation,
one counts-only original35 search could record that intersection while leaving
the original order, effects and counters intact. This would show occurrence,
not a speedup or an exact cost for the retained PGO image. No such count or
implementation has been run or selected.
