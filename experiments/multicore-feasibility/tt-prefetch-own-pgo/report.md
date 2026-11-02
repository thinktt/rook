# TT-prefetch own-PGO/full54: saved-data closure

ON3 totaled 58.170128s across original54, versus 58.374559s retained c2423 (-0.3502%) and 58.577857s same-image OFF3 (-0.6960%). It was faster on45/54 and43/54 cases respectively. These are single-observation descriptive totals; c242 remains retained.

All324 training and540 comparison outputs were reconciled by the corrected saved-data audit. The original pipeline remains **failed**: its sixth stage exited1 with `KeyError('dispatches')` because readiness aggregation requested counters from disabled1/2 reports. The first repair then failed `summaries.changes==1`: it matched `ast.Dict` instead of the actual `dict(...)` keyword, before any data audit. Both failures, scripts, outputs and restored housekeeping remain unchanged. The passing v2 changed only failed-status/stage admission and enabled3 summary selection; it revalidated all864 lives, profiles, source/image/argv/work/placement/hashes and masks, with no engine, build, profile or merge rerun.

One3600s clock covered the campaign and repairs. The v2 audit took18.180s and its receipt finished before the original absolute deadline; no clock reset occurred. Ordered original posts matched:3744 training and6240 comparison,624 per comparison configuration. Readiness summaries cover exactly162 enabled3 reports;324 disabled1/2 reports and54 absent serial reports were still validated. Absent counters were not imputed as zero.

Original54 ran once in each of ten configurations, rotating order by case index modulo10 (four slots6 times, six slots5). Both inventory flags were requested in all research modes; ON alone adds `--tt-prefetch`. Serial5cf kept its original argv. Actual placement was owner14, mode2 helper6, mode3 white/black helpers6/4; H0-3,8-13, with siblings15/7/5 unassigned. All native lives exited/joined and recorded masks were restored. Training used original54 once in each OFF/ON1/2/3 mode: one equal-weight324-profile merge, one actual independently byte-identical remerge, and one use build. Later audits reused that saved remerge.

| Configuration | Search s | CPU s | Whole-life wall s | Other wall s | Mean/max peak RSS KiB |
|---|---:|---:|---:|---:|---:|
| serial1 | 69.389639 | 69.472630 | 69.807125 | 0.417487 | 22184.4/68816 |
| retained1 | 70.159797 | 70.247738 | 70.580481 | 0.420684 | 22250.6/68860 |
| retained2 | 65.250486 | 130.543820 | 65.735132 | 0.484646 | 22427.2/68908 |
| retained3 | 58.374559 | 175.134245 | 58.868306 | 0.493747 | 22400.3/68948 |
| off1 | 70.416492 | 70.503722 | 70.842016 | 0.425525 | 22239.2/68664 |
| on1 | 69.736466 | 69.822996 | 70.164523 | 0.428057 | 22240.4/68796 |
| off2 | 65.003459 | 130.052485 | 65.499314 | 0.495855 | 22421.5/68908 |
| on2 | 64.772942 | 129.589349 | 65.262554 | 0.489613 | 22459.7/68872 |
| off3 | 58.577857 | 175.752557 | 59.070730 | 0.492873 | 22367.2/68940 |
| on3 | 58.170128 | 174.524990 | 58.666098 | 0.495970 | 22377.3/68900 |

| Comparison | Search delta | CPU delta | Faster/slower/tied cases |
|---|---:|---:|---:|
| on1Vsoff1 | -0.9657% | -0.9655% | 50/4/0 |
| on2Vsoff2 | -0.3546% | -0.3561% | 38/16/0 |
| on3Vsoff3 | -0.6960% | -0.6985% | 43/11/0 |
| on1Vsretained1 | -0.6034% | -0.6046% | 42/12/0 |
| on2Vsretained2 | -0.7319% | -0.7311% | 48/6/0 |
| on3Vsretained3 | -0.3502% | -0.3479% | 45/9/0 |

OFF versus retained Search deltas were +0.3659% (14/40 faster/slower), -0.3786% (36/18), and +0.3483% (25/29). ON1 remained +0.4998% above accepted serial5cf. ON3 was -16.1689% in Search wall versus serial, using 2.5121× its whole-life CPU. ON3 used 2.4995× ON1 CPU. Peak RSS is a lifetime peak, not allocation size.

| Comparison | Worst relative slowdown | Largest added Search wall |
|---|---|---|
| on1Vsoff1 | profile-47 +0.5065% (+5.972ms) | profile-47 +5.972ms (+0.5065%) |
| on2Vsoff2 | profile-36 +1.9249% (+4.875ms) | profile-49 +12.659ms (+0.5693%) |
| on3Vsoff3 | profile-15 +0.8312% (+1.894ms) | profile-50 +6.149ms (+0.4777%) |
| on1Vsretained1 | profile-26 +0.8152% (+3.946ms) | profile-17 +13.124ms (+0.3859%) |
| on2Vsretained2 | profile-03 +1.0826% (+0.388ms) | profile-20 +2.902ms (+0.2808%) |
| on3Vsretained3 | profile-25 +1.6983% (+12.375ms) | profile-52 +22.238ms (+1.0494%) |

Identities: source70 is unchanged from the generic TT derivative; its complete map is pinned by `preparation.json` (historical base19a1c1b8 alone is not the derivative identity). Builds used Rust1.85.1/LLVM19.1.7 GNU generic x86-64 opt3/ThinLTO/oneCGU/debug1/panicabort and use-only profiled ExtTSP. Before/after source/tool/profile checks and independent source archives passed.

- Candidate PGO image: `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`.
- Instrumented image: `f9cc930996fa728208325550d698e7d8cd2fea2b370ba7f597854e7e01757d99`.
- Canonical and independent profile: `cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b`.
- Retained c242: `c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da`; accepted serial5cf: `5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a`.
- Passing saved audit: `80859994d751d33a3160c1ff6989ca15d7e7db405e72c29bece6f601733d4f98`.

The six-mode joint profile and code layout differ from retained c242; same-image ON/OFF comparisons and OFF/retained drift are reported separately. One observation per cell cannot establish repeatability or significance. Training is not performance evidence, and guest placement does not prove exclusive host isolation. The historical outlined/GOT proof applies to the generic image; no fresh PGO-image lowering, issued-hint/cache-hit census or cache-cause claim is made. This record makes no qualification, threshold or adoption claim.

Bulk raw remains external: `/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01` and the two `tt-prefetch-own-pgo-saved-audit-20261101-0{1,2}` directories. The passing v2 `result.json` contains all per-case tables, row/profile bindings, complete raw checks, source maps, readiness and repairs. Repository `results.json` is the compact numeric extract; `closure.json` binds this report, results and original failure/passing receipts. No frozen input or old raw file was changed by this reporting step.
