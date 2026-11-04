# Frozen compiler/test admission

The owner resumed the goal on 2026-11-04. No native admission clock began before
the pause. Preserve the completed 2026-11-03 metadata receipts; the fresh preflight
and final binding renew only the resource observation and its constants.

- Exact source-ready: `9239d4a7e2b75969e3571e812c805bd82261eb51945419eda35a8776453eb4cf`.
- Preparation: `/home/legolas/rook2-experiments/ordinary-post-probe-snapshot-admission-preparation-20261104-01.json`, SHA256 `e2436a7e6885217e896da6983c550a811bc06026784d490cd37ccbd6c653df41`.
- Final setup: `/home/legolas/rook2-experiments/ordinary-post-probe-snapshot-admission-source-check-20261104-01/final-setup.json`, SHA256 `94d3a88a1277d1a7afe67813d5ced8414c64245d88dd90d6ab283e1bb958e385`.
- Fresh preflight: `ordinary-post-probe-snapshot-admission-preflight-20261104-01.json` in the external evidence root, SHA256 `3a75d30ec4eb9710b074064465ac4f450b212f39d4e1b48260e3a7c66aaa378c`.
- Parent review: `ordinary-post-probe-snapshot-admission-parent-review-20261104-01.json` in that root, SHA256 `d73ed99e5fecea2c54775373fbca24206312137150f4703bee5697bfca80c3b0`.

Imp2 verified all 267 input pins, exact seven default plus one branch-feature
control, and unchanged caps. Normalizing only the renewed preflight constants
recovers the previously reviewed common-body SHA256 `f2081628c84d0e916dab2cbe06d1457179fd915b7cf6d0ad526257b38baee8a2`.
Final preparation/import/whole-JSON checks and preflight actually exited zero;
no test, build, capture or native admission has run at this checkpoint.

Select exactly the [plan](plan.md): eight existing controls, one matched generic
build and saved compiler inspection. One 900-second main-entry clock covers all
stages and the single independently joined terminal checker. Per-test 60 seconds,
generic build 300, capture 60 and checker 90 include their declared cleanup;
every deadline clips to the original clock. H8 is `0,1,8-13`. Imp3 confirms no
conflicting jobs and will honor activation through explicit terminal release.

The compiler decision remains manual and pending: establish the actual snapshot
placement around draw/TT returns and miss continuation, plus replacement moves,
frame/call and constructor costs. No timing, PGO, broad qualification, source
integration or additional variant is selected. The retained `4c6` and measured
`28f` artifacts and their profiles remain preserved.
