# Rook2

**Multicore research closed on 2026-12-22 at the owner's request.** This branch
preserves the integrated paired-Influence engine and completed experiment records;
accepted main/release remains separate. The final packed-ordering experiment
[passed numerical and compiler admission](experiments/multicore-feasibility/packed-priority-records-admission/compiler-review.md)
but was never timed or integrated. Unfinished timing drafts are archived outside
the repo; see [branch closeout](STATUS.md#branch-closeout--2026-12-22).

Imp2 owned the work, with imp2-lead as a selective architectural adviser. The
[successor handoff](docs/research/multicore-handoff.md) records prior experiments,
exact retained artifacts and restart obligations. Historical experiment selections
below do not authorize further work.

**Latest research performance leader, provisional.** Paired-ray Influence
`4c6bea27`/own profile `d5eb63bb` improves the matched 54-case search sum in
all four thread modes. Its
[own-PGO comparison](experiments/multicore-feasibility/paired-influence-own-pgo/report.md)
measured **66.775200 / 62.470375 / 56.020238 / 54.655357s** at one through
four threads, respectively: **2.330 / 2.272 / 2.907 / 2.999% lower** than
the corresponding450e modes. Four-thread CPU fell to218.606150s; its search
time is19.205% below accepted serial at3.228x total CPU. New one-thread mode
is1.289% below accepted serial in this window. Each cell has one observation;
these are descriptive gains, not universal bounds or qualification. All766
training/comparison/idle lives and saved audits passed. The tested76-input
source now [matches this research branch](experiments/multicore-feasibility/paired-influence-research-integration/README.md).
Its [local behavioral lane](experiments/multicore-feasibility/paired-influence-behavior/report.md)
passes exact-image mode4 regular12/632 and short1/3/4; a separate same-source
default1 diagnostic passes7,673 mandatory cases. Library322 passes/1 ignored,
diagnostic209 and development2 checks complete the selected scope. Full external
and production/performance qualification remain separate. Established450e/CCC
artifacts and their evidence remain intact.

**Previous four-thread option, behavior checked.** Exact `450e0bc5`/profile `eedd051f`
uses two color helpers and one authoritative pawn/cache helper. Its
[own-PGO/full54 comparison](experiments/multicore-feasibility/full-cache-peer-four-own-pgo/report.md)
measured **56.227002s versus57.159565s** for preserved CCC at three threads:
1.632% lower search wall,31.132% more whole-native CPU,38/54 cases faster.
It is2.166% lower than its same-image three-thread mode (47/54 faster).
The same-image one-thread mode was0.735% above accepted serial. These are single
observations, with case43 still regressing. A subsequent
[two-pass exact-image repeat](experiments/multicore-feasibility/full-cache-peer-four-repeat/report.md)
confirmed aggregate gains of1.482% and1.703% versus preserved CCC3, pooled1.593%
with31.191% more CPU. Of54 cases,36 improved in both passes,11 lost in both
and7 were mixed. All324 repeat lives passed; this remains descriptive evidence,
with qualification scope and adoption separate. Subsequent
[local behavioral checks](experiments/multicore-feasibility/full-cache-peer-four-behavior/report.md)
passed mode4 regular12/632 plus short controls in modes1/3/4. A distinct
same-source default1 diagnostic companion passed all7,673 mandatory cases.
The launcher permission failure and metadata-only repair remain recorded;
the ordinary image was unchanged. External acceptance and production/performance
qualification remain separate. All872 earlier native lives passed; the original
saved-auditor CPU-mask failure remains recorded alongside the passing corrected
read-only audit, with no native/merge repeat. The prior three-thread options below
remain preserved with their own evidence.

A [paired12-game cost study](experiments/multicore-feasibility/full-cache-peer-four-game-cost/report.md)
measured564.645295s versus569.851016s whole-native wall: four threads saved0.914%
at32.106% more CPU, with10/12 games faster. Main and Openings improved; Switching
was effectively flat. These lifetime measurements have different boundaries and
workload from the54-case search timings and are not pooled with qualification.

The [exact76-input source integration](experiments/multicore-feasibility/paired-influence-research-integration/README.md)
is now this research worktree's engine source, extending the preserved75-input
[cache-peer checkpoint](experiments/multicore-feasibility/cache-peer-research-integration/README.md).
Default execution remains one
thread; four-thread use is opt-in with `--threads=4 --owner-local-inventory
--q-owner-local-inventory --tt-prefetch`, capped by permitted CPU affinity.
No defaults, feature behavior or cache-failure semantics changed during copying.
A fresh build from this path is a new artifact, not the checked4c6 binary.
[Build identity guidance](docs/production-build.md) separates research artifacts
from the preserved serial release recipes.

A later [BMI1 builder comparison](experiments/multicore-feasibility/bmi1-influence-direct-own-pgo/report.md)
passes982 lives/audits. Its four-thread search sum is56.131170s versus56.202591s
for450e in that window (−0.127%); BMI versus matching generic is slightly slower
at1/3 and0.116% lower at4. Preserve this small mixed result without replacing the
established options or adopting its source. The separate
[paired-ray check](experiments/multicore-feasibility/paired-influence-admission/report.md)
passes six numerical controls, a generic build and emitted-code review; no added
copy layer blocks the mechanism. Its [matched64-life generic screen](experiments/multicore-feasibility/paired-influence-screen/report.md)
reduces summed three-case search medians1.625% at1 thread and2.539% at4, with
matching CPU reductions. All three medians improve;35/43 ranges separate and08
overlaps. The subsequent own-PGO/full54 result above supports retaining the
paired image as the new performance leader; behavioral qualification is separate.
The established450e/CCC options remain preserved. The research-source integration
does not promote accepted main or release.

**This worktree is the deterministic multicore research branch.** The retained
three-thread performance reference is `9287c579`, own profile `84c8606e`, with
`--tt-prefetch` and both inventory hooks. Its
[own-PGO 54-case comparison](experiments/multicore-feasibility/q-checker-handoff-own-pgo/report.md)
totaled 57.475545s versus 57.731043s for the previous `2bf44cd3` image in
the same run. Two subsequent [exact-image repeat passes](experiments/multicore-feasibility/q-checker-handoff-repeat/report.md)
averaged **57.598582s versus 57.770969s**, **0.298% lower**. Each pass favored
the new image; 40 of 54 pooled cases were faster, with 24 faster in both passes.
These are descriptive observations, not statistical significance evidence.
The change reuses checking-piece identities at an existing Q reply-generation
boundary. Its 60 focused checks and full54 replay checks passed; its own broader
behavioral qualification is still open. It is a research option, not a release.

A newer Q entry-borrow image, `cccfd4a0`/profile `3b1d574b`, measured
57.606187s versus 57.665120s for 9287 in its
[own-PGO/full54 comparison](experiments/multicore-feasibility/q-entry-position-borrow-own-pgo/report.md).
Two subsequent [exact-image passes](experiments/multicore-feasibility/q-entry-position-borrow-repeat/report.md)
averaged 57.386202s versus 57.448183s, a small 0.108% reduction, with pooled
cases split 27 faster/27 slower. Preserve both options and the established
reference; this is a limited aggregate gain. Its generic compiler proof removes a 160-byte Q entry
snapshot; that proof does not establish the cause of the PGO timing difference.

Its [one-thread repeat against accepted serial](experiments/multicore-feasibility/one-thread-serial-repeat/report.md)
measured 0.753% and 0.497% more search time, pooled 0.625%, with matching CPU
overhead. This supports close net one-thread performance on the 54-case suite;
it does not establish a universal within-1% bound.

The preserved `2bf44cd3` image averaged 58.136s versus 58.459s for c242 in
two earlier [matched 54-case rounds](experiments/multicore-feasibility/tt-prefetch-repeat/report.md).
That image passed its own local regular12 pre-gate and focused session checks;
its same-source generic companion passed the mandatory diagnostic subset in
default-one-thread mode. Those passes belong to their recorded artifacts and
configurations and do not transfer to `9287c579`.

The preceding [c242 candidate](experiments/multicore-feasibility/single-owner-own-pgo/report.md)
completed its earlier descriptive 54-case survey in58.692s, versus58.935s for the prior
three-thread candidate and69.641s for accepted serial:0.41% and15.72% lower,
respectively. It uses2.526x serial CPU; its one-thread mode was1.29% slower than
serial in the same window. The coordinator prepares ordinary and eligible
unchecked-Q move lists while its two evaluation helpers are busy. Owner-local
flight state removes normal dispatch/completion lock arbitration under a restricted
activation API; cold lifecycle and actual reader retirement remain synchronized.
All270 comparison replays passed, with39/54 cases faster than the prior candidate
and54/54 faster than serial. The exact candidate is c242f0e4/profile1a81bdac;
the previous a4ec image and all predecessors remain preserved.
These are single observations, not confidence intervals. Broader exact-image
behavioral qualification and adoption remain open.

The earlier [two-thread checkpoint](docs/research/deterministic-multicore-outcome.md)
and all isolated three-/four-thread images retain their own evidence. Canonical
research source now contains the76-input integration described above; accepted
serial release bytes below are unchanged. Historical KingWCR timings are not a
matched comparison.

This research is governed by the [multicore mission](docs/deterministic-multicore-mission.md).
On 2026-10-26 the owner restored an open architectural agenda: seek useful scaling
across increasing thread counts, with branch queues as one hypothesis rather than
the primary approach. The two-thread outcome is a preserved checkpoint, not closure
of the investigation. See [current research status](STATUS.md).

An independent Rust implementation of the released KingRE ordinary-play specification. The [mission](../imp-perf-mission.md) and [KingRE v2.5.0 contracts](../king-spec/README.md) guide behavior and qualification.

**Preserved serial candidate: the first-main corrected build.** The tested first-main cutoff correction and test additions are adopted with the existing exact own-PGO ordinary image `5cf01208…` and separate diagnostic `68a1c304…`. Retained62 remains the initial comparison control. Position owns coherent attack planes; search retains copied-child state, retained evaluation and ordinary/tactical recursion.

The paired full54 comparison recorded **68.569086 whole-native CPU s corrected** and **68.446861 s retained62**, summed per-case medians: descriptive **+0.178569%**. The corrected image also passes all mandatory checks and one fresh behavioral12/632 plus continuity, seed and interruption lane. That game pass supplies no full12 timing result. The later audited external packet reports the original main image passed the 3,288-game recorded-oracle comparison within its stated limits. Final specification-owner and performance qualification remain separate; see the release manifest for artifact-specific evidence.

For the reproducible four-binary builder and tag-triggered release process, start with [release tooling](release/README.md) and its [qualification manifest](release/qualification.json). No binaries are stored in Git.

For engine history, start with the [local adoption/handoff](experiments/first-main-cutoff-adoption/README.md), [current status](STATUS.md) and [exact artifacts and build recipe](docs/production-build.md). The tested images/profile remain outside Git. Generic development builds do not select the tested own-PGO/ExtTSP artifact automatically. The release builder reproduces the qualified hashes and rejects mismatches against the committed manifest.

The ordinary `rook2` executable serves the live King XBoard byte stream. Optional `--diagnostic-seed-command` enables persistent `king_seed` overrides; `--work-clock=kingwcr` explicitly selects the default work clock, and `--work-clock-post=work` enables fine-work posts. The separate [diagnostic adapter](diagnostic/README.md) serves mandatory JSON operations; `rook2-dev` provides the [development interfaces](tools/README.md).

A fresh generic development build, with a new output directory:

```sh
python3 tools/build.py --mode generic --bin rook2 \
  --output /home/legolas/rook2-experiments/fresh-generic-build
```

Use `--bin rook2-dev` for development commands such as `inspect`, `perft` or `search`. Consult the production recipe before measuring a rebuilt artifact.

- [Current status](STATUS.md): current candidate, closed trials and remaining obligations.
- [Production build](docs/production-build.md): distinct ordinary/diagnostic/profile identities.
- [Local handoff manifest](experiments/first-main-cutoff-adoption/manifest.json): exact artifact/evidence bindings and unresolved external fields.
- [Performance ideas/results](docs/performance-experiments.md): brief historical trials and untried proposals.
- [Evidence layout](docs/evidence-layout.md) and [historical status](STATUS-history-20261020.md): preserved checkpoints and relocated raw records.
- [Contribution and clean-room rules](AGENTS.md).
