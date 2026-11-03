# Rook owner observation at 10ms

Six lives passed strict replay: 70 posts and macro work projection, without final N/R accounting. The 35 pair gated remaining cases. Unchanged `4c6` used mode4, both hooks and TT prefetch.

| Case | Variant | Search ms | Native wall ms | Whole CPU s | Peak RSS KiB |
|---|---|---:|---:|---:|---:|
| 35 | unloaded | 2914.591 | 2924.717 | 11.658300 | 20728 |
| 35 | armed | 2934.083 | 2968.298 | 11.745122 | 21572 |
| 08 | armed | 301.524 | 336.661 | 1.216092 | 21788 |
| 08 | unloaded | 300.889 | 311.653 | 1.205051 | 20752 |
| 43 | unloaded | 2690.874 | 2701.484 | 10.762093 | 20580 |
| 43 | armed | 2713.924 | 2753.628 | 10.864869 | 21588 |

Armed 35/08/43 delivered 293/30/271 owner samples, zero missing overruns/errors. All 594 comprise 578 main-image, 16 library/other, zero unknown-main. Recognized wait/spin was zero; this partial category does not exclude inlined/unrecognized waits. Helpers were unsampled.

Parent environments asserted sampler keys absent; injection occurred only in the native child. Actual native identity, selected environment and DSO mapping proved armed/unloaded state before input. Parent maps were uninspected.

Constructor-arm through destructor-disarm sampling includes post-arm startup/root setup/shutdown. Earlier loader/prefault and post-disarm dumping are unsampled but remain in whole-native metrics. Search endpoints use controller boundaries. Wait4 CPU/wall/RSS include the forked Python pre-exec prefix; that prefix can dominate peak RSS. RSS is not Rook heap or allocation attribution.

Joined controller and four mapping/validation waits returned 0. Completion: 14.516s within the original 600s main-entry clock; imports precede main. All 42 owned PID/TIDs were absent; H8 and 241 housekeeping entries restored. [results.json](results.json) binds setup, terminal, actual wait and root check; full PC tables/maps remain external.

No exposed-work, critical-path or causal overhead/speed claim; no rebuild, retry or extra symbolization.
