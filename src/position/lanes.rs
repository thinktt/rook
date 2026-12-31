//! Each chronological inventory fits in a single 128-bit vector. No alignment
//! requirement. A square appears exactly once among live entries, followed
//! by a tail of NO_SQUARE bytes.
use super::{Square, NO_SQUARE};
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;
#[cfg(target_arch = "wasm32")]
use std::arch::wasm32::*;

#[cfg(target_arch = "x86_64")]
#[inline(always)]
pub(super) fn locate(items: &[Square; 16], from: Square) -> usize {
    // SAFETY: Square is a transparent byte and all 16 lanes are initialized.
    let mask = unsafe {
        let v = _mm_loadu_si128(items.as_ptr().cast());
        _mm_movemask_epi8(_mm_cmpeq_epi8(v, _mm_set1_epi8(from.0 as i8))) as u32
    };
    mask.trailing_zeros() as usize
}

#[cfg(target_arch = "x86_64")]
#[inline(always)]
pub(super) fn remove(items: &mut [Square; 16], from: Square) {
    // SAFETY: Both unaligned accesses cover exactly the borrowed array. All
    // byte values are representable as Square. SSE2 is baseline for x86-64.
    unsafe {
        let v = _mm_loadu_si128(items.as_ptr().cast());
        let eq = _mm_cmpeq_epi8(v, _mm_set1_epi8(from.0 as i8));
        let i = _mm_movemask_epi8(eq).trailing_zeros() as i8;
        debug_assert!(i < 16);
        let indices = _mm_setr_epi8(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
        let prefix = _mm_cmpgt_epi8(_mm_set1_epi8(i), indices);
        let shifted = _mm_or_si128(
            _mm_srli_si128::<1>(v),
            _mm_set_epi32((NO_SQUARE as i32) << 24, 0, 0, 0),
        );
        let result = _mm_or_si128(_mm_and_si128(prefix, v), _mm_andnot_si128(prefix, shifted));
        _mm_storeu_si128(items.as_mut_ptr().cast(), result);
    }
}

#[cfg(target_arch = "wasm32")]
#[inline(always)]
pub(super) fn locate(items: &[Square; 16], from: Square) -> usize {
    // SAFETY: the enclosing module requires simd128. Square is a transparent
    // byte. This unaligned load reads exactly the initialized array.
    let v = unsafe { v128_load(items.as_ptr().cast()) };
    let matches = i8x16_eq(v, i8x16_splat(from.0 as i8));
    // A full list has no sentinel. Widen before counting to match SSE2.
    u32::from(i8x16_bitmask(matches)).trailing_zeros() as usize
}

#[cfg(target_arch = "wasm32")]
#[inline(always)]
pub(super) fn remove(items: &mut [Square; 16], from: Square) {
    // SAFETY: load and store are unaligned accesses to precisely these 16
    // initialized transparent bytes. The mutable borrow is exclusive.
    let v = unsafe { v128_load(items.as_ptr().cast()) };
    let matches = i8x16_eq(v, i8x16_splat(from.0 as i8));
    let i = u32::from(i8x16_bitmask(matches)).trailing_zeros();
    debug_assert!(i < 16);
    let lanes = i8x16(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
    let prefix = i8x16_lt(lanes, i8x16_splat(i as i8));
    let shifted = i8x16_shuffle::<1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16>(
        v, i8x16_splat(NO_SQUARE as i8),
    );
    let result = v128_bitselect(v, shifted, prefix);
    unsafe { v128_store(items.as_mut_ptr().cast(), result) };
}

#[test]
fn stable_deletion_preserves_all_prefix_and_tail_lengths() {
    for len in 1..=16 {
        for index in 0..len {
            let mut a = [Square(NO_SQUARE); 16];
            for (i, element) in a[..len].iter_mut().enumerate() {
                *element = Square(((i * 31 + len) & 63) as u8);
            }
            assert_eq!(locate(&a, Square(NO_SQUARE)).min(16), len);
            let mut expected = a;
            let from = a[index];
            expected.copy_within(index + 1..len, index);
            expected[len - 1] = Square(NO_SQUARE);
            assert_eq!(locate(&a, from), index);
            remove(&mut a, from);
            assert_eq!(a, expected);
            assert_eq!(locate(&a, Square(NO_SQUARE)), len - 1);
        }
    }
}

/// Coherent lists have exactly one lane equal to the source square.
/// Replacing this lane in place leaves every ordering and tail byte intact.
#[cfg(target_arch = "wasm32")]
#[inline(always)]
pub(super) fn move_square(items: &mut [Square; 16], from: Square, to: Square) {
    // SAFETY: each unaligned load/store covers exactly the exclusive array
    // of sixteen initialized transparent bytes. Nothing escapes the borrow.
    let v = unsafe { v128_load(items.as_ptr().cast()) };
    let matches = i8x16_eq(v, i8x16_splat(from.0 as i8));
    debug_assert_eq!(i8x16_bitmask(matches).count_ones(), 1);
    let result = v128_bitselect(i8x16_splat(to.0 as i8), v, matches);
    unsafe { v128_store(items.as_mut_ptr().cast(), result) };
}

#[cfg(target_arch = "wasm32")]
#[test]
fn relocation_preserves_order_at_all_lengths() {
    for len in 1..=16 {
        for i in 0..len {
            let mut list = [Square(NO_SQUARE); 16];
            for j in 0..len {
                list[j] = Square((3 * j + 7) as u8);
            }
            let from = list[i];
            let mut reference = list;
            reference[i] = Square(63);
            move_square(&mut list, from, Square(63));
            assert_eq!(list, reference);
        }
    }
}
