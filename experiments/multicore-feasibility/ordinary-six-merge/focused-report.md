# Ordinary six-chain merge focused admission

The reviewed v2 passed all three focused stages, followed by one offline, locked generic x86-64 build. No stage was retried and the Rust source was unchanged.

| Stage | Exit | Passed |
|---|---:|---:|
| Default ordinary merge | 0 | 8 |
| Branch-transactions ordinary merge | 0 | 9 |
| Existing default TT-prefetch, including actual recursion | 0 | 7 |
| Generic rook2 build | 0 | — |

Every test stage matched its exact expected names with zero ignored tests. The test child environments used `RUST_MIN_STACK=16777216`; the build child environment removed it. No production engine was launched. Test results do not establish normal-stack production replay or performance.

The preserved 70-file TT-prefetch baseline and 71-file candidate, both patch revisions and setup pins matched before and after. Total supervised elapsed time was 36.344s, within the single 1200s deadline and 300s stage caps. Stage CPU/RSS and actual test names are in `focused-results.json`; raw logs remain outside the repo at `/home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01`.

The generic build used the unchanged colors-three adapter. Its read-only Git metadata calls were explicitly authorized; no Git mutation was performed. Actual verbose rustc options for both library and binary matched the preserved a38 build: opt3, panic abort, CGU1, debug1, target-cpu=x86-64, library linker-plugin LTO and binary thin LTO. Toolchain records and executable hashes matched exactly; PGO mode was none.

Candidate: `/home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/rook2-candidate`  
SHA256: `21bc34bbc40f56c5f4b3ed6e2a76a0d84fdadf0713aba527ef4eec4a225a424f`.

All supervised children were reaped, with no cleanup signal needed or retained matching process identity. Housekeeping masks were restored; the supervisor returned to CPUs 0–3,8–13. Restoration is finite identity-checked evidence, including the existing adapter's leader fallback for newly created threads. Timeout cleanup captures owned groups while live, then uses PID/start-time checks after leader reaping; descendants absent from that point-in-time capture remain a stated fallback limit.

This admits focused exact-order controls and a generic image for parent review. It makes no speed, coarser parallel work, normal-stack production-life or qualification claim.
