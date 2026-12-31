//! A depth-one first move whose exact rank and extension can be proved
//! without generating the quiet suffix. Keep the regular search loop.
use super::{movegen, policy, Extensions, Influence, MoveList, Position, Predecessor, Request};
use crate::evaluation::RootContext;

// The largest killer is above every native history key. Learning::record
// halves all entries above 10,000 total, even the largest native increment
// plus upward rounding of all 768 entries leaves the total below that limit.
const QUIET_CEILING: u32 = 0xd000_0005;

/// The caller requires coherent, unchecked, depth one, no endpoint hint.
/// Only a nonextended child is allowed. Q never records history and clears
/// only deeper killers, so the parent's original order can be rebuilt.
#[cfg_attr(target_arch = "wasm32", inline(never))]
pub(super) fn prepare(
    position: &Position,
    root: &RootContext,
    map: &Influence,
    learning: &policy::Learning,
    request: Request,
    previous: Predecessor<'_>,
    list: &mut MoveList,
) -> Option<Extensions> {
    if !movegen::contacts::generate(position, list) || list.len < 2 {
        return None;
    }
    // Sorting reverses the high partition before the gap passes. Never
    // infer the relative order of tied keys from this unordered subset.
    let rank = super::quiet::Ranking::new(position, root, map, request.ply, learning, None);
    let mut best = QUIET_CEILING;
    let mut winner = None;
    for (index, &movement) in list.as_slice().iter().enumerate() {
        let key = rank.score(position, movement);
        if key > best {
            best = key;
            winner = Some(index);
        } else if key == best {
            winner = None;
        }
    }
    let index = winner?;
    // Two legal witnesses disprove a sole move. Every possible response
    // to an occupied previous capture square is itself a capture, and is
    // present. Guard that premise even for synthetic predecessor contexts.
    if previous.movement.is_some_and(|m| {
        let to = m.to().0 as usize;
        !previous.position.board[to].is_empty() && position.board[to].is_empty()
    }) {
        return None;
    }
    let extensions = Extensions::new(
        position,
        list.as_slice(),
        previous.position,
        previous.movement,
        request.previous_extension,
        false,
        true,
    );
    if extensions.for_move(position, list.moves[index]) != 0 {
        return None;
    }
    list.moves.swap(0, index);
    Some(extensions)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ordinary::{Limits, Search, SearchHistory};
    use crate::position::NO_SQUARE;
    use crate::tactical;
    use crate::types::{Color, Move, MoveKind, PieceKind, Square};

    fn attempt(
        p: &Position,
        map: &Influence,
        root: &RootContext,
        prior: Option<Move>,
        previous_extension: u8,
    ) -> Option<Move> {
        let mut list = MoveList::new();
        let request = Request {
            ply: 2,
            depth: 1,
            lower: -100,
            upper: 100,
            previous_extension,
            iteration: 3,
            checked: None,
        };
        let previous = Predecessor {
            position: p,
            influence: map,
            checked: false,
            movement: prior,
        };
        prepare(
            p,
            root,
            map,
            &policy::Learning::default(),
            request,
            previous,
            &mut list,
        )
        .map(|_| list.moves[0])
    }

    #[test]
    fn strict_keys_recaptures_and_sparse_extensions() {
        let p = Position::from_fen("7k/8/8/1r3q2/2P1P3/8/8/K7 w - - 0 1").unwrap();
        let mut root = RootContext::neutral(&p);
        let map = Influence::build(&p);
        let sq = |s| Square::parse(s).unwrap();
        let mv = |f, t| Move::new(sq(f), sq(t), MoveKind::Ordinary);
        let prior = Some(mv("f6", "f5"));
        assert_eq!(attempt(&p, &map, &root, None, 0), Some(mv("e4", "f5")));
        assert_eq!(attempt(&p, &map, &root, prior, 0), None);
        assert_eq!(attempt(&p, &map, &root, prior, 2), Some(mv("e4", "f5")));
        // The larger numerical victim can wrap down into the low partition.
        root.values[1][4] = 8193 - root.squares[1][4][sq("f5").0 as usize] as i32;
        assert_eq!(attempt(&p, &map, &root, None, 0), Some(mv("c4", "b5")));
        let tied = Position::from_fen("7k/8/8/3q4/2P1P3/8/8/K7 w - - 0 1").unwrap();
        assert_eq!(
            attempt(
                &tied,
                &Influence::build(&tied),
                &RootContext::neutral(&tied),
                None,
                0
            ),
            None
        );
        let sparse = Position::from_fen("7k/8/8/1p3q2/2P1P3/8/8/K7 w - - 0 1").unwrap();
        assert_eq!(
            attempt(
                &sparse,
                &Influence::build(&sparse),
                &RootContext::neutral(&sparse),
                None,
                2
            ),
            None
        );
    }

    #[test]
    fn lone_capture_needs_a_legal_pawn_step_as_witness() {
        for (fen, from, to, pinned) in [
            ("7k/8/8/5q2/4P3/8/8/K1R5 w - - 0 1", "e4", "f5", false),
            ("7k/8/8/5q2/4P3/8/8/1KR5 w - - 0 1", "e4", "f5", true),
            ("k1r5/8/8/4p3/5Q2/8/8/7K b - - 0 1", "e5", "f4", false),
            ("1kr5/8/8/4p3/5Q2/8/8/7K b - - 0 1", "e5", "f4", true),
        ] {
            let p = Position::from_fen(fen).unwrap();
            let map = Influence::build(&p);
            let root = RootContext::neutral(&p);
            let capture = Move::new(
                Square::parse(from).unwrap(),
                Square::parse(to).unwrap(),
                MoveKind::Ordinary,
            );
            let mut list = MoveList::new();
            assert!(movegen::contacts::generate(&p, &mut list));
            assert_eq!(list.moves[0], capture);
            assert_eq!(list.len, if pinned { 1 } else { 2 });
            assert_eq!(
                attempt(&p, &map, &root, None, 0),
                (!pinned).then_some(capture)
            );
            assert_eq!(attempt(&p, &map, &root, Some(capture), 0), None);
        }
    }

    #[test]
    fn queen_contacts_can_outrank_captures() {
        let p = Position::from_fen("7k/8/8/1r6/2P5/8/8/KQ6 w - - 0 1").unwrap();
        let from = Square::parse("b1").unwrap();
        let to = Square::parse("h7").unwrap();
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        map.profiles[0][to.0 as usize] = 3;
        assert_eq!(
            attempt(&p, &map, &RootContext::neutral(&p), None, 0),
            Some(Move::new(from, to, MoveKind::Ordinary))
        );
    }

    #[test]
    fn subset_winner_and_all_extensions_agree_with_ordered_inventory() {
        let initial =
            Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap();
        let mut p = initial;
        let mut before = initial;
        let mut incoming = None;
        let mut full = MoveList::new();
        let mut partial = MoveList::new();
        let mut order = tactical::OrderingScratch::new();
        let mut state = 0xac9e_553c_c871_d2a3u64;
        let mut wins = 0;
        for i in 0..4096 {
            movegen::generate_legal(&p, &mut full);
            let side = p.side;
            if !movegen::in_check(&p, side) {
                let eligible = p.ep == NO_SQUARE
                    && !p
                        .piece_squares(side, PieceKind::Pawn)
                        .iter()
                        .any(|q| q.rank() == if side == Color::White { 6 } else { 1 });
                assert_eq!(movegen::contacts::generate(&p, &mut partial), eligible);
                if eligible {
                    let king = p.piece_squares(side.opponent(), PieceKind::King)[0];
                    let mut expected: Vec<_> = full
                        .as_slice()
                        .iter()
                        .copied()
                        .filter(|m| {
                            let to = m.to();
                            !p.board[to.0 as usize].is_empty()
                                || (p.board[m.from().0 as usize].kind() == PieceKind::Queen
                                    && to.file().abs_diff(king.file()) <= 1
                                    && to.rank().abs_diff(king.rank()) <= 1)
                        })
                        .collect();
                    let step = |m: &Move| {
                        p.board[m.from().0 as usize].kind() == PieceKind::Pawn
                            && m.from().0.abs_diff(m.to().0) == 8
                    };
                    if expected.len() == 1 && full.as_slice().iter().any(step) {
                        assert_eq!(partial.len, 2);
                        let witness = partial.moves[1];
                        assert!(step(&witness) && full.as_slice().contains(&witness));
                        expected.push(witness);
                    }
                    expected.sort_unstable_by_key(|m| m.0);
                    partial.moves[..partial.len].sort_unstable_by_key(|m| m.0);
                    assert_eq!(partial.as_slice(), expected.as_slice());
                    let root = RootContext::neutral(&p);
                    let map = Influence::build(&p);
                    let request = Request {
                        ply: 5,
                        depth: 1,
                        lower: -2,
                        upper: 2,
                        previous_extension: (i % 4) as u8,
                        iteration: 4,
                        checked: None,
                    };
                    let previous = Predecessor {
                        position: &before,
                        influence: &map,
                        checked: false,
                        movement: incoming,
                    };
                    let mut learning = policy::Learning::default();
                    if full.len != 0 {
                        learning.killers[5][0] = full.moves[i % full.len];
                    }
                    let key = |m| policy::priority(&p, &root, &map, &learning, 5, None, m);
                    tactical::order_by(&mut full, &mut order, key);
                    let ext = policy::Extensions::new(
                        &p,
                        full.as_slice(),
                        &before,
                        incoming,
                        request.previous_extension,
                        false,
                    );
                    let wanted = expected.len() >= 2
                        && key(full.moves[0]) > QUIET_CEILING
                        && key(full.moves[0]) > key(full.moves[1])
                        && ext.for_move(&p, full.moves[0]) == 0;
                    let got = prepare(&p, &root, &map, &learning, request, previous, &mut partial);
                    assert_eq!(got.is_some(), wanted);
                    if let Some(got) = got {
                        wins += 1;
                        assert_eq!(partial.moves[0], full.moves[0]);
                        for &m in full.as_slice() {
                            assert_eq!(ext.for_move(&p, m), got.for_move(&p, m));
                        }
                    }
                }
            }
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            if full.len == 0 || i % 160 == 159 {
                p = initial;
                before = initial;
                incoming = None;
            } else {
                before = p;
                let m = full.moves[state as usize % full.len];
                incoming = Some(m);
                p = p.played_unchecked(m);
            }
        }
        assert!(wins > 100);
    }

    #[test]
    fn deferred_search_matches_full_diagnostics_through_stops_and_restarts() {
        let p =
            Position::from_fen("r3k2r/ppp2ppp/2npbn2/3Np3/2P1P3/2N1B3/PP3PPP/R2QK2R w KQkq - 0 1")
                .unwrap();
        let mut full = Search::<true>::new(&p);
        let mut fast = Search::<false>::new(&p);
        full.config.tts_bytes = 4096;
        fast.config.tts_bytes = 4096;
        let mut history = SearchHistory::new(&p);
        let units = full
            .run_seeded_iterations(p, &mut history, 3, Limits::default(), 1709, 17, |_| {})
            .unwrap()
            .work
            .charged_search_units;
        assert!(units > 2);
        for limit in [Some(units / 2), Some(units - 1), None] {
            let mut run = |diag: bool| {
                let mut observed = Vec::new();
                let limits = Limits { nodes: limit };
                let result = if diag {
                    full.run_seeded_iterations(p, &mut history, 3, limits, 1709, 17, |s| {
                        observed.push(s)
                    })
                } else {
                    fast.run_seeded_iterations(p, &mut history, 3, limits, 1709, 17, |s| {
                        observed.push(s)
                    })
                };
                assert_eq!(history.search_ply(), 0);
                let outcome = result
                    .map(|r| {
                        (
                            r.score,
                            r.pv,
                            r.iterations
                                .into_iter()
                                .map(|it| (it.score, it.pv, it.candidates, it.work))
                                .collect::<Vec<_>>(),
                        )
                    })
                    .map_err(|e| format!("{e:?}"));
                (observed, outcome)
            };
            let expected = run(true);
            let actual = run(false);
            assert_eq!(expected, actual);
            assert_eq!(actual.1.is_ok(), limit.is_none());
            assert_eq!(full.work(), fast.work());
            assert_eq!(full.learning.total, fast.learning.total);
            assert_eq!(full.learning.history, fast.learning.history);
            assert_eq!(full.learning.killers, fast.learning.killers);
        }
    }
}
