# Single-thread native search experiments

The starting tree is e6e9bba952f7e76ef29979d9c541205c75fba7e0. The fixed native
comparison image is the dynamic first-main corrected ordinary build 5cf01208.
No changes to the release manifest or shipped artifacts are implied.

## First integrated prototype (p5)

* Compute opposite Influence rays together with source subtraction and byte
  reversal, and use an 8 × 256 rank table for horizontal rays. Weaken targets
  beyond friendly queens once per source. This draws on the single-worker
  version of Rook2's paired Influence study on its multicore research branch.
* Construct Activity direct and additional destinations separately with blocker
  masks for each kind. Accumulate category and pressure from set bits. The
  public scalar path still handles untrusted placement and supplied data.
* In non-check tactical generation, keep the special pawn prefix, derive
  candidate pawn sources in parallel, and construct slider checks and captures
  as bit sets. Emit in the prescribed chronology and direction order.
* Hint both ends of the actual 48-byte child transposition group for nonzero
  main depth and internal ordering. This is a read prefetch on x86-64. There
  is no change to probe, cutoff, collision or replacement rules.

### Evidence on Vic

The generic screen used two measured repetitions of ten profiles in alternating
order. Sums of per-case CPU medians were 17.1606805 s for unchanged source,
16.710398 s for Influence alone, 16.4370885 s for tactical changes alone and
15.119204 s for Influence plus Activity. The comparison checked all 80 runs and
1,096 posts. These estimates are specific to the screen. Effects do not add.

p5 was trained on each standard54 case once, then built with its own merged
profile and profiled-only ExtTSP. The first alternating comparison used one
sample per case per binary, no warmup. The released comparator and direct
output checks passed for all 108 processes and 1,248 posts.

| Binary | Sum of CPU seconds | Sum of wall seconds |
|---|---:|---:|
| Archived ordinary | 77.131986 | 77.253489 |
| p5 | 66.701068 | 66.819923 |

p5 used 13.523% less CPU in this pair and was lower on 54/54 cases. This was
an engineering pilot. Builds and diagnostic checks ran on other cores during
parts of this window. The standalone control was 69.774530 CPU s earlier.
The guest recorded zero busy ticks on sibling 7. Host exclusivity was not
verified. Whole-child wait4 includes a short Python pre-exec interval. Wall
time is prefork to reap. Instruction and cycle events returned EACCES.
Each post is checked at the published boundary, without extrapolating to
terminal work. No final performance or cross-host acceptance claim follows.

The separate generic diagnostic build passed the 115 mandatory files, 7,673
cases and 117 operations. Debug tests passed for 202 core, 2 development and
209 diagnostic tests. Independent differential reviews included 65,536 joined
tactical setups and 4,096 dense Activity setups. Additional checks are recorded
in the raw evidence directory.

### Reproduction

Use Vic's Debian Rust 1.85.1, LLVM 19.1.7 and the released local v2.5.0 spec
and archived raw first-main streams. The build uses generic x86-64 with the
repository release profile. Keep 6 isolated, its sibling 7 idle and helpers
on 0–5,8–13. Work from a fresh directory outside Git. The local runners use
known paths on Vic. Choose the source revision being studied before starting.

```sh
root=$HOME/rook
d=$(mktemp -d "$HOME/rook2-experiments/native.XXXXXXXX")
cp -a "$root/experiments/astra-native/." "$d/"
cd "$d"
ln -s "$HOME/rook2-experiments/first-main-cutoff-production-20261020-01/use-build/rook2-exact" base
taskset -c 0-5,8-13 ./train trial "$root"
CASES=all ROUNDS=1 ./screen compare base ptrial
./report compare
./mandatory/run "$root" "$d/mandatory/check"
./gameplay/run "$d/ptrial/bin" "$d/gameplay/check"
```

The build and mandatory drivers default to generic x86-64. For a
separate experiment on a Linux host supporting x86-64-v3, prefix both
`./train` and `./mandatory/run` with `ROOK_EXPERIMENT_CPU=x86-64-v3`.
Use fresh output labels for training, mandatory checks, paired replay
and gameplay. Both compilation stages of a training run use the selected
CPU. Keep each image tied to its own measurements and minimum ISA.

The last two commands need local Node process spawning. Never run full3288
here. Rebuilds in another directory can have different binary identities.
The mandatory runner uses a separate release diagnostic image. The gameplay
runner exercises the ordinary binary. See the subdirectory READMEs for scope.

Raw evidence lives under `/home/legolas/rook2-experiments/astra-1229`. The
p5 source, build flags and binaries are preserved in gen5 and p5. Use base54,
second, compare5, mandatory/g5-01, review-activity and review-tactical for
the corresponding records. The first interrupted pilot has no complete result.

* p5 binary SHA256 120f7a7291e1d5530ddec1c781acd2583841b310194e93dea953875a076230c1
* Profile SHA256 ec5e3ee5c7af2349014bd8ce11b2577825f6acbc0f0bd3491ad01594569add83
* Diagnostic SHA256 abee7b1c972bbf2c03d82bbb92ed95c1135dec718876ff7d52f8719c7e0dd42b

### Confirmation of p5

The follow-up confirm5 used the same binary pair with one excluded warmup
and three measured repetitions per case and image. Case order followed the
released standard54 inventory. Engine order alternated within each case and
across successive cases. Campaign builds and additional diagnostics waited
until the replay lock was released. CPU7 recorded zero guest busy ticks.

| Image | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| 5cf01208 | 68.019226 s | 68.100824 s |
| 120f7a72 | 59.052863 s | 59.133431 s |

CPU decreased 13.1821%. The candidate had lower medians on all 54 profiles
and lower readings on 161/162 pairs. Per-case reductions ranged from 3.68%
to 18.30%. By repetition, total CPU decreased 13.20%, 13.18% and 13.00%.
Splitting on order gave 13.14% when control led and 13.12% when it trailed.
The widest per-case max-minus-min span divided by median was 9.45% on the
control and 6.60% on the candidate. These descriptive statistics cover the
observed window. All 432 live and offline checks passed, with 4,992 posts.
For the confirmation use WARM=1 and ROUNDS=3 in the example screen command,
then run `python3 paired-report.py compare` for the per-case table.

### Next experiments

In the alternating two-repetition ten-case generic screen (third), g5 was
the integrated control. Omitting the prefetch increased summed CPU medians
1.26%. The shelter prototype reduced CPU 4.32% and bounded projected replies
reduced it 3.13% separately. Bulk slider emission improved nine medians but
increased the total 0.27%. Profile 53 had a 22% candidate span. A speculative
evaluation cache measured a 0.09% decrease and violated the PawnCache size
test. Its follow-up moved bookkeeping out of PawnCache and passed all unit
tests. Neither cache was adopted. All 120 replay checks and 1,644 posts
passed. Other housekeeping work overlapped parts of this screening window.

### Projected replies and shelter

The second integrated experiment (c13) combines the two strongest changes from
the preceding screen.

* Project tactical checks once. When the non-check tactical generator cannot
  have produced a double pawn push, the child has no en passant target.
  Castling cannot answer a check. Probe king escapes, then the single checker
  and its interposition squares for sources. Two legal witnesses suffice to
  reject the bounded case. Only zero and one are complete reusable lists.
  Keep the original ordering of the first two attackers for the bypass test.
  The repetition shortcut covers only a child halfmove clock below four.
* For validated search positions, use SSE2 on x86-64 to read shelter files
  and precompute local scores. Skip weighted terms only when the multiplier
  is exactly zero. Preserve individual terms in the public component view.

The c13 diagnostic passed 205 core, 2 development and 209 adapter tests and
all 7,673 mandatory cases. Review compared projected replies with a mailbox
oracle on 128,733 checked children, including 31,612 multiple checks without
the bypass. Separate shelter review found a difference for corrupted public
piece tags outside validated search. The promotion path restores the scalar
public implementation. The unguarded c13 source is an experiment only.

The alternating compare13 pilot used a single observation per engine and
profile. Builds and diagnostic checks ran on other cores. CPU7 had no guest
busy ticks. All 162 processes and 1,872 posts passed live and offline checks.

| Image | CPU seconds | Wall seconds | Profiles below control |
|---|---:|---:|---:|
| Archived ordinary | 71.571470 | 71.656926 | — |
| p5 | 62.361482 | 62.450353 | 52/54 |
| p13 | 57.521925 | 57.611041 | 54/54 |

That is 19.630% less CPU than the archive, 7.760% less than p5. Search
case 25 had the smallest reduction from the archive at 8.62%. For the source,
version fingerprints and raw evidence see c13, gen13, p13, compare13,
mandatory/c13-01, review-replies and review-shelter.

* p13 binary SHA256 55989b248d3d73d4608fedb9c107404ab9a497cc6852ae01de9b50dd04333635
* Profile SHA256 03cbd4672fae39de2ae9fd2dd6b27a04af6b2787ecc2c36bcd86fd9c790b4262

### Generic follow-ups

The next table gives changes in summed CPU medians relative to each listed
control. The fourth screen used 10 profiles. The lists-rays follow-up used
nine of them, omitting profile 1. Each used three measured repetitions and
no warmup. All 231 checks passed. Other housekeeping coincided with parts
of the fourth screen. Profile 14 had large within-window changes, so a noisy
single result does not support a precise estimate.

| Experiment | Control | Change | Lower medians |
|---|---|---:|---:|
| g14 packed ordering records | g13 | −0.17% | 4/10 |
| g15 SSE2 lists and piece-square deltas | g13 | −4.16% | 8/10 |
| g16 attack masks and known check status | g13 | −0.80% | 7/10 |
| g17 packed Activity inputs | g13 | +6.36% | 2/10 |
| g12 SSE2 lists alone | g5 | −0.59% | 6/9 |
| g7 bulk slider rays | g5 | −0.15% | 6/9 |

An untimed instrumented run on housekeeping CPU4 used profiles 1, 9, 35 and
53. The four streams matched the archive. Of 1,352,026 ordinary nodes that
completed the main move loop, 49.4% stopped at index zero and 2.5% had a
tied top preferred priority. This motivates testing deferred ordering.

### Second confirmation (p27)

This build adds the guarded shelter and projected replies above, then updates
the piece-square fingerprints and starting credit together. On x86-64 one
SSE2 comparison finds the source in its side's ordered 16-byte inventory.
A capture removes that byte while preserving chronology. Search can use
these operations only under the existing validated-root permission.
Untrusted callers continue to use the original typed lists. The byte-vector
test touches the full initialized 16-entry array including the sentinel tail.

The g15 review tested 137,514 transitions. It also exposed a difference when
a caller externally swaps the king and knight slots without updating the
board. The malformed public position now takes the original path. Separate
tests compare fast and scalar position, retained evaluation and validation
on generated paths. The guarded diagnostic ran 211 core, 2 development and
209 adapter tests and passed every mandatory case (115 files, 7,673 cases,
117 operations). A separate native test copy with the new x86-64 paths
disabled passed 210 tests. This exercises the fallbacks on the local machine.

The build used a fresh 54-stream training and profiled-only ExtTSP.
Confirmation used one excluded warmup and three measured runs per case per
image in alternating order. There were no concurrent campaign builds during
measurement. The guest recorded zero busy ticks on sibling 7. All 432 native
runs and 4,992 posts passed live and offline checks.

| Image | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| Archived ordinary | 67.718364 s | 67.796912 s |
| p27 | 52.785504 s | 52.861267 s |

p27 used 22.051% less CPU, with lower medians on all 54 cases and lower
CPU on all 162 measured pairs. The per-case reductions were 13.47% to
26.93%. By repetition, reductions were 22.069%, 22.044% and 21.983%.
They were 22.126% with control first and 21.939% with the candidate first.
The maximum case span divided by its median was 5.32% on the control and
2.24% on the candidate. These are within-window statistics against Rook2's
archived control. The time boundaries and limitations under p5 still apply.

* p27 ordinary SHA256 a153e3723efa0fe07cfaae05e8cb5848cb5f59041cf477b1ad2b9526cca249af
* Profile SHA256 7c1060c1189931268ed4b78c72d997cffd57c46017b4c2840dae7e73607f0b73
* Diagnostic SHA256 49a87d9ec57e5e5578b8f81ca08fece13a2159e5034990b240fb92a49e5fbb3f

Raw records are in confirm27, gen27, p27, mandatory/safedelta-01,
review-delta and alt27.

#### Focused gameplay for p27

The same ordinary image passed the released local pre-gate. Independent
reconciliation verified 12 games (632 searches and 5,801 posts), one
continuous process switching four segments (8 searches and 90 posts),
8 interruption fixtures (24 searches and 52 posts), seed controls and
three searches checking seed persistence. Of 33 native lifetimes, 25
exited normally and 8 invalid-command controls had the expected exit 1.
All 33 had post-exec observations. No retry was needed. This is behavioral
coverage. The game run did not measure performance or exercise full3288.
See gameplay/p27-01, in particular independent-reconciliation.json and
combine/report.json.

### Trials after the guarded implementation

All entries below are descriptive generic x86-64 screens. The fifth and sixth
used three measured rounds per profile. Follow, seventh and eighth used four.
All used the same ten profiles as the third screen, alternating order and no
warmups. Every run passed the live and offline checks. The fifth had other
builds on the host and several large excursions. Follow was a quieter repeat
of the three promising search variants. Numbers are percentage changes in
the sum of per-case CPU medians against each row's control.

| Run | Change | Control | CPU change | Lower medians |
|---|---|---|---:|---:|
| fifth | g18 quiet score inputs per parent | g13 | −0.97% | 7/10 |
| fifth | g19 defer partition and sort | g13 | +0.22% | 5/10 |
| fifth | g20 group identities in a vector | g13 | +1.31% | 4/10 |
| fifth | g21 hint likely group before building child | g13 | −1.77% | 7/10 |
| fifth | g22 guard public shelter inputs | g13 | −0.02% | 4/10 |
| sixth | g23 combine relation and capture category | g13 | −0.94% | 9/10 |
| sixth | g24 fused pawn paths on retained descriptors | g13 | −1.18% | 9/10 |
| sixth | g25 pawn terms and retained file geometry | g13 | −1.77% | 10/10 |
| sixth | g26 partition immediately, defer both gap passes | g13 | −0.81% | 6/10 |
| sixth | g28 central influence and bishop geometry | g13 | −2.97% | 10/10 |
| seventh | g27 validated list updates and deltas | g22 | −3.99% | 10/10 |
| seventh | g29 plane-based shelter files | g22 | −0.31% | 6/10 |
| seventh | g30 two rays per slider template | g22 | −0.86% | 9/10 |
| follow | g16 attack masks and known check status | g13 | −0.96% | 9/10 |
| follow | g18 quiet score inputs per parent | g13 | −1.30% | 9/10 |
| follow | g21 early group hint | g13 | −1.19% | 9/10 |
| eighth | g31 four-lane stable rank calculation | g27 | −0.32% | 6/10 |
| eighth | g32 early group hint on guarded code | g27 | −1.06% | 10/10 |
| eighth | g33 pass prefetched group index | g27 | +0.14% | 5/10 |
| eighth | g34 all adjacent king targets | g27 | −1.15% | 10/10 |
| eighth | g35 material totals shared across capture | g27 | −0.62% | 8/10 |
| eighth | g36 packed mobility scores | g27 | −1.47% | 9/10 |

The central term keeps White and Black in halfwords. The 24 square weights
are all even and their halves sum to 204. A lane is bounded by 204 × 225 =
45,900 and cannot carry. The two separate final divisions are preserved.
The bishop calculation reads validated pawn masks. A raw opening pattern
must still be returned by diagnostics even when its contribution is zero.

Retained pawn descriptors can refer to a different board after a cache
collision. Geometry for the piece terms includes every selected descriptor.
Structural penalties check the current pawn on each such square. Progress
keeps descriptor order when filtering current candidates. Its first tied
path, pure pawn fallback and per-term roundings still matter.

### Combining search and evaluation improvements

g37 combines g27 with the pawn progress, pawn terms and central changes from
the sixth trial. p37 was built with fresh training data and the same
profile-directed layout flags. On the full 54-profile pilot with two measured
pairs per case and no warmup, p27 took 52.842897 s and p37 took 49.705393 s.
That is a 5.94% CPU reduction, with 54/54 medians and 107/108 pairs lower.
The comparison verified 216 processes and 2,496 posts. This was an
intermediate experiment without its own gameplay gate.

Two general screens used four rounds without warmups on the ten profiles
listed above. The ninth verified 200 runs and 2,740 posts. The tenth
verified 240 runs and 3,288 posts. Sibling 7 showed zero busy ticks.
Each row uses the control in its own run. The z37 machine target is a
separate experiment specific to this machine. It regressed by 13.51%
against g37 in the same window. The other rows use generic x86-64.

| Run | Change | Control | CPU change | Lower medians |
|---|---|---|---:|---:|
| ninth | g37 combine retained pawn and central terms | g27 | −6.04% | 10/10 |
| ninth | g38 g37 with a shared full evaluation body | g27 | −5.99% | 10/10 |
| ninth | g39 g37 with category and capture lookup | g27 | −7.06% | 10/10 |
| ninth | z37 g37 source compiled for znver3 | g27 | +6.65% | 0/10 |
| tenth | g40 g37 with check reuse, quiet priorities and early hints | g37 | −4.62% | 10/10 |
| tenth | g41 g40 with paired slider templates | g37 | −5.72% | 10/10 |
| tenth | g42 g40 plus g34, g35 and g36 | g37 | −8.45% | 10/10 |
| tenth | g43 g42 with paired slider templates | g37 | −8.91% | 10/10 |
| tenth | g44 g42 with category and capture lookup | g37 | −10.13% | 10/10 |

The quiet priority shortcut keeps the first matching killer, the remembered
endpoint and history. Captures, promotions, special moves and queen contacts
retain the general scoring path. A likely child table index is enough for
the cache hint. The actual probe recomputes the index, including any new
en passant right, and retains both identity checks and replacement order.

The mobility calculation packs three bounded quantities into one word.
The numerator is at most 14,805, the direct category sum at most 81, and
the additional query count at most 27. The original sequence of shifts and
roundings is preserved. The relation lookup uses the opponent's cheapest
tier and capped count, with separate classes for overridden captures.
Independent source reviews in review44-search.md and review44-eval.md found
no discrepancies in the released domain. Hand-injected prices outside
the admitted material range can change a debug overflow panic in capture
allowance. Wrapping release arithmetic agrees for that example.

### Third confirmation (p44)

p44 combines the g44 source with its own standard54 training run (54 launches,
624 verified posts) and the profiled-only layout flags used for p27.
The separate mandatory build from the same core sources passed 223 core,
2 development and 209 adapter tests plus 115 mandatory files, 7,673 cases
and 117 operations. The quiet comparison retained all 432 process lifetimes,
including one excluded warmup per image and profile. The released comparator
and the independent offline replay verified all 4,992 posts.

| Image | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| Archived ordinary 5cf01208 | 67.705788 s | 67.781961 s |
| p44 993abedf | 45.476178 s | 45.549526 s |

CPU time fell by **32.833%** across the 54 profiles. All 162 measured pairs
were faster with p44. Per-case reductions ranged from 25.70% to 37.63%
with a median of 31.97%. Round sums fell by 32.95%, 32.76% and 33.06%.
With control first the reduction was 33.19%, with p44 first it was 32.66%.
The largest within-case span divided by its median was 9.93% for the
control and 8.47% for p44. The guest recorded zero busy ticks on CPU 7.
This is the same local whole-child metric described for p5. The timing
window excluded campaign builds. Hardware counters remain unavailable.

* Ordinary SHA256 993abedfe0b5dfc42cdcc1191b9ef98ba70a0092892e5d78cf999cf307e5949f
* Profile SHA256 7f48cda660a2d75806b9713218962f5157370c269a22536ef7bc17ab32286868
* Diagnostic SHA256 f3a5f7cf9f527f0757ef2080c4384575a1633366238e934d7ed6837e7a627f5e

See confirm44/case-pairs.csv and confirm44/pair-check.json alongside
confirm44/runs.jsonl, gen44, p44 and mandatory/core44-01. The training script
finished before the mandatory report and reached its waiting deadline. The
paired run started separately after that report passed. No training or timed
observations were dropped or re-run.

#### Focused gameplay for p44

Independent reconciliation passed all 33 native lifetimes on the same
ordinary image. All seed controls and seed persistence passed. The eight
interruption fixtures covered 24 searches and 52 posts. The 12 games
covered 632 searches and 5,801 posts. The four-segment continuous process
covered eight searches and 90 posts. The checker consumed the raw streams
with no retry. All 25 normal exits and eight expected invalid-command exits
were observed. The gameplay run measures behavior only. The raw evidence is
in gameplay/p44-01, including independent-reconciliation.json and
combine/report.json. The larger qualification remains external.

### Follow-up screens after p44

Four measured rounds on the same ten cases, with alternating engine order
and no warmup. The eleventh used 200 process lifetimes and 2,740 posts.
The twelfth and thirteenth each used 240 lifetimes and 3,288 posts. All
live and offline comparisons passed, with zero busy ticks on CPU 7. These
are generic builds. The change column compares the sum of CPU medians with
the named control from the same window.

| Run | Trial | Control | CPU change | Lower medians |
|---|---|---|---:|---:|
| eleventh | g45 share check destinations per parent | g42 | −0.63% | 7/10 |
| eleventh | g46 try a proved highest move first at depth one | g42 | −1.31% | 8/10 |
| eleventh | g44 combined category and capture lookup | g42 | −1.91% | 10/10 |
| eleventh | g47 g44 plus paired slider templates | g42 | −1.89% | 8/10 |
| twelfth | g48 enumerate Influence sources by placement bits | g44 | −1.10% | 9/10 |
| twelfth | g49 transpose bit planes in pairs with SSE2 | g44 | −0.97% | 10/10 |
| twelfth | g50 combine g48 and g49 | g44 | −1.87% | 10/10 |
| twelfth | g51 prefetch next sibling group | g44 | −1.06% | 9/10 |
| twelfth | g52 constant reduction for default table size | g44 | −0.37% | 10/10 |
| thirteenth | g53 vector sorting network for 16–32 high moves | g44 | −0.74% | 7/10 |
| thirteenth | g54 reduce category tables to packed columns | g44 | +1.04% | 1/10 |
| thirteenth | g55 precompute Q prices and sort short lists in place | g44 | −2.04% | 10/10 |
| thirteenth | g56 store ordered pawn subsets in the 8 KiB cache | g44 | −0.90% | 10/10 |
| thirteenth | g57 emit those subsets directly on misses | g44 | −0.82% | 10/10 |

For g45 the reverse masks still project possible discoveries and already
attacked opposing kings. For g46 the candidate inventory must include all
captures and quiet queen contacts. The top key must be unique above the
quiet bound, with two legal witnesses, no extension, no special pawn
ambiguity and no hint. Continuing after the first move rebuilds the entire
list including that move, which can change the order of tied priorities.
See checkmap/notes.md and head/notes.md for independent controls.

g50 builds the same influence bytes by commutative wrapping addition. The
two directional pawn masks give exact sum and carry at bits six and seven.
The SSE2 emitter compares its output against the scalar path during tests.
g51 and g52 leave every logical group index, probe and replacement unchanged.

The small-list Q sort inserts preferred moves ahead of equal keys to account
for the initial reversal. The gap-six pass cannot move any of six or fewer
items. The cache trial stores all retained squares, plus bit sets indexed
by chronological slot for weaknesses and candidates. The current mailbox
still controls whether a retained penalty or path applies. The tests include
4,096 synthetic structures with stale and duplicate descriptors, and 16,384
map and candidate-order comparisons in the progress tests.

### Machine feature trial on the g44 source

The same generic build settings and source were used except for the flags
in this table. Against g44 at 10.068582 CPU seconds, all trials completed
the same four rounds on ten cases. All 240 process outputs and 3,288 posts
passed both checks. The guest recorded no busy ticks on CPU 7.

| Trial | Change to compiler options | CPU change | Lower medians |
|---|---|---:|---:|
| pop44 | +popcnt,+lzcnt | +0.39% | 3/10 |
| bmi44 | +popcnt,+lzcnt,+bmi1,+bmi2 | −0.56% | 9/10 |
| v244 | target-cpu=x86-64-v2 | −0.62% | 10/10 |
| v344 | target-cpu=x86-64-v3 | −1.65% | 9/10 |
| novec44 | no-vectorize-loops and no-vectorize-slp | +0.64% | 2/10 |

An attempted tuning-only LLVM switch for znver3 was unsupported by this
toolchain. It produced no binary or observations. The v3 option raises the
minimum instruction set. Results on this host alone do not establish its
suitability for other systems.

The g52 constant-divisor branch covered the 64 MiB default. The archived
profile commands explicitly select 16 MiB in 51 of the 54 cases and 64 MiB
in three. Most profiles retained variable division. The small aggregate
difference cannot be credited to that branch without further evidence.

### Process resources

After the replay checker, run `python3 resources.py confirm44` on Vic to
read the hashed wait4 records grouped by table size. Use the matching output
path if following the reproduction example. All 432 launches in confirm44
had a post-exec observation of one task on CPU 6. With a 16 MiB table, the
maximum recorded resident size was 19,712 KiB for the control and 19,848 KiB
for p44 (204 launches each). With a 64 MiB table the maxima were 68,820 and
68,932 KiB (12 each). No major faults were recorded. These maxima include
warmups and shared pages. They cannot establish peak private memory,
absence of swapping or task counts throughout each process lifetime.

### Further integrated comparisons

Each screen used four measured rounds, alternating order over the same ten
cases. The sixteenth ran first to measure the integrated paths. The other
screens examined their components and alternatives. All 1,040 processes
and 14,248 posts passed live and offline verification. CPU 7 had zero
busy ticks. The percentages below use the named control in the same run.


| Run | Trial | Control | CPU change | Lower medians |
|---|---|---|---:|---:|
| sixteenth | g69 combine g50, g51, g52, g55 and g56 | g44 | −5.36% | 10/10 |
| sixteenth | g70 g69 with vector ordering | g44 | −6.59% | 10/10 |
| sixteenth | g71 g69 with early move and check map | g44 | −6.79% | 10/10 |
| sixteenth | g72 g71 with vector ordering | g44 | −8.17% | 10/10 |
| sixteenth | g73 g71 with exact reciprocal indexing | g44 | −7.21% | 10/10 |
| sixteenth | g75 g71 with normal remainder | g44 | −7.47% | 10/10 |
| fourteenth | g58 cache material score for static evaluation | g44 | −0.71% | 9/10 |
| fourteenth | g59 also cache both hypothetical endpoints | g44 | −1.98% | 10/10 |
| fourteenth | g60 g59 with 1,024 slots | g44 | −2.08% | 10/10 |
| fourteenth | g61 depth-one shortcut | g44 | −0.87% | 9/10 |
| fourteenth | g62 parent check map | g44 | −1.24% | 10/10 |
| fourteenth | g63 combine g61 and g62 | g44 | −2.22% | 10/10 |
| fourteenth | g64 hint next sibling and default table reduction | g44 | −1.09% | 10/10 |
| fifteenth | g65 g50 with g64 | g50 | −1.11% | 10/10 |
| fifteenth | g66 g65 with g63 | g50 | −3.66% | 10/10 |
| fifteenth | g67 seed first king, knight and single queen | g50 | −0.21% | 6/10 |
| fifteenth | g68 seed king and up to two knights | g50 | −0.74% | 8/10 |
| seventeenth | g74 two screen ranks per SSE2 load | g44 | −0.39% | 9/10 |
| seventeenth | g55 Q prices and short-list ordering | g44 | −1.93% | 10/10 |
| seventeenth | g76 g55 with self-check shortcut | g44 | −1.81% | 10/10 |
| seventeenth | g61 depth-one shortcut | g44 | −0.95% | 9/10 |
| seventeenth | g77 g61 with pawn filtering and second witness | g44 | −1.37% | 9/10 |

A retained material score uses the ten nonking counts under a fixed root.
Each side has a king and at most 15 other pieces, so all ten counts fit
in 40 bits. The position can be unrelated and still have exactly the same
material expression. A hit compares the whole count key. A new root clears
the table, including when only parameters change. Capture allowance still
uses the independently corrected and clipped before and after scores.
The 256-slot form uses 2 KiB. g60 uses 8 KiB. The public supplied-context
path remains independent of this reuse.

### Differential search and edge cases

The original snapshot g0 matches all 52 Git blobs at the starting revision.
The [standalone comparison](differential/README.md) tested g0 and combo79
on 1,024 generated cases with seed 12292026. The two 15,505,221-byte traces
were identical. Each included 4,070 calls, 2,235 completions, 1,809 node
limits and 26 terminal returns. The transcript SHA256 is
0067ad39255bac3f6d1cb8c07be799962dbbd60d07dd63fa4ee7a0b65f5bdfac.
The raw receipts are in differential/cmp79-01.

The 64-byte pawn groups now reserve a private slot marker of 255. No
successfully classified pawn can advance onto the board from that index.
A prior experimental version used the public empty value 64. A malformed
Black order could still carry it through a release-mode builder. The new
test preserves the original behavior on that extra input. The combo79
source passed 239 debug and 240 release tests. The separate alt79 check
forced the portable paths on this x86-64 host. All 235 applicable tests
passed. It also covered a correction to inherited x86-only test gates.
A native run on another architecture has yet to be performed.

### Eighteenth screen and expanded software checks

The four-round generic comparison verified 280 launches and 3,836 posts.
All ten profile medians were lower for every candidate versus g44
(10.054854 CPU seconds). CPU 7 recorded zero busy ticks.

| Trial | Changes | Sum of CPU medians (s) | Change |
|---|---|---:|---:|
| g72 | Repeat of the sixteenth screen leader | 9.251486 | −7.99% |
| g78 | g72 with normal remainder and the private slot fix | 9.293516 | −7.57% |
| g79 | g78 plus 256 material slots | 8.986401 | −10.63% |
| g80 | g79 with 1,024 slots | 8.978352 | −10.71% |
| g81 | g79 plus g68, g74 and g77 | 8.914407 | −11.34% |
| g82 | g79 with scalar priority passes | 9.075160 | −9.74% |

In g81 a quiet single pawn step can serve as the second legal witness
when only one candidate was generated. The earlier special-move exclusions
and the usual absolute pin test still apply. Vacant targets cannot be
recaptures of an occupied previous destination. The additional witness
cannot beat the strict quiet ceiling. The paired screen-rank read stays
within the 64-byte mailbox and never relies on derived planes. The first
king and first two knights seed separate sum and carry planes. Additional
sources use the general wrapping adder, including promoted knights.

The same core passed 241 debug and 242 release library tests, two
development tests, 209 diagnostic adapter tests and all 115 mandatory
files (7,673 cases, 117 operations). The forced fallback path passed 237
applicable tests. The independent diagnostic executable SHA256 was
83073e7e56a1abd288937e5c52af08ab09878d6b34c87d13684d002d7d9a1967.
See mandatory/combo81-01 and alt81.

The larger development comparison used seed 36908057 with 4,096 positions.
The g0, combo79 and combo81 trees each produced the same 62,108,070 bytes
of trace output covering 16,260 calls (8,715 returned results, 7,421 node
limits and 124 terminal returns). The transcript SHA256 was
b1a5c1c64e47bcfdc17b785921ebdfc946bd27eeb66aef8e7f2d9663bae2fcfa.
See differential/cmp81-01. The three builds used the separate development
probe described above.

### Selecting a generic image after the eighteenth screen

Three further builds each used a fresh instrumented training run of
54 native processes and 624 verified posts, then the same profiled-only
layout settings. The p81v build separately targeted x86-64-v3 for both
training and use. Sources matched p81. The four images alternated across
all 54 profiles, with three measured rounds and no warmups. All 648
processes and 7,488 posts passed replay, including the offline check.
The guest recorded zero busy ticks on CPU 7. See pilot81 and gen79,
gen81 and gen81v.

| Image | Target | Sum of CPU medians | Sum of wall medians | CPU change from p44 |
|---|---|---:|---:|---:|
| p44 | x86-64 | 45.576303 s | 45.650217 s | — |
| p79 | x86-64 | 40.107069 s | 40.179171 s | −12.000% |
| p81 | x86-64 | 39.590597 s | 39.662511 s | −13.133% |
| p81v | x86-64-v3 | 39.070682 s | 39.144291 s | −14.274% |

Every new image lowered all 54 case medians against p44. The extra 1.31%
reduction for p81v compared with p81 comes with a higher minimum ISA.
The generic p81 was selected for the comparison with the original image
and for behavioral checks. The three new image SHA256 values are

* p79 a5521e6f70572a585a3602fa74ca2a3f2fbb15463666638f7edcb2de4fbc6145
* p81 3df1ce56826772c5d11008517cb2fe684504f193843beb452352d36e77ce4922
* p81v bb72d30d1832dd7ea0ec0eb9f1dcb371b3ec93a0f6e78415191e308b5eb9bee6

### Fourth confirmation (p81)

This comparison used the original archive and p81 on vCPU 6 with one
excluded warmup and three measured rounds per image and profile. The
images alternated within each case. All 432 processes and 4,992 semantic
posts passed, including offline verification. There were no concurrent
campaign builds during timing and zero guest busy ticks on CPU 7.

| Image | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| Archived ordinary 5cf01208 | 67.950934 s | 68.028542 s |
| p81 3df1ce56 | 39.623911 s | 39.698721 s |

The sum of CPU medians fell by **41.687%**. All 162 measured pairs were
lower. Across 54 case medians the reductions ranged from 29.41% to 46.47%
with a median of 42.28%. Paired round sums fell by 41.64%, 41.85% and
41.63%. With control first the reduction was 41.74%, with p81 first it
was 41.67%. The maximum within-case span divided by its median was 9.63%
for the control and 10.27% for p81. The training set overlaps this measure.
This estimates local CPU per fixed search workload. Hardware counters
remain unavailable.

All 432 post-exec observations found one native task with CPU 6 affinity.
For control and p81 respectively, maximum RSS was 19,716 and 19,916 KiB
with a 16 MiB table, 68,788 and 69,040 KiB with a 64 MiB table. The wait4
records had zero major faults. Warmups and shared pages count in the
maxima. See resources81.json, confirm81/case-pairs.csv and
confirm81/pair-check.json. The p81 merged training profile SHA256 is
06218ca93820af32734010976dd75f0f611ff3b4bf9ad3f37913fed46c03ec95.

#### Focused gameplay for p81

The same ordinary image passed all 12 games (632 searches and 5,801 posts),
the four continuous segments (eight searches and 90 posts), all eight
interruption fixtures (24 searches and 52 posts), the seed controls and
seed persistence. The independent checker consumed 791,104 bytes of raw
streams. It verified 33 native lifetimes, including eight expected
invalid-command exits and 25 successes, with no retries. See
gameplay/p81-01/independent-reconciliation.json. The focused comparison
passed. Full game qualification remains external.

### Independent game CPU pilot on p81

To check transfer beyond standard54, the archived control and p81 also
played all 12 independent games once each, in alternating order. These
games were outside the profile training workload. The pilot used fresh
processes per game with state retained across searches and changes of
settings inside the game. No warmups were used. CPU and wall figures
cover the native child's lifetime. See [gamecost](gamecost/README.md)
for measurement boundaries and reproduction.

| Game | Control CPU s | p81 CPU s | Change |
|---|---:|---:|---:|
| main-0000 | 61.062022 | 37.396192 | −38.76% |
| main-0048 | 72.502672 | 40.241959 | −44.50% |
| main-0072 | 40.709601 | 24.038930 | −40.95% |
| main-0168 | 9.126200 | 5.329102 | −41.61% |
| opening-000 | 42.592590 | 24.399688 | −42.71% |
| opening-024 | 60.638390 | 34.492247 | −43.12% |
| opening-048 | 55.691590 | 30.919326 | −44.48% |
| opening-072 | 40.545181 | 22.602744 | −44.25% |
| switching-000 | 121.327316 | 70.441182 | −41.94% |
| switching-024 | 76.687288 | 47.829153 | −37.63% |
| switching-048 | 47.989762 | 26.711008 | −44.34% |
| switching-096 | 49.310030 | 27.641145 | −43.94% |
| **Sum** | **678.182642** | **392.042676** | **−42.19%** |

Summed wall time fell from 678.986787 s to 392.813197 s. The 24 native
lifetimes covered 1,264 searches and 11,602 posts. The released live
comparator and offline verification passed. All stdin, stdout and stderr
streams matched the archived game exchanges byte for byte. CPU 7 had
zero busy ticks. The external per-search readings include 209 intervals
with zero tick deltas. Those are unresolved. Only wait4 over the whole
child was used for the table. A single pair per game gives no estimate
of variation across repetitions.

See gamecost/pilot81 with the original local driver and its saved manifest
8e0e2387290262511037995e25bc0985bd56abfa88fc04d432972b43ffa7337a.
The SHA256 of runs.jsonl is
01aa5cdb6e62db9c021568db5bc90b51c58f585335b091447d5cbaa3b3f21d2a.
The standalone Vic reproduction tools add extra pin and environment
checks. Run them on fresh outputs. The pilot retains its own verifier.

### Generic screens after p81

The same ten profiles alternated with four measured rounds per image and
no warmups. Each row compares the sum of case CPU medians with unprofiled
g81 in the same run. All four runs passed both the live and offline checks.
There were zero busy ticks on the sibling across 880 native processes
and 12,056 semantic posts.

| Run | Change | CPU change | Lower cases |
|---|---|---:|---:|
| nineteenth | g89 filter provably skipped quiet moves before ordering | −0.66% | 7/10 |
| nineteenth | g90 narrow the extension check | −0.55% | 6/10 |
| nineteenth | g91 use mover and destination masks before filtering | −1.20% | 10/10 |
| twentieth | g83 resolve strong pressure marks on visible hits | −0.28% | 8/10 |
| twentieth | g84 g83 and precomputed phase-scaled mobility | −0.64% | 10/10 |
| twentieth | g85 generate evasions from checker and block targets | −2.41% | 9/10 |
| twentieth | g86 g85 and packed unchecked pawn steps | −3.41% | 10/10 |
| twentyfirst | g87 restrict late Q generation to recaptures | −0.36% | 8/10 |
| twentyfirst | g88 g87 and project the quiet-check repetition test | −0.44% | 9/10 |
| twentyfirst | g92 SSE2 prefix sums for piece-list offsets | +0.53% | 3/10 |
| twentyfirst | g93 find kings in attack planes | −0.18% | 5/10 |
| twentyfirst | g94 read the last live entry per side using SSE2 | −0.58% | 9/10 |
| twentysecond | g95 save Activity destinations for contact selection | +0.59% | 1/10 |
| twentysecond | g96 reuse destinations in full slider templates too | −1.58% | 10/10 |
| twentysecond | g97 g96 with unconditional mask stores for both sides | −1.96% | 10/10 |
| twentysecond | g98 compute templates locally with the current king generator | −2.08% | 10/10 |
| twentysecond | g89 repeated control for g99 | −0.71% | 7/10 |
| twentysecond | g99 retain a proved first move before filtering | −0.73% | 7/10 |

At remaining depth one, ordinary nonchecking quiet moves without an
extension have one common frontier estimate. Where the estimate and
initial best are both at or below alpha and alpha is strictly below beta,
combining the skipped scores cannot change a child window or raise alpha.
The filter keeps the original sole-move and recapture facts. Preferred
ties among survivors require the original inventory for gap-six ordering.
Equal windows retain the first-main rule. A separate remembered-first
test with an initial quiet skip and checking continuations passed in g99.

The checked generator preserves the en passant prefix and king suffix,
and projects each response to the checker or a blocking square. It
restores chronological source order before ranking. The paired movement
templates apply to unchecked lists without pins. Each axis is contiguous
after reinserting its origin and excluding friendly blockers and kings.
A speculative eight-slot write uses only the length of its legal prefix.
The g95–97 options retain 32 KiB more per search for target masks. g98
avoids that state and was the fastest of those four trials.

### Combining move generation, ordering and evaluation

These five generic runs used four measured repetitions over the ten-profile
subset with no warmups. The denominator in the first four was g81. In
the last run it was g114. All 1,120 native processes and 15,344 posts
passed live and offline replay. The sibling had zero recorded busy ticks.

| Run | Change | CPU change | Lower cases |
|---|---|---:|---:|
| twentythird | g86 repeat checked replies and pawn groups | −3.35% | 10/10 |
| twentythird | g114 g86 with g91 quiet filter | −5.04% | 10/10 |
| twentythird | g118 g114 with g98 slider templates | −7.22% | 10/10 |
| twentythird | g119 g118 with g84 pressure and mobility | −7.74% | 10/10 |
| twentythird | g120 g119 with g88 Q and g94 kings | −8.18% | 10/10 |
| twentythird | g121 g119 with 33 KiB mobility curves | −7.65% | 10/10 |
| twentyfourth | g100 speculate both open slots during partition | −0.37% | 9/10 |
| twentyfourth | g101 one conditional index during partition | −0.31% | 9/10 |
| twentyfourth | g102 SSE2 gap-six pass and full tie correction | −0.71% | 8/10 |
| twentyfourth | g103 second insertion pass on saturated entries | −0.18% | 4/10 |
| twentyfifth | g104 propagate only nonempty Influence carry masks | +0.59% | 0/10 |
| twentyfifth | g105 g104 with a queen-indexed weakening mask | +0.20% | 5/10 |
| twentyfifth | g106 depth-two head with learning snapshot | +0.45% | 2/10 |
| twentyfifth | g107 snapshot only the moving side's history | +0.43% | 2/10 |
| twentyfifth | g108 also try extended heads at depth one | +0.15% | 6/10 |
| twentyfifth | g109 force a call to order_inventory | +0.36% | 2/10 |
| twentysixth | g110 carry material digits in one packed word | −0.41% | 7/10 |
| twentysixth | g111 weight digit pairs with two tables | −0.40% | 8/10 |
| twentysixth | g112 share phase across full and fast evaluation components | −2.09% | 10/10 |
| twentysixth | g113 also retain clipped material for phase in cache | −2.06% | 10/10 |
| twentyseventh | g115 g114 with g84 pressure and mobility | −0.09% | 7/10 |
| twentyseventh | g116 g115 with g88 Q and g94 kings | −0.78% | 9/10 |
| twentyseventh | g117 g114 with sparse frontier generation | +0.86% | 0/10 |

g102 sorts six interleaved columns of clipped keys, retaining both the
original index and the index after the gap pass. The final full-width
insertion handles ties above the clipping threshold by computing the true
column rank from the original priorities. The tests cover inactive prefix
lanes, overlap with low priorities and deliberately inverted saturated ties.

g112 passes the same phase value to Activity, shelter, king-square blending
and the finishing stage within one position. g113's additional cache field
showed no clear gain. As in prior runs, small changes are sensitive to
compiler layout and the other changes present in each image.

The development probe used seed 19531229 on 4,096 generated positions.
The original g0 and the g118, g119, g120 and g121 sources produced five
byte-identical 63,491,868-byte transcripts. They cover 16,296 calls
(8,814 completed, 7,394 work-limited, 88 terminal). See
differential/cmp118-01. The transcript SHA256 is
cd777092efea59f1002fee092085d1962d8584bb1a156d1d912c2b8797ef7eb2.

### Compiler layout control

All images used the same g81 source hash list and gen81 merged profile.
Only the profile-use options changed. The same81b build repeated the
unchanged flags in a separate directory. The emitted text section hash
differed from p81, although the compared named Rook2 function sizes
matched. Use the recorded images for literal repetition.

The layout81 screen alternated images for five measured rounds over ten
profiles, without warmup. All 250 native runs and 3,425 posts passed.
CPU 7 recorded zero busy ticks. See compiler81b.log and layout81.

| Profile-use change | CPU change from p81 | Lower cases |
|---|---:|---:|
| Unchanged flags in same81b | +0.14% | 6/10 |
| -x86-experimental-pref-innermost-loop-alignment=5 | +0.29% | 2/10 |
| -hot-callsite-threshold=600 | +0.03% | 7/10 |
| -tail-dup-placement=false | +0.76% | 0/10 |

The first duplicate build attempt used a relative profile path and
stopped before compilation. The recorded builds used an absolute path,
like the earlier training runs. No new compiler option was selected.

### Integrated phase sharing and order changes

Each of the next two unprofiled comparisons used four measured rounds on
the same ten profiles with no warmups. All 560 processes and 7,672 posts
passed both replay checks. CPU 7 recorded zero busy ticks. The first
control was g81 at 8.928926 s. The second was g119 at 8.251017 s. All
times are sums of case medians for whole-process CPU on Vic.

| Run | Variant and changes | CPU change | Lower cases |
|---|---|---:|---:|
| twentyeighth | g120 integrated control | −8.25% | 10/10 |
| twentyeighth | g122 g120 with g100 partition and g102 ordering | −8.42% | 10/10 |
| twentyeighth | g125 g122 with g112 phase sharing | −10.14% | 10/10 |
| twentyeighth | g128 g120 with g112 phase sharing | −10.08% | 10/10 |
| twentyeighth | g130 g125 with g110 material arithmetic | −10.17% | 10/10 |
| twentyeighth | g131 g125 with 33 KiB mobility curves | −10.51% | 10/10 |
| twentyninth | g123 g119 with g100 partition and g102 ordering | −0.78% | 9/10 |
| twentyninth | g124 g118 with g100 partition and g102 ordering | +0.28% | 4/10 |
| twentyninth | g126 g123 with g112 phase sharing | −2.94% | 10/10 |
| twentyninth | g127 g124 with g112 phase sharing | −2.20% | 10/10 |
| twentyninth | g129 g119 with g112 phase sharing | −1.89% | 10/10 |
| twentyninth | g125 repeat against g119 | −3.20% | 10/10 |

In differential/cmp125-01 the original g0 and the g125, g128, g127 and
g131 sources produced five identical 65,059,716-byte transcripts with
SHA256 2c3283b7b74478c3a39e0237dbdcee2641d44251cb577614b4aa040d51acf484.
The probe used seed 10000291 on 4,096 positions, with 8,913 completed,
7,255 work-limited and 108 terminal calls. An added unit test verifies
that an inconsistent piece-list tail precludes the sentinel-based king
lookup. Untrusted positions retain the count-based path.

### Selecting a generic build after phase sharing

Each of the four new builds had its own complete training run with
54 processes and 624 verified posts. The pilot125 run alternated all
five generic images for three measured rounds over the standard 54,
with no warmups. All 810 processes and 9,360 posts passed the live and
offline checks. The guest reported zero busy ticks on CPU 7. Every new
build lowered the CPU median for every profile compared with p81.

| Build | Priority changes | Scale table | Sum of CPU medians | Sum of wall medians | CPU change from p81 |
|---|---|---:|---:|---:|---:|
| p81 | Earlier control | — | 39.595437 s | 39.669836 s | — |
| p128 | Earlier ordering | 129 KiB | 36.473793 s | 36.545482 s | −7.884% |
| p125 | Partition and gap-six | 129 KiB | 36.081619 s | 36.153299 s | −8.874% |
| p148 | Earlier ordering | 32.25 KiB | 36.453838 s | 36.526327 s | −7.934% |
| p131 | Partition and gap-six | 32.25 KiB | 36.048180 s | 36.121927 s | −8.959% |

The paired comparisons on each table size favored the priority changes by
1.08% and 1.11%. Combining both comparisons gave a 1.09% reduction.
Round effects ranged from 1.03% to 1.17% lower. Omitting any one profile
gave 1.02% to 1.16% lower. For the smaller table the pooled effect was
just 0.074% lower. Its memory saving of 96.75 KiB is clear. Its speed
effect is too small to separate reliably from layout and run variation.
These are descriptive checks on a fixed corpus. Reproduce the contrasts
after verifying pilot125 with

```sh
python3 factorial.py pilot125 p128 p125 p148 p131
```

The selected p131 uses the smaller table. It caps the raw index at 255
because the scaled result is already saturated at 238 even for the
smallest scale. It passed 259 debug and 260 release library tests, plus
253 in a development build forcing the non-x86 implementation paths on
the same machine. The focused mobility test checks all 257 phase inputs
and 1,024 raw indices. Both compact variants passed the same 7,673
mandatory cases. The second differential probe, cmp148-01, used seed
10000292 and 4,096 additional positions. The original g0 and the two
compact sources matched across all 16,272 calls (8,901 completed, 7,259
work-limited, 112 terminal). Each transcript was 63,579,031 bytes with
SHA256 c76bbca9cc0a98a541d8bec9a84435ac8f4e93d619c24edfb474e17efa735f9b.

| Build | SHA256 |
|---|---|
| p128 | e585dc75c2cc8dbf2d6177f67cedbce5bbefafd036ffdb4d494d19fb8ae7ac65 |
| p125 | 6da69fb912c17a4c17f66a27af533d1bdbac3966886e8988253aa8268e16c096 |
| p148 | 2b31405b8a90b82f41ffa82671d89c84f261d5125c73ac6bd84f5c841ed6ecd6 |
| p131 | 731fc2d550988da2868d9fe2647a988384a80664e6d4a5b6068606e9ffa9857b |

### Fifth confirmation (p131)

The confirm131 comparison used the original archived 5cf01208 and the
same p131 executable measured in pilot125. It alternated order over all
54 standard profiles with one excluded warmup and three measured rounds
per image. The ordinary process used CPU 6. Guest CPU 7 recorded no busy
ticks. All 432 native processes and 4,992 posts passed live and offline
checks. Whole-child CPU includes the short pre-exec prefix. Wall time
covers prefork to reap.

| Image | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| Archive | 67.668735 s | 67.746159 s |
| p131 | 36.128826 s | 36.210207 s |

CPU fell by 46.609% over the sum, with reductions of 33.861% to 50.654%
across profiles and a median reduction of 47.337%. All 162 measured pairs
were lower. The three round reductions were 46.600%, 46.597% and 46.647%.
Pairs led by the archive were 46.638% lower and pairs led by p131 were
46.592% lower. The largest within-profile spans divided by the median
were 4.24% on the archive and 1.76% on p131. This comparison describes
the measured guest, corpus and images.

Including warmups, median per-process peak RSS with the 16 MiB table rose
from 19,546 to 19,836 KiB, with 204 processes per image. With the 64 MiB
table it rose from 68,676 to 68,954 KiB over 12 processes per image.
There were no major faults. RSS counts shared pages. See resources131.json.

The same source built the independent diagnostic
bdc1b54895ab743e9a2aaa52785d86fa98be03d740b4628ff3feba49dd132170.
It passed 115 mandatory files, 7,673 cases and 117 operations. The unit
stages passed 259 core tests, two development tests and 209 adapter tests.
See mandatory/narrow131-01.

#### Focused gameplay for p131

The same ordinary image ran the entire local pre-gate. All 12 independent
games (four each from Main, Openings and Switching) passed with 632
searches and 5,801 posts. The four-segment continuity check passed eight
searches and 90 posts. The eight interruption fixtures passed 24 searches
and 52 posts. The seed-command and persistence checks passed, including
the eight expected fatal exits. Independent reconciliation accounted for
33 native lifetimes, every post-exec observation and 791,104 raw bytes.
There were no retries. Other builds used the helper cores during this
behavioral run. The full external game gate remains open.

The experiment worktree advanced from p81 to p131 after the source,
training, image, profile, replay and gameplay checks. The archive at
bundles/p131.tar.gz is 13,420,666 bytes with SHA256
67bb8280f2b145c9cec128113b56b5e170601c6016dc417ecc1d3eebc78facbe.
The per-file checksums and compressed archive digest passed locally. The
release outputs and their manifests are unchanged.

### Callgrind observations for p131

Profile 08 showed the smallest CPU reduction in confirm131. Profile 01
gave a longer, contrasting search. The two exact images each produced
the same complete archived output in both runs, including posts and move.
The control ran first on 08 and last on 01. These are one instrumented
lifetime per image and profile, separate from all native timings. No
hardware counter readings were available.

Callgrind 3.24.0 simulated 32 KiB eight-way L1 instruction and data caches
and an 8 MiB 16-way last-level cache, all with 64-byte lines. These are
explicit model settings. The results include Valgrind's start and exit
paths. They describe a model of this run and cannot supply measured
retired instructions, mispredictions or cache behavior for the physical CPU.

| Profile | Model counter | Archive | p131 | Change |
|---|---|---:|---:|---:|
| 08 | Instructions | 3,865,482,224 | 2,636,371,320 | −31.80% |
| 08 | I1 misses | 96,071,023 | 75,536,483 | −21.37% |
| 08 | D1 read and write misses | 2,111,744 | 3,098,371 | +46.72% |
| 08 | Conditional and indirect branch misses | 40,881,553 | 18,549,326 | −54.63% |
| 01 | Instructions | 9,523,669,837 | 5,002,597,757 | −47.47% |
| 01 | I1 misses | 204,935,167 | 142,638,425 | −30.40% |
| 01 | D1 read and write misses | 8,540,437 | 15,201,725 | +78.00% |
| 01 | Conditional and indirect branch misses | 166,112,070 | 47,074,291 | −71.66% |

In each of the four outputs Callgrind's summary instruction count exceeded
the final totals field by two. All other counter fields agreed. Summing
exclusive costs by function and separately by file reproduced every final
total, so this table uses the totals field. The same constant discrepancy
cancels in the paired instruction differences. Its source remains unresolved.

With source attribution including inlined code, pawn_progress.rs accounted
for 12.6% of p131 instructions on profile 08 and shelter.rs for 6.1%.
On 01 the largest contributors included activity/coherent.rs (9.4%),
attacks.rs (8.9%) and influence/coherent.rs (7.6%). Relocation delta
lookups accounted for about 11% of modeled D1 read misses on each.
Attribution uses emitted line records and is approximate. No algorithm
depends on which input is being measured.

To reproduce on Vic, work in the fresh copy with the archive and exact
chosen image, released wire receipts and pinned local Valgrind installation.
The report verifies all recorded unit hashes, every emitted exclusive event
sum and the completeness of the case and image grid. The example uses the
local candidate path p131/bin.

```sh
taskset -c 0-5,8-13 python3 -I -B model-cost.py model131-01 base p131/bin 8 1
taskset -c 0-5,8-13 python3 -I -B model-report.py model131-01 >model131-01.report
```

### Move generation, transitions and scoring after p131

Five screens used four measured rounds and no warmups on the same ten
profiles. All 1,360 native runs and 18,632 posts passed live and offline
verification. CPU 7 accrued zero busy ticks in each run. The first four
runs used g125 as their generic reference because the prototypes started
from that source. The last used g131. Neither reference used PGO.

| Run | Change | CPU change | Lower cases |
|---|---|---:|---:|
| thirtieth | g132 prepare both sides' Activity keys with SSE2 | −0.58% | 8/10 |
| thirtieth | g133 g132 with two packed score tables | −0.85% | 9/10 |
| thirtieth | g134 g132 with direct targets in pairs | +0.05% | 6/10 |
| thirtieth | g135 defer copying and check classification on early returns | −0.41% | 9/10 |
| thirtieth | g136 g135 with delayed ordinary child creation | +0.10% | 4/10 |
| thirtyfirst | g138 packed knight and king template emission | −1.04% | 10/10 |
| thirtyfirst | g139 scan for pins from aligned sliders | +0.01% | 4/10 |
| thirtyfirst | g140 g138 including pinned nodes and stable filtering | −1.51% | 10/10 |
| thirtyfirst | g149 file and diagonal occupancy by multiplication | +0.92% | 2/10 |
| thirtyfirst | g150 multiply only for diagonals and ranks | +1.12% | 1/10 |
| thirtyfirst | g154 g149 with the same method for check tests and contacts | +1.72% | 0/10 |
| thirtyfirst | g155 paired subtraction for check tests and contacts | +0.24% | 6/10 |
| thirtysecond | g141 move a piece-list entry with a full SSE2 store | −0.25% | 5/10 |
| thirtysecond | g142 g141 plus vector suffix marking on capture | −0.40% | 4/10 |
| thirtysecond | g143 use a 512-byte tag transition table | −0.35% | 4/10 |
| thirtysecond | g144 lookup complete four-plane deltas | +0.46% | 3/10 |
| thirtysecond | g145 bind signed piece-square adjustments at the root | −1.76% | 10/10 |
| thirtysecond | g146 split ordinary transitions alone | +0.24% | 2/10 |
| thirtysecond | g147 g145 with a separate transition function | −1.80% | 9/10 |
| thirtythird | v125 same source built for x86-64-v3 | −2.45% | 10/10 |
| thirtythird | v151 extract and deposit line bits with BMI2 | −0.78% | 8/10 |
| thirtythird | v152 BMI2 interior occupancy with 128 KiB of answers | −1.80% | 10/10 |
| thirtythird | v153 v152 also for check tests and contacts | −1.89% | 9/10 |
| thirtyfourth | g156 byte table for castling rights removal | −0.96% | 10/10 |
| thirtyfourth | g157 skip main extension flag updates outside ordering | −0.04% | 5/10 |
| thirtyfourth | g158 prefilter extension destinations | +0.32% | 3/10 |
| thirtyfourth | g159 combine g157 and g158 | −0.14% | 7/10 |
| thirtyfourth | g160 skip nonsparse pawn test and cap recapture scan | +0.33% | 1/10 |
| thirtyfourth | g161 combine all four | −0.54% | 10/10 |

All three explicit BMI2 versions used more CPU than v125. Their apparent
gain against g125 came with the separate compiler target. The generic
g145 and g147 reductions were much larger than the isolated g146 split
control. The signed adjustment table is private to an owned search.
Public child construction continues to use the supplied root.

The g140 packed paths use the original legal generation order and remove
unsafe moves with a stable compaction pass. Four specials, 15 nonking
pieces with at most 27 outputs each, and the final eight lanes need at
most 417 of 512 slots. Tests include all on-board knight and king target
subsets with the last eight lanes at capacity. The g133 key preparation
compares all victim tags and profile byte pairs to the scalar category
calculation. Early return changes retain the original order of work
charges, history, killer clearing and mutable table probing.

### Pawn, shelter and placement experiments

These screens used four rounds and no warmups per image. All 1,320
native launches and 18,084 posts passed live and offline replay. The
sibling accrued no busy ticks in any of these comparisons. The ten-profile
screen omits profile 08, where the model suggested the most work in
pawn progress. Results on the fixed ten alone cannot establish a gain
across late-game inputs.

| Run | Change | Control | CPU change | Lower cases |
|---|---|---|---:|---:|
| thirtyfifth | g162 rear pawn rays and king lookup | g131 | +0.18% | 4/10 |
| thirtyfifth | g163 g162 and precomputed profile flags and distances | g131 | −0.11% | 7/10 |
| thirtyfifth | g164 g162 and parallel file scoring | g131 | −0.22% | 8/10 |
| thirtyfifth | g165 filter zero king-ring terms | g131 | −0.01% | 5/10 |
| thirtyfifth | g166 g165 and king windows | g131 | −0.52% | 9/10 |
| thirtyfifth | g167 g166 and skip empty file terms | g131 | −0.85% | 10/10 |
| thirtysixth | g156 repeat rights removal table | g131 | −0.23% | 5/10 |
| thirtysixth | g168 share aligned placement rows with table prefetch | g131 | −1.12% | 10/10 |
| thirtysixth | g169 smaller rows with packed pawn and rule bits | g131 | −0.68% | 10/10 |
| thirtysixth | g170 g168 skipping the empty victim load | g131 | −0.53% | 8/10 |
| thirtysixth | g171 group equal weights in central influence | g131 | −0.19% | 7/10 |
| thirtysixth | g172 preweight each contribution | g131 | +0.08% | 4/10 |
| thirtyseventh | g133 repeated two-table Activity control | g125 | −0.94% | 9/10 |
| thirtyseventh | g174 interleave both score tables | g125 | −0.79% | 8/10 |
| thirtyseventh | g175 one byte per key with extra lookup | g125 | −0.84% | 7/10 |
| thirtyseventh | g176 decode that byte with shifts | g125 | −0.58% | 6/10 |
| thirtyeighth | g177 g140 generation and g133 scoring on g131 | g131 | −1.29% | 10/10 |
| thirtyeighth | g178 g177 and g135 early return | g131 | −1.62% | 10/10 |
| thirtyeighth | g179 g178 without g133 | g131 | −1.10% | 10/10 |
| thirtyeighth | v131 x86-64-v3 control | g131 | −2.25% | 10/10 |
| thirtyeighth | v173 x86-64-v3 with AVX2 central term | g131 | −2.16% | 10/10 |
| thirtyninth | g180 g178 and g145 priced child | g178 | −1.38% | 10/10 |
| thirtyninth | g181 g178 and g147 separate function | g178 | −1.07% | 10/10 |
| thirtyninth | g182 g177 and g145 | g178 | −0.84% | 9/10 |
| thirtyninth | g183 g179 and g145 | g178 | −1.22% | 10/10 |
| thirtyninth | g184 use bound adjustments for every owned transition | g178 | −1.82% | 10/10 |
| thirtyninth | g185 inline a shared transition on ordinary moves | g178 | −1.50% | 10/10 |
| thirtyninth | g186 share application and retained fields | g178 | −1.03% | 10/10 |

The shared transition in g184 accepts either the public evaluator's
square lookup or root-bound adjustments. Both feed the same equations
for special captures, promotion and castle rook relocation. The test
grid includes both colors at signed 16-bit extrema and zero-valued king
and empty rows. The generator test also poisons the move buffer and
reuses it through a pinned mover, checkmate and a sole king escape.

In differential/cmp180-01 the development builds from the original g0
and g180, g181, g184 and g186 produced five identical transcripts.
The probe used 4,096 positions and seed 20001229. Of 16,294 calls, 8,778
completed, 7,426 reached a work limit and 90 were terminal. Each transcript
was 62,638,781 bytes, with SHA256
83a7703a8fdfe52ff6dc1f95c014fed2521616238adff25252a1c711f5d43b22.

### PGO code size and long histories

Three additional compiler settings changed the layout of named Rook2
functions using the p131 source and its original merged training profile.
The unchanged rebuild and both explicit values of
`-enable-npm-pgo-inline-deferral` produced the same ordered list of named
function addresses and lengths as p131 and were excluded from timing.
The layout131 comparison used six rounds on the fixed ten cases with no
warmups. All 240 processes and 3,288 posts passed replay, with zero busy
ticks on CPU 7.

| Profile-use options | Ordinary recursion bytes | Q recursion bytes | CPU change from p131 |
|---|---:|---:|---:|
| Existing p131 settings | 60,063 | 40,871 | — |
| Both hot call thresholds at 220 | 59,808 | 40,871 | +0.71% |
| Also set general threshold 110 and hint threshold 165 | 60,610 | 42,438 | +1.73% |
| Both loop unrolling thresholds at 64 | 58,799 | 37,229 | +5.12% |

See compiler131.json for each added flag and the layout fingerprints.
Reducing unrolling shrank several functions, including move generation
from 19,229 to 13,829 bytes, and was slower on every case.

The long-history run used all 19 standard inputs with 90 or more prior
half-moves. The selection uses the length of the released starting
history, independent of observed times. This spans a range of material
balances and includes profile 08. The order, four measured rounds and
zero warmups matched the other generic screens. All 456 native runs and
5,400 posts passed replay with zero recorded sibling busy ticks.

| Variant | CPU change from g131 | Lower cases | Change on 08 |
|---|---:|---:|---:|
| g162 | −0.17% | 13/19 | −0.93% |
| g163 | −1.04% | 17/19 | −2.37% |
| g164 | −0.70% | 13/19 | −2.32% |
| g166 | −1.93% | 18/19 | −3.91% |
| g167 | −1.76% | 18/19 | −3.53% |

As in the other screens these are standalone results. Recheck the
combination on the standard 54 and independent games before adopting it.

### Search table and combined changes

These generic screens used the ten-case subset in four measured rounds
and no warmup. All seven table variants in fortieth are relative to g131.
All 320 processes and 4,384 posts matched, with zero busy ticks on CPU 7.

| Build | Search table change | CPU change | Lower cases |
|---|---|---:|---:|
| g187 | Compare identity first | −0.11% | 7/10 |
| g188 | Skip the empty priority group | +0.32% | 3/10 |
| g189 | Both changes | +0.32% | 3/10 |
| g190 | Check four possible identities together | +0.05% | 3/10 |
| g191 | Match and find empty slots in one pass | +0.46% | 3/10 |
| g192 | T1 prefetch both ends | −0.12% | 6/10 |
| g193 | T1 prefetch second end only | −0.06% | 5/10 |

These results gave little reason to change probing or replacement.
The collision checks against the earlier search table traverse 530 clear
epochs, exercising generation wrap, mate-depth mutation and metadata.

In fortyfirst, g194–199 add g168 placement deltas and g167 shelter
to the listed earlier source. All 320 processes and 4,384 posts passed.
In fortysecond, g194 was the control. All 240 processes and 3,288 posts
passed. Both runs recorded zero busy sibling ticks.

| Build | Starting source or change | Comparison | CPU change | Lower cases |
|---|---|---|---:|---:|
| g180 | Repeated child transition control | g131 | −2.93% | 10/10 |
| g194 | g180 | g131 | −4.32% | 10/10 |
| g195 | g181 | g131 | −4.62% | 10/10 |
| g196 | g184 | g131 | −5.42% | 10/10 |
| g197 | g186 | g131 | −3.95% | 10/10 |
| g198 | g183 | g131 | −4.62% | 10/10 |
| g199 | g182 | g131 | −4.06% | 10/10 |
| g200 | g156 in place of g168 | g194 | −0.30% | 7/10 |
| g201 | Omit g167 | g194 | +0.18% | 5/10 |
| g202 | Fold signed prices into placement data | g194 | −0.58% | 8/10 |
| g203 | Also return the adjustment from relocation | g194 | −0.10% | 7/10 |
| g204 | Combine adjustment and starting credit by arithmetic | g194 | −0.13% | 5/10 |

The g196 path uses one transition for ordinary and special moves. The
owned search supplies signed prices bound to this root, and public and
untrusted calls read the supplied context. Tests rebind nonuniform prices
on successive roots and then override the public context, with castling,
promotions and en passant available. The table for g202–204 also fits in
16 KiB but must be rebound and passed to prefetch as well as placement.
The simpler g196 remains the leading unprofiled combination.

The seed 20011229 differential probe compared g0, next194, next196,
next197, rows203 and rows204 on 4,096 generated positions. All six
63,582,566-byte transcripts in differential/cmp194-01 matched exactly.
They contain 16,284 calls, including 8,910 normal returns, 7,274
work-limited returns and 100 terminals. The transcript SHA256 is
50eccd0825fa91dd9d8fc0342bd5606bc027a0539016e760fce57eafe22412cc.

Fortythird added the g163 pawn changes to the combined search. Every
image was generic x86-64 and unprofiled. All 320 native processes and
4,384 posts matched, with zero busy sibling ticks.

| Build | Combined variant | CPU change from g196 | Lower cases |
|---|---|---:|---:|
| g205 | g196 plus g163 | −0.11% | 5/10 |
| g206 | g194 plus g163 | +0.24% | 4/10 |
| g207 | g205 with g166 shelter | +0.00% | 4/10 |
| g208 | g205 with 511-byte support comparison | −0.27% | 7/10 |
| g209 | g205 with direct comparisons | +0.43% | 1/10 |
| g210 | g205 with g175 single category table | −0.43% | 10/10 |
| g211 | g205 without prepared Activity inputs | +0.50% | 3/10 |

The differences are small. g210 exchanges one 64 KiB category table for
two short decoding arrays. Its compile-time constructor checks every
packed combination. The g208 pawn scoring table uses the signed difference
of the two profile bytes to obtain ordering, then checks friendly support
independently. The combined g208 and g210 variant is tested237. The
tested233, 234, 235 and 236 sources correspond to g205, 208, 209 and 210
with two more tests. They check inconsistent public blocker geometry and
the exact seventh-rank bonus when the only opposing non-pawn is one rook.

The g0, tested233 through tested237 and end211 probe used seed 21121229
on 4,096 positions. All seven transcripts in differential/cmp205-01
match exactly, with 16,302 calls, 8,889 normal returns, 7,331 work-limited
returns and 82 terminals. Each file is 63,360,728 bytes with SHA256
0ff8524689ec80ae559da5f986db23eb0e3de98abec1272e475ba35b92f2968c.

### Comparing the combined search after training

The 196, 236 and 237 sources passed separate release library runs
with 271, 275 and 275 tests. Forcing the portable branches in otherwise
equivalent x86-64 test copies passed 264, 268 and 268 applicable tests.
These checks exercise scalar fallbacks on Vic. They do not establish
performance or build support on another architecture.

Each source and the 196 v3 build passed its own 115-file mandatory run,
including 7,673 cases across 117 operations. Each run also passed two
development and 209 adapter tests, plus 270 core tests for 196 or
274 for 236 and 237. The four training runs each covered all 54 standard
cases once. Each produced one raw profile per native process and passed
all 624 posts. The drivers record the profile merger version and hash.
The build uses a clean environment with Vic's system Rust and Cargo.

Before timing, build_receipts.py checked the target CPU, compiler identity
and profile options on the six release compiler invocations per candidate.
The three stages build the release diagnostic, instrumented native engine
and optimized engine from matching core sources. The script can also
check extracted candidate archives with `python3 -IB tools/build_receipts.py .`
from the extracted root. It does not need the original absolute paths.

Pilot196 had no warmups and three measured rounds on all 54 inputs.
All 810 processes and 9,360 posts matched, with zero recorded busy ticks
on CPU 7. The sums below use each profile's median measured cost. The
training and measurement profiles overlap.

| Image | CPU target | Sum CPU | Sum wall | CPU change from p131 | Lower cases |
|---|---|---:|---:|---:|---:|
| p131 | x86-64 | 36.203706 | 36.275827 | — | — |
| p196 | x86-64 | 34.369240 | 34.441215 | −5.067% | 54/54 |
| p236 | x86-64 | 34.099764 | 34.171040 | −5.811% | 54/54 |
| p237 | x86-64 | 34.103627 | 34.176787 | −5.801% | 54/54 |
| p196v | x86-64-v3 | 33.222879 | 33.294566 | −8.233% | 54/54 |

p237 lowered CPU relative to p196 by 0.773% with 47 of 54 profiles
lower. The p236 advantage over p237 was 0.011%, with two rounds favoring
p237 and one favoring p236. Choosing p237 saves 65,025 lookup bytes.
The v3 build of 196 has a different minimum ISA and requires its own
confirmation and gameplay results.

### Sixth confirmation (p237)

The direct comparison in confirm237 used the p237 image from pilot196
and the archived dynamic ordinary image 5cf01208. The schedule included
one warmup per profile and image followed by three measured pairs in
alternating order. Native CPU covers the process lifetime, including the
short pre-exec prefix. Wall time covers launch through reap. The experiment
ran on isolated vCPU 6. There were zero recorded busy ticks on sibling 7.
All 432 processes and all 4,992 posts passed live and offline verification.

| Generic x86-64 build | Sum of CPU medians | Sum of wall medians |
|---|---:|---:|
| Archive | 67.623776 s | 67.700729 s |
| p237 | 34.002519 s | 34.075983 s |

CPU decreased 49.718% overall. Per-profile reductions ranged from 39.446%
to 53.458%, with median 50.408%. All 162 measured pairs favored p237.
The three measured rounds gave reductions of 49.615%, 49.735% and 49.690%.
The archive-first pairs saved 49.692%, and p237-first pairs saved 49.668%.
The largest within-profile span over the median reached 2.54% on the
archive and 3.35% on p237. See confirm237/case-pairs.csv and pair-check.json.
The standard54 workload also trained the profile. These timings describe
this host and corpus.

Including warmups, median per-process peak RSS for 204 launches per image
with a 16 MiB search table rose from 19,558 to 19,864 KiB. At 64 MiB, the
corresponding 12 launches per image went from 68,752 to 69,034 KiB. No
major faults were reported. Shared pages count towards peak RSS. See
resources237.json.

* Ordinary image SHA256 ec5f6702fa0c60f5688ebef3d45c5f972a2df544a5ac0a9f2da7b9945c6f1a78
* Merged profile SHA256 21cbeca694e20ee19b7ac2456dd9ecb16f0018305709619e47e52d825ebe4956
* Independent diagnostic SHA256 80eb8618c5d998608d333ae2cf753cd603508235063e7061407a38c2111a9338

The earlier mandatory checks for tested237-01 and training for gen237
cover the same source bytes as this timed engine. A separate diagnostic
timer sample after confirmation collected 2,991 observations. About
36.2% mapped to ordinary recursion, 17.4% to Activity, 16.2% to tactical
recursion and 5.8% to Influence construction. Each symbol includes inlined
helpers. These samples are diagnostic and do not give hardware counter
measurements.

#### Focused gameplay for p237

The ordinary image measured in confirm237 also passed gameplay/p237-01.
The 12 independent games covered 632 searches and 5,801 posts, with
another eight searches and 90 posts in four continuity segments. The
eight interruption fixtures accounted for 24 searches and 52 posts.
Seed checks included three persistence searches and 11 command-control
processes with eight expected fatal exits. The independent checker
verified all 33 native lifetimes, 791,104 raw bytes and no retries. This
was a behavioral test with other builds on the helper cores. The full
external game gate remains open.

The experiment worktree advanced from p131 to p237. The archive
bundles/p237.tar.gz is 13,447,533 bytes with SHA256
0679373fb7353b15ae78e620685bfe4a7cc3518feed0a565b5610ac4fdefc692.
The compressed checksum, the per-file checksums and the release compiler
records passed locally. The release manifests and artifacts are unchanged.

### Source changes and target CPU

Pilot237v compared the 196 and 237 sources on each CPU target. The v3
build of 237 had a separate training run with 54 verified lifetimes and
624 posts. Its diagnostic passed the same 7,673 mandatory cases, 274 core
tests, two development tests and 209 adapter tests. The pilot used three
rounds without warmups. All 648 native lifetimes and 7,488 posts passed.
The sibling recorded zero busy ticks.

| Build | CPU target | Sum CPU seconds | Sum wall seconds |
|---|---|---:|---:|
| p196 | x86-64 | 34.279647 | 34.353800 |
| p237 | x86-64 | 34.064040 | 34.134707 |
| p196v | x86-64-v3 | 33.159549 | 33.232408 |
| p237v | x86-64-v3 | 33.223998 | 33.297240 |

The CPU setting mattered more than the source change. On 196, v3 saved
3.268% and on 237 it saved 2.466%. Both are improvements on all 54
profiles. The change from 196 to 237 saved 0.629% on the generic target
and cost 0.194% on v3. On v3 each round favored the 196 source but only
28 of 54 profile medians favored it. The aggregate difference remains
between 0.106% and 0.272% when omitting any one input. Reproduce these
figures with `python3 factorial.py pilot237v p196 p237 p196v p237v`.
Retain p237 for generic use and evaluate p196v as a separate image.

#### Separate x86-64-v3 confirmation (p196v)

Confirm196v alternated one warmup and three measured pairs per profile
against the archived generic image. The candidate requires x86-64-v3.
This comparison includes the CPU target change. All 432 native processes
and 4,992 posts passed replay. Sibling 7 had zero recorded busy ticks.

| Build | CPU target | Sum CPU seconds | Sum wall seconds |
|---|---|---:|---:|
| Archive | x86-64 | 67.916900 | 67.993016 |
| p196v | x86-64-v3 | 33.293489 | 33.368413 |

Summed CPU medians fell 50.979%. Reductions ranged from 39.630% to
55.354%, with a median of 51.627% and all 162 measured pairs faster.
The three measured round reductions were 50.830%, 51.142% and 50.931%.
Reductions for the archive-first and candidate-first pairs were 51.005%
and 50.931%. The largest within-input CPU spans divided by the median
were 9.52% for the archive on profile 02 and 8.25% for p196v on profile
13. Eleven inputs had at least one span above 3%. Mean costs over the
three measured rounds gave a 50.968% decrease. No samples were discarded.
Guest counters recorded zero steal ticks on CPU 6 across this run.
The cause of the wider individual spans is uncertain.

Median peak RSS for p196v rose by 26 KiB to 19,594 KiB with the 16 MiB
table. With 64 MiB it rose by 68 KiB to 68,752 KiB. There were no major
faults. The supporting records are in resources196v.json, confirm196v,
mandatory/next196v-01 and gen196v.

* Ordinary image SHA256 c02b56d652edf4373afae254cb46d0f125c29b1b9443aa5f46779a4b18573cdb
* Merged profile SHA256 4309542817cac459bb83ac7ea8f1efea1ab8dccf726caca2c102dacd04a9dfb6
* Independent diagnostic SHA256 e2b8aed460fd007f3b7cd05548b25cd2e857e1f9729ec5c3d21a3296ba133ce6

The same p196v image passed gameplay/p196v-01. The 12 independent games
covered 632 searches and 5,801 posts, continuity covered eight searches and
90 posts, and eight interruptions covered 24 searches and 52 posts. The
seed and persistence checks passed. The independent checker accounted
for all 33 native lifetimes and 791,104 raw bytes with no retry. Builds on
the helper cores overlapped this behavioral test.

The verified archive bundles/p196v.tar.gz is 13,399,714 bytes with SHA256
ba97877c36188d59cad2b8fc2a5ca9dafe69c1890210b1cdc82723b9e149e1a6.
It includes the exact 196 sources, executable, profile, compiler records,
training, confirmation and local test evidence. Use that source copy
when reproducing this variant. At that checkpoint the generic worktree retained p237.

## Seventh confirmation, p276

The engine sources now support the [w105 browser build](../astra-wasm/README.md#w105-performance-and-verification)
and generic x86-64 build p276. The paired experiments use work-clock
searches and one engine thread on CPU6 with CPU7 idle. All changes use
the existing rule, work and ordering semantics. Root production
admission still guards geometry-dependent shortcuts.

The recursive paths borrow the placement from the current node. Ordinary
children use storage owned by the caller and an ordinary-move transition
with the original special-move fallback. Passing scalar arguments at the
recursive boundary reduces temporary copies. A custom observer can see
a different address for the borrowed position. The released observer
uses the value. Other changes cover activity scoring, king-square prices,
board tags and traversal of the first activity target. The browser uses
its own SIMD128 implementations and the shared arithmetic ray method.
The native target keeps the previous slider paths. A direct untrained
ten-position comparison favored g276 by 1.81% over g237.

| Measurement | Reference CPU | p276 CPU | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| compare276 against p237 | 34.278855 | 32.965713 | −3.83% | 161/162 |
| confirm276 against original | 67.668001 | 32.953779 | −51.30% | 162/162 |

Both comparisons used their own paired references and all 54 position
medians were lower in each. The original and p276 wall sums in confirm276
were 67.747683 and 33.028176 seconds. CPU reductions by repetition were
51.22%, 51.25% and 51.37%. Across cases the range was 40.65% to 54.78%.
Each comparison ran 432 processes. All 4,992 numeric posts matched and
CPU7 remained idle. The standard training pass included the same 54
profiles. Its 624 numeric posts also matched.

The separate diagnostic passed 115 mandatory files with 7,673 cases
across 117 operations. The native tests passed 278 core, 2 development
and 209 adapter checks. The exact p276 executable passed the 12 selected
games with 632 searches and 5,801 posts, continuity, seed and interruption
checks. Independent reconciliation verified the pinned executable and
wire evidence in `gameplay/p276-01`.

| Artifact | SHA256 |
| --- | --- |
| p276/bin | `213a89e8cc42e44ce1c96ba499e8fce53bf9dcebbbb1cb2906af836602dd9563` |
| gen276/train.profdata | `097d8d67a15f424fb9765e91c9b64da1ec64799c920e2071099b0107bc4cea4f` |
| bundles/p276.tar.gz | `70a728ed09da80987a28b5fccbd41bd5a4406349c9e9e9b4c45d83b2c47984c5` |

The checked archive includes the trained executable, source, separate
diagnostic, training profile and records needed for reproduction and
external handoff. The per-file checks and verification of all six
generic release compiler invocations passed. The promoted engine tree
matched p276 and the measured browser build byte-for-byte. This local
checkpoint leaves the release and the external qualification gate alone.

## Eighth confirmation, p294

The [w351 browser source](../astra-wasm/README.md#shared-source-w351)
also builds the generic x86-64 executable p294. For a trusted tactical
move from a safe king, the search can often check only the ray exposed
by vacating the source. King moves and en passant still use the full
projection. The engine preserves move order, work charges and the
fallback for untrusted geometry. On this native target, keeping the
existing byte representation of Influence was faster than applying the
browser's bit-plane evaluation. That initial ten-position test used
untrained builds. The browser keeps the new evaluation for SIMD128.

The three-way run `compare294` separates the compiler change from
the engine change. Each build trained on the 54 measured cases.
P286 uses the p276 source with the new compiler and its own profile.
P294 reduced CPU by 1.04% relative to p286, with 45/54 case medians
lower. The gain relative to p276 includes the compiler change.

| Run and control | Control CPU s | p294 CPU s | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| compare294, p276 on Rust 1.85.1 | 33.024153 | 31.801583 | −3.70% | 159/162 |
| compare294, p286 on Rust 1.99.1 | 32.136553 | 31.801583 | −1.04% | 137/162 |
| confirm294, original executable | 67.590869 | 31.671866 | −53.14% | 162/162 |

Both comparisons used one excluded warmup and three measured repetitions.
The values are sums of per-case medians. All 54 medians were lower for
p294 versus both p276 and the original. Against the original, the CPU
reductions ranged from 42.12% to 57.33% by case and were 53.11%, 53.05%
and 53.12% across the three rounds. Wall time fell from 67.668447 to
31.747358 seconds. Across the two runs, the 1,080 processes matched all
12,480 numeric posts. Guest sibling 7 recorded zero busy ticks.

The matching diagnostic passed 115 mandatory files and 7,673 cases
across 117 operations. The test runs passed 286 core, 2 development
and 209 adapter checks. The independently verified p294 image passed
the 12 games in `gameplay/p294-01` with 632 searches and 5,801 posts,
plus continuity, seed, persistence and interruption checks. These
local checks leave full external gameplay qualification open.

To reproduce this compiler selection on Vic, set the following variable
before the generic training and diagnostic steps above. Use the archived
p294 source as input. The original system toolchain remains the default.

```sh
export ROOK_RUST99_ROOT="$HOME/rook2-experiments/astra-1229/browser/rust99/root/usr"
```

| Artifact | SHA256 |
| --- | --- |
| p294/bin | `fe033e17cfe389e78870b5ffc8e5a7fefa1868b70d9b34a72a4b22a39db1954d` |
| gen294/train.profdata | `b21152b63489b11da1f05dcc3f30bdc54499b853d31a3b29f31b946c77f25674` |

A new working directory under `replication` reproduced the recipe with
the archived p294 source as input. All 54 training searches matched 624
posts. The LLVM function and counter listings matched exactly. The final
machine code section (`.text`) in each executable has SHA256
`bc721e4b85be3736fdecf4bdade1fb72802d56ba5d4b6d378990b9190012faf5`.
The two executable files differ in their build ID, debug information
and symbol tables. The indexed profile files also have different
digests. The timing and game evidence refer to the original p294 image.

The branch source matched both checked builds after adoption. The
archive `bundles/p294.tar.gz` has SHA256
`d413f83e1ba3e5a5799bb6ff4e15df2aa10ad6b80b36f52ca008db65bacd6feb`.
Its file index and all six compiler invocation checks passed. Use the
preserved `rook2` executable from the archive for external qualification.

## Ninth confirmation, p306

P306 shares its engine sources with [w487](../astra-wasm/README.md#shared-source-w487).
Both compute visible sliding attacks from masked blockers, build the
retained pawn structure directly on trusted misses and group bishop
and opening contributions by bit masks. The browser study describes the
geometry and differential tests. The central-file SIMD and additional
inlining restrictions apply to WebAssembly. The native build keeps the
scalar central calculation. There are no new instructions required
beyond generic x86-64.

The ten-position `native16` screen compared p294, the slider-only p297,
an alternative file lookup p300 and the versions with pawn and
positional changes p304 and p305. P304 used 4.38% less CPU than p294.
P305 used 4.53% less in the same run. The difference was small, and the
next full comparison used the p304 algorithm with the w487 browser
layout. P306 has its own build and profile. Its checks apply to that
exact executable.

| Run and control | Control CPU s | p306 CPU s | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| compare306, p294 | 31.689837 | 30.477483 | −3.83% | 158/162 |
| confirm306, original | 67.731421 | 30.445372 | −55.05% | 162/162 |

Both runs used one warmup and three measured repetitions of each of 54
positions. The sums use per-position medians. Each run verified all
432 processes and 4,992 numeric posts, with zero guest busy ticks on
CPU7. Against p294, 53 CPU medians improved and profile 08 regressed
by 0.36%. Whole-process wall sums were 31.763980 and 30.550746 seconds.
Both builds in this pair used Rust 1.99.1, full LTO and a profile
trained separately on the measured cases.

Against the fixed original executable, reductions ranged from 42.56%
to 59.53% by position. Across rounds they were 55.05%, 55.07% and
54.97%. All 162 wall pairs improved, with summed wall medians falling
from 67.808202 to 30.519792 seconds. These figures include the change
of compiler since the original.

The diagnostic passed 7,673 cases across 115 mandatory files and 117
operations. Native tests passed 295 core, 2 development and 209 adapter
checks. Use the p294 reproduction recipe with the p306 source.

| Artifact | SHA256 |
| --- | --- |
| p306/bin | `246f71ddf83b7eef9001e6816e7b66592fce89be96233d48330fe158099cb995` |
| gen306/train.profdata | `8be505694b0afea13f69845046546c731f8edeb44fd7ba396391ca9085270389` |

The trained executable passed `gameplay/p306-01`. The independent
reconciliation checked the pinned native image and recorded 632 searches
and 5,801 posts in 12 games. Seed, persistence, continuity and eight
interruption checks also passed. Full external gameplay qualification
remains open.

The verified local comparison archive `bundles/p306.tar.gz` has
SHA256 `10809f7267b4abf969058b85eda84877833699265f844c3a58345e34e55c57f7`.
The adopted source matches the [w487 browser evidence](../astra-wasm/README.md#shared-source-w487).

## Tenth confirmation, p312

This is the native build of [w581](../astra-wasm/README.md#shared-source-w581).
It uses the same compiler and independent training procedure as p306.
The shared changes include king lookup in validated attack planes,
pressure and threat filtering, and reuse of placement scores during
eligible evaluations. Native ordinary search retains its byte map.
On the native target only freshly generated coherent calls through
the quiescence evaluation path can use the new placement table.

The native19 screen used ten positions and three repetitions. Its 210
runs matched the expected 2,877 posts. The sibling recorded zero busy
ticks. CPU seconds are sums of the ten per-position medians.

| Source | Native image | CPU seconds | Change vs p306 | Positions lower |
| --- | --- | ---: | ---: | ---: |
| w487 | p306 | 6.232262 | — | — |
| w564 | p311 | 6.065129 | −2.68% | 10 |
| w581 | p312 | 6.024644 | −3.33% | 10 |
| w582 | p313 | 6.032802 | −3.20% | 9 |
| w574 | p314 | 6.064125 | −2.70% | 10 |
| w585 | p315 | 6.058659 | −2.79% | 9 |
| w587 | p316 | 6.065551 | −2.68% | 8 |

| Artifact | SHA256 |
| --- | --- |
| p312/bin | `b588bbf0f4e3bbb1a1ac830dd374462eae111c477bb69b7dc26e3c31967ae3d4` |
| gen312/train.profdata | `4d03d40438ef5fa5ac42079d05f561769e316d4ee69c1c05b57284a68e64a53f` |

### Confirmation against both references

The two 54-position runs each used an excluded warmup and three measured
rounds. Each had 432 matching streams, 4,992 numeric posts and zero
busy ticks on the sibling. Against the starting executable, p312 used
less CPU on all 162 pairs. Reductions by round were 56.33%, 56.41% and
56.33%. The change against p306 was positive on 53 of 54 position medians.
Profile 03 took 0.54% more CPU than p306.

| Run | Baseline CPU s | p312 CPU s | CPU change | Baseline wall s | p312 wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| compare312, p306 | 30.473376 | 29.585401 | −2.91% | 30.548625 | 29.658434 |
| confirm312, original | 67.716399 | 29.548288 | −56.37% | 67.793815 | 29.622639 |

Rebuild using the p294 recipe and p312 source. The matching diagnostic
passed 115 mandatory files, 7,673 cases and 117 operations. Core tests
passed 303, development tests 2 and adapter tests 209. The p312 image
passed the local seed, persistence, interruption and continuity checks
and the independently reconciled 12 games in `gameplay/p312-01`.

The verified comparison archive `bundles/p312.tar.gz` has SHA256
`932c2119ce2e65e7c068593ed7f435c051e6979611cba2c5fd94bc35dc9da00d`.

## Eleventh confirmation, p351

The [w724 browser source](../astra-wasm/README.md#shared-source-w724)
selects a search path for validated geometry before descending. It also
packs the private history state, scores king shelter from the maintained
placement, orders short tactical lists with comparison networks, and
shares a capture exception between the estimate and the child.

### Selection and checks

In native24a each alternative had a fresh native training run. Ten
positions with three rounds produced 270 matching streams and 3,699
posts. The sibling recorded zero busy ticks. The sum of CPU medians
fell from 6.064878 s for p312 to 5.987823 s for p339, the initial w712
version. All ten positions improved. P337 was slightly faster at
5.977735 s but its browser counterpart w710 was slower than the w581
control on JavaScriptCore and improved Firefox by only 0.05%.

W724 adds tests to w712. The production Rust sources follow the same
algorithms. The p351 build used its own profile and verification runs.
To reproduce, follow the p294 recipe using p351 source. The diagnostic
passed 115 mandatory files, 7,673 cases and 117 operations. Core tests
passed 309, development tests 2 and adapter tests 209. The independently
checked local game run in `gameplay/p351-01` passed.

| Artifact | SHA256 |
| --- | --- |
| p351/bin | `215397d02af80010a25c9d27687e4197c6e7a3aac975bd96125275ee1db25d17` |
| gen351/train.profdata | `1ec9600355e83f9a3d3aa0caf999e1d36346e966e3645676e73e9ff3e5a518bd` |

### All 54 positions

Each comparison used one excluded warmup plus three measured runs per
image and position. Both had 432 matching streams and 4,992 posts,
with zero CPU7 busy ticks. Times sum the per-position medians.

| Run and control | Control CPU s | p351 CPU s | CPU change | Control wall s | p351 wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| compare351, p312 | 29.776963 | 29.290312 | −1.63% | 29.849448 | 29.363050 |
| confirm351, original | 67.753020 | 29.282445 | −56.78% | 67.829449 | 29.354661 |

CPU medians fell on 53 positions against p312. Profile 28 took 2.45%
more CPU. Against the original executable all 162 CPU pairs improved.
Reductions by round were 56.86%, 56.79% and 56.71%. The original
comparison includes compiler and profile changes.

The verified comparison archive `bundles/p351.tar.gz` has SHA256
`8c6e2bb44ca5abdac5dc23bcd35b61d979fa41bd1dfd25197673788b040aad97`.

## Twelfth confirmation, p352

The engine uses the same source as [w850](../astra-wasm/README.md#shared-source-w850).
Changes since p351 include earlier rejection of attacked king steps,
a single-blocker test on rays through the king, shared move priorities
and a reusable extension plan for each fixed inventory. The influence
calculation now handles positions with a single friendly queen by
finding aligned sliders from her square. Larger inventories keep the
general wrapping calculation. Native keeps scalar slider pricing.

The p294 build recipe applies with p352 source and its own training
profile. The target remains generic x86-64. On Vic the isolated set
expanded to CPUs 2–15. All timing still uses CPU6 with sibling 7 idle.
The diagnostic passed 115 files, 7,673 cases and 117 operations. The
native suites passed 324 core, 2 development and 209 adapter tests.

| Artifact | SHA256 |
| --- | --- |
| p352/bin | `e6534d44d3902027826cfffb832206592051a2c0d9edf266ac2d4d9dff095251` |
| gen352/train.profdata | `88a6af0614667cba2479209f99aa8ef24fda39496bf4d5d34379abf088a2d3da` |
| mandatory/check352 diagnostic | `a09f14ec316265d347aeed1c067bbf4bb0c4ad76b8f30a522ac28d606f1bb09d` |

### Single-thread results

The 54 training positions each had one excluded warmup and three
measured repetitions per executable. Each comparison passed live
and offline replay on 432 streams and 4,992 posts. The table sums
per-position medians in seconds. CPU7 recorded zero busy ticks.

| Run and control | Control CPU | p352 CPU | CPU change | Control wall | p352 wall |
| --- | ---: | ---: | ---: | ---: | ---: |
| compare352, p351 | 28.927544 | 28.166204 | −2.63% | 28.997978 | 28.235137 |
| confirm352, original | 67.161884 | 28.168390 | −58.06% | 67.232385 | 28.238035 |

Against p351, CPU fell on 41 of 54 positions and 127 of 162 measured
pairs. The round reductions were 2.62%, 2.74% and 2.60%. Profile 29
cost 2.80% more. All 162 pairs improved against the original binary.
That comparison includes compiler and profile changes. No PMU result
or cross-machine estimate is implied.

### Focused game evidence

The paired native and Wasm correctness run kept each independent
game on one CPU in 2–5 or 8–15. Both images passed seed, persistence,
interruption and continuous switching controls along with 12 games,
632 searches and 5,801 semantic posts per image. The accepted native
receipt is `gameplay/p352-02`. Its independent check consumed every
raw stream and confirmed post-exec observations for 33 process
lifetimes. The first attempt failed process observation on three
empty command lines. The repeat used a bounded retry for empty
reads and the unchanged verifier. All comparisons and controls
ran again. These timings do not enter the performance results.

The verified archive `bundles/p352.tar.gz` has SHA256
`3f59ddfbd27ad994a37d9ea1ddd4ee709341a9b8fc7b16bfcbad2cdac10280e9`.
Full qualification remains external.

## Thirteenth confirmation, p353

This checkpoint changes only `src/pawn_terms.rs` from p352. It shares
the [w900 source](../astra-wasm/README.md#shared-source-w900).
The ordinary search scores active knights of both colors in one walk
and active bishops and rooks in a second. Square-specific tables retain
the two integer rounding steps for pawn pressure. All changes use
portable Rust. Keep the p294 build procedure with the p353 sources and
its own profile. The executable still targets generic x86-64.

| Artifact | SHA256 |
| --- | --- |
| p353/bin | `a9d83d8f4364f5fe838b422709023cc18694a26fbb3120ed3df7b74978d1a58f` |
| gen353/train.profdata | `cce8781e25b48c7c32a5e5135139ecd9469de21b82094bfa282cb1c597399cbd` |
| mandatory/check353 diagnostic | `1f28dc06e2b858b99b1d2b5d2fe800a222359eb25b8f2705403fcdf08b05b49c` |

### Native performance

The two comparisons used CPU6 with CPU7 idle. Each replayed 54
positions with one warmup and three measured runs per image. All 432
streams and 4,992 posts matched in each comparison. Times below sum
per-position medians in seconds.

| Run and control | Control CPU | p353 CPU | CPU change | Control wall | p353 wall |
| --- | ---: | ---: | ---: | ---: | ---: |
| compare353, p352 | 28.081790 | 27.427000 | −2.33% | 28.150613 | 27.497726 |
| confirm353, original | 66.866773 | 27.454734 | −58.94% | 66.934902 | 27.520990 |

CPU fell on all 54 positions and 161 of 162 pairs against p352. Round
reductions were 2.27%, 2.35% and 2.28%. Reversing which image ran first
gave the same gain to two decimal places. All 162 pairs improved against
the original. The cumulative change includes the compiler and profile.
These 54 positions overlap training.

### Native checks

The native suites passed 328 core, 2 development and 209 adapter
tests. The diagnostic passed 115 files, 7,673 cases and 117 operations.
The focused gate at `gameplay/p353-01` passed 12 games, 632 searches and
5,801 semantic posts plus seed, persistence, continuity and interruption
checks. Independent reconciliation verified all 33 process lifetimes.
The two targets shared 12 untimed game lanes on CPUs 2–5 and 8–15.

The verified archive `bundles/p353.tar.gz` has SHA256
`b8257320a40c4b4e70ed3e2c5aec0958bcc862cc452757d5b2a55508a87961f7`.
Full game qualification remains external.

## Fourteenth confirmation, p354

This shares the [w980 source](../astra-wasm/README.md#shared-source-w980).
Against p353 it skips unused pawn ending calculations when a minor
piece or rook precludes race scoring. The engine still evaluates the
top two candidates for each side. Late root lists with up to 64 rows
after the head now use stable insertion in descending order of work.
Longer tails use the existing stable sort. Neither path moves the
leading row. The combined tests include 64 and 65 tail rows, equal
effort, adjacent work values above 2^53 and the 25,000-unit threshold.
The additional pawn cache change uses normalized influence planes on
the Wasm SIMD path. Native keeps the byte-based classifier.

Use the p294 procedure with the p354 source and profile, targeting
generic x86-64. The table identifies the exact tested artifacts.

| Artifact | SHA256 |
| --- | --- |
| p354/bin | `1cd3816699481ef2fa6ca28db6b60447947a95eed5a1372c85702d73ad8a27ad` |
| gen354/train.profdata | `0d1dc5f645b32308983f8a21a07c5cd5224c7715fc5a9d15a39a5209071ef215` |
| mandatory/check354 diagnostic | `ffc3b6f666e8115309090e034dad6abe331e220705e263c12f8e2eaa055e5175` |

### Native results

CPU6 ran the measurements with sibling 7 idle. Each of 54 positions
received one warmup followed by three measured pairs. The CPU and wall
totals sum the medians per position, in seconds. All 432 streams and
4,992 posts in each comparison matched the checker.

| Run and control | Control CPU | p354 CPU | CPU change | Lower pairs | Control wall | p354 wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| compare354, p353 | 27.470167 | 27.248114 | −0.81% | 149/162 | 27.536025 | 27.313492 |
| confirm354, original | 66.840112 | 27.279927 | −59.19% | 162/162 | 66.911832 | 27.346472 |

All 54 position medians improved against both controls. The three
rounds against p353 saved 0.73%, 0.89% and 0.73%. Savings were 0.70%
with p353 first and 0.87% with p354 first. Against the original, the
per-position range was 45.96–63.91%. The comparison includes toolchain
and profile changes. All 54 positions are also used in training.

The original and p354 executables are 7,118,416 and 7,438,352 bytes.
In `resources354.json`, the median Linux wait4 peak RSS at 16 MiB TTS
went from 19,540 to 19,918 KiB. At 64 MiB TTS it went from 68,724 to
69,110 KiB. These figures include shared pages and the warmups.

### Conformance

The native suites passed 333 core, two development and 209 adapter
tests. The mandatory diagnostic passed 115 files, 7,673 cases and
117 operations. The focused replay in `gameplay/p354-01` passed 12
games with 632 searches and 5,801 posts. The independent check verified
33 process lifetimes, including the expected exits. Seed, persistence,
continuity and interruption controls passed. The native and Wasm game
checks shared 12 parallel lanes on CPUs 2–5 and 8–15. The timed
comparisons ran separately. Full game qualification remains external.

The verified archive `bundles/p354.tar.gz` has SHA256
`f10f8cd299c1c97d1a0ef148a873706c05461d5b4177b3d8302cad447d18dfe9`.

## Fifteenth confirmation, p355

This shares the [w1100 source](../astra-wasm/README.md#shared-source-w1100).
The new occupancy index is enabled on WebAssembly and in unit tests.
Generic x86-64 release builds retain the child prefetch, ordinary
table access and byte-based activity scoring. The binary includes
the new mobility price data. The native evaluator supplies no bit
planes to the activity calculation. See the p294 procedure for the
build, with the p355 source and its own training profile.

Native passed 336 core, two development and 209 adapter tests.
The mandatory checks passed 115 files, 7,673 cases and 117 operations.
The 12 focused games covered 632 searches. Independent verification
accounted for all 33 native process lifetimes, including eight expected
nonzero exits. The game checks also covered continuity, seed commands,
persistence and interruption. Full game qualification remains external.

The time columns sum the medians for 54 positions, in seconds. There
was one excluded warmup per build and three measured pairs per position.
Each comparison checked 432 streams and 4,992 numeric posts. CPU6 ran
the engine with sibling 7 idle. These positions also trained the builds.
The original comparison includes toolchain and profile changes.

| Artifact | SHA256 |
| --- | --- |
| p355/bin | `bcecb7fe059eac178759a1c0821b9e8b7b7a4b56f3b11f797dea6068d308fd42` |
| gen355/train.profdata | `59eb5a864a166436f0e5222ffd24726f56879522460569300071949bd29c01fb` |
| mandatory/check355 diagnostic | `ca2a979bcc4c672570169e63525e12832d621317e9c61143012feda3f87c3716` |

| Run, control | Control CPU | New CPU | CPU change | Lower positions | Lower pairs | Control wall | New wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| compare355, p354 | 27.330684 | 27.288384 | −0.15% | 42/54 | 110/162 | 27.400248 | 27.357480 |
| confirm355, base | 67.164195 | 27.264766 | −59.41% | 54/54 | 162/162 | 67.241490 | 27.332278 |

The change from p354 is small. The three rounds used 0.27%, 0.09%
and 0.05% less CPU, with the same direction in both build orders.
The spread of individual measurements is larger than the overall
difference. The native comparison supports retaining the shared source.

The verified archive `bundles/p355.tar.gz` has SHA256
`8da6e5685959a9382aa4dfd458c8aefd78828b502aefb3c9f6bfeebbe31f3c69`.
