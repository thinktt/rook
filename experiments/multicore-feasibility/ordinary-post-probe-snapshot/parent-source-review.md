# Parent source review

Imp2 independently verified source-ready SHA256
`9239d4a7e2b75969e3571e812c805bd82261eb51945419eda35a8776453eb4cf`,
all 228 baseline/candidate/canonical source-file pins, seven bound metadata
objects, applicable Cargo configuration and exact patch replay. Only
`src/ordinary.rs` differs; canonical paired76 and both existing reserves remain
unchanged. Receipt:
`/home/legolas/rook2-experiments/ordinary-post-probe-snapshot-source-review-20261103.json`,
SHA256 `5b566011678c7e7a64eabcf386c0dc082734bbaae786205b802044b86209a508`.

The short borrow covers only checked/query reads. Native entry charge, PV clear,
ordered draw/learning effects, mutating TT probe and return statistics remain at
their original points. The original owned snapshot follows a miss and precedes
every mutable evaluator use. The copied value cannot change through these safe
references; no new transition, Retained owner, allocation or unsafe code exists.

This is source acceptance only. The retained generic image's pre-probe memcpy is
a concrete static fact; the proposed image has not been parsed, compiled or run.
The eight listed existing controls are prospective, not passing receipts.
Compiler admission must establish actual copy placement/elimination and any
surrounding frame/call costs before a timing decision. No native lane, timing,
profile, integration or qualification is selected by this checkpoint.
