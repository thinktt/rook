# Rook2 browser search experiments

This study compares the engine at e6e9bba952f7e76ef29979d9c541205c75fba7e0
(g0) and the optimized engine in the [native study](../astra-native/README.md)
(p237), then tests changes specifically for browser performance. Both controls
use the same WebAssembly toolchain, compiler settings and worker. The earlier
[compiler study](../wasm-tuning/README.md) motivated the build recipe.
No published module or release manifest is replaced.

## Measurement

The browser runs a dedicated worker via `wasm/benchmark.html` with a
cross-origin-isolated loopback server. In the primary comparisons each Chromium sample gets a fresh
context, page, renderer and worker. One browser parent is shared. The worker
receives the released setup records plus `cm_parm rnd`. The measured interval
starts just before `go` dispatch and ends on the selected move. Search CPU
includes the owned renderer's worker, page and concurrent compilation activity
in that interval. Setup, compilation before the interval and teardown are
excluded. The controller records wall time around the request and the page
records its own elapsed time. A worker command status of 2 after cleanup
supplies the comparator's successful-exit projection.

On Vic, pin all threads of the uniquely identified renderer to vCPU6 and
keep sibling 7 idle. The browser parent, server, clock helper and controller
use CPU0. Record guest sibling ticks and renderer affinity before and after.
These checks cannot establish host exclusivity. Hardware counters were
unavailable. Results describe this AMD machine and runtime.

Use the released 54 workloads with the released replay oracle for all posts,
work and selected moves, including warmups. Rotate variant order across
cases and rounds. For confirmation exclude one warmup and take the median
of three measured requests per case and variant. Sum those medians and
retain every observation. Screens with fewer profiles or samples guide
selection only. The native study uses whole-child timings. Its CPU sums
and these browser search windows have different boundaries.

## Reproducing on Vic

Raw data and the recovery journal are outside Git in
`/home/legolas/rook2-experiments/astra-1229`. Each build copies engine
sources, the two adapter crates and diagnostic sources to an isolated
directory. The ordinary crate uses Debian Rust 1.85.1, wasm32-unknown-unknown,
wasm-ld-19, an 8 MiB stack, optimization level 3, one codegen unit, full LTO,
panic abort, debug level 1, SIMD128 and bulk memory. The build root is
remapped to `/rook-build`. Each build receipt lists source and artifact
digests. The tested compiler settings do not require browser flags.

The saved `browser/tools/prepare` derives the collector and verification
scripts from `tools/benchmark_wasm.mjs` and `tools/check_wasm_benchmark.py`.
Changes include the CPU and reference variant, signal cleanup, subset
selection, path handling, sibling checks and comparison description. Each
collection freezes its collector and inputs, records an independent CPU
clock control, drains a logging control and retains all request records.
Recheck a completed run without executing the engine using the commands
below from the raw data directory. Use a working copy for rechecks since
these commands write closure receipts.

```sh
node ~/rook/experiments/wasm-tuning/recheck-full54.mjs browser/runs/chromium01
python3 browser/tools/check.py browser/runs/chromium01
```

## First Chromium confirmation

Chromium 145.0.7632.6 ran both images with default V8 settings. The collector
completed 432 requests with 432 distinct renderers. The released oracle passed
live and offline. The raw standard output was identical within every case
across variants and repetitions, including all 4,992 numeric posts. Guest
CPU7 accrued zero busy ticks. All 162 measured pairs were lower on both CPU
and outer wall with p237. CPU fell by 24.42% in the sum of medians, equivalent
to 1.323 times the searches per unit of renderer CPU for this mix.

| Module | CPU seconds | Wall seconds | Median case CPU range / median | Maximum |
| --- | ---: | ---: | ---: | ---: |
| g0 | 104.680406 | 104.784463 | 1.52% | 9.71% |
| p237 | 79.115719 | 79.243471 | 0.98% | 9.01% |

Per-case median CPU ratios ranged from 0.669 to 0.934, with median 0.749.
A sum of medians weights long searches more heavily. Nothing here measures
energy, startup, UI frame rate or another processor.

| Evidence | SHA256 |
| --- | --- |
| g0 WASM | `1a9bb01f292a4a7d38de61d4e6ab3ec0d6a08fd37983f4745e55b315b20fe6e8` |
| p237 WASM | `b85e18573d66bc8c6420d0308848549b309f417bff3d34147b2fe8fe4f4d59a8` |
| chromium01 summary | `70031918d10dc00077cc6d0fe207dec95007f90bdee788dc19f8518b48675752` |
| chromium01 raw receipt hashes | `d546570ca9ae1bb0396ed9a3f135d08c19bc063bdc8de4916e4806c4b2356ba6` |

A separate instrumented Node V8 run (hot237) on 01, 08, 13, 17, 35 and 43
sampled a retained instance with fresh engine handles. Of 26,941 samples,
31.2% fell in the full evaluator including its inlined callees and 12.6%
in Influence construction. The sample shares guide subsequent experiments.

## First browser optimization screen

In screen01 the reference is p237 with the same compiler recipe. Profiles
01, 08, 12, 17, 22, 37 and 47 each had one warmup and one measured request
per version. All 238 requests passed the replay checks. The 2,516 numeric
posts and the rest of stdout were identical within each workload. Guest
CPU7 had zero busy ticks.

| Variant | Change from p237 | CPU seconds | Change | Lower cases |
| --- | --- | ---: | ---: | ---: |
| p237 | Reference | 7.88214 | — | — |
| w01 | SIMD Activity category keys | 6.94130 | −11.94% | 7 |
| w02 | SIMD Influence transpose | 7.51177 | −4.70% | 7 |
| w03 | SIMD shelter masks | 7.68817 | −2.46% | 6 |
| w04 | Partial SIMD transpose | 7.59574 | −3.63% | 7 |
| w05 | w01, w02, w03 together | 6.54113 | −17.01% | 7 |
| w06 | w01, w04, w03 together | 6.62220 | −15.98% | 7 |
| w10 | SIMD locate and stable deletion | 7.61409 | −3.40% | 7 |
| w11 | w10 with vector source replacement | 7.61484 | −3.39% | 7 |
| w12 | SIMD two-pass priority ordering | 7.74397 | −1.75% | 4 |
| w20 | Borrow from a split line, rank table | 7.44644 | −5.53% | 7 |
| w21 | Borrow using directional masks, rank table | 7.36486 | −6.56% | 7 |
| w23 | Shared borrow formula on all lines | 7.43821 | −5.63% | 6 |
| w24 | Share p237's existing attack formula | 7.40034 | −6.11% | 7 |
| w25 | w05, w11, w12, w23 | 5.67312 | −28.03% | 7 |
| w26 | w05, w11, w12 | 6.12975 | −22.23% | 7 |
| w27 | w06, w10, w23 | 5.91112 | −25.01% | 7 |

On an axis, intersect decreasing and increasing rays with occupied squares.
Set bit zero in the lower half as a sentinel and isolate its highest bit.
Subtract that bit from the upper half with unsigned wraparound. XOR with
the upper half to select all flipped bits, through its first blocker,
inclusive. With no upper blocker the subtraction borrows to the edge.
Mask to the two rays to remove the source and unrelated bits. This works
for files, ranks and diagonals. Sharing it in w23 eliminates a rank table
and avoids multiple byte swaps on the other axes.

W25 retains scalar fallbacks and activates its new vector operations only
on wasm32 with simd128. Priority ties retain the slot after the first gap
pass. Real priorities clipped for the vector network use the original
full-width correction. Activity retains both colors' full support bytes
and the existing relation charges. Relocation only replaces a unique live
source on coherent lists.

All 274 native library tests passed. A separate test-only WASM build
(s25b) exported the existing test functions, enabling debug assertions
and overflow checks. 267 ran in Node from fresh instances and passed,
including actual WASM SIMD paths. Five panic-unwinding tests were omitted
on the abort-only target. Seven entries were unavailable under the target
and build configuration, including three from the Unix wire test module.
This temporary test image is separate from the performance module.

The ordinary w25 image is pinned to
`c6e60520e2ddc0bf1c521d1b2a0167447bbb60ea6fbd4455be08f47389ce79ab`.
A second build in w25d with identical sources and matching options apart
from the remap root produced different ordinary bytes, including a different
element section. Recompilation cannot substitute for the pinned image.
The pair25 staging directory combines the measured ordinary module with the
diagnostic from w25d after checking all source hashes and normalized flags.

## Chromium confirmation of w25

Chromium02 compared the exact g0 and w25 images. Both the CPU and wall
measurements were lower in **all 162 measured pairs**. All 432 requests
used distinct renderers. The released replay oracle passed live and offline,
and stdout was identical per case, including 4,992 numeric posts. The
independent checker reconciled the clocks, pins, schedule, worker status
and arithmetic. Sibling 7 recorded zero busy ticks.

| Module | CPU seconds | Wall seconds | Median case CPU range / median | Maximum |
| --- | ---: | ---: | ---: | ---: |
| g0 | 104.879336 | 104.984610 | 0.84% | 5.60% |
| w25 | 56.080083 | 56.192422 | 1.06% | 4.13% |

The CPU sum decreased 46.53% and outer wall decreased 46.48%. This is
about 1.87 times the throughput on this mix. Per-case CPU median ratios
ranged from 0.481 to 0.805, with median 0.535. These figures come directly
from the matched comparison. The summary SHA256 is
`51f9568a7ae2b5edb9e8fb643a8b2717137de3b53879308799d606005c313f12`.
The raw receipt hashes have digest
`b2b6f8e453048e0b46938b5234c69eb6d546d896b4529738209e62dd8060ee44`.

The separate Chromium diagnostic run mand25a passed 115 mandatory files
and 7,673 cases using the production worker smoke checks and
`rook-diag.wasm` SHA256
`c82c1ef4216ef14175e93f878b0504fdbc89c411b40d2a5d60d8c9c3a46db61a`.
The diagnostic-only test launcher used the earlier Playwright override
for synchronous compilation of a diagnostic larger than 8 MiB. No such
override was applied to timing the ordinary module.

## Firefox pilot and measurement controls

The Firefox pilot with Playwright's 146.0.1 binary was unusually slow.
With the same binary, direct headless startup and an independent loopback
page also took about 22 seconds for g0 on profile 01. Removing all WASM
custom sections in a control did not materially help w25 on profile 03.
The causes of the disparity remain unresolved. Debian Firefox ESR 153.9.0
ran g0 in about 0.12 seconds on 03 versus 1.15 in the other build.
The browser builds and versions differ. No timing is pooled across them.

The direct collector creates a fresh profile and browser per request and
loads the same benchmark page in an isolated same-origin frame. A page CPU
pulse outside the timed window identifies the owned content process. Each
record includes the worker thread's CPU delta, all content thread placements,
the command status and the host process shutdown result. The controller
uses a loopback request and reply for the go barrier and the selected move,
so page wall time and outer wall time have different transport costs.

## Gameplay and rebuild checks for w25

The released local game checks ran on the pinned ordinary WASM module via
the historical Rook2 Node host. The archive preserved that host and the
checker's executable wrapper. Game25a passed the 12 independent games (632
searches), four continuous segments (eight searches), seed command and
persistence controls, and eight interrupted sessions (24 searches).
The combined report has SHA256
`d0ec36783d741e3be66b196c6766ef780a8d878758d1df59c26401d83e495248`.
The external gate remains open. No gameplay timing is inferred from this
behavioral check.

Each of g0, p237 and w25 subsequently rebuilt **byte-for-byte** from its
original frozen source path into an empty target directory. The earlier
w25d discrepancy involved a different source root. Cargo's dependency
fingerprints recorded distinct path hashes for the two roots despite
debug path remapping. Keep the original path for reproduction and compare
the resulting SHA256 to the pin. The raw directory includes
`browser/rebuilds/{g0,p237,w25}-a/result.json` and the exact compiler
arguments in each frozen tree's `build.json`.

The following command reconstructs the w25 module on Vic, with a new
target directory. Run from the raw experiment root. The source snapshots
and verified binaries are read only. Substitute g0 or p237 for the other
checks.

```sh
root=$PWD
variant=w25
out=$(mktemp -d)
cd "$root/browser/builds/$variant"
export CARGO_TARGET_DIR=$out
export CARGO_PROFILE_RELEASE_LTO=fat
export CARGO_ENCODED_RUSTFLAGS=$(python3 -c 'import json;print(chr(31).join(json.load(open("build.json"))["flags"]))')
taskset -c 0-5,8-13 cargo build --offline --locked --release \
    --target wasm32-unknown-unknown --manifest-path crates/rook-wasm/Cargo.toml
cmp rook.wasm "$out/wasm32-unknown-unknown/release/rook_wasm.wasm"
```

For the benchmark, use a fresh directory with the matching Chromium shell,
clock helper and Playwright installation described above. The profiles,
collector, URLs, source paths, flags, repetition count and complete schedule
are pinned under `browser/runs/chromium02`. The launch command and
independent closure steps are in `browser/tools/chrome`. The credit guard
on that campaign launcher requires the original active campaign.

Archive `bundles/w25.tar.gz` preserves the checked modules, source,
receipts, test build, local gameplay reports, Chromium comparison records
and pilot evidence. Its SHA256 is
`49710be1a75b5bec8e7c6a1679e72582032c99aa049bb86c856b22cb8d71c6fe`.
All archived file digests and the compressed archive digest were checked.

### Native transfer check

The first ten-profile native screen (nativeW25) used unprofiled generic
x86-64 builds, three runs per case and no warmup. All 150 runs and 2,055
posts passed. Guest CPU7 accrued zero busy ticks.

| Image | Source | CPU seconds | Change | Lower cases |
| --- | --- | ---: | ---: | ---: |
| g237 | Prior native source | 7.593179 | — | — |
| g269 | w25 | 7.790486 | +2.60% | 0 |
| g270 | w26, retaining native ray calculation | 7.585631 | −0.10% | 5 |
| g271 | w21 | 7.793688 | +2.64% | 0 |
| g272 | w24 | 7.831076 | +3.13% | 0 |

W25 is the browser checkpoint. Replacing the native calculation everywhere
lost time consistently. The next integration uses compile-time selection to
retain the rank table and byte swap path on x86-64 and the directional
masks on WASM. Existing scalar implementations remain available when SIMD128
is disabled.

## Follow-up Chromium screens

The first two follow-ups used the same seven cases and one measured
request after one warmup per variant. The comparisons below use each
screen's own w25 control. These are selection runs on Vic. A second
w25 build from the same sources under a different path changed the
compiled bytes and came in 0.51% slower in screen02. Differences of
this size warrant care.

| Run | Change | CPU seconds | Change | Cases lower |
| --- | --- | ---: | ---: | ---: |
| screen02 | w25 | 5.69246 | — | — |
| screen02 | w41 peel first Activity destination | 5.65327 | −0.69% | 5/7 |
| screen02 | w31 king square table | 5.65480 | −0.66% | 6/7 |
| screen03 | w25 | 5.79505 | — | — |
| screen03 | w63 caller-owned children and scalar recursive arguments | 5.64417 | −2.60% | 6/7 |
| screen03 | w72 vector mask updates | 5.66804 | −2.19% | 5/7 |
| screen03 | w51 source scoring table | 5.68200 | −1.95% | 6/7 |
| screen03 | w60 borrow placement and reuse a prepared child | 5.69728 | −1.69% | 5/7 |
| screen03 | w78 target-specific rays | 5.79890 | +0.07% | 3/7 |
| screen03 | w25p LLVM profile use | 5.95374 | +2.74% | 1/7 |

Screen02 had 294 requests and 3,108 numeric posts. Screen03 had 308
requests and 3,256 posts. All matched the released oracle and each
case's raw output. CPU7 remained idle in both. Omitting any one case
from screen03 put the w63 reduction between 1.70% and 3.18%. The new
child helper handles ordinary moves on validated placements. It keeps
the same square-price update order, changes the placement with the
existing kernel and increments the retained age with wrapping. All
other cases use the existing transition.

### LLVM training without a linked WASM profiler runtime

The generation build uses Rust 1.85.1 with the unstable switch to omit
the missing profiler runtime. The consumer uses the regular compiler.
The collector implements the two profiling registration imports, checks
the reported sections against the linker map and saves counter snapshots
from fresh Node instances on vCPU6. It disables value and memory operation
profiling in both steps. The raw32 writer checks the complete counter
layout and verifies all function identities, hashes and integer counts
after conversion through llvm-profdata-19.

For w25, 54 released profiles produced 373 function records with 6,098
counters totaling 37,825,037,311. The consumer emitted no missing or
mismatched profile warnings. Those inputs overlap the timing set. This
first screen favored the unprofiled module. The training recipe, layout
checks and output are in the local experiment directory under
`browser/notes/wasm-pgo-results.md`, `browser/tools` and
`browser/training/pgo25a/raw01`. Indexed profile SHA256
`e2221edd4565364de76050108e89c6092931c26add9b7d1aad2f7689f2218abc`.

### Combining the changes on other profiles

Screen04 used profiles 02, 04, 09, 16, 28, 39, 46 and 50. None was in
the seven-case selection screen. There was one excluded warmup and one
measured request for each of 22 variants per case. Across 352 requests
all 4,356 posts passed and the raw output matched. No sibling ticks.

| Build | Change from prior row except where indicated | CPU seconds | Relative to w25 | Cases lower |
| --- | --- | ---: | ---: | ---: |
| w25 | Prior browser checkpoint | 8.37821 | — | — |
| w100 | Select ray calculation by target, use a right shift on WASM | 8.38785 | +0.11% | 5/8 |
| w100b | Same source as w100 built at another path | 8.35469 | −0.28% | 5/8 |
| w101 | w100 with w63 recursive frame changes | 8.20860 | −2.02% | 7/8 |
| w103 | w72 tag mask lookups and vectorized plane changes | 8.20845 | −2.03% | 7/8 |
| w108 | Peel the first direct mobility lookup per source | 8.17031 | −2.48% | 8/8 |
| w105 | Also use the source scoring table and king square table | 8.12562 | −3.01% | 8/8 |

The w105 median case change was −2.80%. Leaving out one case at a
time gave −3.28% to −2.80% overall. W51 by itself moved from −1.95%
in screen03 to +0.04% here. Aggregate differences from separate runs
are not additive. Four reuse tables with exact pawn descriptor matching
increased CPU by 0.48% to 2.10%. The three methods grouping arithmetic
in the Influence planes increased CPU by 0.21% to 2.03%.

In the actual modules the ordinary and quiescence recursive functions
reserve 832 and 768 bytes of linear-memory stack on entry in w25 and
624 and 560 in w105. The latter omit the entry copy of the 160-byte
position. These figures describe individual functions. Called routines
also use stack and the child construction helper varies by move type.
See `browser/tools/frames` for the llvm-objdump inspection.

### First eight-case Firefox comparison

On Debian Firefox ESR 153.9.0, esr03 repeated screen04's eight cases
on four images, with one excluded request then one measured request
per case and image. The earlier esr02 attempt was rejected during
setup for request 44. Its leading page process consumed 59.46 ms of
CPU in the preflight pulse, below the 60 ms identification threshold.
For esr03 the page ran the preflight loop for 520 ms instead of 180 ms.
The minimum CPU and two-to-one dominance criteria stayed in effect.
All variants started from scratch.

| Build | Content CPU seconds | Outer wall seconds | CPU vs g0 |
| --- | ---: | ---: | ---: |
| g0 | 17.890649 | 17.970055 | — |
| w25 | 9.446664 | 9.556150 | −47.20% |
| w105 | 9.092442 | 9.179443 | −49.18% |
| w108 | 9.227037 | 9.436401 | −48.43% |

All 64 requests came from separate Firefox content processes. Each of
792 numeric posts passed live and offline checks, the raw output was
identical within each case and CPU7 stayed idle. W105 lowered CPU and
outer wall on all eight cases vs g0. It beat w25 on seven for CPU with
a 3.75% aggregate reduction. Omitting each case in turn gave reductions
between 3.48% and 3.96%. These results indicate transfer across two
browser implementations on one AMD host. The full workload and other
hardware need independent measurement.

W105 also passed 278 native library tests and 271 tests compiled directly
to WASM. The latter left out the same five unwind-only and seven unsupported
tests as the earlier module. Test and build evidence is in
`browser/unit/s105a`, `browser/logs/native273` and `browser/builds/w105`.


### Persistent Chromium workers

A browser worker that serves successive requests can finish compiling its
hottest functions before most of the searches. This experiment measures
that case separately. Each image gets its own Chromium, page, renderer,
dedicated worker, compiled module and WASM instance. A modified test
worker destroys the engine at each quit and creates a fresh engine on
the next command. It counts creations. The collector checks the ordinal
at every quit, verifies the same renderer PID and worker TID throughout
each series, moves the active renderer to CPU6 and returns it to CPU0
between requests. The application worker in the repository is unchanged.

The `resident02` screen used profiles 01, 08, 12, 17, 22, 37 and 47,
one excluded request and three measured repetitions per case. The
fresh-worker screen `compiler05` used the same cases with a single
measured repetition. Each relative change uses its own control.

| Build | Fresh CPU vs w25 | Persistent CPU seconds | Persistent CPU vs w25 | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| w25 | control | 5.122153 | control | — |
| w25p, IR profile | +3.62% | 4.899203 | −4.35% | 21/21 |
| w25o2, optimization level 2 | −0.29% | 5.171858 | +0.97% | 8/21 |
| w105, source changes | — | 4.935201 | −3.65% | 20/21 |

The pair counts refer to CPU time for persistent workers. All 112
requests and 1,184 numeric posts passed both replay checks and matched
raw output. All 224 fresh requests and 2,368 posts also passed. Sibling
CPU7 was idle in both runs. The reversal for the trained image warrants
checking both lifetimes on future compiler trials.

The freestanding profile build uses LLVM 19 instrumentation without a
linked profiling runtime. The collector validates instrumented counter
ownership and reads the counters after each request. The profile writer
checks the merged result against each original vector of accumulated
counts. In w25i the 373 records held 6,098 counters. The training set
contains all 54 profiles, including this screen. Only separate workloads
can test how well the result generalizes. See
`browser/notes/wasm-pgo-results.md` and
`browser/tools/{instrument,collect-profile,write-prof,use-prof}`.
The persistent samples use `browser/tools/steady/run` and the independent
audit is `browser/tools/steady/verify.py`.

### W105 performance and verification

W105 and the trained native build p276 share the same engine sources.
The browser build measured in chromium03 has SHA256
`a2035c6659e1b09e317446395beecc4f0d00a71e5f4d906d1250aff0556325a4`.
Rebuilding into a separate Cargo target under the same source path
reproduced the module byte for byte. The staged pair for the mandatory
checks uses those exact ordinary bytes and a separate diagnostic built
from the same inputs. It passed 115 files and 7,673 cases in Chromium.

| Fresh-worker chromium03 | g0 | w105 | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| Renderer CPU seconds | 104.929610 | 54.446213 | −48.11% | 162/162 |
| Outer wall seconds | 105.049354 | 54.574035 | −48.05% | 162/162 |

All 432 requests used separate renderers. All 4,992 numeric posts
passed the live and offline checks. The complete output matched byte
for byte within each case and CPU7 had zero busy ticks. Dropping one
case at a time gave 47.91% to 48.39% less CPU. The independent records
are under `browser/runs/chromium03`.

For a second persistent-worker screen we trained an additional image
w105p from the same source using counters from the 54 workloads.
The validated profile in `browser/training/pgo105a/raw01` contained
374 functions and 6,098 counters. The resulting image SHA256 is
`ad04eea8f3f9f51ec2c00c5a5fca61233c0b1483a514d8e1f270f9b5f7bac676`.

| Persistent-worker resident03 | Renderer CPU seconds | Outer wall seconds | CPU vs g0 |
| --- | ---: | ---: | ---: |
| g0 | 10.295938 | 10.302611 | control |
| w25 | 5.117977 | 5.127698 | −50.29% |
| w25p | 4.838914 | 4.846260 | −53.00% |
| w105 | 4.927356 | 4.937281 | −52.14% |
| w105p | 4.635422 | 4.643400 | −54.98% |

Resident03 used the seven profiles and repetition counts of resident02.
W105p used 5.92% less CPU than w105 and won all seven case medians and
19/21 pairs. All 140 requests and 1,480 numeric posts passed. The
profiles overlap the training set. The separate fresh-worker result
above applies to the ordinary untrained w105.

The exact w105 bytes passed the Node adapter's independent 12-game
replay (632 searches), continuous switching, command and persistence
seed controls, and eight interruption sessions in `game105a`. This
exercises the ordinary engine. The diagnostic is a separate build.
These checks cover the local pre-gate. The external full gate remains
outside this study.

The checked `bundles/w105.tar.gz` archive has SHA256
`f5693119686e2e2bab31b4963cd2ac5a437fcad8f2968c766f92a291ffbcb8d4`.
It contains the ordinary and diagnostic images, source, unit evidence,
worker screens, Chromium confirmation, local gameplay records and
tooling. Its separate `profile-experiment` directory contains the
instrumented and trained images, the profile and the training records.
The recorded outer and per-file checksums passed.

### Trained WASM in two browsers

The same-source w105p compiler experiment has different effects in
different worker lifetimes. The fresh-worker Chromium screen `screen07`
showed a 1.76% CPU increase over w105. The trained module was faster
on only one of seven cases there. That early screen has a single
measured observation per case.

For workers serving multiple requests, Firefox ESR `fsteady02` repeated
the Chromium `resident03` cases with one excluded warmup per case and
three measured samples. Each variant used a distinct browser process
and profile. Each request used a fresh engine handle in the same worker
and instance. The active browser ran on CPU6, with inactive browsers on
CPU0. The Firefox numbers use the identified content process. For both
browser runs, 140 requests and 1,480 numeric posts passed raw output and
replay checks. See `browser/notes/fsteady.md` for attribution controls.

| Browser, warm module | g0 CPU | w105 CPU | w105p CPU | w105p vs w105 | Lower CPU pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium | 10.295938 | 4.927356 | 4.635422 | −5.92% | 19/21 |
| Firefox ESR | 11.31773 | 5.428653 | 5.15692 | −5.01% | 21/21 |

Both browsers ran on the same AMD host. The agreement in direction
supports transfer across JS engines. ARM hardware remains unmeasured.

### Independent games in Chromium

For a different workload, `match03` ran all 12 independent games with
the repository's ordinary browser worker and the diagnostic seed flag.
The benchmark page changed only the engine flags from 2 to 1. A fresh
renderer, worker, instance and engine started each game. These remained
live between moves, including changes of personality. Variant order
alternated by game. The controller measured each go-to-move interval,
checked all command statuses and recorded every stream. The independent
Python pass reconstructed every post and search, checked raw stream
hashes against the first-main archive, verified thread affinities and
CPU clock deltas, then recomputed the results. The figures sum one
paired run per game. There were no excluded warmup moves.

| Family | Searches per build | w105 CPU seconds | w105p CPU seconds | Change |
| --- | ---: | ---: | ---: | ---: |
| Main | 197 | 135.815385 | 128.097165 | −5.68% |
| Openings | 120 | 142.054388 | 135.087653 | −4.90% |
| Switching | 315 | 216.577204 | 202.979309 | −6.28% |
| All | 632 | 494.446976 | 466.164126 | −5.72% |

The trained image used less CPU in 12/12 games and 576/632 individual
searches. Total outer wall fell from 495.069283 to 466.738403 seconds.
Summing only the first search in each game gave 0.62% less CPU. Later
searches used 5.86% less CPU in aggregate. All 1,264 searches and
11,602 numeric posts matched, including score, work, principal variation
and selected move. The seed traces also matched. CPU7 stayed idle.

This measures renderer CPU during searches. It excludes setup commands,
initialization, worker creation, and transport outside the search window.
The game workload is separate from the profile training pass. The raw
evidence is `browser/runs/match03` under the campaign directory. Use
`browser/tools/realgames/run match03 --verify` there to rerun the
independent audit with the original pinned tools. The first one-game
pilot was rejected due to integer keys round-tripping to JSON strings
in its summary. Both the repeat pilot and the full comparison used
string keys and passed offline verification.

### How much survives without SIMD

In `scalar01` the three scalar images used `-simd128,+bulk-memory`
and disassembly showed no SIMD instructions. Matched Chromium screens
used profiles 01, 08, 12, 17, 22, 37 and 47 with fresh renderers, one
excluded pass and one measured pass. All 84 requests and 888 numeric
posts matched. CPU7 had zero busy ticks.

| Source | Scalar CPU seconds | SIMD enabled CPU seconds |
| --- | ---: | ---: |
| g0 | 10.77912 | 10.80950 |
| p237 | 7.87005 | 7.85951 |
| w105 | 7.23465 | 5.48199 |

Scalar w105 used 32.88% less CPU than scalar g0, with a reduction in
every case. Enabling SIMD on w105 saved a further 24.23% relative to
its scalar build. The first comparison captures the benefit on the
WASM scalar path. Both measurements use V8 on the same x86 host.
They cannot predict the gain on ARM or the cost of translating
individual vector instructions there. The sample is too small to
resolve the small within-row differences for g0 or p237.

## W253 and the second compiler

This experiment changes two calculations on a validated search path.
First, the Influence producer supplies the eight bits of each final byte
for all 64 squares before the transpose. The Activity consumer prices
whole sets of squares with Boolean operations and population counts.
White and Black use the two halves of a 128-bit vector on SIMD WASM.
The bit planes describe the final wrapping bytes, including carries.
Existing map entries retain their ordinary byte-based path, even if a
caller supplied a map unrelated to the board.

Second, tactical generation retains the geometry needed to decide check
and legality for selected moves from an initially safe king. A nonking
move that fills its destination can open a line to the stationary king
only through its source. The search checks the first blocker on that
line. En passant and king moves retain their complete checks. The
shortcut requires trusted geometry and a nonchecked parent. It does
not reorder moves or skip the search work charges. The private notes
`review253-q.md`, `review253-routing.md` and `review253-math.md`
record the review scope and boundary cases.

### Training and reproducibility

The second compiler is Debian Rust and Cargo 1.99.1, LLVM and LLD 22.1.8.
The toolchain was extracted locally from packages checked against the
machine's Debian package metadata. `browser/rust99` retains the package
selection, checksums and tool digests. The original compiler remains in
place. Each source has an ordinary control, a counter build and a
consumer build with a separately trained profile. The generation-only
switch for freestanding instrumentation remains necessary. LLVM 22
does not register its data records through imports. The training build
exports the raw version and the six section bounds instead. The writer
checks these against the linker map and pristine memory. The independent
reader parses the data and globals in the module, reconstructs the
counters, checks the release replays and re-creates the indexed profile.

W253 produced 367 functions and 6,347 edge counters in 54 training cases.
The CPU measurements of those cases are in-sample. The separate 12-game
measurement below never enters the profile. The measured module
`w253r99p` has SHA-256
`18188e8ccbf07ceaf024986c656457bd3b36256569a6a1b03a2fcbd51c1d1215`.
It is 2,684,418 bytes with debug information.

The local [rebuild tool](rebuild.py) takes a trusted build directory
and a new output path. It uses the recorded source root and profile
paths on Vic and creates a fresh target. Run from the campaign
directory with the original files in place. The commands rebuild code
only. No searches or campaign processes start.

```sh
tool="$HOME/rook/experiments/astra-wasm/rebuild.py"
tc="$PWD/browser/rust99/root/usr"
taskset -c 0-5,8-13 env PATH="$tc/bin:$PATH" RUSTC="$tc/bin/rustc" \
  LD_LIBRARY_PATH="$tc/lib/x86_64-linux-gnu:$tc/lib/llvm-22/lib" \
  python3 "$tool" browser/builds/w253r99p browser/rebuilds/w253r99p-repeat
```

For the ordinary control use `w253r99` with `--diagnostic` and another
fresh path. For `w105p` use the system toolchain without the environment
overrides. All three rebuilt modules matched the measured bytes on Vic.
The campaign's `browser/tools/check-profile-99` verified the trained
chain independently. The staged diagnostic is an untrained build from
the same frozen source and compiler. The measured trained worker and
that diagnostic passed all 115 files and 7,673 mandatory cases in
Chromium 145.0.7632.6. The direct WASM test export ran 280 tests from
the matching source with the untrained flags, with five unwind-only
tests skipped and seven inapplicable exports excluded. The trained
worker passed the local game, continuity, seed and interruption checks
in `game253a`. Full external gameplay qualification remains outstanding.

### Matched compiler comparisons

The initial seven-case Chromium screens used one measured repetition
per case. W253 used 3.32% less CPU than w105 in the untrained warm
comparison on Rust 1.99.1. With both builds trained on that compiler,
it used 5.30% less in warm workers and 6.25% less in fresh workers.
Only the source and corresponding profile changed within each pair.

For confirmation on eight other positions, `resident26` and
`fsteady03` used profiles 02, 04, 09, 16, 28, 39, 46 and 50, with
one warmup and three measured repetitions. Each browser matched all
128 streams and 1,584 posts across four variants. The fourth entry,
w266, adds a table layout and a ray lookup to w253. It used 6.43747
CPU seconds in Chromium and 7.23750 in Firefox. W253 was faster in
aggregate with less source complexity.

| Warm worker | w105p Rust 1.85 | w105r99p Rust 1.99 | w253r99p Rust 1.99 | Source change on 1.99 |
| --- | ---: | ---: | ---: | ---: |
| Chromium CPU seconds | 6.96252 | 6.77242 | 6.41448 | −5.29% |
| Firefox ESR CPU seconds | 7.89985 | 7.54480 | 7.16512 | −5.03% |

The medians for w253r99p were lower than those for w105r99p on all
eight positions in each browser. Both ran on this AMD VM.

### Fresh Chromium against the original

`chromium04` compares g0 built with Rust 1.85.1 to w253r99p on Rust
1.99.1. It includes the source, compiler and profile changes together.
The figures are sums of the per-case medians over all 54 cases. Each
of 432 requests received a distinct renderer. All raw outputs and
4,992 numeric posts matched. Sibling 7 recorded zero busy ticks.

| Metric | g0 | w253r99p | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| Renderer CPU seconds | 105.124594 | 50.656523 | −51.81% | 158/162 |
| Outer wall seconds | 105.221046 | 50.771006 | −51.75% | 158/162 |

CPU and wall medians fell on 53 of 54 cases. Profile 03 increased from
129.73 to 139.90 ms of renderer CPU. Profile 12 was close at 124.92
and 123.58 ms. Short searches can be sensitive to browser compilation
during the measured interval.

### Independent Chromium games with a persistent worker per game

`match04` compares the two trained builds using the same paired
method as match03. All 12 games used less CPU. The independently
audited streams matched across 1,264 searches and 11,602 posts.
CPU7 recorded zero busy ticks. First searches used 6.37% less CPU
in aggregate and later searches used 7.81% less.

| Group | w105p CPU seconds | w253r99p CPU seconds | Change |
| --- | ---: | ---: | ---: |
| Main | 126.237948 | 117.276810 | −7.10% |
| Openings | 133.381088 | 121.885875 | −8.62% |
| Switching | 202.540319 | 187.087664 | −7.63% |
| All | 462.159355 | 426.250348 | −7.77% |

CPU fell on 589/632 individual moves. Wall time fell on 581/632 and
from 462.754801 to 426.828868 seconds overall. These figures reflect
one paired run per game. The held-out games support the combination
of changes. They do not identify one compiler or source change as
the cause of the entire gain.

The independently rechecked archive `bundles/w253r99p.tar.gz` preserves
the standalone image, sources, training evidence, measurements and
local verification. Its SHA-256 is
`a86c08cdc9bfc062a6213dd254d2270da0aeb78cbb1cdd98dce23b357def6070`.

## Shared source w351

The [native p294 executable](../astra-native/README.md#eighth-confirmation-p294)
and the w351 worker use identical engine sources. Both use the tactical
king-safety optimization from w253. SIMD128 WebAssembly keeps normalized
bit planes while building a fresh Influence map. Other targets consume
the byte map directly. A supplied map always retains its own numerical
values. Additional tests exercise wrapping carries and the supplied-map
route.

W351 used a fresh 54-case profile with 367 functions and 6,346 edge
counters on Rust 1.99.1. The matching untrained diagnostic and the
trained worker both rebuilt byte-for-byte on Vic with the recipe above,
using `w351r99` and `w351r99p`. The pair passed all 115 mandatory files
and 7,673 cases. The untrained direct WASM test build passed 280 tests
with five unwind-only tests skipped and seven exports excluded.

| Artifact | SHA256 |
| --- | --- |
| w351r99p/rook.wasm | `71599a1dee3d1fcd7779528d6be003eb8dee0f1b92af10d3d1428213ffa91012` |
| w351r99p/wasm.profdata | `0a3dd863db35cf96afb3d9e5d6b94336be6bcf8c1c93ebc2afba194ed8201abe` |

### Persistent workers on eight positions

The four-way runs `resident31` and `fsteady04` repeated the eight-position
method above. Each verified 128 requests and 1,584 posts including a
second source split, w350. All three builds below used Rust 1.99.1
and their own profiles. The small differences between w253 and w351
do not establish a reliable browser advantage for either one.

| CPU seconds | w105r99p | w253r99p | w351r99p | w351 vs w253 |
| --- | ---: | ---: | ---: | ---: |
| Chromium | 6.82515 | 6.41773 | 6.42932 | +0.18% |
| Firefox ESR | 7.57218 | 7.17778 | 7.20528 | +0.38% |

### Fresh Chromium workers on 54 positions

In `chromium05`, g0 used Rust 1.85.1 and w351r99p used Rust 1.99.1 with
its own training profile. This comparison includes the combined effect
of the compiler, profile and source changes. All 432 distinct renderers
matched the expected streams with 4,992 numeric posts. Each public
position contributes its median over three timed repetitions, excluding
one warmup. Sibling CPU7 recorded zero busy ticks.

| Metric | g0 | w351r99p | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| Renderer CPU seconds | 105.524540 | 50.836165 | −51.83% | 156/162 |
| Outer wall seconds | 105.640229 | 50.947191 | −51.77% | 156/162 |

CPU and wall medians fell on 52 of 54 positions. The two shortest
g0 searches went in the other direction. Profile 03 rose from 133.06
to 141.01 ms of CPU and profile 12 from 114.79 to 130.08 ms.
The medians of the within-position CPU range divided by the position
median were 1.44% for g0 and 1.07% for w351r99p. Timing includes any
renderer compilation during search. These results describe one AMD VM.

The exact trained image passed the 12-game local check, seed controls,
continuity and eight interruption sessions under the Node host in
`game351a`. Its digest matched the worker tested in Chromium. This
behavioral run supplies no timing data. The external qualification
remains open.

The checked `bundles/w351r99p.tar.gz` archive has SHA256
`24932866729c4523c9661430aca6f980233fe4906eae003aa5632e46f17d23bd`.
The file index, training chain and profile reconstruction passed on
recheck. After adoption the engine source matched both this worker
and p294 exactly.

## Shared source w487

The next round targeted the cost of a search in a persistent worker
and the slower short requests in fresh workers. The candidate uses
the same engine sources as the [p306 native build](../astra-native/README.md#ninth-confirmation-p306).

### What changed

* The diagonal attack table indexes both diagonals at once. For each
  source, mask the 5 to 9 interior blockers, multiply by a constant
  and shift. The constructor checks every subset and rejects a collision.
  Endpoint occupancy cannot change the reachable prefix. Ranks and files
  use separate six-bit lookups so callers can use different blockers on
  each axis. The tables add 41 KiB of diagonal and 64 KiB of orthogonal
  results. The same geometry serves Influence, Activity, physical attack
  queries and several move generators. Source order and move order still
  come from the callers. The calculation works on scalar u64 values.
* The coherent pawn evaluator constructs packed descriptors directly
  on a cache miss. File fills classify whole sets and the chronological
  pawn list supplies the original descriptor order. Cache hits still
  use the retained descriptors, even for a zero or stale key. Piece
  scoring skips groups whose sources have no nonzero contribution.
* Population counts calculate bishop penalties and bit masks test
  opening patterns. SIMD128 workers compute paired central-file scores
  directly from the two supplied byte rows. The native target retains
  the packed scalar central calculation.
* WebAssembly builds keep seven functions out of large hot callers.
  These cover late endgame adjustment, the first ordinary move, two
  threat tests, noncheck tactical generation and two pawn terms.
  Keeping the endgame logic separate removed about 5,800 repeated
  bytes per caller at three sites in an earlier build. These boundaries
  preserve the original order of calls and the accounting for search work.

The private notes `influence7.md`, `pawns6.md`, `positional7.md` and
`endgame-layout.md` record the derivations and experiments. The two
`review372-*` and two `review477-*` notes cover geometry, move order,
supplied profiles, cache behavior and arithmetic. Directed and randomized
differential tests include every relevant diagonal occupancy, independently
blocked rook axes, stale pawn descriptors and raw byte profiles.

### Selecting the browser layout

With Rust 1.99.1 and a fresh profile per source, w372 introduces the
sliding attacks, w475 adds the pawn changes and w476 instead adds the
positional changes. W477 combines all three. W487 adds the seven
WebAssembly inlining limits to w477. Each screen checked the released
streams and the idle sibling. CPU seconds are sums of per-position medians.

| Warm worker | w351 | w372 | w475 | w476 | w477 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium, 7 positions, resident50 | 4.24850 | 4.15251 | 4.06363 | 4.08865 | 4.02582 |
| Firefox ESR, 8 positions, fsteady08 | 7.16925 | 7.08566 | 6.91258 | 6.91987 | 6.76451 |

| Worker and run | w351 | w477 | w487 | w487 vs w351 |
| --- | ---: | ---: | ---: | ---: |
| Warm Chromium, resident51 | 6.43484 | 6.00942 | 6.08178 | −5.49% |
| Warm Firefox ESR, fsteady09 | 4.73106 | 4.52728 | 4.50132 | −4.86% |
| Fresh Chromium, screen20 | 5.20672 | 4.99103 | 4.72616 | −9.23% |
| Fresh Chromium, short06 | 1.31405 | 1.30844 | 1.11660 | −15.03% |

The seven positions were 01, 08, 12, 17, 22, 37 and 47. The eight were
02, 04, 09, 16, 28, 39, 46 and 50. Resident51 used the eight and
fsteady09 and screen20 used the seven. Short06 used 03, 12, 15, 18,
29 and 39. Screen20 used one measured repetition. The others used three
after an excluded warmup. All positions overlap training. W487 gave up
1.20% against w477 on the warm Chromium set. It brought the fresh
03 and 12 CPU times down to 108.27 and 101.03 ms, below g0's 128.58
and 114.40 ms in that comparison. This tradeoff motivated selection.

### Build and tests

Use the w253 rebuild instructions with `w487r99p` and `w487r99`.
The new 54-position profile records 366 functions and 6,380 edge
counters. A clean rebuild reproduced the ordinary worker and separate
untrained diagnostic byte-for-byte. Together they passed 115 mandatory
files with 7,673 cases in Chromium 145.0.7632.6. The direct untrained
WASM suite passed 290 tests, skipped five and excluded seven exports.

| Artifact | SHA256 |
| --- | --- |
| w487r99p/rook.wasm | `cc9ca03722067814c05ed7de70b570e0ce4f02ab169a23ac33c35c4cee6782e4` |
| w487r99p/wasm.profdata | `6d676b7682d5f8941a85c48d0839976cf92bea09da84ab600feb1ec4c0420e5c` |

### Fresh Chromium workers on all 54 positions

In `chromium487a`, the original g0 build used Rust 1.85.1 and w487r99p
used Rust 1.99.1 with its own profile. The comparison covers the
combined changes. Each image used 54 distinct renderers per round,
with one excluded warmup and three measured rounds. CPU7 recorded zero
busy ticks. All 432 streams and 4,992 posts matched. CPU and wall time
were lower on every measured pair.

| Metric | g0 | w487r99p | Change | Lower pairs |
| --- | ---: | ---: | ---: | ---: |
| Renderer CPU seconds | 103.913485 | 46.093565 | −55.64% | 162/162 |
| Outer wall seconds | 104.014813 | 46.207408 | −55.58% | 162/162 |

The CPU reduction ranged from 11.94% to 61.76% across positions.
The three round reductions were 55.61%, 55.51% and 55.65%. Profile 03
went from 129.50 to 106.24 ms and profile 12 from 112.77 to 99.30 ms.
Both short positions had regressed in the earlier w351 run.

### Resident workers on all 54 positions

Each browser kept a worker alive per image and opened a new engine
handle on each request. The 54 positions overlap profile training.
Each comparison excluded the first round and used the median of the
next three for each position. CPU and wall seconds cover search
requests. The two runs were `resident54487a` and `fsteady54487a`.

| Browser and metric | g0 | w351r99p | w487r99p | Change vs g0 | Change vs w351 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium CPU | 99.852703 | 42.458717 | 40.420934 | −59.52% | −4.80% |
| Chromium wall | 99.916233 | 42.511135 | 40.475318 | −59.49% | −4.79% |
| Firefox ESR CPU | 108.488250 | 47.257105 | 44.535437 | −58.95% | −5.76% |
| Firefox ESR wall | 108.594378 | 47.369917 | 44.640794 | −58.89% | −5.76% |

Against g0, w487 lowered CPU and wall on all 162 measured pairs in each
browser. Against w351 it lowered median CPU on 53 of 54 positions in
Chromium and 52 of 54 in Firefox. The exceptions added 0.98 ms on 39
in Chromium and 0.25 and 0.09 ms on 08 and 12 in Firefox. Dropping any
single position left an aggregate CPU reduction of at least 4.69% in
Chromium and 5.64% in Firefox against w351. In each browser all 648
streams matched byte for byte, all 7,488 posts passed replay checks,
and the sibling recorded zero busy ticks.

The ordinary module also passed `game487a`, the local Chromium seed
command, seed persistence, wire8, continuity and 12-game checks.

### Twelve games outside profile training

`match487a` ran one pass per build with the ordinary worker and the seed
command enabled. Each game used its own renderer and carried state across
moves. Order rotated across games. Each build handled 632 searches with
5,801 numeric posts. A separate verification reconstructed the schedule,
rechecked stream hashes and expected moves, and checked process clocks
and placement. CPU7 stayed idle. Use `browser/tools/realgames/run match487a
--verify` for the saved run and `browser/tools/game-deltas match487a` for
the paired analysis in the experiment directory.

| Metric in seconds | g0 | w351r99p | w487r99p |
| --- | ---: | ---: | ---: |
| Total renderer CPU | 1001.510785 | 425.498251 | 407.938126 |
| Total outer wall | 1002.113252 | 426.088591 | 408.502304 |
| Median search wall | 1.372053 | 0.589841 | 0.566723 |
| 95th percentile wall | 4.232594 | 1.790376 | 1.733815 |
| 99th percentile wall | 6.437138 | 2.670698 | 2.536440 |
| Maximum search wall | 10.809047 | 4.300172 | 4.145575 |

W487 lowered total CPU by 59.27% against g0 and 4.13% against w351.
It lowered CPU in every game against both controls. Individual searches
varied. CPU fell on 620 of 632 moves against g0 and 561 against w351.
The largest increases were 0.28 and 13.53 ms respectively. Removing any
one game left a reduction of 59.06–59.67% against g0 and 3.86–4.86%
against w351. The tail values use nearest ranks over all moves. These
figures describe this fixture on one AMD host. They measure search
requests and exclude startup and delivery.

The verified local comparison archive `bundles/w487r99p.tar.gz` has
SHA256 `bcc5e85655cb88d60e9607a23296c7ff3cb135d24db06c177b4f9dbe557e1304`.
Its index lists the runs, including both resident browsers and the games.

### JavaScriptCore shell cross-check

The separate `jsc54487a` comparison used the same three WebAssembly
images in the JavaScriptCoreGTK 2.54.5 shell on Linux x86-64. The shell
loaded the repository runtime with ASCII-only text adapters. Each
image retained one process and one module instance and created a new
handle per position. Clocks covered synchronous search, including
command dispatch and completion over pipes. These figures describe
the shell on this host. Safari and ARM remain unmeasured.

| Sum of 54 medians in seconds | g0 | w351r99p | w487r99p |
| --- | ---: | ---: | ---: |
| Process CPU | 98.750148 | 48.242257 | 45.515300 |
| Outer wall | 98.771380 | 48.258272 | 45.529363 |

CPU fell by 53.91% against g0 and 5.65% against w351. W487 lowered
all 162 measured CPU and wall pairs against g0 and 50 of 54 position
CPU medians against w351. Each image had one warmup and three measured
rounds. All 648 streams matched, including 7,488 numeric posts. The
separate verifier checked exact output, monotonic process clocks,
CPU6 thread affinity, idle CPU7, process exits and all aggregates.
The shell packages were extracted locally. Their hashes and the
runtime, tool, image and oracle pins are in the campaign directory.

From the campaign directory, use a new label for each comparison.

```sh
REPS=3 taskset -c 0 browser/tools/jsc-run jsc-repeat g0 w351r99p w487r99p
browser/tools/trends jsc-repeat:w351r99p
python3 browser/tools/jsc-verify.py "$PWD/browser/runs/jsc-repeat"
```

## Shared source w581

The w581r99p module and the [p312 native build](../astra-native/README.md#tenth-confirmation-p312)
use the same engine sources. Both start from w487. Rust 1.99.1 and each
image's own edge profile are the same recipe as in the preceding study.

### Reusing part of an evaluation

Revisiting a position can involve a different pawn-cache entry, retained
score, check status or search history. Storing a complete answer required
comparing and copying a substantial amount of state. In seven-position
Chromium screening on untrained images, three exact full-result tables
used 0.98%, 1.33% and 3.06% more CPU than w487. In the JavaScriptCore
shell all three also cost more on an alternate set.

The selected change caches only the activity, shelter and center terms.
A fingerprint picks one of 4,096 rows. All four 64-bit board planes,
including color, and the material score must agree. The validated board
determines the piece counts and phase. Contributions within a piece kind
are additive or combined by set union. Each row also records the exact
activity query charge and per-side activity scores for tempo. New root
parameters clear the rows. The ordinary evaluator requests 256 KiB of
additional storage. If reservation fails, evaluation proceeds uncached.

Each call still selects the current pawn descriptors and computes pawn
terms, progress, patterns, tempo, retained scores and endgame finishing.
Only a freshly generated map from a coherent search can use the rows.
The SIMD worker can also extract scoring planes from supplied profile
bytes. In that case those bytes remain authoritative and the call
bypasses the rows. Fresh and supplied inputs share the evaluation code.
The tests cover fingerprint collisions, reordered inventories, changed
check status, pawn-cache eviction, root rebinding and arbitrary byte maps.

### Other changes from w487

* Compare old and current attack profiles 16 bytes at a time. Compute
  pressure changes on the king ring and reuse the nonzero mask to find
  supported targets. Both gates retain the original order and query
  counts. The edge-pawn tests include a blocked promotion with a target
  across the file boundary.
* Read the king from the maintained planes in paths where the position
  has already been validated. Untrusted inputs retain the typed list
  lookup.
* Emit the ordered move templates eight lanes at a time on WASM SIMD.
  Only the committed prefix is visible to search. Bounds tests exercise
  pinned pieces, list reuse and special moves.

### Candidate selection

All changes below compare against w487r99p, with fresh profiles for the
competing sources. The tests overlap training. Each row uses the same
positions for all builds. W574 omits the placement cache. W564 uses
separate specializations for fresh maps and supplied maps. W581 shares
the code and w587 additionally aligns cache entries to 64 bytes.

| Search CPU change | w574 | w564 | w581 | w587 |
| --- | ---: | ---: | ---: | ---: |
| Chromium resident, resident66 | −3.54% | −3.90% | −4.16% | −4.73% |
| Firefox ESR resident, fsteady11 | −3.73% | −4.59% | −4.75% | −3.88% |
| JavaScriptCore shell, jsc04 | −3.71% | −5.44% | −4.95% | −5.96% |
| Chromium fresh, screen22 | −4.22% | −3.80% | −4.69% | −4.48% |
| Chromium fresh, short09 | −1.01% | +0.08% | −0.63% | −0.96% |

Resident66 used the seven positions from resident50. Fsteady11, jsc04
and screen22 used the eight from fsteady08. Short09 used the six from
short06. Screen22 used one measured repetition, the others three.
W581 led Firefox, the longer fresh Chromium set and the matching native
screen. Short09 was mixed, with three of six CPU medians lower. The
smallest differences deserve little weight.

### Rebuilding w581

Use the w253 procedure with `w581r99p` and `w581r99`. Training collected
369 functions and 6,411 edge counters across the same 54 positions.

| Artifact | SHA256 |
| --- | --- |
| w581r99p/rook.wasm | `e05b24b7f9270053935d6318010f00fa303a820e7b92278fc7d6ed23f0f083b2` |
| w581r99p/wasm.profdata | `bf898d76e53f5d27339331f5216a02ca463ca0add5a8ff6f37771014dc3959d5` |

The clean rebuild matched the ordinary and separate untrained diagnostic
modules byte for byte. Chromium passed all 7,673 mandatory cases in
115 files. The direct WASM suite passed 298 tests with five skipped
and seven excluded. The ordinary worker passed the local seed,
persistence, wire8, continuity and 12-game checks in `game581a`.

### Fresh Chromium workers on all 54 positions

`chromium581a` used the original build and w581r99p with the same
worker boundary as `chromium487a`. Each position had a warmup and
three measured rounds. All 432 streams and 4,992 posts matched. The
sibling recorded zero busy ticks. CPU and wall time fell in all 162
measured pairs. Profile 03 improved from 129.65 to 109.15 ms of CPU
and profile 12 from 115.22 to 102.65 ms.

| Metric | g0 | w581r99p | Change |
| --- | ---: | ---: | ---: |
| Renderer CPU seconds | 103.978227 | 44.344562 | −57.35% |
| Outer wall seconds | 104.117557 | 44.466940 | −57.29% |

### Repeated searches on all 54 positions

`resident54581a` and `fsteady54581a` compared three images, each with
one excluded warmup and three measured runs per position. Each browser
verified 648 matching streams and 7,488 posts with zero sibling busy
ticks. W581 beat both references on every position's CPU and wall
median. All 162 individual pairs were lower against g0 on both metrics.

| Browser and seconds | g0 | w487r99p | w581r99p | Change vs g0 | Change vs w487 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium CPU | 99.414508 | 40.708339 | 38.944368 | −60.83% | −4.33% |
| Chromium wall | 99.482754 | 40.764788 | 39.003008 | −60.79% | −4.32% |
| Firefox ESR CPU | 108.797577 | 44.622988 | 42.613438 | −60.83% | −4.50% |
| Firefox ESR wall | 108.907790 | 44.722828 | 42.720258 | −60.77% | −4.48% |

Against w487, 158 of 162 CPU pairs and 156 wall pairs improved in
Chromium. In Firefox 161 CPU pairs and 160 wall pairs improved.

### Game timing outside training

`match581a` used the same once-per-game procedure as `match487a`.
The independent check confirmed 1,896 searches, 17,403 numeric posts,
pinned input and output streams, CPU placement and a quiet sibling.

| Seconds | g0 | w487r99p | w581r99p |
| --- | ---: | ---: | ---: |
| Total renderer CPU | 999.840554 | 406.175943 | 391.305475 |
| Total outer wall | 1000.451127 | 406.772557 | 391.874778 |
| Median search wall | 1.366785 | 0.560888 | 0.535091 |
| 95th percentile wall | 4.233701 | 1.707784 | 1.619948 |
| 99th percentile wall | 6.430800 | 2.549847 | 2.448268 |
| Maximum search wall | 10.784466 | 4.143260 | 3.912751 |

All 12 game totals improved against both controls. W581 lowered CPU
by 60.86% against g0 and by 3.66% against w487. Removing any one game
left a 3.48–3.93% CPU gain against w487. Search wall improved on 617
of 632 moves against g0 and 556 against w487. The largest increases in
wall time were 2.59 and 22.75 ms respectively. These figures cover the
same AMD host and the local fixtures. They do not establish mobile
performance, energy consumption or external gameplay qualification.

The verified comparison archive `bundles/w581r99p.tar.gz` has SHA256
`e98ed6e9ba93695fb0ceed38939f6b5d17b2d14a247a89938246bb1ae3238365`.

### Independent JavaScriptCore shell comparison

The separate `jsc54581a` run used the same JavaScriptCoreGTK procedure
as `jsc54487a`. Across all 54 positions the CPU totals in seconds were
98.483775 for g0, 45.574482 for w487 and 43.167364 for w581. W581 used
56.17% less CPU than g0 and 5.28% less than w487. All 162 CPU and wall
pairs improved over g0. CPU medians improved on 52 of 54 positions
against w487. The offline checks verified 648 matching requests and
7,488 posts. This Linux shell run is separate from the browser archive.

## Shared source w724

W724 and [native p351](../astra-native/README.md#eleventh-confirmation-p351)
use the same source. The implementation separates validated search
paths from the fallback at entry. Both paths use the same Rust
control flow. The compiler can specialize ordinary recursion, tactical
recursion and evaluation for a fixed geometry permission. A root still
has to pass validation. Ordering passes check permission again. Public
subtree calls, observers, error handling and supplied maps retain their
original entry rules.

### Other changes

* The private history stores side, rights, en passant and the halfmove
  clock in one word alongside the primary identity. Repetition compares
  all but the clock. Reversal checks only the relevant rights and en
  passant fields. Public history records retain their existing types.
* On a validated board the maintained tag planes identify the king,
  friendly screening pieces and opposing pawns and rooks on the wing.
  King-ring scoring still uses the actual profile bytes. The scalar
  component and unvalidated routes use the mailbox and lists.
* For two through four tactical moves, paired comparisons rank each
  full move against its original ordinal. This preserves reversed ties
  among preferred moves and stable order in the tail. The parent's
  capture exception can serve the same child. The capture policy only
  needs the moving piece's price when it reaches the support decision.
  The query and work boundaries stay fixed.

The extended tests exercise growth and reuse of history, stale tails,
status and stop commands, valid and invalid roots on one search
object, short tactical orders including promotions, arbitrary profile
bytes and 26,244 single-file blocker patterns. They compare scores,
move order, retained state, search work or public events as appropriate.

### Screening

Runs under `browser/runs` in the campaign directory retain the raw
comparisons. The earlier split search tables, full evaluation caches
and arithmetic changes to influence construction did not show a
consistent advantage. A separate attempt to defer building the map
on an exact pawn-group match improved one Chromium screen by 0.35%
and cost 2.26% in Firefox and 1.58% in the JavaScriptCore shell.
The existing partial evaluator cache remains in use.

The w704 build isolates search specialization. W712 adds the other
three changes described above. These trained comparisons used the same
w581r99p control, with one excluded warmup followed by three measured
rounds except for screen26, which had one measured round. Changes are
in sums of per-position CPU medians. The small screens overlap training.

| Run | Positions | w704 | w712 |
| --- | ---: | ---: | ---: |
| resident83, Chromium | 8 | −1.29% | −2.42% |
| fsteady20, Firefox | 7 | −1.10% | −1.38% |
| jsc11, JavaScriptCore | 7 | −2.03% | −1.33% |
| screen26, fresh Chromium | 7 | −1.80% | −2.02% |
| short13, fresh Chromium | 6 | −3.30% | −2.40% |

W724 adds regression tests to w712. Its separately trained module had
the same 365 function bodies by count and 322,414 aggregate body bytes,
but the function, element and code sections differed. All confirmation
results below use the actual w724 build.

### Rebuilding w724

Follow the w253 instructions with `w724r99p` and `w724r99`. The
54-case profile has 375 functions and 6,606 edge counters. Clean
rebuilds reproduced the trained module and separate untrained
diagnostic. The direct untrained Wasm suite passed 304 tests, skipped
five and excluded seven exports. The mandatory Chromium comparison
passed 115 files and 7,673 cases. The local browser game checks passed.

| Artifact | SHA256 |
| --- | --- |
| w724r99p/rook.wasm | `51c159a2bff90697ac847a4f34f04a6b14f730fe99966e16b3ea5099e6eb1857` |
| w724r99p/wasm.profdata | `9ea40a4fbfbdd86b675de613ec6f14c833ad107e618c5b496143fdbbc47fd9c9` |
| pair724r99p/rook-diag.wasm | `22faa1863ca4f4c58b5a6126e9b477cafb4fce4f656fa15e0246dc0995e1b123` |

### Fresh Chromium workers on all 54 positions

`chromium724a` used the same fresh renderer and worker boundaries as
`chromium581a`. All 432 streams and 4,992 numeric posts matched and
CPU7 stayed idle. CPU and wall time fell in all 162 measured pairs.
Profile 03 used 103.58 ms of CPU against 129.40 ms for g0 and profile
12 used 99.32 ms against 113.00 ms.

| Seconds | g0 | w724r99p | Change |
| --- | ---: | ---: | ---: |
| Renderer CPU | 104.227164 | 43.665353 | −58.11% |
| Outer wall | 104.329414 | 43.758602 | −58.06% |

### Repeated searches on all 54 positions

`resident54724a` and `fsteady54724a` each verified 648 matching streams,
7,488 numeric posts and no sibling busy ticks. Each position and image
had one excluded warmup plus three measured requests. All 162 CPU and
wall pairs improved against g0 in both browsers.

| Browser and seconds | g0 | w581r99p | w724r99p | Change vs g0 | Change vs w581 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium CPU | 100.073059 | 38.989897 | 38.446209 | −61.58% | −1.39% |
| Chromium wall | 100.136740 | 39.045101 | 38.500258 | −61.55% | −1.40% |
| Firefox ESR CPU | 110.080827 | 42.817508 | 42.803101 | −61.12% | −0.03% |
| Firefox ESR wall | 110.198989 | 42.933040 | 42.904802 | −61.07% | −0.07% |

Against w581, Chromium improved in 155 CPU pairs and 156 wall pairs.
The position medians improved in 54 and 53 cases respectively. Firefox
improved in 103 CPU pairs and 101 wall pairs, with 37 lower position
medians on each measure. Treat the Firefox aggregate as flat.

### Game timing outside training

`match724a` replayed the same 12 games once per image, rotating the
order and using an ordinary Chromium worker per game. The independent
check verified 1,896 searches, 17,403 posts, pinned inputs and outputs,
CPU placement and an idle sibling.

| Seconds | g0 | w581r99p | w724r99p |
| --- | ---: | ---: | ---: |
| Total renderer CPU | 1001.128604 | 389.976418 | 384.000374 |
| Total outer wall | 1001.742800 | 390.551830 | 384.556968 |
| Median search wall | 1.367348 | 0.531806 | 0.523533 |
| 95th percentile wall | 4.243925 | 1.617079 | 1.605323 |
| 99th percentile wall | 6.460311 | 2.435970 | 2.414355 |
| Maximum search wall | 10.861305 | 3.898604 | 3.848300 |

All 12 game CPU totals improved against both controls. W724 reduced
CPU by 61.64% relative to g0 and 1.53% relative to w581. Removing each
game in turn left a 1.44–1.59% improvement over w581. Individual
searches varied. Relative to w581, 552 of 632 used less CPU and 555
had lower outer wall time. The largest wall increase was 3.74 ms.

The verified comparison archive `bundles/w724r99p.tar.gz` has SHA256
`da1af61a3a365e3960abab1be76dacf130da7bae64ee6d16741fbdd62e6aeec8`.

### JavaScriptCore cross-check for w724

The separate JavaScriptCoreGTK shell run `jsc54724a` verified all 648
streams and 7,488 numeric posts with a quiet sibling. CPU sums were
98.622312 s for g0, 43.266012 s for w581 and 42.673259 s for w724,
a 56.73% reduction from g0 and 1.37% from w581. All 162 CPU and wall
pairs improved against g0. This used the same AMD machine and Linux
shell procedure as w581. It does not measure Safari or ARM.

## Shared source w850

This study shares the [p352 source](../astra-native/README.md#twelfth-confirmation-p352).
It combines changes in four areas.

* Filter king steps before examining sliders, and reject a pinned
  nonking reply to an independent check. Keep en passant in its
  original place. Compare complete ordered legal lists and the zero,
  one and two-reply paths used in quiescence.
* Use the queen's own reach to find aligned friendly sliders on
  ordinary inventories. Preserve both weaker rook contributions when
  they overlap. Larger inventories take the general arithmetic path.
* On Wasm SIMD, gather the eligible bishop and rook target bytes
  with a swizzle. Calculate direct and extra prices together while
  retaining their separate work counts and pressure marks.
* Share the generated move ranking rules across the complete list,
  early head and pruning paths. Classify loss after removing the
  attacking contribution. Compute extension exceptions once for
  the fixed inventory, including promotion multiplicity.

New controls include pinned pawns with no legal king steps, a
promotion and recapture through each of the four choices, and
captures across the 15-to-16 knight count boundary. Cheap screens
favored a version with an extra 800 KiB straight-ray table in some
positions. The selected combination kept the smaller lookup.

### From trial to verification

Campaign paths below are relative to
`/home/legolas/rook2-experiments/astra-1229`. On Vic the guest
isolation set expanded to 2–15. The timing CPU is still 6 and its
sibling 7 stayed idle. The 54 positions also supplied the training
workload. The 12 games were separate.

The parallel profile lanes ran independent builds and replays on
seven physical cores. Their elapsed times do not enter any comparison.
The winning screen w836 and the fresh serial build w850 have identical
source manifests and 55 matching raw counter images. They use different
paths in the compiler settings. Both the Wasm bytes and the final
profile files differ. Only the serial build appears in the results
below. Its clean rebuild with the recorded settings matched exactly.

### Rebuilding w850

Follow the w253 instructions using `w850r99p` and `w850r99`. The
profile covers 379 functions and 6,731 edge counters. Both the
trained ordinary module and the separate untrained diagnostic
reproduced. The untrained Wasm test harness passed 319 tests,
skipped five and excluded seven exports. Mandatory verification
passed 115 files and 7,673 cases.

| Artifact | SHA256 |
| --- | --- |
| w850r99p/rook.wasm | `a6707ae6e370b89d9365e9d2a7d0f37d5808fbafeb621aed9126203001e4b3a2` |
| w850r99p/wasm.profdata | `f95690aaf2aa5bc91e2b22ddbd82fe4b11f4864890da971fa92f60a7abd691d1` |
| pair850r99p/rook-diag.wasm | `75adcf6239b37e32068a3bc0773ac2b8288772a2c0be79322f762adf21e85bd5` |

### Browser comparisons

Each run used one excluded warmup and three measured requests per
position and image. Each passed the independent stream and oracle
checks on 432 requests and 4,992 numeric posts. CPU7 had zero busy
ticks. These seconds sum the per-position medians. The fresh
comparison includes toolchain and profile changes since g0. The
resident comparisons directly measure the increment over w724r99p.

| Run and control | Control CPU | w850 CPU | CPU change | Lower CPU pairs | Control wall | w850 wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chromium850a, g0 | 103.472771 | 42.096777 | −59.32% | 162/162 | 103.576347 | 42.189413 |
| resident54850a, w724 | 38.181066 | 37.481089 | −1.83% | 111/162 | 38.233939 | 37.535662 |
| fsteady54850a, w724 | 41.978579 | 39.937355 | −4.86% | 162/162 | 42.080595 | 40.040034 |
| jsc54850a, w724 | 42.404464 | 41.490797 | −2.15% | 144/162 | 42.417350 | 41.503717 |

CPU medians improved on 39 of 54 resident Chromium positions, all
54 Firefox ESR positions and 48 JavaScriptCore positions. Omitting
any one position gave CPU reductions of 1.70–2.01%, 4.74–4.98% and
2.06–2.24% respectively. JavaScriptCore ran as the Linux shell.
All results are from the same AMD machine. ARM remains unmeasured.

### Complete games on Chromium

The accepted correctness receipt is `browser/tools/games/results/game850b`.
Both builds passed the focused checks described under p352. A separate
single-thread comparison, `match850a`, ran one fresh Chromium worker per
game and build, preserving the in-game lifetime. Across 24 workers the
verifier reconciled 1,264 searches and 11,602 semantic posts. The
incumbent was w724r99p. Each game ran once per module, so these are
paired observations without a repeated-game variance estimate.

| Metric | w724r99p | w850r99p |
| --- | ---: | ---: |
| Total renderer CPU, seconds | 383.595975 | 369.201619 |
| Total outer wall, seconds | 384.201080 | 369.764992 |
| Median search wall, ms | 522.744 | 504.403 |
| 95th percentile wall, ms | 1615.225 | 1530.108 |
| 99th percentile wall, ms | 2372.123 | 2262.632 |
| Longest search wall, ms | 3843.983 | 3754.321 |

Renderer CPU fell 3.75% in total, 2.73–5.22% per game and
3.63–3.85% on omitting any one game. Of 632 matched searches,
556 had lower CPU and 549 had lower outer wall time. The largest
individual wall increase was 14.36 ms. This experiment measures
engine work in the browser. It does not measure power or UI latency.

Recheck from the campaign directory with
`browser/tools/realgames-vic/run match850a --verify` and
`python3 browser/tools/game-deltas match850a`. The verified archive
`bundles/w850r99p.tar.gz` has SHA256
`4129766144ee3d095d221f11537b3009fd5699c59b714143ea054699acb62f73`.
The external qualification gate remains outstanding.

## Shared source w900

This source matches [native p353](../astra-native/README.md#thirteenth-confirmation-p353).
The change is confined to scoring the selected pawn structure and
its effect on other pieces. Present pawns determine which weak
descriptors contribute a penalty. All retained pawn squares still
affect piece activity, even on a cache collision. A compact table
uses two pressure classes and the difference in attacker counts
to select an occupied-square penalty. The advance table preserves
the original truncation before isolated-pawn scaling.

The active knight walk and the combined bishop and rook walk cover
both colors. A 16-bit mask per friendly influence byte answers
the rook scoring test for the lowest 16 enemy profiles. Any higher
enemy profile prevents a score. Each eligible rook still charges
one relation query. The phase gate still precedes all piece work.

### Selection and reproduction

The short comparisons on w850 gave mixed results for the two changes
in isolation. The combined w878, with a 512-byte occupied-cost table,
saved 1.73% in resident Chromium, 1.25% in Firefox, 1.23% in the
JavaScriptCore shell and 2.62% on native in the screening runs.
Its serial rebuild w900 had the same source files and matched all
55 raw counter images including the initial state. Separate build
paths produced distinct final profile and Wasm bytes. All non-custom
sections, including the code and data, matched byte for byte. The
comparison is in `browser/logs/equivalent-878-900.json`. All timings
below use the serial artifact.

Apply the w253 rebuild instructions with `w900r99p` and `w900r99`.
The profile covers 378 functions and 6,727 edge counters. Rebuilding
both the trained ordinary and untrained control modules at the recorded
source paths reproduced the bytes. The direct Wasm check passed 323
tests, skipped five and excluded seven exports. The separate diagnostic
is untrained. Mandatory replay passed 115 files and 7,673 cases.

| Artifact | SHA256 |
| --- | --- |
| w900r99p/rook.wasm | `10230023ff8db5f0962c79891aa0e453e1020fb5742ddde4b35778e248e32c14` |
| w900r99p/wasm.profdata | `bfce824f356892f7f01837ed8498de506648b3bf84739586835f3771a784eafc` |
| pair900r99p/rook-diag.wasm | `8dbef96687d04c786080a751d028075e2d5bc00f5cc7bd2202955454b3bfa0bb` |

### Comparisons across runtimes

Each comparison used CPU6 with sibling 7 idle. It excluded one warmup
and measured three requests per position and image. All 432 streams
and 4,992 posts per run matched the oracle. Seconds below sum the 54
per-position medians. These positions overlap the training set.
The fresh g0 comparison includes compiler and training changes.

| Run and control | Control CPU | w900 CPU | CPU change | Lower CPU pairs | Control wall | w900 wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chromium900a, g0 | 103.094532 | 41.243710 | −59.99% | 162/162 | 103.173336 | 41.338659 |
| resident54900a, w850 | 36.831359 | 36.355181 | −1.29% | 148/162 | 36.884228 | 36.409725 |
| fsteady54900a, w850 | 39.747261 | 39.467409 | −0.70% | 114/162 | 39.856583 | 39.574671 |
| jsc54900a, w850 | 41.334056 | 40.560542 | −1.87% | 159/162 | 41.348903 | 40.573774 |

CPU fell on 50 of 54 resident Chromium positions, 40 in Firefox ESR
and all 54 in the JavaScriptCore Linux shell. Omitting one position
at a time gave savings of 1.26–1.43%, 0.65–0.78% and 1.83–1.90%
respectively. All comparisons ran on one AMD host. ARM remains unmeasured.

### Games outside training

The focused correctness receipt is `browser/tools/games/results/game900a`.
A separate timed Chromium replay, `match900a`, gave each build a fresh
worker at the start of each game. The verifier matched 1,264 searches
and 11,602 semantic posts across all 24 workers.

| Metric over 632 searches per build | w850 | w900 |
| --- | ---: | ---: |
| Renderer CPU, seconds | 367.342049 | 362.282498 |
| Total outer wall, seconds | 367.919118 | 362.822997 |
| Median wall, ms | 500.022 | 493.295 |
| 95th percentile wall, ms | 1520.807 | 1494.823 |
| 99th percentile wall, ms | 2265.713 | 2221.492 |
| Longest search wall, ms | 3693.478 | 3676.453 |

Total renderer CPU fell 1.38%. All 12 games used less CPU, with
reductions from 0.39% to 2.45%. Omitting any single game left a
1.14–1.47% gain. CPU fell on 538 of 632 searches and wall time fell
on 539. The largest wall increase was 9.51 ms. These are engine
timings. Interactive UI latency and power use remain unmeasured.

Use `browser/tools/realgames-vic/run match900a --verify` and
`python3 browser/tools/game-deltas match900a` from the campaign directory.
The verified archive `bundles/w900r99p.tar.gz` has SHA256
`0afedefd4465730bea3743a1fa93455fb49a01d1d02376df0aa119330dfd66b6`.
Full game qualification remains external.

## Shared source w980

The source matches [native p354](../astra-native/README.md#fourteenth-confirmation-p354).
The changes from w900 are in pawn progress, pawn structure, the
evaluator and root scheduling. The browser build keeps its ordinary
worker interface and work clock.

* If either side has a knight, bishop or rook, pawn ending races
  cannot affect the result. Keep the two best live candidate scores
  per side, including repeated retained slots, and skip unused race
  calculations. The full path still handles positions with only kings,
  pawns and queens.
* On a cache miss the Wasm SIMD path reuses the normalized influence
  planes to identify advances exposed to a code of at least 64. It
  records descriptors in pawn-list order. Cache hits retain their
  existing descriptors. Current scoring and relation charges still
  use the live position. The regression test crosses from code 64 to
  63, changes material, forces an eviction and checks reconstruction.
* In late root iterations, use a stable insertion sort for up to 64
  tail rows. Keep the pinned head, full-width effort and tie order.

### Choosing between two candidates

After screening, `resident111`, `fsteady45` and `jsc35` used 22 other
positions, including all three with 64 MiB tables. The selected w966
saved 1.22%, 0.40% and 1.48% against w900. An additional mobility
calculation in w970 improved Chromium by 2.09% against w900 but saved
only 0.10% in Firefox and 0.01% in JavaScriptCore. The simpler w966
also had the stronger native result. The 12 separate games were
reserved for checking the selected source.

### Reproduction

Follow the w253 rebuild procedure using `w980r99p` and `w980r99`.
The serial w980 source files match w966. The 54 training inputs
covered 379 functions and 6,774 counters. All 55 raw counter images
including the initial state matched across paths. The modules differ
in function order. In the campaign directory `browser/tools/reindex980`
checks the move of index 230 to 215. After accounting for changed
indices, all 364 bodies match. The check covers 2,078 direct calls
and 85 table entries. Rebuilding at the recorded serial source path
reproduced the exact trained and untrained modules. All full results
below use the serial module, which is 2,711,995 bytes.

| Artifact | SHA256 |
| --- | --- |
| w980r99p/rook.wasm | `8c6a06364637181a36ed063d6797bc56271205046a23ece8cf33adf53ee0c2f6` |
| w980r99p/wasm.profdata | `f42c44f80ac28370a1a1c41c8d9a1ddd7422ad5b9a612d89247e2ef0076611fb` |
| pair980r99p/rook-diag.wasm | `e2fd76de56bcf2886c0c581f69e6af0bc76daa0c5b80c2ee54b65f322162dec8` |

The direct Wasm run passed 328 tests, skipped five and excluded seven.
The mandatory check with the separate untrained diagnostic passed
7,673 cases in 115 files. The parallel correctness gate `game980a`
passed the 12 games and associated controls.

### Timed positions

Single-thread comparisons used CPU6 with sibling 7 idle on the same
AMD host. Each image had one warmup and three measured requests per
position. All 432 streams in each run matched the oracle and the other
build, including 4,992 numeric posts. Times sum the 54 per-position medians in
seconds. The positions overlap profile training. The fresh g0
comparison includes toolchain and training changes.

| Run and control | Control CPU | w980 CPU | CPU change | Lower pairs | Control wall | w980 wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chromium980a, g0 | 103.150992 | 40.717933 | −60.53% | 162/162 | 103.251884 | 40.819323 |
| resident54980a, w900 | 36.458443 | 35.778021 | −1.87% | 161/162 | 36.510386 | 35.830048 |
| fsteady54980a, w900 | 39.343832 | 39.255850 | −0.22% | 99/162 | 39.477477 | 39.356760 |
| jsc54980a, w900 | 40.530028 | 40.030506 | −1.23% | 148/162 | 40.542432 | 40.044090 |

CPU fell on all 54 resident Chromium positions, 33 in Firefox ESR and
50 in the JavaScriptCore Linux shell. Omitting one position at a time
gave savings of 1.85–1.90%, 0.20–0.27% and 1.16–1.30%, respectively.
The Firefox effect is small.

### Separate game comparison

Each of 12 games used one new Chromium worker per build and kept
that worker alive across moves. The first run alternated the build
order by game. The second reversed it on every game. Both runs passed
the live and independent checks, each with 1,264 searches and 11,602
semantic posts. The figures below cover the same 632 distinct searches
twice per build. Aggregate time sums both runs. Wall percentiles use
all 1,264 observations per build.

| Metric | w900 | w980 |
| --- | ---: | ---: |
| Renderer CPU, seconds | 722.712596 | 717.228564 |
| Outer wall, seconds | 723.818568 | 718.331527 |
| Median wall, ms | 491.127 | 487.975 |
| 95th percentile, ms | 1485.316 | 1477.775 |
| 99th percentile, ms | 2258.255 | 2213.898 |
| Longest request, ms | 3676.823 | 3624.103 |

Renderer CPU fell by 0.56% and 0.95% in the two runs and by
0.76% overall. Omitting any one game left a saving of
0.60–1.19%. After combining both orders, CPU fell in
10 of 12 games and on 445 of 632 searches. Total wall time fell
0.76%. Mean wall time per repeated search fell on 445 of 632.
The largest individual increase in that paired mean was
43.43 ms. In the first run alone, median wall time rose by
2.48 ms even though total time fell. Outcomes vary by position.

Use the campaign directory and the saved outputs to reproduce the
paired report.

```sh
browser/tools/realgames-vic/run match980a --verify
browser/tools/realgames-vic/run match980b --verify
browser/tools/balanced-games match980a match980b
```

These timings measure engine requests on Linux x86-64. They do not
measure UI responsiveness or power consumption. JavaScriptCore ran
in the Linux shell. ARM and full external game qualification remain
untested here.

The verified archive `bundles/w980r99p.tar.gz` has SHA256
`32d81d60d46b1e5dfe6ffed54e17d45cb372816709c952311d740bad6d024268`.

### Short requests and linear memory

In `short980` the six short positions in fresh Chromium workers took
1.034574 CPU seconds on w900 and 1.026568 on w980, summing medians.
Five of six were lower. The reduction was 0.77% on CPU and 1.33% on
wall time. All 48 streams and 352 posts matched.

In `linear980`, Node reported 405 pages of Wasm linear memory after
search with a 16 MiB remembered table and 1,173 pages with a 64 MiB
table, the same as w900. Original g0 used 394 and 1,162 pages.
The difference is 704 KiB per fresh instance. All 21 replays matched.
These are exported buffer lengths. They exclude browser process and
compiled-code memory. The module grew from 1,946,518 bytes for g0 to
2,711,995 for w980, down from 2,716,818 for w900.

The 15 diagnostic runs in `samples-w980r99p` recorded 17,604 optimized
V8 samples. Of these, 1,472 mapped to the remembered-table probe.
Sampling near a load does not identify its exact cost. The wider
aligned table layouts in `lines40.md` raised memory use and showed
no consistent speed benefit. The selected build retains 48-byte
groups and the original table capacity.

On the eight-position screening subset, `resident980direct` compared
g0 with w980 in resident Chromium workers. The CPU sum fell from
14.958379 to 5.313925 seconds, or 64.48%. All 24 measured pairs
improved. All 64 streams including warmups and 792 posts matched.
This subset was used for selection. Use the 54-position and game
results above for broader comparisons.

## Shared source w1100

The [native p355 build](../astra-native/README.md#fifteenth-confirmation-p355)
uses the same engine source. This step changes two calculations.

* An optional bit per remembered group proves that an empty group has
  no record for this generation. Its first store goes to priority slot
  zero. Once set, the bit permits the existing lookup with complete
  identity and generation checks, starting with the recent record.
  A clear resets the bits. Generation wrap still clears the actual
  records. The index takes 43,696 extra bytes at a 16 MiB table size
  and falls back to ordinary access if it cannot be allocated. Tests
  cover collisions, recent duplicates, absence of the index, both
  sides of a word boundary and 520 generations.
* Knight and queen mobility on the SIMD path now counts bits weighted
  by destination price. Each extra unit of grade gets a spare bit on
  a square unreachable from that source. Two rotations suffice for
  knights. Queens need one additional copy and a compile-time choice
  of four rotations per destination. The masks are checked for every
  source square. The unit tests compare totals to individual visits
  in both orientations. Work accounting still counts the same moves.

A shared native and browser occupancy index lost 0.91% on the native
screen. The search builds therefore enable it only on WebAssembly.
On 12 additional training positions the combined prototype w1017
reduced CPU by 2.44%, 0.42% and 1.53% in Chromium, Firefox ESR and
the Linux JavaScriptCore shell. The results below use the new serial
build, with a separate set of paired measurements.

### Reproduction and checks

Follow the w253 procedure with w1100r99 and w1100r99p. Rebuilding
at the recorded path reproduced both ordinary images byte for byte.
The trained module is 2,725,141 bytes. The prototype and serial build
share the same source manifest. Their instrumentation moved 37
counter blocks. In the campaign directory, run
`browser/tools/compare-profile-edges 1017 1100` to check the 381
functions by linked symbol, control-flow hash and counter index.
The two local crates have build-specific identifiers. All 6,784
counts matched on each of the 54 cases after matching the functions.

The direct Wasm run passed 331 tests, with five skipped and seven
excluded. The mandatory run passed 7,673 cases in 115 files with
a separate untrained diagnostic. The focused replay passed all 12
games and the associated controls. The native and Wasm checks used
12 concurrent lanes on CPUs 2–5 and 8–15. Only separate single-thread
runs on CPU6 with CPU7 idle contribute performance results.

### Paired time by runtime

The time columns sum the medians for 54 positions, in seconds.
Each position has one excluded warmup per image and three measured
pairs. Each comparison verified 432 streams and 4,992 numeric posts.
These positions also contributed to profile training. Chromium used
a fresh renderer and worker against g0. The other comparisons kept
workers or runtime instances alive.

| Artifact | SHA256 |
| --- | --- |
| w1100r99p/rook.wasm | `44dbaf6951d2d9d5981861553fbf6194db4ab6d879b1a54d71729c7f01d88d34` |
| w1100r99p/wasm.profdata | `d05f86f84852d01371f2f296522a7cb6e6593da7907eb787d93aa9e9072b1aa0` |
| pair1100r99p/rook-diag.wasm | `21b91c5d36aa0d211cbd56183087427b8788e3dbfd7ae94085dcfd2302375760` |

| Run, control | Control CPU | New CPU | CPU change | Lower positions | Lower pairs | Control wall | New wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| chromium1100a, g0 | 103.516698 | 40.490622 | −60.88% | 54/54 | 162/162 | 103.629672 | 40.594410 |
| resident541100a, w980r99p | 36.331097 | 35.825485 | −1.39% | 54/54 | 159/162 | 36.384221 | 35.879782 |
| fsteady541100a, w980r99p | 39.375861 | 39.348011 | −0.07% | 32/54 | 99/162 | 39.481966 | 39.459459 |
| jsc541100a, w980r99p | 40.457302 | 40.108765 | −0.86% | 49/54 | 148/162 | 40.470862 | 40.122016 |

Omitting each position in turn left the Chromium resident reduction
between 1.37% and 1.43%, and the JavaScriptCore reduction between
0.84% and 0.92%. The Firefox result is close to flat. In particular
the shorter screening comparison overestimated the Firefox gain.
The original comparison also includes toolchain and profile changes.

### Paired game searches in Chromium

The 12 separate games in `match1100a` used one new worker per build
per game, kept alive across moves. The build order alternated by game.
The live and independent checks validated 1,264 searches and 11,602
numeric posts across the two builds. No training-position times enter
these results.

| Measurement | w980 | w1100 | Change | Lower games | Lower searches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Renderer CPU, s | 360.921431 | 355.028811 | −1.63% | 12/12 | 554/632 |
| Outer wall, s | 361.556093 | 355.567375 | −1.66% | 12/12 | 554/632 |

| Wall time per search, ms | w980 | w1100 |
| --- | ---: | ---: |
| Median | 494.15 | 484.41 |
| p95 | 1,498.86 | 1,478.68 |
| p99 | 2,262.84 | 2,215.76 |

CPU fell 1.67% on the six games with w980 first and 1.59% on the
six with w1100 first. Omitting any one game leaves the reduction
between 1.54% and 1.73%. Each search has one observation per build in
this comparison. The percentiles describe these requests on a single
AMD x86-64 Linux system. Device power use, page responsiveness and
ARM hardware remain unmeasured. JavaScriptCore used the Linux shell.

From the campaign directory, use the following checks.

```sh
browser/tools/realgames-vic/run match1100a --verify
reports1100/game match1100a
```

The verified archive `bundles/w1100r99p.tar.gz` has SHA256
`3927ca938140112595f325d75b17373d373ff8de5f86e143df62eef7ce07ec43`.

### Reversed game order for w1100

The supplemental run `match1100b` reversed the build order on each
game. It passed both checks with 1,264 searches and 11,602 numeric
posts. The original run saved 1.63% CPU. The reversed run saved 1.46%.
The table sums both runs. Each of the 632 distinct searches has two
observations per build. The lower counts compare sums per search or
game. Percentiles use all 1,264 observed wall times for each build.

| Game metric | w980 | w1100 | Change | Lower games | Lower searches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Renderer CPU (s) | 721.856270 | 710.686903 | −1.55% | 12/12 | 576/632 |
| Outer wall (s) | 723.064081 | 711.817627 | −1.56% | 12/12 | 566/632 |

| Wall time (ms) | w980 | w1100 |
| --- | ---: | ---: |
| median | 492.47 | 483.51 |
| p95 | 1493.41 | 1477.96 |
| p99 | 2254.58 | 2215.76 |

Omitting any single game leaves a CPU reduction of 1.48–1.61%.
Reproduce the aggregation from the campaign directory with
`browser/tools/balanced-games match1100a match1100b`. The second run
is archived separately from the original qualification receipts.
