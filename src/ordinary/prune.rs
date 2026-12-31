//! At remaining depth one, every nonchecking ordinary quiet move with
//! zero extension has the same frontier estimate. If both the initial
//! best and this estimate are <= alpha, they can be combined in advance.
//! A skipped score cannot change alpha, the child windows, learning,
//! cutoff or PV. Even if the original first move is skipped, best <=
//! alpha still requests a full window for the first remaining child.
//! No early skip may satisfy the special first-main beta test.
use super::*;
use crate::evaluation::RootContext;

const LIMIT: usize = 16;

pub(super) fn filter(
    position: &Position,
    root: &RootContext,
    map: &Influence,
    learning: &policy::Learning,
    request: Request,
    previous: Predecessor<'_>,
    checks: &CheckMap,
    hint: Option<Move>,
    list: &mut MoveList,
) -> Option<Extensions> {
    // Compute sole-move and recapture extensions on the original set.
    let ext = Extensions::new(
        position,
        list.as_slice(),
        previous.position,
        previous.movement,
        request.previous_extension,
        false,
        true,
    );
    let mut moves = [Move::NONE; LIMIT];
    let mut keys = [0u32; LIMIT];
    if previous.movement.is_some_and(|m| {
        let to = m.to().0 as usize;
        !previous.position.board[to].is_empty() && position.board[to].is_empty()
    }) {
        return None;
    }
    // Partition a possible superset without branchy victim tests. The
    // second pass removes any false positives using the exact checks.
    let (targets, mask) = checks.frontier_targets(position);
    let mut possible = [Move::NONE; 32];
    let mut len = 0;
    for &m in list.as_slice() {
        let from = m.from().0;
        let tag = position.board[from as usize].0 & 7;
        let probe = ((targets[tag as usize] >> m.to().0) | (mask >> from)) & 1;
        possible[len] = m;
        len += (probe as usize) | usize::from(m.0 >= 4096);
        if len == possible.len() {
            return None;
        }
    }
    let rank = quiet::Ranking::new(position, root, map, request.ply, learning, hint);
    let mut n = 0;
    for &m in &possible[..len] {
        if m.kind() == MoveKind::Ordinary
            && position.board[m.to().0 as usize].is_empty()
            && ext.for_move(position, m) == 0
            && !checks.ordinary(position, m)
        {
            continue;
        }
        if n == LIMIT {
            return None;
        }
        let k = rank.score(position, m);
        // The low suffix retains generation order even for 0 vs 1.
        // Distinct preferred keys have a strict order independent of
        // removed moves. Equal preferred keys require the full gap pass.
        let mut j = n;
        if k > 1 {
            while j != 0 && keys[j - 1] < k {
                moves[j] = moves[j - 1];
                keys[j] = keys[j - 1];
                j -= 1;
            }
            if j != 0 && keys[j - 1] == k {
                return None;
            }
        }
        moves[j] = m;
        keys[j] = k;
        n += 1;
    }
    if n == list.len {
        return None;
    }
    list.moves[..n].copy_from_slice(&moves[..n]);
    list.len = n;
    Some(ext)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::PieceKind;

    #[test]
    fn compact_order_is_subsequence_with_unchanged_extensions() {
        let fens = [
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "r3k2r/pp5p/1q2P3/3pP3/8/8/PPP3P1/R3K2R w KQkq d6 0 1",
            "7k/8/2P5/6p1/7p/8/8/K7 w - - 0 1",
            "7k/8/8/2PqP3/8/4Q3/8/K7 w - - 0 1",
        ];
        let mut pos = Position::from_fen(fens[0]).unwrap();
        let mut state = 0x1b22334455667788u64;
        let mut learning = policy::Learning::default();
        let mut scratch = tactical::OrderingScratch::new();
        let mut compact = 0;
        let mut fallback = 0;
        let mut emptied = 0;
        let mut extensions = 0;
        for i in 0..3072 {
            if i % 48 == 0 {
                pos = Position::from_fen(fens[(i / 48) % fens.len()]).unwrap();
            }
            let mut list = MoveList::new();
            movegen::generate_legal(&pos, &mut list);
            if list.len == 0 {
                pos = Position::from_fen(fens[0]).unwrap();
                continue;
            }
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            let mv = list.moves[state as usize % list.len];
            if list.len > 1 && !movegen::in_check(&pos, pos.side) {
                let p = (i % 28) + 2;
                let hint = (i % 5 == 0).then_some(mv);
                let checks = CheckMap::new(&pos, true);
                let map = Influence::build(&pos);
                let root = RootContext::neutral(&pos);
                let request = Request {
                    ply: p,
                    depth: 1,
                    lower: 100,
                    upper: 101,
                    previous_extension: (i % 3) as u8,
                    iteration: 3,
                    checked: Some(false),
                };
                let previous = Predecessor {
                    position: &pos,
                    influence: &map,
                    checked: false,
                    movement: Some(mv),
                };
                let reference = policy::Extensions::new(
                    &pos,
                    list.as_slice(),
                    &pos,
                    Some(mv),
                    request.previous_extension,
                    false,
                );
                let mut full = MoveList::new();
                for &m in list.as_slice() {
                    full.push(m);
                }
                let reduced = filter(
                    &pos, &root, &map, &learning, request, previous, &checks, hint, &mut list,
                );
                if let Some(ext) = reduced {
                    tactical::order_by(&mut full, &mut scratch, |m| {
                        policy::priority(&pos, &root, &map, &learning, p, hint, m)
                    });
                    let expected: Vec<_> = full
                        .as_slice()
                        .iter()
                        .copied()
                        .filter(|&m| {
                            m.kind() != MoveKind::Ordinary
                                || !pos.board[m.to().0 as usize].is_empty()
                                || reference.for_move(&pos, m) != 0
                                || checks.ordinary(&pos, m)
                        })
                        .collect();
                    assert_eq!(list.as_slice(), expected.as_slice());
                    for &m in list.as_slice() {
                        assert_eq!(ext.for_move(&pos, m), reference.for_move(&pos, m));
                        if pos.board[m.from().0 as usize].kind() == PieceKind::Pawn
                            && ext.for_move(&pos, m) != 0
                        {
                            extensions += 1;
                        }
                    }
                    compact += 1;
                    emptied += usize::from(list.len == 0);
                } else {
                    assert_eq!(list.as_slice(), full.as_slice());
                    fallback += 1;
                }
                learning.record(&pos, p, 1, Some(mv));
            }
            pos = pos.played_unchecked(mv);
        }
        assert!(compact > 500 && fallback > 0 && emptied > 0 && extensions > 0);
    }
}

#[cfg(test)]
mod windows {
    use super::*;
    use crate::types::Square;

    #[derive(Debug, PartialEq, Eq)]
    struct ResultRow {
        score: i32,
        work: Work,
        pv: Vec<Move>,
        table: Vec<(i32, i32, Option<Move>, Bound, bool, bool)>,
        total: u32,
        history: [[[u32; 64]; 6]; 2],
        killers: [[Move; 2]; 65],
        retained: crate::evaluator::Retained,
    }

    // A shallow remembered move can be first even when its estimate is
    // exactly alpha. The wider search must still try the checking moves.
    // In the equality window the first-main test must stop immediately.
    fn exercise<const D: bool>(equal: bool) -> ResultRow {
        let pos = Position::from_fen("6k1/8/8/8/8/8/1R6/K7 b - - 0 1").unwrap();
        let mut search = Search::<D>::new(&pos);
        search.config.tts_bytes = 65536;
        search.ensure_table().unwrap();
        search.bind_geometry_permission(&pos);
        let (root, root_map) = search.prepare_root_with_influence(pos);
        let mv = |a, b| {
            Move::new(
                Square::parse(a).unwrap(),
                Square::parse(b).unwrap(),
                MoveKind::Ordinary,
            )
        };
        let prior = mv("g8", "h8");
        let mut node = root.child(&search.evaluator.root, prior);
        let parent = node.position;
        let hint = mv("b2", "b3");
        let mut history = SearchHistory::new(&pos);
        history.push(&parent, Some(prior));
        let mut scratch = node;
        let eval = search
            .evaluator
            .full(&mut scratch, &Influence::build(&parent), false);
        let lower = policy::quiet_estimate(&parent, eval.score, scratch.retained.positional);
        let upper = if equal { lower } else { 10000 };
        search.begin_owned_sequence(Limits {
            nodes: Some(200000),
        });
        let table = search.remembered.as_mut().unwrap();
        let group = table.group_for(&parent);
        table.store(Store {
            query: Query {
                group,
                identity: parent.secondary,
                ply: 1,
                target: 1,
                lower: -1,
                upper: 1,
            },
            score: 0,
            move_hint: Some(hint),
            quiet_mate_checked: true,
            mark_depth: true,
        });
        let score = search
            .visit_ordinary_impl::<false>(
                &mut node,
                &mut history,
                Request {
                    ply: 1,
                    depth: 1,
                    lower,
                    upper,
                    previous_extension: 0,
                    iteration: 2,
                    checked: Some(false),
                },
                Predecessor {
                    position: &pos,
                    influence: &root_map,
                    checked: false,
                    movement: Some(prior),
                },
            )
            .unwrap();
        assert_eq!(history.search_ply(), 1);
        assert_eq!(history.previous_move(), Some(prior));
        assert_eq!(node.position, parent);
        let work = search.work();
        let list = search.candidates[1].as_slice();
        if equal {
            assert_eq!(score, lower);
            assert_eq!(work.charged_search_units, 1);
        } else {
            assert!(work.charged_search_units > 1);
        }
        if D || equal {
            assert_eq!(list.first(), Some(&hint));
        } else {
            assert!(!list.contains(&hint));
            assert!(list.contains(&mv("b2", "b8")));
            assert!(list.contains(&mv("b2", "h2")));
        }
        let records = search
            .remembered
            .as_ref()
            .unwrap()
            .test_matching_records(group, parent.secondary);
        assert_eq!(records.len(), 1);
        ResultRow {
            score,
            work,
            pv: search.pv[1][..search.pv_len[1]].to_vec(),
            table: records,
            total: search.learning.total,
            history: search.learning.history,
            killers: search.learning.killers,
            retained: node.retained,
        }
    }

    #[test]
    fn remembered_frontier_skip_preserves_strict_and_equal_windows() {
        for equal in [true, false] {
            assert_eq!(exercise::<false>(equal), exercise::<true>(equal));
        }
    }
}
