//! Private coherent-placement producer using the maintained placement planes.
//! No cache, parent map, persistent state, relation queries or changed byte format.
use super::Influence;
use crate::attacks::{influence_knight_targets, influence_king_targets};
#[cfg(test)]
use crate::attacks::influence_rays;
use crate::geometry::DIRECTIONS;
use crate::position::Position;
use crate::types::{Color, Square};
#[cfg(all(test, target_arch = "x86_64"))]
use std::arch::x86_64::{_mm_cvtsi64_si128, _mm_storeu_si128,
    _mm_unpacklo_epi8, _mm_unpacklo_epi16, _mm_unpackhi_epi16,
    _mm_unpacklo_epi32, _mm_unpackhi_epi32};
#[cfg(all(test, target_arch = "x86_64"))]
use std::arch::x86_64::{__m128i, _mm_add_epi8, _mm_loadu_si128, _mm_or_si128,
    _mm_set_epi64x, _mm_slli_epi16};

// Geometry and profile byte addition are independent of chronology. Use
// the same placement planes to enumerate sources and trace their rays.
#[inline]
fn take_source(bits: &mut u64) -> Square {
    debug_assert_ne!(*bits, 0);
    let source = bits.trailing_zeros();
    *bits &= *bits - 1;
    Square(source as u8)
}

// Each pawn contributes bit 6 at up to two targets. Each shift visits its
// targets at most once, so XOR and AND are the sum and carry planes.
#[inline]
fn pawn_planes(pawns: u64, side: Color) -> (u64, u64) {
    let left = pawns & 0xfefe_fefe_fefe_fefe;
    let right = pawns & 0x7f7f_7f7f_7f7f_7f7f;
    let (a, b) = match side {
        Color::White => (left << 7, right << 9),
        Color::Black => (left >> 9, right >> 7),
    };
    (a ^ b, a & b)
}

pub(super) fn build(position: &Position) -> Influence {
    build_with_planes(position, None)
}

// The optional output contains the bits of the final wrapping bytes.
// Save before the portable transpose mutates the plane words.
pub(crate) fn build_with_planes(
    position: &Position, mut profiles: Option<&mut [[u64; 8]; 2]>,
) -> Influence {
    let mut result = Influence { profiles: [[0; 64]; 2] };
    let planes = position.attack_planes();
    let [a, b, c, black] = *planes;
    let pieces = [!black, black];
    for side in [Color::White, Color::Black] {
        let own = pieces[side.index()];
        let mut kings = own & !a & b & c;
        let mut knights = own & !a & b & !c;
        let mut bishops = own & a & b & !c;
        let mut rooks = own & !a & !b & c;
        let mut queens = own & a & !b & c;
        let pawns = own & a & !b & !c;
        let (one, two) = pawn_planes(pawns, side);
        // One contribution of weight 1 per king and one of weight 16
        // per knight. Compute the usual one-king / up-to-two-knight
        // cases without propagating through any other planes.
        let king = if kings == 0 { 0 } else { influence_king_targets(take_source(&mut kings)) };
        let mut minor = 0;
        let mut twice = 0;
        if knights != 0 {
            minor = influence_knight_targets(take_source(&mut knights));
            if knights != 0 {
                let second = influence_knight_targets(take_source(&mut knights));
                twice = minor & second;
                minor ^= second;
            }
        }
        let mut sums = BitSums { planes: [king, 0, 0, 0, minor, twice, one, two] };
        // At most one bishop on each square color makes the two
        // bishop masks disjoint, even on a forward pawn extension.
        const DARK: u64 = 0xaa55_aa55_aa55_aa55;
        let extra = kings != 0 || knights != 0
            || queens.count_ones() > 1 || rooks.count_ones() > 2
            || (bishops & DARK).count_ones() > 1 || (bishops & !DARK).count_ones() > 1;
        if extra {
            add_rest(&mut sums, planes, side, [kings, knights, bishops, rooks, queens]);
        } else {
            // With the queen opaque, each B/R produces just the
            // full-weight prefix (including the queen herself). Detect
            // batteries from the queen once instead of once per slider.
            let enemy_kings = !own & !a & b & c;
            let blocked = (a | b | c) & !enemy_kings;
            let diag = blocked & !bishops;
            let straight = blocked & !rooks;
            let bishop_sources = bishops;
            let rook_sources = rooks;
            while bishops != 0 {
                let source = take_source(&mut bishops);
                let (targets, lines) = crate::attacks::visibility::diagonals(source, diag);
                let normal = extended(targets, lines, pawns, side);
                // At most two knights and one bishop per target.
                sums.planes[5] |= sums.planes[4] & normal;
                sums.planes[4] ^= normal;
            }
            while rooks != 0 {
                let source = take_source(&mut rooks);
                let normal = crate::attacks::visibility::orthogonals(source, straight, straight);
                sums.planes[3] |= sums.planes[2] & normal;
                sums.planes[2] ^= normal;
            }
            let (queen, weak, double) = if queens == 0 { (0, 0, 0) } else {
                let q = take_source(&mut queens);
                let (targets, lines) = crate::attacks::visibility::diagonals(q, diag);
                let cross = crate::attacks::visibility::orthogonals(q, straight, straight);
                // Before extending through a pawn visibility is symmetric.
                // A queen reached only as a pawn's extra target has no
                // suffix, so such a battery must not be counted.
                let mut sources = (targets & bishop_sources) | (cross & rook_sources);
                let queen = cross | extended(targets, lines, pawns, side);
                let mut weak = 0;
                let mut double = 0;
                while sources != 0 {
                    let from = take_source(&mut sources);
                    // Beyond the queen both rays have identical transparency,
                    // stops and pawn extension. At most two suffixes can
                    // overlap, since only one bishop can align with q.
                    let suffix = BEYOND[from.0 as usize][q.0 as usize];
                    double |= weak & suffix;
                    weak ^= suffix;
                }
                debug_assert_eq!(weak & double, 0);
                (queen, weak & queen, double & queen)
            };
            let carry = double | (king & weak);
            sums.planes[0] = king ^ weak;
            sums.planes[1] = queen ^ carry;
            // Every carry met a queen above. At most two normal rooks
            // plus this one additional unit enter the rook digit.
            sums.planes[3] |= sums.planes[2] & carry;
            sums.planes[2] ^= carry;
        }
        if let Some(rows) = profiles.as_mut() {
            rows[side.index()] = sums.planes;
        }
        sums.store(&mut result.profiles[side.index()]);
    }
    result
}

#[cold]
#[inline(never)]
fn add_rest(
    sums: &mut BitSums,
    planes: &[u64; 4],
    side: Color,
    [mut kings, mut knights, mut bishops, mut rooks, mut queens]: [u64; 5],
) {
    while kings != 0 {
        sums.add::<0>(influence_king_targets(take_source(&mut kings)));
    }
    while knights != 0 {
        sums.add::<4>(influence_knight_targets(take_source(&mut knights)));
    }
    while bishops != 0 {
        let (normal, weak) = slider_masks::<2>(planes, side, take_source(&mut bishops));
        sums.add_slider::<4>(normal, weak);
    }
    while rooks != 0 {
        let (normal, weak) = slider_masks::<3>(planes, side, take_source(&mut rooks));
        sums.add_slider::<2>(normal, weak);
    }
    while queens != 0 {
        let (normal, weak) = slider_masks::<4>(planes, side, take_source(&mut queens));
        sums.add_slider::<1>(normal, weak);
    }
}

#[test]
fn pawn_lanes_match_singletons_and_pairs() {
    for side in [Color::White, Color::Black] {
        for i in 0..64 {
            let left = crate::attacks::influence_pawn_targets(side, Square(i));
            assert_eq!(pawn_planes(1 << i, side), (left, 0));
            for j in i+1..64 {
                let right = crate::attacks::influence_pawn_targets(side, Square(j));
                assert_eq!(pawn_planes((1 << i) | (1 << j), side), (left ^ right, left & right));
            }
        }
    }
}
// Each rank helper result is one byte; the complete static table is 2 KiB.
const fn rank_pair_table() -> [[u8; 256]; 8] {
    let mut table = [[0u8; 256]; 8];
    let mut source = 0;
    while source < 8 {
        let mut occupied = 0;
        while occupied < 256 {
            let mut attacks = 0;
            let mut file = source as i32 + 1;
            while file < 8 {
                let bit = 1u8 << file as u32;
                attacks |= bit;
                if occupied & bit as usize != 0 { break; }
                file += 1;
            }
            file = source as i32 - 1;
            while file >= 0 {
                let bit = 1u8 << file as u32;
                attacks |= bit;
                if occupied & bit as usize != 0 { break; }
                file -= 1;
            }
            table[source][occupied] = attacks;
            occupied += 1;
        }
        source += 1;
    }
    table
}
static RANK_PAIR_ATTACKS: [[u8; 256]; 8] = rank_pair_table();

/// The first ray has strictly increasing square indices. Both masks
/// exclude the source. Include the first occupied square in each direction.
#[inline]
pub(crate) fn paired_attacks(
    blockers: u64, source: Square, increasing: u64, decreasing: u64, horizontal: bool,
) -> u64 {
    // WASM has no scalar byte-reversal instruction. Use the two
    // directional masks directly and avoid a separate rank table.
    if cfg!(target_arch = "wasm32") {
        return crate::attacks::line(blockers, increasing, decreasing);
    }
    if horizontal {
        let shift = (source.0 & 56) as u32;
        let occupied = (blockers >> shift) as u8;
        return u64::from(RANK_PAIR_ATTACKS[source.file() as usize][occupied as usize]) << shift;
    }
    let line = increasing | decreasing;
    // line excludes source. In each ordering, subtracting its one-hot bit
    // borrows through *and including* the nearest opaque square. XOR the
    // two results to cancel all unaffected bits and the doubled source.
    let source_bit = 1u64 << source.0;
    let occupied = blockers & line;
    let forward = occupied.wrapping_sub(source_bit);
    let backward = occupied.swap_bytes().wrapping_sub(source_bit.swap_bytes());
    (forward ^ backward.swap_bytes()) & line
}

// Only consulted when a friendly queen is reached. Each entry is the ray
// strictly beyond a given on-line square from this source, stopping at edges.
static BEYOND: [[u64; 64]; 64] = {
    let mut result = [[0; 64]; 64];
    let mut source = 0;
    while source < 64 {
        let mut direction = 0;
        while direction < 8 {
            let (df, dr) = DIRECTIONS[direction];
            let mut cursor = Square(source as u8);
            while let Some(next) = cursor.offset(df, dr) {
                let mut extra = next;
                while let Some(rest) = extra.offset(df, dr) {
                    result[source][next.0 as usize] |= 1u64 << rest.0;
                    extra = rest;
                }
                cursor = next;
            }
            direction += 1;
        }
        source += 1;
    }
    result
};

#[inline(always)]
fn extended(visited: u64, lines: u64, pawns: u64, side: Color) -> u64 {
    // Shift both ways and clip to the diagonals. A step parallel
    // to the other axis misses both lines. Wrapped file steps change
    // square color. An inward step reaches a visited bit or the origin.
    let stops = visited & pawns;
    let extra = match side {
        Color::White => (stops << 7) | (stops << 9),
        Color::Black => (stops >> 7) | (stops >> 9),
    };
    visited | (extra & lines)
}

/// For one source, original and weakened targets are disjoint. Different
/// sources must still be emitted separately to retain contribution multiplicity.
#[inline]
pub(super) fn slider_masks<const KIND: usize>(planes: &[u64; 4], side: Color,
    source: Square) -> (u64, u64) {
    let own = if side == Color::Black { planes[3] } else { !planes[3] };
    let occupied = planes[0] | planes[1] | planes[2];
    let queens = planes[0] & !planes[1] & planes[2] & own;
    let pawns = planes[0] & !planes[1] & !planes[2] & own;
    let rooks = !planes[0] & !planes[1] & planes[2] & own;
    let bishops = planes[0] & planes[1] & !planes[2] & own;
    let enemy_kings = !planes[0] & planes[1] & planes[2] & !own;
    assert!((2..=4).contains(&KIND), "not an influence slider");
    let common = occupied & !(queens | enemy_kings);
    let mut all = 0;
    if KIND != 3 {
        let (visited, lines) = crate::attacks::visibility::diagonals(source, common & !bishops);
        all = extended(visited, lines, pawns, side);
    }
    if KIND != 2 {
        let opaque = common & !rooks;
        all |= crate::attacks::visibility::orthogonals(source, opaque, opaque);
    }
    // Every square beyond the first reached queen per ray weakens.
    // Later queens on that ray only contribute subsets of the same mask.
    let mut hits = all & queens;
    let mut weak = 0;
    while hits != 0 {
        weak |= BEYOND[source.0 as usize][hits.trailing_zeros() as usize];
        hits &= hits - 1;
    }
    (all & !weak, all & weak)
}


#[test]
fn union_extension_matches_paired_pawn_stops_on_raw_planes() {
    // Occupants may be dense and tags need not name admitted placements.
    // The original per-line extension distinguishes the two diagonals.
    let mut state = 0x2cca_05a9_c084_2c33u64;
    let mut draw = || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state
    };
    for sq in 0..64 {
        let source = Square(sq);
        let (r, _) = influence_rays(source);
        for side in [Color::White, Color::Black] {
            for sample in 0..192 {
                let planes = if sample < 64 {
                    [1 << sample, 0, 0, if side == Color::Black { !0 } else { 0 }]
                } else {
                    [draw(), draw(), draw(), draw()]
                };
                let [a, b, c, black] = planes;
                let own = if side == Color::White { !black } else { black };
                let queens = own & a & !b & c;
                let pawns = own & a & !b & !c;
                let transparent = queens | (own & a & b & !c) | (!own & !a & b & c);
                let opaque = (a | b | c) & !transparent;
                let mut reached = 0;
                for (i, shift) in [(0, 9), (2, 7)] {
                    let axis = paired_attacks(opaque, source, r[i], r[i + 1], false);
                    let hit = axis & pawns;
                    let added = if side == Color::White { hit << shift } else { hit >> shift };
                    reached |= axis | (added & (r[i] | r[i + 1]));
                }
                let mut hits = reached & queens;
                let mut weak = 0;
                while hits != 0 {
                    weak |= BEYOND[sq as usize][hits.trailing_zeros() as usize];
                    hits &= hits - 1;
                }
                assert_eq!(slider_masks::<2>(&planes, side, source),
                           (reached & !weak, reached & weak));
            }
        }
    }
}

/// Plane b contains bit b of every target's wrapping byte. This is invocation-local.
struct BitSums { planes: [u64; 8] }
impl BitSums {
    #[inline]
    fn add<const SHIFT: usize>(&mut self, mut carry: u64) {
        debug_assert!(SHIFT < 8);
        for bit in SHIFT..7 {
            let old = self.planes[bit];
            self.planes[bit] = old ^ carry;
            carry &= old;
        }
        self.planes[7] ^= carry; // Modulo256: discard the final outgoing carry.
    }
    #[inline]
    fn add_slider<const SHIFT: usize>(&mut self, normal: u64, weak: u64) {
        debug_assert!(SHIFT > 0 && SHIFT < 8);
        debug_assert_eq!(normal & weak, 0);
        if weak == 0 {
            self.add::<SHIFT>(normal);
        } else {
            let mut carry = weak;
            for bit in 0..SHIFT {
                let old = self.planes[bit];
                self.planes[bit] = old ^ carry;
                carry &= old;
            }
            // Carry is a subset of weak, so cannot overlap normal at SHIFT.
            self.add::<SHIFT>(carry | normal);
        }
    }
    /// Exchange plane bits 2 and 1 on adjacent pairs, then interleave
    /// planes of like parity before exchanging bit 0. Within each 64-bit
    /// lane the masks exclude any bits shifted through the edge of a byte.
    #[cfg(target_arch = "x86_64")]
    #[inline]
    fn store_paired(&self, bytes: &mut [u8; 64]) {
        use std::arch::x86_64::*;
        // SAFETY: x86-64 provides SSE2. The four loads and stores span
        // exactly 8 plane words and 64 profile bytes. No alignment needed.
        unsafe {
            #[inline]
            unsafe fn exchange<const SHIFT: i32>(lo: __m128i, hi: __m128i, m: i8)
                -> (__m128i, __m128i) {
                let t = _mm_and_si128(_mm_xor_si128(_mm_srli_epi64::<SHIFT>(lo), hi),
                                      _mm_set1_epi8(m));
                (_mm_xor_si128(lo, _mm_slli_epi64::<SHIFT>(t)), _mm_xor_si128(hi, t))
            }
            let src = self.planes.as_ptr();
            let a = _mm_loadu_si128(src.cast());
            let b = _mm_loadu_si128(src.add(2).cast());
            let c = _mm_loadu_si128(src.add(4).cast());
            let d = _mm_loadu_si128(src.add(6).cast());
            let (a, c) = exchange::<4>(a, c, 0x0f);
            let (b, d) = exchange::<4>(b, d, 0x0f);
            let (a, b) = exchange::<2>(a, b, 0x33);
            let (c, d) = exchange::<2>(c, d, 0x33);
            let (a, b) = exchange::<1>(_mm_unpacklo_epi8(a, b), _mm_unpackhi_epi8(a, b), 0x55);
            let (c, d) = exchange::<1>(_mm_unpacklo_epi8(c, d), _mm_unpackhi_epi8(c, d), 0x55);
            // The words are now [0,2], [1,3], [4,6], [5,7] per rank.
            let ab0 = _mm_unpacklo_epi8(a, b);
            let ab1 = _mm_unpackhi_epi8(a, b);
            let cd0 = _mm_unpacklo_epi8(c, d);
            let cd1 = _mm_unpackhi_epi8(c, d);
            let dest = bytes.as_mut_ptr();
            _mm_storeu_si128(dest.cast(), _mm_unpacklo_epi32(ab0, cd0));
            _mm_storeu_si128(dest.add(16).cast(), _mm_unpackhi_epi32(ab0, cd0));
            _mm_storeu_si128(dest.add(32).cast(), _mm_unpacklo_epi32(ab1, cd1));
            _mm_storeu_si128(dest.add(48).cast(), _mm_unpackhi_epi32(ab1, cd1));
        }
    }

    // Parallel bit transpose. Exchange the high two plane-index bits
    // with target-within-byte bits, interleave adjacent planes, then
    // exchange the final bit. The ranks stay in increasing order.
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    #[inline]
    fn store_paired(&self, bytes: &mut [u8; 64]) {
        use core::arch::wasm32::*;
        #[inline]
        fn exchange<const SHIFT: u32>(lo: v128, hi: v128, mask: u8) -> (v128, v128) {
            // The masks also remove any bits shifted over byte boundaries.
            let t = v128_and(v128_xor(u64x2_shr(lo, SHIFT), hi), u8x16_splat(mask));
            (v128_xor(lo, i64x2_shl(t, SHIFT)), v128_xor(hi, t))
        }
        #[inline]
        fn interleave(a: v128, b: v128) -> (v128, v128) {
            (
                i8x16_shuffle::<0,16,1,17,2,18,3,19,4,20,5,21,6,22,7,23>(a, b),
                i8x16_shuffle::<8,24,9,25,10,26,11,27,12,28,13,29,14,30,15,31>(a, b),
            )
        }
        // SAFETY: Wasm is little-endian. Four unaligned 16-byte loads
        // span eight initialized u64 planes, two per read. Four unaligned
        // stores cover the output exactly, in consecutive 16-byte blocks.
        unsafe {
            let src = self.planes.as_ptr();
            let a = v128_load(src.cast());
            let b = v128_load(src.add(2).cast());
            let c = v128_load(src.add(4).cast());
            let d = v128_load(src.add(6).cast());
            let (a, c) = exchange::<4>(a, c, 0x0f);
            let (b, d) = exchange::<4>(b, d, 0x0f);
            let (a, b) = exchange::<2>(a, b, 0x33);
            let (c, d) = exchange::<2>(c, d, 0x33);
            let (even, odd) = interleave(a, b);
            let (a, b) = exchange::<1>(even, odd, 0x55);
            let (even, odd) = interleave(c, d);
            let (c, d) = exchange::<1>(even, odd, 0x55);
            let (ab0, ab1) = interleave(a, b);
            let (cd0, cd1) = interleave(c, d);
            let dest = bytes.as_mut_ptr();
            v128_store(dest.cast(), i32x4_shuffle::<0,4,1,5>(ab0, cd0));
            v128_store(dest.add(16).cast(), i32x4_shuffle::<2,6,3,7>(ab0, cd0));
            v128_store(dest.add(32).cast(), i32x4_shuffle::<0,4,1,5>(ab1, cd1));
            v128_store(dest.add(48).cast(), i32x4_shuffle::<2,6,3,7>(ab1, cd1));
        }
    }

    #[inline]
    fn store(&mut self, bytes: &mut [u8; 64]) {
        #[cfg(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))]
        self.store_paired(bytes);
        #[cfg(all(test, any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
        {
            let mut check = [0; 64];
            self.store_scalar(&mut check);
            assert_eq!(bytes, &check);
        }
        #[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
        self.store_scalar(bytes);
    }

    #[cfg(any(test, not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))))]
    #[inline]
    fn swap<const I: usize, const J: usize, const SHIFT: u32>(&mut self, mask: u64) {
        let t = ((self.planes[I] >> SHIFT) ^ self.planes[J]) & mask;
        self.planes[J] ^= t;
        self.planes[I] ^= t << SHIFT;
    }
    #[cfg(any(test, not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128")))))]
    #[inline]
    fn store_scalar(&mut self, bytes: &mut [u8; 64]) {
        // Transpose eight8x8 bit tiles in parallel: plane-index bits exchange
        // with target-within-byte bits. No second counter array is staged.
        self.swap::<0,4,4>(0x0f0f_0f0f_0f0f_0f0f);
        self.swap::<1,5,4>(0x0f0f_0f0f_0f0f_0f0f);
        self.swap::<2,6,4>(0x0f0f_0f0f_0f0f_0f0f);
        self.swap::<3,7,4>(0x0f0f_0f0f_0f0f_0f0f);
        self.swap::<0,2,2>(0x3333_3333_3333_3333);
        self.swap::<1,3,2>(0x3333_3333_3333_3333);
        self.swap::<4,6,2>(0x3333_3333_3333_3333);
        self.swap::<5,7,2>(0x3333_3333_3333_3333);
        self.swap::<0,1,1>(0x5555_5555_5555_5555);
        self.swap::<2,3,1>(0x5555_5555_5555_5555);
        self.swap::<4,5,1>(0x5555_5555_5555_5555);
        self.swap::<6,7,1>(0x5555_5555_5555_5555);
        // Word j now contains bytes for targets j,j+8,...,j+56. Transpose this
        // byte matrix with baseline SSE2, yielding contiguous targets0..63.
        // SAFETY: x86-64 guarantees SSE2. Four unaligned16B stores cover exactly
        // the initialized64B destination. cvtsi64 only transfers raw64 bits.
        #[cfg(target_arch = "x86_64")]
        unsafe {
            let a = _mm_unpacklo_epi8(_mm_cvtsi64_si128(self.planes[0] as i64), _mm_cvtsi64_si128(self.planes[1] as i64));
            let b = _mm_unpacklo_epi8(_mm_cvtsi64_si128(self.planes[2] as i64), _mm_cvtsi64_si128(self.planes[3] as i64));
            let c = _mm_unpacklo_epi8(_mm_cvtsi64_si128(self.planes[4] as i64), _mm_cvtsi64_si128(self.planes[5] as i64));
            let d = _mm_unpacklo_epi8(_mm_cvtsi64_si128(self.planes[6] as i64), _mm_cvtsi64_si128(self.planes[7] as i64));
            let ab0 = _mm_unpacklo_epi16(a, b);
            let ab1 = _mm_unpackhi_epi16(a, b);
            let cd0 = _mm_unpacklo_epi16(c, d);
            let cd1 = _mm_unpackhi_epi16(c, d);
            _mm_storeu_si128(bytes.as_mut_ptr().cast(), _mm_unpacklo_epi32(ab0, cd0));
            _mm_storeu_si128(bytes.as_mut_ptr().add(16).cast(), _mm_unpackhi_epi32(ab0, cd0));
            _mm_storeu_si128(bytes.as_mut_ptr().add(32).cast(), _mm_unpacklo_epi32(ab1, cd1));
            _mm_storeu_si128(bytes.as_mut_ptr().add(48).cast(), _mm_unpackhi_epi32(ab1, cd1));
        }
        #[cfg(not(target_arch = "x86_64"))]
        for (target, byte) in bytes.iter_mut().enumerate() {
            *byte = (self.planes[target % 8] >> (8 * (target / 8))) as u8;
        }
        #[cfg(all(test, target_arch = "x86_64"))]
        for (target, &byte) in bytes.iter().enumerate() {
            assert_eq!(byte, (self.planes[target % 8] >> (8 * (target / 8))) as u8,
                "portable transpose target {target}");
        }
    }
}

#[cfg(test)]
pub(super) fn bitplanes_for_test(planes: [u64; 8]) -> [u8; 64] {
    let mut sums = BitSums { planes };
    let mut result = [0; 64];
    sums.store(&mut result);
    result
}
#[cfg(test)]
pub(super) fn bits_sources_for_test(previous: [u8; 64], sources: &[(usize, u64, u64)]) -> [u8; 64] {
    let mut sums = BitSums { planes: [0; 8] };
    for (target, byte) in previous.into_iter().enumerate() {
        for bit in 0..8 { sums.planes[bit] |= u64::from((byte >> bit) & 1) << target; }
    }
    for &(shift, normal, weak) in sources {
        match shift {
            0 => { assert_eq!(weak, 0); sums.add::<0>(normal); },
            1 => sums.add_slider::<1>(normal, weak),
            2 => sums.add_slider::<2>(normal, weak),
            4 => sums.add_slider::<4>(normal, weak),
            6 => { assert_eq!(weak, 0); sums.add::<6>(normal); },
            _ => panic!("unsupported test contribution"),
        }
    }
    let mut result = [0; 64];
    sums.store(&mut result);
    result
}

// Exactly 256 * 8 = 2048 immutable bytes. Little-endian byte lane i represents
// bit i. The only consumers use x86-64 baseline SSE2; no feature dispatch.
#[cfg(all(test, target_arch = "x86_64"))]
const fn expansion_table() -> [u64; 256] {
    let mut result = [0u64; 256];
    let mut pattern = 0;
    while pattern < 256 {
        let mut lane = 0;
        while lane < 8 {
            result[pattern] |= (((pattern >> lane) & 1) as u64) << (8 * lane);
            lane += 1;
        }
        pattern += 1;
    }
    result
}
#[cfg(all(test, target_arch = "x86_64"))]
static EXPANSION: [u64; 256] = expansion_table();

#[cfg(all(test, target_arch = "x86_64"))]
struct ColorSums { chunks: [__m128i; 4] }
#[cfg(all(test, target_arch = "x86_64"))]
impl ColorSums {
    #[inline]
    fn load(bytes: &[u8; 64]) -> Self {
        // SAFETY: x86-64 supplies SSE2. Four unaligned16B reads cover exactly
        // this64B array; no reference alignment or initialization is assumed.
        unsafe { Self { chunks: [
            _mm_loadu_si128(bytes.as_ptr().cast()),
            _mm_loadu_si128(bytes.as_ptr().add(16).cast()),
            _mm_loadu_si128(bytes.as_ptr().add(32).cast()),
            _mm_loadu_si128(bytes.as_ptr().add(48).cast()),
        ] } }
    }
    #[inline]
    fn store(&self, bytes: &mut [u8; 64]) {
        // SAFETY: the same four disjoint16B ranges are writable within bytes.
        unsafe { for i in 0..4 {
            _mm_storeu_si128(bytes.as_mut_ptr().add(16 * i).cast(), self.chunks[i]);
        } }
    }
    #[inline]
    fn add<const SHIFT: i32>(&mut self, normal: u64, weak: u64) {
        debug_assert_eq!(normal & weak, 0);
        debug_assert!((0..=6).contains(&SHIFT));
        // SAFETY: baseline SSE2; table indices are masked to bytes. Expanded
        // byte values0/1 shifted at most6 cannot carry into adjacent bytes,
        // even though slli operates on16-bit lanes. paddb wraps each byte.
        unsafe {
            if weak == 0 {
                for i in 0..4 {
                    let add = _mm_slli_epi16::<SHIFT>(expand((normal >> (16 * i)) as u16));
                    self.chunks[i] = _mm_add_epi8(self.chunks[i], add);
                }
            } else {
                for i in 0..4 {
                    let original = _mm_slli_epi16::<SHIFT>(expand((normal >> (16 * i)) as u16));
                    let add = _mm_or_si128(original, expand((weak >> (16 * i)) as u16));
                    self.chunks[i] = _mm_add_epi8(self.chunks[i], add);
                }
            }
        }
    }
}
#[cfg(all(test, target_arch = "x86_64"))]
#[inline]
unsafe fn expand(bits: u16) -> __m128i {
    // Both scalar table loads are in bounds; low8 squares precede high8.
    _mm_set_epi64x(EXPANSION[(bits >> 8) as usize] as i64,
        EXPANSION[(bits & 255) as usize] as i64)
}

#[cfg(all(test, target_arch = "x86_64"))]
pub(super) fn emit_for_test<const SHIFT: i32>(previous: [u8; 64], normal: u64,
    weak: u64) -> [u8; 64] {
    let mut bytes = previous;
    let mut sums = ColorSums::load(&bytes);
    sums.add::<SHIFT>(normal, weak);
    sums.store(&mut bytes);
    bytes
}
#[cfg(test)]
#[path = "paired_tests.rs"]
mod paired_tests;
