# Performance ideas and results

Short catalog through 2026-10-20. **Current local candidate: the first-main
corrected build**, [adopted at 8cf224f2](../experiments/first-main-cutoff-adoption/README.md).
Paired full54 costs 68.569086 CPU seconds versus 68.446861 for exact retained62,
a descriptive +0.178569%. This is a conformance correction; no last-mile
optimization variant earned adoption. Corrected-image full12 timing and final
performance qualification remain open. The last-mile goal is active under the
[working agreement](leadership-working-agreement-last-mile.md); candidate62 remains
the initial control. Its historical totals were 67.640360 CPU seconds for the
54 searches and 675.156653 seconds for the 12 games, from their original windows.

The [independent repository survey](reviews/2026-10-20-architecture-performance-survey.md)
assesses the architecture, completed experiments, measurement limits and ranked
untried directions. It adds no engine measurements or selected optimization.

R1–R25 preserve the original research-list IDs, which include diagnostics,
unimplemented ideas and overlaps. E26–E67 are explicit experiment IDs; neither
sequence is the numbering of [decision records](decisions/). Thus67 is the latest
identifier, not67 completed optimization trials. Candidate IDs21–23 are not
independently established by this catalog.

“Faster/slower” below describes the cited engineering pilot, not a full54 result
unless stated. Generic and own-source PGO are different builds. Gains are not
additive. “Parked” means not retained, commonly because the improvement missed the
fixed minimum (later0.5%, plus case-level checks). A small positive number is not
a proven benefit. Detailed sources remain in [STATUS](../STATUS.md),
[research notes](research/remaining-performance.md), decision records and the
small historical reports retained under `evidence/`.

| ID | Idea | Brief result |
|---|---|---|
| R1 | Shared immutable evaluation geometry | Adopted; own-PGO 3.19% lower. |
| R2 | Same-node FULL reuse census | Cache declined; repeat rate 0.050%. |
| R3 | Compact relation-summary lookup | Adopted, later superseded; own-PGO 3.485% lower. |
| R4 | Placement representation alternatives | Measured under R7; not a separate trial. |
| R5 | Share evaluation phase and material | Isolated; generic 0.749% lower, not adopted. |
| R6 | Store king coordinates in padding | Rejected; generic 0.123% lower, inconclusive. |
| R7 | Persistent versus local attack planes | Persistent adopted; canonical own-PGO 3.127% lower. |
| R8 | Counts-guided mailbox attack queries | Unimplemented; no measurement. |
| R9 | Typed-list Influence source enumeration | Adopted; combined own-PGO 7.235% lower. |
| R10 | Narrow private Activity arithmetic | Parked; generic 0.262% lower, inconclusive. |
| R11 | Static piece-kind Activity specialization | Adopted; own-PGO 2.206% lower. |
| R12 | Null-transition Influence demand census | Reuse declined; map demand 0.768%. |
| R13 | Table-driven nonpawn destination traversal | Parked; generic 0.231% lower, inconclusive. |
| R14 | Lookup uncapped Influence profile sums | Parked; own-PGO 0.040% slower despite generic gain. |
| R15 | Lookup pressure-mark arithmetic | Parked; generic 0.312% slower. |
| R16 | Reuse Q capture-material endpoints | Parked; generic 0.009% lower, effectively flat. |
| R17 | Try checked bounded king replies first | Adopted; own-PGO 1.513% lower. |
| R18 | Ordered checker discovery from bitplanes | Adopted through composition; own-PGO 1.227% lower. |
| R19 | Reuse ordinary known-check fact | Generic0.728% lower; own-PGO/adoption not established. |
| R20 | Share one projected Q bitplane view | Adopted through composition; own-PGO 2.025% lower. |
| R21 | Precompute Activity destination values | Adopted; own-PGO 1.310% lower. |
| R22 | Fuse pawn forward scans | Parked; generic 0.211% lower missed advancement gates. |
| R23 | Reciprocal remembered-group indexing | Parked; generic 0.042% lower missed advancement gates. |
| R24 | Exact-placement pure-component cache | Parked; own-PGO 0.357% lower missed gate. |
| R25 | Ordinary projected Boolean checks | Adopted; own-PGO 2.075% lower. |
| E26 | Share full-evaluation phase inputs | Parked; generic 0.208% lower missed gate. |
| E27 | Paired pressure digit sums | Parked; generic 0.233% lower missed gates. |
| E28 | Construct local child Node directly | Backend rejected: copies survived and enlarged. |
| E29 | Derive ordinary child Influence incrementally | Parked; generic 0.316% lower missed gates. |
| E30 | Update child Influence in place | Parked; generic 0.352% slower. |
| E31 | Arithmetic pressure-mark construction | Parked; generic 0.229% lower missed gates. |
| E32 | Table-driven king-pressure traversal | Parked; own-PGO 0.239% slower. |
| E33 | Private fixed-root weighted component cache | Parked; own-PGO 0.375% lower missed gates. |
| E34 | Compact recursive stop result | Parked; generic 0.340% lower missed gates. |
| E35 | Local Activity category and destination masks | Parked; generic 3.784% slower. |
| E36 | Fat link-time optimization | Parked; own-PGO 0.415% slower. |
| E37 | Coherent Influence slider masks and SIMD | Adopted; own-PGO 2.147% lower. |
| E38 | Pack four relation tiers per byte | Parked; generic 0.697% slower. |
| E39 | Const pressure-value lookup | Backend rejected: repeated 256-byte stack copies. |
| E40 | Shared static pressure-value lookup | Adopted; own-PGO 0.877% lower. |
| E41 | Static shelter ring-base lookup | Parked; generic 0.131% slower. |
| E42 | Borrow placement for Activity slider geometry | Parked; generic 0.600% slower. |
| E43 | Bit-sliced Influence accumulation | Retained; own-PGO 1.161% faster. |
| E44 | Build Influence directly into result | Rejected before timing: compiled copies unchanged. |
| E45 | Remove private index bounds checks | Parked; generic 0.346% faster, below threshold. |
| E46 | Skip capture-overridden relations | Parked; generic 0.049% faster. |
| E47 | Borrow Position through split evaluator | Parked; generic gain vanished under own-PGO (0.014%). |
| E48 | Reborrow Position with existing evaluator API | Parked; generic 0.306% faster. |
| E49 | Equal-length ordering workspace slices | Parked; own-PGO 0.182% faster. |
| E50 | Incremental Influence with ray cancellation | Parked; generic 0.048% faster; one case regressed >2%. |
| E51 | Generate tactical checks from king masks | Retained; own-PGO 1.574% faster. |
| E52 | Separate coherent/scalar Activity functions | Parked; generic 0.199% slower. |
| E53 | Skip zero-opponent support counts | Parked; generic 0.521% slower. |
| E54 | Merge six ordering streams | Parked; generic 0.325% faster. |
| E55 | Direct small-list ordering entry | Parked; generic 0.312% faster. |
| E56 | Paired support counts in wide lanes | Parked; own-PGO 0.180% faster. |
| E57 | Compute absolute pins from placement planes | Retained; own-PGO 1.156% faster. |
| E58 | Aggregate pawn Influence seeding | Parked; generic 0.172% faster. |
| E59 | Defer captured-square clearing | Parked; generic 0.049% slower. |
| E60 | Return Activity totals as scalars | Parked; generic 1.037% slower. |
| E61 | Clip pressure rays with bitplanes | Parked; generic 0.259% faster. |
| E62 | Profile-guided ExtTSP code layout | Retained; paired pilot 1.044% faster; whole54 67.64s. |
| E63 | Split cold machine-function regions | Parked; own-PGO 0.468% slower. |
| E64 | Classify captures by raw tag ranges | Parked; generic 0.205% slower. |
| E65 | Compact one-sided relation dictionary | Parked; own-PGO 0.101% faster. |
| E66 | Construct main child in caller storage | Parked; copy removed, own-PGO only 0.287% faster. |
| E67 | Delay quiescence parent borrow | Parked; copy removed, own-PGO only 0.078% faster. |

Additional work and diagnostics:

| Idea / investigation | Brief result |
|---|---|
| Copy-child versus undo microexperiment | No integrated restoration winner established. |
| Geometric pin/evasion legality summaries | Retained; early four-case pilot about12.3% faster. |
| Direct full-byte relation table | Retained; own-PGO0.703% faster; distinct from R13. |
| Shared search/admission boundaries and timed controller | Retained for common semantic ownership; no isolated speed claim. |
| Influence arithmetic, geometry and coherence controls | Established prerequisites for safe optimized kernels. |
| Whole-engine profiles and component instruction studies | Located generation/evaluation/search costs; modeled events are not CPU savings. |
| Placement-transposition census | Found exact repeats; motivated R24, which failed its own-PGO gate. |
| Influence-update eligibility/cancellation studies | High logical opportunity; actual E29/E30/E50 still failed. |
| Activity-category repetition census | Too few useful repeats; category cache declined. |
| Whole-Activity repetition census | Repeats0.111%/0.043%; node-local cache declined. |
| Current62 branch/cache accounting | Strict study failed with a2-instruction discrepancy; only partial findings usable. |
| Current62 generation-safety census | Two exact observations; many off-mask rejects already skip projection. No speed claim. |
| TT baseline access/layout review | Actual loads checked; motivated the compact48 trial below. |
| Current62 TT probe/store census | [Two cases closed](../experiments/current62-tt-census/report.md):all-identity misses80.85%/31.61%; stores88.87/51.35 per100 probes.197 tests and both live/offline replays pass; no layout or speed claim. |
| CPU affinity, accounting, PGO and calibration checks | Reproducible local comparisons; no universal Vic-to-Bee conversion or live PMU. |
| Candidate25 external Bee benchmark and functional probes | External reference point, not proof of later gains or final qualification. |
| Last-mile three-unit functional study | [Four-route study closed](../experiments/functional-cost-three-unit/report.md): opening position/evaluation observations below reference, enclosing light search above; observer/build/host boundaries prevent a production cost partition. Retained62 unchanged. |
| Alpine dynamic-musl deployment | [Local trial](../experiments/alpine-dynamic-musl/README.md): own PGO; exact repeat builds; all216 standard54 lifetimes pass (70.885691 CPU s) and all12 independent games pass (632 searches,711.863507 CPU s single pass). Literal combiner rejects differing accounting receipt paths; no combined qualification or adoption. |
| Candidate68 clean-build reproducibility | [Both images match](../experiments/candidate68-clean-rebuild/README.md): empty Cargo target directories, preserved source path/toolchain/PGO profile; exact ordinary and diagnostic SHA256/size. Same-machine result, no engine run or cross-machine claim. |
| Native/diagnostic conformance, wire, seeds and regular12 pre-gates | Finite correctness/regression coverage; full external game gate remains separate. |
| First-main equality cutoff correction | [Discriminator](../experiments/first-main-cutoff-correction/README.md) and [mandatory completion](../experiments/first-main-cutoff-correction/mandatory-completion/README.md) pass: expected old equality failure, 196 library + 209 diagnostic + two development tests, all 7,673 mandatory cases/115 files. [Fresh own-PGO/full54](../experiments/first-main-cutoff-production/README.md) closes 432 lives/864 offline checks: 68.569086 CPU s corrected versus 68.446861 s retained62, +0.178569%; no optimization gain gate. [Gameplay](../experiments/first-main-cutoff-gameplay/README.md) passes all33 lifetimes and literal focused replay. [Locally adopted](../experiments/first-main-cutoff-adoption/README.md); no public equality witness, full-game qualification or parity claim. |

Current proposals and source trials:

| Idea | Current position |
|---|---|
| Enumerate checked destinations through the existing evasion mask | [Parked after fixed70](../experiments/checked-enumeration-compiler/screen-results.md):generic0.27077% lower,4/7 lower; all70 live/offline checks pass.196 tests/compiler review established pruning with code/frame growth. No retune/repeat/PGO rescue. |
| Replace pressure mark bytes with per-kind weak/strong presence sets | [Parked after fixed70](../experiments/pressure-presence-compiler/screen-results.md):generic0.4281% slower,3/7 lower; all70 live/offline checks pass. Compiler stage passed200 tests and retired the byte consumer, but smaller frames did not produce a passing CPU screen. No retune/PGO rescue. |
| Replace unchecked pinned-source projections with a pin-ray test | Lower-priority hypothesis; proof and added setup costs unresolved. |
| Reorganize TT identity headers/payloads, or align groups | [Compact48 own-PGO trial parked](../experiments/compact48-tt/report.md): 0.29295% lower, 6/7 lower, below the fixed 0.5% gate; 196 tests, fresh 54-case training and all 70 live/offline screen checks pass. Same G/one allocation and payload-free identity misses survive backend review. Dense slabs remain untried; no retune/repeat/adoption. |
| Counts-guided mailbox attacks | Earlier R8 hypothesis; never implemented or measured. |
| Skip private shelter work with an exact zero multiplier | Source proposal only; retain public component behavior. |
| Direct-output Influence with safe initialization/rollback | Unimplemented transport alternative; distinct from E44. |
| Packed ordering records | Deferred; larger512-entry workspace undermined the original size premise. |
| Apply quiescence children into caller-owned storage | Deferred, distinct from E66/E67; no performance result. |
| Broader layout/restoration alternatives | Architecture alternatives remain possible; no automatic rewrite or selected trial. |

Already rejected caches, Influence deltas and copy-only changes are not fresh
ideas simply because they are rediscovered. No last-mile optimization variant
has been promoted. The first-main correction is locally adopted for conformance;
retained62 remains the initial production control.
Bulk records, original history and detailed audit catalogs live in
`/home/legolas/rook2-experiments`; see [archive layout](evidence-layout.md).

Builder follow-up: the [Debian dual-runtime recipe](../build/linux-builder/README.md) now builds all four main/diagnostic outputs with checksum-locked diagnostic vendoring and offline compilation. Both diagnostic companions pass 25 position-setup fixtures, including musl inside Alpine. This is packaging validation, with no new performance result or candidate replacement; see the builder validation record for limits.

Static-glibc packaging: added a third runtime to the Debian builder. Both plain binaries compile offline and have no ELF loader/shared-library requirement. Alpine checks pass 25 position-setup + 4 diagnostic search cases and 8 ordinary interruption sessions / 24 searches. No performance or full qualification claim; [static validation](../build/linux-builder/static-validation.json).

Static-glibc Alpine timing: the existing plain release build (O3/ThinLTO, **no PGO**) passed standard54 at 77.554450 s native CPU median sum and one full12 pass at 781.715662 s CPU / 786.921638 s wall, 632 searches / 5801 posts. Entire container pinned CPU14; this does not isolate static-linking cost against earlier PGO builds. [Setup and concise report](../experiments/static-glibc-alpine-performance/README.md).

Static-glibc Alpine own-PGO: [completed trial](../experiments/static-glibc-pgo-alpine/README.md) reports 67.192095 s native CPU for standard54 (54 excluded warmups + 162 measured lifetimes) and 676.375347 s for one full12 pass (632 searches / 5801 posts). Saved-record audit passes; all Alpine helpers share CPU14 and training overlaps standard54. Descriptively 13.361393% / 13.475528% below the earlier plain static-glibc totals in separate windows with the same whole-lifetime accounting; no cross-engine parity, adoption or final qualification claim.

Static-glibc own-PGO Alpine follow-up: all54 strict training cases produced verified native profiles; use-build and reconciliation pass. Entire container on CPU14: standard54 median sum 67.192095 s CPU / 67.553958 s wall; one12-game pass 676.375347 s CPU / 680.527493 s wall, 632 searches / 5801 posts pass. CPU reductions versus the separate-window plain-static run are 13.36% / 13.48%. No artifact promotion or final qualification. [Supervised setup/results](../experiments/static-glibc-pgo-alpine/README.md).

Release reproducibility follow-up: a bounded upstream compiler attempt did not match candidate68. The pinned Debian toolchain reproduces both original hashes, including after converting the original profile to checked-in LLVM text. The cleaned Docker builder produces dynamic/static glibc pairs with all debugging retained; two clean containers produce identical four-artifact results. The new static pair passes mandatory115/7673, standard54 and the focused12/632 plus continuity/seed/wire pre-gate. One before-native wire fixture-path setup repair is preserved, with no completed native request retried. Tag-only packaging verifies the committed four-hash manifest. No new performance or full-game-gate claim; [release verification](../release/README.md).

- **WASM platform adapter (2026-11-02):** shared Rust core with a portable influence
  transpose, Node protocol runners and browser worker API. Exact local modules
  pass mandatory115/7673, standard54 and focused12/632 plus continuity/seed/wire
  controls. Chromium smoke and preset/stop-race checks pass. Diagnostic host-clock
  and wire-affinity setup repairs are recorded. No speed claim or full game gate;
  see `wasm/README.md` and `wasm/validation.json`.

- **Matched WASM runtime timing (2026-11-02):** all54 cases, one warmup plus three
  measured runs/runtime/case,648 exact replays. Go-to-move CPU median sums:
  native PGO67.899s, Node118.947s (1.752x), Chromium renderer113.520s (1.672x).
  Quiet-window14 measurements; browser/controller housekeeping0. Initial server-log
  stall discarded; repaired fresh batch passes. Local comparison only, with
  non-PGO WASM and no full-browser/PMU/final-qualification claim. See
  `experiments/wasm-performance/README.md`.

- **WASM compiler/runtime tuning (2026-11-03):** no Rust changes; full LTO plus
  SIMD128/bulk-memory cuts normal Chromium full54 search CPU from113.766s to
  105.271s (7.47%;53/54 lower). Eager V8 yields Node105.366s and Chromium101.053s,
  but cold-start CPU gains shrink to2.07% for Node and reverse to5.45% worse for
  Chromium. Resident-instance six-case screen improves3.28%; Binaryen O3 is
  parked. All1,296 final streams pass replay and independent saved arithmetic;
  original artifacts preserved,94Rust files unchanged. Selected module remains
  experimental, without new mandatory/12/full-game qualification. See
  `experiments/wasm-tuning/README.md` and its small hash-bound result record.

## December 29 single-thread campaign

[First integrated prototype](../experiments/astra-native/README.md) combines
paired Influence, masked Activity, sparse tactical inventory and child table
prefetch. Own-PGO p5 used 13.523% less CPU than 5cf01208 across one alternating
54-case pilot on Vic vCPU6. All 54 were lower. Concurrent work on other cores
and one observation per image per case limit this estimate. The separate
mandatory diagnostic passed 7,673 cases. Release qualification is unchanged.

The quiet p5 confirmation used one excluded warmup plus three measurements.
Summed medians were 68.019226 s for 5cf01208 and 59.052863 s for 120f7a72,
a 13.182% reduction across 54/54 lower case medians. All 432 processes and
4,992 posts passed. [Confirmation and next trials](../experiments/astra-native/README.md#confirmation-of-p5).

[Guarded p27](../experiments/astra-native/README.md#second-confirmation-p27)
adds bounded projected replies, shelter, ordered list maintenance and
piece-square deltas. It reduced the sum of CPU medians from 67.718364 to
52.785504 seconds (22.051%) on the same 54 profiles. The original control
and candidate alternated for one warmup and three measured repetitions.
All 162 measured pairs were lower. The separate diagnostic passed all
7,673 mandatory cases. This remains local engineering evidence on Vic.

The same p27 ordinary image passed the local 12-game pre-gate, continuity,
seed and interruption controls. Independent reconciliation covered all 33
native lifetimes. The larger game qualification remains external.

[Integrated p44](../experiments/astra-native/README.md#third-confirmation-p44)
adds pawn and central evaluation, move ranking, child table hints, adjacent
king moves, check reuse and packed mobility scoring. Against the same archived
control, summed CPU medians fell from 67.705788 to 45.476178 s (32.833%).
All 162 measured pairs were lower and all 4,992 posts matched. Its diagnostic
passed 7,673 mandatory cases. The timed ordinary image passed the 12-game
pre-gate, seed, interruption and continuity checks with all 33 process
lifetimes independently verified. These are local Vic results.

[Integrated p81](../experiments/astra-native/README.md#fourth-confirmation-p81)
adds depth-one move selection with an exact fallback, reverse check masks,
material-score reuse, vector ordering, short tactical lists, retained pawn
subsets, influence seeding and sibling table hints. CPU medians summed over
54 profiles fell from 67.950934 s to 39.623911 s (41.687%). All 162 measured
pairs were faster. All 4,992 posts, 7,673 mandatory diagnostic cases and
33 gameplay lifetimes passed their respective checks. Separate development
probes on 4,096 starting positions agreed on 16,260 search calls. These are
local engineering results. The comparison uses the generic x86-64 image.

A separate [12-game pilot](../experiments/astra-native/README.md#independent-game-cpu-pilot-on-p81)
with the same p81 used 392.042676 s of native CPU against 678.182642 s for
the archive, 42.19% less across one pair per game. All 12 were lower and
all three raw protocol streams matched the archive. The comparison has
one sample per image per game, with no warmups or repeatability estimate.

[Integrated p131](../experiments/astra-native/README.md#fifth-confirmation-p131)
combines reverse evasion generation, packed pawn and slider moves, early
quiet filtering, late recapture selection, phase sharing, priority ordering
and compact Activity curves. Its own-profile generic build used 8.96% less
CPU than p81 on the 54 profiles. The direct confirmation against the
archived ordinary build went from 67.668735 to 36.128826 CPU seconds
(46.609% less). All 162 measured pairs were faster and all 4,992 posts
matched. The same source passed the 7,673 mandatory cases. The timed
binary passed all 33 local gameplay lifetimes. Median peak RSS rose by
290 KiB on the 16 MiB table and 278 KiB on the 64 MiB table. The full
external gate remains open.

[Integrated p237](../experiments/astra-native/README.md#sixth-confirmation-p237)
combines packed king and knight generation, signed piece-square prices
bound to each search, shared placement and prefetch data, deferred check
detection on early returns, and changes to Activity, shelter and pawn
progress. This generic x86-64 image saved 5.80% over p131 on the 54 profiles.
The paired confirmation against the archived ordinary engine took CPU from
67.623776 s to 34.002519 s (49.718% less). All 162 measured pairs were
faster and 4,992 posts matched. Mandatory diagnostics passed 7,673 cases.
All 33 gameplay lifetimes passed on the measured image. Median per-process
peak RSS rose by 306 KiB with a 16 MiB table and 282 KiB with 64 MiB.
These are local engineering results using the training corpus for timing.

[Separate p196v image](../experiments/astra-native/README.md#separate-x86-64-v3-confirmation-p196v)
requires x86-64-v3 and uses the 196 source. Enabling v3 saved 3.27% on
196 and 2.47% on 237, and 196 led by 0.19% at v3. The direct comparison
with the generic archive fell from 67.916900 s to 33.293489 s (50.979%
less). All 162 measured pairs were lower and 4,992 posts matched.
The v3 diagnostic passed 7,673 cases and the measured image passed
33 focused gameplay lifetimes. The generic branch retains p237. The
full external gate and release approval remain open.

### December 29 browser comparison

The [browser study](../experiments/astra-wasm/README.md) used identical
WASM settings for the original source and the optimized core. Porting
p237 to the browser gave a 24.42% CPU reduction over the original.
W25 adds a common subtraction and XOR method for sliding-piece rays and
SIMD128 code for Activity, Influence, shelter, chronological lists and
ordering. Its direct comparison against the original took Chromium
renderer CPU from 104.879336 s to 56.080083 s (46.53% less). Every one
of the 162 measured pairs was lower for CPU and wall time, and all
4,992 posts matched. The separate diagnostic passed 7,673 mandatory
cases. These local comparisons time search in an isolated worker on
Vic. They exclude startup and use different timing boundaries from the
native study.

The exact w25 module passed the local 12-game gate, continuity, seed
controls and eight interruption sessions in the Node host. Clean rebuilds
from the same frozen source directories reproduced all three benchmark
images byte-for-byte.

### Shared native and browser implementation

The [p276 native comparison](../experiments/astra-native/README.md#seventh-confirmation-p276)
and [w105 browser comparison](../experiments/astra-wasm/README.md#w105-performance-and-verification)
used the same engine source. They retain the earlier native slider
implementation on x86-64 and use browser-specific SIMD128 where it proved
useful. The shared changes reduce copying across recursive calls and reuse
pieces of the evaluation. Both fresh-process native and fresh-worker
Chromium comparisons used the original source as their own reference.

| Target | Original CPU seconds | Candidate CPU seconds | Reduction |
| --- | ---: | ---: | ---: |
| Native, generic x86-64 | 67.668001 | 32.953779 | 51.30% |
| Chromium WASM, fresh worker | 104.929610 | 54.446213 | 48.11% |

Both candidates lowered CPU on all 162 measured pairs, matched the
released outputs and passed their local conformance and focused game
checks. The native timing covers the whole process. Browser timing
covers the renderer during the search request. Each result is specific
to its own timing boundary. Training an additional module for workers
that stay alive looked promising on a seven-position screen. The
browser study reports this separately because the training profiles
overlap that screen.

### Shared source with WebAssembly bit-plane scoring

The next checkpoint combines [w351 browser scoring](../experiments/astra-wasm/README.md#shared-source-w351)
and [p294 native results](../experiments/astra-native/README.md#eighth-confirmation-p294).
SIMD128 workers score multiple squares at once from the final Influence
bits. The native build uses the byte representation. Both reuse proven
king-safety information during tactical search. Both candidates trained
with Rust 1.99.1 on the 54 timed positions.

| Target | Original CPU seconds | Candidate CPU seconds | Reduction | Positions lower |
| --- | ---: | ---: | ---: | ---: |
| Native, generic x86-64 | 67.590869 | 31.671866 | 53.14% | 54/54 |
| Chromium WASM, fresh worker | 105.524540 | 50.836165 | 51.83% | 52/54 |

These are separate comparisons against the starting images. Each measures
the combined effect of source, compiler and training. Both passed all
7,673 mandatory cases and the 12-game local checks. Fresh Chromium
workers took 8 and 15 ms more CPU on the two shortest searches. The
standalone w253 worker improved over the previous trained w105 worker
by 7.77% in a separate comparison on 12 games outside the training set.
The browser study identifies the exact compiler and image for each run.

### Shared source with indexed diagonals and pawn reuse

The [w487 browser study](../experiments/astra-wasm/README.md#shared-source-w487)
and [p306 native study](../experiments/astra-native/README.md#ninth-confirmation-p306)
combine indexed sliding attacks, faster pawn and positional evaluation
and WebAssembly-specific inlining choices. The same Rust sources passed
7,673 mandatory cases on both targets. The 54-position comparisons
include training on those positions. The 12 games were separate from
the training set.

| CPU seconds | Original | Candidate | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 67.731421 | 30.445372 | 55.05% |
| Chromium fresh workers, 54 positions | 103.913485 | 46.093565 | 55.64% |
| Chromium resident workers, 54 positions | 99.852703 | 40.420934 | 59.52% |
| Firefox ESR resident workers, 54 positions | 108.488250 | 44.535437 | 58.95% |
| Chromium workers, 12 games | 1001.510785 | 407.938126 | 59.27% |

The fresh Chromium build improved all 54 positions, including the two
short searches that had regressed. Across the 12 games, w487 reduced
renderer CPU by another 4.13% over w351 and matched all 5,801 numeric
posts. The 95th percentile of wall time across 632 searches fell from
4.23 seconds in the starting build to 1.73 seconds in w487. Native
timings cover a complete process. Browser measurements cover search
requests. All measurements used the same AMD machine.

### Shared source with partial evaluation reuse

The [w581 WebAssembly study](../experiments/astra-wasm/README.md#shared-source-w581)
and [p312 native study](../experiments/astra-native/README.md#tenth-confirmation-p312)
measure the next shared source. It reuses activity, center and shelter
scores only after checking exact board planes and material, and preserves
the original work charges. The remaining search changes speed up king
lookup, attack comparisons and ordered move generation. Both targets
passed all 7,673 mandatory cases and focused game checks.

| CPU seconds | Original | Candidate | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 67.716399 | 29.548288 | 56.37% |
| Chromium fresh workers, 54 positions | 103.978227 | 44.344562 | 57.35% |
| Chromium resident workers, 54 positions | 99.414508 | 38.944368 | 60.83% |
| Firefox ESR resident workers, 54 positions | 108.797577 | 42.613438 | 60.83% |
| Chromium workers, 12 games | 999.840554 | 391.305475 | 60.86% |

The comparisons include compiler and training changes. Training used
the same 54 positions. The 12 games were outside that set. Across 632
game searches, median wall time fell from 1.37 seconds to 535 ms and the
95th percentile from 4.23 to 1.62 seconds. The reduction from w487 in
that same game run was 3.66% CPU. All results are single-threaded on
one AMD machine with the same timing boundaries as the w487 study.

### Shared source with specialized recursive search

The [w724 WebAssembly study](../experiments/astra-wasm/README.md#shared-source-w724)
and [p351 native study](../experiments/astra-native/README.md#eleventh-confirmation-p351)
cover search paths specialized for the placement permission established
at entry. They combine those paths with packed private history fields,
short tactical sorting, reuse of the capture exception and king shelter
calculations on the existing piece planes. Native and browser passed
7,673 mandatory cases and the local game checks.

| CPU seconds | Original | Candidate | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 67.753020 | 29.282445 | 56.78% |
| Chromium fresh workers, 54 positions | 104.227164 | 43.665353 | 58.11% |
| Chromium resident workers, 54 positions | 100.073059 | 38.446209 | 61.58% |
| Firefox ESR resident workers, 54 positions | 110.080827 | 42.803101 | 61.12% |
| Chromium workers, 12 games | 1001.128604 | 384.000374 | 61.64% |

These single-thread results on Vic include compiler and training changes.
The 54 positions overlap training. Against the preceding p312 and w581
builds, native CPU fell 1.63%, resident Chromium CPU fell 1.39% and
Firefox was flat. In the separate games, Chromium CPU fell another
1.53%. Across 632 requests the median wall time was 524 ms and the
95th percentile was 1.61 s. All timings use the previous boundaries.

### Reusing queen reach and extension decisions

The [w850 Wasm study](../experiments/astra-wasm/README.md#shared-source-w850)
and [p352 native study](../experiments/astra-native/README.md#twelfth-confirmation-p352)
share the same sources. They filter king replies and pins earlier, use
queen rays to price aligned friendly sliders, share move ranking rules
and reuse extension decisions on fixed move inventories. Wasm SIMD also
gathers slider prices in parallel. Both targets passed 7,673 mandatory
cases and the focused game checks.

| Single-thread CPU seconds on Vic | Previous best | New build | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 28.927544 | 28.166204 | 2.63% |
| Chromium resident workers, 54 positions | 38.181066 | 37.481089 | 1.83% |
| Firefox ESR resident workers, 54 positions | 41.978579 | 39.937355 | 4.86% |
| JavaScriptCore shell, 54 positions | 42.404464 | 41.490797 | 2.15% |
| Chromium workers, 12 separate games | 383.595975 | 369.201619 | 3.75% |

The previous builds were p351 and w724r99p. The 54 positions overlap
training. Separate comparisons against the original images gave 58.06%
less CPU on native and 59.32% less on fresh Chromium workers. All
12 separate games used less CPU. Among their 632 searches, median
wall time fell from 523 to 504 ms and the 95th percentile from
1.615 to 1.530 s. CPU6 handled timing with its sibling idle. All
results are on the same AMD host. Full qualification remains external.

### Scoring both colors in two piece walks

The [w900 Wasm comparison](../experiments/astra-wasm/README.md#shared-source-w900)
and [p353 native comparison](../experiments/astra-native/README.md#thirteenth-confirmation-p353)
use the same source. Pawn evaluation now visits active knights of both
colors together, then visits active bishops and rooks. Small lookup tables
preserve pawn penalties, integer rounding and the exact relation charges.
Both builds passed 7,673 mandatory cases and the focused game checks.

| Single-thread CPU seconds on Vic | Previous best | New build | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 28.081790 | 27.427000 | 2.33% |
| Chromium resident workers, 54 positions | 36.831359 | 36.355181 | 1.29% |
| Firefox ESR resident workers, 54 positions | 39.747261 | 39.467409 | 0.70% |
| JavaScriptCore shell, 54 positions | 41.334056 | 40.560542 | 1.87% |
| Chromium workers, 12 separate games | 367.342049 | 362.282498 | 1.38% |

The controls were p352 and w850r99p. Against the original images,
the cumulative CPU savings reached 58.94% on native and 59.99% in
fresh Chromium workers. The 54 positions overlap training. All 12
separate games used less CPU. Across their 632 searches, median wall
time fell from 500 to 493 ms and the 95th percentile from 1.521 to
1.495 seconds. All timings used CPU6 with sibling 7 idle on the same
AMD host. Full qualification remains external.

### Pawn races, advance exposure and stable root ordering

The [native p354](../experiments/astra-native/README.md#fourteenth-confirmation-p354)
and [Wasm w980](../experiments/astra-wasm/README.md#shared-source-w980)
builds share the same engine source. Skip unused race calculations
when other material precludes a pawn ending. On Wasm SIMD, reuse the
normalized attack maps to classify exposed pawn advances on a cache
miss. For up to 64 root moves after the pinned head, insertion sort
keeps equal work in its original order. Both builds passed 7,673
mandatory cases and the focused game gate.

| CPU seconds on Vic | Prior build | New build | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64, 54 positions | 27.470167 | 27.248114 | 0.81% |
| Chromium resident workers, 54 positions | 36.458443 | 35.778021 | 1.87% |
| Firefox ESR resident workers, 54 positions | 39.343832 | 39.255850 | 0.22% |
| JavaScriptCore shell, 54 positions | 40.530028 | 40.030506 | 1.23% |
| Chromium, 12 games in both build orders | 722.712596 | 717.228564 | 0.76% |

The controls are p353 and w900. Against the original images, CPU fell
59.19% on native and 60.53% in fresh Chromium workers. The 54 positions
overlap profile training. The 12 separate games ran twice, reversing
the order on each game. Both runs saved CPU overall. A different
mobility formula improved Chromium more in screening but delivered
little gain elsewhere. The selected source saved CPU in every runtime.
All timings used CPU6 with sibling 7 idle on one AMD host. Full game
qualification remains external.

## Remembered group occupancy and mobility scoring

[Native p355](../experiments/astra-native/README.md#fifteenth-confirmation-p355)
and [WebAssembly w1100](../experiments/astra-wasm/README.md#shared-source-w1100)
share the same source. WebAssembly can reject empty remembered groups
using one bit per group. Native kept its existing table access after
the shared version lost 0.91% in screening. The SIMD activity path
scores knight and queen destinations with disjoint bit masks and
population counts. No semantic work charges changed.

| CPU seconds on Vic | Prior | Candidate | Reduction |
| --- | ---: | ---: | ---: |
| Native generic x86-64 | 27.330684 | 27.288384 | 0.15% |
| Chromium resident worker | 36.331097 | 35.825485 | 1.39% |
| Firefox ESR resident worker | 39.375861 | 39.348011 | 0.07% |
| Linux JavaScriptCore shell | 40.457302 | 40.108765 | 0.86% |
| Chromium across 12 separate games | 360.921431 | 355.028811 | 1.63% |

The controls are p354 and w980. The first four rows sum medians on
54 positions also used for training. The native and Firefox changes
are small. The 12 separate games alternated build order. All 12
games and 554 of 632 individual searches used less CPU. Compared to
the original images, native CPU fell 59.41% and fresh Chromium CPU
fell 60.88%. All timings used CPU6 with sibling 7 idle. Each build
passed all 7,673 mandatory cases and its own 12-game replay. Full game
qualification remains external.

Reversing the order on every game saved 1.46% CPU in the second
run. Pooling both orders gave 1.55% less CPU and 1.56% less wall time,
with lower CPU in 12 of 12 games and 576 of 632 distinct searches.
