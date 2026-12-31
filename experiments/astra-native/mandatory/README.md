# Local Rook2 mandatory regression

To check a source tree, give its root and a fresh output directory with an existing parent.

```sh
root=$HOME/rook
d=$(mktemp -d "$HOME/rook2-experiments/mandatory.XXXXXXXX")
cp -a "$root/experiments/astra-native/." "$d/"
taskset -c 0-5,8-13 "$d/mandatory/run" "$root" "$d/mandatory/check"
```

The candidate supplies only Cargo.toml, Cargo.lock and src/. The driver copies
the diagnostic crate's manifest, lock and source from ~/rook/diagnostic. Unit tests
cover the core library, rook2-dev and rook2-diag in debug mode. All artifacts are built
offline in the new output tree for generic x86-64 by default. For an explicit
x86-64-v3 experiment on a compatible host, set ROOK_EXPERIMENT_CPU=x86-64-v3
on both the training and mandatory commands. The plan records the diagnostic
target flag. The mandatory fixtures run against
one release diagnostic image. Each request has its own direct native process via
the unchanged released ~/king-spec/conformance/run.mjs. No injected shell wrapper,
PGO build, timing, wire or gameplay run is involved. Keep the candidate, diagnostic
source, driver and released package stable for the run.

The selection is mandatoryInventory in the first-main correction's selected-fixtures.json.
Each hash is cross-checked against the released MANIFEST.sha256. The driver splits the
115 mandatory files by stored JSON size to limit memory, retaining every released report.
The two excluded files contain only output.analysisCandidateReport and
search.analysisRootSequence. The offline checker verifies all 7,673 unique cases across
117 required operations, independently comparing the returned JSON in the released
reports to fixture expectations. The reports preserve parsed output and exit status.
There is no separate raw per-process stdin, stdout or stderr capture.

The success marker is result.json. Outputs include source/, plan.json, artifact.json,
stages.jsonl and per-stage command, stdout and stderr files. Errors stop the run and
leave records under the supplied destination. A campaign STOP file also stops the run.
All child processes inherit a subset of CPUs 0–5,8–13. To recheck parsed fixture
reports without invoking the engine, run

```sh
taskset -c 0-5,8-13 node "$d/mandatory/verify.mjs" "$d/mandatory/check"
```

This requires the unchanged local package, report paths, selection and diagnostic
binary. These finite adapter tests alone establish neither gameplay conformance nor
production performance.

The baseline g0-01 failed in the workspace sandbox. The runner reported spawnSync
EPERM for all 753 requests in its first shard despite zero recorded exit statuses.
That directory remains intact. The fresh baseline g0-02 uses the identical driver
with approved execution outside the sandbox. Do not combine reports across attempts.
