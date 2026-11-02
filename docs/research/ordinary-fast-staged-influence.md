# Ordinary FAST-only staged Influence: source/evidence reserve

The isolated source77 prototype now passes its
[first compile/test/generic admission](../../experiments/multicore-feasibility/lazy-color-influence-admission/report.md):
332 default plus8 feature passes, one normal ignored test, and generic644a.
Actual enabled tests omit one row in the conditional FAST witness and preserve
work/state in18 ON/OFF search pairs. The first timing screen is contended and
performance-inconclusive. The unchanged
[exclusive repeat](../../experiments/multicore-feasibility/lazy-color-influence-screen-repeat/report.md)
passes72 lives/840 posts/36 CPU guards, but ON/OFF search wall rises0.255% in
mode1 and0.595% in mode4; every four-thread case median is slower. Park exact77
without PGO or retune. Lowering adds real common-path calls/copies; these timings
do not isolate their cost. Canonical75 and checked450e remain untouched. The earlier source/evidence
assessment below is historical rationale, not measured acceleration.

The preferred reserve is now lazy **whole-color rows**, rather than per-byte
plane gathers. Extract the native per-color fill into shared code; build the
complete enemy row first and the own row only at its first actual support query.
Keep the partial backing map private and publish Some only after completing both
rows for FULL. This avoids eight-plane gathers and requires no unsafe access,
intermediate row allocation or duplicate producer. Any attacked own nonking
piece still demands the own row even if its relation is favorable. Only a
successful FAST exit with no such support query removes producer work; failed
or both-row trials pay added guards/layout costs. Enemy-first order can also
change locality. The selected prototype follows this whole-row design.
[Concrete refinement](/home/legolas/agent-memos/imp2-lazy-color-influence-design-20261102.md).
The earlier per-byte alternative and historical bounds below remain context,
not the selected prototype design or a saving forecast.

In current CCC ordinary.rs:790–823, the sole post-TT/pre-FULL return is the admitted
FAST trial reaching upper. FAST itself needs no Influence. After the eligibility
and score gates, king_pressure reads current enemy normalized bytes at up to eight
neighbors of the current king, compared with the authoritative previous map.
Only if that pressure test fails does material_threat read enemy bytes at all own
nonking list squares and own bytes where the enemy byte is nonzero. Each such
attacked-piece query owns its original R charge, even if favorable/nonmaximal.
Promotion threat uses board/root/progress rather than Influence. Q already delays
its map until actual FULL, except later capture-policy destination_support demand.

A possible mechanism is an invocation-local native per-color BitSums view:
construct enemy planes once, extract exactly demanded normalized bytes, construct
own planes only when needed, and materialize one COMPLETE map if FULL follows.
Never mark a partial map Some. Existing Some maps retain authority. Keep public,
observed, diagnostic and journal paths unchanged; preserve zero-slider scalar
fallback, wrapping normalization, profile_sum, short circuits and every logical
charge/poll/history/learning/store boundary. Do not reuse planes across position
mutation or assume identity certifies reuse on retries. Failed FAST attempts pay
extra extraction before eventual materialization. General per-target regeneration
is a different, likely more expensive proposal, not a substitute for native planes.

Historical owner-phases profile35 has the following exact counted events:

| Event | Count |
|---|---:|
|Coherent map construction M|2,086,736|
|All actual FULL/color dispatches D|1,574,502|
|Ordinary ordering calls O|741,244|
|TT probes T|1,661,201|

For that closed coherent generic CLI entry, root preparation is inside observation;
all FULLs construct one invocation-local fresh map and Q support-only demands can
also construct maps without FULL. Its domain identity is M = D + F + Q_support,
where F is ordinary successful FAST-only fresh maps. Therefore **0 <= F <=512,234**.
The residual is NOT an exact F count. Checked-Q has no evaluation and capture
support belongs to unchecked Q. Early draw/TT returns have no map; supplied-map,
public or prepared-map entries would require another domain analysis. T-O=919,957
is weaker; ordering follows FULL but can be skipped by several later exits, so
M-O is not F either. N/R/posts agreement across source versions alone does not
transfer these physical-event counts to current CCC.

The historical timed builder has8,151 samples and215.720ns mean over ALL coherent
maps. It includes scalar/no-slider choice, accumulation and byte materialization;
there is no conditioned F/query-color population or separate transpose timer.
Neither multiplying the residual by that mean nor calling the full450ms work-pool
indicator removable supplies a current-image saving bound. The smallest useful
next decision needs the actual F/query demand partition and staged-versus-native
cost; no observer or kernel trial is authorized by this note.

Evidence: [owner-phase report](../../experiments/multicore-feasibility/owner-phases/report.md),
[processed counts](../../experiments/multicore-feasibility/owner-phases/results.json),
[historical timed map data](/home/legolas/rook2-experiments/owner-phases-20261101-01/timed/owner-phases.json),
[historical FULL count](/home/legolas/rook2-experiments/owner-phases-20261101-01/timed/colors.json).
Source references are the retained owner-phase snapshot and current
`/home/legolas/rook2-experiments/workspaces/q-entry-position-borrow-20261102-01`.
One Sol reader and parent source checks support this reserve; no current assembly
or measured acceleration claim follows.

A subsequent source-only extraction review on cache-peer source03 found no
necessary duplicate plane accumulation or large input copy. Native color
producers could supply either a scalar row or final eight BitSums planes, with
exact byte queries before consuming those same planes for full materialization.
However, a successful FAST exit must inspect every valid king neighbor and
every own nonking square for enemy bytes. The pressure predicate's early true
return leads to FULL, so it supplies no successful-path short-circuit saving.
Repeated eight-plane gathers can exceed the existing twelve-swap/SSE2 bulk
transpose cost; failed FAST trials pay queries plus materialization. Avoiding
own-color accumulation is the plausible favorable case, with current occurrence
and cost still unknown. Keep this as an unimplemented reserve while qualifying
the repeated four-thread result. No census or native trial is selected.

Concrete extraction and source pins:
[reader memo](/home/legolas/agent-memos/imp2-staged-influence-concrete-design-20261102.md).
