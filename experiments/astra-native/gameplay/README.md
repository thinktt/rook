# Local focused gameplay pre-gate

Use a final native image and a fresh output directory. For example, after setting
IMAGE to that exact executable and choosing a fresh label, run

```sh
d=$HOME/rook2-experiments/astra-1229
"$d/gameplay/run" "$IMAGE" "$d/gameplay/final-01"
```

Use approved local execution outside the workspace sandbox. The original synchronous
Node checker encounters spawnSync EPERM under this sandbox. Keep the image, campaign
files, Rook2 tools and released spec in place. The script acquires the same nonblocking
exclusive file lock as replay/run, so callers must leave replay/measure.lock free and
must not acquire it around this command. All helpers use CPUs 0–5,8–13. Only the engine
runs on isolated vCPU 6. Keep sibling 7 idle. Host exclusivity is not independently
established. STOP in the campaign root prevents launch and interrupts an active stage.
There are no retries. The aggregate 1,200-second deadline includes offline closure.

The script uses the Rook2 first-main gameplay procedure with the candidate's immutable
image hash in place of the archival build chain, CPU 6 placement, cheap controls first
and campaign stop checks. It reuses the unmodified raw capture, wire metadata hook and
wire exec binding. The native supervisor is adapted for placement and STOP. The original
independent checker is adapted for the selected image, placement and explicit counts of
continuity and interruption posts. Keep the candidate's separate build record to prove
its source and profile lineage.

The full run has 33 native process lifetimes in this order.

1. Standard seed assignments and malformed/disabled command behavior, 11 processes,
   eight expected exit 1, optional sequence conflict omitted.
2. Seed persistence, three searches in one process, consuming 3735928559 twice and 17.
3. Interruption behavior through Rook2 tools/check_live.py on the eight released
   interrupted-session fixtures, 24 searches and 52 posts in eight processes.
4. Twelve independent games from accepted-games-v1.json using the released game
   comparator. Four Main, four Openings and four Switching games, one fresh process
   per game, 632 searches and 5,801 semantic posts.
5. Continuous switching, four segments in one process with eight searches and 90 posts.

The released combine.mjs receives the fresh independent and continuous reports
unchanged. Independent reconciliation reconsumes the saved stdin, stdout and stderr,
image, native argv, placement, wait statuses and reports. Success requires
lane-outcome.json complete, independent-reconciliation.json verified, and the original
combine/report.json completeFocusedReplay. This is finite behavioral evidence only.
It excludes timing, mandatory component fixtures, full gameplay qualification and
source acceptance. No full game gate is invoked.

The --plan-only option writes a fresh plan and checks dependencies without touching
the measurement lock or launching an engine. The --smoke option runs only the standard
no-search seed-command checker on housekeeping CPU 4. The plan1/ and smoke/ directories
record those validations with the archived 5cf01208 image. The smoke report contains
no games, continuity, wire interruption tests, searches or timing.
