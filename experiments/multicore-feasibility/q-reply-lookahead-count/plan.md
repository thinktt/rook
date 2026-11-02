# Q reply lookahead: one fixed rejection-oriented count

SOURCE ONLY. Source70 is copied into the separate workspace
`/home/legolas/rook2-experiments/workspaces/q-reply-lookahead-count-20261102-01`.
No engine, build, tests, timing, Git, binutils or execution freeze has run.
This is independent of both serial Q prototypes. No scheduling policy is changed.

## Exact policy and interval

Only coherent private unchecked Q, DIAGNOSTICS=false, O::ENABLED=false, and neither
branch-transactions nor child-preparation may attempt a launch. Immediately before
an actual recursive Q child, after original current-child screens, choose the first
later ordered-row item with MoveKind::Ordinary and empty destination. Select by
ROW INDEX; equal Move encodings at other indices never satisfy this target. The
existing parent row stays fixed through Q recursion; descendants use deeper rows.
No projection, speculative Position, checker query, reply list or kernel is made.

One global owner TLS reservation lasts across that child and the following parent
screening segment. Before the next actual recursive child in that same parent,
close the old interval, then attempt a new one. Otherwise close at parent exit,
cutoff, partial stop or unwind. Nested unchecked-Q recursive boundaries with an
ancestor reservation are counted and refused before suffix scanning. Their count
is blocked boundaries, not a claim that each had a usable future quiet candidate.
Checked Q never launches. The lexical reservation is not real worker occupancy;
a producer's late completion, cancellation and retirement remain unpriced.

## Actual demand and accounting

At native loop entry mark exact target-index reach. Retain original capture-policy
and optimistic-best effects, budget/eligibility/check predicates, child construction,
history push/repetition/pop, bounded probe, final safety, row lease and recursive
charge. Record a hit ONLY after that target's original nonrepeated bounded reply
probe returns. Classify replies0/1/2, where2 means at least two. Positive repetition
bypasses the probe; double/other screens may reach without probing. Expire an
unvisited target when another recursive child comes first or the parent exits.
No future predicate is run merely to classify untouched candidates.

Read Search.work immediately before/after the launched child, after original
history restoration, once per interval. Completed and partial child N/R have
separate fixed histograms. hit_child_work_SUBSET is a subset of completed work,
not another additive pool. Accepted intervals cannot nest, so their previous-child
work spans are disjoint. Other actual quiet probes within the segment are counted
as other_quiet_probes and add neither hits nor lead. private_quiet_probes counts all
native qualifying quiet probes in the admitted private domain, including events
outside a reservation; q_entries_context_only is context bookkeeping, not admission.

The direct joint cohort is target reaches actual quiet-checking single-route,
nonrecapture, nonrepeated probe after the preceding child. Selection knew only its
quiet ordinary identity and ordered index before that child. Current parent
Position/row/root epoch are stable; mutable history remains owner-only at demand.
A future helper would need only geometry, but this observer makes no result or
reusability claim. Previous-child N/R is logical lead, not elapsed time or CPU slack.

## Bounds and controls

One descriptor plus fixed counters/histograms, compile-time State<=4096B; cold
JSON<=16384B. Frame IDs are lexical scalars with no retained frame/event catalog.
Counter overflow/lifecycle errors invalidate a closed report. Guards hold no Search
borrow and cannot move to another thread. One begin_owned_sequence epoch/report;
normal quit supplies actual Search.work N/R. Default-off and excluded paths retain
all native work and behavior. No helper, timer, allocation of per-event records,
new row ownership, early rejection, Host poll, worker-ready assumption or cache.

Four SOURCE-ONLY controls cover exact index despite duplicate Move values,
ancestor exclusion, one N/R accounting despite multiple probe events, expiry,
positive repetition, partial work, unwind cleanup and cold caps; actual owned-root
ON/OFF output/retained state/work/PV/learning/rows/history parity in budgets1/3;
and public/observed/diagnostic/node-limit fallbacks. Small owner fixtures require
actual Q entries but do not assume a useful hit. Core-model controls exercise hits.
All fixture assertions are uncompiled/unrun. Existing inherited Q and TT controls
remain unchanged and may be selected by the parent for later admission.

## Later parent-selected observation only

Cargo feature `q-reply-lookahead-count`. Env
`ROOK2_Q_REPLY_LOOKAHEAD_COUNT=on` (unset/off disables counts), with fresh absolute
`ROOK2_Q_REPLY_LOOKAHEAD_REPORT` under external experiments. Cold create_new report
schema `rook2-q-reply-lookahead-count-v1`; no protocol output is added. Feature OFF
removes all hooks. Observer OFF may emit its zero opportunity counters plus native
N/R if a report path is supplied. More than one work epoch invalidates the report.

If selected after the current screen: one original35 AND43 replay each, mode3,
both existing inventory hooks, TT-prefetch default off, same strict released oracle,
actual owner14/helpers6,4, bounded supervised lifetime180s and external raw receipts.
Reuse the prior depth3 census's exact native N/R as evidence outside the engine:
35 N3746843/R10506351;43 N4463030/R550379. Do not reject43 from35 alone. No warmup,
repeat, idle, PGO, tuning, helper or performance claim is selected. Parent owns
focused/build/collection freeze, commands and all runtime admission.

For later interpretation let P=intervals and H=hit_intervals. At best H*c_probe is
useful reply work before P*publication/validation costs. Current c_probe is unknown;
historical160ns empty roundtrip is illustrative only, not a transport bound. Do not
substitute FULL cost, child inclusive N or the old king-first gain. A tiny joint
cohort parks this fixed policy; a large one still requires actual kernel/transport
pricing before a worker experiment. Known283967 actual probes on35 do not supply
this joint cohort. Source/evidence only; no observer execution is selected here.
