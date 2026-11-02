# Fixed actual-child-map three-case campaign (prospective)

Source only: the parent reviews and pins these NEW campaign files and final
`idle.py` bytes before any launch. No engine, build, test, timing, Git, binutils
or preparation/freeze command was run by this source task. Existing files are
unchanged. The failed synthetic fixture setup remains explicit in admission.

Use the preserved generic d71 image in `single-owner-20261028-01/rook2-candidate`
(SHA d71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d)
and the single generic candidate in `actual-child-map-generic-20261102-01/rook2-candidate`
(SHA 3177eafd18df237cd40f2edf24ad52d3e19a5e350d3d9698ce3d1623f73b3065).
No rebuild, PGO, retry, tuning, gain threshold, qualification or adoption.

The three configs are retained3 (`--threads=3`), candidate3 (`--threads=3`),
and candidate4 (`--threads=4 --experimental-actual-child-map`). All request both
`--owner-local-inventory --q-owner-local-inventory`. Only candidate3/4 request
`ROOK2_ACTUAL_CHILD_MAP_REPORT` through the tested collector's explicit flag.
Colors remain evaluator3 in both actual3/4 processes. H is exactly0,1,8-13 for
all configs; unique role names pin owner14,white6,black4,and candidate4 map2.
The campaign reapplies H before each of39 native lives and restores original
housekeeping masks after all lives, or on the first failure.

Schedule is fixed by `campaign_common.schedule()`. First run exactly one idle
life/config in retained3,candidate3,candidate4 order using the parent-reviewed
`idle.py`; each has startup,250ms idle,normal quit and a30s own cap. Then9 warmups
and27 measured Search lives: cases35,08,43; three configs per case. Warmups rotate
config order by original case index. Measured rounds1,2,3 rotate case order by
round-1 and config order by original case index+round-1. Each case/config has
one warmup and three measured lives, occupying each config slot once. No life
is repeated after failure. Inner collect labels remain warmup=false/repeat=1;
the frozen outer ordinal/warmup/round/case/config/slot labels are authoritative.

Every Search life runs tested `four-thread-placement/collect.py --limit-seconds
180` and then its standalone saved-data `audit.py`. The outer stage function is
reused unchanged from smoke.py: nested SingleLifeOwner, identity-safe unreaped
children, signal forwarding, bounded own-tree cleanup and real exit receipts.
Search stages allow198s including18s supervision reserve; standalone audits40s;
idle stages48s include18s reserve. One absolute1800s clock starts at campaign
entry and includes admission,39 lives,36 standalone audits,cleanup/restoration,
and the final saved-data campaign audit. There is no clock reset. All stage
commands/stdout/stderr/waits and per-life raw/oracle/placement/work evidence stay
external. The final auditor forbids subprocess creation.

`campaign.py --prepare EXTERNAL_PREPARATION` is a later parent-only source freeze:
it records the exact schedule/configs/limits and hashes source72/control69,
source-ready/repair/proof,images/build receipts,smoke/focused/control evidence,
frozen collector/dependencies,final idle source and all NEW campaign sources.
The successful synthetic10-case suite and failed pre-spawn -01 fixture/source
are preserved and pinned. The preparation is external; no bulk hash catalog is
added to this repository. Runtime and saved audit check all pinned bytes again.

Prospective commands, not executed:

```
taskset -c 0-1,8-13 /usr/bin/python3 -B campaign.py --prepare /home/legolas/rook2-experiments/actual-child-map-campaign-setup-20261102-01/preparation.json
taskset -c 0-1,8-13 /usr/bin/python3 -B campaign.py --preparation /home/legolas/rook2-experiments/actual-child-map-campaign-setup-20261102-01/preparation.json --output /home/legolas/rook2-experiments/actual-child-map-campaign-20261102-01
taskset -c 0-1,8-13 /usr/bin/python3 -B campaign_audit.py /home/legolas/rook2-experiments/actual-child-map-campaign-20261102-01 --output /home/legolas/rook2-experiments/actual-child-map-campaign-20261102-01/terminal-audit.json
```

The runner executes one final saved-data audit as its last supervised stage,
after housekeeping restoration. Its explicit `--collection-stage` admission
requires75 prior successful stages and a complete restored collection, while
reporting the final pipeline exit as pending. Only after its actual exit0 and
post-run input/clock checks may the runner mark campaignAccepted. The default
standalone auditor additionally verifies the actual complete76-stage terminal
pipeline; it never admits failed or truncated original stages. A later saved
metadata re-audit records its own time and does not invent another native life.

Acceptance requires original exact replay/oracle/placement/full-stream checks
for every life, typed cold N/R and exact `map_report.validate_campaign_work`
across ALL same-case candidate3/4 lives, including warmups and all rounds. The
rounded released oracle is never treated as an exact N/R reference. All39 idle
and Search lives must close normally with real wait4 evidence. Idle3/4 require
zero native N/R and zero worker activity; idle colors use the zero-dispatch rule.

External results retain full per-life wall/CPU/RSS,colors readiness and map
statistics, measured per-case ranges/medians,per-round totals and sums of case
medians. Compare4 to same-image3 and retained3 descriptively. Three selected cases
and three observations/cell do not establish generality or stability; code layout,
extra CPU and scheduling differ. No cache cause or performance adoption claim.
