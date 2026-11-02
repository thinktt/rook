# Independent source review

The frozen [source proof](Q_SCREEN_RETAINED_DEFERRAL.md) describes ordinary
scout retry imprecisely: the second visit reuses the child after the first
visit; it does not restore the saved retained value. FULL may change its
positional, pawn-progress and age fields, but neither FULL nor FAST changes
`nonking_squares`. Descendants own separate nodes, so the relevant bound still
holds across a retry. The frozen proof is retained unchanged for provenance.

An independent review found no counterexample in the admitted private,
unobserved owned-root domain. A conservative bound does not require every
joined transition to preserve an exact rescan identity: at most 30 initial
nonking terms plus 64 ancestry edges of at most five terms, each of magnitude
at most 32,768, gives 11,468,800, far below the `i32` limit. Null visits and
retries add no position-transition terms. Public caller-supplied-node,
observed, diagnostic and excluded-feature paths retain the original
construction point. A public owned-root search entry can enter the optimized
private path after it has established the separate ancestry permit.

This is a source review, not executed evidence or a performance result. The
focused controls and compiler inspection are recorded separately when complete.
