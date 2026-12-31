# Rook2 standard54 engineering replay

Use the released KingRE v2.5.0 checker with fresh, single-process native Rook2 builds.
The host runs the checker on CPUs 0–5,8–13 and the native child on 6. Reserve 7 for idle.
The wrapper holds a lock to prevent overlapping invocations of this driver.
The driver does not control other processes on the host. Only one direct engine task is supported.

From this directory, choose a fresh output name and replace the candidate path.

```sh
base=$HOME/rook2-experiments/first-main-cutoff-production-20261020-01/use-build/rook2-exact
./run --output ../screen-001 --engine base="$base" --engine trial=/path/to/rook2 \
    --cases 1,7,14,24,35,43,54 --warmups 1 --rounds 3 --order alternate
taskset -c 0-5,8-13 node verify.mjs ../screen-001
```

By default run all 54 in stored order, one measured repetition, no warmups.
The first engine is the denominator. The default order alternates by case index plus repetition
index, including warmups. Forward and reverse orders keep a fixed sequence. --cpu 4 is for
functional smoke tests only. Fresh output directories are mandatory. A failure ends the run,
leaves the records in place, and prevents the driver from writing summary.json.

The manifest records dependencies, assignment, schedule and context. Keep engines and the
driver unchanged until offline verification finishes. Each wire receipt retains the released
runReplay result including stdout and stderr. The checker asserts ordered work, posts, moves,
and shutdown. Additionally, every stdout and stderr string must exactly match the 5cf01208
archived candidate warmup in UTF-8. The archived stdin is compared against the spec-derived
request sequence at setup. Current stdin is sent by the released checker without a separate
input tap. The native recorder adapts ~/rook/tools/account_native.py only for CPU selection.
It logs wait4 user + system time, including a short pre-exec prefix, and prefork-to-reap wall.
No search-only timing, PMU result or host exclusivity is implied. runs.jsonl includes guest CPU
and sibling counters before and after each invocation. summary.json includes case medians,
ranges, and the sum of medians, excluding all warmups. These are local pilot results.
verify.mjs replays the checks offline, compares receipts and hashes, and recomputes totals.

The smoke directory holds two identical copies by name of the archived baseline on profiles
12 and 3 with 1 warmup plus 2 rounds each, all on CPU4. The negative directory demonstrates
that /bin/false fails at the first case after all 54 archive inputs pass preflight.
