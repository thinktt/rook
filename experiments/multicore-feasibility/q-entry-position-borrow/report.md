# Q entry Position borrow: compiler mechanism passed

The exact checker362 Q entry **160-byte Position snapshot is gone**, without moving it after evaluation or adding a screened-child transfer. This isolated source71 derivative changes only Q binding/scopes. No Position/Retained ABI split, ordinary change, unsafe code, retained deferral or child-storage variant was introduced.

All **51 exact test executions  / 30 unique names** passed: checker 6 default/branch/combined each, Q 9 default/branch each, inventory 6, TT 7 and Node 2. One matching generic x86-64 non-PGO build and complete Q/Node/Position-apply/ordinary captures passed. All 24 stages exited/waited 0, were reaped with no cleanup signals or owned survivors, and 205 housekeeping task masks were restored. The single 900 s preparation clock ended after 48.092 s. No repair or retry occurred. Exact names, receipts and saved-only revalidation remain external.

| Static property | Checker362 | Borrow fa49 |
|---|---:|---:|
| Q body |5790 B|5691 B|
| Q fixed locals |1208 B|1064 B|
| Q own maximum below entry RSP |1288 B|1144 B|
| Q static call sites |54|53|
| Q named memcpy sites |4|3|
| Q memory vector-operation sites |31|31|
| Q RSP-reference /RSP-mov sites |342 /256|312 /240|
| Whole .text |577259 B|577163 B|
| ELF |7935592 B|7935552 B|

Own-stack maxima include 48 B saved registers and at most 32 B transient arguments, excluding the incoming 8 B return address and callees. Counts are static; they are not dynamic traffic or speed estimates. Node::child remains 937 B, Position::apply_unchecked 1696 B and ordinary 10180 B. Child and Position-apply machine bodies are byte-identical; ordinary retains its sizes/call count 81/fixed locals 1256 B, with layout-relative bytes changed. Position::played_unchecked has no standalone symbol: its inline copy/apply/return sequence is captured inside Node::child.

This is a dataflow result, not just a missing call name. Reference Q copies node+0x10 to rsp+0x230 at 0x4a149. Candidate keeps the parent Node in r14, reads its fields directly, and stores only its Position pointer in rsp+0x40 on both checked 0x4a62d and post-selection 0x4a9a1 paths. The original mutable selection receives the same Node at 0x4a958. The Node pointer is preserved at rsp+0x80 and restored at 0x4af20 for later parent-field reads. Complete inline/vector/scalar bodies show no substitute whole-Position materialization. The 31 memory-vector sites retain the original AttackBits-view, Influence-scratch, child-tail, Option-tail and formatting groups; equal counts alone would not establish removal.

The two memcpy136 plus adjacent scalar/vector transfers remain at 0x4b241/0x4b438, corresponding to reference0x4b2d3/0x4b4e3. The first remains after repetition/reply screening. Direct child construction still writes the recursive local rsp+0xf0 at 0x4aa4b; no new pre-screen copy appears. Node::child still performs its two internal 160 B transfers at 0x23bd1/0x23beb around Position::apply_unchecked 0x23bd9. PV's variable copy remains0x4aca0. Ordinary's entry copy remains0x526f0. These retained transfers are separate from the removed Q entry snapshot; no sum of static sites is presented as dynamic bytes.

The initial shared borrow supplies check/observer entry at the original point; after unchanged evaluation, the long borrow observes the same Position because FULL changes only Retained. All retained writes, callbacks, panic/error order, history/probe/safety/child chronology and branch journal by-value event remain. Existing observed/stop/feature/special/retry controls passed; they are finite evidence. Tests used16 MiB threads, while build/backend removed RUST_MIN_STACK; production runtime stack behavior was not exercised.

Reference image 362f6081b8848e5fa75a25c6302ee62d959f4e2eb7b12df5fcbc4357aeaf9da0 is unchanged. Candidate fa49d19c5662edf7bbbf4e3acf16d5cfded0a64c3226260b85f7556e260eba9d and full raw evidence are at /home/legolas/rook2-experiments/q-entry-position-borrow-focused-20261102-01. [results.json](results.json) and [closure.json](closure.json) bind source/patch, exact recipes/options, source archives, images, exits, masks and the external 360-file hash manifest.

**Stop at this compiler result.** No engine replay/benchmark, PGO, qualification, adoption or timing follow-on ran. Static reduction does not establish net search speed.
