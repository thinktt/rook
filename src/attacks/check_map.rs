//! Reverse check destinations for the ordinary frontier and quiet-mate scan.
//! One immutable map belongs to one parent, across order changes and retries.
use super::{visibility, MASKS};
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, PieceKind};

pub(crate) struct CheckMap {
    project_from: u64,
    by_tag: [u64; 8],
}

impl CheckMap {
    const PROJECT: Self = Self {
        project_from: !0,
        by_tag: [0; 8],
    };

    /// The caller grants permission only for coherent generated moves.
    /// A setup with an already attacked enemy king can have surviving
    /// checkers unrelated to this move, even with perfectly valid planes.
    #[inline]
    pub(crate) fn new(position: &Position, enabled: bool) -> Self {
        if !enabled {
            return Self::PROJECT;
        }
        let side = position.side;
        let target = position.plane_king(side.opponent());
        let king = target.0 as usize;
        let [a, b, c, black] = *position.attack_planes();
        let occupied = a | b | c;
        let own = if side == Color::Black {
            black
        } else {
            occupied ^ black
        };
        let diagonal = visibility::diagonal(target, occupied);
        let straight = visibility::straight(target, occupied);
        let pawn = MASKS.pawn_sources[side.index()][king];
        let knight = MASKS.knight[king];
        let adjacent = MASKS.king[king];
        let bishops_queens = a & (b ^ c) & own;
        let rooks_queens = c & !b & own;
        let leapers = (pawn & a & !b & !c) | (knight & !a & b & !c) | (adjacent & !a & b & c);
        if (leapers & own) | (diagonal & bishops_queens) | (straight & rooks_queens) != 0 {
            return Self::PROJECT;
        }

        // Only vacating a first blocker can reveal a check. No such
        // discovery is possible on axes without an aligned friendly slider.
        let mut project_from = 0;
        if bishops_queens & visibility::diagonal_lines(target) != 0 {
            project_from |= diagonal;
        }
        if rooks_queens & visibility::straight_lines(target) != 0 {
            project_from |= straight;
        }
        Self {
            project_from,
            by_tag: [
                0,
                pawn,
                knight,
                diagonal,
                straight,
                diagonal | straight,
                adjacent,
                0,
            ],
        }
    }

    // Combine direct check targets with all occupied squares and the
    // one empty pawn rank that might extend. A source that can discover
    // check, including a pre-attacked king, always needs a closer look.
    #[inline]
    pub(crate) fn frontier_targets(&self, position: &Position) -> ([u64; 8], u64) {
        let [a,b,c,_] = *position.attack_planes();
        let all = a|b|c;
        let mut targets = self.by_tag.map(|x| x|all);
        targets[1] |= if position.side == Color::White { 0xff << 48 } else { 0xff << 8 };
        (targets, self.project_from)
    }

    /// An ordinary destination stays occupied, even on capture. Away from
    /// the possible discoveries above, only the mover can check. A slider
    /// vacating a first blocker on its own attack axis would already have
    /// been checking, which was excluded when constructing the map.
    #[inline]
    pub(crate) fn ordinary(&self, position: &Position, movement: Move) -> bool {
        debug_assert_eq!(movement.kind(), MoveKind::Ordinary);
        let from = movement.from().0;
        if self.project_from & (1u64 << from) != 0 {
            return projected(position, movement);
        }
        let tag = position.board[from as usize].0 & 7;
        self.by_tag[tag as usize] & (1u64 << movement.to().0) != 0
    }
}

// Keep the full fallback out of both hot loops.
#[inline(never)]
fn projected(position: &Position, movement: Move) -> bool {
    let bits = position.attack_view().projected(position, movement);
    let king = position.piece_squares(position.side.opponent(), PieceKind::King)[0];
    bits.attacked(king, position.side)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::movegen::{attacked, projected_board};
    use crate::types::{Piece, Square};

    fn mv(from: &str, to: &str) -> Move {
        Move::new(
            Square::parse(from).unwrap(),
            Square::parse(to).unwrap(),
            MoveKind::Ordinary,
        )
    }

    #[test]
    fn discoveries_reblocking_and_preexisting_attacks() {
        for (fen, movement, expected) in [
            // Discovered check, discovered plus direct check, reblocking.
            ("4k3/8/8/8/4B3/8/8/K3R3 w - - 0 1", mv("e4", "b7"), true),
            ("4k3/8/8/8/4B3/8/8/K3R3 w - - 0 1", mv("e4", "c6"), true),
            ("4k3/8/8/8/8/8/4P3/K3R3 w - - 0 1", mv("e2", "e3"), false),
            // The nonmoving king already starts in check. A move can
            // preserve it, evade it or change the set of checking pieces.
            ("4k3/8/8/8/8/8/8/K3R3 w - - 0 1", mv("a1", "b1"), true),
            ("4k3/8/8/8/8/8/8/K3R3 w - - 0 1", mv("e1", "f1"), false),
            ("K6r/8/8/8/8/8/8/r6k b - - 0 1", mv("a1", "b1"), true),
        ] {
            let p = Position::from_fen(fen).unwrap();
            let checks = CheckMap::new(&p, true);
            assert_ne!(checks.project_from & (1u64 << movement.from().0), 0);
            assert_eq!(checks.ordinary(&p, movement), expected);
            assert_eq!(projected(&p, movement), expected);
        }
    }

    #[test]
    fn disabled_map_keeps_original_projection_on_stale_input() {
        let mut p = Position::from_fen("4k3/8/8/8/8/8/8/K3R3 w - - 0 1").unwrap();
        p.board[Square::parse("e1").unwrap().0 as usize] = Piece(7);
        assert!(p.validate().is_err());
        let checks = CheckMap::new(&p, false);
        assert_eq!(checks.project_from, !0);
        let movement = mv("a1", "a2");
        assert_eq!(checks.ordinary(&p, movement), projected(&p, movement));
    }

    #[test]
    fn all_ordinary_endpoint_pairs_on_varied_placements() {
        let mut state = 0xebd4_021a_b35c_721f;
        let mut routes = [[0u32; 2]; 3];
        for _ in 0..4096 {
            let p = super::super::tests::constructed(&mut state);
            p.validate().unwrap();
            let king = p.piece_squares(p.side.opponent(), PieceKind::King)[0];
            let checks = CheckMap::new(&p, true);
            let already = attacked(&p.board, king, p.side);
            assert_eq!(checks.project_from == !0, already);
            // Broaden beyond legal moves. The two-square proof needs
            // ownership and destination constraints only.
            for from in (0..64).map(Square) {
                let mover = p.board[from.0 as usize];
                if mover.is_empty() || mover.color() != p.side {
                    continue;
                }
                let route = if already {
                    2
                } else {
                    usize::from(checks.project_from & (1u64 << from.0) != 0)
                };
                for to in (0..64).map(Square) {
                    let victim = p.board[to.0 as usize];
                    if to == king || (!victim.is_empty() && victim.color() == p.side) {
                        continue;
                    }
                    let movement = Move::new(from, to, MoveKind::Ordinary);
                    let expected = attacked(&projected_board(&p, movement), king, p.side);
                    assert_eq!(checks.ordinary(&p, movement), expected);
                    assert_eq!(projected(&p, movement), expected);
                    routes[route][usize::from(expected)] += 1;
                }
            }
        }
        assert!(routes.iter().flatten().all(|&count| count > 0));
        println!(
            "ordinary endpoint counts [no check, check] by direct, blocker, joined = {routes:?}"
        );
    }
}
