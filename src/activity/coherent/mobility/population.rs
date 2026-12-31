//! One bit per unit of destination grade. The original square carries
//! the low bit. Copies of the high bit fit in squares the piece can never
//! visit from this source. A queen has only grades 0, 1 and 2, so one of
//! its high copies can share the original square with the low bit.
use super::*;

const fn targets(kind: usize, source: usize) -> u64 {
    let mut t = 0usize;
    let mut mask = 0;
    while t < 64 {
        let df = (source % 8).abs_diff(t % 8);
        let dr = (source / 8).abs_diff(t / 8);
        let possible = match kind {
            1 => df * dr == 2,
            2 => df == dr,
            3 => df == 0 || dr == 0,
            4 => df == dr || df == 0 || dr == 0,
            _ => false,
        };
        if possible && source != t {
            mask |= 1u64 << t;
        }
        t += 1;
    }
    mask
}

// Compile-time bipartite matching. Reserve every real target. A copy of
// target t may occupy any free slot reached by one of the fixed rotations.
// Reassign an earlier copy if necessary, visiting each slot at most once.
const fn assign<const N: usize>(
    t: u8, shifts: &[u32; N], slots: &mut [u8; 64], seen: &mut u64,
) -> bool {
    let mut i = 0;
    while i < N {
        let j = (t as usize + shifts[i] as usize) & 63;
        let bit = 1u64 << j;
        if *seen & bit == 0 {
            *seen |= bit;
            let prior = slots[j];
            if prior == 64 || assign(prior, shifts, slots, seen) {
                slots[j] = t;
                return true;
            }
        }
        i += 1;
    }
    false
}

const fn routes<const N: usize>(
    targets: u64, shifts: [u32; N], copies: u32,
) -> [u64; N] {
    let mut slots = [64; 64];
    let mut remaining = targets;
    while remaining != 0 {
        let t = remaining.trailing_zeros() as u8;
        remaining &= remaining - 1;
        let mut k = 0;
        while k < copies {
            let mut seen = targets;
            assert!(assign(t, &shifts, &mut slots, &mut seen));
            k += 1;
        }
    }
    let mut masks = [0; N];
    let mut j = 0usize;
    while j < 64 {
        if slots[j] != 64 {
            let mut i = 0;
            while ((slots[j] as usize + shifts[i] as usize) & 63) != j {
                i += 1;
            }
            masks[i] |= 1u64 << j;
        }
        j += 1;
    }
    // Each reserved target must have exactly the requested number of
    // additional slots. Check the actual encoded masks, one target at a time.
    let mut remaining = targets;
    while remaining != 0 {
        let bit = remaining & remaining.wrapping_neg();
        remaining &= remaining - 1;
        let mut hits = 0u64;
        let mut i = 0;
        while i < N {
            hits |= bit.rotate_left(shifts[i]) & masks[i];
            i += 1;
        }
        assert!(hits.count_ones() == copies && hits & targets == 0);
    }
    masks
}

// Six plus a subset of 1, 2, 4, 10 encodes every ordinary price.
#[inline(always)]
fn excess(bits: u64, masks: &[u64; 4]) -> u32 {
    (bits & masks[0]).count_ones() + 2 * (bits & masks[1]).count_ones()
        + 4 * (bits & masks[2]).count_ones() + 10 * (bits & masks[3]).count_ones()
}

#[inline(always)]
const fn knight_copies(high: u64) -> u64 {
    high.rotate_left(1) | high.rotate_left(14)
}

static KNIGHT_PRICES: [[[u64; 4]; 64]; 2] = {
    let mut table = [[[0; 4]; 64]; 2];
    let mut s = 0;
    while s < 64 {
        let all = targets(1, s);
        assert!((all | knight_copies(all)).count_ones() == 3 * all.count_ones());
        let mut side = 0;
        while side < 2 {
            let mut b = 0;
            while b < 4 {
                let hits = all & VALUE_BITS[side][b];
                table[side][s][b] = hits | knight_copies(hits);
                b += 1;
            }
            side += 1;
        }
        s += 1;
    }
    table
};

const QUEEN_SHIFTS: [u32; 4] = [1, 2, 8, 34];

#[inline(always)]
const fn queen_copy(high: u64, route: &[u64; 4]) -> u64 {
    (high.rotate_left(QUEEN_SHIFTS[0]) & route[0])
        | (high.rotate_left(QUEEN_SHIFTS[1]) & route[1])
        | (high.rotate_left(QUEEN_SHIFTS[2]) & route[2])
        | (high.rotate_left(QUEEN_SHIFTS[3]) & route[3])
}

#[derive(Clone, Copy)]
struct Queen {
    route: [u64; 4],
    prices: [[u64; 4]; 2],
}

static QUEENS: [Queen; 64] = {
    let mut table = [Queen { route: [0; 4], prices: [[0; 4]; 2] }; 64];
    let mut s = 0;
    while s < 64 {
        let all = targets(4, s);
        let route = routes(all, QUEEN_SHIFTS, 1);
        table[s].route = route;
        assert!((all | queen_copy(all, &route)).count_ones() == 2 * all.count_ones());
        let mut side = 0;
        while side < 2 {
            let mut b = 0;
            while b < 4 {
                let hits = all & VALUE_BITS[side][b];
                table[s].prices[side][b] = hits | queen_copy(hits, &route);
                b += 1;
            }
            side += 1;
        }
        s += 1;
    }
    table
};

#[inline(always)]
pub(in super::super) fn direct<const K: usize>(
    source: Square, color: Color, high: u64, low: u64,
) -> Totals {
    let s = source.0 as usize;
    let (bits, prices, factor) = if K == 1 {
        (low | knight_copies(high), &KNIGHT_PRICES[color.index()][s], 3)
    } else {
        debug_assert_eq!(K, 4);
        debug_assert_eq!(high & low, 0);
        let q = &QUEENS[s];
        (low | high | queen_copy(high, &q.route), &q.prices[color.index()], 5)
    };
    Totals((CATEGORY + 6 * factor) * bits.count_ones() + factor * excess(bits, prices))
}

#[test]
fn packed_knight_and_queen_prices_equal_square_visits() {
    use crate::attacks::{influence_knight_targets, influence_rays};

    fn compare<const K: usize>(source: Square, color: Color, high: u64, low: u64) {
        let weights = row::<K>(color, source, Square(0));
        let mut expected = Totals::default();
        let mut hits = high | low;
        while hits != 0 {
            let t = hits.trailing_zeros() as usize;
            let grade = (2 * ((high >> t) & 1) + ((low >> t) & 1)) as u8;
            expected.direct(grade, weights[t]);
            hits &= hits - 1;
        }
        assert_eq!(direct::<K>(source, color, high, low), expected,
            "{K} {source:?} {color:?} {high:016x} {low:016x}");
    }

    for source in (0..64).map(Square) {
        let knights = influence_knight_targets(source);
        let (rays, _) = influence_rays(source);
        let queen = rays.iter().fold(0u64, |mask, ray| mask | *ray);
        for color in [Color::White, Color::Black] {
            // All knight subsets, including grade three on every target.
            let mut subset = knights;
            loop {
                compare::<1>(source, color, 0, subset);
                compare::<1>(source, color, subset, 0);
                compare::<1>(source, color, subset, subset);
                compare::<1>(source, color, subset, knights ^ subset);
                if subset == 0 { break; }
                subset = (subset - 1) & knights;
            }
            // A queen never pays both bits. Keep all other rays full
            // while varying a single ray, then check that ray alone.
            for &ray in rays {
                let mut subset = ray;
                loop {
                    compare::<4>(source, color, queen ^ subset, subset);
                    compare::<4>(source, color, subset, queen ^ subset);
                    compare::<4>(source, color, subset, 0);
                    compare::<4>(source, color, 0, subset);
                    if subset == 0 { break; }
                    subset = (subset - 1) & ray;
                }
            }
        }
    }
}
