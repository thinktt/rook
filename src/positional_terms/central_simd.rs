//! Each vector covers two central ranks for both colors. Pair equal
//! weights before widening and multiplying, preserving both sums exactly.
use super::Influence;
use core::arch::wasm32::*;

#[inline(always)]
fn magnitude(d: v128) -> v128 {
    // 0..7 keep their indices, 8..15 stay at 7, 16..23 become
    // 8..15. The largest index is 247, so no byte wraps.
    let index = i8x16_add(
        u8x16_min(d, u8x16_splat(7)),
        u8x16_sub_sat(d, u8x16_splat(15)),
    );
    let curve = u8x16(
        0, 90, 115, 130, 141, 148, 154, 160, 179, 183, 185, 186, 192, 195, 197, 199,
    );
    let tail = v128_bitselect(
        u8x16_splat(225), u8x16_splat(203), u8x16_gt(d, u8x16_splat(63)),
    );
    v128_bitselect(tail, i8x16_swizzle(curve, index), u8x16_gt(d, u8x16_splat(23)))
}

#[inline(always)]
fn rows<const START: usize>(map: &Influence, weights: v128) -> v128 {
    const { assert!(START <= 48) };
    // SAFETY: START is c2, c4 or c6. Each unaligned 16-byte read
    // lies wholly within one initialized 64-byte profile.
    let (white, black) = unsafe {
        (
            v128_load(map.profiles[0].as_ptr().add(START).cast()),
            v128_load(map.profiles[1].as_ptr().add(START).cast()),
        )
    };
    // c,f,d,e order puts like weights together for each rank.
    let both = i8x16_shuffle::<0, 3, 1, 2, 8, 11, 9, 10, 16, 19, 17, 18, 24, 27, 25, 26>(white, black);
    let reversed = i64x2_shuffle::<1, 0>(both, both);
    let positive = u8x16_sub_sat(both, reversed);
    let pairs = i16x8_extadd_pairwise_u8x16(magnitude(positive));
    // The pair sums <= 450 are also valid signed halfwords. Dot
    // products yield [White first, White second, Black first, Black second].
    i32x4_dot_i16x8(pairs, weights)
}

#[inline]
pub(super) fn sums(map: &Influence) -> [u32; 2] {
    // Half weights, as in the scalar kernel. A total is at most 45,900.
    let a = rows::<10>(map, i16x8(4, 6, 6, 8, 4, 6, 6, 8));
    let b = rows::<26>(map, i16x8(10, 17, 10, 17, 10, 17, 10, 17));
    let c = rows::<42>(map, i16x8(6, 8, 4, 6, 6, 8, 4, 6));
    let columns = i32x4_add(i32x4_add(a, b), c);
    let sums = i32x4_add(columns, i32x4_shuffle::<1, 0, 3, 2>(columns, columns));
    [u32x4_extract_lane::<0>(sums), u32x4_extract_lane::<2>(sums)]
}

#[cfg(test)]
#[test]
fn all_ordered_profile_bytes_in_every_central_lane_before_rounding() {
    let mut map = Influence { profiles: [[0; 64]; 2] };
    for side in 0..2 {
        map.profiles[side].fill(255);
        let mut expected = [0; 2];
        expected[side] = 45_900;
        assert_eq!(sums(&map), expected);
        map.profiles[side].fill(0);
    }
    // Each lane sees every ordered pair. Different offsets exercise
    // the shuffle, unsigned comparisons and distinct rank/file weights.
    for x in 0..=255u8 {
        for y in 0..=255u8 {
            for t in 0..64 {
                map.profiles[0][t] = x.wrapping_add((t as u8).wrapping_mul(59));
                map.profiles[1][t] = y.wrapping_sub((t as u8).wrapping_mul(13));
            }
            assert_eq!(sums(&map), super::packed_central(&map), "{x} {y}");
        }
    }
}
