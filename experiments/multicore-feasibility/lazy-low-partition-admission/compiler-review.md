# Compiler decision

Accept the exact08052dda generic image for one fixed old/new1/4 screen.
The fourteen affected tests and saved compiler evidence establish the intended
mechanism; profitability remains unmeasured. Canonical source and retained PGO
images stay unchanged. This selects no PGO, adoption or qualification.

I inspected both saved compiled owners. Ordinary order_by at0x5b8f0 skips
the low store at0x5b984 while first remains512, and returns at0x5ba8d before
sorting or copying. Q order_with_scratch at0x406e0 similarly skips0x409ef
and returns at0x40a9d. Both still score every original input. The first
nonempty preferred prefix invokes memcpy at0x5ba5a/0x40a27, with2*low bytes;
later low appends, original gap6/1 sorting and output copies remain.

These are complete compiled variants. New first/low tests, ordinary low-count
spill and Q pending-move spill are real costs. Ordinary local reservation stays
0x48; Q increases0x78→0x88. Ordering bodies grow141/192 bytes; whole text
609275→609611 bytes. The gap helper at0x404f0 is unchanged. Saved callers retain
their sizes and reservations. No allocation or score calculation disappears.

The independent Sol review agrees; its memo remains external at
`/home/legolas/agent-memos/imp2-sol-lazy-low-backend-20261103.md`.
Source, call-site and saved GOT-slot associations identify the owners; indirect
targets were not independently decoded from relocation records. That limits
callee attribution, while the bypass branches and copy instructions are direct
evidence. Neither static instructions nor these finite controls predict a net
search gain. The screen must price mixed lists, callbacks, prediction and layout.
