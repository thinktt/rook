# Demand-only memo authority and ownership

Prospective source proof only; no compilation, tests or runtime verification. Baseline exact paired76 manifest is bound in `source-ready.json`. Its numerical `src/influence/coherent.rs`, scalar `src/influence.rs`, geometry/planes/source-list code, workers, pawn selection and TT remain byte-identical.

## Key and complete-map authority

Only the existing coherent joined-input permission reaches the memo. Canonical Piece tags have four bits (`types.rs:94`); `AttackBits` encodes each bit at every square (`attacks.rs:101–155`). Equality of four planes therefore fixes canonical board/color/kind/source multisets. The complete producer reads this geometry and source lists, not side, rights, EP, current root or weights. Its wrapping-byte contributions commute, including zero-slider scalar rows; list chronology does not add a key dependency. Exact equality, not index/hash, admits a hit. A validity bit distinguishes an uninitialized zero tag from a real zero key.

`evaluator/demanded_influence.rs:30` returns only a complete Influence. On miss it calls the original producer and constructs the replacement only after completion. Producer panic leaves the old complete entry intact. There is no partial map, suppliedSome placeholder or speculative demand. `Influence` remains the same Copy128-byte native format.

## Original boundary and exclusions

`evaluator.rs:783–817`: scratchSome exits unchanged. Within scratchNone, prepared-child precedence remains first; then coherent uses memo only if separately allowed and storage exists; incoherent uses original scalar. No hit returns before original logical accounting at813. Public `ensure_influence` passes coherent=false. Public noncheck/observed wrappers also pass false; full/FRESH APIs receive supplied maps and do not enter this producer. A private caller still must prove coherent geometry; cold ON alone conveys no permission.

Geometry permission alone does not exclude diagnostic observations. The generic Q direct capture-support demand (`quiescence.rs:434–435`) now passes `!O::ENABLED` to the private policy seam, retaining its original geometry choice while bypassing lookup and publication. Public observed subtree already clears geometry; observed noncheck selectors continue to pass false. No observer implementation or census was added.

DIAGNOSTICS factories and compiled branch-transactions/child-preparation paths always store None (`evaluator.rs:446–449`). Research clones explicitly store None (`evaluator.rs:398`), so Rc branch journals and prepared-map authority never share or consult this cache. The same producer fallback remains total in those builds; original prepared-child lookup is not reordered. Environment parsing is constructor-only, exact value1; explicit private test construction uses the same clamps without mutating environment.

## Lifecycle, workers and logical work

The optional Box storage is owned exclusively by Evaluator; only an exclusive mutable producer call accesses it. No Arc, worker packet, publication, unsafe, public cache API, new thread, per-call allocation or reference into an entry escapes. Returned map is copied into the caller's existing scratch and worker publication remains unchanged. Modes1/2/3/4 share this same owner-side producer; no worker/cache/pawn mutable authority is transferred.

`begin_search` invalidates all64 entries after the original pawn-health check and before root's first demanded map (`evaluator.rs:743–745`), with no allocation. It does not clear at `begin_owned_sequence`, which intentionally resets work/stats across root candidates. Reset errors retain original terminal pawn semantics; the pure memo adds no recovery or selection authority. Drop frees the one storage allocation.

Influence construction itself charges no R. Every original relation consumer, comparison/current-vs-previous map, pawn selection, N/R charge, work poll and stop boundary remains unchanged. The logical DIAGNOSTICS influence_builds increment remains after successful scratchNone creation, including a hypothetical hit; DIAGNOSTICS is currently clamped OFF anyway. Existing test-only `COHERENT_BUILDS` now explicitly counts actual native producer executions inside the miss closure, so hits do not falsely report physical builds. No production counters were added.

## Draft evidence and cost limits

Seven test drafts are bound in the manifest, uncompiled/unrun. Cache tests use closure witnesses for hits, same-index collision replacement in every tag plane, zero identity and panic preservation. Evaluator tests compare against independent `Influence::build`, witness actual ON through the cold-policy factory and native-build count, preserve supplied and observed authority, and compare logicalR/stats plus small native Search output/N/R/learning/TT/PV/state/stop. Optional feature controls assert the OFF clamp; early returns there are not ON evidence.

New cost includes an evaluator pointer/option/layout change even OFF, cold environment parsing, ON storage of at least64×160 logical key/payload bytes plus validity/padding, index/tag comparisons, lookup branch and128-byte hit delivery; misses add replacement copies after the original build. Exact object/layout/codegen costs are not verified. Historical counts are not this demand population. No speed, current hit-rate, allocation-lowering or qualification claim follows from source review. Parent retains further admission/trial selection.
