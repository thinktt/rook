# Cache-peer four-thread final source review

Sender: serial_repeat implementation subagent. Recipient: imp2 parent (/root).

Reviewed exact source03 against source-ready-v3: all 75 source-file hashes match. Applicable repository AGENTS and multicore mission read. No concrete memory-safety or deterministic-fidelity blocker found in this bounded integrated source review. This is source analysis, not behavioral qualification or exhaustive concurrency verification.

Actual PawnCacheCore moves into the parked pawn reader after all three startup acknowledgments. The mutex-protected installation slot is populated before fallible admission, and rejected installation is recovered only after real joins. Selection still probes full identity in its original 128 groups, preserves zero-identity/collision/descriptor chronology, and updates the actual core rather than a reconstructed cache. Mode changes recover that core; startup failure precedes transfer. Reset parks/drains the current flight, clears the remote core under a command/ack, then restores nesting. Completed selection survives abandoned output and owner unwind. Missing core/failure poisons evaluator operations rather than silently retrying selection or creating a fresh substitute.

Each request Release publishes one initialized packet to three Acquire readers. All three lexical input reads end before their separate output/done Releases. Successful completion requires all-three matching done Acquires, validates generations, copies scalar outputs, and only then clears Flight. Color-pair readiness is an inventory scheduling hint and never retires pawn input. Discard/outer cleanup waits for genuine parked/exited acknowledgments; shutdown joins every started reader before cache recovery and packet retirement. Terminal flags alone cannot authorize overwrite. Pawn core lives outside the caught reader kernel, so post-selection unwind preserves authoritative cache state. The SC registration latch and sleep mutex retain the existing lost-wake protection with the all-three predicate.

One pawn_chain body supplies inline/whole-worker/colors/cache-peer numerical pawn terms, structure weighting and progress rounding. Cache-peer uses exact supplied Influence and current root-bound weights; FRESH bypasses cache selection. Shared full_suffix performs retained updates, R publication, diagnostics, observer calls, tempo/composition and endgame finishing after completion. Ordinary/Q caller files remain unchanged. Inline Activity now follows weighted pawn/progress work; this explicit instruction-order change is priced by matched controls, not claimed absent. Branch-journal mode4 rejection precedes transfer, and child-preparation exclusion remains bidirectional.

Limits: read existing focused fixtures for held pawn input, color failure, spurious wake, startup/install rejection, reset/nesting, epoch exhaustion, cache collisions, supplied maps, mode transfers and owner unwind. I did not execute or independently re-audit the reported 38 focused / PGO / repeat lives. These tests use unwind-capable test builds; production panic=abort terminates the process and does not execute catch_unwind recovery or joined cleanup after a panic. Successful normal/error-return shutdown is a separate claim. Behavioral mandatory conformance and regular12 pre-gate remain outstanding for the exact PGO image; finite exact wire/work comparisons do not replace them or the externally owned full game gate. No production artifact change is requested by this review.

Reviewed file SHA256 identities:

- source-ready-v3.json: `73bb3a6b942b871d83ac7ae634f667e3e0c6e13b705294b4185d2dc1598fa41f`
- src/cache_peer_worker.rs: `7370fba09e219f2ec0140ab273412fa6ddd99d059b512585fd600da197ce5cf7`
- src/pawn_structure.rs: `139de4ed68c9528cee7adb36c788f0132d98cdae9b6f461d6b5074e257c52226`
- src/pawn_chain.rs: `eb3e1ac6af9dc894007d87f6164fc3d3dfce7f40c934237edd208affbf4b7422`
- src/evaluator.rs: `3149507bde1f805f04b7733330cfee8cffb278a67fb2ebd700dd5def99c40e32`
- src/cache_peer_worker/cache_peer_tests.rs: `c29285bc6576feb94a2794a8c88b6d27c18af7197c82818f0b1d008658d6904e`
- src/evaluator/cache_peer_tests.rs: `8d3c88f05e489b97932d4eef36c032a3d0117be57cad25612771f0623e623cb5`
- src/ordinary.rs: `53226503375a654295a79a6c480db6ad947ce4bd74226a091e5201f818517912`
- src/quiescence.rs: `60ffe34d92df7b294e87b5bc5d681ad6241a099ce65c8441ee30ea0f3754de4b`
