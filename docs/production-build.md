# Research source and preserved serial release builds

This research branch now contains the exact76-input paired Influence source,
[verified against its tested source map](../experiments/multicore-feasibility/paired-influence-research-integration/README.md).
The previous75-input cache-peer source03 remains preserved separately.
Default execution remains one thread; opt-in thread budgets are capped at four
and by permitted affinity. The measured four-thread configuration enables both
inventory hooks and TT prefetch. No new build occurred during integration.

The latest exact research performance image is paired Influence
`4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0`
at `/home/legolas/rook2-experiments/paired-influence-own-pgo-20261103-01/rook2-pgo`,
with own profile `d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db`.
Its [recipe and full54 evidence](../experiments/multicore-feasibility/paired-influence-own-pgo/report.md)
bind source76,216 joint1–4 training lives, one canonical merge, one actual equal
independent remerge and the use build. This worktree matches source76; neither
default Cargo nor the serial release builder selects or reproduces the paired
artifact. Its [local behavioral lane](../experiments/multicore-feasibility/paired-influence-behavior/report.md)
now passes exact ordinary mode4 regular12 and short1/3/4, with a distinct same-source
default1 diagnostic `1f3ec3859e2d126a8cc360161259d74a8e7506f908f48fcf0fe5b23a6daefd66`
at `/home/legolas/rook2-experiments/paired-influence-behavior-20261103-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag`
passing mandatory115/7673/117. This is finite local evidence, not external or
production/performance acceptance. Its existing artifact was not rebuilt during
source integration. Do not combine its profile with source75 or a new derivative;
a canonical-path rebuild remains a new artifact requiring its own checks.

The previous behavior-checked research artifacts remain:

| Item | Exact identity and location |
|---|---|
| Ordinary PGO image | `450e0bc5097c55a685b5e6dc37bee66a075877279c35a1b165798a0ce36c4d87`, `/home/legolas/rook2-experiments/full-cache-peer-four-own-pgo-20261102-01/rook2-pgo` |
| Own merged profile | `eedd051f3cda8bb01689e3d8da43cc8cd8f492bbb9f754db17ce2567dd464705`, same root's `training/merged.profdata` |
| Default1 diagnostic companion | `c42d8a706cfd27aabee0964b20d4336bb6e14b838ad6719c440dd7f64991b0e4`, `/home/legolas/rook2-experiments/full-cache-peer-four-behavior-20261102-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag` |

The [own-PGO recipe and receipt](../experiments/multicore-feasibility/full-cache-peer-four-own-pgo/report.md)
bind joint eight-mode432-life training, actual independent profile remerge,
source and compiler flags. Default Cargo or release-builder invocations do not
select or reproduce450e automatically. Its old75-source profile is not for the
current76-source tree. A canonical-path build is a new artifact
requiring its own identity and validation. Preserve450e/eedd and the previous CCC
three-thread option separately. The [behavior report](../experiments/multicore-feasibility/full-cache-peer-four-behavior/report.md)
distinguishes exactmode4 regular12 from the separate default1 mandatory companion;
external acceptance and production/performance qualification remain open.

The remaining sections preserve the serial release recipe and historical
artifacts. Those commands apply to the corresponding serial-source checkout,
not this research source. Do not combine the old serial profile with the new
engine or infer that the separate release pipeline now produces450e.

## Preserved serial candidate

The [release builder](../build/linux-builder/README.md) now uses pinned Debian
Rust and produces dynamic/static glibc main engines and diagnostics. Its dynamic
pair reproduces the archived candidate below exactly. The static pair is
qualified separately. [release/qualification.json](../release/qualification.json)
is the current artifact manifest; [release tooling](../release/README.md) describes
local builds and the tag-only pipeline. Historical upstream-Rust/musl trials are
preserved experiments and are not the selected release recipe.

The **first-main corrected build** is the current locally adopted candidate for continuing qualification. The source is the tested correction with its test additions; the existing exact ordinary and diagnostic artifacts remain at their isolated build paths. Adoption did not rebuild either artifact. Retained62 is preserved as the initial comparison control.

Let `corrected_root` below mean `/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01`.

| Existing item | Absolute path |
|---|---|
| Ordinary image | `/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/use-build/rook2-exact` |
| Separate JSON diagnostic | `/home/legolas/rook2-experiments/first-main-cutoff-correction-20261020-01/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag` |
| Own merged profile | `/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/training/merged.profdata` |
| Training provenance | `/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/training/training.json` |
| Independent training verification | `/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/training/verification.json` |
| Ordinary build receipt / source archive | `corrected_root/use-build/receipt.json` / `corrected_root/use-build/verified-source-before.tar.gz` |

```text
ordinary: 5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a
DIAG:     68a1c304f76435e4c100086d1a303b8dc94d8b5ecd63d26be834e3737bca2dda
profile:  fda4b7fd45465c66c6bbda9a6aa249f5bd78b5f9f1dba4d8d98170524021594c
training: f503aeee706339450320ba580cd1d9b98c35c655996f320875062bb2a88640b4
```

Ordinary is7,118,416 bytes; DIAG14,038,952 bytes. The [adoption manifest](../experiments/first-main-cutoff-adoption/manifest.json) binds paths, sizes, hashes, source/build/profile archives and exact evidence. Its [promotion record](../experiments/first-main-cutoff-adoption/source-promotion.json) verifies118 mapped source files and preserves the extra canonical archival utility separately. All52 native source/build inputs exactly equal the fresh training map;23 mapped tool inputs accompany them in the75-file ordinary source archive. These counts do not identify the entire evolving repository.

The ordinary recipe is Rust1.85.1/LLVM19.1.7, generic`target-cpu=x86-64`, target`x86_64-unknown-linux-gnu`, O3/thinLTO/one-CGU/panic-abort/debug1. A separate instrumented build trained each original54 once; all native PID/profile bindings and original replay checks passed, and independent remerge was byte-identical. The measured ordinary image then used that fresh profile with profiled-only use-stage ExtTSP and zero missing/stale warnings. DIAG is the separate generic non-PGO corrected companion used for the mandatory suite.

Default Cargo/build-helper invocations do not select this tested PGO/ExtTSP artifact automatically. The following documents a **new, unvalidated ordinary rebuild**, using the corrected source's own profile/training receipt. It was not executed during adoption. The output directory must be absent; build/runtime inputs and effective compiler settings must be verified for any new artifact.

```sh
corrected_root=/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01
PATH=/usr/bin:/bin TMPDIR=/home/legolas/rook2-build-tmp \
  taskset -c 0-5,8-13 /usr/bin/python3 tools/build.py \
  --mode generic --bin rook2 --jobs 4 \
  --pgo-use "$corrected_root/training/merged.profdata" \
  --training-record "$corrected_root/training/training.json" \
  --ext-tsp-profiled \
  --output /home/legolas/rook2-experiments/fresh-first-main-rebuild
```

The ExtTSP switch emits the single combined LLVM value:

```text
-pgo-warn-missing-function -enable-ext-tsp-block-placement=true -ext-tsp-apply-without-profile=false
```

A canonical-path rebuild is a new image. Paths, toolchain and metadata can alter its bytes/profile mapping; it needs its own warning checks and validation before substitution. A source change needs corresponding training provenance. The tested artifacts were built from `/home/legolas/rook2-experiments/first-main-cutoff-correction-20261020-01/candidate`; copying those exact source bytes into canonical does not claim a canonical-path rebuild. The build receipt's `fresh_training:false` means the helper did not launch training itself; the separately recorded fresh training/profile chain is authoritative.

The [paired54](../experiments/first-main-cutoff-production/README.md) records68.569086 corrected versus68.446861 retained62 CPU s, summed per-case medians; descriptive+0.178569%. [Gameplay](../experiments/first-main-cutoff-gameplay/README.md) is a single behavioral12/632 plus focused controls and wire8/24, with a literal original combined receipt. It supplies no full12 performance result. The corrected source/DIAG evidence reuses196 library,209 diagnostic,2 development tests and7,673 mandatory cases; those checks were not repeated during local adoption.

## Preserved retained62 control

Retained62 ordinary `01237e6d…`, diagnostic `eda652ab…` and own57 profile `b4806420…` remain at their original relocated paths under `/home/legolas/rook2-experiments/original-worktree/evidence/`. The [unchanged retained62 handoff](../experiments/retained62-game-handoff/manifest.json) supplies complete exact identities and its old source/build/profile archives. Its native source was unchanged from57 and its existing own57 profile belongs to that old source. The corrected source uses its own `fda4b7fd…` profile above.

Retained62's historical54=67.640360 CPU s and12=675.156653 CPU s are retained62 observations from their original windows. They are not measurements of the corrected build. Earlier historical statements/maps remain preserved; the new promotion record binds the old source commit and after-adoption map separately. [Current status](../STATUS.md) and the lead-owned review/qualification notes distinguish local evidence from final acceptance. No new payload copy, external transfer, READY signal or full3288 execution is authorized by this guide.
