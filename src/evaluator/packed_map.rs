//! Invert the profile transpose without consulting the board. Each 16-byte
//! group supplies the same band of target bits in all eight planes.
use crate::influence::Influence;

#[inline(always)]
fn gather<T: Copy>(
    mut lanes: [T; 4],
    high: impl Fn(T) -> u16,
    double: impl Fn(T) -> T,
) -> [u64; 8] {
    let mut planes = [0u64; 8];
    for bit in (0..8).rev() {
        planes[bit] = u64::from(high(lanes[0]))
            | (u64::from(high(lanes[1])) << 16)
            | (u64::from(high(lanes[2])) << 32)
            | (u64::from(high(lanes[3])) << 48);
        // The addition wraps independently within each byte.
        lanes = lanes.map(&double);
    }
    planes
}

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
fn row(bytes: &[u8; 64]) -> [u64; 8] {
    use core::arch::wasm32::*;
    // SAFETY: four unaligned reads cover exactly the initialized row.
    // Lane 0 selects the first byte of each group in the resulting mask.
    let lanes = unsafe {
        let start = bytes.as_ptr();
        [
            v128_load(start.cast()),
            v128_load(start.add(16).cast()),
            v128_load(start.add(32).cast()),
            v128_load(start.add(48).cast()),
        ]
    };
    gather(lanes, |v| i8x16_bitmask(v) as u16, |v| i8x16_add(v, v))
}

#[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
fn row(bytes: &[u8; 64]) -> [u64; 8] {
    // Native tests exercise the grouping, bit order and per-byte shifts.
    let lanes: [[u8; 16]; 4] = core::array::from_fn(|i| {
        core::array::from_fn(|j| bytes[i * 16 + j])
    });
    gather(
        lanes,
        |v| v.iter().enumerate().fold(0, |m, (i, &b)| m | (u16::from(b >> 7) << i)),
        |v| v.map(|b| b.wrapping_add(b)),
    )
}

#[inline]
pub(super) fn unpack(map: &Influence) -> [[u64; 8]; 2] {
    [row(&map.profiles[0]), row(&map.profiles[1])]
}

#[test]
fn every_profile_byte_preserves_side_square_and_significance() {
    for base in 0..=255u8 {
        let map = Influence {
            profiles: core::array::from_fn(|side| {
                core::array::from_fn(|sq| base.wrapping_add((67 * side + 37 * sq) as u8))
            }),
        };
        let planes = unpack(&map);
        for side in 0..2 {
            for square in 0..64 {
                for bit in 0..8 {
                    assert_eq!(
                        (planes[side][bit] >> square) & 1,
                        u64::from((map.profiles[side][square] >> bit) & 1),
                    );
                }
            }
        }
    }
}
