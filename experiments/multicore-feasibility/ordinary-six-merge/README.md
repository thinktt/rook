# Ordinary six-chain merge: source prototype

This is one fixed, serial representation choice for ordinary ordering. The new
isolated crate is
`/home/legolas/rook2-experiments/workspaces/ordinary-six-merge-20261102-01`.
It derives from the exact 70-file TT-prefetch source at
`/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01`;
`source-ready-v2.json` binds both source maps and `source-v2.patch`. Nothing has been
built, tested or run. The written Rust snapshot is frozen for parent review;
there is no execution preparation or performance admission yet. The reviewed
v1 manifest/patch remain byte-identical under both original and `*-v1` names.
V2 changes only `tactical.rs`, adding the algebraic zero/one-preferred path.

The only ordinary-search change is the call from `tactical::order_by` to the new
crate-private `tactical::order_ordinary_by`. Both entries share the original
partition operation: score each candidate exactly once in input order, reverse
the preferred (>1) inventory, and retain the low-priority (0/1) inventory in
input order. For zero or one preferred move, both sort passes are no-ops, so the
preferred entry (if any) and low suffix are copied without constructing a tree.
Otherwise the new entry performs the identical gap-six insertion pass. A
fixed eight-leaf winner tree then merges the six decreasing residue chains
directly into the final preferred output, followed by the unchanged low suffix.
The two spare leaves are empty. No priority is reserved as an empty sentinel:
the sentinel is a separate `usize` index, so `u32::MAX` remains a valid key.

For equal priorities, the winner is the smaller **current post-gap-six slot**.
This is neither the residue number nor the original candidate position. Each
chain already visits its equal keys in increasing slot order; choosing the
smallest equal head therefore reproduces the stable gap-one result over the
interleaved post-gap-six sequence. The released contract defines that result,
including its equal-key effects, in `king-spec/spec/tactical-capture-order.md`.
Low 0/1 handling, reverse preferred partition and full-width/wrapping selected
priorities remain governed by `king-spec/spec/search-candidate-order.md`.

Public `priority_sequence`, public `order_by`, quiescence's common sorter and
the branch journal's legacy replayer retain gap6+gap1. Shared scratch no longer
contains globally sorted preferred keys after the ordinary call; those private
keys are not observed by a caller, and each subsequent partition rewrites every
preferred key it reads. Interleaved ordinary/common scratch reuse has a focused
control. TT-prefetch behavior, feature gates, flags, sessions, threads, child
construction, searches and native priority calculation are unchanged in source.
All 68 unchanged baseline files are byte-identical; `ordinary.rs` differs only
in the sorter call name. No canonical source was edited.

The changed files are `src/tactical.rs`, `src/ordinary.rs`, and the new
`src/tactical/ordinary_merge_tests.rs`. The source-only controls include:

- An independent legacy partition/gap6/gap1 implementation, with complete used
  list, length and untouched-tail comparison.
- Exhaustive preferred ternary keys through length nine, and mixed 0/1/high/
  maximum keys through length seven.
- Every length 0–512 with equal, ascending/full-width, decreasing, duplicate,
  sparse and low-only patterns, including partially populated and exhausted
  chains. Maximum keys and empty leaves have explicit assertions.
- Cross-residue ties where slot 1 must beat slot 6, and a concrete gap-six tie
  witness that differs from original order and fixed residue order.
- Stateful scoring visitation, shared scratch reuse with the common Q sorter,
  and real ordinary-policy complete lists with hints/killers/full-width history
  on starting, castling-rights, en-passant and promotion positions. Input
  position, influence and learning state are checked unchanged.
- Under `branch-transactions`, actual new output is submitted as an OrderMain
  event to the unchanged legacy journal replayer. It must accept the same list.

The manifest lists all exact selectors. After parent admission, the proposed
focused commands (not executed here) are:

```sh
cd /home/legolas/rook2-experiments/workspaces/ordinary-six-merge-20261102-01
env CARGO_TARGET_DIR=/home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/default-target cargo test --lib tactical::ordinary_merge_tests::ordinary_merge_ -- --test-threads=1
env CARGO_TARGET_DIR=/home/legolas/rook2-experiments/ordinary-six-merge-focused-20261102-01/branch-target cargo test --lib --features branch-transactions tactical::ordinary_merge_tests::ordinary_merge_ -- --test-threads=1
```

These are eight default controls and nine with branch transactions. Compiler
admission and all results remain pending. The parent separately checked the
abstract gap6+stable-merge equivalence over 29,524 tagged ternary sequences of
length 0–9; that is a mathematical sanity check, not Rust or partition evidence.

The possible saving is fewer repeated move/key shifts in the gap-one phase and
no separate preferred-array copy after sorting. The costs include a 16-index
tree (128 bytes on x86-64), leaf setup, seven initial winner updates and three
updates per output, comparisons and different code layout. Native gap-one input
is already partly ordered, and small or nearly sorted lists can favor the
legacy algorithm. There is no threshold choice, helper, allocation or tuning.

The earlier early-order and per-call priority-score-worker results do not show
a gain for this proposal: the first moved unchanged ordering earlier, and the
second split score calculation while keeping the native permutation. Their
negative evidence makes a new performance claim weak; it does not measure this
serial permutation change. The owner-phase inventory evidence motivates
ordinary-only scope (Q lists averaged about 3.5 moves). This source prototype
claims exact-result intent only, with no speed, coarser-parallel-work or
qualification claim.
