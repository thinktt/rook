//! Focused controls for the enclosing owner contract. Worker reader gates and
//! terminal retirement remain in colors_worker tests; these use real entries.
use super::*;
use crate::engine::Search;
use crate::history::SearchHistory;
use crate::quiescence::{Entry, Limits, Observer, Work};
use std::cell::RefCell;
use std::panic::{catch_unwind, AssertUnwindSafe};

const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
thread_local! {
    static DEPTHS: RefCell<Option<Vec<usize>>> = const { RefCell::new(None) };
}

pub(super) fn record_depth(depth: usize) {
    DEPTHS.with(|cell| {
        if let Some(depths) = cell.borrow_mut().as_mut() { depths.push(depth); }
    });
}

fn depths<R>(body: impl FnOnce() -> R) -> (R, Vec<usize>) {
    struct Clear;
    impl Drop for Clear { fn drop(&mut self) { DEPTHS.with(|cell| { cell.borrow_mut().take(); }); } }
    DEPTHS.with(|cell| { assert!(cell.borrow().is_none()); *cell.borrow_mut() = Some(Vec::new()); });
    let _clear = Clear;
    let result = body();
    let values = DEPTHS.with(|cell| cell.borrow_mut().take().unwrap());
    (result, values)
}

fn configured() -> (Evaluator<true>, Position, Influence) {
    let position = Position::from_fen(START).unwrap();
    let mut evaluator = Evaluator::new(&position);
    evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();
    (evaluator, position, Influence::build(&position))
}

fn panic_message(result: std::thread::Result<()>, expected: &str) {
    let panic = result.unwrap_err();
    assert_eq!(panic.downcast_ref::<&str>().copied(), Some(expected));
}

#[test]
fn actual_first_iteration_keeps_outer_activation_across_nested_public_entries() {
    let position = Position::from_fen(START).unwrap();
    for budget in [2, 3] {
        let mut search = Search::<true>::new(&position);
        search.evaluator.set_threads_with_affinity(budget, || Ok(3)).unwrap();
        let mut history = SearchHistory::new(&position);
        let (result, trace) = depths(|| crate::first_iteration::run(
            &mut search, position, &mut history, Limits::default(),
        ));
        assert_eq!(result.unwrap().candidates.len(), 20);
        assert_eq!(trace.first(), Some(&1));
        assert_eq!(trace.last(), Some(&0));
        assert_eq!(trace.len(), 44); // outer + root + twenty real child entries
        for nested in trace[1..trace.len() - 1].chunks_exact(2) { assert_eq!(nested, [2, 1]); }
        let (result, stopped) = depths(|| crate::first_iteration::run(
            &mut search, position, &mut history, Limits { nodes: Some(0) },
        ));
        assert!(result.is_err());
        assert_eq!(stopped, [1, 2, 1, 2, 1, 0]);
        assert_eq!(history.search_ply(), 0);
        if let Some(worker) = search.evaluator.colors_worker.as_ref() { assert!(worker.is_parked()); }
        if let Some(worker) = search.evaluator.full_worker.as_ref() { assert!(worker.is_parked()); }
    }
}

#[test]
fn mode2_terminal_shutdown_dominates_nested_checkpoint_depth_restoration() {
    let position = Position::from_fen(START).unwrap();
    let mut evaluator = Evaluator::<true>::new(&position);
    evaluator.set_threads_with_affinity(2, || Ok(3)).unwrap();
    let mut outer = evaluator.full_activation_checkpoint();
    evaluator.open_full_activation(&mut outer).unwrap();
    let mut inner = evaluator.full_activation_checkpoint();
    evaluator.open_full_activation(&mut inner).unwrap();
    assert_eq!(evaluator.current_activation_depth, 2);
    evaluator.full_worker.as_mut().unwrap().shutdown().unwrap();
    evaluator.restore_full_activation(inner).unwrap();
    assert_eq!(evaluator.current_activation_depth, 0);
    evaluator.restore_full_activation(outer).unwrap();
    assert_eq!(evaluator.current_activation_depth, 0);
    let mut terminal = evaluator.full_activation_checkpoint();
    assert!(evaluator.open_full_activation(&mut terminal).is_err());
    evaluator.restore_full_activation(terminal).unwrap();
    assert_eq!(evaluator.current_activation_depth, 0);
    evaluator.set_threads(1).unwrap();
}

#[test]
fn standalone_full_fresh_and_stage_observers_run_after_actual_parking() {
    let (mut evaluator, position, influence) = configured();
    let parked = evaluator.colors_worker.as_ref().unwrap().test_observer();
    for kind in 0..5 {
        let mut node = Node::root(position, &evaluator.root);
        let mut calls = 0;
        let (value, trace) = depths(|| match kind {
            0 => evaluator.full_observed(&mut node, &influence, false,
                |_| { assert!(parked.is_parked()); calls += 1; }),
            1 => evaluator.full_detailed_observed(&mut node, &influence, false,
                |_| { assert!(parked.is_parked()); calls += 1; }),
            2 => evaluator.fresh_observed(&mut node, &influence, false,
                |_| { assert!(parked.is_parked()); calls += 1; }),
            3 => evaluator.fresh_detailed_observed(&mut node, &influence, false,
                |_| { assert!(parked.is_parked()); calls += 1; }),
            _ => evaluator.full_stage_observed(&mut node, &influence,
                |_| { assert!(parked.is_parked()); calls += 1; }),
        });
        assert_eq!(calls, 1);
        assert_eq!(trace, [1, 0]);
        assert_eq!(node.retained.age, 0);
        assert!(value.relation_queries > 0);
    }
    let mut node = Node::root(position, &evaluator.root);
    let score = evaluator.fast(&node, false).score;
    let before = evaluator.stats.full;
    let (selection, trace) = depths(|| evaluator.select_noncheck(
        &mut node, score + 250, score + 251, false, &mut None,
    ));
    assert!(!selection.initially_full && !selection.refreshed);
    assert!(trace.is_empty());
    assert_eq!(evaluator.stats.full, before);
    assert!(parked.is_parked());
}

#[test]
fn prefix_inventory_unwind_closes_before_return_and_preserves_original_panic() {
    let (mut evaluator, position, influence) = configured();
    let parked = evaluator.colors_worker.as_ref().unwrap().test_observer();
    let mut node = Node::root(position, &evaluator.root);
    node.retained.age = 19;
    let retained = node.retained;
    let stats = evaluator.stats;
    let result = catch_unwind(AssertUnwindSafe(|| {
        crate::colors_worker::with_forced_readiness(false, || {
            evaluator.full_impl_prepare::<false, true, _, _, _>(
                &mut node, &influence, false, |_| {}, |_| {}, true, true,
                |_| { assert!(!parked.is_parked()); panic!("prefix unwind"); },
            );
        });
    }));
    panic_message(result, "prefix unwind");
    assert!(parked.is_parked());
    assert_eq!(node.retained, retained);
    assert_eq!(evaluator.stats, stats);
    evaluator.full(&mut node, &influence, false);
    assert!(parked.is_parked());
}

#[test]
fn standalone_observer_unwind_already_sees_parked_helpers_and_allows_reuse() {
    let (mut evaluator, position, influence) = configured();
    let parked = evaluator.colors_worker.as_ref().unwrap().test_observer();
    for fresh in [false, true] {
        let mut node = Node::root(position, &evaluator.root);
        node.retained.age = 7;
        let before = evaluator.stats.full;
        let result = catch_unwind(AssertUnwindSafe(|| {
            if fresh {
                evaluator.fresh_detailed_observed(&mut node, &influence, false,
                    |_| { assert!(parked.is_parked()); panic!("observer unwind"); });
            } else {
                evaluator.full_observed(&mut node, &influence, false,
                    |_| { assert!(parked.is_parked()); panic!("observer unwind"); });
            }
        }));
        panic_message(result, "observer unwind");
        assert_eq!(evaluator.stats.full, before + 1);
        assert_eq!(node.retained.age, 0);
        assert!(parked.is_parked());
        evaluator.full(&mut node, &influence, false);
    }
}

#[test]
fn quiescence_observer_unwind_closes_its_enclosing_search_owner() {
    struct Observe(crate::colors_worker::ColorsWorkerObserver);
    impl Observer for Observe {
        const ENABLED: bool = true;
        type Parent = ();
        type Frame = ();
        fn parent(_: &Retained) {}
        fn enter(&mut self, _: &Position, _: Entry, _: Option<Move>, _: (),
            _: Retained, _: bool, _: Work) {}
        fn stage(&mut self, _: EvaluationStage) {
            assert!(!self.0.is_parked());
            panic!("quiescence observer unwind");
        }
        fn ordered(&mut self) {}
        fn leave(&mut self, _: (), _: Retained, _: i32, _: &[Move], _: Work) {}
    }
    let position = Position::from_fen(START).unwrap();
    let mut search = Search::<true>::new(&position);
    search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();
    let root = search.prepare_root(position);
    let mut legal = crate::movegen::MoveList::new();
    crate::movegen::generate_legal(&position, &mut legal);
    let movement = legal.as_slice()[0];
    let mut child = root.child(&search.evaluator.root, movement);
    let mut history = SearchHistory::new(&position);
    history.push(&child.position, Some(movement));
    let mut observer = Observe(search.evaluator.colors_worker.as_ref().unwrap().test_observer());
    let result = catch_unwind(AssertUnwindSafe(|| {
        search.search_subtree_observed(&mut child, &mut history,
            Entry { ply: 1, target: 1, iteration_depth: 1, lower: -10000,
                upper: 10000, analysis: 0, capture_exception: false },
            Limits::default(), &root.retained, &mut observer).unwrap();
    }));
    panic_message(result, "quiescence observer unwind");
    assert!(observer.0.is_parked());
    assert_eq!(history.search_ply(), 1);
}

#[test]
fn host_unwind_restores_original_owner_and_configuration_remains_available() {
    struct PanickingHost(crate::colors_worker::ColorsWorkerObserver);
    impl crate::host::Host for PanickingHost {
        fn started(&mut self, _: u32) -> std::io::Result<()> {
            assert!(!self.0.is_parked());
            panic!("host unwind");
        }
    }
    let position = Position::from_fen(START).unwrap();
    let mut search = Search::<true>::new(&position);
    search.config.tts_bytes = 65536;
    search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();
    let parked = search.evaluator.colors_worker.as_ref().unwrap().test_observer();
    let (mut search, _) = search.map_host(PanickingHost(parked));
    let mut history = SearchHistory::new(&position);
    let result = catch_unwind(AssertUnwindSafe(|| {
        search.run_work_timed(position, &mut history, crate::timed::Controls {
            average_cs: 1000, maximum_cs: 10000, origin: 0, seed: 0,
            randomness: 0, maximum_entered_iterations: 1,
        }, Limits::default()).ok();
    }));
    panic_message(result, "host unwind");
    assert!(search.evaluator.colors_worker.as_ref().unwrap().is_parked());
    search.set_threads(1).unwrap();
    let (mut search, _) = search.map_host(crate::host::NoHost);
    search.run_iterations(position, &mut history, 1, Limits::default()).unwrap();
}

#[cfg(not(feature = "branch-transactions"))]
#[test]
fn public_default_owner_types_preserve_send_and_sync() {
    fn send_sync<T: Send + Sync>() {}
    send_sync::<Evaluator<false>>();
    send_sync::<Evaluator<true>>();
    send_sync::<Search<false>>();
    send_sync::<Search<true>>();
}

#[cfg(not(feature = "branch-transactions"))]
#[test]
fn completed_search_owner_migrates_and_reconfigures_between_calls() {
    let position = Position::from_fen(START).unwrap();
    let mut search = Search::<true>::new(&position);
    search.config.tts_bytes = 65536;
    search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();
    let mut history = SearchHistory::new(&position);
    let first = search.run_iterations(position, &mut history, 1, Limits::default()).unwrap();
    let expected = (first.score, first.pv, first.work, first.evaluations);
    let (mut search, actual) = std::thread::spawn(move || {
        assert!(search.evaluator.colors_worker.as_ref().unwrap().is_parked());
        let (mut search, _) = search.map_host(crate::host::NoHost);
        let mut history = SearchHistory::new(&position);
        let next = search.run_iterations(position, &mut history, 1, Limits::default()).unwrap();
        assert!(search.evaluator.colors_worker.as_ref().unwrap().is_parked());
        (search, (next.score, next.pv, next.work, next.evaluations))
    }).join().unwrap();
    assert_eq!(actual, expected);
    search.evaluator.parameters.draw = 37;
    search.set_threads(1).unwrap();
    search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();
    let next = search.run_iterations(position, &mut history, 1, Limits::default()).unwrap();
    assert!(next.evaluations.full > 0);
    assert!(search.evaluator.colors_worker.as_ref().unwrap().is_parked());
}
