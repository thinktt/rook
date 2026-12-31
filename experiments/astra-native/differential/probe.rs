//! Development-only transcript of public, work-limited search.
//! Compile separately against each source tree and compare all stdout bytes.
use rook2::{
    engine::Search,
    history::SearchHistory,
    movegen::{generate_legal, MoveList},
    ordinary::Error,
    parameters::Parameters,
    position::Position,
    quiescence::{Limits, Stopped},
    types::{Move, MoveKind},
};
use std::io::{self, Write};

const ROOTS: &[&str] = &[
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "r3k2r/ppp1bppp/2n1p3/3pP3/2B1P3/2N5/PPP2PPP/R3K2R w KQkq d6 0 1",
    "4k3/8/8/8/3pP3/8/8/R3K2R b KQ e3 0 1",
    "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
    "4k3/P6P/8/8/8/8/p6p/4K3 w - - 0 1",
    "n2bk2r/1P4P1/8/8/8/8/1p4p1/R3K2R b - - 0 1",
    "4k3/2n5/8/8/1b6/8/4r3/4K3 w - - 97 1",
    "4r1k1/8/8/3pP3/8/8/8/4K3 w - d6 0 1",
    "8/1P4p1/6k1/2P5/3P4/2p2K2/8/8 b - - 0 1",
    "4k3/8/7p/P7/2B5/2n5/8/4K3 w - - 88 1",
    "7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K7 w - - 0 1",
    "7k/8/2p4P/2p5/7P/1p6/p5PP/K7 b - - 0 1",
    "5rk1/1b2qppp/p6n/1p2P3/1Q2N2P/3B4/P1P2PP1/5RK1 b - - 0 1",
    "3qk3/1bp2p2/7B/p2Q4/3N4/5N2/PPP2P2/1K1R4 b - - 5 1",
    "7k/p1n3p1/4P3/6P1/2N4p/2q4P/3K4/8 b - - 11 1",
    "3r2k1/1b4p1/4p1p1/4N3/1n1p2R1/1P1B3P/4K3/8 w - - 0 1",
];

struct Generator(u64);
impl Generator {
    fn next(&mut self) -> u32 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        (x >> 16) as u32
    }
    fn below(&mut self, size: usize) -> usize {
        self.next() as usize % size
    }
}

fn generate(id: usize, rng: &mut Generator) -> (Position, SearchHistory, Vec<Move>, usize) {
    let index = if id < ROOTS.len() {
        id
    } else if id % 3 == 0 {
        0
    } else {
        rng.below(ROOTS.len())
    };
    let mut p = Position::from_fen(ROOTS[index]).unwrap();
    let mut h = SearchHistory::new(&p);
    let mut path = vec![];
    let count = if id < ROOTS.len() {
        0
    } else {
        1 + rng.below(55)
    };
    let mut list = MoveList::new();
    for _ in 0..count {
        generate_legal(&p, &mut list);
        if list.len == 0 {
            break;
        }
        let mut m = list.moves[rng.below(list.len)];
        if id % 5 == 0 {
            let mut offers = 0;
            for &candidate in list.as_slice() {
                if !p.board[candidate.to().0 as usize].is_empty()
                    || candidate.kind() != MoveKind::Ordinary
                {
                    offers += 1;
                    if rng.below(offers) == 0 {
                        m = candidate;
                    }
                }
            }
        }
        p = p.played_unchecked(m);
        p.validate().unwrap();
        h.push(&p, Some(m));
        path.push(m);
    }
    h.mark_root();
    (p, h, path, index)
}

fn parameters(id: usize, rng: &mut Generator) -> Parameters {
    let mut params = Parameters::default();
    let v = &mut params.values;
    let edges = [0, 1, 25, 50, 99, 100, 101, 181, 500, 999, 1000];
    if id % 4 != 0 {
        for (i, value) in v[..22].iter_mut().enumerate() {
            if i != 11 {
                *value = if id % 2 == 0 {
                    edges[rng.below(edges.len())]
                } else {
                    rng.below(301) as i32
                };
            }
        }
        v[22] = rng.below(201) as i32 - 100;
        v[23] = rng.below(101) as i32;
        v[25] = [0, 2, 6, 14, 18, 50][rng.below(6)];
        v[26] = rng.below(20001) as i32 - 10000;
        v[27] = [1, 2, 3, 5, 11, 99][rng.below(6)];
        v[28] = rng.below(2) as i32;
    }
    // Reuse the same tiny table long enough to exercise generation wrap.
    v[29] = if id < 128 {
        96
    } else {
        [96, 144, 257, 4096, 65536, 131072][rng.below(6)]
    };
    params
}

// Shared observations must agree across both monomorphizations and retries.
// More detailed diagnostic-only rows are compared between source snapshots.
#[derive(Debug, PartialEq, Eq)]
struct Common {
    nodes: u64,
    complete: bool,
    raw: Vec<i32>,
    iterations: Vec<(u8, i32, rook2::quiescence::Work, Vec<Move>, Vec<Move>)>,
    work: rook2::quiescence::Work,
}

fn probe<const D: bool>(
    engine: &mut Search<D>,
    p: Position,
    h: &mut SearchHistory,
    depth: u8,
    seed: u32,
    randomness: u32,
    limit: u64,
    out: &mut impl Write,
) -> Common {
    let mut raw = Vec::new();
    let before = (
        h.pre_root_len(),
        h.previous_move(),
        h.repetition_count(false),
        h.repetition_count(true),
    );
    let result = engine.run_seeded_iterations(
        p,
        h,
        depth,
        Limits { nodes: Some(limit) },
        seed,
        randomness,
        |value| raw.push(value),
    );
    assert_eq!(h.search_ply(), 0);
    assert_eq!(
        before,
        (
            h.pre_root_len(),
            h.previous_move(),
            h.repetition_count(false),
            h.repetition_count(true)
        )
    );
    writeln!(out, "call {D} {limit} raw {raw:?} history {before:?}").unwrap();
    match result {
        Ok(r) => {
            writeln!(
                out,
                "ok {} {:?} {:?} {:?}",
                r.score, r.work, r.pv, r.initial_candidates
            )
            .unwrap();
            for row in &r.iterations {
                writeln!(
                    out,
                    "iteration {} {} {:?} {:?} {:?} {:?}",
                    row.depth, row.score, row.work, row.pv, row.candidates, row.steps
                )
                .unwrap();
            }
            writeln!(out, "detail {:?} {:?}", r.stats, r.evaluations).unwrap();
            assert_eq!(engine.work(), r.work);
            Common {
                nodes: r.work.charged_search_units,
                complete: true,
                raw,
                iterations: r
                    .iterations
                    .into_iter()
                    .map(|x| (x.depth, x.score, x.work, x.candidates, x.pv))
                    .collect(),
                work: r.work,
            }
        }
        Err(Error::Stopped(Stopped::NodeLimit(n))) => {
            writeln!(out, "limit {n} {:?}", engine.work()).unwrap();
            assert_eq!(n, limit);
            assert_eq!(engine.work().charged_search_units, n);
            Common {
                nodes: n,
                complete: false,
                raw,
                iterations: vec![],
                work: engine.work(),
            }
        }
        Err(Error::NoLegalRoots) => {
            writeln!(out, "terminal").unwrap();
            Common {
                nodes: 0,
                complete: false,
                raw,
                iterations: vec![],
                work: Default::default(),
            }
        }
        Err(e) => panic!("unexpected search result {e:?}"),
    }
}

fn main() {
    let count: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    let seed: u64 = std::env::args().nth(2).unwrap().parse().unwrap();
    assert!(seed > 0);
    let mut rng = Generator(seed);
    let root = Position::from_fen(ROOTS[0]).unwrap();
    let mut release = Search::<false>::new(&root);
    let mut diagnostic = Search::<true>::new(&root);
    let mut out = io::BufWriter::new(io::stdout().lock());
    for id in 0..count {
        let (p, mut h, path, initial) = generate(id, &mut rng);
        let params = parameters(id, &mut rng);
        let depth = [1, 2, 3, 4, 5, 6][rng.below(6)];
        let root_seed = rng.next();
        let noise = [0, 0, 1, 13, 50, 200, 4096][rng.below(7)];
        let limit = if id % 32 == 0 {
            8192
        } else {
            2500 + rng.below(2600) as u64
        };
        params.bind(&mut release).unwrap();
        params.bind(&mut diagnostic).unwrap();
        let mut moves = MoveList::new();
        generate_legal(&p, &mut moves);
        writeln!(
            out,
            "case {id} {initial} {path:?} {} {:?} {:?}",
            p.placement(),
            p.counts,
            moves.as_slice()
        )
        .unwrap();
        writeln!(
            out,
            "options {depth} {root_seed} {noise} {:?}",
            params.values
        )
        .unwrap();
        let completed = probe(
            &mut release,
            p,
            &mut h,
            depth,
            root_seed,
            noise,
            limit,
            &mut out,
        );
        let reference = probe(
            &mut diagnostic,
            p,
            &mut h,
            depth,
            root_seed,
            noise,
            limit,
            &mut out,
        );
        assert_eq!(completed, reference);
        if completed.nodes != 0 {
            let interrupt = if completed.complete && id % 2 == 0 {
                completed.nodes - 1
            } else {
                rng.next() as u64 % completed.nodes
            };
            let got = probe(
                &mut release,
                p,
                &mut h,
                depth,
                root_seed,
                noise,
                interrupt,
                &mut out,
            );
            assert!(!got.complete);
            let retry = probe(
                &mut release,
                p,
                &mut h,
                depth,
                root_seed,
                noise,
                limit,
                &mut out,
            );
            assert_eq!(completed, retry);
        }
        out.flush().unwrap();
    }
}
