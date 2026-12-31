use super::*;
use crate::types::Square;

fn rook(to: &str) -> Move {
    Move::new(Square::parse("a7").unwrap(), Square::parse(to).unwrap(), MoveKind::Ordinary)
}

#[test]
fn entry_preserves_charge_then_draw_then_probe() {
    let parent = Position::from_fen("7k/R7/8/8/8/8/8/K7 w - - 0 1").unwrap();
    for (movement, checked) in [(rook("a8"), true), (rook("a6"), false)] {
        for (clock, limit) in [(99, None), (100, None), (101, None), (99, Some(0))] {
            let mut search = Search::<true>::new(&parent);
            search.config.tts_bytes = 65536;
            search.ensure_table().unwrap();
            search.bind_geometry_permission(&parent);
            let (root, influence) = search.prepare_root_with_influence(parent);
            let mut child = root.child(&search.evaluator.root, movement);
            assert_eq!(movegen::in_check(&child.position, child.position.side), checked);
            let mut history = SearchHistory::new(&parent);
            let mut tail = child.position;
            // Deliberately disagree with the node clock. The history owns draws.
            tail.halfmove = clock;
            history.push(&tail, Some(movement));
            search.begin_owned_sequence(Limits { nodes: limit });
            search.learning.killers[2] = [movement; 2];
            search.pv_len[1] = 3;
            let table = search.remembered.as_mut().unwrap();
            let query = Query {
                group: table.group_for(&child.position),
                identity: child.position.secondary,
                ply: 1,
                target: 2,
                lower: -1,
                upper: 1,
            };
            table.store(Store {
                query, score: 17, move_hint: None, quiet_mate_checked: false, mark_depth: true,
            });
            let result = search.visit_ordinary(
                &mut child, &mut history,
                Request {
                    ply: 1, depth: 1, lower: -1, upper: 1,
                    iteration: 2, previous_extension: 0, checked: None,
                },
                Predecessor {
                    position: &parent, influence: &influence, checked: false, movement: Some(movement),
                },
            );
            let drawn = clock > 100 || (clock == 100 && !checked);
            let probe = !drawn && limit.is_none();
            let charged = u64::from(limit.is_none());
            assert_eq!(result, if limit.is_some() {
                Err(Stopped::NodeLimit(0))
            } else {
                Ok(if drawn { 0 } else { 17 })
            });
            assert_eq!(search.stats.ordinary_nodes, charged);
            assert_eq!(search.work().charged_search_units, charged);
            assert_eq!(search.work().charged_relation_queries, 0);
            assert_eq!(search.stats.table_probes, u64::from(probe));
            assert_eq!(search.stats.table_hits, u64::from(probe));
            assert_eq!(search.pv_len[1], if limit.is_some() { 3 } else { 0 });
            assert_eq!(search.learning.killers[2], [if probe { Move::NONE } else { movement }; 2]);
            assert_eq!(history.search_path(), &[Some(movement)]);
        }
    }
}
