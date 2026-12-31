//! Per-inventory extension decision for generated ordinary-search moves.
//! Most destinations have one constant extension. Only the single
//! recapture square and possible advanced pawn targets need a second test.
use super::{policy, Move, Position};
use crate::types::{Color, PieceKind};

pub(super) struct Extensions {
    exceptions: u64,
    usual: u8,
    recapture: u8,
    scalar: Option<policy::Extensions>,
}

impl Extensions {
    pub(super) fn new(
        position: &Position,
        candidates: &[Move],
        previous: &Position,
        movement: Option<Move>,
        previous_extension: u8,
        checked: bool,
        coherent: bool,
    ) -> Self {
        // Tags 2 through 5, exactly the nonpawn nonkings. With 2..=15
        // such pieces, even the possible carry from 16 pawns leaves each
        // base-16 digit below 16. In the carry case at most 14 nonpawns
        // fit alongside the pawns. Thus the scalar sparse class (one
        // nonzero digit equal to one) cannot hold. With no nonpawns no
        // sparse victim exists. Keep the scalar policy on all other boards.
        let [a, b, c, black] = *position.attack_planes();
        let pieces = (b ^ c).count_ones();
        if !coherent || pieces == 1 || pieces >= 16 {
            return Self {
                exceptions: !0,
                usual: 0,
                recapture: 64,
                scalar: Some(policy::Extensions::new(
                    position, candidates, previous, movement, previous_extension, checked,
                )),
            };
        }

        let mut plan = Self { exceptions: 0, usual: 0, recapture: 64, scalar: None };
        if previous_extension >= 2 {
            return plan;
        }
        let sole = candidates.len() == 1;
        if sole || checked {
            plan.usual = 1 + u8::from(sole && checked && previous_extension == 0);
            return plan;
        }
        if let Some(last) = movement {
            let to = last.to();
            if !previous.board[to.0 as usize].is_empty()
                && candidates.iter().filter(|m| m.to() == to).count() == 1
            {
                plan.exceptions = 1 << to.0;
                plan.recapture = to.0;
            }
        }
        let white = position.side == Color::White;
        let own = if white { !black } else { black };
        let from_rank = if white { 0xff << 40 } else { 0xff << 16 };
        if a & !(b | c) & own & from_rank != 0 {
            // Pull the promotion rank back one step. Either an empty
            // forward square or a diagonal enemy suffices, except that
            // either diagonal enemy king vetoes both conditions.
            const A: u64 = 0x0101_0101_0101_0101;
            const H: u64 = A << 7;
            let back = |v: u64| if white { v >> 8 } else { v << 8 };
            let adjacent = |v: u64| ((v & !A) >> 1) | ((v & !H) << 1);
            let occupied = a | b | c;
            let enemy = occupied & !own;
            let possible = back(!occupied) | adjacent(back(enemy));
            let forbidden = adjacent(back(b & c & enemy));
            let to_rank = if white { 0xff << 48 } else { 0xff << 8 };
            plan.exceptions |= to_rank & possible & !forbidden;
        }
        plan
    }

    #[inline(always)]
    pub(super) fn for_move(&self, position: &Position, movement: Move) -> u8 {
        let to = movement.to().0;
        if self.exceptions & (1 << to) == 0 {
            return self.usual;
        }
        if let Some(scalar) = &self.scalar {
            return scalar.for_move(position, movement);
        }
        u8::from(self.recapture == to
            || position.board[movement.from().0 as usize].kind() == PieceKind::Pawn)
    }
}

#[test]
fn planned_extensions_match_inventory_policy_and_permuted_suffixes() {
    use crate::movegen::{generate_legal, MoveList};
    let mut list = MoveList::new();
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "4k3/nnnnnnnn/8/8/8/8/NNNNNNNN/4K3 w - - 0 1",
        "4k3/nnnnnnnn/8/8/8/8/1NNNNNNN/4K3 w - - 0 1",
        "4k3/pppppppp/8/8/8/8/PPPPPPPP/4K3 w - - 0 1",
        "7k/8/8/1p3q2/2P1P3/8/8/K7 w - - 0 1",
        "4k3/8/8/4p3/5Q2/8/8/7K b - - 0 1",
        "r3k2r/pp5p/1q2P3/3pP3/8/8/PPP3P1/R3K2R w KQkq d6 0 1",
        "r1r2k1n/1p1p3p/P1P1P1P1/8/8/8/8/K2R4 w - - 0 1",
        "k2r4/8/8/8/8/p1p1p1p1/1P1P3P/R1R2K1N b - - 0 1",
        "k7/8/7P/8/8/8/8/K7 w - - 0 1",
        "r3k3/1P6/8/8/8/8/8/4K2R w - - 0 1",
        "7k/8/8/2r1r3/4Q3/3N4/8/K7 w - - 0 1",
    ] {
        let p = Position::from_fen(fen).unwrap();
        p.validate().unwrap();
        generate_legal(&p, &mut list);
        assert!(!list.as_slice().is_empty());
        for start in [0, 1, list.len - 1] {
            let mut moves = list.as_slice()[start..].to_vec();
            for checked in [true, false] {
                for allowance in [0, 1, 2, 7] {
                    for i in 0..=moves.len() {
                        let prior = moves.get(i).copied();
                        let ext = Extensions::new(
                            &p, &moves, &p, prior, allowance, checked, true,
                        );
                        moves.reverse();
                        let reference = policy::Extensions::new(
                            &p, &moves, &p, prior, allowance, checked,
                        );
                        for &m in &moves {
                            assert_eq!(ext.for_move(&p, m), reference.for_move(&p, m),
                                "{fen} {m} previous={prior:?} checked={checked} allowance={allowance}");
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn knight_capture_crosses_the_packed_material_boundary() {
    use crate::movegen::{generate_legal, MoveList};
    for (fen, expected) in [
        ("4k3/nnnnnnn1/8/8/3n4/8/NNNNNNNN/4K3 w - - 0 1", 2),
        ("4k3/nnnnnn2/8/8/3n4/8/NNNNNNNN/4K3 w - - 0 1", 0),
    ] {
        let p = Position::from_fen(fen).unwrap();
        p.validate().unwrap();
        let mut list = MoveList::new();
        generate_legal(&p, &mut list);
        let moves = list.as_slice();
        let mv = *moves.iter().find(|m| m.to_string() == "c2d4").unwrap();
        let actual = Extensions::new(&p, moves, &p, None, 2, false, true);
        let reference = policy::Extensions::new(&p, moves, &p, None, 2, false);
        assert_eq!(reference.for_move(&p, mv), expected, "{fen}");
        assert_eq!(actual.for_move(&p, mv), expected, "{fen}");
    }
}
