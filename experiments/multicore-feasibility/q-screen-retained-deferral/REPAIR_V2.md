# V2 test-domain repair after preserved branch compilation failure

V1 default six controls passed, including the actual owned-root deferred discard
and admission witnesses. Branch compilation then exited101: the test's blanket
Send+Sync assertion covered the existing branch journal Rc<RefCell<Log>> sink.
That feature deliberately lacks the production default's auto traits.

V2 adds only cfg(not(branch-transactions)) around that compile-time assertion.
All production Rust files are byte-identical to V1; no engine or policy change.
Default assertion behavior remains the same. Original V1 source, patch, proof,
raw stdout/stderr, wait101 and restored affinities are preserved. Reuse the six
completed default controls; explicitly continue branch6, combined6, Q9,
inventory6, TT7, Node1+1, then one generic build and backend capture inside the
ORIGINAL1800s deadline. No automatic rerun or reset of the clock is authorized.

The frozen proof's retry wording is corrected here: ordinary scout retry keeps
the retained state left by its first visit; it does not restore inherited.
FULL leaves nonking unchanged and no retry reapplies Position. A conservative
independent bound is (30+64*5)*32768=11,468,800, within i32, without requiring an
exact rescan identity after every joined transition. Frozen proof bytes remain
unchanged. No timed engine replay, PGO or speed claim follows.
