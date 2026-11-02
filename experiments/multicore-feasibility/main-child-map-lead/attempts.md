# Actual-child map diagnostic: admission attempts

No search replay was started in either attempt. Both attempts and their
housekeeping restoration are preserved outside the repository.

The first run, at `/home/legolas/rook2-experiments/main-child-map-lead-20261101-01`,
passed six focused controls, then the first ordinary-search control exhausted
the default libtest thread stack. Its pipeline exited 101; the eighth control
and the generic build did not run.

The second run, at `/home/legolas/rook2-experiments/main-child-map-lead-20261101-02`,
used the same compiled test executable and gave the one retried libtest thread
a 16 MiB stack. It reached an assertion rather than overflowing, and exited
101 before any build or replay. No production stack limit was changed.

Source analysis indicates that the TT fixture expected a cutoff while querying
the stored score 123 inside the window [-10000, 10000]. Native TT lookup only
cuts off when the score reaches a window bound, so this query continued into
descendants and settled nine activations instead of the fixture's expected one.
A separate test-only derivative will put 123 at the upper bound and retain the
score and single-settlement assertions. This is a diagnosis pending execution,
not a passing test or an experimental result.
