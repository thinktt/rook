# Depth3 sibling packet: count-only study

The isolated prototype counts actual direct-child demand for one fixed packet
policy. It does not start a worker, prepare speculative positions or measure a
speedup. The current v2 scope excludes direct quiescence handoffs and counts
them separately; see [the policy and limits](DEPTH3_PACKET_CENSUS-v2.md) and
[the scope correction](Q_HANDOFF_SCOPE_REPAIR.md).

The original source-only v1 is preserved in `source.patch`, `source-ready.json`
and `DEPTH3_PACKET_CENSUS.md`. V2 is bound by `source-v2.patch` and
`source-ready-v2.json`; raw workspaces stay under
`/home/legolas/rook2-experiments/workspaces/`.

V2 passed 10 census and seven existing prefetch focused tests, followed by one
generic feature-enabled build. Test threads requested 16 MiB stacks; the build
did not. The build has not yet run a replay. The diagnostic image is
`/home/legolas/rook2-experiments/depth3-packet-focused-20261102-01/rook2-census`,
SHA-256 `904e3c30fe314f4588512a187c47acc19b968524826e2b2964d453e1f2ad981b`.
Its [saved result](../../../../rook2-experiments/depth3-packet-focused-20261102-01/result.json)
has SHA-256 `5f82f3838034d574216648a849ef50f53f9afb7219a474f1b00c1354d78f48fd`.
