//! Prepare both colors' category indices together. The high byte selects
//! the victim and relevant enemy support. The low byte keeps the full own
//! profile, including all borrows on direct visits.
use super::*;

pub(super) type Keys = [u16; 64];
type Table = [u8; 65536];

// For empty and pawn targets, all enemy codes >=64 give category zero.
// On tags 2..=6 a minor capture already forces its category. Neither
// rook nor queen can overcome enemy minor support, so clipping to 16
// is sufficient there. The other capture overrides still apply.
#[cfg(any(test, not(any(
    target_arch = "x86_64",
    all(target_arch = "wasm32", target_feature = "simd128"),
))))]
#[inline]
pub(super) fn key(own: u8, enemy: u8, victim: Piece) -> u16 {
    let tag = victim.0 & 7;
    let row = match tag {
        2..=6 => ((tag + 1) << 5) | enemy.min(16),
        _ => enemy.min(64),
    };
    u16::from_le_bytes([own, row])
}

#[cfg(not(any(
    target_arch = "x86_64",
    all(target_arch = "wasm32", target_feature = "simd128"),
)))]
#[inline]
pub(super) fn prepare(board: &[Piece; 64], map: &Influence) -> [Keys; 2] {
    std::array::from_fn(|s| {
        std::array::from_fn(|t| key(map.profiles[s][t], map.profiles[s ^ 1][t], board[t]))
    })
}

#[cfg(target_arch = "x86_64")]
#[inline]
pub(super) fn prepare(board: &[Piece; 64], map: &Influence) -> [Keys; 2] {
    use std::arch::x86_64::*;
    let mut keys = [[0u16; 64]; 2];
    // SAFETY: x86-64 is little-endian and includes SSE2. Piece is a
    // transparent u8. Each chunk loads 16 initialized bytes per input
    // and writes two consecutive groups of eight u16 per output row.
    // All accesses are unaligned and stay within their respective arrays.
    unsafe {
        for t in (0..64).step_by(16) {
            let tags = _mm_and_si128(
                _mm_loadu_si128(board.as_ptr().add(t).cast()),
                _mm_set1_epi8(7),
            );
            // Each tag has only three bits, so no bits cross the byte
            // boundary. Adding 32 wraps the unused tag 7 back to row 0.
            let shifted = _mm_add_epi8(_mm_slli_epi16::<5>(tags), _mm_set1_epi8(32));
            let base = _mm_and_si128(shifted, _mm_cmpgt_epi8(tags, _mm_set1_epi8(1)));
            let ordinary = _mm_cmpeq_epi8(base, _mm_setzero_si128());
            let cap = _mm_add_epi8(
                _mm_set1_epi8(16),
                _mm_and_si128(ordinary, _mm_set1_epi8(48)),
            );
            let white = _mm_loadu_si128(map.profiles[0].as_ptr().add(t).cast());
            let black = _mm_loadu_si128(map.profiles[1].as_ptr().add(t).cast());
            for (s, own, enemy) in [(0usize, white, black), (1, black, white)] {
                let row = _mm_or_si128(base, _mm_min_epu8(enemy, cap));
                let dst = keys[s].as_mut_ptr().add(t);
                _mm_storeu_si128(dst.cast(), _mm_unpacklo_epi8(own, row));
                _mm_storeu_si128(dst.add(8).cast(), _mm_unpackhi_epi8(own, row));
            }
        }
    }
    keys
}

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
#[inline]
pub(super) fn prepare(board: &[Piece; 64], map: &Influence) -> [Keys; 2] {
    use core::arch::wasm32::*;
    let mut keys = [[0u16; 64]; 2];
    // Low three bits select a victim class. For non-pawn pieces the
    // base is (tag + 1) << 5 and the enemy profile caps at 16. Unused
    // tag 7 takes the ordinary row, exactly as in key().
    let bases = u8x16(0, 0, 96, 128, 160, 192, 224, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    let caps = u8x16(64, 64, 16, 16, 16, 16, 16, 64, 0, 0, 0, 0, 0, 0, 0, 0);
    // SAFETY: Piece is a transparent byte. Each unaligned read takes
    // 16 initialized bytes at offset 0, 16, 32 or 48. Each pair of
    // unaligned stores writes 16 keys in one output row. Wasm is
    // little-endian, so interleave own (low) and row (high) bytes.
    unsafe {
        for t in (0..64).step_by(16) {
            let tags = v128_and(v128_load(board.as_ptr().add(t).cast()), u8x16_splat(7));
            let base = i8x16_swizzle(bases, tags);
            let cap = i8x16_swizzle(caps, tags);
            let white = v128_load(map.profiles[0].as_ptr().add(t).cast());
            let black = v128_load(map.profiles[1].as_ptr().add(t).cast());
            for (s, own, enemy) in [(0usize, white, black), (1, black, white)] {
                let row = v128_or(base, u8x16_min(enemy, cap));
                let lo = i8x16_shuffle::<0,16,1,17,2,18,3,19,4,20,5,21,6,22,7,23>(own, row);
                let hi = i8x16_shuffle::<8,24,9,25,10,26,11,27,12,28,13,29,14,30,15,31>(own, row);
                let dst = keys[s].as_mut_ptr().add(t);
                v128_store(dst.cast(), lo);
                v128_store(dst.add(8).cast(), hi);
            }
        }
    }
    keys
}

// Direct visits share one byte across the three scoring tiers. The
// other byte holds both additional ray outcomes. Each outcome is 0..=3.
const fn table<const DIRECT: bool>() -> Table {
    let mut result = [0; 65536];
    let mut row = 0;
    while row < 256 {
        if row <= 64 || (row >= 96 && row % 32 <= 16) {
            let tag = if row <= 64 { 0 } else { row / 32 - 1 };
            let enemy = if row <= 64 { row } else { row % 32 };
            let minor = MINOR_TARGET[tag][enemy] as usize;
            let rook = ROOK_TARGET[tag][enemy] as usize;
            let queen = QUEEN_TARGET[tag][enemy] as usize;
            let mut own = 0;
            while own < 256 {
                let offset = own << 4;
                result[(row << 8) | own] = if DIRECT {
                    (MINOR_DIRECT[offset | minor] << 4)
                        | (QUEEN_DIRECT[offset | queen] << 2)
                        | ROOK_DIRECT[offset | rook]
                } else {
                    (MINOR_EXTRA[offset | minor] << 2) | ROOK_EXTRA[offset | rook]
                };
                own += 1;
            }
        }
        row += 1;
    }
    result
}

// Store the two direct minor/rook scores explicitly. The other
// three scores form just thirteen distinct triples. A nonzero direct
// queen always has one of the last three additional score pairs.
// Construct and verify the entire mapping at compile time.
const EXTRA: [u8; 16] = [0, 4, 8, 9, 10, 14, 15, 0, 10, 14, 15, 0, 10, 14, 15, 0];
const QUEEN: [u8; 16] = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 2, 2, 2, 0];
static PACKED: Table = {
    let d = table::<true>();
    let e = table::<false>();
    let mut out = [0; 65536];
    let mut i = 0;
    while i < out.len() {
        let queen = (d[i] >> 2) & 3;
        let extra: usize = match e[i] {
            0 => 0,
            4 => 1,
            8 => 2,
            9 => 3,
            10 => 4,
            14 => 5,
            15 => 6,
            _ => panic!("unrecognized additional combination"),
        };
        let id = extra + 4 * (queen as usize);
        assert!(QUEEN[id] == queen && EXTRA[id] == e[i]);
        out[i] = ((d[i] & 48) << 2) | (id as u8) << 2 | (d[i] & 3);
        i += 1;
    }
    out
};

#[inline]
pub(super) fn category_at<const K: usize, const DIRECT: bool>(key: u16) -> u8 {
    let byte = PACKED[key as usize];
    let id = ((byte >> 2) & 15) as usize;
    match (K, DIRECT) {
        (1 | 2, true) => byte >> 6,
        (2, false) => EXTRA[id] >> 2,
        (3, true) => byte & 3,
        (3, false) => EXTRA[id] & 3,
        (4, true) => QUEEN[id],
        _ => unreachable!(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    #[test]
    fn mixed_tag_lanes_match_scalar_keys_across_each_vector_boundary() {
        let mut map = Influence { profiles: [[0; 64]; 2] };
        for salt in 0..=255u8 {
            let board = std::array::from_fn(|t| Piece((t as u8).wrapping_mul(13) ^ salt));
            map.profiles[0] = std::array::from_fn(|t| salt.wrapping_add(3 * t as u8));
            map.profiles[1] = std::array::from_fn(|t| salt.wrapping_sub(4 * t as u8));
            let actual = prepare(&board, &map);
            for s in 0..2 {
                for t in 0..64 {
                    assert_eq!(actual[s][t], key(map.profiles[s][t], map.profiles[s ^ 1][t], board[t]));
                }
            }
        }
    }

    #[test]
    fn prepared_categories_match_all_tags_and_bytes_for_both_colors() {
        let mut map = Influence { profiles: [[0; 64]; 2] };
        for tag in 0u8..8 {
            let board: [Piece; 64] = std::array::from_fn(|t| Piece(((t as u8) << 3) | tag));
            for own in 0u8..=255 {
                map.profiles[0].fill(own);
                for high in 0u8..4 {
                    map.profiles[1] = std::array::from_fn(|i| (high << 6) | i as u8);
                    let keys = prepare(&board, &map);
                    for t in 0..64 {
                        let enemy = map.profiles[1][t];
                        let victim = board[t];
                        let index = keys[0][t];
                        assert_eq!(index, key(own, enemy, victim));
                        assert_eq!(keys[1][t], key(enemy, own, victim));
                        assert_eq!(category_at::<1, true>(index), category::<1, true>(own, enemy, victim));
                        assert_eq!(category_at::<2, true>(index), category::<2, true>(own, enemy, victim));
                        assert_eq!(category_at::<3, true>(index), category::<3, true>(own, enemy, victim));
                        assert_eq!(category_at::<4, true>(index), category::<4, true>(own, enemy, victim));
                        assert_eq!(category_at::<2, false>(index), category::<2, false>(own, enemy, victim));
                        assert_eq!(category_at::<3, false>(index), category::<3, false>(own, enemy, victim));
                    }
                }
            }
        }
    }
}
