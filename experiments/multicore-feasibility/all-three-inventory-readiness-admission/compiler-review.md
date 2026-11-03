# Owner compiler decision

Accept exact generic a0d4ec85 for one fixed old/new1/4 screen. Eighteen affected
controls pass, and the compiled code implements the changed scheduling hint.
No speed, PGO, adoption or qualification is inferred.

The two actual hook-bearing full_prefix owners are0x5c7b0 (Q) and0x5d770
(ordinary; retained0x5d760). Their existing0x1b8 local reservations remain.
Both first load the two color done epochs. Only if both match do new loads
at0x5d069 and0x5dfe7 read pawn.done at Shared+0x2a0; a mismatch enters the
existing inventory path. These are ordinary x86 loads implementing the source
Acquire operations. Readiness is inlined, with no new lock, allocation or helper
call. Conditional generation and completion blocks also change placement: the
screen prices this complete variant, not an isolated atomic-load cost.

Source checks preserve token/terminal guards and every completion/cache body.
Actual complete remains0x4ad20,2174 bytes with0x168 reservation and the same
instruction/control shape. It is not byte-identical: two cold LEAs relocate
panic metadata. Mode3's color-only readiness remains separate. Whole text
grows609275→609307 bytes and rodata327860→328012; no runtime geometry or latency
claim follows from these sizes. No layout padding or protocol variant was added.

The hint consumes no scalar output, retires no Flight and changes no logical
charge. It can expose useful generation while pawn is pending, or waste/extend
that work. Current owner samples identify neither population. Retain both hooks,
fixed source and original finite screen; do not add an observer or tune policy.

Attempt01 failed during JSON preparation equality before any native stage.
The serialization-only correction and failed receipt remain separate. Successful
attempt02's own900s clock, actual waits and saved terminal evidence establish
the admitted artifact. No continuity with an unrecorded attempt01 clock is claimed.
