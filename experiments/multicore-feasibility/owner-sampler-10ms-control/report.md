# Owner sampler: 10ms C control

Both C lives passed, unloaded then armed at 10,000µs, with native and joined-controller exits 0. The adapter completed in 7.184s within its original 60s main-entry clock, without reset or retry. All seven recorded PID/TIDs were absent; H8 and 243 housekeeping entries were restored before release.

Busy A/B delivered 100 samples each; all gaps were 6–14ms, with owner CPU/wall 0.999884/0.999849. Correct-region attribution was 100/100 and 98/100; two B samples were unresolved vDSO. Recursive work delivered 10; owner sleep/I/O-wait delivered 0 while helpers ran. Pending-I/O caused one expected interruption.

All 216 samples were recorded without overflow, wrong TID or error bits. Fourteen deliberate overruns (9 masked + 5 pending-I/O), one outside-phase sample and `clean=false` remain visible; other overruns were 0. Missing observations receive no PC weight.

Armed/unloaded gross wall rose 0.584%, joined CPU 0.151%; work-rate ratios were 0.999995/0.999711. One pair does not estimate exact overhead; fixed CPU-duration work can conceal displacement. Memory was not recorded.

[results.json](results.json) binds result `1a13bfef`, joined observation `91d38ca3`, setup `aa81b1d3` and unchanged C/helper/handler proof. No build, Rust/Rook life, separate auditor or universal-profiler admission occurred. The old 1ms outcome remains unchanged.
