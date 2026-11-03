# All-three readiness: focused/compiler admission

Separate attempt02 completed raw admission: all eighteen literal default controls passed, nine worker and nine evaluator tests, with none ignored. Actual test ELF/output receipts are bound in [results.json](results.json). Feature-only branch/child groups were excluded. Tests used `panic=unwind` and a 16MiB test stack; production uses `panic=abort`.

Candidate source `ec185a68` contains 76 files, matching the paired baseline count, with exactly three existing files changed. One generic `a0d4ec85` was built; retained `9eeb` and its full saved lowering were reused. Actual codegen matched retained options: opt3, one codegen unit, debug1, x86-64, abort, thin LTO for the binary and linker-plugin LTO for the library. Identity fields remain recorded.

One candidate nm/annotated-objdump pass saved hint/completion/predicate/owner-hook source and callee contexts, prologues, frame/copy/call/text data. Owner compiler review accepts the inlined third-done check for one fixed generic screen; [compiler-review.md](compiler-review.md) records real loads, unchanged frames and branch-placement costs. This establishes no speed claim. Full 261-input maps and assembly remain external.

Attempt01 remains failed before any native stage: tuple spans serialized to JSON lists broke preparation equality. Its prep and failure receipt are retained. Commit `39023862` normalized only tool serialization and added a roundtrip guard. Attempt02 was separately selected with a new original clock; no exact old-clock continuity or successful-stage replay is claimed.

All five stage waits, joined controller and sole terminal auditor returned 0. State/terminal elapsed 26.050/37.381s within attempt02's original 900s main-entry clock; imports precede main. All ten selected PIDs were absent; H8 and 239 housekeeping entries restored. [closure.json](closure.json) binds actual joins/waits and root check.

No engine replay, timing, extra audit, PGO, qualification or adoption followed.
