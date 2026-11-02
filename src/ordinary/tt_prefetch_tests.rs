//! Cold seam/actual recursive controls; no witness field exists in production.
use super::*;
use crate::position::NO_SQUARE;
use crate::remembered::RememberedTable;
use crate::types::Color;

const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const ISSUES: bool = cfg!(all(target_arch="x86_64", not(feature="branch-transactions")));

fn legal(position: &Position, text: &str) -> Move {
    let mut moves = MoveList::new();
    movegen::generate_legal(position, &mut moves);
    *moves.as_slice().iter().find(|movement| movement.to_string() == text).expect("fixture move must be native legal")
}

#[test]
fn tt_prefetch_default_off_and_native_ordinary_gate_are_exact() {
    let position = Position::from_fen(START).unwrap();
    let child = position.played_unchecked(legal(&position, "e2e4"));
    let mut search = Search::<true>::new(&position);
    assert!(!search.tt_prefetch);
    search.config.tts_bytes = 96;
    search.ensure_table().unwrap();
    search.prefetch_main_child(&child, 2, 2);
    assert_eq!(search.tt_prefetch_test_calls, 0);
    search.set_tt_prefetch(true);
    for (depth, ply, maximum) in [(0,2,99),(-1,2,99),(1,63,99),(2,5,5),(2,6,5)] {
        search.config.maximum_depth = maximum;
        assert!(policy::quiescence_handoff(depth, ply, maximum));
        search.prefetch_main_child(&child, depth, ply);
    }
    assert_eq!(search.tt_prefetch_test_calls, 0);
    search.config.maximum_depth = 99;
    search.prefetch_main_child(&child, 1, 62);
    assert_eq!(search.tt_prefetch_test_calls, usize::from(ISSUES));
    search.set_tt_prefetch(false);
    search.prefetch_main_child(&child, 2, 2);
    assert_eq!(search.tt_prefetch_test_calls, usize::from(ISSUES));
    let mut no_table = Search::<true>::new(&position);
    no_table.set_tt_prefetch(true);
    no_table.prefetch_main_child(&child, 2, 2);
    assert_eq!(no_table.tt_prefetch_test_calls, 0);
}

#[test]
fn tt_prefetch_special_children_use_real_ep_castle_promotion_rights_and_group_identity() {
    let castle = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1";
    for (fen, text, ep, rights, side) in [
        (START, "e2e4", NO_SQUARE, 15, Color::Black),
        ("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1", "e7e5", NO_SQUARE, 15, Color::White),
        ("7k/8/8/8/3p4/8/4P3/7K w - - 0 1", "e2e4", 20, 0, Color::Black),
        ("7k/8/8/3pP3/8/8/8/7K w - d6 0 1", "e5d6", NO_SQUARE, 0, Color::Black),
        (castle, "e1g1", NO_SQUARE, 12, Color::Black),
        (castle, "e1c1", NO_SQUARE, 12, Color::Black),
        (castle, "a1a8", NO_SQUARE, 10, Color::Black),
        ("7k/P7/8/8/8/8/8/7K w - - 0 1", "a7a8q", NO_SQUARE, 0, Color::Black),
    ] {
        let position = Position::from_fen(fen).unwrap();
        let mut search = Search::<true>::new(&position);
        search.config.tts_bytes = 65536;
        search.ensure_table().unwrap();
        search.set_tt_prefetch(true);
        let node = Node::root(position, &search.evaluator.root);
        let child = node.child(&search.evaluator.root, legal(&position, text));
        assert_eq!((child.position.ep, child.position.rights, child.position.side), (ep, rights, side));
        let rebuilt = child.position.recomputed_identity();
        assert_eq!((child.position.primary, child.position.secondary), (rebuilt.primary, rebuilt.secondary));
        let ep_code = if ep < 64 {10*(ep as u32/8)+ep as u32%8+1} else {0};
        let flags = rights as u32 | if side == Color::White {16} else {0};
        let key = rebuilt.primary ^ ((ep_code*256) | (flags*65536));
        let table = search.remembered.as_ref().unwrap();
        assert_eq!(table.group_for(&child.position), key as usize % table.group_count());
        let before = table.tt_prefetch_test_state();
        search.prefetch_main_child(&child.position, 2, 2);
        assert_eq!(search.tt_prefetch_test_calls, usize::from(ISSUES));
        assert_eq!(search.remembered.as_ref().unwrap().tt_prefetch_test_state(), before);
        // Table replacement retains only the option, never an old slab address.
        search.config.tts_bytes = 96;
        search.ensure_table().unwrap();
        assert!(search.tt_prefetch);
        assert_eq!(search.remembered.as_ref().unwrap().group_count(), 2);
        search.prefetch_main_child(&child.position, 2, 2);
        assert_eq!(search.tt_prefetch_test_calls, 2*usize::from(ISSUES));
    }
}

fn equal_state(a: &Search<true>, b: &Search<true>) {
    assert_eq!(a.work(), b.work());
    assert_eq!(a.stats, b.stats);
    assert_eq!(a.evaluator.stats, b.evaluator.stats);
    assert_eq!(a.learning.history, b.learning.history);
    assert_eq!(a.learning.killers, b.learning.killers);
    assert_eq!(a.learning.total, b.learning.total);
    assert_eq!(a.pv, b.pv);
    assert_eq!(a.pv_len, b.pv_len);
    assert_eq!(a.extension_flags, b.extension_flags);
    assert_eq!(a.remembered.as_ref().unwrap().tt_prefetch_test_state(), b.remembered.as_ref().unwrap().tt_prefetch_test_state());
}

#[test]
fn tt_prefetch_actual_main_recursion_preserves_output_work_and_all_observed_state() {
    let position = Position::from_fen(START).unwrap();
    let mut off = Search::<true>::new(&position);
    let mut on = Search::<true>::new(&position);
    off.config.tts_bytes = 65536;
    on.config.tts_bytes = 65536;
    on.set_tt_prefetch(true);
    let mut a_history = SearchHistory::new(&position);
    let mut b_history = SearchHistory::new(&position);
    let a = off.run_iterations(position, &mut a_history, 3, Limits::default()).unwrap();
    let b = on.run_iterations(position, &mut b_history, 3, Limits::default()).unwrap();
    assert_eq!((&a.initial_candidates,a.score,&a.pv,a.work,a.stats,a.evaluations),
               (&b.initial_candidates,b.score,&b.pv,b.work,b.stats,b.evaluations));
    assert_eq!(a_history.search_ply(), b_history.search_ply());
    assert_eq!(a_history.search_ply(), 0);
    equal_state(&off, &on);
    assert_eq!(off.tt_prefetch_test_calls, 0);
    if ISSUES {assert!(on.tt_prefetch_test_calls > 0);} else {assert_eq!(on.tt_prefetch_test_calls, 0);}
    // An original explicit stop also preserves the owner and work boundary.
    let a = off.run_iterations(position, &mut a_history, 3, Limits {nodes:Some(1)});
    let b = on.run_iterations(position, &mut b_history, 3, Limits {nodes:Some(1)});
    match (a, b) {
        (Err(a), Err(b)) => assert_eq!(format!("{a:?}"), format!("{b:?}")),
        _ => panic!("one-node control must stop both native searches"),
    }
    equal_state(&off, &on);
}

#[test]
fn tt_prefetch_special_root_searches_preserve_on_off_result_and_state() {
    for fen in [
        "7k/8/8/8/3p4/8/4P3/7K w - - 0 1",
        "7k/8/8/3pP3/8/8/8/7K w - d6 0 1",
        "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
        "7k/P7/8/8/8/8/8/7K w - - 0 1",
    ] {
        let position = Position::from_fen(fen).unwrap();
        let mut off = Search::<true>::new(&position);
        let mut on = Search::<true>::new(&position);
        off.config.tts_bytes = 65536;
        on.config.tts_bytes = 65536;
        on.set_tt_prefetch(true);
        let mut a_history = SearchHistory::new(&position);
        let mut b_history = SearchHistory::new(&position);
        let a = off.run_iterations(position, &mut a_history, 2, Limits::default()).unwrap();
        let b = on.run_iterations(position, &mut b_history, 2, Limits::default()).unwrap();
        assert_eq!((&a.initial_candidates,a.score,&a.pv,a.work,a.stats,a.evaluations),
                   (&b.initial_candidates,b.score,&b.pv,b.work,b.stats,b.evaluations));
        assert_eq!(a_history.search_ply(), 0);
        assert_eq!(b_history.search_ply(), 0);
        equal_state(&off, &on);
    }
}
