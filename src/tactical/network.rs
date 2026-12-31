//! Two SIMD passes for the preferred partition. The gap-six pass sorts
//! six columns in parallel, keeping the original slot in each lane. The
//! global pass then uses the post-gap slot to break ties. Only priorities
//! at or above the clip point need full-width correction.
use super::{Move, MOVE_CAPACITY};
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;
#[cfg(target_arch = "wasm32")]
mod wasm;
#[cfg(target_arch = "wasm32")]
use wasm::{gap_six, network};

const WIDTH: usize = 32;
const BASE: usize = MOVE_CAPACITY - WIDTH;
const SATURATED: u16 = 1023 << 5;

// SSE2 is part of the x86-64 baseline. All shuffles here use fixed
// immediates. Loads and stores cover complete initialized arrays.
#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn split(a: __m128i, b: __m128i) -> (__m128i, __m128i) {
    unsafe { (_mm_max_epi16(a, b), _mm_min_epi16(a, b)) }
}

#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn reverse(v: __m128i) -> __m128i {
    unsafe {
        _mm_shuffle_epi32::<0x4e>(_mm_shufflelo_epi16::<0x1b>(_mm_shufflehi_epi16::<0x1b>(v)))
    }
}

// Merge a bitonic vector using compare distances 4, 2 and 1.
#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn merge8(v: __m128i) -> __m128i {
    unsafe {
        let (hi, lo) = split(v, _mm_shuffle_epi32::<0x4e>(v));
        let v = _mm_unpacklo_epi64(hi, lo);
        let (hi, lo) = split(v, _mm_shuffle_epi32::<0xb1>(v));
        let mask = _mm_setr_epi32(-1, 0, -1, 0);
        let v = _mm_or_si128(_mm_and_si128(mask, hi), _mm_andnot_si128(mask, lo));
        let (hi, lo) = split(
            v,
            _mm_shufflehi_epi16::<0xb1>(_mm_shufflelo_epi16::<0xb1>(v)),
        );
        _mm_or_si128(_mm_srli_epi32::<16>(hi), _mm_slli_epi32::<16>(lo))
    }
}

#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn merge16(a: __m128i, b: __m128i) -> (__m128i, __m128i) {
    let (hi, lo) = split(a, reverse(b));
    (merge8(hi), merge8(lo))
}

#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn load_keys(values: &[u32; 8], offset: i16, len: i16) -> __m128i {
    // SAFETY: the two unaligned loads cover entries 0..4 and 4..8.
    unsafe {
        let p = values.as_ptr();
        let v = _mm_packs_epi32(_mm_loadu_si128(p.cast()), _mm_loadu_si128(p.add(4).cast()));
        // A negative signed input was >= 2^31 as u32. Its packed signed
        // result has bit 15 set, so the unsigned clamp saturates it too.
        let excess = _mm_subs_epu16(v, _mm_set1_epi16(1023));
        let clipped = _mm_sub_epi16(v, excess);
        let tie = _mm_sub_epi16(
            _mm_set1_epi16(31 - offset),
            _mm_setr_epi16(0, 1, 2, 3, 4, 5, 6, 7),
        );
        // Inactive lanes precede the live suffix. Use maximum sentinels
        // so each stays at the front of its column. Slot zero is the
        // only live slot that could also encode 32767, and only when
        // there is no left padding.
        let inactive = _mm_cmpgt_epi16(tie, _mm_set1_epi16(len - 1));
        let key = _mm_or_si128(_mm_slli_epi16::<5>(clipped), tie);
        _mm_or_si128(key, _mm_srli_epi16::<1>(inactive))
    }
}

// Sort each column of up to six entries. The high two lanes of each row
// are scratch. The last row has only two real entries, followed by zeros
// that always sink. Twelve comparators give a six-input sorting network.
#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn gap_six(values: &[u32; WIDTH], len: i16) -> [__m128i; 4] {
    let w = load_keys(values[..8].try_into().unwrap(), 0, len);
    let x = load_keys(values[8..16].try_into().unwrap(), 8, len);
    let y = load_keys(values[16..24].try_into().unwrap(), 16, len);
    let z = load_keys(values[24..].try_into().unwrap(), 24, len);
    unsafe {
        let a = w;
        let b = _mm_or_si128(_mm_srli_si128::<12>(w), _mm_slli_si128::<4>(x));
        let c = _mm_unpacklo_epi64(_mm_srli_si128::<8>(x), y);
        let d = _mm_or_si128(_mm_srli_si128::<4>(y), _mm_slli_si128::<12>(z));
        let e = z;
        let f = _mm_srli_si128::<12>(z);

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

        // Reassemble six-wide rows into four complete eight-lane words.
        let low_six = _mm_setr_epi32(-1, -1, -1, 0);
        let low_two = _mm_setr_epi32(-1, 0, 0, 0);
        [
            _mm_or_si128(_mm_and_si128(a, low_six), _mm_slli_si128::<12>(b)),
            _mm_unpacklo_epi64(_mm_srli_si128::<4>(b), c),
            _mm_or_si128(
                _mm_and_si128(_mm_srli_si128::<8>(c), low_two),
                _mm_slli_si128::<4>(d),
            ),
            _mm_or_si128(_mm_and_si128(e, low_six), _mm_slli_si128::<12>(f)),
        ]
    }
}

#[cfg(target_arch = "x86_64")]
#[inline(always)]
fn retie(v: __m128i, offset: i16, len: i16) -> __m128i {
    unsafe {
        let tie = _mm_sub_epi16(
            _mm_set1_epi16(31 - offset),
            _mm_setr_epi16(0, 1, 2, 3, 4, 5, 6, 7),
        );
        let live = _mm_cmpgt_epi16(_mm_set1_epi16(len), tie);
        let key = _mm_or_si128(_mm_and_si128(v, _mm_set1_epi16(!31)), tie);
        _mm_and_si128(key, live)
    }
}

#[cfg(target_arch = "x86_64")]
#[inline]
fn network(columns: [__m128i; 4], len: i16) -> [u16; WIDTH] {
    let a = retie(columns[0], 0, len);
    let b = retie(columns[1], 8, len);
    let c = retie(columns[2], 16, len);
    let d = retie(columns[3], 24, len);
    // Sort eight columns of four, then transpose each pair of columns
    // into two sorted 4-tuples. Reverse the second to begin each merge.
    let (a, b) = split(a, b);
    let (c, d) = split(c, d);
    let (a, c) = split(a, c);
    let (b, d) = split(b, d);
    let (b, c) = split(b, c);
    let mut out = [0u16; WIDTH];
    // SAFETY: the four unaligned stores write consecutive groups of eight
    // u16s into a 32-element array. All other operations are lane-local.
    unsafe {
        let ab0 = _mm_unpacklo_epi16(a, b);
        let ab1 = _mm_unpackhi_epi16(a, b);
        let cd0 = _mm_unpacklo_epi16(c, d);
        let cd1 = _mm_unpackhi_epi16(c, d);
        let a = merge8(_mm_shufflehi_epi16::<0x1b>(_mm_unpacklo_epi32(ab0, cd0)));
        let b = merge8(_mm_shufflehi_epi16::<0x1b>(_mm_unpackhi_epi32(ab0, cd0)));
        let c = merge8(_mm_shufflehi_epi16::<0x1b>(_mm_unpacklo_epi32(ab1, cd1)));
        let d = merge8(_mm_shufflehi_epi16::<0x1b>(_mm_unpackhi_epi32(ab1, cd1)));
        let (a, b) = merge16(a, b);
        let (c, d) = merge16(c, d);
        let (a, c2) = split(a, reverse(d));
        let (b, d2) = split(b, reverse(c));
        let (a, b) = split(a, b);
        let (c, d) = split(c2, d2);
        let p = out.as_mut_ptr();
        _mm_storeu_si128(p.cast(), merge8(a));
        _mm_storeu_si128(p.add(8).cast(), merge8(b));
        _mm_storeu_si128(p.add(16).cast(), merge8(c));
        _mm_storeu_si128(p.add(24).cast(), merge8(d));
    }
    out
}

#[inline]
fn index(key: u16) -> usize {
    (!key & 31) as usize
}

// Clipping changes the order inside the saturated prefix but cannot
// alter the rank of any unsaturated slot in its column. For equal full
// keys in the prefix, recover each true stable gap-six slot directly.
#[inline]
fn gap_slot(values: &[u32; WIDTH], pad: usize, source: usize) -> usize {
    let start = pad + (source - pad) % 6;
    let mut slot = start;
    for i in (start..WIDTH).step_by(6) {
        if values[i] > values[source] || (values[i] == values[source] && i < source) {
            slot += 6;
        }
    }
    slot
}

pub(super) fn order(
    moves: &mut [Move; MOVE_CAPACITY],
    priorities: &mut [u32; MOVE_CAPACITY],
    out: &mut [Move],
) {
    let values: &[u32; WIDTH] = priorities[BASE..].try_into().unwrap();
    let items: &[Move; WIDTH] = moves[BASE..].try_into().unwrap();
    let len = out.len() as i16;
    let columns = gap_six(values, len);
    // SAFETY: Four unaligned stores cover all 32 slots of this local array.
    let mut origins = [0u16; WIDTH];
    #[cfg(target_arch = "wasm32")]
    wasm::store(columns, &mut origins);
    #[cfg(target_arch = "x86_64")]
    unsafe {
        let p = origins.as_mut_ptr();
        for i in 0..4 {
            _mm_storeu_si128(p.add(8 * i).cast(), columns[i]);
        }
    }
    let owner = |key: u16| index(origins[index(key)]);
    let mut keys = network(columns, len);
    let pad = WIDTH - out.len();
    for i in 1..WIDTH {
        let key = keys[i];
        if key < SATURATED {
            break;
        }
        let source = owner(key);
        let mut j = i;
        while j != 0 {
            let prior = owner(keys[j - 1]);
            if values[prior] > values[source]
                || (values[prior] == values[source]
                    && gap_slot(values, pad, prior) < gap_slot(values, pad, source))
            {
                break;
            }
            keys[j] = keys[j - 1];
            j -= 1;
        }
        keys[j] = key;
    }
    for (dest, key) in out.iter_mut().zip(keys) {
        *dest = items[owner(key)];
    }
}

#[test]
fn gap_ties_saturation_and_full_width_priority_order() {
    let mut keys = [0u32; MOVE_CAPACITY];
    let mut moves = [Move::NONE; MOVE_CAPACITY];
    let mut output = [Move::NONE; WIDTH];
    let mut seed = 0xa306_596bu32;
    let words = [
        2,
        3,
        4,
        1021,
        1022,
        1023,
        1024,
        65535,
        0x7fffffff,
        0x80000000,
        0x80000001,
        0xd0000005,
        0xe0000000,
        0xf0010000,
        u32::MAX - 1,
        u32::MAX,
    ];
    for n in 1..=WIDTH {
        let first = MOVE_CAPACITY - n;
        for case in 0..512 {
            for i in 0..MOVE_CAPACITY {
                moves[i] = Move((i as u16).wrapping_mul(911));
            }
            for (i, key) in keys[first..].iter_mut().enumerate() {
                seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                *key = match case {
                    0 => 2,
                    1 => u32::MAX,
                    2 => i as u32 + 2,
                    3 => (n - i) as u32 + 2,
                    4..=127 => words[(seed >> 28) as usize],
                    128..=255 => 2 + (seed >> 29),
                    256..=383 => seed.max(2),
                    _ => {
                        if seed & 7 == 0 {
                            seed.max(2)
                        } else {
                            2 + (seed >> 23)
                        }
                    }
                };
            }
            let original = moves;
            let mut expected = moves[first..].to_vec();
            super::priority_sequence(&mut expected, &mut keys[first..].to_vec());
            order(&mut moves, &mut keys, &mut output[..n]);
            assert_eq!(&output[..n], expected.as_slice(), "{n} {case}");
            assert_eq!(&original[..first], &moves[..first]);
        }
    }
}

#[test]
fn callback_order_and_low_suffix_overlap() {
    use super::{order_by, priority_sequence, MoveList, OrderingScratch};
    let mut scratch = OrderingScratch::new();
    let mut seed = 1974469u32;
    for n in [16, 17, 31, 32, 33, 64, 128, 256, 511, MOVE_CAPACITY] {
        for preferred in 0..=n.min(40) {
            let mut list = MoveList::new();
            let mut high = Vec::new();
            let mut keys = Vec::new();
            let mut low = Vec::new();
            let mut input = Vec::new();
            for i in 0..n {
                seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                let m = Move((seed >> 16) as u16);
                let key = if (i + 1) * preferred / n != i * preferred / n {
                    let key = [2, 700, 1022, 1023, 1024, u32::MAX, 0xf0000001, seed.max(2)]
                        [(seed >> 29) as usize];
                    high.push(m);
                    keys.push(key);
                    key
                } else {
                    low.push(m);
                    seed & 1
                };
                list.push(m);
                input.push((m, key));
            }
            high.reverse();
            keys.reverse();
            priority_sequence(&mut high, &mut keys);
            high.extend_from_slice(&low);
            let mut cursor = 0;
            order_by(&mut list, &mut scratch, |m| {
                let (original, key) = input[cursor];
                assert_eq!(m, original);
                cursor += 1;
                key
            });
            assert_eq!(cursor, n);
            assert_eq!(list.as_slice(), high.as_slice());
        }
    }
}

// The six-input network must work for every partial left row and right
// edge. Exercise each column's complete binary state space, including
// values clipping on opposite sides of the signed packing boundary.
#[test]
fn all_column_patterns_and_padding_match_the_stable_gap_pass() {
    let mut values = [u32::MAX; WIDTH];
    for len in 1..=WIDTH {
        let pad = WIDTH - len;
        for pattern in 0..64 {
            for i in pad..WIDTH {
                // Shift the pattern between columns to expose misaligned joins.
                let bit = (i / 6 + i % 6) % 6;
                values[i] = if pattern & (1 << bit) == 0 {
                    1022
                } else if i % 2 == 0 {
                    1023
                } else {
                    u32::MAX
                };
            }
            let columns = gap_six(&values, len as i16);
            let mut actual = [0u16; WIDTH];
            #[cfg(target_arch = "wasm32")]
            wasm::store(columns, &mut actual);
            // SAFETY: each vector writes its eight entries in a disjoint slice.
            #[cfg(target_arch = "x86_64")]
            unsafe {
                for (word, lanes) in columns.into_iter().zip(actual.chunks_exact_mut(8)) {
                    _mm_storeu_si128(lanes.as_mut_ptr().cast(), word);
                }
            }
            let mut expected = [32767u16; WIDTH];
            for i in pad..WIDTH {
                expected[i] = ((values[i].min(1023) as u16) << 5) | (31 - i) as u16;
                let mut j = i;
                while j >= pad + 6 && expected[j - 6] < expected[j] {
                    expected.swap(j - 6, j);
                    j -= 6;
                }
            }
            assert_eq!(actual, expected, "len {len}, pattern {pattern}");
        }
    }
}

// A later, larger priority in one column pushes an earlier saturated
// tie behind its peer in the next column. Clipped tie order alone fails.
#[test]
fn saturated_ties_across_columns_follow_true_gap_slots() {
    let mut values = [u32::MAX; MOVE_CAPACITY];
    let mut moves = std::array::from_fn(|i| Move(i as u16 + 1));
    let mut actual = [Move::NONE; WIDTH];
    for n in 16..=WIDTH {
        let first = MOVE_CAPACITY - n;
        for tie in [1023, 1024, 0x7fff_ffff, 0x8000_0000, u32::MAX - 1] {
            for col in 0..6 {
                for later in (col + 6..n).step_by(6) {
                    let keys = &mut values[first..];
                    keys.fill(12);
                    keys[col] = tie;
                    keys[(col + 1) % 6] = tie;
                    keys[later] = tie + 1;
                    let mut expected = moves[first..].to_vec();
                    super::priority_sequence(&mut expected, &mut keys.to_vec());
                    let snapshot = moves;
                    order(&mut moves, &mut values, &mut actual[..n]);
                    assert_eq!(&actual[..n], expected.as_slice(), "{n} {tie} {col} {later}");
                    assert_eq!(moves, snapshot);
                }
            }
        }
    }
}
