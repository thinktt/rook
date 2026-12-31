//! EVAL-KING-SHELTER. Activity pressure is a supplied produced dependency.
use crate::influence::Influence;
use crate::position::{Phase, Position};
use crate::types::{Color, Piece, PieceKind, Square};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Shelter {
    pub terms: [i32; 2],
    pub weighted: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Wing {
    Queenside,
    Kingside,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Components {
    pub ring: i32,
    pub files: i32,
    pub screen: i32,
    pub shelter: i32,
}

const ROOK_FILE: [[u8; 3]; 7] = [
    [6, 6, 6],
    [10, 10, 6],
    [10, 10, 6],
    [10, 10, 6],
    [16, 16, 9],
    [22, 22, 12],
    [22, 22, 12],
];
const PAWN_FILE: [[u8; 3]; 7] = [
    [0, 0, 0],
    [8, 14, 18],
    [5, 8, 10],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
];
const SCREEN: [i32; 13] = [-16, -12, -8, -4, 0, 4, 7, 10, 12, 13, 14, 14, 14];
const EXPOSURE: [[u8; 8]; 4] = [
    [0, 0, 3, 5, 5, 3, 0, 0],
    [0, 2, 6, 9, 9, 6, 2, 0],
    [5, 9, 13, 15, 15, 13, 9, 5],
    [12, 15, 18, 22, 22, 18, 15, 12],
];

pub fn compute(
    position: &Position,
    influence: &Influence,
    activity_pressure: [i32; 2],
    material_score: i32,
    weights: [i32; 2],
) -> Shelter {
    compute_for_search(
        position,
        influence,
        activity_pressure,
        material_score,
        weights,
        false,
    )
}

/// Only a validated placement and its search-owned descendants may use the
/// fast kernels. Public callers can supply raw Piece tags that cannot occur
/// there. In particular the old mailbox traversal decodes the low kind and
/// color bits lazily, including any panic on a visited reserved kind.
pub(crate) fn compute_for_search(
    position: &Position,
    influence: &Influence,
    activity_pressure: [i32; 2],
    material_score: i32,
    weights: [i32; 2],
    coherent_geometry: bool,
) -> Shelter {
    compute_impl::<false>(
        position, influence, activity_pressure, material_score, weights, coherent_geometry, position.phase(),
    )
}

// Only the evaluator calls this with a validated placement and maintained
// tag planes when coherent_geometry is true. Standalone mailbox callers
// can use the SIMD kernels without relying on plane freshness.
pub(crate) fn compute_with_phase(
    position: &Position,
    influence: &Influence,
    activity_pressure: [i32; 2],
    material_score: i32,
    weights: [i32; 2],
    coherent_geometry: bool,
    phase: Phase,
) -> Shelter {
    compute_impl::<true>(
        position, influence, activity_pressure, material_score, weights, coherent_geometry, phase,
    )
}

fn compute_impl<const MAINTAINED: bool>(
    position: &Position,
    influence: &Influence,
    activity_pressure: [i32; 2],
    material_score: i32,
    weights: [i32; 2],
    coherent_geometry: bool,
    phase: Phase,
) -> Shelter {
    debug_assert!(activity_pressure.iter().all(|p| *p >= 0));
    debug_assert!(weights.iter().all(|w| (0..=10_240).contains(w)));
    let mut terms = [0; 2];
    for color in [Color::White, Color::Black] {
        let parts = if coherent_geometry {
            let king = if MAINTAINED {
                position.plane_king(color)
            } else {
                position.king_known(color)
            };
            let wing = SITES[color.index()][king.0 as usize].wing;
            // Only skip terms with an exactly zero multiplier. Public component
            // requests continue to evaluate all four terms independently.
            Components {
                ring: ring(position, influence, color, king),
                files: wing.map_or(0, |wing| {
                    if MAINTAINED {
                        plane_files(position, color, wing)
                    } else {
                        files(position, color, wing)
                    }
                }),
                screen: if phase.middlegame != 0 {
                    if MAINTAINED {
                        plane_screen(position, color, king)
                    } else {
                        screen(position, color, king)
                    }
                } else {
                    0
                },
                shelter: if phase.opening / 2 + phase.middlegame > phase.endgame {
                    pattern_or_exposure(position, color, king, wing)
                } else {
                    0
                },
            }
        } else {
            components(position, influence, color)
        };
        terms[color.index()] = compose(parts, activity_pressure[color.index()], phase);
    }
    Shelter {
        terms,
        weighted: combine(terms, material_score, weights),
    }
}

#[inline]
const fn relative_rank(color: Color, square: Square) -> u8 {
    match color {
        Color::White => square.rank(),
        Color::Black => 7 - square.rank(),
    }
}

#[inline]
fn relative_square(color: Color, file: u8, rank: u8) -> Square {
    Square(if color == Color::White {
        rank * 8 + file
    } else {
        (7 - rank) * 8 + file
    })
}

const fn home_wing(color: Color, king: Square) -> Option<Wing> {
    match (relative_rank(color, king), king.file()) {
        (0, 0..=2) | (1, 0..=1) => Some(Wing::Queenside),
        (0, 5..=7) | (1, 6..=7) => Some(Wing::Kingside),
        _ => None,
    }
}

// Board edges, window locations and home-wing membership depend only on
// the king and its color. SITES is the sole source of the load offsets.
#[derive(Clone, Copy)]
struct Site {
    coverage: u64,
    wing: Option<Wing>,
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    ring_start: u8,
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    screen_start: u8,
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    screen_shift: u8,
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    screen_mask: u16,
}

const fn site(color: Color, king: Square) -> Site {
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    let rank = relative_rank(color, king);
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    let first = if rank < 6 { rank + 1 } else { 6 };
    let forward = match color {
        Color::White => 1,
        Color::Black => -1,
    };
    let mut coverage = 0u64;
    let mut file = -1;
    while file <= 1 {
        if let Some(sq) = king.offset(file, forward) {
            coverage |= 1 << sq.0;
        }
        if let Some(sq) = king.offset(file, 2 * forward) {
            coverage |= 1 << sq.0;
        }
        file += 1;
    }
    Site {
        coverage,
        wing: home_wing(color, king),
        // Four consecutive ranks contain the entire king neighborhood.
        #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
        ring_start: if king.rank() <= 4 { king.0.saturating_sub(8) & 56 } else { 32 },
        // Clamp the two-rank screen window at the far edge, then shift
        // away the surplus ranks. A/H masks prevent file wraparound.
        #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
        screen_start: 8 * match color {
            Color::White => first,
            Color::Black => 6 - first,
        },
        #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
        screen_shift: 8 * rank.saturating_sub(5) + king.file(),
        #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
        screen_mask: match king.file() {
            0 => 0x606,
            7 => 0x303,
            _ => 0x707,
        },
    }
}

static SITES: [[Site; 64]; 2] = {
    let mut result = [[site(Color::White, Square(0)); 64]; 2];
    let mut i = 0;
    while i < 64 {
        result[0][i] = site(Color::White, Square(i as u8));
        result[1][i] = site(Color::Black, Square(i as u8));
        i += 1;
    }
    result
};

pub fn components(position: &Position, influence: &Influence, color: Color) -> Components {
    let king = position.piece_squares(color, PieceKind::King)[0];
    let wing = home_wing(color, king);
    Components {
        ring: scalar_ring(position, influence, color, king),
        files: wing.map_or(0, |wing| scalar_files(position, color, wing)),
        screen: scalar_screen(position, color, king),
        shelter: pattern_or_exposure(position, color, king, wing),
    }
}

// Outer row = opponent profile. Inner lane = relative occupant tag
// plus 16 if defense halves the value before occupancy adjustment.
static RING: [[u8; 32]; 256] = {
    let mut result = [[0; 32]; 256];
    let mut code = 0;
    while code < 256 {
        let base = if code & 2 == 0 {
            ((code & 4 != 0) as u8) * 14
                + ((code & 8 != 0) as u8) * 24
                + ((code & 48 != 0) as u8) * 8
        } else {
            (if code & 193 != 0 { 48 } else { 20 }) + ((code & 60 != 0) as u8) * 18
        };
        let mut lane = 0;
        while lane < 32 {
            let defended = base >> (lane >> 4);
            result[code][lane] = match lane & 15 {
                1 => defended / 2,
                2..=6 => 3 * defended / 4,
                _ => defended,
            };
            lane += 1;
        }
        code += 1;
    }
    result
};

#[cfg(target_arch = "x86_64")]
#[inline]
fn active_ring(enemy: &[u8; 64], color: Color, king: Square) -> u64 {
    use std::arch::x86_64::*;
    // A queen, rook or minor digit is necessary for nonzero ring value.
    // This is a test on normalized bytes, including any earlier wrapping.
    // A four-rank window starting one rank below the king (clipped to the
    // board) covers every neighbor, even at either edge.
    let start = SITES[color.index()][king.0 as usize].ring_start as usize;
    // SAFETY: SSE2 is baseline on x86-64. Both unaligned reads are within
    // the initialized 64-byte profile because start is at most 32.
    let zero = unsafe {
        let p = enemy.as_ptr().add(start);
        let mask = _mm_set1_epi8(0x3e);
        let none = |v| _mm_movemask_epi8(_mm_cmpeq_epi8(
            _mm_and_si128(v, mask), _mm_setzero_si128(),
        )) as u32;
        none(_mm_loadu_si128(p.cast())) | (none(_mm_loadu_si128(p.add(16).cast())) << 16)
    };
    crate::attacks::influence_king_targets(king) & (u64::from(!zero) << start)
}

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
#[inline]
fn active_ring(enemy: &[u8; 64], color: Color, king: Square) -> u64 {
    use core::arch::wasm32::*;
    let start = SITES[color.index()][king.0 as usize].ring_start as usize;
    // Only profiles carrying a queen, rook or minor digit can score.
    // SAFETY: start is in 0..=32, so both unaligned 16-byte loads fit.
    let active = unsafe {
        let p = enemy.as_ptr().add(start);
        let live = |v| u32::from(i8x16_bitmask(i8x16_ne(
            v128_and(v, u8x16_splat(0x3e)), u8x16_splat(0),
        )));
        live(v128_load(p.cast())) | (live(v128_load(p.add(16).cast())) << 16)
    };
    crate::attacks::influence_king_targets(king) & (u64::from(active) << start)
}

#[inline]
fn ring(position: &Position, influence: &Influence, color: Color, king: Square) -> i32 {
    let own = &influence.profiles[color.index()];
    let enemy = &influence.profiles[color.opponent().index()];
    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
    let mut hits = active_ring(enemy, color, king);
    #[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
    let mut hits = crate::attacks::influence_king_targets(king);
    let mut sum = 0;
    while hits != 0 {
        let t = hits.trailing_zeros() as usize;
        // Empty squares become 0 or 8, both neutral. Black pieces
        // normalized to own status have the same tags as white pieces.
        let piece = (position.board[t].0 as usize & 15) ^ (color.index() << 3);
        let lane = piece | (usize::from(own[t] >= 2) << 4);
        sum += i32::from(RING[enemy[t] as usize][lane]);
        hits &= hits - 1;
    }
    (sum - 5).max(0)
}

// Once the P/R masks have been oriented, a relative square identifies
// both the distance from the wing edge and the pressure rank.
static FILE_SCORES: [[u8; 64]; 2] = {
    let mut scores = [[0; 64]; 2];
    let mut i = 8;
    while i < 64 {
        let file = i % 8;
        let group = if file < 4 { file } else { 7 - file };
        if group < 3 {
            scores[0][i] = ROOK_FILE[i / 8 - 1][group];
            scores[1][i] = PAWN_FILE[i / 8 - 1][group];
        }
        i += 1;
    }
    scores
};

#[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
fn files(position: &Position, color: Color, wing: Wing) -> i32 {
    #[cfg(target_arch = "x86_64")]
    use std::arch::x86_64::*;
    // Read the canonical mailbox. Empty and non-P/R occupants are transparent.
    let mut pawns = 0u64;
    let mut rooks = 0u64;
    #[cfg(target_arch = "x86_64")]
    // SAFETY: x86-64 guarantees SSE2. Piece is repr(transparent) over u8;
    // four unaligned loads cover exactly the 64-byte initialized board.
    unsafe {
        let p = _mm_set1_epi8(Piece::new(color.opponent(), PieceKind::Pawn).0 as i8);
        let r = _mm_set1_epi8(Piece::new(color.opponent(), PieceKind::Rook).0 as i8);
        for i in 0..4 {
            let input = _mm_loadu_si128(position.board.as_ptr().add(i * 16).cast());
            pawns |= (_mm_movemask_epi8(_mm_cmpeq_epi8(input, p)) as u64) << (16 * i);
            rooks |= (_mm_movemask_epi8(_mm_cmpeq_epi8(input, r)) as u64) << (16 * i);
        }
    }
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    // SAFETY: Piece is transparent over u8. The four unaligned 16-byte
    // loads span the initialized mailbox. Each bitmask covers two ranks.
    unsafe {
        use core::arch::wasm32::*;
        let p = u8x16_splat(Piece::new(color.opponent(), PieceKind::Pawn).0);
        let r = u8x16_splat(Piece::new(color.opponent(), PieceKind::Rook).0);
        for i in 0..4 {
            let input = v128_load(position.board.as_ptr().add(i * 16).cast());
            pawns |= u64::from(i8x16_bitmask(i8x16_eq(input, p))) << (16 * i);
            rooks |= u64::from(i8x16_bitmask(i8x16_eq(input, r))) << (16 * i);
        }
    }
    masked_files(pawns, rooks, color, wing)
}

#[inline]
fn plane_files(position: &Position, color: Color, wing: Wing) -> i32 {
    let [a, b, c, black] = *position.attack_planes();
    // Opposing pawn and rook tags are 001 and 100 respectively.
    let enemy = if color == Color::White { black } else { !black };
    let eligible = enemy & !b;
    masked_files(eligible & a & !c, eligible & c & !a, color, wing)
}

#[inline]
fn masked_files(mut pawns: u64, mut rooks: u64, color: Color, wing: Wing) -> i32 {
    if color == Color::Black {
        pawns = pawns.swap_bytes();
        rooks = rooks.swap_bytes();
    }
    // The scan starts on relative rank one. Each opposing pawn blocks
    // everything on the file strictly beyond it, including other pawns.
    let scope = if wing == Wing::Queenside {
        0x0707_0707_0707_0700
    } else {
        0xe0e0_e0e0_e0e0_e000
    };
    // Only pawn ranks 2 and 3 can score. A pawn on rank 1 can still
    // block a scoring piece, so retain it in the separate blocker mask.
    let mut pieces = scope & (rooks | (pawns & 0xffff_0000));
    if pieces == 0 {
        return 0;
    }
    let mut blocked = (pawns & scope) << 8;
    blocked |= blocked << 8;
    blocked |= blocked << 16;
    blocked |= blocked << 32;
    pieces &= !blocked;
    let mut score = 0;
    while pieces != 0 {
        let i = pieces.trailing_zeros() as usize;
        let pawn = ((pawns >> i) & 1) as usize;
        score += i32::from(FILE_SCORES[pawn][i]);
        pieces &= pieces - 1;
    }
    score
}

#[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
fn files(position: &Position, color: Color, wing: Wing) -> i32 {
    scalar_files(position, color, wing)
}

// Each rank contributes one three-bit pattern, with its center file
// counted twice. The nearest rank contributes twice the second rank.
static SCREENS: [i32; 64] = {
    let row = [0, 1, 2, 3, 1, 2, 3, 4];
    let mut scores = [0; 64];
    let mut i = 0;
    while i < 64 {
        scores[i] = SCREEN[2 * row[i & 7] + row[i >> 3]];
        i += 1;
    }
    scores
};

#[inline]
fn plane_screen(position: &Position, color: Color, king: Square) -> i32 {
    let opponent = &position.counts[color.opponent().index()];
    let has_queen = opponent[PieceKind::Queen.index()] != 0;
    if !has_queen && opponent[PieceKind::Rook.index()] == 0 {
        return 0;
    }
    let [a, b, c, black] = *position.attack_planes();
    let us = if color == Color::White { !black } else { black };
    // Friendly tags 1, 2 and 3 are exactly the screen contributors.
    let screen = (a | b) & !c & us & SITES[color.index()][king.0 as usize].coverage;
    // Put the near rank in bits 0..2 and the far rank in bits 8..10
    // (White) or 56..58 (Black). Missing squares were masked out first.
    let (start, shift) = match color {
        Color::White => (king.0 + 7, 5),
        Color::Black => (king.0.wrapping_sub(9), 53),
    };
    let raw = screen.rotate_right(u32::from(start));
    let index = ((raw | (raw >> shift)) & 63) as usize;
    SCREENS[index] >> u32::from(!has_queen)
}

#[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
#[inline]
fn screen(position: &Position, color: Color, king: Square) -> i32 {
    #[cfg(target_arch = "x86_64")]
    use std::arch::x86_64::*;
    let opponent = position.counts[color.opponent().index()];
    let has_queen = opponent[PieceKind::Queen.index()] != 0;
    if !has_queen && opponent[PieceKind::Rook.index()] == 0 {
        return 0;
    }

    // Read two adjacent ranks. Near the far edge use the last two
    // ranks and discard the surplus after orienting the mask.
    let site = &SITES[color.index()][king.0 as usize];
    #[cfg(target_arch = "x86_64")]
    // SAFETY: SSE2 is baseline on x86-64. Piece is transparent over u8.
    // site() chooses a byte offset in 0..=48. The 16-byte load fits.
    let mask = unsafe {
        let board = _mm_loadu_si128(position.board.as_ptr().add(site.screen_start as usize).cast());
        let pawn = _mm_set1_epi8(Piece::new(color, PieceKind::Pawn).0 as i8);
        let bishop = _mm_set1_epi8(Piece::new(color, PieceKind::Bishop).0 as i8);
        // The three friendly tags P/N/B form a closed interval.
        let below = _mm_cmpgt_epi8(pawn, board);
        let above = _mm_cmpgt_epi8(board, bishop);
        !(_mm_movemask_epi8(_mm_or_si128(below, above)) as u16)
    };
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    // SAFETY: site() produces offsets in 0..=48 and Piece is transparent
    // over u8. One unaligned 16-byte read stays inside the mailbox.
    let mask = unsafe {
        use core::arch::wasm32::*;
        let board = v128_load(position.board.as_ptr().add(site.screen_start as usize).cast());
        let pawn = u8x16_splat(Piece::new(color, PieceKind::Pawn).0);
        // P/N/B are consecutive. Wrapped differences for smaller tags
        // are >= 247, so an unsigned comparison accepts only these three.
        i8x16_bitmask(u8x16_lt(i8x16_sub(board, pawn), u8x16_splat(3))) as u16
    };
    let oriented = if color == Color::White {
        mask
    } else {
        mask.swap_bytes()
    };
    let bits = ((u32::from(oriented) << 1) >> site.screen_shift) & u32::from(site.screen_mask);
    let index = ((bits | (bits >> 5)) & 63) as usize;
    SCREENS[index] >> u32::from(!has_queen)
}

#[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
fn screen(position: &Position, color: Color, king: Square) -> i32 {
    scalar_screen(position, color, king)
}

fn scalar_ring(position: &Position, influence: &Influence, color: Color, king: Square) -> i32 {
    let mut sum = 0;
    for rank in -1..=1 {
        for file in -1..=1 {
            if rank == 0 && file == 0 {
                continue;
            }
            let Some(square) = king.offset(file, rank) else {
                continue;
            };
            let code = influence.code(color.opponent(), square);
            let weak = code & 1;
            let queen = (code >> 1) & 1;
            let rook = (code >> 2) & 3;
            let minor = (code >> 4) & 3;
            let pawn = code >> 6;
            let mut value = if queen == 0 {
                i32::from(rook & 1 != 0) * 14
                    + i32::from(rook >= 2) * 24
                    + i32::from(minor != 0) * 8
            } else {
                (if pawn != 0 || weak != 0 { 48 } else { 20 })
                    + i32::from(rook != 0 || minor != 0) * 18
            };
            if influence.code(color, square) >= 2 {
                value /= 2;
            }
            let occupant = position.board[square.0 as usize];
            if !occupant.is_empty() && occupant.color() == color {
                value = if occupant.kind() == PieceKind::Pawn {
                    value / 2
                } else {
                    3 * value / 4
                };
            }
            sum += value;
        }
    }
    (sum - 5).max(0)
}

fn scalar_files(position: &Position, color: Color, wing: Wing) -> i32 {
    let mut total = 0;
    for group in 0..3 {
        let file = if wing == Wing::Queenside {
            group
        } else {
            7 - group
        };
        for rank in 1..8 {
            let piece = position.board[relative_square(color, file, rank).0 as usize];
            if piece.is_empty() || piece.color() == color {
                continue;
            }
            match piece.kind() {
                PieceKind::Rook => total += ROOK_FILE[rank as usize - 1][group as usize] as i32,
                PieceKind::Pawn => {
                    total += PAWN_FILE[rank as usize - 1][group as usize] as i32;
                    break;
                }
                _ => {}
            }
        }
    }
    total
}

fn scalar_screen(position: &Position, color: Color, king: Square) -> i32 {
    let opponent = position.counts[color.opponent().index()];
    let has_queen = opponent[PieceKind::Queen.index()] != 0;
    if !has_queen && opponent[PieceKind::Rook.index()] == 0 {
        return 0;
    }
    let mut coverage = 0;
    let forward = if color == Color::White { 1 } else { -1 };
    for distance in 1..=2 {
        for file in -1..=1 {
            let Some(square) = king.offset(file, forward * distance) else {
                continue;
            };
            let piece = position.board[square.0 as usize];
            if !piece.is_empty()
                && piece.color() == color
                && matches!(
                    piece.kind(),
                    PieceKind::Pawn | PieceKind::Knight | PieceKind::Bishop
                )
            {
                coverage += (if file == 0 { 8 } else { 4 }) / distance as usize;
            }
        }
    }
    let value = SCREEN[coverage / 2];
    if has_queen {
        value
    } else {
        value.div_euclid(2)
    }
}

#[inline]
fn own_piece(position: &Position, color: Color, file: u8, rank: u8, kind: PieceKind) -> bool {
    position.board[relative_square(color, file, rank).0 as usize] == Piece::new(color, kind)
}

fn pattern_or_exposure(position: &Position, color: Color, king: Square, wing: Option<Wing>) -> i32 {
    if let Some(wing) = wing {
        let [left, center, right] = if wing == Wing::Kingside {
            [5, 6, 7]
        } else {
            [2, 1, 0]
        };
        if !own_piece(position, color, right, 0, PieceKind::Rook) {
            let mut word = 0u8;
            for (file, rank) in [(center, 2), (right, 2), (left, 1), (center, 1), (right, 1)] {
                word =
                    (word << 1) | u8::from(own_piece(position, color, file, rank, PieceKind::Pawn));
            }
            let bishop = |file, rank| own_piece(position, color, file, rank, PieceKind::Bishop);
            let rank = relative_rank(color, king);
            let file = king.file();
            let home_value = |l, c, r| {
                if rank != 0 {
                    0
                } else if file == left {
                    l
                } else if file == center {
                    c
                } else if file == right {
                    r
                } else {
                    0
                }
            };
            let additions = i32::from(bishop(right, 0)) * 8 + i32::from(bishop(center, 1)) * 14;
            let pattern = match word {
                0b00011 => 9,
                0b00110 => 13,
                0b00111 => home_value(15, 25, 14) + i32::from(bishop(left, 0)) * 4,
                0b01110 => {
                    (if rank == 1 && file == right {
                        3
                    } else {
                        home_value(10, 18, 12)
                    }) + i32::from(bishop(left, 0)) * 6
                }
                0b10001 => i32::from(bishop(center, 1)) * 5,
                0b10010 | 0b10011 | 0b11010 => 5,
                0b10100 => (additions - 4).max(0),
                0b10101 | 0b11100 => additions,
                0b10110 => 20,
                0b01101 => -10,
                _ => {
                    if word & (0b10000 | 0b00010) != 0 {
                        0
                    } else {
                        -10
                    }
                }
            };
            return if wing == Wing::Kingside {
                pattern
            } else {
                (3 * pattern).div_euclid(4)
            };
        }
    }
    let rank = relative_rank(color, king) as usize;
    let row = rank.min(7 - rank);
    let has_queen = position.counts[color.opponent().index()][PieceKind::Queen.index()] != 0;
    -(EXPOSURE[row][king.file() as usize] as i32) * if has_queen { 2 } else { 1 }
}

fn compose(parts: Components, activity_pressure: i32, phase: Phase) -> i32 {
    let opening = phase.opening as i64;
    let middle = phase.middlegame as i64;
    let end = phase.endgame as i64;
    let pressure_scale = (end + 2 * opening + 4 * middle) / 4;
    let shelter_scale = (opening / 2 - end + middle).max(0);
    let pressure = parts.ring as i64 / 2 + parts.files as i64 + activity_pressure as i64;
    // Signed shifts give mathematical floor for these power-of-two divisors.
    let value = -pressure * pressure_scale
        + parts.screen as i64 * middle
        + parts.shelter as i64 * shelter_scale;
    ((value + 128) >> 8) as i32
}

fn combine(terms: [i32; 2], material_score: i32, weights: [i32; 2]) -> i32 {
    let material = material_score.clamp(-256, 256) as i64;
    let white = ((1024 + material) * weights[0] as i64 + 512) >> 10;
    let black = ((1024 - material) * weights[1] as i64 + 512) >> 10;
    ((white * terms[0] as i64 - black * terms[1] as i64 + 512) >> 10) as i32
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sq(name: &str) -> Square {
        Square::parse(name).unwrap()
    }
    fn pos(pieces: &[(&str, char)]) -> Position {
        let mut cells = [' '; 64];
        for &(name, piece) in pieces {
            let index = sq(name).0 as usize;
            assert_eq!(cells[index], ' ');
            cells[index] = piece;
        }
        let mut placement = String::new();
        for rank in (0..8).rev() {
            if rank != 7 {
                placement.push('/');
            }
            let mut empty = 0;
            for file in 0..8 {
                let piece = cells[rank * 8 + file];
                if piece == ' ' {
                    empty += 1;
                } else {
                    if empty != 0 {
                        placement.push((b'0' + empty) as char);
                        empty = 0;
                    }
                    placement.push(piece);
                }
            }
            if empty != 0 {
                placement.push((b'0' + empty) as char);
            }
        }
        Position::from_fen(&format!("{placement} w - - 0 1")).unwrap()
    }
    fn influence() -> Influence {
        Influence {
            profiles: [[0; 64]; 2],
        }
    }

    #[test]
    fn neighborhood_uses_exact_digits_defense_then_occupancy_reductions() {
        let bare = pos(&[("d4", 'K'), ("h8", 'k')]);
        let mut map = influence();
        for (code, value) in [
            (4, 9),
            (8, 19),
            (12, 33),
            (16, 3),
            (2, 15),
            (66, 43),
            (3, 43),
            (6, 33),
            (18, 33),
            (70, 61),
        ] {
            map.profiles[1][sq("d5").0 as usize] = code;
            assert_eq!(
                ring(&bare, &map, Color::White, sq("d4")),
                value,
                "code {code}"
            );
        }
        map.profiles[1][sq("d5").0 as usize] = 70; // Unmodified value66.
        map.profiles[0][sq("d5").0 as usize] = 1;
        assert_eq!(ring(&bare, &map, Color::White, sq("d4")), 61); // Weak-only defense does not halve.
        map.profiles[0][sq("d5").0 as usize] = 2;
        assert_eq!(ring(&bare, &map, Color::White, sq("d4")), 28);
        let pawn = pos(&[("d4", 'K'), ("h8", 'k'), ("d5", 'P')]);
        assert_eq!(ring(&pawn, &map, Color::White, sq("d4")), 11); // floor(floor(66/2)/2)-5.
        let knight = pos(&[("d4", 'K'), ("h8", 'k'), ("d5", 'N')]);
        assert_eq!(ring(&knight, &map, Color::White, sq("d4")), 19);
    }

    #[test]
    fn home_wing_boundaries_and_file_scan_ignore_every_other_blocker() {
        for name in ["a1", "b1", "c1", "a2", "b2"] {
            assert_eq!(home_wing(Color::White, sq(name)), Some(Wing::Queenside));
        }
        for name in ["f1", "g1", "h1", "g2", "h2"] {
            assert_eq!(home_wing(Color::White, sq(name)), Some(Wing::Kingside));
        }
        for name in ["d1", "e1", "c2", "f2", "c3", "g3"] {
            assert_eq!(home_wing(Color::White, sq(name)), None);
        }
        let position = pos(&[
            ("b1", 'K'),
            ("h8", 'k'),
            ("a2", 'r'),
            ("a3", 'B'),
            ("a4", 'r'),
            ("a5", 'p'),
            ("a7", 'r'),
            ("b3", 'p'),
            ("c1", 'r'),
            ("c2", 'q'),
            ("c3", 'r'),
            ("c4", 'p'),
            ("c7", 'r'),
        ]);
        assert_eq!(files(&position, Color::White, Wing::Queenside), 46);
    }

    #[test]
    fn screen_has_piece_and_heavy_material_gates_and_separate_half_round() {
        let coverage = [
            ("d4", 'K'),
            ("a8", 'k'),
            ("h8", 'q'),
            ("c5", 'P'),
            ("d5", 'N'),
            ("e5", 'B'),
            ("c6", 'P'),
            ("d6", 'N'),
            ("e6", 'B'),
        ];
        let position = pos(&coverage);
        assert_eq!(screen(&position, Color::White, sq("d4")), 14);
        let mut rook_only = coverage;
        rook_only[2].1 = 'r';
        assert_eq!(screen(&pos(&rook_only), Color::White, sq("d4")), 7);
        assert_eq!(screen(&pos(&coverage[..2]), Color::White, sq("d4")), 0);
        assert_eq!(
            screen(
                &pos(&[("d4", 'K'), ("a8", 'k'), ("h8", 'q')]),
                Color::White,
                sq("d4")
            ),
            -16
        );
        assert_eq!(
            screen(
                &pos(&[("d4", 'K'), ("a8", 'k'), ("h8", 'r')]),
                Color::White,
                sq("d4")
            ),
            -8
        );
        let edge = pos(&[
            ("a1", 'K'),
            ("a8", 'k'),
            ("h8", 'r'),
            ("a2", 'P'),
            ("b2", 'N'),
            ("a3", 'B'),
            ("b3", 'P'),
        ]);
        assert_eq!(screen(&edge, Color::White, sq("a1")), 6); // Coverage18 ->13 ->floor(13/2).
        let excluded = pos(&[
            ("d4", 'K'),
            ("a8", 'k'),
            ("h8", 'q'),
            ("c5", 'R'),
            ("d5", 'Q'),
        ]);
        assert_eq!(screen(&excluded, Color::White, sq("d4")), -16);
    }

    #[test]
    fn pattern_king_slots_bishops_queenside_negative_floor_and_corner_gate() {
        for (king, value) in [("f1", 15), ("g1", 25), ("h1", 14)] {
            let position = pos(&[
                (king, 'K'),
                ("a8", 'k'),
                ("f2", 'P'),
                ("g2", 'P'),
                ("h2", 'P'),
            ]);
            assert_eq!(
                pattern_or_exposure(&position, Color::White, sq(king), Some(Wing::Kingside)),
                value
            );
        }
        let bishop = pos(&[
            ("g1", 'K'),
            ("a8", 'k'),
            ("f2", 'P'),
            ("g2", 'P'),
            ("h2", 'P'),
            ("f1", 'B'),
        ]);
        assert_eq!(
            pattern_or_exposure(&bishop, Color::White, sq("g1"), Some(Wing::Kingside)),
            29
        );
        let r2 = pos(&[
            ("h2", 'K'),
            ("a8", 'k'),
            ("h3", 'P'),
            ("f2", 'P'),
            ("g2", 'P'),
            ("f1", 'B'),
        ]);
        assert_eq!(
            pattern_or_exposure(&r2, Color::White, sq("h2"), Some(Wing::Kingside)),
            9
        );
        let negative = pos(&[
            ("b1", 'K'),
            ("h8", 'k'),
            ("a3", 'P'),
            ("c2", 'P'),
            ("a2", 'P'),
        ]);
        assert_eq!(
            pattern_or_exposure(&negative, Color::White, sq("b1"), Some(Wing::Queenside)),
            -8
        );
        let additions = pos(&[
            ("g1", 'K'),
            ("a8", 'k'),
            ("g3", 'P'),
            ("f2", 'P'),
            ("h1", 'B'),
            ("g2", 'B'),
        ]);
        assert_eq!(
            pattern_or_exposure(&additions, Color::White, sq("g1"), Some(Wing::Kingside)),
            18
        );
        for (corner, expected) in [('R', 0), ('B', 25), ('r', 25)] {
            let position = pos(&[
                ("g1", 'K'),
                ("a8", 'k'),
                ("f2", 'P'),
                ("g2", 'P'),
                ("h2", 'P'),
                ("h1", corner),
            ]);
            assert_eq!(
                pattern_or_exposure(&position, Color::White, sq("g1"), Some(Wing::Kingside)),
                expected
            );
        }
    }

    #[test]
    fn exposure_queen_doubling_phase_scales_and_material_weight_rounds() {
        let plain = pos(&[("e4", 'K'), ("a8", 'k')]);
        let queen = pos(&[("e4", 'K'), ("a8", 'k'), ("h8", 'q')]);
        assert_eq!(
            pattern_or_exposure(&plain, Color::White, sq("e4"), None),
            -22
        );
        assert_eq!(
            pattern_or_exposure(&queen, Color::White, sq("e4"), None),
            -44
        );
        let parts = Components {
            ring: 5,
            files: 1,
            screen: -16,
            shelter: -10,
        };
        let middle = Phase {
            opening: 0,
            middlegame: 256,
            endgame: 0,
        };
        let end = Phase {
            opening: 0,
            middlegame: 0,
            endgame: 256,
        };
        assert_eq!(compose(parts, 3, middle), -32);
        assert_eq!(compose(parts, 3, end), -1);
        assert_eq!(combine([-40, -20], 256, [1024, 1024]), -35);
        assert_eq!(
            combine([-40, -20], 100_000, [1024, 1024]),
            combine([-40, -20], 256, [1024, 1024])
        );
        assert_eq!(
            combine([-40, -20], -100_000, [10_240, 9173]),
            combine([-40, -20], -256, [10_240, 9173])
        );
    }

    #[test]
    fn complete_components_and_terms_reflect_color_without_retained_state() {
        for placement in [
            "r3k2r/pp1n1p2/2b1q1p1/3pP3/2BN1P2/1Q3N2/PP4PP/R3K2R",
            "7k/8/3n4/2B5/3R4/8/8/K7",
            "7k/8/8/8/8/8/8/K7",
        ] {
            let position = Position::from_fen(&format!("{placement} w - - 0 1")).unwrap();
            let influence = Influence::build(&position);
            let result = compute(&position, &influence, [57, 119], 217, [10_240, 8192]);
            assert_eq!(
                result,
                compute(&position, &influence, [57, 119], 217, [10_240, 8192])
            );
            let mut mirror = position;
            mirror.board = [Piece::EMPTY; 64];
            for (index, &piece) in position.board.iter().enumerate() {
                if !piece.is_empty() {
                    mirror.board[index ^ 56] = Piece::new(piece.color().opponent(), piece.kind());
                }
            }
            mirror.counts.swap(0, 1);
            mirror.squares.swap(0, 1);
            for side in 0..2 {
                for square in &mut mirror.squares[side] {
                    if square.0 < 64 {
                        square.0 ^= 56;
                    }
                }
            }
            mirror.side = position.side.opponent();
            mirror.recompute_derived();
            mirror.validate().unwrap();
            let reflected_influence = Influence::build(&mirror);
            assert_eq!(
                components(&position, &influence, Color::White),
                components(&mirror, &reflected_influence, Color::Black)
            );
            assert_eq!(
                components(&position, &influence, Color::Black),
                components(&mirror, &reflected_influence, Color::White)
            );
            let reflected = compute(
                &mirror,
                &reflected_influence,
                [119, 57],
                -217,
                [8192, 10_240],
            );
            assert_eq!(result.terms, [reflected.terms[1], reflected.terms[0]]);
        }
    }
}

#[cfg(test)]
mod differential {
    use super::*;
    #[test]
    fn site_bounds_and_king_location_at_each_list_length() {
        for color in [Color::White, Color::Black] {
            let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
            for king in (0..64).map(Square) {
                let site = SITES[color.index()][king.0 as usize];
                assert_eq!(site.wing, home_wing(color, king));
                #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
                {
                    assert!(site.ring_start <= 32);
                    assert!(site.screen_start <= 48);
                    assert!(site.screen_shift < 32);
                }
                for before in 0..16 {
                    let side = color.index();
                    p.counts[side][PieceKind::Knight.index()] = before as u8;
                    p.squares[side].fill(Square(64));
                    for i in 0..before {
                        p.squares[side][i] = Square((king.0 + i as u8 + 1) & 63);
                    }
                    p.squares[side][before] = king;
                    assert_eq!(p.king_known(color), p.piece_squares(color, PieceKind::King)[0]);
                }
            }
        }
    }

    #[test]
    fn every_active_ring_subset_at_every_king_square() {
        let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        for side in [Color::White, Color::Black] {
            for king in (0..64).map(Square) {
                let mut neighbors = Vec::new();
                for dr in -1..=1 {
                    for df in -1..=1 {
                        if (df, dr) != (0, 0) {
                            if let Some(t) = king.offset(df, dr) {
                                neighbors.push(t.0 as usize);
                            }
                        }
                    }
                }
                for subset in 0..(1u32 << neighbors.len()) {
                    // Every square outside the ring is active to expose
                    // window alignment, center and edge mistakes.
                    let mut map = Influence { profiles: [[255; 64]; 2] };
                    let mut expected_mask = 0u64;
                    for (i, &t) in neighbors.iter().enumerate() {
                        let active = subset & (1 << i) != 0;
                        let code = if active {
                            expected_mask |= 1u64 << t;
                            1u8 << (1 + i % 5)
                        } else {
                            0xc1
                        };
                        map.profiles[side.opponent().index()][t] = code;
                        map.profiles[side.index()][t] = (i % 4) as u8;
                        p.board[t] = [Piece::EMPTY, Piece::new(side, PieceKind::Pawn),
                            Piece::new(side, PieceKind::Knight)][i % 3];
                    }
                    #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
                    assert_eq!(active_ring(&map.profiles[side.opponent().index()], side, king), expected_mask);
                    #[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
                    let _ = expected_mask;
                    assert_eq!(ring(&p, &map, side, king), scalar_ring(&p, &map, side, king));
                }
            }
        }
    }

    #[test]
    fn all_ring_bytes_occupants_and_defense_boundaries() {
        let mut position = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        for (color, king, target) in [(Color::White, Square(0), 1), (Color::Black, Square(63), 62)]
        {
            let mut map = Influence {
                profiles: [[0; 64]; 2],
            };
            for enemy in 0..=255 {
                map.profiles[color.opponent().index()][target] = enemy;
                for defender in [0, 1, 2, 3, 255] {
                    map.profiles[color.index()][target] = defender;
                    for tag in [0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14] {
                        position.board[target] = Piece(tag);
                        assert_eq!(
                            ring(&position, &map, color, king),
                            scalar_ring(&position, &map, color, king)
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn maintained_geometry_matches_mailbox_and_custom_profiles() {
        for fen in [
            "r4rk1/ppp1qppp/2nb4/8/8/2BN4/PPPQ1PPP/1K3R1R w - - 0 1",
            "k7/1p6/pp6/2r5/6R1/6PP/7P/7K w - - 0 1",
            "7k/8/8/8/8/8/8/K7 w - - 0 1",
        ] {
            let p = Position::from_fen(fen).unwrap();
            for map in [Influence::build(&p), Influence { profiles: [[255; 64], [65; 64]] }] {
                for phase in [
                    p.phase(),
                    Phase { opening: 0, middlegame: 256, endgame: 0 },
                    Phase { opening: 0, middlegame: 0, endgame: 256 },
                ] {
                    let eval = |coherent| {
                        compute_with_phase(&p, &map, [41, 5], -23, [1024, 3009], coherent, phase)
                    };
                    assert_eq!(eval(true), eval(false));
                }
            }
            for color in [Color::White, Color::Black] {
                for wing in [Wing::Queenside, Wing::Kingside] {
                    assert_eq!(plane_files(&p, color, wing), scalar_files(&p, color, wing));
                }
            }
        }
    }

    #[test]
    fn every_screen_pattern_and_board_edge() {
        let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        for side in [Color::White, Color::Black] {
            let enemy = side.opponent().index();
            p.counts[enemy][PieceKind::Rook.index()] = 1;
            let forward = if side == Color::White { 1 } else { -1 };
            for king in (0..64).map(Square) {
                for pattern in 0..64 {
                    // Surround the test window with friendly pieces to expose wraparound.
                    p.board.fill(Piece::new(side, PieceKind::Knight));
                    for i in 0..6 {
                        if pattern & (1 << i) == 0 {
                            if let Some(sq) = king.offset(i % 3 - 1, forward * (1 + i / 3)) {
                                p.board[sq.0 as usize] = Piece::EMPTY;
                            }
                        }
                    }
                    let mut maintained = p;
                    maintained.recompute_derived();
                    for queens in [0, 1] {
                        p.counts[enemy][PieceKind::Queen.index()] = queens;
                        maintained.counts[enemy][PieceKind::Queen.index()] = queens;
                        assert_eq!(screen(&p, side, king), scalar_screen(&p, side, king));
                        assert_eq!(plane_screen(&maintained, side, king), scalar_screen(&p, side, king));
                    }
                }
            }
        }
    }

    #[test]
    fn windows_files_and_composition_use_mailbox_even_with_stale_planes() {
        let mut state = 0x8f5d_8770_13d7_1167u64;
        let mut next = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state
        };
        for fen in [
            "7k/8/8/8/8/8/8/K7 w - - 0 1",
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "6k1/3r4/8/8/8/8/8/1K4Q1 w - - 0 1",
            "7k/5qq1/4qq2/8/8/3BB3/2RR4/K7 w - - 0 1",
        ] {
            let mut p = Position::from_fen(fen).unwrap();
            let mut map = Influence {
                profiles: [[0; 64]; 2],
            };
            for i in 0..4096 {
                for t in 0..64 {
                    p.board[t] = Piece(
                        [0, 0, 0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14][next() as usize % 15],
                    );
                    map.profiles[0][t] = next() as u8;
                    map.profiles[1][t] = next() as u8;
                }
                let pressure = [i as i32, 32];
                let mut terms = [0; 2];
                for color in [Color::White, Color::Black] {
                    let king = Square((i % 64) as u8);
                    assert_eq!(screen(&p, color, king), scalar_screen(&p, color, king));
                    assert_eq!(
                        ring(&p, &map, color, king),
                        scalar_ring(&p, &map, color, king)
                    );
                    for wing in [Wing::Queenside, Wing::Kingside] {
                        assert_eq!(files(&p, color, wing), scalar_files(&p, color, wing));
                    }
                    terms[color.index()] = compose(
                        components(&p, &map, color),
                        pressure[color.index()],
                        p.phase(),
                    );
                }
                let weights = [961, 1104];
                // Exercise the fast body against raw supplied maps and only
                // canonical mailbox tags, independently of stale attack planes.
                assert_eq!(
                    compute_for_search(&p, &map, pressure, 57, weights, true),
                    compute(&p, &map, pressure, 57, weights)
                );
                assert_eq!(
                    compute(&p, &map, pressure, 57, weights),
                    Shelter {
                        terms,
                        weighted: combine(terms, 57, weights)
                    }
                );
            }
        }
    }

    #[test]
    fn public_paths_preserve_lazy_decoding_of_noncanonical_mailboxes() {
        let mut p = Position::from_fen("6qk/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        let map = Influence {
            profiles: [[0; 64]; 2],
        };
        // Upper bits do not participate in Piece::kind or Piece::color.
        p.board[16] = Piece(25); // a3, black pawn
        p.board[8] = Piece(17); // a2, white pawn
        assert!(p.validate().is_err());
        let parts = components(&p, &map, Color::White);
        assert_eq!(parts.files, 8);
        assert_eq!(parts.screen, 0);
        let call = |position: &Position| compute(position, &map, [0; 2], 0, [1024; 2]);
        assert_eq!(call(&p).terms[0], compose(parts, 0, p.phase()));
        // Reserved opposing kind beyond the first pawn stays unvisited.
        p.board[24] = Piece(15);
        assert_eq!(components(&p, &map, Color::White), parts);
        call(&p);
        // Reserved friendly kind in the king ring is visited even with no
        // pressure from enemy profiles.
        p.board[8] = Piece(7);
        assert!(std::panic::catch_unwind(|| components(&p, &map, Color::White)).is_err());
        assert!(std::panic::catch_unwind(|| call(&p)).is_err());
        assert!(std::panic::catch_unwind(|| {
            compute_for_search(&p, &map, [0; 2], 0, [1024; 2], false)
        })
        .is_err());
    }

    #[test]
    fn file_pressure_zero_weight_blockers_and_both_wings() {
        for color in [Color::White, Color::Black] {
            for wing in [Wing::Queenside, Wing::Kingside] {
                let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
                let pawn = Piece::new(color.opponent(), PieceKind::Pawn);
                let rook = Piece::new(color.opponent(), PieceKind::Rook);
                for blockers in 0..=255u8 {
                    p.board.fill(Piece::EMPTY);
                    for file in 0..8 {
                        let place = |rank| relative_square(color, file, rank).0 as usize;
                        if blockers & (1 << file) != 0 {
                            p.board[place(1)] = pawn;
                        }
                        p.board[place(2)] = if file % 2 == 0 { rook } else { pawn };
                        p.board[place(3)] = rook;
                        p.board[place(7)] = rook;
                    }
                    assert_eq!(files(&p, color, wing), scalar_files(&p, color, wing));
                }
            }
        }
    }

    #[test]
    fn file_pressure_all_enemy_pawn_rook_configurations_on_one_file() {
        for color in [Color::White, Color::Black] {
            let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
            let options = [
                Piece::EMPTY,
                Piece::new(color.opponent(), PieceKind::Pawn),
                Piece::new(color.opponent(), PieceKind::Rook),
            ];
            for file in [0, 1, 2, 5, 6, 7] {
                let wing = if file < 3 {
                    Wing::Queenside
                } else {
                    Wing::Kingside
                };
                for mut digits in 0..3usize.pow(7) {
                    for rank in 1..8 {
                        let target = relative_square(color, file, rank);
                        p.board[target.0 as usize] = options[digits % 3];
                        digits /= 3;
                    }
                    assert_eq!(files(&p, color, wing), scalar_files(&p, color, wing));
                    // Construct maintained tag planes even for these synthetic
                    // single-file patterns. No inventory reads are needed.
                    p.recompute_derived();
                    assert_eq!(plane_files(&p, color, wing), scalar_files(&p, color, wing));
                }
                p.board.fill(Piece::EMPTY);
            }
        }
    }
}
