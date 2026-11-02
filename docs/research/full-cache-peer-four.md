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
