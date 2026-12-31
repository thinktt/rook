//! Immutable during one owned search. The scalar orderer retains the
//! public supplied-context API, including arbitrary caller-owned history.
use super::*;

// The victim contribution is always an exact multiple of 2^16, even
// when a negative square adjustment or a large value wraps the key.
pub(crate) struct QPrices {
    victim: [[u16; 64]; 16],
    attacker: [u32; 16],
    moving: [i32; 16],
    squares: [[i32; 64]; 16],
}

impl QPrices {
    pub(crate) fn new() -> Self {
        Self {
            victim: [[0; 64]; 16],
            attacker: [0; 16],
            moving: [0; 16],
            squares: [[0; 64]; 16],
        }
    }

    pub(crate) fn bind(&mut self, context: &RootContext) {
        for color in [Color::White, Color::Black] {
            let c = color.index();
            for kind in PieceKind::ALL {
                let tag = crate::types::Piece::new(color, kind).0 as usize;
                if kind == PieceKind::King {
                    self.attacker[tag] = 1500;
                    self.moving[tag] = 50;
                    continue;
                }
                let k = kind.index();
                let value = context.values[c][k];
                self.moving[tag] = value;
                self.attacker[tag] = (value + if value < 200 { 300 } else { 0 }) as u32;
                let sign = if color == Color::White { 1 } else { -1 };
                for (sq, (slot, &adjustment)) in self.victim[tag].iter_mut()
                    .zip(&context.squares[c][k]).enumerate()
                {
                    self.squares[tag][sq] = sign * i32::from(adjustment);
                    let total = value + adjustment as i32;
                    let band = if total > 150 { 0xe000u16 } else { 0xd000u16 };
                    *slot = band.wrapping_add(total as u16);
                }
            }
        }
    }

    /// Signed contribution to nonking square balance. Empty squares and
    /// kings retain their zero rows across all root bindings.
    #[inline]
    pub(crate) fn square_value(&self, tag: u8, sq: Square) -> i32 {
        self.squares[(tag & 15) as usize][sq.0 as usize]
    }

    #[inline]
    pub(crate) fn moving_value(&self, position: &Position, movement: Move) -> i32 {
        self.moving[(position.board[movement.from().0 as usize].0 & 15) as usize]
    }

    #[inline]
    fn priority(&self, position: &Position, history: &[[u32; 64]; 6], movement: Move) -> u32 {
        if movement.kind() == MoveKind::EnPassant {
            return 0xe000_0800;
        }
        let attacker = position.board[movement.from().0 as usize];
        let to = movement.to().0 as usize;
        let victim = position.board[to];
        if !victim.is_empty() {
            // Promotions that capture still use the pawn as attacker.
            let high = self.victim[(victim.0 & 15) as usize][to];
            return ((high as u32) << 16).wrapping_sub(self.attacker[(attacker.0 & 15) as usize]);
        }
        if let MoveKind::Promotion(kind) = movement.kind() {
            // Knight, bishop, rook and queen indices are 1 through 4.
            return 0xe000_0000 + 256 * kind.index() as u32;
        }
        history[attacker.kind().index()][to]
    }

    #[inline]
    pub(crate) fn order(
        &self,
        position: &Position,
        history: &[[[u32; 64]; 6]; 2],
        list: &mut MoveList,
        scratch: &mut OrderingScratch,
    ) {
        if list.len < 2 {
            return;
        }
        let history = &history[position.side.index()];
        if list.len > 6 {
            order_by(list, scratch, |mv| self.priority(position, history, mv));
            return;
        }
        if list.len <= 4 {
            // The gap-six pass is empty. Include the ordinal above all 16
            // move bits so equal preferred keys reverse and keys 0/1 form
            // one stable tail. No two ranks tie, even for repeated moves.
            let ranked = |i: usize| {
                let mv = list.moves[i];
                let key = self.priority(position, history, mv);
                let rank = if key > 1 {
                    (u64::from(key) << 2) | i as u64
                } else {
                    (3 - i) as u64
                };
                (rank << 16) | u64::from(mv.0)
            };
            let pair = |x: u64, y: u64| (x.max(y), x.min(y));
            let unpack = |word: u64| Move(word as u16);
            let (a, b) = pair(ranked(0), ranked(1));
            if list.len == 2 {
                list.moves[..2].copy_from_slice(&[a, b].map(unpack));
                return;
            }
            let c = ranked(2);
            if list.len == 3 {
                let (a, c) = pair(a, c);
                let (b, c) = pair(b, c);
                list.moves[..3].copy_from_slice(&[a, b, c].map(unpack));
                return;
            }
            let (c, d) = pair(c, ranked(3));
            let (a, c) = pair(a, c);
            let (b, d) = pair(b, d);
            let (b, c) = pair(b, c);
            list.moves[..4].copy_from_slice(&[a, b, c, d].map(unpack));
            return;
        }
        // Gap six makes no moves here. Inserting preferred items before
        // equal keys recreates the reversal followed by the stable gap-one
        // pass. Keys 0 and 1 remain in their original relative order.
        let keys = &mut scratch.priorities;
        for i in 0..list.len {
            let mv = list.moves[i];
            let key = self.priority(position, history, mv);
            let mut j = i;
            if key > 1 {
                while j > 0 && keys[j - 1] <= key {
                    list.moves[j] = list.moves[j - 1];
                    keys[j] = keys[j - 1];
                    j -= 1;
                }
                list.moves[j] = mv;
            }
            keys[j] = key;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::Piece;

    fn position() -> Position {
        Position::from_fen("4k3/8/8/8/8/8/8/R3K3 w - - 0 1").unwrap()
    }

    #[test]
    fn prices_match_public_values_and_wrapping_priorities() {
        let mut p = position();
        let mut context = RootContext::neutral(&p);
        let mut prices = QPrices::new();
        let history = [[[0xfeed_beef; 64]; 6]; 2];
        let mut compared = 0;
        for values in [
            [[0, 149, 150, 151, 9000], [199, 200, 201, 8192, 100]],
            [[200, 199, 8191, 8192, 151], [0, 1, 149, 150, 9000]],
        ] {
            context.values = values;
            for row in context.squares.iter_mut().flatten() {
                for (i, item) in row.iter_mut().enumerate() {
                    *item = [i16::MIN, -1, 0, 1, i16::MAX][i % 5];
                }
            }
            prices.bind(&context);
            for side in [Color::White, Color::Black] {
                p.side = side;
                for kind in PieceKind::ALL {
                    for t in 0..64 {
                        let from = Square(t ^ 1);
                        let to = Square(t);
                        p.board[from.0 as usize] = Piece::new(side, kind);
                        for victim in [
                            Piece::EMPTY,
                            Piece::new(side.opponent(), PieceKind::Pawn),
                            Piece::new(side.opponent(), PieceKind::Knight),
                            Piece::new(side.opponent(), PieceKind::Bishop),
                            Piece::new(side.opponent(), PieceKind::Rook),
                            Piece::new(side.opponent(), PieceKind::Queen),
                        ] {
                            p.board[t as usize] = victim;
                            for tag in [
                                MoveKind::Ordinary,
                                MoveKind::EnPassant,
                                MoveKind::Castle,
                                MoveKind::Promotion(PieceKind::Knight),
                                MoveKind::Promotion(PieceKind::Bishop),
                                MoveKind::Promotion(PieceKind::Rook),
                                MoveKind::Promotion(PieceKind::Queen),
                            ] {
                                let movement = Move::new(from, to, tag);
                                assert_eq!(
                                    prices.priority(&p, &history[side.index()], movement),
                                    preference(&p, &context, &history, movement)
                                );
                                assert_eq!(
                                    prices.moving_value(&p, movement),
                                    crate::quiescence_policy::moving_value(&context, &p, &movement)
                                );
                                compared += 1;
                            }
                        }
                    }
                }
            }
        }
        assert_eq!(compared, 64512);
    }

    #[test]
    fn small_orders_match_priorities_for_ties_and_low_keys() {
        let mut p = position();
        p.board = [Piece::EMPTY; 64];
        p.board[0] = Piece::new(Color::White, PieceKind::Rook);
        let context = RootContext::neutral(&p);
        let mut prices = QPrices::new();
        prices.bind(&context);
        let mut history = [[[0; 64]; 6]; 2];
        let mut scratch = OrderingScratch::new();
        let mut reference = OrderingScratch::new();
        let keys = [0, 1, 2, 3, u32::MAX];
        let mut list = MoveList::new();
        for len in 0..=7 {
            for mut pattern in 0..keys.len().pow(len) {
                list.clear();
                for t in 1..=len as usize {
                    history[0][PieceKind::Rook.index()][t] = keys[pattern % keys.len()];
                    pattern /= keys.len();
                    list.push(Move::new(Square(0), Square(t as u8), MoveKind::Ordinary));
                }
                let mut expected = list.clone();
                order_with_scratch(&p, &context, &history, &mut expected, &mut reference);
                prices.order(&p, &history, &mut list, &mut scratch);
                assert_eq!(list.as_slice(), expected.as_slice());
            }
        }
    }

    #[test]
    fn short_order_preserves_special_tags_against_scalar() {
        let mut p = position();
        p.board[48] = Piece::new(Color::White, PieceKind::Pawn);
        p.board[57] = Piece::new(Color::Black, PieceKind::Rook);
        let context = RootContext::neutral(&p);
        let mut prices = QPrices::new();
        prices.bind(&context);
        let mut history = [[[0; 64]; 6]; 2];
        history[0][PieceKind::Rook.index()][1] = u32::MAX;
        let cases = [
            Move::new(Square(48), Square(57), MoveKind::Promotion(PieceKind::Knight)),
            Move::new(Square(48), Square(57), MoveKind::Promotion(PieceKind::Queen)),
            Move::new(Square(48), Square(56), MoveKind::Promotion(PieceKind::Queen)),
            Move::new(Square(48), Square(56), MoveKind::EnPassant),
            Move::new(Square(0), Square(1), MoveKind::Ordinary),
            Move::new(Square(0), Square(2), MoveKind::Ordinary),
        ];
        let mut scratch = OrderingScratch::new();
        let mut reference = OrderingScratch::new();
        let mut list = MoveList::new();
        for len in 2..=4 {
            for mut code in 0..cases.len().pow(len) {
                list.clear();
                for _ in 0..len {
                    list.push(cases[code % cases.len()]);
                    code /= cases.len();
                }
                let mut expected = list.clone();
                order_with_scratch(&p, &context, &history, &mut expected, &mut reference);
                prices.order(&p, &history, &mut list, &mut scratch);
                assert_eq!(list.as_slice(), expected.as_slice());
            }
        }
    }

    #[test]
    fn transition_values_cover_zero_rows_and_signed_root_extrema() {
        let mut prices = QPrices::new();
        let mut root = RootContext::neutral(&position());
        for adjustment in [i16::MIN, i16::MAX, 0, -1] {
            root.squares = [[[adjustment; 64]; 5]; 2];
            prices.bind(&root);
            for sq in 0..64 {
                assert_eq!(prices.square_value(Piece::EMPTY.0, Square(sq)), 0);
                for side in [Color::White, Color::Black] {
                    for kind in PieceKind::ALL {
                        let piece = Piece::new(side, kind);
                        let expected = match (kind, side) {
                            (PieceKind::King, _) => 0,
                            (_, Color::Black) => -i32::from(adjustment),
                            (_, Color::White) => i32::from(adjustment),
                        };
                        assert_eq!(prices.square_value(piece.0, Square(sq)), expected);
                    }
                }
            }
        }
    }

    #[test]
    fn prices_follow_each_owned_root_and_public_apis_disable_reuse() {
        let mut p = position();
        let mut search = crate::engine::Search::<true>::new(&p);
        for side in [Color::White, Color::Black, Color::White] {
            p.side = side;
            search.evaluator.parameters.own[3] = 1000;
            search.evaluator.parameters.opponent[3] = 0;
            search.bind_geometry_permission(&p);
            assert!(search.geometry_permission());
            search.prepare_root_with_influence(p);
            let tag = Piece::new(Color::White, PieceKind::Rook).0 as usize;
            let expected = search.evaluator.root.values[0][PieceKind::Rook.index()];
            assert_eq!(search.q_prices.moving[tag], expected);
            assert_eq!(expected == 0, side == Color::Black);
            search.prepare_root(p);
            assert!(!search.geometry_permission());
            search.evaluator.root.values[0][PieceKind::Rook.index()] = 777;
            let movement = Move::new(Square(0), Square(8), MoveKind::Ordinary);
            assert_eq!(
                crate::quiescence_policy::moving_value(&search.evaluator.root, &p, &movement),
                777
            );
        }
    }
}
