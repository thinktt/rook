# Demanded FULL cache peer: source-reviewed reserve

This is a distinct, plausible, untried four-thread graph, not a selected
implementation. Keep both whole-color helpers and move the actual FULL pawn/cache
chain to a third helper. The coordinator could start its existing direct-row
inventory preparation earlier. There is no speculative branch or pawn selection.

Source base is checker71, `/home/legolas/rook2-experiments/workspaces/q-checker-handoff-20261102-02`.
In `src/evaluator.rs:812–881`, cache selection, pawn terms and weighted
structure/progress require position, Influence, phase/material and bound weights;
they do not require color outputs or inventory. Central/pattern/square work can
remain local. Joined results still precede retained state, logical R/statistics,
observers and finishing (`:893–966`). FAST stays local; FRESH bypasses cache mutation.

The base has a monolithic 128-group PawnCache with optional Rc journal, not the
old reversed variant's extracted SendCore. Zero-identity reuse, full-identity hits,
replacement and clear chronology must remain exact. Actual mutable cache authority
must survive start/disable/abandonment/stop/error/unwind and `begin_search` clear;
an empty local placeholder is not a fallback. Public/observed callers and optional
journal/child-preparation modes require explicit preservation or admission rules.

This differs from reversed2, which moved Activity to the coordinator; raw4, which
split Activity by kind; and inventory4, which left pawn work local and transported
generated moves. Shared publication avoids a second packet only with a new
third-reader ownership/retirement proof. Packet growth, polling, publication,
joins and moved-cache locality remain real costs.

Earlier inventory changes its physical population: the readiness condition can
admit jobs skipped by the current later probe. Generation may be useful or later
discarded at bounds/threat/null/Q exits. Existing owner-ready observations precede
inventory and lack generation completion/eventual-demand joins. Independent
owner/color means do not price this graph.

The reader recommends a small paired current3 inventory-path observation before
an integrated trial if the missing headroom is decision-critical. Do not build
another observer framework merely to postpone that decision. The separate Q
reply-cost study has native priority. No build, test, new census or timing was
performed for this assessment.

Evidence: [reversed2](../../experiments/multicore-feasibility/reversed-full/report.md),
[raw4](../../experiments/multicore-feasibility/type-disjoint-four/README.md),
[inventory4](../../experiments/multicore-feasibility/epoch-inventory-four/report.md),
and the closed entry-borrow full54 readiness rows in its external `reconciled.json`.


## Selected bounded implementation after paired Q-cost closure

The paired Q probe-cost study is parked at1e9795cd. Select one isolated generic
cache-peer4 comparison rather than another inventory observer. The adviser found
no concrete reason to reject the demanded graph; his bounded critique is
`/home/legolas/agent-memos/imp2-lead-to-imp2-cache-peer-four-20261102.md`.
This selection is an experiment, not a speed, adoption or qualification claim.

Use the retained entry-borrow source71 as the new source base; its three Q borrow
changes do not alter the pawn/color chain reviewed above. Preserve existing
modes1/2/3 and isolate a copied three-reader epoch worker for mode4. This temporary
transport duplication is research debt. Freeze the existing COLOR-PAIR-ONLY
inventory readiness predicate; final completion and input reuse require ALL THREE
readers. No ambiguous remote selection is retried locally. Preserve/recover the
actual cache, or make the evaluator explicitly unusable if recovery fails.

One generic image will compare new1/new3/new4 against preserved genericfa49 modes1/3
on original35/08/43, one warmup and three measured observations per cell, then one
idle check per configuration (60+5 lives). All configurations request both hooks
and prefetch. Owner14/colors6,4/pawn2; housekeeping0–1,8–13. Price complete refactor,
mode3 drift, all-thread CPU and memory. Preserved images cannot supply a new cold
final-N/R ledger; retain strict original post/work projections and focused actual
N/R controls without pretending those are an independent workload ledger. No
native run has started at this recommendation checkpoint; source/proof/controls
and bounded tools are being prepared in the isolated experiment directory.
