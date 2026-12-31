# Build, qualify, release

The pieces are separate and usable outside GitHub:

- `build.py --distribution` runs one pinned Docker builder and writes root
  `dist/` with stable names such as `rook-linux-x86_64` and `rook.wasm`.
- `qualification.json` pins the native source revision and all four qualified
  binary hashes. The builder reads that revision from the checkout's Git
  history. The two WASM modules and `rook-worker.js` come from the current checkout.
- `package.py --dist` prepares a separate upload directory for a release tag.
  It checks the staged bytes, adds the version to the native filenames, and
  writes `SHA256SUMS` and `release.json`. Browser filenames stay the same.
- The GitHub workflow runs on pushed `v…` tags. It builds `dist/`, stages the
  versioned files, and uploads each staged file as its own release asset.

Build and optionally stage a local release dry run:

```sh
python3 release/build.py --output /tmp/rook-build --distribution
(cd dist && sha256sum --check SHA256SUMS)

python3 release/package.py --dist dist --version v1.0.1-test --output /tmp/rook-assets
(cd /tmp/rook-assets && sha256sum --check SHA256SUMS)
```

The build replaces root `dist/` after verification. Use a fresh `--output`
directory for build receipts. Without `--distribution`, the builder runs
the native-only qualification path against the current checkout.

That does not create a tag or contact GitHub. Debug information and symbols are
retained in all binaries. The dynamic pair must match its recorded candidate
identities; static qualification is separate and does not inherit the original
main engine's external game-gate result. The manifest describes finite checks,
not a blanket claim of specification/performance acceptance.

On GitHub, publishing creates a draft, uploads the verified assets, then makes
it public. A failed upload leaves a draft that the same tag's rerun can complete.
An already published release is never overwritten by this workflow. Temporary
failures can be rerun; a code/workflow fix needs a tag on the corrected commit.
No workflow creates or moves tags. Authentication, repository permissions and
actual GitHub upload behavior require a first real GitHub run; local validation
does not claim to exercise those services.

## Optimized campaign build

Use the standard release entry point with Docker to build the optimized
x86-64 Linux engine and browser WebAssembly module.

```sh
python3 release/build.py --campaign --output /absolute/fresh/campaign-output
```

This selects the campaign container in `build/campaign-builder`. It uses
the pinned Rust 1.99.1 and LLVM 22 toolchain, copies the verified checkout
sources to each target's original build path inside the container, and
runs Cargo offline with the matching profile from `build/profiles`.
The host checkout can be anywhere. After both binaries match their
benchmark hashes, the builder writes `rook2`, `rook.wasm`,
`rook-worker.js`, `campaign-build.json` and `SHA256SUMS`.

```sh
cd /absolute/fresh/campaign-output
sha256sum --check SHA256SUMS
```

These are the ordinary native and browser candidates for further
qualification. The existing distribution and tag workflow still use
the approved release manifest, which covers a static native build and
the diagnostic artifacts too. Qualify and record the selected artifacts
before switching the tagged distribution to the campaign build.

## Local qualification and profile preparation

Testing is local in this version; there is no CI testing workflow. The optional
local supervisor requires a built builder image and an Alpine image containing
Python3 and Node. It uses only the separately supplied released specification:

```sh
python3 release/prepare.py --output /absolute/fresh/study \
  --builder-image rook-release-builder:local --alpine-image alpine-checks:local \
  --spec /absolute/path/to/king-spec
```

It runs one static instrumented build, all 54 standard training cases, profile
merge/text export, two clean four-binary builds, then the static pair's mandatory
fixtures and ordinary pre-gate. The latter includes standard54 correctness,
12 games, continuity, seed controls and interruption wire checks. There is no
full 3,288-game run. All native/checker processes use CPU14; leave CPU15 idle and
run the outer supervisor/build helpers on the housekeeping CPUs. Its generated
helper copies retain protocol behavior while changing only checker affinity.

Each stage has a deadline; the supervisor watches a 4 GiB artifact budget, stops
on failure without retry and removes its owned container on timeout. Optional
`--notify-pane`/`--notify-prefix` sends a completion/failure message through Herdr.
It updates the static profile and its recipe checksum, but leaves qualification
manifest approval to the implementation owner after receipt review.

Run non-native release controls separately:

```sh
python3 -m unittest discover -s release -p 'test_*.py' -v
actionlint .github/workflows/release.yml
```

These check native and browser asset tampering, complete artifact coverage, checksum output
and draft/upload/publication sequencing with a local fake GitHub CLI. They never
publish anything. Full local verification records are linked by the manifest.

## Current local verification

The current dynamic pair reproduces candidate68 exactly. Both variants reproduced
identically in two fresh builder containers, with debugging retained. The static
diagnostic passed 115 mandatory files / 7,673 cases. Its main companion passed
standard54, all 12 games / 632 searches / 5,801 posts, continuity, seed controls and
8 interruption sessions / 24 searches. No full game gate was run on the static
companion. The original dynamic qualification was reused by exact hash.

One inherited wire-helper fixture path failed during setup, before any wire
engine launch. The binding was corrected, only the missing wire checks and
collector were run, and the failed setup remains preserved. No completed native
request was retried. Short-child post-exec point observations were unavailable
for some diagnostic/seed requests; all direct exec/wait chains and checker
outcomes are recorded. These finite observations are not a continuous ownership
or final performance qualification claim.

[local-verification.json](local-verification.json) records local checks and
raw-receipt hashes; [qualification.json](qualification.json) lists all four
artifact identities and their qualification scope. No tag, GitHub Release or
external artifact transfer has been made by this work.
