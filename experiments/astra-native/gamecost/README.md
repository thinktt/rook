# Paired CPU cost of the twelve released games on Vic

Compare two single-process native Rook2 images against the KingRE v2.5.0
independent games. Each repetition covers four Main, four Openings and four
Switching games per image, with 632 searches and 5,801 posts. One engine
lifetime covers an entire game, including its changes of settings. Use the
separate gameplay runner for seed, interruption and continuity checks.

## Reproduction

Work in a fresh copy of the entire astra-native directory outside Git. Keep
the chosen source tree in `$HOME/rook`, the released package in
`$HOME/king-spec` and the archived first-main inputs in
`$HOME/rook2-experiments`. Use Vic's /usr/bin Python 3.11 or newer, Node with
--import support and the Rust and LLVM toolchain in the parent README.

The example trains one candidate and selects the archived 5cf01208 control.
If the working copy and images already exist, start with the offline checks.

```sh
root=$HOME/rook
d=$(mktemp -d "$HOME/rook2-experiments/native.XXXXXXXX")
cp -a "$root/experiments/astra-native/." "$d/"
cd "$d"
ln -s "$HOME/rook2-experiments/first-main-cutoff-production-20261020-01/use-build/rook2-exact" base
taskset -c 0-5,8-13 ./train trial "$root"
```

The offline tests use archived streams and synthetic receipts. The plan
validates both binaries, the release kit, the archive and guest topology.
Neither command takes the measurement lock or launches a game. Each live
or plan destination must be new and have an existing parent.

```sh
taskset -c 0-5,8-13 /usr/bin/python3 -I -B gamecost/test_offline.py -v
./gamecost/run base ptrial/bin plan --warmups 0 --rounds 1 --plan-only
```

Run the matching one-pass screen when the machine is quiet. Verify the
completed output in place. Verification is read-only and launches no child.

```sh
./gamecost/run base ptrial/bin pair --warmups 0 --rounds 1
./gamecost/run --verify pair
```

For a longer comparison use `--warmups 1 --rounds 3` on both the plan and
live commands with fresh directory names. These defaults schedule 96 native
lifetimes, including 24 excluded warmups. Games follow fixture order. Control
leads a pair when the zero-based game index plus repetition index is even.
Candidate leads otherwise. Repetition indices include warmups.

## Controls

Reserve vCPU 6 for the native child, keep sibling 7 idle and avoid concurrent
builds. The wrapper pins helpers to CPUs 0–5,8–13. The driver checks guest
isolation and sibling topology. It takes an exclusive nonblocking lock on
`replay/measure.lock` in the same working copy as replay and gameplay. Separate
copies have separate locks. Do not wrap the command in another lock on that
file. Leave LD_PRELOAD, LD_LIBRARY_PATH, NODE_OPTIONS and LLVM_PROFILE_FILE
unset. Live collection requires Linux affinity, child process creation,
subreaping and access to the owned processes' /proc entries.

Create `STOP` in the working copy root to prevent launch or interrupt
collection. On failure the driver stops at the first unsuccessful attempt,
retains available evidence and cleans up the owned process group. There are
no retries, resume mode or outlier exclusions. The comparator timeout is
300,000 ms per wait, with a 45-minute cap per invocation, 12 hours total for
collection and closure, and 5 seconds for cleanup. The output budget is 8 GiB,
with individual caps recorded in manifest.json. Treat a missing summary,
failure.json or failed offline verification as incomplete evidence.

## Evidence and interpretation

- manifest.json records the schedule, image and tool hashes, fixture pins,
  initial environment and limits. Keep the working copy, output and all
  original files at their recorded paths. Archived images require the stable
  build receipt. Local images require the matching Cargo target, complete
  source hash list, compiler record, log and any recorded profile. Verification
  checks these files without rebuilding or certifying profile training.
- Each lifetime uses the released gate-replay/run.mjs with one game. The
  controller tap in `$HOME/rook/tools/tap_wire.mjs` records attempted commands
  and raw responses. The live comparator and separate wire.py parser check
  ordered seeds, posts, moves, terminal results and exits. All three raw streams
  must also match the 5cf01208 archive byte for byte under
  `first-main-cutoff-gameplay-20261020-01/games/wire`.
- native.json records the direct child's wait4 user plus system CPU, including
  a short Python pre-exec prefix. Wall time runs from before fork through
  reap. It includes protocol waits. Comparator and supervising parent CPU are
  outside the native total. The released report identifies the Python launcher.
  The separate native receipt binds the image, arguments, PID, affinity,
  observed task count and exit.
- wire/receipt.json also gives external search intervals from before the chunk
  containing go to receipt of the chunk completing the move. Per-search CPU
  samples use /proc ticks. Zero deltas remain unresolved. These observations
  cannot establish internal search-only CPU, terminal work or PMU counts.
- runs.jsonl retains all successful observations and hashes. The released
  combine.mjs checks each image and repetition, including warmups, for
  completeIndependentGames. This covers independent games only. It conveys
  no focused or full gameplay qualification.
- summary.json records measured samples, ranges, medians and per-pair ratios.
  Its CPU ratio divides the candidate sum of per-game medians by the control
  sum. A ratio below one favors the candidate. Counts include warmups.
  Review sibling busy ticks, variation, before/after observations and order
  effects before interpreting this local estimate. Guest affinity and point
  observations cannot establish exclusive host access, memory isolation or
  continuous process-tree ownership.
