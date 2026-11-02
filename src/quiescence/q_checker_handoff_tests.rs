//! Exact checker handoff and actual-owner controls; no production witnesses.
use super::*;
use crate::colors_worker::with_forced_readiness;
use crate::types::{Color, MoveKind, PieceKind, Square};
use std::cell::{Cell, RefCell};

#[derive(Clone, Debug)]
struct Reply {
    position: Position,
    squares: [Square; 2],
    len: usize,
    reused: bool,
}
#[derive(Default)]
struct Capture { discoveries: usize, replies: Vec<Reply> }
thread_local! {
    static FALLBACK: Cell<bool> = const { Cell::new(false) };
    static CAPTURE: RefCell<Option<Capture>> = const { RefCell::new(None) };
}
pub(crate) fn force_fallback() -> bool { FALLBACK.with(Cell::get) }
pub(crate) fn record_discovery(limit: usize) {
    if limit == 2 {
        CAPTURE.with(|cell| { if let Some(c) = cell.borrow_mut().as_mut() { c.discoveries += 1; } });
    }
}
pub(crate) fn record_reply(limit: usize, position: &Position, squares: [Square; 2],
    len: usize, reused: bool)
{
    if limit == 2 {
        CAPTURE.with(|cell| { if let Some(c) = cell.borrow_mut().as_mut() {
            c.replies.push(Reply { position: *position, squares, len, reused });
        } });
    }
}
fn capture<R>(fallback: bool, f: impl FnOnce() -> R) -> (R, Capture) {
    struct Clear;
    impl Drop for Clear { fn drop(&mut self) {
        FALLBACK.with(|v| v.set(false));
        CAPTURE.with(|v| { v.borrow_mut().take(); });
    } }
    assert!(!force_fallback());
    FALLBACK.with(|v| v.set(fallback));
    CAPTURE.with(|v| { assert!(v.borrow().is_none()); *v.borrow_mut() = Some(Capture::default()); });
    let _clear = Clear;
    let value = f();
    let c = CAPTURE.with(|v| v.borrow_mut().take().unwrap());
    (value, c)
}
fn square(text: &str) -> Square { Square::parse(text).unwrap() }

fn equal_replies(position: &Position, known: crate::movegen::ProjectedCheckers) {
    let mut old = MoveList::new();
    let mut new = MoveList::new();
    old.moves.fill(Move(0xffff)); new.moves.fill(Move(0xffff));
    let (old_len, old_calls) = capture(false, || movegen::legal_replies_up_to_two(position, &mut old));
    let (new_len, new_calls) = capture(false, ||
        movegen::legal_replies_up_to_two_with_projected(position, &mut new, known));
    assert_eq!((new_len, new.len, new.moves), (old_len, old.len, old.moves));
    assert_eq!(old_calls.discoveries, 1);
    assert_eq!(new_calls.discoveries, 0);
    assert_eq!(new_calls.replies.len(), 1);
    assert!(new_calls.replies[0].reused);
}

#[test]
fn q_checker_handoff_projected_and_played_inputs_match_for_native_moves() {
    let mut kinds = [false; 4]; // ordinary, EP, promotion, castle
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1",
        "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
        "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
        "7k/8/8/3pP3/8/8/8/K7 w - d6 0 1",
        "k7/8/8/8/3Pp3/8/8/7K b - d3 0 1",
        "1r5k/P7/8/8/8/8/8/7K w - - 0 1",
    ] {
        let parent = Position::from_fen(fen).unwrap();
        parent.validate().unwrap();
        let before = parent;
        let enemy_king = parent.piece_squares(parent.side.opponent(), PieceKind::King)[0];
        let mut legal = MoveList::new();movegen::generate_legal(&parent, &mut legal);
        assert!(legal.len > 0);
        for &movement in legal.as_slice() {
            kinds[match movement.kind() { MoveKind::Ordinary => 0, MoveKind::EnPassant => 1,
                MoveKind::Promotion(_) => 2, MoveKind::Castle => 3 }] = true;
            let projected = parent.attack_view().projected(&parent, movement);
            let child = parent.played_unchecked(movement);
            assert_eq!(projected, child.attack_view());
            assert_eq!(child.piece_squares(child.side, PieceKind::King)[0], enemy_king);
            assert_eq!(child.side.opponent(), parent.side);
            let known = movegen::projected_checkers_bits(&projected, enemy_king, parent.side);
            assert_eq!(known.identities(), child.attack_view().ordered_attackers::<2>(enemy_king, child.side.opponent()));
            equal_replies(&child, known);
        }
        assert_eq!(parent, before);
    }
    assert_eq!(kinds, [true; 4]);
}

#[test]
fn q_checker_handoff_keeps_exact_pair_when_special_double_flag_is_false() {
    // Coherent pre-legality fixtures include a pre-existing third route and an
    // unsafe king move. They make no claim about orthodox root reachability.
    for (fen, token, expected, flags) in [
        ("4k3/3P4/5N2/8/8/8/R7/K7 w - - 0 1", "a2e2", ["d7", "f6"], (true, false)),
        ("8/8/5N2/8/4k3/8/8/K4N2 w - - 0 1", "f1d2", ["f6", "d2"], (true, true)),
        ("8/8/6B1/8/4k3/2Kp4/8/8 w - - 0 1", "c3d3", ["g6", "d3"], (true, true)),
    ] {
        let parent = Position::from_fen(fen).unwrap();
        let movement = Move::new(square(&token[..2]), square(&token[2..]), MoveKind::Ordinary);
        let projected = parent.attack_view().projected(&parent, movement);
        let king = parent.piece_squares(parent.side.opponent(), PieceKind::King)[0];
        let known = movegen::projected_checkers_bits(&projected, king, parent.side);
        assert_eq!(known.identities(), (expected.map(square), 2));
        assert_eq!(known.flags(movement.to()), flags);
        let child = parent.played_unchecked(movement);
        assert_eq!(child.attack_view(), projected);
        equal_replies(&child, known);
    }
}

#[test]
fn q_checker_handoff_capped_rows_keep_zero_one_two_and_joined_ep_order() {
    for (fen, expected) in [
        ("7k/6Q1/5K2/8/8/8/8/8 b - - 0 1", &[][..]),
        ("7k/7R/6K1/8/8/8/8/8 b - - 0 1", &["h8g8"][..]),
        ("5n1k/8/8/5b2/8/8/8/K6R b - - 0 1", &["h8g7", "h8g8"][..]),
        ("7k/8/8/8/2b5/2p5/2R4r/K6r w - - 0 1", &["c2c1"][..]),
    ] {
        let position = Position::from_fen(fen).unwrap();
        let king = position.piece_squares(position.side, PieceKind::King)[0];
        let known = movegen::projected_checkers_bits(&position.attack_view(), king, position.side.opponent());
        equal_replies(&position, known);
        let mut list = MoveList::new();
        movegen::legal_replies_up_to_two_with_projected(&position, &mut list, known);
        assert_eq!(list.as_slice().iter().map(ToString::to_string).collect::<Vec<_>>(),
            expected.iter().map(|name| name.to_string()).collect::<Vec<_>>());
    }
    let position = Position::from_fen("1b5k/8/8/2Pn4/5K2/8/8/8 w - d6 0 1").unwrap();
    let king = position.piece_squares(position.side, PieceKind::King)[0];
    let known = movegen::projected_checkers_bits(&position.attack_view(), king, position.side.opponent());
    assert_eq!(known.identities().1, 2);
    equal_replies(&position, known);
    let mut list = MoveList::new();
    assert_eq!(movegen::legal_replies_up_to_two_with_projected(&position, &mut list, known), 2);
    assert_eq!(list.moves[0].to_string(), "c5d6");
}

#[derive(Default, Debug, PartialEq, Eq)]
struct Events(Vec<String>);
impl Observer for Events {
    const ENABLED: bool = true;
    type Parent = Retained;
    type Frame = usize;
    fn parent(retained: &Retained) -> Retained { *retained }
    fn enter(&mut self, position: &Position, entry: Entry, previous: Option<Move>, parent: Retained,
        arrival: Retained, checked: bool, work: Work) -> usize
    {
        let index = self.0.len();
        self.0.push(format!("enter {position:?} {entry:?} {previous:?} {parent:?} {arrival:?} {checked} {work:?}"));index
    }
    fn stage(&mut self, stage: EvaluationStage) { self.0.push(format!("stage {stage:?}")); }
    fn ordered(&mut self) { self.0.push("ordered".into()); }
    fn leave(&mut self, frame: usize, retained: Retained, score: i32, pv: &[Move], work: Work) {
        self.0.push(format!("leave {frame} {retained:?} {score} {pv:?} {work:?}"));
    }
}
#[derive(Clone, Copy)]
enum Route { Private, Public, Observed }
struct Run<const D: bool> {
    search: Quiescence<D>, node: Node, history: SearchHistory,
    value: Result<i32, Stopped>, capture: Capture, events: Events,
}
fn run<const D: bool>(fallback: bool, route: Route, budget: usize, limit: Option<u64>) -> Run<D> {
    let position = Position::from_fen("7k/7p/5KQ1/8/8/8/8/8 w - - 0 1").unwrap();
    let mut search = Quiescence::<D>::new(&position);
    search.set_threads(budget).unwrap();
    search.evaluator.set_owner_local_inventory(true).unwrap();
    search.evaluator.set_q_owner_local_inventory(true).unwrap();
    search.bind_geometry_permission(&position);
    let (mut node, _) = search.prepare_root_with_influence(position);
    node.retained.positional = 123;node.retained.pawn_progress = -17;node.retained.age = 7;
    let mut history = SearchHistory::new(&position.null_child());history.push(&position, None);
    let before = (history.search_path().to_vec(), history.repetition_count(false), history.repetition_count(true));
    let entry = Entry { ply: 1, target: 1, iteration_depth: 1, lower: -10000, upper: 10000,
        analysis: 0, capture_exception: false };
    let mut events = Events::default();let parent = node.retained;
    search.begin_owned_sequence(Limits { nodes: limit });
    let (value, recorded) = capture(fallback, || with_forced_readiness(false, || match route {
        Route::Private => search.test_visit_q_activated(&mut node, &mut history, entry, Some(false), false),
        Route::Public => search.search_subtree(&mut node, &mut history, entry, Limits { nodes: limit }).map(|v| v.score),
        Route::Observed => search.test_visit_q_observed_activated(&mut node, &mut history, entry,
            Some(false), false, parent, &mut events),
    }));
    assert_eq!(node.position, position);
    assert_eq!(history.search_ply(), 1);
    assert_eq!((history.search_path().to_vec(), history.repetition_count(false), history.repetition_count(true)), before);
    Run { search, node, history, value, capture: recorded, events }
}
fn equal<const D: bool>(a: &Run<D>, b: &Run<D>) {
    assert_eq!(a.value, b.value);assert_eq!(a.node, b.node);
    assert_eq!(a.search.work(), b.search.work());assert_eq!(a.search.stats, b.search.stats);
    assert_eq!(a.search.evaluator.stats, b.search.evaluator.stats);
    assert_eq!(a.search.learning.history, b.search.learning.history);
    assert_eq!(a.search.learning.killers, b.search.learning.killers);
    assert_eq!(a.search.learning.total, b.search.learning.total);
    assert_eq!(a.search.pv, b.search.pv);assert_eq!(a.search.pv_len, b.search.pv_len);
    assert_eq!(a.history.search_path(), b.history.search_path());assert_eq!(a.events, b.events);
    for (left, right) in a.search.candidates.iter().zip(b.search.candidates.iter()) {
        assert_eq!(left.as_slice(), right.as_slice());
    }
    let replies = |run: &Run<D>| run.capture.replies.iter().map(|r| (r.position,r.squares,r.len)).collect::<Vec<_>>();
    assert_eq!(replies(a), replies(b));
    #[cfg(feature = "branch-transactions")]
    assert_eq!(a.history, b.history);
}

#[test]
fn q_checker_handoff_private_owner_removes_only_duplicate_discovery() {
    owned_root_witness();
    for budget in [1, 3] {
        let new = run::<false>(false, Route::Private, budget, None);
        let old = run::<false>(true, Route::Private, budget, None);
        equal(&new, &old);assert!(new.value.is_ok());
        assert!(!new.capture.replies.is_empty());
        assert!(old.capture.replies.iter().all(|r| !r.reused));
        assert_eq!(old.capture.discoveries, old.capture.replies.len());
        if cfg!(any(feature = "branch-transactions", feature = "child-preparation")) {
            assert!(new.capture.replies.iter().all(|r| !r.reused));
            assert_eq!(new.capture.discoveries, new.capture.replies.len());
        } else {
            assert!(new.capture.replies.iter().all(|r| r.reused));
            assert_eq!(new.capture.discoveries, 0);
        }
    }
}

// Exercise the real owned-root driver: no manually bound geometry permission
// and no direct test_visit_q entry. SCREEN and REPLY2 are controlled roots,
// not claims about a particular released workload's occurrence distribution.
fn owned_root_witness() {
    for budget in [1, 3] {
        for fen in ["7k/7p/5KQ1/8/8/8/8/8 w - - 0 1",
                    "7k/8/8/8/8/8/1R6/K7 w - - 0 1"] {
            let position = Position::from_fen(fen).unwrap();
            let mut new = Quiescence::<false>::new(&position);
            let mut old = Quiescence::<false>::new(&position);
            for search in [&mut new, &mut old] {
                search.config.tts_bytes = 65536;
                search.set_threads(budget).unwrap();
                search.evaluator.set_owner_local_inventory(true).unwrap();
                search.evaluator.set_q_owner_local_inventory(true).unwrap();
            }
            let mut nh = SearchHistory::new(&position);
            let mut oh = SearchHistory::new(&position);
            let (actual, nc) = capture(false, || with_forced_readiness(false, ||
                new.run_iterations(position, &mut nh, 2, Limits::default())));
            let (expected, oc) = capture(true, || with_forced_readiness(false, ||
                old.run_iterations(position, &mut oh, 2, Limits::default())));
            let actual = actual.unwrap();let expected = expected.unwrap();
            assert_eq!((&actual.initial_candidates,actual.score,&actual.pv,actual.work,actual.stats,actual.evaluations),
                (&expected.initial_candidates,expected.score,&expected.pv,expected.work,expected.stats,expected.evaluations));
            assert_eq!(actual.iterations.len(), expected.iterations.len());
            for (a,b) in actual.iterations.iter().zip(&expected.iterations) {
                assert_eq!((a.depth,&a.candidates,a.score,&a.pv,a.work),
                           (b.depth,&b.candidates,b.score,&b.pv,b.work));
                assert!(a.steps.is_empty() && b.steps.is_empty());
            }
            assert_eq!(new.work(), old.work());assert_eq!(new.stats, old.stats);
            assert_eq!(new.evaluator.stats, old.evaluator.stats);
            assert_eq!(new.learning.history, old.learning.history);
            assert_eq!(new.learning.killers, old.learning.killers);
            assert_eq!(new.learning.total, old.learning.total);
            assert_eq!(new.pv, old.pv);assert_eq!(new.pv_len, old.pv_len);
            assert_eq!(new.extension_flags, old.extension_flags);
            assert_eq!(new.remembered.as_ref().unwrap().tt_prefetch_test_state(),
                       old.remembered.as_ref().unwrap().tt_prefetch_test_state());
            for (a,b) in new.candidates.iter().zip(old.candidates.iter()) {
                assert_eq!(a.as_slice(), b.as_slice());
            }
            assert_eq!(nh.search_ply(), 0);assert_eq!(oh.search_ply(), 0);
            assert_eq!(nh.search_path(), oh.search_path());
            #[cfg(feature = "branch-transactions")]
            assert_eq!(nh, oh);
            let facts = |c: &Capture| c.replies.iter().map(|r| (r.position,r.squares,r.len)).collect::<Vec<_>>();
            assert_eq!(facts(&nc), facts(&oc));
            assert!(!nc.replies.is_empty(), "actual owned root must reach capped replies");
            assert_eq!(oc.discoveries, oc.replies.len());
            assert!(oc.replies.iter().all(|r| !r.reused));
            if cfg!(any(feature = "branch-transactions", feature = "child-preparation")) {
                assert!(nc.replies.iter().all(|r| !r.reused));
                assert_eq!(nc.discoveries, nc.replies.len());
            } else {
                assert!(nc.replies.iter().all(|r| r.reused));
                assert_eq!(nc.discoveries, 0);
            }
        }
    }
}

#[test]
fn q_checker_handoff_public_diagnostic_and_observed_routes_keep_discovery() {
    for route in [Route::Public, Route::Observed] {
        let new = run::<false>(false, route, 1, None);
        let old = run::<false>(true, route, 1, None);equal(&new, &old);
        assert!(!new.capture.replies.is_empty());
        assert!(new.capture.replies.iter().all(|r| !r.reused));
        assert_eq!(new.capture.discoveries, new.capture.replies.len());
    }
    let new = run::<true>(false, Route::Private, 1, None);
    let old = run::<true>(true, Route::Private, 1, None);equal(&new, &old);
    assert!(!new.capture.replies.is_empty());assert!(new.capture.replies.iter().all(|r| !r.reused));
    assert_eq!(new.capture.discoveries, new.capture.replies.len());
}

#[test]
fn q_checker_handoff_stops_and_standalone_panic_boundary_are_preserved() {
    let new = run::<false>(false, Route::Private, 1, Some(1));
    let old = run::<false>(true, Route::Private, 1, Some(1));equal(&new, &old);
    assert_eq!(new.value, Err(Stopped::NodeLimit(1)));
    // Malformed/public standalone input must still clear before its original
    // king-lookup panic; it has no projected token and receives no new authority.
    let mut bad = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
    bad.counts[Color::White.index()][PieceKind::King.index()] = 0;
    let mut list = MoveList::new();list.push(Move::NONE);
    let panic = std::panic::catch_unwind(std::panic::AssertUnwindSafe(||
        movegen::legal_replies_up_to_two(&bad, &mut list)));
    assert!(panic.is_err());assert_eq!(list.len, 0);
    assert!(std::mem::size_of::<crate::movegen::ProjectedCheckers>() <= 3);
}
