//! Effects of toggling a tag on a specific square. Fingerprints and attack
//! planes are XOR deltas, opening credit is additive. All three fingerprint
//! changes are independent of side to move and rule state.
use super::{rights_mask, starting_credit, Piece, Position, Square};
#[cfg(any(test, target_arch = "x86_64"))]
use super::{Color, Move};
use crate::identity::KEYS;

#[derive(Copy, Clone)]
#[repr(C)]
struct Toggle {
    primary: u32,
    secondary: u32,
    pawn: u32,
    credit: u8,
    removed: u8,
}

const fn toggles() -> [[Toggle; 64]; 16] {
    let mut entries = [[Toggle {
        primary: 0,
        secondary: 0,
        pawn: 0,
        credit: 0,
        removed: 0,
    }; 64]; 16];
    let mut tag: usize = 0;
    while tag < 16 {
        let kind = tag & 7;
        let mut i = 0;
        while i < 64 {
            let square = Square(i as u8);
            let entry = &mut entries[tag][i];
            // Even the empty and padding rows have the square's rights mask.
            // The hint path can see all four-bit indices.
            entry.removed = rights_mask(square);
            if kind >= 1 && kind <= 6 {
                let [primary, secondary] = KEYS[(kind - 1) * 2 + (tag >> 3)][i];
                entry.primary = primary;
                entry.secondary = secondary;
                entry.pawn = if kind == 1 { primary } else { 0 };
                entry.credit = starting_credit(square, Piece(tag as u8));
            }
            i += 1;
        }
        tag += 1;
    }
    entries
}
#[repr(align(64))]
struct Rows([[Toggle; 64]; 16]);
static TOGGLES: Rows = Rows(toggles());

#[inline]
fn toggle(piece: Piece, square: Square) -> Toggle {
    TOGGLES.0[(piece.0 & 15) as usize][square.0 as usize]
}

impl Position {
    /// A cache hint for a possible ordinary move. Share the placement rows
    /// with the eventual child. The caller still probes the realized board.
    #[cfg(any(test, target_arch = "x86_64"))]
    #[inline]
    pub(crate) fn prefetch_key(&self, movement: Move) -> u32 {
        let from = movement.from();
        let to = movement.to();
        let mover = self.board[from.0 as usize];
        let a = toggle(mover, from);
        let b = toggle(self.board[to.0 as usize], to);
        let c = toggle(mover, to);
        let rights = self.rights & !(a.removed | c.removed);
        let flags = rights as u32 | if self.side == Color::Black { 16 } else { 0 };
        self.primary ^ (flags << 16) ^ a.primary ^ b.primary ^ c.primary
    }

    /// Return the square-dependent castling rights to remove, preserving
    /// ownership of all rule-state updates in apply_impl.
    #[inline]
    pub(super) fn relocate(&mut self, from: Square, to: Square, old: Piece, new: Piece) -> u8 {
        let victim = self.board[to.0 as usize];
        let a = toggle(old, from);
        let b = toggle(victim, to);
        let c = toggle(new, to);
        self.primary ^= a.primary ^ b.primary ^ c.primary;
        self.secondary ^= a.secondary ^ b.secondary ^ c.secondary;
        self.pawn ^= a.pawn ^ b.pawn ^ c.pawn;
        self.starting_units = self.starting_units - a.credit - b.credit + c.credit;
        self.attack_bits.replace(from, old, Piece::EMPTY);
        self.attack_bits.replace(to, victim, new);
        self.board[from.0 as usize] = Piece::EMPTY;
        self.board[to.0 as usize] = new;
        a.removed | c.removed
    }
}

#[test]
fn all_relocations_match_two_scalar_updates() {
    let base = Position::from_fen("4k3/8/8/8/8/8/8/4K3 w - - 0 1").unwrap();
    for tag in [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14] {
        for target in [0, 1, 2, 3, 4, 5, 9, 10, 11, 12, 13] {
            for i in 0..64 {
                for j in 0..64 {
                    if i == j {
                        continue;
                    }
                    let (from, to) = (Square(i), Square(j));
                    let mut p = base;
                    p.set_square(from, Piece(tag));
                    p.set_square(to, Piece(target));
                    let mut reference = p;
                    let new = if tag & 7 == 1 && j / 8 % 7 == 0 {
                        Piece((tag & 8) | 5)
                    } else {
                        Piece(tag)
                    };
                    reference.set_square(from, Piece::EMPTY);
                    reference.set_square(to, new);
                    let removed = p.relocate(from, to, Piece(tag), new);
                    assert_eq!(removed, rights_mask(from) | rights_mask(to));
                    assert_eq!(p, reference);
                }
            }
        }
    }
}

#[test]
fn coherent_children_match_scalar_transitions() {
    use crate::evaluation::RootContext;
    use crate::evaluator::Node;
    use crate::movegen::{generate_legal, MoveList};
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "r3k2r/1P6/8/3pP3/8/8/6p1/R3K2R w KQkq d6 0 1",
        "r3k2r/1P6/8/8/3Pp3/8/6p1/R3K2R b KQkq d3 0 1",
    ] {
        let start = Position::from_fen(fen).unwrap();
        let root = RootContext::neutral(&start);
        let mut prices = crate::tactical::QPrices::new();
        prices.bind(&root);
        let mut node = Node::root(start, &root);
        let mut state = 9876543u32;
        let mut list = MoveList::new();
        for i in 0..400 {
            generate_legal(&node.position, &mut list);
            for &mv in list.as_slice() {
                let fast = node.search_transition(&root, mv, true, &prices);
                let scalar = node.child(&root, mv);
                assert_eq!(fast.position, scalar.position);
                assert_eq!(fast.retained, scalar.retained);
                fast.position.validate().unwrap();
                for color in [super::Color::White, super::Color::Black] {
                    assert_eq!(fast.position.king_known(color),
                        fast.position.piece_squares(color, super::PieceKind::King)[0]);
                    assert_eq!(fast.position.plane_king(color), fast.position.king_known(color));
                }
            }
            if list.len == 0 || i % 80 == 79 {
                node = Node::root(start, &root);
            } else {
                state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                node = node.child_for_search(&root, list.moves[state as usize % list.len], true);
            }
        }
    }
}

#[test]
fn unchecked_public_transition_still_checks_the_typed_list() {
    let mut p = Position::from_fen("7k/8/8/8/8/2n5/1P6/K7 w - - 54 1").unwrap();
    p.squares[1].swap(0, 1);
    assert!(p.validate().is_err());
    let mv = super::Move::new(Square(9), Square(18), super::MoveKind::Ordinary);
    assert!(std::panic::catch_unwind(|| p.played_unchecked(mv)).is_err());
}

#[test]
fn shared_prefetch_reproduces_existing_hint_including_padding_tags() {
    fn primary(piece: Piece, square: Square) -> u32 {
        let tag = piece.0 & 15;
        if matches!(tag & 7, 1..=6) {
            crate::identity::piece_keys(Piece(tag), square)[0]
        } else {
            0
        }
    }
    let mut p = Position::from_fen("4k3/8/8/8/8/8/8/4K3 w - - 0 1").unwrap();
    for source in 0..=255 {
        for target in 0..16 {
            for i in 0..64 {
                let (from, to) = (Square(i), Square((i + 17) % 64));
                let (mover, victim) = (Piece(source), Piece(target));
                p.board[from.0 as usize] = mover;
                p.board[to.0 as usize] = victim;
                p.side = if source & 8 == 0 { Color::White } else { Color::Black };
                p.rights = 15;
                let rights = p.rights & !(rights_mask(from) | rights_mask(to));
                let flags = rights as u32 | if p.side == Color::Black { 16 } else { 0 };
                let expected = p.primary ^ (flags << 16)
                    ^ primary(mover, from) ^ primary(victim, to) ^ primary(mover, to);
                let movement = Move::new(from, to, super::MoveKind::Ordinary);
                assert_eq!(p.prefetch_key(movement), expected);
            }
        }
    }
}

#[test]
fn signed_transition_rows_follow_each_binding_and_public_override() {
    use crate::evaluation::RootContext;
    use crate::evaluator::Node;
    use crate::movegen::{generate_legal, MoveList};
    let mut prices = crate::tactical::QPrices::new();
    let mut state = 0xe11a812bu32;
    let mut moves = MoveList::new();
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "r3k2r/1P6/8/3pP3/8/8/6p1/R3K2R w KQkq d6 0 1",
        "r3k2r/1P6/8/8/3Pp3/8/6p1/R3K2R b KQkq d3 0 1",
    ] {
        let p = Position::from_fen(fen).unwrap();
        generate_legal(&p, &mut moves);
        let mut root = RootContext::neutral(&p);
        for _ in 0..12 {
            for value in root.squares.iter_mut().flatten().flatten() {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                *value = state as i16;
            }
            prices.bind(&root);
            let node = Node::root(p, &root);
            for &mv in moves.as_slice() {
                assert_eq!(node.search_transition(&root, mv, true, &prices), node.child(&root, mv));
            }
            // Public context edits after a prior owned root must be visible.
            root.squares[0][0][8..16].fill(i16::MIN);
            root.squares[1][3][56..64].fill(i16::MAX);
            for &mv in moves.as_slice() {
                assert_eq!(node.search_transition(&root, mv, false, &prices), node.child(&root, mv));
            }
        }
    }
}
