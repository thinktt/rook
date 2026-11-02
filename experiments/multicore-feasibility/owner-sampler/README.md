# Owner-thread sampling control — not admitted

One synthetic control stage tested a Linux per-thread CPU timer and preload
collector. At a requested1ms interval, each1-second owner-busy phase delivered
250 samples and reported roughly750 overruns. The predeclared delivery check
failed, so the stage stopped without a Rook search, a rate retune or retries.

[Report](report.md), [results](results.json), [closure](closure.json),
[plan](plan.md), [preparation](preparation.json). Source, runner and controls
remain for review. Raw artifacts: `/home/legolas/rook2-experiments/owner-sampler-20261101-01`.
