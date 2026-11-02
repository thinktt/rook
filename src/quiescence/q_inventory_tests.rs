//! Actual Q caller controls; all snapshots/probes are absent from production.
use super::*;
use crate::colors_worker::{readiness_probe_count, with_forced_readiness};
use std::cell::RefCell;

const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const PROMOTION: &str = "1r5k/P7/8/8/8/8/8/7K w - - 0 1";
const JOINED_EP: &str = "7k/8/8/3Pr3/8/8/8/K7 w - e6 0 1";
const MATE: &str = "7k/6Q1/5K2/8/8/8/8/8 b - - 0 1";

#[derive(Clone, Debug)]
struct Event {
    demand: bool,
    prepared: bool,
    moves: Vec<Move>,
    initially_full: bool,
    refreshed: bool,
    generated_before: u64,
}
thread_local! {
    static TRACE: RefCell<Option<Vec<Event>>> = const { RefCell::new(None) };
}

pub(super) fn record_selection(ply: usize, prepared: bool, list: &MoveList,
    initially_full: bool, refreshed: bool)
{
    if ply != 1 { return; }
    TRACE.with(|cell| {
        if let Some(events) = cell.borrow_mut().as_mut() {
            events.push(Event { demand: false, prepared,
                moves: if prepared { list.as_slice().to_vec() } else { Vec::new() },
                initially_full, refreshed, generated_before: 0 });
        }
    });
}

pub(super) fn record_demand(ply: usize, prepared: bool, list: &MoveList,
    generated_before: u64)
{
    if ply != 1 { return; }
    TRACE.with(|cell| {
        if let Some(events) = cell.borrow_mut().as_mut() {
            events.push(Event { demand: true, prepared, moves: list.as_slice().to_vec(),
                initially_full: false, refreshed: false, generated_before });
        }
    });
}

fn trace<R>(f: impl FnOnce() -> R) -> (R, Vec<Event>) {
    struct Clear;
    impl Drop for Clear {
        fn drop(&mut self) { TRACE.with(|cell| { cell.borrow_mut().take(); }); }
    }
    TRACE.with(|cell| {
        assert!(cell.borrow().is_none());
        *cell.borrow_mut() = Some(Vec::new());
    });
    let _clear = Clear;
    let value = f();
    let events = TRACE.with(|cell| cell.borrow_mut().take().unwrap());
    (value, events)
}

fn input(fen: &str, enabled: bool, budget: usize)
    -> (Quiescence<true>, Node, SearchHistory)
{
    let position = Position::from_fen(fen).unwrap();
    position.validate().unwrap();
    let previous = position.null_child();
    let mut search = Quiescence::<true>::new(&position);
    search.config.tts_bytes = 65536;
    search.evaluator.set_threads(budget).unwrap();
    assert_eq!(search.evaluator.configured_threads(), budget);
    search.evaluator.set_owner_local_inventory(true).unwrap();
    search.evaluator.set_q_owner_local_inventory(enabled).unwrap();
    search.bind_geometry_permission(&position);
    let (node, _) = search.prepare_root_with_influence(position);
    let mut history = SearchHistory::new(&previous);
    history.push(&position, None);
    (search, node, history)
}

fn entry() -> Entry {
    Entry { ply: 1, target: 1, iteration_depth: 1, lower: -10000, upper: 10000,
        analysis: 0, capture_exception: false }
}

fn call(search: &mut Quiescence<true>, node: &mut Node, history: &mut SearchHistory,
    entry: Entry, limit: Option<u64>, checked: Option<bool>, replies: bool, ready: bool)
    -> (Result<i32, Stopped>, Vec<Event>, usize)
{
    search.begin_owned_sequence(Limits { nodes: limit });
    let before = readiness_probe_count();
    let (value, events) = trace(|| with_forced_readiness(ready, ||
        search.test_visit_q_activated(node, history, entry, checked, replies)));
    let probes = readiness_probe_count() - before;
    assert_eq!(history.search_ply(), entry.ply);
    (value, events, probes)
}

fn equal_owner(a: &Quiescence<true>, b: &Quiescence<true>, na: &Node, nb: &Node) {
    assert_eq!(na, nb);
    assert_eq!(a.work(), b.work());
    assert_eq!(a.stats, b.stats);
    assert_eq!(a.evaluator.stats, b.evaluator.stats);
    assert_eq!(a.learning.history, b.learning.history);
    assert_eq!(a.learning.killers, b.learning.killers);
    assert_eq!(a.learning.total, b.learning.total);
    assert_eq!(&a.pv[1][..a.pv_len[1]], &b.pv[1][..b.pv_len[1]]);
}

fn direct(position: &Position) -> MoveList {
    let mut list = MoveList::new();
    tactical::generate_for_search(position, &mut list, true);
    list
}

#[test]
fn q_inventory_actual_sparse_refresh_and_special_rows_match_original_unsorted_demand() {
    for (fen, sparse) in [(PROMOTION, true), (JOINED_EP, true), (START, false)] {
        let (mut off, mut a, mut ah) = input(fen, false, 3);
        let (mut on, mut b, mut bh) = input(fen, true, 3);
        assert!(!movegen::in_check(&a.position, a.position.side));
        let native = direct(&a.position);
        let (expected, off_events, off_queries) = call(&mut off, &mut a, &mut ah,
            entry(), Some(1), Some(false), false, false);
        let (actual, events, queries) = call(&mut on, &mut b, &mut bh,
            entry(), Some(1), Some(false), false, false);
        assert_eq!(actual, expected);
        equal_owner(&on, &off, &b, &a);
        assert_eq!(on.candidates[1].as_slice(), off.candidates[1].as_slice());
        assert_eq!((off_queries, queries), (0, 1));
        assert_eq!((events.len(), off_events.len()), (2, 2));
        assert!(!events[0].demand && events[0].prepared);
        assert_eq!((events[0].initially_full, events[0].refreshed), (sparse, !sparse));
        assert!(events[1].demand && events[1].prepared);
        assert_eq!(events[0].moves, native.as_slice());
        assert_eq!(events[1].moves, native.as_slice());
        assert_eq!(events[1].moves, off_events[1].moves);
        assert_eq!(events[1].generated_before, 0);
        assert_eq!(on.stats.generated, native.len as u64);
        if fen == PROMOTION {
            assert!(native.as_slice().iter().all(|m| matches!(m.kind(), MoveKind::Promotion(_))));
        } else if fen == JOINED_EP {
            assert_eq!(native.len, 1);
            assert_eq!(native.moves[0].kind(), MoveKind::EnPassant);
        } else {
            assert_eq!(native.len, 0);
        }
    }
}

#[test]
fn q_inventory_static_return_discards_actual_preparation_without_generation_charge() {
    let (mut off, mut a, mut ah) = input(PROMOTION, false, 3);
    let (mut on, mut b, mut bh) = input(PROMOTION, true, 3);
    let narrow = Entry { upper: -9999, ..entry() };
    let (expected, _, _) = call(&mut off, &mut a, &mut ah, narrow, None, Some(false), false, false);
    let (actual, events, queries) = call(&mut on, &mut b, &mut bh, narrow, None, Some(false), false, false);
    assert!(actual.is_ok());
    assert_eq!(actual, expected);
    equal_owner(&on, &off, &b, &a);
    assert_eq!((on.stats.nodes, on.stats.generated, on.stats.children), (1, 0, 0));
    assert_eq!(queries, 1);
    assert_eq!(events.len(), 1);
    assert!(!events[0].demand && events[0].prepared && !events[0].moves.is_empty());
}

#[test]
fn q_inventory_fast_only_and_lower_budgets_never_query_or_prepare() {
    let (mut off, mut a, mut ah) = input(START, false, 3);
    let (mut on, mut b, mut bh) = input(START, true, 3);
    let score = off.evaluator.fast(&a, false).score;
    let fast_only = Entry { lower: score + 250, upper: score + 251, ..entry() };
    let (expected, _, _) = call(&mut off, &mut a, &mut ah, fast_only, Some(1), Some(false), false, false);
    let (actual, events, queries) = call(&mut on, &mut b, &mut bh, fast_only, Some(1), Some(false), false, false);
    assert_eq!(actual, expected);
    equal_owner(&on, &off, &b, &a);
    assert_eq!((queries, on.evaluator.stats.full, on.evaluator.stats.influence_builds), (0, 0, 0));
    assert!(!events[0].initially_full && !events[0].refreshed);
    assert!(events.iter().all(|event| !event.prepared));
    for budget in [1, 2] {
        let (mut search, mut node, mut history) = input(PROMOTION, true, budget);
        let (_, events, queries) = call(&mut search, &mut node, &mut history,
            entry(), Some(1), Some(false), false, false);
        assert_eq!((queries, search.evaluator.stats.full), (0, 1));
        assert!(events.iter().all(|event| !event.prepared));
    }
}

#[test]
fn q_inventory_checked_reused_and_terminal_ply_keep_original_exclusions() {
    for replies in [false, true] {
        let (mut search, mut node, mut history) = input(MATE, true, 3);
        if replies { movegen::generate_legal(&node.position, &mut search.candidates[1]); }
        let (value, events, queries) = call(&mut search, &mut node, &mut history,
            entry(), Some(1), Some(true), replies, false);
        assert_eq!(value, Ok(-9999));
        assert_eq!((queries, search.evaluator.stats.full, search.evaluator.stats.fast), (0, 0, 0));
        assert_eq!(search.stats.reused_reply_lists, u64::from(replies));
        assert!(events.is_empty());
    }
    // Even an unchecked entry carrying reused-list admission cannot prepare.
    let (mut search, mut node, mut history) = input(PROMOTION, true, 3);
    let (_, events, queries) = call(&mut search, &mut node, &mut history,
        entry(), Some(1), Some(false), true, false);
    assert_eq!((queries, search.evaluator.stats.full), (0, 1));
    assert!(events.iter().all(|event| !event.prepared));
    let (mut search, mut node, _) = input(START, true, 3);
    let mut history = SearchHistory::new(&node.position);
    // Halfmove0 boundaries isolate terminal-ply dispatch from repetition return.
    for _ in 0..63 { history.push(&node.position, None); }
    let (_, events, queries) = call(&mut search, &mut node, &mut history,
        Entry { ply: 63, target: 63, ..entry() }, Some(1), Some(false), false, false);
    assert_eq!((queries, search.evaluator.stats.full, search.evaluator.stats.fast), (0, 0, 1));
    assert!(events.is_empty());
}

#[derive(Default)]
struct Stages { full: usize }
impl Observer for Stages {
    const ENABLED: bool = true;
    type Parent = ();
    type Frame = ();
    fn parent(_: &Retained) {}
    fn enter(&mut self, _: &Position, _: Entry, _: Option<Move>, _: (), _: Retained,
        _: bool, _: Work) {}
    fn stage(&mut self, stage: EvaluationStage) {
        self.full += usize::from(stage.kind == crate::evaluator::StageKind::Full);
    }
    fn ordered(&mut self) {}
    fn leave(&mut self, _: (), _: Retained, _: i32, _: &[Move], _: Work) {}
}

#[test]
fn q_inventory_public_root_subtree_and_observed_routes_never_query_or_prepare() {
    let (mut search, mut node, mut history) = input(PROMOTION, true, 3);
    let before = readiness_probe_count();
    let (value, events) = trace(|| with_forced_readiness(false, || search.search_subtree(
        &mut node, &mut history, entry(), Limits { nodes: Some(1) })));
    assert_eq!(value.err(), Some(Stopped::NodeLimit(1)));
    assert_eq!(readiness_probe_count(), before);
    assert!(events.iter().all(|event| !event.prepared));
    let before = readiness_probe_count();
    search.prepare_root(Position::from_fen(PROMOTION).unwrap());
    assert_eq!(readiness_probe_count(), before);
    let (mut search, mut node, mut history) = input(PROMOTION, true, 3);
    search.begin_owned_sequence(Limits { nodes: Some(1) });
    let before = readiness_probe_count();
    let mut observer = Stages::default();
    let (result, events) = trace(|| with_forced_readiness(false, || search.test_visit_q_observed_activated(
        &mut node, &mut history, entry(), Some(false), false, (), &mut observer)));
    assert_eq!(result, Err(Stopped::NodeLimit(1)));
    assert_eq!(observer.full, 1);
    assert_eq!(readiness_probe_count(), before);
    assert!(events.iter().all(|event| !event.prepared));
    assert_eq!(history.search_ply(), 1);
}

#[test]
fn q_inventory_ready_arm_and_fresh_activation_preserve_stop_order_state_and_work() {
    let (mut off, mut a, mut ah) = input(PROMOTION, false, 3);
    let (mut on, mut b, mut bh) = input(PROMOTION, true, 3);
    let (expected, _, _) = call(&mut off, &mut a, &mut ah,
        entry(), Some(1), Some(false), false, false);
    let (actual, events, queries) = call(&mut on, &mut b, &mut bh,
        entry(), Some(1), Some(false), false, false);
    assert_eq!(actual, Err(Stopped::NodeLimit(1)));
    assert_eq!(actual, expected);
    equal_owner(&on, &off, &b, &a);
    assert_eq!(on.candidates[1].as_slice(), off.candidates[1].as_slice());
    assert_eq!((queries, on.stats.nodes, on.stats.children), (1, 1, 1));
    assert!(events[0].prepared && events[1].prepared);
    let unsorted = direct(&b.position);
    assert_eq!(unsorted.as_slice().iter().map(ToString::to_string).collect::<Vec<_>>(),
        vec!["a7a8q".to_string(), "a7b8q".to_string()]);
    assert_eq!(on.candidates[1].moves[0].to_string(), "a7b8q");
    // Reuse the actual owner/node/history. This activation must start false;
    // a ready hint cannot inherit the previous activation's prepared row.
    // The enclosing test entry now clears its private geometry permission on
    // exit. Renew this fixture's validated admission for the next private call.
    off.bind_geometry_permission(&a.position);
    on.bind_geometry_permission(&b.position);
    let (expected, _, _) = call(&mut off, &mut a, &mut ah,
        entry(), Some(1), Some(false), false, true);
    let (actual, events, queries) = call(&mut on, &mut b, &mut bh,
        entry(), Some(1), Some(false), false, true);
    assert_eq!(actual, expected);
    equal_owner(&on, &off, &b, &a);
    assert_eq!(on.candidates[1].as_slice(), off.candidates[1].as_slice());
    assert_eq!(queries, 1);
    assert!(events.iter().all(|event| !event.prepared));
    assert_eq!(events[1].moves, unsorted.as_slice());
}
