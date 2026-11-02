# Q caller-owned payload: park after compiler inspection

The final continuation passed Q-inventory6 and TT-prefetch7, built once, and
captured both complete consumed Q/Node::child bodies and their source mappings.
The earlier successful default6, branch6 and inherited Q9 were admitted from
saved logs without rerunning them: **34 successful test executions** across five
stages, zero ignored. The generic build matches a38's actual library/binary
options and exact toolchain; no PGO or standalone engine search ran.

The hoped-for clean removal of transport did not occur. The final Option
extraction is gone, but initialization still returns a temporary Node and copies
it into the payload:

| Path | Retained a38 | Candidate |
|---|---|---|
| Screened child | After surviving reply screen: memcpy136 at0x4b1b4 plus field transfers | memcpy176 at0x4b089 immediately after Node::child, **before** repetition/reply rejection |
| Surviving Option | memcpy136 at0x4b3b6 plus field transfers into recursive local | Recursion borrows payload; extraction removed |
| Unscreened/direct child | Node::child writes final recursive local at0x4aa7b | Temporary return at0x4aa82 followed by **new memcpy176** at0x4aa98 |

Candidate addr2line maps the new calls to Option::insert/Q474 and
Option::get_or_insert_with/Q517. Register/address setup shows temporary
rsp+0xf0 copied to payload rsp+0x2b0; recursion receives that payload. The old
0x88 calls alone were not complete Node copies: adjacent field transfers also
matter. Node::child remains byte-identical,937B, and retains its two160B internal
copies. The parent160B snapshot and variable-length PV copy also remain.

Both images have one Q body at0x4a0a0, reached by two ordinary call sites and its
recursive call. Q shrinks5617→5535B; fixed local reservation1208→1000B. Both save
six registers48B and use at most32B transient outgoing arguments, giving own-frame
maxima1288→1080B below entry RSP, excluding the incoming8B return address and
callees. Whole-body call sites stay53; memcpy sites stay4. Static RSP-referencing
sites337→329 and RSP-mov sites256→253 are not dynamic traffic or an exhaustive
register-spill classification. Full bodies remain external for review.

**Recommend park without timing.** The screened copy moves earlier and becomes
payable on discarded probes; the direct path gains a transfer. Historical35
screening counts had265279 reply2 discards versus at most18738 repeated/reply0/
reply1 survivors before later safety/cutoffs. This is selected-case occurrence
context from another derivative, not a speed/cost bound. Smaller code/frame may
matter, but this lowering does not establish a worthwhile transport saving.

Two failed attempts remain intact: -01 compiled but failed three bad fixture
assertions (3pass/3fail); separate v2 changed only tests/cfg(test) witnesses.
-02 default6/branch6/Q9 all exited0, then the validator rejected an extra ninth
name because its original digit-excluding pattern missed ply64. A separately
pinned saved-only correction admitted that real log; it did not invent a pass
or rewrite the failed receipt. The original1800s start/deadline was inherited.
Final native pipeline ended609.399s after that start; no successful stage was
rerun for the metadata correction. Test child stacks were16MiB; build/backend
environments removed RUST_MIN_STACK. Builder read-only Git metadata was authorized.

All frozen sources, patches and pins remained unchanged. Every recorded stage
leader was reaped without cleanup signals or retained matching identities. The
three housekeeping windows/restorations remain separate in results/raw receipts;
supervisor affinity returned to CPUs0–3,8–13. No timing, additional build,
source promotion, PGO or qualification is recommended.

Raw: /home/legolas/rook2-experiments/q-caller-owned-child-focused-20261102-01,
-02 and -03. The candidate is -03/rook2-candidate,
SHA2567d1026881c9fc11ce6ea4a6a35bedbd0bbb1e7b065e5012482b183c524b5438f.
