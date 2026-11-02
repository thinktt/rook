# Demanded FULL cache peer: source-reviewed reserve

The initial source review below described a distinct, then-untried four-thread
graph. Its later bounded generic result is recorded at the end of this note. Keep both whole-color helpers and move the actual FULL pawn/cache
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


## Generic result and selected continuation

The [separate measurement](../../experiments/multicore-feasibility/full-cache-peer-four-measurement/report.md)
passes all60 searches/700 posts and5 idle lives on exact generic42135c06. Summed
case medians improve1.188% against matching3 and0.560% against preservedfa49/3,
with31.74%/32.57% more whole-native CPU. Cases35/08 improve;43 loses with separated
matched ranges in all cases. Refactor drift is+0.581% inline and+0.636% at3.
This supports one unchanged-source own-PGO/full54 discriminator, not adoption or
a universal gain. Preserve both the current PGO leaders and this generic option.

The original900s setup attempt failed without search observations; both cfg-only
test repairs and post-build metadata admission fixes are preserved in its
[admission record](../../experiments/multicore-feasibility/full-cache-peer-four/admission-report.md).
The later measurement has its own600s clock and ends its terminal audit at194.809s.
No successful test, build or search was repeated to relabel the old attempt.


## Own-PGO/full54 result: provisional four-thread option

Exact use image450e0bc5 and joint profileeedd051f complete the unchanged-source
[full54 comparison](../../experiments/multicore-feasibility/full-cache-peer-four-own-pgo/report.md).
New4 totals56.227002s search versus CCC3 57.159565s (−1.632%,38/54 lower) and
same-image3 57.471729s (−2.166%,47/54 lower). Whole-native CPU increases31.132% and
30.423%, respectively. New1 remains0.735% above accepted serial; new3 loses48/54
against CCC3, so preserve the old three-thread option. Case43 still loses132.102ms
against CCC3;22 is worst relatively at+5.302%. These are one observation per case,
not statistical confidence or adoption evidence.

All872 native lives and both actual profile merges pass. The original saved
auditor/pipeline fails its captured H10 housekeeping mask; corrected H8 saved
reconciliation passes within2250.607/3600s without native/build/merge repeat.
That failure remains explicit. Select only the exact-image mirrored full54 repeat
of CCC3/new3/new4 (324 lives), with no source/profile retune. Broader behavioral
qualification and external gate remain open.
