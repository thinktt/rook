# First owner attribution of the retained paired build

The [six-life observation](../../experiments/multicore-feasibility/owner-sampler-rook-observation/report.md) preserves all70 original posts and macro-work projections on exact4c6 mode4. Its594 delivered owner samples have no missing overruns/errors. Sampling spans constructor-arm to destructor-disarm, including post-arm startup/root setup/shutdown; helpers are unsampled.

The initial non-inline symbol pass recognized no waits. A separately selected, saved-image-only `addr2line -i` pass resolves all368 unique main addresses without another engine run. All114 generic usize-comparison samples belong to the bounded loop in `cache_peer_worker::wait_completion`. Including nested protocol predicates,132 samples have a static inline context through that function. This corrects interpretation of the original partial name classifier; the frozen original records are unchanged.

| Case | Owner samples | Completion-wait context | Other main | Library/other |
|---|---:|---:|---:|---:|
|35|293|31|255|7|
|08|30|13|15|2|
|43|271|88|176|7|
|Total|594|132|446|16|

The wait context is22.2% of these delivered samples, with a substantial case difference. This is neither a direct critical-path budget nor proof of which helper finishes late. Other main samples include work that may overlap helpers, especially eager inventory generation; they are not all exposed serial work. Periodic sampling, one observation per case and startup/teardown inclusion limit extrapolation. The30-sample08 view is especially thin.

After assigning wait contexts first, an exclusive nearest-Rook-function grouping puts74 samples in tactical,53 movegen,49 attacks,49 position and41 Influence. These are coarse source families, not timing components: tactical includes priority calculation, partition/reversal and ordered permutation. A parallel key producer could not remove that entire family. Generic typed helpers and other source families remain separate in the [compact summary](../../experiments/multicore-feasibility/owner-sampler-rook-observation/inline-context-summary.json). Full static inline frames/PCs remain external.

Preliminary direction: assess exact move-generation/ordering work elimination before another notification/layout variant or a fifth helper. A change to inventory readiness from colors-only to all-three remains a distinct possibility, but current PCs do not price pawn-tail correlation or additional eager-generation waste. The data do not justify reopening failed decompositions on assumed free overlap. The retained full54 leader, profiles, qualification and source bytes remain unchanged; no implementation or new timing is selected here.
