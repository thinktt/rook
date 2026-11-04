# Frozen generic timing screen

Imp2 accepts the repaired focused/compiler admission and selects exactly the
[fixed screen](plan.md). No build, test, capture or profile repeats. Candidate
`c496e80f` and retained `9eeb6461` compare in one/four-thread modes on original
35/08/43: 12 warmups, 48 measured searches, 700 ordered posts and four idle lives.
Each measured configuration occupies all four rotation slots per case. All 30
single-thread CPU/wall guards apply, including warmups.

- Preparation: `/home/legolas/rook2-experiments/ordinary-post-probe-snapshot-screen-preparation-20261104-01.json`, SHA256 `3adf047b3290d66a1df9061e477468ffa8bada80f10fdea40d05f04cd41446e7`.
- Final setup: `/home/legolas/rook2-experiments/ordinary-post-probe-snapshot-screen-source-check-20261104-02/final-setup.json`, SHA256 `041431c662a430a59ab240bdc8f4874bdebdbad983323e88cc8bc7fd8177e86e`.
- Fresh preflight: `ordinary-post-probe-snapshot-screen-preflight-20261104-01.json` in that external root, SHA256 `ea71abe1f2a0ee1c0c6447ace5db59b5f6d50dcb0484bda59e71b5fbd4507c45`.
- Parent review: `ordinary-post-probe-snapshot-screen-parent-review-20261104-01.json` in that root, SHA256 `3e02bd822588ce49f4c06493f4b1592552ce55cd02648b672d4c3ffc6bd423a2`.

Root verified all 141 pins and final zero-exit metadata/preflight checks. Only
preflight constants changed after the reviewed common body; normalizing those
recovers SHA256 `376811370c662dc9e4f82559c629d4d776332c26977fe2eea798e1990d96b33d`.
Actual H8/native-role fixtures, whole-JSON roundtrip, median/range and deadline
checks passed. No timing clock has started at this checkpoint.

One 600-second RUN-main-entry clock contains collection450, life180 including
cleanup8 and saved/sole terminal checkers90, each clipped to the original clock.
Owner14, helpers6/4/2, siblings15/7/5/3 idle; H8 `0,1,8-13`. Imp3 confirms no
conflicting work and will honor activation through explicit terminal release.
Report the full source/layout variant with ranges, CPU, wall and RSS; no assumed
gain, causal subtraction, automatic PGO, adoption or qualification.
