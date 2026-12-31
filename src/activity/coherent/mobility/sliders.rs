//! One lane for each possible bishop or rook target. Direct and
//! additional visits are disjoint and share the same numerator price.
use super::*;

#[derive(Clone, Copy)]
struct Lanes {
    rank: [u8; 16],
    file_bit: [u8; 16],
    price: [[u8; 16]; 4],
}

static LANES: [[Lanes; 64]; 2] = {
    let values = oriented_destination_values();
    let mut rows = [[Lanes {
        rank: [0; 16], file_bit: [0; 16], price: [[0; 16]; 4],
    }; 64]; 2];
    let mut kind = 0;
    while kind < 2 {
        let mut source = 0usize;
        while source < 64 {
            let row = &mut rows[kind][source];
            let mut lane = 0;
            let mut t = 0usize;
            while t < 64 {
                let df = (source % 8).abs_diff(t % 8);
                let dr = (source / 8).abs_diff(t / 8);
                let aligned = if kind == 0 { df == dr } else { df == 0 || dr == 0 };
                if source != t && aligned {
                    row.rank[lane] = (t / 8) as u8;
                    row.file_bit[lane] = 1 << (t % 8);
                    let factor = if kind == 1 && df == 0 { 2 } else { 1 };
                    let mut view = 0;
                    while view < 4 {
                        let bonus = if kind == 0 { 0 } else { view & 1 };
                        row.price[view][lane] = values[view >> 1][bonus][t] * factor;
                        view += 1;
                    }
                    lane += 1;
                }
                t += 1;
            }
            assert!(lane <= 14);
            source += 1;
        }
        kind += 1;
    }
    rows
};

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
#[inline(always)]
fn price(row: &Lanes, prices: &[u8; 16], high: u64, low: u64) -> u32 {
    use core::arch::wasm32::*;

    // SAFETY: the load is unaligned and spans exactly the 16 input bytes.
    let vector = |bytes: &[u8; 16]| unsafe { v128_load(bytes.as_ptr().cast()) };
    let prices = vector(prices);
    let rank = vector(&row.rank);
    let file_bit = vector(&row.file_bit);
    let subtotal = |hits| {
        let selected = i8x16_swizzle(u64x2_splat(hits), rank);
        let present = i8x16_ne(v128_and(selected, file_bit), u8x16_splat(0));
        i16x8_extadd_pairwise_u8x16(v128_and(prices, present))
    };
    // All subtotals together <= 14 * 94 * 3. No 16-bit carry
    // even in the last horizontal reduction by multiplication.
    let pair = i16x8_add(i16x8_shl(subtotal(high), 1), subtotal(low));
    let sums = i16x8_add(pair, i64x2_shuffle::<1, 0>(pair, pair));
    (u64x2_extract_lane::<0>(sums).wrapping_mul(0x0001_0001_0001_0001) >> 48) as u32
}

// Test the generated geometry and views on hosts without Wasm SIMD.
#[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
fn price(row: &Lanes, prices: &[u8; 16], high: u64, low: u64) -> u32 {
    (0..16).map(|lane| {
        let bit = u64::from(row.file_bit[lane]) << (8 * row.rank[lane]);
        let grade = 2 * u32::from(high & bit != 0) + u32::from(low & bit != 0);
        grade * u32::from(prices[lane])
    }).sum()
}

#[inline(always)]
pub(in super::super) fn measure<const K: usize>(
    source: Square, color: Color, king: Square, high: u64, low: u64, categories: u32, extra: u64,
) -> Totals {
    let row = &LANES[K - 2][source.0 as usize];
    let rank = relative_rank(color, king);
    let bonus = K == 3 && (rank == 7 || (rank == 6 && king.file() >= 6));
    let view = 2 * color.index() + usize::from(bonus);
    let weight = price(row, &row.price[view], high, low);
    let factor = if K == 3 { 5 } else { 1 };
    Totals(factor * weight + categories * CATEGORY + extra.count_ones() * QUERY)
}
