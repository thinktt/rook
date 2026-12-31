//! Pure non-check quiescence screens and ordinary-capture estimate consumption.
//! These helpers neither apply moves nor perform the final own-king safety test.
use crate::evaluation::RootContext;
use crate::influence::{profile_sum, Influence};
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, PieceKind, Square};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CaptureContext {
    pub ply: i32,
    pub target: i32,
    /// The enclosing root iteration, preserved through tactical recursion.
    pub iteration_depth: i32,
    pub best: i32,
    pub alpha: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CaptureDecision {
    pub estimate: i32,
    /// Optimistic update that must survive a later check/king-safety rejection.
    pub best: i32,
    pub force_search: bool,
    pub defense_queried: bool,
}

/// Ordered static return from an admitted, non-check evaluation.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum EvaluationReturn {
    LowerBound(i32),
    UpperBound(i32),
    StandPat(i32),
}

impl EvaluationReturn {
    pub fn score(self) -> i32 {
        match self {
            Self::LowerBound(score) | Self::UpperBound(score) | Self::StandPat(score) => score,
        }
    }
}

/// Consume bounds before standing score, using the incoming alpha unchanged.
/// None continues to tactical generation. Checked nodes bypass this policy.
#[inline]
pub fn evaluation_return(
    lower_bound: i32,
    upper_bound: i32,
    score: i32,
    alpha: i32,
    beta: i32,
) -> Option<EvaluationReturn> {
    if lower_bound >= beta {
        Some(EvaluationReturn::LowerBound(lower_bound))
    } else if upper_bound <= alpha {
        Some(EvaluationReturn::UpperBound(upper_bound))
    } else if score >= beta {
        Some(EvaluationReturn::StandPat(score))
    } else {
        None
    }
}

pub fn capture_exception(parent: &Position, movement: &Move) -> bool {
    if matches!(movement.kind(), MoveKind::Promotion(_)) {
        return true;
    }
    let victim = parent.board[movement.to().0 as usize];
    if victim.is_empty() {
        return false;
    }
    let counts = parent.counts[victim.color().index()];
    if counts[PieceKind::Pawn.index()] >= 3 {
        return false;
    }
    if victim.kind() == PieceKind::Pawn {
        return true;
    }
    let knight = counts[PieceKind::Knight.index()] as u16;
    let bishop = counts[PieceKind::Bishop.index()] as u16;
    let rook = counts[PieceKind::Rook.index()] as u16;
    let queen = counts[PieceKind::Queen.index()] as u16;
    (knight + bishop + rook + queen + (knight + rook) / 16) % 16 <= 2
}

/// Relative to the capturing side; excludes the current static standing score.
/// The caller admits ordinary, non-promoting, non-EP captures before this helper.
pub fn allowance(
    root: &RootContext,
    parent: &Position,
    movement: &Move,
    retained_positional: i32,
    pawn_progress: i32,
) -> i32 {
    allowance_using(root, parent, movement, retained_positional, pawn_progress, None)
}

#[inline]
pub(crate) fn allowance_using(
    root: &RootContext,
    parent: &Position,
    movement: &Move,
    retained_positional: i32,
    pawn_progress: i32,
    table: Option<&mut crate::evaluation::MaterialTable>,
) -> i32 {
    capture_allowance(root, parent, movement, retained_positional, pawn_progress, table).0
}

/// Q needs the same parent-side exception again at child admission.
#[inline]
pub(crate) fn capture_allowance(
    root: &RootContext,
    parent: &Position,
    movement: &Move,
    retained_positional: i32,
    pawn_progress: i32,
    table: Option<&mut crate::evaluation::MaterialTable>,
) -> (i32, bool) {
    debug_assert_eq!(movement.kind(), MoveKind::Ordinary);
    let victim = parent.board[movement.to().0 as usize];
    debug_assert!(!victim.is_empty() && victim.kind() != PieceKind::King);
    let sign = if victim.color() == Color::White {
        1
    } else {
        -1
    };
    let gain = -sign * match table {
        Some(table) => table.capture_delta(root, parent, victim.color(), victim.kind()),
        None => root.capture_delta(parent, victim.color(), victim.kind()),
    };
    let retained = if victim.kind() == PieceKind::Pawn && sign * pawn_progress > 0 {
        pawn_progress
    } else {
        retained_positional
    };
    let exception = capture_exception(parent, movement);
    let amount = gain + 50 + (sign * retained).max(0) + if exception { 800 } else { 0 };
    (amount, exception)
}

/// Policy value, distinct from the ordering-only king1500/low-attacker bonus.
pub fn moving_value(root: &RootContext, parent: &Position, movement: &Move) -> i32 {
    let piece = parent.board[movement.from().0 as usize];
    debug_assert!(!piece.is_empty());
    if piece.kind() == PieceKind::King {
        50
    } else {
        root.values[piece.color().index()][piece.kind().index()]
    }
}

/// Both influence profiles remain unchanged. This is occupant-color support,
/// not an adjusted relation query or a legal-attack test; it charges no work.
pub fn destination_support(parent: &Position, influence: &Influence, destination: Square) -> bool {
    let victim = parent.board[destination.0 as usize];
    if victim.is_empty() {
        return false;
    }
    profile_sum(influence.code(victim.color(), destination)) > 0
        && profile_sum(influence.code(victim.color().opponent(), destination)) <= 1
}

/// A lazy native callback makes support consultation explicit without allocation.
/// The returned optimistic best is applied before later eligibility/king safety.
pub fn capture_policy<F: FnOnce() -> bool>(
    initial_estimate: i32,
    moving_piece_value: i32,
    context: CaptureContext,
    defended: F,
) -> CaptureDecision {
    debug_assert!(context.iteration_depth >= 1 && moving_piece_value >= 0);
    capture_with_price(initial_estimate, || moving_piece_value, context, defended)
}

/// The attacker's value matters only once a support query is possible.
#[inline]
pub(crate) fn capture_with_price(
    initial_estimate: i32,
    price: impl FnOnce() -> i32,
    context: CaptureContext,
    defended: impl FnOnce() -> bool,
) -> CaptureDecision {
    debug_assert!(context.iteration_depth >= 1);
    let threshold = context.best.max(context.alpha);
    let boundary = context.target + (context.iteration_depth - 1) / 2;
    let mut estimate = initial_estimate;
    let mut defense_queried = false;
    if context.ply >= boundary && initial_estimate > threshold {
        let moving_piece_value = price();
        debug_assert!(moving_piece_value >= 0);
        let discounted = initial_estimate - moving_piece_value;
        if discounted <= threshold {
            defense_queried = true;
            if defended() {
                estimate = discounted;
            }
        }
    }
    let force_search = estimate > threshold;
    CaptureDecision {
        estimate,
        best: if force_search {
            context.best
        } else {
            context.best.max(estimate)
        },
        force_search,
        defense_queried,
    }
}

pub fn is_recapture(movement: &Move, previous: Option<Move>) -> bool {
    previous.is_some_and(|earlier| earlier != Move::NONE && earlier.to() == movement.to())
}

/// Non-check step1, before special admission or ordinary capture estimation.
/// Checking is supplied by the caller's produced-child check classification.
pub fn initial_eligibility(
    parent: &Position,
    movement: &Move,
    previous: Option<Move>,
    checking: bool,
    ply: i32,
    target: i32,
    iteration_depth: i32,
) -> bool {
    debug_assert!(iteration_depth >= 1);
    let material_change = matches!(
        movement.kind(),
        MoveKind::Promotion(_) | MoveKind::EnPassant
    ) || !parent.board[movement.to().0 as usize].is_empty();
    (material_change || checking)
        && (ply <= target + iteration_depth || is_recapture(movement, previous))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    fn sq(text: &str) -> Square {
        Square::parse(text).unwrap()
    }
    fn ordinary(from: &str, to: &str) -> Move {
        Move::new(sq(from), sq(to), MoveKind::Ordinary)
    }
    fn pos(fen: &str) -> Position {
        Position::from_fen(fen).unwrap()
    }

    #[test]
    fn static_evaluation_returns_preserve_priority_equality_and_unclipped_values() {
        assert_eq!(evaluation_return(10, -10, 20, 0, 10), Some(EvaluationReturn::LowerBound(10)));
        assert_eq!(evaluation_return(-100, 0, 20, 0, 10), Some(EvaluationReturn::UpperBound(0)));
        assert_eq!(evaluation_return(-100, 100, 10, 0, 10), Some(EvaluationReturn::StandPat(10)));
        assert_eq!(evaluation_return(-100, 100, 9, 0, 10), None);
        assert_eq!(evaluation_return(1000, 2000, 900, 0, 10).unwrap().score(), 1000);
        assert_eq!(evaluation_return(-1000, -500, 900, 0, 10).unwrap().score(), -500);
    }

    #[test]
    fn capture_exception_uses_promotion_destination_color_and_pre_capture_population() {
        let mut parent = pos("7k/8/8/8/3r4/8/P7/K7 w - - 0 1");
        let capture = ordinary("a2", "d4");
        assert!(capture_exception(&parent, &capture));
        parent.counts[1][0] = 3;
        assert!(!capture_exception(&parent, &capture));
        parent.counts[1] = [2, 15, 0, 1, 0, 1];
        assert!(capture_exception(&parent, &capture));
        parent.counts[1][3] = 3;
        assert!(!capture_exception(&parent, &capture));
        parent.counts[1] = [2, 15, 3, 0, 0, 1];
        assert!(capture_exception(&parent, &capture));
        parent.counts[0] = [8, 10, 10, 10, 9, 1];
        assert!(capture_exception(&parent, &capture));
        let promotion = Move::new(sq("a2"), sq("a3"), MoveKind::Promotion(PieceKind::Knight));
        assert!(capture_exception(&parent, &promotion)); // Predicate does not validate geometry.
        let ep = pos("7k/8/8/3pP3/8/8/8/K7 w - d6 0 1");
        assert!(!capture_exception(
            &ep,
            &Move::new(sq("e5"), sq("d6"), MoveKind::EnPassant)
        ));
        let pawn = pos("7k/8/8/8/3p4/8/Q7/K7 w - - 0 1");
        assert!(capture_exception(&pawn, &ordinary("a2", "d4")));
    }

    #[test]
    fn allowance_uses_complete_fixed_root_material_delta_and_no_transition() {
        let parent = pos("7k/8/8/8/2n5/8/Q7/K7 w - - 0 1");
        let root = RootContext::neutral(&parent);
        let capture = ordinary("a2", "c4");
        let original = parent;
        let before = root.material(&parent);
        let mut removed = parent;
        removed.counts[1][1] -= 1;
        let gain = root.material(&removed) - before;
        assert_ne!(gain, root.values[1][1]); // Advantage adjustment changes the material delta.
        assert_eq!(allowance(&root, &parent, &capture, 0, 0), gain + 850);
        assert_eq!(parent, original);
        assert_eq!(root.counts, original.counts);
        let clipped = pos("7k/8/8/8/2n5/QQQQQQQ1/QQQQQQQQ/K7 w - - 0 1");
        let root = RootContext::neutral(&clipped);
        assert_eq!(root.material(&clipped), 7000);
        assert_eq!(allowance(&root, &clipped, &capture, 0, 0), 850); // Both material endpoints clip identically.
    }

    #[test]
    fn retained_selection_is_strict_signed_and_only_pawns_choose_progress() {
        for (fen, capture, sign) in [
            ("7k/8/8/8/2p5/8/Q7/K7 w - - 0 1", ordinary("a2", "c4"), -1),
            ("7k/q7/8/2P5/8/8/8/K7 b - - 0 1", ordinary("a7", "c5"), 1),
        ] {
            let parent = pos(fen);
            let root = RootContext::neutral(&parent);
            let baseline = allowance(&root, &parent, &capture, 0, 0);
            assert_eq!(
                allowance(&root, &parent, &capture, sign * 19, sign * 31),
                baseline + 31
            );
            assert_eq!(
                allowance(&root, &parent, &capture, sign * 19, 0),
                baseline + 19
            );
            assert_eq!(
                allowance(&root, &parent, &capture, sign * 19, -sign * 31),
                baseline + 19
            );
            assert_eq!(allowance(&root, &parent, &capture, -sign * 19, 0), baseline);
        }
        let parent = pos("7k/8/8/8/2n5/8/Q7/K7 w - - 0 1");
        let root = RootContext::neutral(&parent);
        let capture = ordinary("a2", "c4");
        let baseline = allowance(&root, &parent, &capture, 0, 0);
        assert_eq!(
            allowance(&root, &parent, &capture, -17, -500),
            baseline + 17
        );
    }

    #[test]
    fn lazy_price_matches_eager_capture_arithmetic_at_each_gate() {
        for ply in [2, 3, 4] {
            for (best, alpha) in [(90, 100), (100, 90), (100, 100)] {
                let context = CaptureContext { ply, target: 1, iteration_depth: 5, best, alpha };
                for initial in [80, 99, 100, 101, 120, 121] {
                    for value in [0, 1, 20, 1500] {
                        for defended in [false, true] {
                            let mut priced = false;
                            let mut queried = false;
                            let decision = capture_with_price(
                                initial,
                                || { priced = true; value },
                                context,
                                || { queried = true; defended },
                            );
                            let probe = ply >= 3 && initial > 100 && initial - value <= 100;
                            let estimate = if probe && defended { initial - value } else { initial };
                            assert_eq!(priced, ply >= 3 && initial > 100);
                            assert_eq!(queried, probe);
                            assert_eq!(decision, CaptureDecision {
                                estimate,
                                best: if estimate > 100 { best } else { best.max(estimate) },
                                force_search: estimate > 100,
                                defense_queried: probe,
                            });
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn policy_queries_only_selected_support_and_keeps_optimistic_best() {
        let context = CaptureContext {
            ply: 3,
            target: 1,
            iteration_depth: 5,
            best: 90,
            alpha: 100,
        };
        let queried = Cell::new(0);
        let result = capture_policy(111, 20, context, || {
            queried.set(queried.get() + 1);
            true
        });
        assert_eq!(queried.get(), 1);
        assert_eq!(
            result,
            CaptureDecision {
                estimate: 91,
                best: 91,
                force_search: false,
                defense_queried: true
            }
        );
        let no_support = capture_policy(111, 20, context, || false);
        assert_eq!(
            no_support,
            CaptureDecision {
                estimate: 111,
                best: 90,
                force_search: true,
                defense_queried: true
            }
        );
        let early = CaptureContext { ply: 2, ..context };
        assert!(!capture_policy(111, 20, early, || panic!("not selected")).defense_queried);
        assert!(
            !capture_policy(100, 20, context, || panic!("estimate equals threshold")).force_search
        );
        assert_eq!(capture_policy(120, 20, context, || true).estimate, 100);
        assert!(!capture_policy(120, 20, context, || true).force_search);
        assert!(
            !capture_policy(121, 20, context, || panic!(
                "deducted estimate remains above threshold"
            ))
            .defense_queried
        );
        assert!(
            !capture_policy(111, 0, context, || panic!(
                "zero attacker cannot straddle threshold"
            ))
            .defense_queried
        );
        let below_alpha = CaptureContext {
            best: -200,
            alpha: -100,
            ..context
        };
        let optimistic = capture_policy(-150, 200, below_alpha, || panic!("below threshold"));
        assert_eq!((optimistic.best, optimistic.force_search), (-150, false));
        // The caller must retain this best update even if it later rejects the move.
    }

    #[test]
    fn policy_depth_pairs_and_king_value_have_exact_boundaries() {
        for iteration in 1..=12 {
            let boundary = 7 + (iteration - 1) / 2;
            let context = CaptureContext {
                ply: boundary,
                target: 7,
                iteration_depth: iteration,
                best: 0,
                alpha: 0,
            };
            assert!(capture_policy(1, 1, context, || true).defense_queried);
            assert!(
                !capture_policy(
                    1,
                    1,
                    CaptureContext {
                        ply: boundary - 1,
                        ..context
                    },
                    || panic!("before depth boundary")
                )
                .defense_queried
            );
        }
        let king = pos("7k/8/8/8/8/8/1r6/K7 w - - 0 1");
        let root = RootContext::neutral(&king);
        assert_eq!(moving_value(&root, &king, &ordinary("a1", "b2")), 50);
        let pawn = pos("7k/8/8/8/3r4/2P5/8/K7 w - - 0 1");
        let mut root = RootContext::neutral(&pawn);
        root.values[0][0] = 99;
        assert_eq!(moving_value(&root, &pawn, &ordinary("c3", "d4")), 99); // No ordering-only +300.
    }

    #[test]
    fn support_counts_both_normalized_profiles_without_moving_piece_exclusion() {
        let parent = pos("7k/8/8/8/3n4/8/8/K7 w - - 0 1");
        let target = sq("d4");
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        let sum = |code: u8| -> u8 {
            [
                code & 1,
                (code / 2) % 2,
                (code / 4) % 4,
                (code / 16) % 4,
                (code / 64) % 4,
            ]
            .iter()
            .sum()
        };
        for white in 0..=255u16 {
            for black in 0..=255u16 {
                map.profiles[0][target.0 as usize] = white as u8;
                map.profiles[1][target.0 as usize] = black as u8;
                assert_eq!(
                    destination_support(&parent, &map, target),
                    sum(black as u8) > 0 && sum(white as u8) <= 1
                );
            }
        }
        map.profiles[0][target.0 as usize] = 8;
        map.profiles[1][target.0 as usize] = 1;
        assert!(!destination_support(&parent, &map, target)); // Two opposing normalized contributions, including the mover.
        map.profiles[0][target.0 as usize] = 4;
        assert!(destination_support(&parent, &map, target));
        assert!(!destination_support(&parent, &map, sq("e4"))); // Empty destination is always false.
        map.profiles[1][sq("h8").0 as usize] = 1;
        assert!(destination_support(&parent, &map, sq("h8"))); // Predicate also classifies king occupants.
    }

    #[test]
    fn late_nonrecapture_screen_precedes_special_force_and_recapture_ignores_kind() {
        let parent = pos("1r5k/P7/8/8/8/8/8/K7 w - - 0 1");
        let promotion = Move::new(sq("a7"), sq("b8"), MoveKind::Promotion(PieceKind::Queen));
        assert!(initial_eligibility(
            &parent, &promotion, None, false, 4, 2, 2
        ));
        assert!(!initial_eligibility(
            &parent, &promotion, None, true, 5, 2, 2
        ));
        let previous = Some(Move::new(sq("c6"), sq("b8"), MoveKind::Ordinary));
        assert!(initial_eligibility(
            &parent, &promotion, previous, false, 5, 2, 2
        ));
        let quiet = ordinary("a1", "b1");
        assert!(!initial_eligibility(&parent, &quiet, None, false, 1, 2, 2));
        assert!(initial_eligibility(&parent, &quiet, None, true, 1, 2, 2));
        assert!(!is_recapture(&ordinary("b1", "a1"), Some(Move::NONE)));
        let ep = pos("7k/8/8/3pP3/8/8/8/K7 w - d6 0 1");
        let movement = Move::new(sq("e5"), sq("d6"), MoveKind::EnPassant);
        assert!(initial_eligibility(&ep, &movement, None, false, 2, 1, 1));
        assert!(!initial_eligibility(&ep, &movement, None, false, 3, 1, 1));
    }
}
