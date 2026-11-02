//! Private Q selector/producer controls. Checked fixtures below test only the
//! conditional producer domain, never admission through unchecked-Q selection.
use super::*;
use crate::colors_worker::{readiness_probe_count, with_forced_readiness};
use crate::movegen::{self, MoveList};
use crate::tactical;
use std::cell::{Cell, RefCell};

const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const MIDDLE: &str = "r3k2r/ppp2ppp/2npbn2/3qp3/3PP3/2N1BN2/PPP2PPP/R2Q1RK1 b kq - 0 10";
const ENDING: &str = "6k1/5pp1/6p1/3P4/8/2N5/5P2/6K1 w - - 0 40";
const PROMOTION: &str = "1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1";
const JOINED_EP: &str = "7k/8/8/3rP3/8/8/8/K7 w - d6 0 1";
const EMPTY: &str = "7k/8/8/8/8/8/8/K7 w - - 0 1";

fn position(fen: &str) -> Position { Position::from_fen(fen).unwrap() }

fn configured<const D: bool>(root: &Position, budget: usize, enabled: bool) -> Evaluator<D> {
    let mut evaluator = Evaluator::new(root);
    evaluator.set_q_owner_local_inventory(enabled).unwrap();
    evaluator.set_threads_with_affinity(budget, || Ok(3)).unwrap();
    evaluator
}

fn asymmetric() -> Parameters {
    Parameters {
        own: [133, 73, 151, 87, 200, 121, 19, 313, 207, 251, 49],
        opponent: [91, 128, 67, 142, 80, 57, 183, 47, 333, 107, 229],
        average_depth: 13, draw: -173, opponent_selectivity: 31,
    }
}

fn sentinel() -> MoveList {
    let mut list = MoveList::new();
    list.push(Move::NONE);
    list
}

#[test]
fn sparse_q_full_prepares_exact_tactical_inventory_and_preserves_native_state() {
    fn verify<const D: bool>() {
        for root in [position(START), position(MIDDLE)] {
            let mut serial = configured::<D>(&root, 1, false);
            let mut worker = configured::<D>(&root, 3, true);
            serial.parameters = asymmetric(); worker.parameters = asymmetric();
            serial.begin_search(&root); worker.begin_search(&root);
            for fen in [ENDING, PROMOTION, JOINED_EP, EMPTY] {
                let current = position(fen);
                assert!(!movegen::in_check(&current, current.side));
                let mut expected_list = MoveList::new();
                tactical::generate_for_search(&current, &mut expected_list, true);
                for supplied in [None, Some(Influence { profiles: [[255; 64], [0; 64]] })] {
                    let mut a = Node::root(current, &serial.root);
                    a.retained.positional = 731; a.retained.pawn_progress = -193; a.retained.age = 17;
                    let mut b = a;
                    let (mut am, mut bm) = (supplied, supplied);
                    let expected = serial.select_noncheck_for_search(&mut a, -10000, 10000, false, &mut am, true);
                    let before = worker.stats;
                    let probes = readiness_probe_count();
                    let mut list = sentinel();
                    let (actual, prepared) = with_forced_readiness(false, || worker.select_noncheck_q_inventory(
                        &mut b, -10000, 10000, false, &mut bm, true, true, &mut list,
                    ));
                    assert_eq!(readiness_probe_count(), probes + 1);
                    assert!(prepared && actual.initially_full && !actual.refreshed);
                    assert_eq!(actual.fast_score, None);
                    assert_eq!(worker.stats.full - before.full, u64::from(D));
                    assert_eq!(worker.stats.fast, before.fast);
                    assert_eq!((actual, b, bm, worker.stats), (expected, a, am, serial.stats));
                    assert_eq!(list.as_slice(), expected_list.as_slice(), "{fen}");
                    if let Some(map) = supplied { assert_eq!(bm, Some(map)); }
                }
            }
        }
    }
    verify::<true>(); verify::<false>();
}

#[test]
fn q_refresh_runs_fast_then_one_full_with_supplied_map_root_weights_and_exact_r() {
    fn verify<const D: bool>() {
        for root in [position(START), position(MIDDLE)] {
            let current = position(START);
            let mut serial = configured::<D>(&root, 1, false);
            let mut worker = configured::<D>(&root, 3, true);
            serial.parameters = asymmetric(); worker.parameters = asymmetric();
            serial.begin_search(&root); worker.begin_search(&root);
            for map in [Influence::build(&current), Influence { profiles: [[255; 64], [0; 64]] }] {
                let mut a = Node::root(current, &serial.root);
                a.retained.positional = -731; a.retained.pawn_progress = 193; a.retained.age = 17;
                let mut b = a;
                let (mut am, mut bm) = (Some(map), Some(map));
                let stages = RefCell::new(Vec::new());
                let full = Cell::new(None);
                let fast = Cell::new(None);
                let expected = serial.select_noncheck_detailed_observed(
                    &mut a, -10000, 10000, false, &mut am,
                    |value| { stages.borrow_mut().push("full"); full.set(Some(value)); },
                    |value| { stages.borrow_mut().push("fast"); fast.set(Some(value)); },
                );
                let before = worker.stats;
                let probes = readiness_probe_count();
                let mut list = sentinel();
                let (actual, prepared) = with_forced_readiness(false, || worker.select_noncheck_q_inventory(
                    &mut b, -10000, 10000, false, &mut bm, true, true, &mut list,
                ));
                assert_eq!(readiness_probe_count(), probes + 1);
                assert!(prepared && !actual.initially_full && actual.refreshed);
                assert_eq!(*stages.borrow(), vec!["fast", "full"]);
                assert_eq!(actual.fast_score, Some(fast.get().unwrap().finished.score));
                assert_eq!(actual.evaluation.score, full.get().unwrap().finished.score);
                assert_eq!(worker.stats.full - before.full, u64::from(D));
                assert_eq!(worker.stats.fast - before.fast, u64::from(D));
                assert_eq!(worker.stats.influence_builds, before.influence_builds);
                assert_eq!(worker.stats.relation_queries - before.relation_queries, actual.evaluation.relation_queries);
                assert_eq!((actual, b, bm, worker.stats), (expected, a, am, serial.stats));
                assert_eq!(bm, Some(map));
                let mut expected_list = MoveList::new();
                tactical::generate_for_search(&current, &mut expected_list, true);
                assert_eq!(list.as_slice(), expected_list.as_slice());
            }
        }
    }
    verify::<true>(); verify::<false>();
}

#[test]
fn q_strict_fast_only_edges_are_lazy_and_capture_exception_keeps_original_refresh() {
    let current = position(START);
    for (alpha, beta, exception, refresh) in [(250,251,false,false),(-251,-250,false,false),(250,251,true,true)] {
        let mut serial = configured::<true>(&current, 1, false);
        let mut worker = configured::<true>(&current, 3, true);
        let mut a = Node::root(current, &serial.root);
        let mut b = a;
        let score = serial.fast(&a, false).score;
        assert_eq!(worker.fast(&b, false).score, score);
        let before = worker.stats;
        let retained = b.retained;
        let (mut am, mut bm) = (None, None);
        let expected = serial.select_noncheck_for_search(&mut a, score+alpha, score+beta, exception, &mut am, true);
        let probes = readiness_probe_count();
        let mut list = sentinel();
        let (actual, prepared) = with_forced_readiness(false, || worker.select_noncheck_q_inventory(
            &mut b, score+alpha, score+beta, exception, &mut bm, true, true, &mut list,
        ));
        assert_eq!(readiness_probe_count(), probes + usize::from(refresh));
        assert_eq!(prepared, refresh);
        assert_eq!(actual.refreshed, refresh);
        assert_eq!((actual, b, bm, worker.stats), (expected, a, am, serial.stats));
        if !refresh {
            assert!(bm.is_none());
            assert_eq!(list.as_slice(), &[Move::NONE]);
            assert_eq!(b.retained, retained);
            assert_eq!(worker.stats.influence_builds, before.influence_builds);
            assert_eq!(worker.stats.relation_queries, before.relation_queries);
            assert_eq!(actual.evaluation.relation_queries, 0);
            assert_eq!(worker.stats.full, before.full);
        }
    }
}

#[test]
fn q_ready_and_excluded_flag_allow_coherence_or_mode_paths_leave_row_untouched() {
    let current = position(ENDING);
    let map = Influence { profiles: [[255; 64], [0; 64]] };
    for (budget, enabled, coherent, allow, ready, queries) in [
        (3,true,true,true,true,1), (1,true,true,true,false,0), (2,true,true,true,false,0),
        (3,false,true,true,false,0), (3,true,false,true,false,0), (3,true,true,false,false,0),
    ] {
        let mut serial = configured::<true>(&current, 1, false);
        let mut worker = configured::<true>(&current, budget, enabled);
        worker.set_owner_local_inventory(true).unwrap(); // Ordinary-on must not enable Q.
        let mut a = Node::root(current, &serial.root);
        let mut b = a;
        let (mut am, mut bm) = (Some(map), Some(map));
        let expected = serial.select_noncheck(&mut a, -10000, 10000, false, &mut am);
        let mut list = sentinel();
        let probes = readiness_probe_count();
        let (actual, prepared) = with_forced_readiness(ready, || worker.select_noncheck_q_inventory(
            &mut b, -10000, 10000, false, &mut bm, coherent, allow, &mut list,
        ));
        assert_eq!(readiness_probe_count(), probes + queries);
        assert!(!prepared);
        assert_eq!(list.as_slice(), &[Move::NONE]);
        assert_eq!((actual, b, bm, worker.stats), (expected, a, am, serial.stats));
    }
}

#[test]
fn public_selection_stage_observers_and_fresh_full_have_no_q_readiness_queries() {
    let current = position(START);
    let mut serial = configured::<true>(&current, 1, false);
    let mut worker = configured::<true>(&current, 3, true);
    worker.set_owner_local_inventory(true).unwrap();
    let probes = readiness_probe_count();
    with_forced_readiness(false, || {
        for kind in 0..4 {
            let mut a = Node::root(current, &serial.root);
            let mut b = a;
            let (mut am, mut bm) = (None, None);
            let (mut av, mut bv) = (Vec::new(), Vec::new());
            let expected = match kind {
                0 => serial.select_noncheck(&mut a, -10000, 10000, false, &mut am),
                1 => serial.select_noncheck_for_search(&mut a, -10000, 10000, false, &mut am, true),
                2 => serial.select_noncheck_stages_observed(&mut a, -10000, 10000, false, &mut am, |stage| av.push(stage)),
                _ => serial.select_noncheck_detailed_observed(&mut a, -10000, 10000, false, &mut am, |_| {}, |_| {}),
            };
            let actual = match kind {
                0 => worker.select_noncheck(&mut b, -10000, 10000, false, &mut bm),
                1 => worker.select_noncheck_for_search(&mut b, -10000, 10000, false, &mut bm, true),
                2 => worker.select_noncheck_stages_observed(&mut b, -10000, 10000, false, &mut bm, |stage| bv.push(stage)),
                _ => worker.select_noncheck_detailed_observed(&mut b, -10000, 10000, false, &mut bm, |_| {}, |_| {}),
            };
            assert_eq!((actual, b, bm, bv, worker.stats), (expected, a, am, av, serial.stats));
        }
        let map = Influence { profiles: [[255; 64], [0; 64]] };
        for fresh in [false, true] {
            let mut a = Node::root(current, &serial.root);
            let mut b = a;
            let (mut ad, mut bd) = (None, None);
            let expected = if fresh { serial.fresh_detailed_observed(&mut a, &map, false, |value| ad=Some(value)) }
                else { serial.full_detailed_observed(&mut a, &map, false, |value| ad=Some(value)) };
            let actual = if fresh { worker.fresh_detailed_observed(&mut b, &map, false, |value| bd=Some(value)) }
                else { worker.full_detailed_observed(&mut b, &map, false, |value| bd=Some(value)) };
            assert_eq!((actual,b,bd,worker.stats),(expected,a,ad,serial.stats));
        }
    });
    assert_eq!(readiness_probe_count(), probes);
}

#[test]
fn q_static_returns_discard_prepared_rows_and_checked_joined_fixture_is_producer_only() {
    for fen in [EMPTY, PROMOTION, JOINED_EP] {
        let current = position(fen);
        assert!(!movegen::in_check(&current, current.side));
        let mut serial = configured::<true>(&current, 1, false);
        let mut worker = configured::<true>(&current, 3, true);
        let mut a = Node::root(current, &serial.root);
        let mut b = a;
        let (mut am, mut bm) = (None,None);
        let expected = serial.select_noncheck_for_search(&mut a,-10000,-9999,false,&mut am,true);
        let mut list = sentinel();
        let (actual,prepared) = with_forced_readiness(false, || worker.select_noncheck_q_inventory(
            &mut b,-10000,-9999,false,&mut bm,true,true,&mut list,
        ));
        assert!(prepared && actual.initially_full);
        let value=actual.evaluation;
        assert!(crate::quiescence_policy::evaluation_return(value.lower,value.upper,value.score,-10000,-9999).is_some());
        assert_eq!((actual,b,bm,worker.stats),(expected,a,am,serial.stats));
        if fen==EMPTY { assert_eq!(list.len,0); }
    }
    // This direct conditional FULL tests producer totality/order for joined EP
    // under double check. The actual Q caller must exclude checked positions.
    let current=position("1b5k/8/8/2Pn4/5K2/8/8/8 w - d6 0 1");
    assert!(movegen::in_check(&current,current.side));
    let map=Influence::build(&current);
    let mut serial=configured::<true>(&current,1,false);
    let mut worker=configured::<true>(&current,3,true);
    let mut a=Node::root(current,&serial.root);let mut b=a;
    let expected=serial.full(&mut a,&map,true);
    let mut list=sentinel();let mut prepared=false;
    let actual=with_forced_readiness(false, || worker.full_impl_prepare::<false,true,_,_,_>(
        &mut b,&map,true,|_|{},|_|{},true,true,|position| {
            tactical::generate_for_search(position,&mut list,true);prepared=true;
        },
    ));
    let mut expected_list=MoveList::new();
    tactical::generate_for_search(&current,&mut expected_list,true);
    assert!(prepared);
    assert_eq!(list.as_slice(),expected_list.as_slice());
    assert_eq!(list.moves[0].to_string(),"c5d6");
    assert_eq!((actual,b,worker.stats),(expected,a,serial.stats));
}
