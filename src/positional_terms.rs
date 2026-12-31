//! Central influence and literal bishop/opening patterns, with no relation charge.
use crate::influence::Influence;
use crate::position::{Phase, Position};
use crate::types::{Color, Piece, PieceKind, Square};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Central {
    pub colors: [i32; 2],
    pub weighted: i32,
}

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
mod central_simd;

#[cfg(any(test, not(all(target_arch = "wasm32", target_feature = "simd128"))))]
#[inline]
fn packed_central(map: &Influence) -> [u32; 2] {
    const SQUARES: [[i32; 4]; 6] = [
        [8, 12, 12, 8],
        [12, 16, 16, 12],
        [20, 34, 34, 20],
        [20, 34, 34, 20],
        [12, 16, 16, 12],
        [8, 12, 12, 8],
    ];
    // Index by signed profile difference, biased by 255. A magnitude
    // contributes to just one unsigned halfword. All square weights are
    // even and sum to 408, so halving them gives at most 45,900 units
    // per color. No product or partial sum carries between colors.
    static SIGNED: [u32; 511] = {
        let mut table = [0; 511];
        let mut i: usize = 0;
        while i < table.len() {
            let magnitude = match i.abs_diff(255) {
                0 => 0,
                1 => 90,
                2 => 115,
                3 => 130,
                4 => 141,
                5 => 148,
                6 => 154,
                7..=15 => 160,
                16 => 179,
                17 => 183,
                18 => 185,
                19 => 186,
                20 => 192,
                21 => 195,
                22 => 197,
                23 => 199,
                24..=63 => 203,
                _ => 225,
            };
            table[i] = if i < 255 { magnitude << 16 } else { magnitude };
            i += 1;
        }
        table
    };
    let mut sums = 0u32;
    for rank in 1..=6 {
        for file in 2..=5 {
            let square = Square(rank * 8 + file);
            let a = map.code(Color::White, square) as usize;
            let b = map.code(Color::Black, square) as usize;
            let weight = SQUARES[rank as usize - 1][file as usize - 2] as u32 / 2;
            sums += SIGNED[a + 255 - b] * weight;
        }
    }
    [sums & 0xffff, sums >> 16]
}

pub fn central(map: &Influence, phase: Phase, weights: [i32; 2]) -> Central {
    let factor = phase.opening as i64 + 2 * phase.middlegame as i64;
    if factor <= 16 {
        return Central::default();
    }
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    let sums = central_simd::sums(map);
    #[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
    let sums = packed_central(map);
    let colors = sums.map(|sum| (sum >> 9) as i32);
    let first = (colors[0] as i64 * weights[0] as i64 - colors[1] as i64 * weights[1] as i64 + 512)
        .div_euclid(1024);
    Central {
        colors,
        weighted: (first * factor + 256).div_euclid(512) as i32,
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Patterns {
    pub bishop_coordination: i32,
    pub raw: i32,
    pub opening: i32,
}

const PAWN: [[i32; 8]; 6] = [
    [4, 4, 6, 8, 8, 6, 4, 4],
    [6, 8, 10, 10, 10, 10, 8, 6],
    [6, 8, 10, 14, 14, 10, 8, 6],
    [6, 6, 8, 12, 12, 8, 6, 6],
    [2, 4, 4, 6, 6, 4, 4, 2],
    [0; 8],
];

mod planes;

pub fn patterns(position: &Position) -> Patterns {
    patterns_impl::<false>(position, position.phase().opening as i32)
}

/// Only the weighted opening and bishop terms are consumed during search.
pub(crate) fn search_patterns(position: &Position, phase: Phase) -> Patterns {
    patterns_impl::<true>(position, phase.opening as i32)
}

fn patterns_impl<const SEARCH: bool>(position: &Position, opening: i32) -> Patterns {
    let wb = position.counts[0][2];
    let bb = position.counts[1][2];
    let [a, b, c, black] = *position.attack_planes();
    let pawns = a & !(b | c);
    let central_pawns = if SEARCH {
        (pawns & 0x0000_1818_1818_0000).count_ones() as usize
    } else {
        (2..=5)
            .flat_map(|rank| [Square(rank * 8 + 3), Square(rank * 8 + 4)])
            .filter(|s| {
                let p = position.board[s.0 as usize];
                !p.is_empty() && p.kind() == PieceKind::Pawn
            })
            .count()
    };
    let value = [44, 44, 36, 28, 20, 20, 20, 20, 20][central_pawns];
    let mut bishop_coordination = if wb == bb || (wb <= 1 && bb <= 1) {
        0
    } else if bb >= 2 {
        -value
    } else {
        value
    };
    if SEARCH {
        let white_pawns = pawns & !black;
        let black_pawns = pawns & black;
        let bishops = a & b & !c;
        if wb == 1 {
            bishop_coordination -= planes::bishop::<false>(bishops & !black, white_pawns, black_pawns);
        }
        if bb == 1 {
            bishop_coordination += planes::bishop::<true>(bishops & black, black_pawns, white_pawns);
        }
        let raw = if opening == 0 {
            0
        } else {
            let knights = !a & b & !c;
            planes::opening::<false>(knights & !black, white_pawns, black_pawns)
                - planes::opening::<true>(knights & black, black_pawns, white_pawns)
        };
        return weighted_patterns(bishop_coordination, raw, opening);
    }
    let mut raw = 0;
    for side in [Color::White, Color::Black] {
        let sign = if side == Color::White { 1 } else { -1 };
        if position.counts[side.index()][2] == 1 {
            let bishop = position.piece_squares(side, PieceKind::Bishop)[0];
            let shade = (bishop.file() + bishop.rank()) & 1;
            let mut sum = 0;
            for &square in position.piece_squares(side, PieceKind::Pawn) {
                if (square.file() + square.rank()) & 1 != shade {
                    continue;
                }
                let rank = if side == Color::White {
                    square.rank()
                } else {
                    7 - square.rank()
                };
                let forward = square
                    .offset(0, if side == Color::White { 1 } else { -1 })
                    .unwrap();
                let blocked = position.board[forward.0 as usize]
                    == Piece::new(side.opponent(), PieceKind::Pawn);
                sum += PAWN[rank as usize - 1][square.file() as usize]
                    * if blocked { 2 } else { 1 };
            }
            let rank = if side == Color::White {
                bishop.rank()
            } else {
                7 - bishop.rank()
            };
            let multiplier = match rank {
                0 | 1 => 8,
                2 => 7,
                3 => 6,
                _ => 5,
            };
            bishop_coordination -= sign * ((multiplier * sum - 80).div_euclid(16)).max(0);
        }
        let at = |file: u8, rank: u8| {
            position.board[Square(if side == Color::White {
                rank * 8 + file
            } else {
                (7 - rank) * 8 + file
            })
            .0 as usize]
        };
        let own = |kind, file, rank| at(file, rank) == Piece::new(side, kind);
        let own_pawn = |file, rank| own(PieceKind::Pawn, file, rank);
        let enemy_pawn =
            |file, rank| at(file, rank) == Piece::new(side.opponent(), PieceKind::Pawn);
        let pawn = |file, rank| {
            let p = at(file, rank);
            !p.is_empty() && p.kind() == PieceKind::Pawn
        };
        let mut term = 0;
        if own(PieceKind::Knight, 2, 2) && (own_pawn(3, 3) || pawn(3, 4)) {
            if own_pawn(2, 3) {
                term += 7;
            }
            if own_pawn(2, 1) {
                term -= 12;
            }
        }
        if own(PieceKind::Knight, 5, 2) && own_pawn(5, 3) && (own_pawn(4, 3) || own_pawn(4, 4)) {
            term += 7;
        }
        if own_pawn(2, 4) && own_pawn(3, 3) {
            if (4..=6).any(|r| enemy_pawn(4, r)) {
                term -= 18;
            } else if enemy_pawn(4, 3) {
                term -= 12;
            }
        }
        raw += sign * term;
    }
    weighted_patterns(bishop_coordination, raw, opening)
}

#[inline]
fn weighted_patterns(bishop_coordination: i32, raw: i32, opening: i32) -> Patterns {
    Patterns {
        bishop_coordination,
        raw,
        opening: if opening == 0 {
            0
        } else if opening >= 128 {
            raw
        } else {
            (opening * raw + 64).div_euclid(128)
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::movegen::{generate_legal, MoveList};

    #[test]
    fn zero_opening_keeps_raw_diagnostic_pattern() {
        let p = Position::from_fen("7k/8/8/8/3P4/2N5/2P5/K7 w - - 0 1").unwrap();
        assert_eq!(p.phase().opening, 0);
        let public = patterns(&p);
        assert_eq!(public.raw, -12);
        assert_eq!(public.opening, 0);
        assert_eq!(search_patterns(&p, p.phase()).opening, 0);
    }

    #[test]
    fn packed_sums_and_bishop_geometry_match_scalar() {
        let start =
            Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap();
        let mut p = start;
        let mut state = 88776655u32;
        let mut list = MoveList::new();
        for n in 0..4096 {
            let phase = p.phase();
            let public = patterns(&p);
            let fast = search_patterns(&p, phase);
            assert_eq!(public.opening, fast.opening);
            assert_eq!(public.bishop_coordination, fast.bishop_coordination);
            let mut map = Influence::build(&p);
            for profile in &mut map.profiles {
                for value in profile {
                    state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                    *value = (state >> 24) as u8;
                }
            }
            if n < 511 {
                map.profiles[0].fill(n.min(255) as u8);
                map.profiles[1].fill((510 - n).min(255) as u8);
            }
            let weights = [10240, 733];
            let ph = Phase {
                opening: 0,
                middlegame: 256,
                endgame: 0,
            };
            assert_eq!(central(&map, ph, weights), scalar(&map, ph, weights));
            generate_legal(&p, &mut list);
            if list.len == 0 || n % 160 == 159 {
                p = start;
            } else {
                p.apply_unchecked(list.moves[state as usize % list.len]);
            }
        }
    }
    fn scalar(map: &Influence, phase: Phase, weights: [i32; 2]) -> Central {
        let factor = phase.opening as i64 + 2 * phase.middlegame as i64;
        if factor <= 16 {
            return Central::default();
        }
        const SQUARES: [[i32; 4]; 6] = [
            [8, 12, 12, 8],
            [12, 16, 16, 12],
            [20, 34, 34, 20],
            [20, 34, 34, 20],
            [12, 16, 16, 12],
            [8, 12, 12, 8],
        ];
        let mut sums = [0; 2];
        for rank in 1..=6 {
            for file in 2..=5 {
                let square = Square(rank * 8 + file);
                let a = map.code(Color::White, square) as i32;
                let b = map.code(Color::Black, square) as i32;
                let difference = (a - b).abs();
                let magnitude = match difference {
                    0 => 0,
                    1 => 90,
                    2 => 115,
                    3 => 130,
                    4 => 141,
                    5 => 148,
                    6 => 154,
                    7..=15 => 160,
                    16 => 179,
                    17 => 183,
                    18 => 185,
                    19 => 186,
                    20 => 192,
                    21 => 195,
                    22 => 197,
                    23 => 199,
                    24..=63 => 203,
                    _ => 225,
                };
                let color = usize::from(a < b);
                sums[color] += magnitude * SQUARES[rank as usize - 1][file as usize - 2];
            }
        }
        let colors = [sums[0] / 1024, sums[1] / 1024];
        let first = (colors[0] as i64 * weights[0] as i64 - colors[1] as i64 * weights[1] as i64
            + 512)
            .div_euclid(1024);
        Central {
            colors,
            weighted: (first * factor + 256).div_euclid(512) as i32,
        }
    }
}
