# Preserved-image matched TT-prefetch PGO repeat

Source-only setup for review. No preparation freeze or native/build/binutils/Git
work during the current Q quiet window. Write ownership is only this new
`tt-prefetch-repeat/` directory. Existing frozen setup, source, raw, images and
profiles are never changed. Parent announces/serializes any later native window.

The prior single-observation PGO result was ON3/retained3 -0.3502% and
ON3/OFF3 -0.6960%. That observation does not establish stability. This separate
study makes exactly two fresh matched observations/cell using the same preserved
bytes: retained c2423 and candidate2bf44c OFF3/ON3. It does not retrain, build,
merge, warm up, idle, retune, qualify, adopt or select an image after data.

Exact image SHA256:

- retained: `c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da`;
- candidate OFF/ON: `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`.

Both inventory hooks are requested in all three configs, with `--threads=3`.
Only ON3 adds `--tt-prefetch`. The canonical profile remains
`cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b`.
The prior original pipeline remains failed at sixth-stage exit1 with
`KeyError('dispatches')`; its first repair's AST admission failure and passing
v2 saved-data audit are preserved. The v2 result SHA256 is
`80859994d751d33a3160c1ff6989ca15d7e7db405e72c29bece6f601733d4f98`.
Those receipts/statuses, source/profile/use-build identities and exact images
are checked before and after the new lane. No prior native life or merge reruns.

Prospective schedule, fixed before freezing:

1. Round1 visits the released original54 order. For original case indexi, rotate
   `[retained3,off3,on3]` left by `i%3` and run each config once.
2. Round2 is the exact reverse of the entire162-life round1 sequence, with
   `repeat=2`: reverse both case order and that case's configuration order.

Each config occupies every within-case slot18 times/round,36 across both rounds;
each case/config is observed exactly once/round. Total324 fresh processes,
no warmup. Exact reversal creates one back-to-back midpoint cell, still separate
fresh engine processes. Preserve that known order/cache limitation. There is no
automatic retry or replacement observation, regardless of performance direction.

Coordinator14 and actual white/black helper TIDs6/4 are verified before any
protocol input using the unchanged supervisor/gate. H is0-3,8-13; siblings15/7/5
remain unassigned by us. Starting on H does not require14/6/4 in the inherited
runner mask; child affinity can expand within the actual cgroup cpuset and fails
closed if targets are unavailable. Apply the existing housekeeping task masks before each life and restore them
after collection. No global/host/privileged isolation changes. Guest affinity
does not prove exclusive host isolation.

One fresh1800-second monotonic pipeline includes all324 lives, gaps, restoration
and independent saved-data audit. Each life is capped180 seconds and the same
absolute deadline. Existing wire/stdout8MiB and stderr1MiB caps apply. Final audit
is capped120 seconds, clipped to that same deadline, with64MiB stage logs.
Runner PID/start ticks are recorded for STOP. SIGINT/SIGTERM uses existing owned
native cleanup/direct-parent joins; only the independent auditor is supervised
as a final pure-file child. Every failure and started/completed output remains in
the fresh raw root. No clock reset, extension or retry path exists.

The unchanged own-PGO `run_lifetime` supplies the strict original replay check,
placement gate, go-write-to-move tap, whole native wait4 CPU/wall/RSS and native
exit/join receipts. `reconcile.py` is separately executed with subprocess creation
disabled and independently reparses every raw stdin/stdout/stderr/PV/post/move/N/R,
exact argv/image/worker count/mask and receipt. It verifies324 unique native PIDs,
all enabled3 readiness reports, schedule balance, restored masks and hashes. All
prior/audit bindings stay truthful; the prior pipeline status is never rewritten.

External `reconciled.json` retains every round/case/config wall/CPU/RSS value,
per-round totals/ratios/breadth/outliers, combined totals, paired-case effects and
round2/round1 drift. Logical completion has no performance threshold. Two fixed
observations describe stability in this window, not statistical significance or
qualification. Joint-profile/code-layout effects, order/cache carryover and host
drift remain; peak RSS is not allocation size. No fresh PGO lowering/cache-cause
or adoption claim is made.

Repository preparation contains source/tool and a few prior evidence/image pins;
all new per-life raw hash catalogs and bulk data stay in the external raw root.
No build/merge/profile or unused broad fixture framework is added.

After parent review and outside the current native quiet window, source freeze:

```
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/tt-prefetch-repeat/freeze_source.py --reviewed-source
```

After the parent announces the new window, launch once with a fresh raw root:

```
taskset -c 0-3,8-13 /usr/bin/python3 experiments/multicore-feasibility/tt-prefetch-repeat/pipeline.py --preparation experiments/multicore-feasibility/tt-prefetch-repeat/preparation.json --output /home/legolas/rook2-experiments/tt-prefetch-repeat-20261101-01
```

The pipeline's final independent child writes `RAW/reconciled.json`; the parent
then records that child's actual command/PID/exit/hashes and terminal status.
An optional saved-only re-audit is `reconcile.py RAW --output FRESH_JSON`, still
subject to the original new1800-second clock; it cannot create native processes.
No preparation manifest exists before the explicitly reviewed source-only freeze.
