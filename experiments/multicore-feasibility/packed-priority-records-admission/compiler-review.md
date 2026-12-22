# Packed priority records — numerical and compiler admission

**Closed without timing on 2026-12-22.** This records the completed admission
and historical recommendation. The proposed matched screen never ran, and the
candidate was not integrated. Unfinished screen adapters/plan are archived at
`/home/legolas/rook2-experiments/branch-closeout-20261222-01/packed-priority-records-screen/`;
the adjacent manifest records their verified hashes. No follow-on is selected.

The four groups passed all ten selected controls, none ignored. The matched
generic build, capture, saved checker and sole independent terminal checker
exited zero, within 47.156379 seconds of the original 900-second clock. All
twelve selected PIDs retired and H8 was restored. Source77 and its one fixed
representation stayed unchanged. Pre-native schema/preflight corrections remain
recorded separately; no native stage was repeated.

Candidate `7f04e5a3375e7f414a929989411f11559bf4d4dace5987bc321c48cf729763fd`
compares with retained generic `9eeb6461`. Saved lowering result SHA256 is
`c63cf733c0fca9f5c42d79aa471a8fec23c162274600d656a46eabf10838784f` under
`/home/legolas/rook2-experiments/packed-priority-records-admission-20261104-01/lowering/`.

Root inspected the actual sorter and both callers. At `0x4052d`/`0x405b9` one
64-bit predecessor is loaded, its high32 is extracted to a register and compared
unsigned. Equality stops shifting. The same loaded record is stored at
`0x40546`/`0x405ce`; no separate key-load then whole-record reload appears in
these loops. Move bits do not participate in the comparison. Both ordering
owners reach the private sorter at `0x404f0` through GOT `0x106af0`; Q reaches
its ordering owner through GOT `0x106bb0`→`0x40630`. Root independently resolved
those ELF relocations: external `parent-elf-proof.json`, SHA256
`7465e713fa2ad0bf8bc61d6582bc75178d3518f022321637cc24a7d95dcdc988`.

The other side of the tradeoff survives too. Low/preferred stores are now
64-bit, and output uses SIMD loads/shuffles plus scalar tails instead of either
old memcpy route. Wider record traffic and key extraction remain work.

| Static fact | Retained | Candidate |
| --- | ---: | ---: |
| Sorter symbol bytes | 481 | 312 |
| Q ordering symbol bytes | 1222 | 1442 |
| Ordinary ordering symbol bytes | 584 | 815 |
| Q ordering local reservation | 0x78 | 0x68 |
| Ordinary ordering local reservation | 0x48 | 0x38 |
| Recursive ordinary/Q reservations | 0x4e8 / 0x408 | 0x4e8 / 0x408 |
| Whole .text bytes | 609275 | 609547 |

Cold constructor zeroing grows 3072→4096 bytes. Main reservation grows
`0x93c8`→`0x97c8` (+1024), and Session::go_live grows `0xd268`→`0xda58` (+2032),
with workspace transport length `0xc00`→`0x1000`. These are static reservations
and initialization/transport lengths, not dynamic stack peaks or heap traffic.
The unchanged public legacy sorter has no normal-image symbol; public/branch
local-workspace frames are not quantified here.

A disjoint saved-file review agrees:
`/home/legolas/agent-memos/imp2-sol-packed-priority-records-backend-20261104.md`,
SHA256 `48276885ee18578c3a66981300a0338e5ee2aad4c4a035b8b4e1f2739af47435`.
No additional binutils, test or engine execution was used for either review.

The intended shift consolidation is real, with meaningful partition/unpack,
layout and startup costs. The historical recommendation was one fixed old/new
one/four-thread generic screen to price the complete variant; branch closure
leaves that recommendation unexecuted. Static instruction/symbol sizes establish
no dynamic sort population, savings budget, speed or PGO transfer. No tuning,
second representation, PGO, integration or qualification is selected.
