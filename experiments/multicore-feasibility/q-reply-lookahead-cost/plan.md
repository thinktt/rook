# Q reply lookahead: sampled existing-hit costs

SOURCE ONLY. No tests, compiler, build, engine, timing, PGO or execution freeze
has run. The separate workspace is
`/home/legolas/rook2-experiments/workspaces/q-reply-lookahead-cost-20261102-01`.
Base is exact checker source71 at `q-checker-handoff-20261102-02`, manifest
`3420fa2f3c45939dcbb2fdcfabcb0ac05001e26466d7a2a5f7b84dda25ddc364`.
This does not stack the entry-copy/borrow experiment. The source70 count, all its
failed versions, original patches and accepted observations remain unchanged.

## Fixed policy and measurements

Reuse the established unchecked private coherent-Q reservation, selecting the
first later quiet ordinary ordered-row INDEX immediately before an actual prior
recursive Q child. One owner TLS reservation excludes nesting and expires before
another actual child or at parent cutoff/exit/partial/unwind. All-P/H, native probe
outcome0/1/2, no-hit, reach, repetition, expiry, ancestor and disjoint child N/R
accounting remain. No future Position, projection, checker, kernel or reply row is
constructed. Canonical target admission stays on the owner.

Sample every32nd admitted P, first31 unsampled, with the phase reset at the
original begin-owned-sequence/go seam. One go per normal-quit report is admitted;
multiple epochs invalidate it. Sampling does not depend on later hit or outcome.
For a selected interval read CLOCK_MONOTONIC after selection/bookkeeping, before
the prior actual child. At its exact target's original nonrepeated projected-
checker reply call, read immediately before and after that call. Scalar ticket
checks/stores and clock accounting surround the readings; raw spans include that
instrumentation and code layout. Lead is release-to-actual-probe-demand, including
intervening owner screening, rather than just the prior child's duration.

Only sampled intervals read clocks: one release read, plus two for a sampled hit.
No clock is read merely to close a no-hit interval. OFF disables counters and
clocks; it is an observer toggle, not a checker fallback or separate producer.
There are no timestamps on every node, event catalogs, future move keys or timers.

For each capped outcome0/1/2, retain count, raw lead/probe sums and extrema, and
one fixed8x8 lead-major/probe-minor count array. Shared ns bins are0–63,64–127,
128–255,256–511,512–1023,1024–4095,4096–16383,16384+. Empty strata explicitly emit
available:false with null cost moments; they never supply a zero-cost estimate.
State has a source compile-time4KiB cap and cold output16KiB cap, both uncompiled.
Only one reservation and scalar local tickets are retained. Clock failures,
backwards readings, overflow, legacy-target timing, lifecycle mismatches or
abandoned probe tickets make the late report invalid; native work still runs in
its original place. No result substitution or semantic fallback follows a clock.

## Later finite admission, only if parent releases it

Cargo feature: `q-reply-lookahead-cost`. Environment:
`ROOK2_Q_REPLY_LOOKAHEAD_COST=on` and
`ROOK2_Q_REPLY_LOOKAHEAD_COST_REPORT=<fresh external absolute path>/cost.json`.
Unset/off disables the observer. Enabled mode requires that fresh report path;
normal quit writes create_new, schema `rook2-q-reply-lookahead-cost-v1`, outside
protocol stdout. A report may say valid:false and must then be rejected.

Use the four corrected prior count controls and the one new pair/cleanup control
under `--lib q_reply_lookahead` (exact5), then existing `--lib tt_prefetch` (exact7),
one generic x86-64 release build with only the cost feature and no PGO, and original
35 AND43 ON once each. Test stack may be16MiB; the release build removes it.
Reused actual-owner controls compare observerOFF/ON outcomes, native N/R, PV,
retained rows, learning and history; they do not switch checker reuse off.
The new pair control uses a test-only fixed clock, covering stride/outcomes,
no-hit/partial closure, failed/backwards clock, unfinished probe unwind, per-go
phase reset, OFF/no clocks, unavailable strata and caps. There is no larger suite.

Runtime options are exactly:

```
--threads=3 --owner-local-inventory --q-owner-local-inventory --tt-prefetch
```

TT-prefetch is ON to match the established9287 options; its behavior invariance
does not make this generic instrumented image the9287 PGO image. Mode3 keeps the
original colors workers. Reuse strict original replay/wire/wait4 and gated actual
owner14/white6/black4, H0–3,8–13 apply/restore, bounded owned-process cleanup and
external raw evidence. One900s pipeline including cleanup/audit,180s per test/build
stage and native life, no warmup/repeat/idle/retry/retuning/worker. No pipeline tool
or execution freeze is prepared by this source implementation.

Require independent saved-data reconciliation of source/image/actual sole feature,
all5+7 actual test names, original exact posts/work, placement, normal terminal
ownership, cold report masks/caps and all counter/timing identities. Exact N/R and
P/H/outcomes must equal the established source70 count:

| Case | N /R | P /H | Reply0 /1 /2 |
|---|---|---|---|
|35|3746843 /10506351|101162 /24514|210 /1275 /23029|
|43|4463030 /550379|409616 /228914|631 /10279 /218004|

The baseline source path and source70 reference remain separate admissions;
neither another benchmark's success nor rounded oracle work replaces them.
Reject invalid/overflow/epochs/errors/clock/pair/legacy/abandoned masks and source
drift. Valid empty sample strata are not rejected or retuned: their cost is absent.

## Interpretation

For strata s with actual hit count H_s>0, a descriptive expanded indicator is
sum(H_s * sampled_probe_sum_s / sampled_pair_count_s) / allP. If any such stratum
has no pair, the total indicator is unavailable; P=0 is unavailable too. H_s=0
requires no missing-cost imputation. Report raw sample counts, sums and joint
bins first. Fixed periodic sampling may alias phases and is not random sampling;
rare0/1 outcomes may remain sparse. No statistical unbiasedness or strict bound
is claimed. The deliberately unchanged stride must not be retuned from results.

This indicator assumes zero producer/transport cost and all-ready results. Raw
spans include clock, counter and layout effects; generic instrumentation can be
comparable to a small kernel. No c242 percentage, min(lead,probe), deadline
readiness, elapsed slack, free helper, saved FULL time or future-worker speedup is
inferred. Only actual selected hits use the already-demanded source71 kernel;
future producer input construction, broader totality, wasted service, exact0/1
row transfer, interference and real retirement remain unpriced. A small indicator
can end this route; a large one alone does not justify a helper. No qualification,
adoption, PGO lowering or cache-cause claim follows.
