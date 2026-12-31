//! Root-fixed material/square context consumed by composed evaluation.

use crate::eval_basis::SQUARE_BASIS;
use crate::position::{Phase, Position};
use crate::types::{Color, PieceKind, Square};

const MATERIAL_BASE: [[i32; 5]; 3] = [
    [66, 295, 310, 470, 880],
    [80, 295, 310, 485, 900],
    [100, 300, 300, 500, 890],
];

pub fn draw_preference(phase: Phase, cfd: i32) -> i32 {
    (((4 * phase.opening as i64 + 2 * phase.middlegame as i64 + phase.endgame as i64) * cfd as i64
        + 512)
        .div_euclid(1024)) as i32
}

/// Deterministic variation width from the public opponent-selectivity setting.
/// The qualified setting domain is 0..=100; no random sequence is consumed.
#[inline]
pub fn variation_range(opponent_selectivity: i32) -> u32 {
    let d = 100 - opponent_selectivity;
    (d * d * d / 200 + 3 * d) as u32
}

/// Mathematical floor division, including negative values.
#[inline]
pub fn floor_div(value: i64, divisor: i64) -> i64 {
    debug_assert!(divisor > 0);
    value.div_euclid(divisor)
}

/// Root-phase material values. Percentages are bound to White/Black ownership.
/// Phase components must be in 0..256 and sum to 256.
pub fn material_values(phase: Phase, percentages: [[u16; 5]; 2]) -> [[i32; 5]; 2] {
    assert!(
        percentages.iter().flatten().all(|&value| value <= 1000),
        "material percentages must be in 0..1000"
    );
    let mut values = [[0; 5]; 2];
    for kind in 0..5 {
        let base = blend(
            phase,
            [
                MATERIAL_BASE[0][kind],
                MATERIAL_BASE[1][kind],
                MATERIAL_BASE[2][kind],
            ],
        );
        for color in [Color::White, Color::Black] {
            let c = color.index();
            let weight = (1024 * percentages[c][kind] as i32 + 50) / 100;
            values[c][kind] = (weight * base + 512) / 1024;
        }
    }
    values
}

/// One oriented square adjustment, including king and empty/promotion-rank queries.
/// Phase components must be in 0..256 and sum to 256; square must be in 0..=63.
pub fn square_adjustment(phase: Phase, color: Color, kind: PieceKind, square: Square) -> i32 {
    let oriented = if color == Color::White {
        square.0 as usize
    } else {
        (square.0 ^ 56) as usize
    };
    blend(
        phase,
        [
            SQUARE_BASIS[0][kind.index()][oriented] as i32,
            SQUARE_BASIS[1][kind.index()][oriented] as i32,
            SQUARE_BASIS[2][kind.index()][oriented] as i32,
        ],
    )
}

#[derive(Clone)]
pub struct RootContext {
    pub side: Color,
    pub phase: Phase,
    pub counts: [[u8; 6]; 2],
    pub values: [[i32; 5]; 2],
    pub squares: [[[i16; 64]; 5]; 2],
    pub average_depth: i32,
}

impl RootContext {
    /// Percentages are already bound to White/Black ownership, not moving side.
    pub fn new(root: &Position, percentages: [[u16; 5]; 2], average_depth: i32) -> Self {
        let phase = root.phase();
        let values = material_values(phase, percentages);
        assert!(
            (-100..=100).contains(&average_depth),
            "average depth must be in -100..100"
        );
        let mut squares = [[[0; 64]; 5]; 2];
        for kind in &PieceKind::ALL[..5] {
            for color in [Color::White, Color::Black] {
                for square in 0..64 {
                    squares[color.index()][kind.index()][square] =
                        square_adjustment(phase, color, *kind, Square(square as u8)) as i16;
                }
            }
        }
        Self {
            side: root.side,
            phase,
            counts: root.counts,
            values,
            squares,
            average_depth,
        }
    }

    pub fn neutral(root: &Position) -> Self {
        Self::new(root, [[100; 5]; 2], 0)
    }

    pub fn material(&self, position: &Position) -> i32 {
        self.material_totals(&position.counts).score(self)
    }

    #[inline]
    fn material_totals(&self, counts: &[[u8; 6]; 2]) -> MaterialTotals {
        let mut pawns = [0; 2];
        let mut heavy = [0; 2];
        let mut heavy_count = 0;
        for c in 0..2 {
            pawns[c] = counts[c][0] as i32 * self.values[c][0];
            for kind in 1..5 {
                let count = counts[c][kind] as i32;
                heavy[c] += count * self.values[c][kind];
                heavy_count += count;
            }
        }
        let root_count: i32 = self
            .counts
            .iter()
            .flat_map(|counts| &counts[..5])
            .map(|&n| n as i32)
            .sum();
        let removed =
            root_count - heavy_count - counts[0][0] as i32 - counts[1][0] as i32;
        MaterialTotals {
            pawns,
            heavy,
            heavy_count,
            removed,
        }
    }

    /// White-relative change from removing only the victim. No move is made.
    pub(crate) fn capture_delta(&self, parent: &Position, color: Color, kind: PieceKind) -> i32 {
        let mut totals = self.material_totals(&parent.counts);
        let before = totals.score(self);
        let c = color.index();
        let k = kind.index();
        // Preserve the u8 decrement even for a synthetic inconsistent mailbox.
        let old = parent.counts[c][k];
        let removed = old as i32 - (old - 1) as i32;
        if kind == PieceKind::King {
            return 0;
        }
        let value = removed * self.values[c][k];
        if kind == PieceKind::Pawn {
            totals.pawns[c] -= value;
        } else {
            totals.heavy[c] -= value;
            totals.heavy_count -= removed;
        }
        totals.removed += removed;
        totals.score(self) - before
    }

    pub fn square_balance(&self, position: &Position) -> i32 {
        self.square_balance_from(position, self.nonking_square_balance(position))
    }

    /// Root-valued non-king sum, maintained incrementally by searched children.
    pub fn nonking_square_balance(&self, position: &Position) -> i32 {
        let mut result = 0;
        for color in [Color::White, Color::Black] {
            let sign = if color == Color::White { 1 } else { -1 };
            for kind in &PieceKind::ALL[..5] {
                for square in position.piece_squares(color, *kind) {
                    result +=
                        sign * self.squares[color.index()][kind.index()][square.0 as usize] as i32;
                }
            }
        }
        result
    }

    /// Current-phase kings round once; a pawn-only position doubles both terms.
    pub fn square_balance_from(&self, position: &Position, nonking_sum: i32) -> i32 {
        self.square_balance_from_phase(position, nonking_sum, position.phase())
    }

    /// Explicit current-phase variant; nonking_sum still belongs to this root.
    /// Phase components must be in 0..256 and sum to 256.
    pub fn square_balance_from_phase(
        &self,
        position: &Position,
        nonking_sum: i32,
        phase: Phase,
    ) -> i32 {
        let mut king_differences = [0i32; 3];
        for color in [Color::White, Color::Black] {
            let sign = if color == Color::White { 1 } else { -1 };
            let square = position.piece_squares(color, PieceKind::King)[0].0 as usize;
            let oriented = if color == Color::White {
                square
            } else {
                square ^ 56
            };
            for phase in 0..3 {
                king_differences[phase] += sign * SQUARE_BASIS[phase][5][oriented] as i32;
            }
        }
        let mut result = nonking_sum + blend(phase, king_differences);
        if position
            .counts
            .iter()
            .all(|counts| counts[1..5].iter().all(|&n| n == 0))
        {
            result *= 2;
        }
        result
    }

    // For owned placements the king tags and both color masks are
    // maintained by each child. All search phases sum to 256. Deliver
    // one rounded difference, as with the public component calculation.
    #[inline]
    pub(crate) fn search_square_balance(
        &self, position: &Position, nonking_sum: i32, phase: Phase, coherent: bool,
    ) -> i32 {
        if !coherent {
            return self.square_balance_from_phase(position, nonking_sum, phase);
        }
        debug_assert_eq!(phase.opening + phase.middlegame + phase.endgame, 256);
        let [_, b, c, black] = *position.attack_planes();
        let kings = b & c;
        let w = ((kings & !black).trailing_zeros() & 63) as usize;
        let k = ((kings & black).trailing_zeros() & 63) as usize;

        static ROWS: [[i8; 4]; 64] = {
            let mut table = [[0; 4]; 64];
            let mut i = 0;
            while i < 64 {
                let m = SQUARE_BASIS[1][5][i];
                let o = SQUARE_BASIS[0][5][i] - m;
                let e = SQUARE_BASIS[2][5][i] - m;
                assert!(o >= -128 && o <= 127 && e >= -128 && e <= 127 && m >= -128 && m <= 127);
                table[i] = [o as i8, e as i8, m as i8, 0];
                i += 1;
            }
            table
        };
        let [wo, we, wm, _] = ROWS[w];
        let [bo, be, bm, _] = ROWS[k ^ 56];
        let adjustment = ((i32::from(wo) - i32::from(bo)) * i32::from(phase.opening)
            + (i32::from(we) - i32::from(be)) * i32::from(phase.endgame) + 128) >> 8;
        let sum = nonking_sum + (i32::from(wm) - i32::from(bm)) + adjustment;
        // Tags 2..5 have exactly one of b,c set. Only kings (6)
        // have both. Pawns and empty squares have neither.
        sum << u32::from(b == c)
    }

    /// Partial score, oriented to moving side. No complete-score parity claim.
    pub fn development_score(&self, position: &Position) -> i32 {
        let white = self.material(position) + self.square_balance(position);
        if position.side == Color::White {
            white
        } else {
            -white
        }
    }
}

/// Local unrounded inputs. Never retained across calls or stored on a node.
#[derive(Clone, Copy)]
struct MaterialTotals {
    pawns: [i32; 2],
    heavy: [i32; 2],
    heavy_count: i32,
    removed: i32,
}

impl MaterialTotals {
    #[inline]
    fn score(self, root: &RootContext) -> i32 {
        // Signed shifts floor the power-of-two divisions, including negative depths.
        let d = ((self.removed as i64 * root.average_depth as i64 + 1) >> 1) as i32;
        let mut balance = self.heavy[0] + self.pawns[0]
            - self.heavy[1]
            - self.pawns[1]
            - if root.side == Color::White { d } else { -d };
        if self.heavy_count != 0 && balance.abs() > 50 {
            let (losing, winning) = if balance > 0 {
                (self.heavy[1], self.pawns[0])
            } else {
                (self.heavy[0], self.pawns[1])
            };
            let losing_heavy = ((2400 - losing) >> 4).max(0) as i64;
            let winning_pawns = ((3 * winning) >> 4).min(100) as i64;
            // The last division truncates, unlike the floor divisions above.
            let extra = (balance.abs() - 50).min(512) as i64 * (losing_heavy + winning_pawns) / 512;
            balance += if balance > 0 {
                extra as i32
            } else {
                -(extra as i32)
            };
        }
        balance.clamp(-7000, 7000)
    }
}

#[inline]
fn blend(phase: Phase, values: [i32; 3]) -> i32 {
    let weighted = phase.opening as i64 * values[0] as i64
        + phase.middlegame as i64 * values[1] as i64
        + phase.endgame as i64 * values[2] as i64;
    ((weighted + 128) >> 8) as i32
}

/// Reuse only the material formula of an owned search. Clearing at root
/// binding keeps the weights, depth, original counts and root side fixed.
/// A slot holds the complete non-king count key and one signed score.
pub(crate) struct MaterialTable {
    slots: [u64; 256],
}

impl MaterialTable {
    // Bit 63 is never part of a valid key. Scores use only the bottom
    // 16 bits because the material formula clamps to [-7000, 7000].
    pub(crate) const EMPTY: Self = Self { slots: [u64::MAX; 256] };

    #[inline]
    fn key(counts: &[[u8; 6]; 2]) -> u64 {
        // An admitted position has one king and at most 15 other pieces
        // per side, including after promotion. Interleave the two colors
        // in each byte. Both overlapping loads stay inside the 12 bytes.
        debug_assert!(counts.iter().flatten().all(|&n| n < 16));
        let bytes = counts.as_flattened();
        let white = u64::from_le_bytes(bytes[..8].try_into().unwrap());
        let black = u64::from_le_bytes(bytes[4..].try_into().unwrap()) >> 16;
        (white | (black << 4)) & 0xff_ffff_ffff
    }

    #[inline]
    fn index(key: u64) -> usize {
        (key.wrapping_mul(0x9e37_79b9_7f4a_7c15) >> 56) as usize
    }

    #[inline]
    pub(crate) fn score(&mut self, root: &RootContext, position: &Position) -> i32 {
        let key = Self::key(&position.counts);
        self.get(root, key)
    }

    #[inline]
    pub(crate) fn capture_delta(
        &mut self, root: &RootContext, parent: &Position, side: Color, kind: PieceKind,
    ) -> i32 {
        debug_assert!(kind != PieceKind::King && parent.counts[side.index()][kind.index()] > 0);
        let before = Self::key(&parent.counts);
        // An ordinary capture removes exactly one member of the victim's
        // nonempty four-bit count. Neither endpoint includes a promotion.
        let after = before - (1 << (8 * kind.index() + 4 * side.index()));
        self.get(root, after) - self.get(root, before)
    }

    #[inline]
    fn get(&mut self, root: &RootContext, key: u64) -> i32 {
        let record = self.slots[Self::index(key)];
        if record >> 16 == key {
            i32::from(record as i16)
        } else {
            self.miss(root, key)
        }
    }

    #[inline(never)]
    fn miss(&mut self, root: &RootContext, key: u64) -> i32 {
        let mut counts = [[0; 6]; 2];
        for k in 0..5 {
            counts[0][k] = (key >> (k * 8)) as u8 & 15;
            counts[1][k] = (key >> (k * 8 + 4)) as u8 & 15;
        }
        let score = root.material_totals(&counts).score(root);
        self.slots[Self::index(key)] = (key << 16) | u64::from(score as u16);
        score
    }
}

#[cfg(test)]
mod table_tests {
    use super::*;

    #[test]
    fn interleaved_counts_and_collision_replacement() {
        let mut pos = Position::from_fen("7k/8/8/8/8/3Q4/7P/K7 w - - 0 1").unwrap();
        let mut state = 0x316e_c53d_6392_129bu64;
        let mut next = || {
            state ^= state << 7;
            state ^= state >> 9;
            state ^= state << 8;
            state as u8
        };
        for depth in [-100, -23, 0, 17, 100] {
            pos.side = pos.side.opponent();
            let root = RootContext::new(&pos, [[0, 101, 200, 1, 1000], [1000, 0, 4, 600, 90]], depth);
            let mut table = MaterialTable::EMPTY;
            for _ in 0..8192 {
                // Including impossible totals exercises each possible nibble
                // and the clipping boundaries. This kernel sees counts only.
                for side in &mut pos.counts {
                    for n in &mut side[..5] {
                        *n = next() & 15;
                    }
                }
                let key = MaterialTable::key(&pos.counts);
                for c in 0..2 {
                    for k in 0..5 {
                        assert_eq!((key >> (k * 8 + c * 4)) & 15, u64::from(pos.counts[c][k]));
                    }
                }
                let expected = root.material(&pos);
                for side in [Color::White, Color::Black] {
                    let kind = PieceKind::ALL[next() as usize % 5];
                    if pos.counts[side.index()][kind.index()] != 0 {
                        assert_eq!(table.capture_delta(&root, &pos, side, kind),
                                   root.capture_delta(&pos, side, kind));
                    }
                }
                assert_eq!(table.score(&root, &pos), expected);
                assert_eq!(table.score(&root, &pos), expected);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn signed_floor_and_phase_blends_keep_negative_half_rounding() {
        assert_eq!(floor_div(-1, 256), -1);
        assert_eq!(floor_div(-256, 256), -1);
        let half = Phase {
            opening: 128,
            middlegame: 128,
            endgame: 0,
        };
        assert_eq!(blend(half, [-1, 0, 0]), 0);
        assert_eq!(blend(half, [-2, -1, 0]), -1);
    }

    #[test]
    fn root_context_remains_fixed_and_symmetry_has_zero_partial_score() {
        let start =
            Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap();
        let context = RootContext::neutral(&start);
        assert_eq!(context.material(&start), 0);
        assert_eq!(context.square_balance(&start), 0);
        assert_eq!(context.development_score(&start), 0);
        assert_eq!(context.values[0], [66, 295, 310, 470, 880]);
        let ending = Position::from_fen("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1").unwrap();
        let separate = RootContext::neutral(&ending);
        assert_ne!(context.values, separate.values);
        assert_eq!(context.values[0][0], 66);
        assert_eq!(separate.values[0][0], 100);
    }
}

#[cfg(test)]
#[test]
fn owned_king_adjustment_preserves_rounding_order_and_pawn_only_scale() {
    let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
    let ctx = RootContext::neutral(&p);
    for white in 0..64u8 {
        for black in 0..64u8 {
            if white == black { continue; }
            for kind in [None, Some(PieceKind::Knight), Some(PieceKind::Queen)] {
                p.board.fill(crate::types::Piece::EMPTY);
                p.squares = [[Square(crate::position::NO_SQUARE); 16]; 2];
                p.counts = [[0; 6]; 2];
                for (side,square) in [(Color::White, white), (Color::Black, black)] {
                    let n = usize::from(kind.is_some() && side == Color::Black);
                    if let Some(piece) = kind.filter(|_| n == 1) {
                        let sq = (0..64u8).find(|&i| i != white && i != black).unwrap();
                        p.squares[side.index()][0] = Square(sq);
                        p.counts[side.index()][piece.index()] = 1;
                        p.board[sq as usize] = crate::types::Piece::new(side, piece);
                    }
                    p.squares[side.index()][n] = Square(square);
                    p.counts[side.index()][PieceKind::King.index()] = 1;
                    p.board[square as usize] = crate::types::Piece::new(side, PieceKind::King);
                }
                p.recompute_derived();
                p.validate().unwrap();
                for (opening, endgame) in [(0,0),(0,256),(256,0),(128,0),(64,32),(37,167),
                    (16 * (white as u16 % 9), 2 * black as u16)] {
                    let phase = Phase { opening, endgame, middlegame: 256 - opening - endgame };
                    let nonking = i32::from(white) * 9 - i32::from(black) * 7;
                    let expected = ctx.square_balance_from_phase(&p, nonking, phase);
                    assert_eq!(ctx.search_square_balance(&p, nonking, phase, true), expected);
                    assert_eq!(ctx.search_square_balance(&p, nonking, phase, false), expected);
                }
            }
        }
    }
}
