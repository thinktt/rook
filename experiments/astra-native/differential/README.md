# Differential search probe

Compare two or more Rook2 source trees on the same deterministic corpus.
This development-only program uses public Rust APIs. It does not modify
engine code. It adds a separate Cargo binary to an isolated build directory.
Run outside performance windows. No comparator or fixture data is embedded
in the engine.

For example, run the following from the campaign branch on Vic. Use a fresh
temporary directory and a source snapshot chosen for the comparison. This
example selects the current working tree, which can differ from earlier
campaign candidates.

```sh
d=$(mktemp -d "$HOME/rook2-experiments/check.XXXXXXXX")
mkdir "$d/control"
git archive e6e9bba952f7e76ef29979d9c541205c75fba7e0 Cargo.toml Cargo.lock src | tar -x -C "$d/control"
taskset -c 0-5,8-13 experiments/astra-native/differential/run \
    "$d/pair" 1024 12292026 "$d/control" "$PWD"
(cd "$d/pair" && sha256sum --quiet -c receipt.sha256)
```

The script builds each source in release mode with generic x86-64 code
generation and no profile data. Use the same Rust compiler for both, as
the detailed trace includes Debug formatting. The final file named
`verified` is written only after every transcript compares byte for byte
against image-0. Keep both raw files on any mismatch. Check the per-image
`artifacts`, `sources` and `transcript.sha256` from each image directory.

## Coverage

Sixteen starting positions cover the initial position, castling, en passant,
pinned captures, promotions, checks, sparse endings and pawn identity
collisions. Most cases continue from a generated line of up to 55 legal
moves, some favoring captures and special moves. Both builds produce their
own lines. A change in root generation or chronology can therefore change
the very first differing transcript row. The comparison records the initial
position index, generated game path, root placement, counts, ordinary
inventory and every supplied setting.

The test varies seeded randomness, ownership of material weights, evaluation
weights, average depth, selectivity, draw settings, maximum search depth and
table size. The first 128 cases retain a 96-byte table through repeated root
searches to exercise generation wrap. It compares the ordinary and counted
specializations on root scores, raw returns, ranked moves, principal variations
and work. On a nonterminal search, a second call interrupts at a smaller
charged-node allowance and a further call retries the initial request. History
depth, previous move and both repetition counts must survive each return.
The detailed diagnostic steps, statistics and per-iteration outputs are also
compared between the two source trees. No elapsed time is treated as evidence.

The comparison establishes agreement on this finite generated input sequence.
The release's diagnostic fixtures and the live executable's seed, interrupt
and gameplay checks remain separate.
