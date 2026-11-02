# Exact-image checker-handoff repeat

Both fixed passes support retaining 9287 as the provisional measured choice. Its two-round mean full54 search wall is **57.598582 s versus 57.770969 s** for preserved 2bf (−0.298397%). Prior 2bf remains better qualified; exact 9287 has not inherited its regular12 or mandatory results.

| Round | Previous / new search wall s | Change | Previous / new native CPU s | Lower / higher cases |
|---|---:|---:|---:|---:|
| 1 | 57.636598952 / 57.443933804 | -0.334276% | 172.920749 / 172.349501 | 36 / 18 |
| 2 | 57.905338135 / 57.753229538 | -0.262685% | 173.719015 / 173.266514 | 38 / 16 |

Pooled search wall is 115.197163342 s versus 115.541937087 s (−344.774 ms); native whole wall is 116.198089418 s versus 116.531930051 s, and CPU is 345.616015 s versus 346.639764 s (−0.295335%). New is lower in 74/108 paired observations and 40/54 pooled cases. Of 54 cases, 24 are lower in both rounds, four higher in both, and 26 change direction.

Round 1’s largest saving/loss are case 35 (−29.783 ms)/case 42 (+6.953 ms); round 2’s are case 43 (−38.468 ms)/case 05 (+14.061 ms). The largest pooled saving/loss are case 43 (−65.949 ms)/case 42 (+12.510 ms). Relative extremes, all per-case drift and raw values remain external, with compact selections in [results.json](results.json).

Mean lifetime peak RSS (previous/new) is 22335.0/22347.6 KiB in round 1 and 22336.1/22371.4 KiB in round 2. Across both rounds, peak ranges are 19400–69012 KiB previous and 19428–68944 KiB new; RSS is not allocation size.

All 216 fresh lives passed strict original wire/work projection, actual owner 14/helpers 6,4 placement, exact argv/images, native/replay exits and enabled mode3 readiness audit. Round 1 alternates configuration order over original 54; round 2 exactly reverses its 108-life sequence. Each config occupies each slot 27 times per round. The separately supervised saved-raw auditor exited 0 and joined; 216 housekeeping applications restored 207 tasks without failure. Pipeline completed in 359.843 s within its original 1800 s deadline. No warmups, idle probes, retries, build, retraining, new profiles or merges occurred.

Both configurations use threads 3, both inventory hooks and TT-prefetch ON. Previous image SHA `2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9`; new image SHA `9287c579635cc224c84449fc59a74f632db0d2859110cb561935cd88bca5348b`. Their unchanged canonical profile SHAs are `cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b` and `84c8606ec0c336e9f8f7bec52fc6f3d193236cec8c9887049a40d0224f68072b`. Frozen preparation `d3afbf9a9a1221921c0ed472558b05f8b75f0aee2e95567501678caf2cf156d3` binds the prior closed 864-life audit, exact source 71, images, profiles and protected artifacts.

This describes two mirrored observations per cell in one window. Host drift, source/profile/layout, order/cache carryover and the back-to-back midpoint cell remain. Exact wire/work projection is not an independent cold final-N/R ledger; affinity does not establish exclusive host isolation. No fresh PGO lowering/cache-cause proof, significance, general speed, game strength, qualification or adoption claim follows.

Terminal pipeline state records the pure-file auditor’s actual command/PID/exit/log hashes after its in-pipeline result. The closure binds both records truthfully. Saved raw authority: `/home/legolas/rook2-experiments/q-checker-handoff-repeat-20261102-01/reconciled.json`, SHA `40e7cca7e366658bb0dc17840b6a3cfddf27120a26be0cf17039503dcdb0b52f`. Bulk maps stay outside the repository.
