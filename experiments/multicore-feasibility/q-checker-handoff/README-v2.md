# Q checker handoff v2: actual owned-root control

Source-only v2 is /home/legolas/rook2-experiments/workspaces/q-checker-handoff-20261102-02.
V1 source, patch, source-ready and README remain immutable. Only the test module
changes from v1: movegen.rs and quiescence.rs are byte-identical, as are all
production sources. The exact baseline remains TT-prefetch source70/a38.

The existing private-owner test additionally runs the real public
Search<false>::run_iterations driver to depth2, at budgets1 and3, on the
controlled SCREEN and REPLY2 roots. It never manually binds geometry or calls
a test_visit entry for these new checks. Forced original discovery and reuse
must match all iteration candidate orders, scores/PV/N/R, final learning,
remembered records, candidates/PV/extension state and restored history, with
nonempty actual capped replies. Normal feature-free production must witness
reused identities and zero second discoveries. Branch-transactions/child-
preparation builds must witness original discovery instead. The existing
private seam and other five tests remain; the selector still names exactly6.
These are source assertions, not an executed witness or transferred result from
the other prototype's passing controls.

Fallback wording is precise: public/custom search_subtree clears coherence and
retains discovery, as do diagnostic and observed calls. Standalone capped
reply generation and session adjudication retain original discovery. A public
run_iterations/timed entry can establish the actual owned-root private path;
session search may enter it too. Public/session is not itself an exclusion.
The runtime gate is the existing coherence permission, !DIAGNOSTICS,
!O::ENABLED and neither optional feature. The full exact pair remains intact
when the Q special-double Boolean is false.

The placement/equality/API/generation/panic proof in README.md otherwise applies.
Its older broad public/session wording is superseded above. No production
logic changed. No build, tests, engine, binutils or timing were executed.

The prepared lane must remain unexecuted until the parent announces the other
native lane terminal and releases this lane after independent source challenge.
It will use one1800s clock,300s per stage, H0-3,8-13 and reversible housekeeping;
exact6 default/6 branch/6 combined exclusions, inherited13 movegen/7 attacks/
9 Q/6 inventory/7 defaultTT (60 successful test executions if all pass), one
a38-matched generic build and static capture only. Sixteen-MiB test stacks are
restricted to tests; build/backend remove RUST_MIN_STACK. No source or native
retry is automatic, and original failures must remain visible.

The backend comparison must capture actual consumed Q, ordered discovery,
capped and full/standalone generation, any generate_bounded clones, session
adjudication and relevant helper/caller bodies. Establish the fast-path second
query removal by calls/argument/branch dataflow, not a static call count alone.
Price token transport, stack/spills, body sharing/clones and fallback size.
No speed or dynamic-cost claim follows from this source design.
