# Actual-child map startup and ownership smoke

The same generic prototype image passed one released profile-08 replay at each
of three and four actual threads. Each produced all 10 expected posts and the
same exact owner work: N=614,127 and R=20,903. The saved raw replay, wire,
placement, native exit, and worker report were audited independently. The four
threads were observed on owner14, color helpers6/4 and map helper2; the helper's
final report was valid, closed and had no outstanding job or error. The native
processes exited normally and the temporary housekeeping affinity was restored.

In the four-thread life, 424,745 eligible attempts led to 347,201 submissions,
103,173 ready maps used and 244,028 completed results discarded. These counters
show that the path was active; this single smoke life is **not a performance
comparison**. Image SHA-256:
`3177eafd18df237cd40f2edf24ad52d3e19a5e350d3d9698ce3d1623f73b3065`.

Before the engine lives, ten synthetic invalid-ready, role/mask, gate, and
abnormal-process cases all withheld input and retired their owned processes. An
earlier synthetic attempt failed before spawning its fixture because of a string
escaping error; it was preserved and the corrected fixture was run separately.
These controls use dummy processes and do not substitute for actual engine
startup. The separately run Node-SIGKILL adoption control recorded source hashes
only after execution, not independently before it.

The reusable supervisor is [smoke.py](smoke.py); focused source/test coverage and
the child-preparation-only runtime-test limitation are in
[focused-report.md](focused-report.md). Raw evidence remains outside Git:

- Smoke: `/home/legolas/rook2-experiments/actual-child-map-smoke-20261102-01/`;
  result SHA-256 `729686d706859a148d9f9cf282d6142372cb26a31fb6803e5e606d26939e3496`.
- Corrected synthetic controls: `/home/legolas/rook2-experiments/four-thread-synthetic-negatives-20261102-02/`;
  result SHA-256 `ab643513390af3413bf9d548186f778f88861fbbd52e241c2adc34d6a850f061`.
- Failed synthetic setup: `/home/legolas/rook2-experiments/four-thread-synthetic-negatives-20261102-01/`;
  result SHA-256 `71368e11a89df3d6cf5ae301be802b7edb98b71768ae98694263e167a626d6fd`.

The map helper is pinned to guest CPU2. Host housekeeping is allowed on the
corresponding host core, so the observations do not establish host-core isolation.
No PGO, adoption, external gate, or qualification follows from this smoke.
