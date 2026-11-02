# Exact-image TT-prefetch local behavioral lane

Source preparation only. Parent review and selection of a native window are
required before either preparation/freeze command or execution below. The Python
files were syntax-parsed without executing them; they have not been frozen or
run. No engine source changes or new build are selected.

Use `/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01/rook2-pgo`,
SHA256 `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`,
with profile SHA256
`cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b`
and exactly `--threads=3 --owner-local-inventory --q-owner-local-inventory
--tt-prefetch`. The original released controls alone append
`--diagnostic-seed-command` where required. This is the exact provisional PGO
image, not a same-source diagnostic companion. Keep retained c242, its profile
and every prior behavioral/performance evidence tree unchanged.

Two separately bounded sequential stages share the same launcher, image,
options, fixture and comparator identities. Stage 2 preparation fails unless
stage 1 has completed successfully, including its independent saved-byte audit
and the real auditor terminal receipt. It pins the entire completed stage 1 raw
tree externally. There is no retry or fallback to c242's continuity report.

From this experiment directory, the exact commands proposed for parent review
are:

```sh
taskset -c 0-3,8-13 /usr/bin/python3 short/prepare.py --output /home/legolas/rook2-experiments/tt-prefetch-behavior-short-20261102-01
taskset -c 0-3,8-13 /usr/bin/python3 short/run.py /home/legolas/rook2-experiments/tt-prefetch-behavior-short-20261102-01
taskset -c 0-3,8-13 /usr/bin/python3 regular12/prepare.py --smoke-raw /home/legolas/rook2-experiments/tt-prefetch-behavior-short-20261102-01 --output /home/legolas/rook2-experiments/tt-prefetch-behavior-regular12-20261102-01
taskset -c 0-3,8-13 /usr/bin/python3 regular12/run.py /home/legolas/rook2-experiments/tt-prefetch-behavior-regular12-20261102-01
```

Each preparation writes only a fresh external plan/configuration and starts no
engine. The two `run.py` commands are the only native entry points. Use fresh
paths; failed later stages preserve every earlier life and never rerun it.

Stage 1 repeats the released short obligation once, in order: continuity8,
seed-command11, persistence3, interrupted wire8/24. It has 21 native lives:
10 gated search lives covering 35 searches, plus 11 eager no-search seed lives.
The eight malformed seed controls must exit 1; the other 13 lives must exit 0.
Every raw stdin/stdout/stderr byte, expected diagnostic seed trace, status,
force/stop/continuation event, image/argv and direct native exit is audited.
The original wire checker and released Node comparators remain unchanged.

Stage 2 runs the released regular12 fixture in original order, one fresh native
life per game, comparing 632 searches and 5,801 posts. Then it invokes original
`combine.mjs` literally with the regular report and stage 1's same-image
continuity8 report. The launcher command is identical in both reports. The
released `completeFocusedReplay` label covers only this finite regular12 plus
continuity obligation; it does not mean complete gameplay qualification.

| Clock | Aggregate from `run.py` entry | Stage caps, also capped by remaining aggregate |
| --- | ---: | --- |
| Short | 900s | continuity 300s; seeds 75s; persistence 120s; wire 300s; saved audit 90s |
| Regular12 | 1800s | games 1620s; combine 20s; saved audit 120s |

Both clocks include validation, housekeeping, stage gaps, cleanup and audit.
The maximum selected native-lane aggregate is 2700s across these two clocks;
there is no claimed single clock across the intervening preparation/review gap.
Regular12 retains the external 50ms-poll life watchdog, 300s life cap and exact
wait4-duration audit. Original continuity response, seed 5s and wire 120s/case
limits remain. Resource caps remain 8GiB address space/process, 256MiB/file and
512MiB retained streams/stage. Each stage supervisor owns isolated process
groups, becomes a subreaper, kills/reaps on failure and restores reversible
selected-user-task placement. No host/global settings change.

All 22 search-bearing native lives must show actual owner CPU14, white helper6
and black helper4, each with a singleton mask, before first search input is
released. The existing `colors-three/account_threads.py` owns native wait4,
readiness and placement; frozen c242 smoke `capture.mjs` is reused directly.
Node and Python wire gates bind actual ready/image/argv/producer hashes to the
first write and reconsume those bindings. Supervisors stay on 0–3,8–13;
siblings 15/7/5 are excluded. This does not prove exclusive host isolation or
between-search placement. No-search seeds retain original eager input and
explicitly claim no pre-input placement or threaded execution; brief post-exec
observations can be absent.

The new adapters are narrow copies of c242 smoke and regular12. Changes are
artifact/options/schema/path bindings and the stage-1-to-stage-2 receipt link;
the one extra base option requires adjusting the private launcher's argument
split. Released parser/comparator logic, stream capture, placement supervisor,
housekeeping and search behavior remain unchanged. The short freeze checks the
70-file use-build snapshot/profile and passing saved PGO v2 plus matched-repeat
terminal evidence, preserving the original failed PGO audit status. Each
stage's reconciler launches no engine and independently checks saved byte
streams, successful input gates and native receipts. Bulk evidence stays under
`/home/legolas/rook2-experiments`.

Success would increase local exact-image behavioral confidence only. Mandatory
diagnostic conformance, production review, broader qualification and the
external full game gate remain unexecuted by this lane. It makes no timing,
hook-frequency, prefetch-hit/cause or performance claim, and does not qualify,
adopt, release or promote the provisional candidate.
