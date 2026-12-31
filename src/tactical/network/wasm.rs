//! wasm32 SIMD128 backend. Identical two-pass rank and tie encoding to
//! SSE2. Each shuffle index selects a 16-bit lane from the left (0..8)
//! or right (8..16) vector. Keys never exceed i16::MAX.
use super::WIDTH;
use std::arch::wasm32::*;

#[inline(always)]
fn split(a: v128, b: v128) -> (v128, v128) {
    (i16x8_max(a, b), i16x8_min(a, b))
}

#[inline(always)]
fn reverse(v: v128) -> v128 {
    i16x8_shuffle::<7, 6, 5, 4, 3, 2, 1, 0>(v, v)
}

// Each step keeps the greater lane in the lower-numbered half of a pair.
#[inline(always)]
fn merge8(v: v128) -> v128 {
    let (hi, lo) = split(v, i16x8_shuffle::<4, 5, 6, 7, 0, 1, 2, 3>(v, v));
    let v = i16x8_shuffle::<0, 1, 2, 3, 8, 9, 10, 11>(hi, lo);
    let (hi, lo) = split(v, i16x8_shuffle::<2, 3, 0, 1, 6, 7, 4, 5>(v, v));
    let v = i16x8_shuffle::<0, 1, 10, 11, 4, 5, 14, 15>(hi, lo);
    let (hi, lo) = split(v, i16x8_shuffle::<1, 0, 3, 2, 5, 4, 7, 6>(v, v));
    i16x8_shuffle::<0, 9, 2, 11, 4, 13, 6, 15>(hi, lo)
}

#[inline(always)]
fn merge16(a: v128, b: v128) -> (v128, v128) {
    let (hi, lo) = split(a, reverse(b));
    (merge8(hi), merge8(lo))
}

#[inline(always)]
fn tie(offset: i16) -> v128 {
    i16x8_sub(i16x8_splat(31 - offset), i16x8(0, 1, 2, 3, 4, 5, 6, 7))
}

#[inline(always)]
fn load_keys(values: &[u32; 8], offset: i16, len: i16) -> v128 {
    // SAFETY: these two unaligned reads cover exactly the initialized
    // 8-element slice, four consecutive u32 values per read.
    let packed = unsafe {
        let p = values.as_ptr();
        i16x8_narrow_i32x4(v128_load(p.cast()), v128_load(p.add(4).cast()))
    };
    // Inputs above i32::MAX stay negative after signed saturation. The
    // unsigned minimum therefore clips them to 1023 as required.
    let clipped = u16x8_min(packed, i16x8_splat(1023));
    let t = tie(offset);
    let key = v128_or(i16x8_shl(clipped, 5), t);
    let inactive = i16x8_gt(t, i16x8_splat(len - 1));
    v128_bitselect(i16x8_splat(i16::MAX), key, inactive)
}

// Pack the 32 slots into rows of six. Only two lanes of the last row
// exist. Its four zero fillers sink below all preferred (>= 2) keys.
#[inline(always)]
pub(super) fn gap_six(values: &[u32; WIDTH], len: i16) -> [v128; 4] {
    let w = load_keys(values[..8].try_into().unwrap(), 0, len);
    let x = load_keys(values[8..16].try_into().unwrap(), 8, len);
    let y = load_keys(values[16..24].try_into().unwrap(), 16, len);
    let z = load_keys(values[24..].try_into().unwrap(), 24, len);
    let a = w;
    let b = i16x8_shuffle::<6, 7, 8, 9, 10, 11, 12, 13>(w, x);
    let c = i16x8_shuffle::<4, 5, 6, 7, 8, 9, 10, 11>(x, y);
    let d = i16x8_shuffle::<2, 3, 4, 5, 6, 7, 8, 9>(y, z);
    let e = z;
    let f = i16x8_shuffle::<6, 7, 8, 8, 8, 8, 8, 8>(z, i16x8_splat(0));

    let (a, f) = split(a, f);
    let (b, d) = split(b, d);
    let (c, e) = split(c, e);
    let (b, c) = split(b, c);
    let (d, e) = split(d, e);
    let (a, d) = split(a, d);
    let (c, f) = split(c, f);
    let (a, b) = split(a, b);
    let (c, d) = split(c, d);
    let (e, f) = split(e, f);
    let (b, c) = split(b, c);
    let (d, e) = split(d, e);

    [
        i16x8_shuffle::<0, 1, 2, 3, 4, 5, 8, 9>(a, b),
        i16x8_shuffle::<2, 3, 4, 5, 8, 9, 10, 11>(b, c),
        i16x8_shuffle::<4, 5, 8, 9, 10, 11, 12, 13>(c, d),
        i16x8_shuffle::<0, 1, 2, 3, 4, 5, 8, 9>(e, f),
    ]
}

#[inline(always)]
fn retie(v: v128, offset: i16, len: i16) -> v128 {
    let t = tie(offset);
    let live = i16x8_gt(i16x8_splat(len), t);
    let key = v128_or(v128_and(v, i16x8_splat(!31)), t);
    v128_and(key, live)
}

#[inline(always)]
pub(super) fn store(words: [v128; 4], out: &mut [u16; WIDTH]) {
    // SAFETY: four disjoint unaligned stores, eight u16 lanes each,
    // cover exactly the exclusive 32-element destination.
    unsafe {
        let p = out.as_mut_ptr();
        for i in 0..4 {
            v128_store(p.add(8 * i).cast(), words[i]);
        }
    }
}

#[inline]
pub(super) fn network(columns: [v128; 4], len: i16) -> [u16; WIDTH] {
    let a = retie(columns[0], 0, len);
    let b = retie(columns[1], 8, len);
    let c = retie(columns[2], 16, len);
    let d = retie(columns[3], 24, len);
    let (a, b) = split(a, b);
    let (c, d) = split(c, d);
    let (a, c) = split(a, c);
    let (b, d) = split(b, d);
    let (b, c) = split(b, c);

    // Transpose the sorted columns. For each adjacent pair concatenate
    // a descending four-tuple with the reverse of the following tuple.
    let ab0 = i16x8_shuffle::<0, 8, 1, 9, 2, 10, 3, 11>(a, b);
    let ab1 = i16x8_shuffle::<4, 12, 5, 13, 6, 14, 7, 15>(a, b);
    let cd0 = i16x8_shuffle::<0, 8, 1, 9, 2, 10, 3, 11>(c, d);
    let cd1 = i16x8_shuffle::<4, 12, 5, 13, 6, 14, 7, 15>(c, d);
    let a = merge8(i16x8_shuffle::<0, 1, 8, 9, 11, 10, 3, 2>(ab0, cd0));
    let b = merge8(i16x8_shuffle::<4, 5, 12, 13, 15, 14, 7, 6>(ab0, cd0));
    let c = merge8(i16x8_shuffle::<0, 1, 8, 9, 11, 10, 3, 2>(ab1, cd1));
    let d = merge8(i16x8_shuffle::<4, 5, 12, 13, 15, 14, 7, 6>(ab1, cd1));
    let (a, b) = merge16(a, b);
    let (c, d) = merge16(c, d);
    let (a, c2) = split(a, reverse(d));
    let (b, d2) = split(b, reverse(c));
    let (a, b) = split(a, b);
    let (c, d) = split(c2, d2);
    let mut out = [0u16; WIDTH];
    store([merge8(a), merge8(b), merge8(c), merge8(d)], &mut out);
    out
}
