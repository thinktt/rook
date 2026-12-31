//! Build the two bits of each target category on all 64 squares at once.
//! Every input is a plane of the *normalized* influence byte. Arithmetic
//! in this module never uses unwrapped contribution counts.
use super::{mobility, queen, Color, Rating};

#[derive(Clone, Copy)]
struct Count<W> {
    one: W,
    two: W,
    three: W,
    four: W,
    five: W,
}

#[inline]
fn add<W: Plane>(a: W, b: W, c: W) -> (W, W) {
    let x = a ^ b;
    (x ^ c, (a & b) | (x & c))
}

// Unary thresholds of w + q + r + 2rr + m + 2mm + p + 2pp.
// The sum is u + 2v + 4(c + d), with no carry shared across targets.
#[inline]
fn count<W: Plane>([w, q, r, rr, m, mm, p, pp]: [W; 8]) -> Count<W> {
    let (s, a) = add(r, m, p);
    let (u, b) = add(s, w, q);
    let (t, c) = add(rr, mm, pp);
    let (v, d) = add(t, a, b);
    let four = c | d;
    Count {
        one: four | v | u,
        two: four | v,
        three: four | (u & v),
        four,
        five: (c & d) | (four & (u | v)),
    }
}

#[derive(Clone, Copy)]
struct Bits<W = u64> {
    high: W,
    low: W,
}

impl<W: Plane> Bits<W> {
    // Capture floors override the relation even when support is lost.
    #[inline]
    fn capture(favorable: W, contested: W, force: W, three: W) -> Self {
        Self {
            high: favorable | force,
            low: three | (contested & !force),
        }
    }
}
impl Bits {
    #[inline]
    fn sum(mut bits: u64, values: &[u16; 64]) -> u32 {
        let mut total = 0;
        while bits != 0 {
            total += u32::from(values[bits.trailing_zeros() as usize]);
            bits &= bits - 1;
        }
        total
    }

    #[inline]
    fn weighted(self, hits: u64, values: &[u16; 64]) -> u32 {
        2 * Self::sum(hits & self.high, values) + Self::sum(hits & self.low, values)
    }
}

pub(super) struct Layers<W = u64> {
    minor: Bits<W>,
    rook: Bits<W>,
    queen: Bits<W>,
    bishop_extra: Bits<W>,
    rook_extra: Bits<W>,
}

#[inline]
fn side<W: Plane>(
    own: &[W; 8],
    enemy: &[W; 8],
    d: Count<W>,
    a: Count<W>,
    board: &[W; 4],
) -> Layers<W> {
    let [_, _, r, rr, m, mm, p, pp] = *own;
    let rook = r | rr;
    let minor = m | mm;
    let pawn = p | pp;
    let major_support = minor | pawn;
    let slider_support = rook | major_support;
    let [_, _, er, err, em, emm, ep, epp] = *enemy;
    let enemy_minor = (em | emm) & !(ep | epp);
    let enemy_rook = (er | err) & !(em | emm | ep | epp);
    let weak_or_queen = !(er | err | em | emm | ep | epp);

    // Nonempty support at least matching the enemy count capped at 4.
    let enough = d.four | (d.three & !a.four) | (d.two & !a.three) | (d.one & !a.two);
    // If the removed digit is nonzero the count simply loses one.
    let after_loss = d.five | (d.four & !a.four) | (d.three & !a.three) | (d.two & !a.two);
    // Otherwise a successful borrow fills the empty digit with three
    // and decreases the next digit by one. A two-digit borrow from a
    // pawn to a rook always clears the capped count. Insufficient bytes
    // saturate to zero, enforced by the outer support masks.
    let borrow = d.two | !a.four;
    let minor_ok = major_support & (after_loss | (!minor & borrow));
    let rook_ok = slider_support & (after_loss | (!rook & (borrow | !minor)));

    // Against an enemy queen, a cheaper defender beats the multiplicity
    // comparison at own >= 16+4 for a minor or 4+16 for a rook. Against
    // a rook the minor needs a pawn after removal (own >= 16+64).
    let at_least_20 = pawn | mm | (m & rook);
    let at_least_80 = pp | (p & minor);
    let empty = !a.one;
    let low_direct = empty | (weak_or_queen & at_least_20);
    let minor_fav =
        low_direct | (weak_or_queen & minor_ok) | (enemy_rook & (minor_ok | at_least_80));
    let rook_fav = low_direct | (weak_or_queen & rook_ok);
    let minor_extra =
        empty | (weak_or_queen & (enough | slider_support)) | (enemy_rook & (enough | pawn));
    let rook_extra = empty | (weak_or_queen & (enough | major_support));

    let [odd, middle, high, _] = *board;
    let big = high & !(odd & middle); // exclude unused tag seven
    let minor_force = big | (middle & !high);
    let rook_three = big & (odd | middle);
    let q = queen::categories(own, enemy, big & odd);
    Layers {
        minor: Bits::capture(minor_fav, enemy_minor & minor_ok, minor_force, big),
        rook: Bits::capture(rook_fav, enemy_rook & rook_ok, big, rook_three),
        queen: Bits {
            high: q.favorable,
            low: q.contested,
        },
        bishop_extra: Bits::capture(minor_extra, enemy_minor & enough, minor_force, big),
        rook_extra: Bits::capture(rook_extra, enemy_rook & enough, big, rook_three),
    }
}

// A direction is scored from its own perspective. In lane 0 White is the
// attacker, in lane 1 Black is. Swapping is only used for the opponent's
// profiles and thresholds. Occupied square tags are shared.
use core::ops::{BitAnd, BitOr, BitXor, Not};
pub(super) trait Plane:
    Copy + BitAnd<Output = Self> + BitOr<Output = Self> + BitXor<Output = Self> + Not<Output = Self>
{
}
impl Plane for u64 {}

#[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
mod wide {
    use super::*;
    use core::arch::wasm32::*;
    impl Plane for Pair {}
    #[derive(Clone, Copy)]
    struct Pair(v128);

    impl Pair {
        #[inline(always)]
        fn new(white: u64, black: u64) -> Self {
            Self(u64x2(white, black))
        }
        #[inline(always)]
        fn swap(self) -> Self {
            Self(i64x2_shuffle::<1, 0>(self.0, self.0))
        }
        #[inline(always)]
        fn lane<const I: usize>(self) -> u64 {
            u64x2_extract_lane::<I>(self.0)
        }
    }
    impl Not for Pair {
        type Output = Self;
        #[inline(always)]
        fn not(self) -> Self {
            Self(v128_not(self.0))
        }
    }
    impl BitAnd for Pair {
        type Output = Self;
        #[inline(always)]
        fn bitand(self, b: Self) -> Self {
            Self(v128_and(self.0, b.0))
        }
    }
    impl BitOr for Pair {
        type Output = Self;
        #[inline(always)]
        fn bitor(self, b: Self) -> Self {
            Self(v128_or(self.0, b.0))
        }
    }
    impl BitXor for Pair {
        type Output = Self;
        #[inline(always)]
        fn bitxor(self, b: Self) -> Self {
            Self(v128_xor(self.0, b.0))
        }
    }
    impl Bits<Pair> {
        #[inline(always)]
        fn lane<const I: usize>(self) -> Bits {
            Bits {
                high: self.high.lane::<I>(),
                low: self.low.lane::<I>(),
            }
        }
    }
    impl Layers<Pair> {
        #[inline(always)]
        fn lane<const I: usize>(&self) -> Layers {
            Layers {
                minor: self.minor.lane::<I>(),
                rook: self.rook.lane::<I>(),
                queen: self.queen.lane::<I>(),
                bishop_extra: self.bishop_extra.lane::<I>(),
                rook_extra: self.rook_extra.lane::<I>(),
            }
        }
    }
    #[inline]
    pub(super) fn both(profiles: &[[u64; 8]; 2], board: &[u64; 4]) -> [Layers; 2] {
        let x = core::array::from_fn(|i| Pair::new(profiles[0][i], profiles[1][i]));
        let y = x.map(Pair::swap);
        let c = count(x);
        let d = Count {
            one: c.one.swap(),
            two: c.two.swap(),
            three: c.three.swap(),
            four: c.four.swap(),
            five: c.five.swap(),
        };
        let tags = board.map(|p| Pair::new(p, p));
        let paired = side(&x, &y, c, d, &tags);
        [paired.lane::<0>(), paired.lane::<1>()]
    }
    #[test]
    fn packed_both_perspectives_equal_scalar_on_dense_and_sparse_planes() {
        let mut x = 0x289bb296195d2b76_u64;
        let mut next = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            x
        };
        for i in 0..8192 {
            let mask = if i % 2 == 0 {
                next() & next()
            } else {
                u64::MAX
            };
            let input = core::array::from_fn(|_| core::array::from_fn(|_| next() & mask));
            let tags = core::array::from_fn(|_| next());
            let expected = scalar(&input, &tags);
            let actual = both(&input, &tags);
            for (a, b) in actual.iter().zip(&expected) {
                for (u, v) in [
                    (a.minor, b.minor),
                    (a.rook, b.rook),
                    (a.queen, b.queen),
                    (a.bishop_extra, b.bishop_extra),
                    (a.rook_extra, b.rook_extra),
                ] {
                    assert_eq!((u.high, u.low), (v.high, v.low));
                }
            }
        }
    }
}
#[cfg(any(test, not(all(target_arch = "wasm32", target_feature = "simd128"))))]
#[inline]
fn scalar(profiles: &[[u64; 8]; 2], board: &[u64; 4]) -> [Layers; 2] {
    let [white, black] = profiles;
    let w = count(*white);
    let b = count(*black);
    [
        side(white, black, w, b, board),
        side(black, white, b, w, board),
    ]
}

#[inline]
pub(super) fn prepare(profiles: &[[u64; 8]; 2], board: &[u64; 4]) -> [Layers; 2] {
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    {
        wide::both(profiles, board)
    }
    #[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
    {
        scalar(profiles, board)
    }
}
impl Layers {
    #[inline]
    fn direct<const K: usize>(&self) -> Bits {
        match K {
            1 | 2 => self.minor,
            3 => self.rook,
            4 => self.queen,
            _ => unreachable!(),
        }
    }
}

impl Rating for Layers {
    #[inline]
    fn measure<const K: usize>(
        &self,
        direct: u64,
        extra: u64,
        values: &[u16; 64],
        color: Color,
        source: super::Square,
        king: super::Square,
    ) -> mobility::Totals {
        let bits = self.direct::<K>();
        if K == 1 || K == 4 {
            debug_assert_eq!(extra, 0);
            return mobility::population::direct::<K>(
                source, color, direct & bits.high, direct & bits.low,
            );
        }
        let _ = king;
        #[cfg(any(test, all(target_arch = "wasm32", target_feature = "simd128")))]
        if K == 2 || K == 3 {
            let more = if K == 2 { self.bishop_extra } else { self.rook_extra };
            let high = direct & bits.high;
            let low = direct & bits.low;
            return mobility::sliders::measure::<K>(
                source, color, king, high | (extra & more.high), low | (extra & more.low),
                2 * high.count_ones() + low.count_ones(), extra,
            );
        }
        // The high bit commonly covers many squares. Keep the shorter
        // low-bit and extra walks, and the source-dependent rook row.
        let normal = if K == 3 {
            bits.weighted(direct, values)
        } else {
            2 * mobility::weighted_mask::<K>(color, direct & bits.high)
                + Bits::sum(direct & bits.low, values)
        };
        if extra == 0 {
            return mobility::Totals::from_sums(normal, 0, 0);
        }
        let more = if K == 2 {
            self.bishop_extra
        } else {
            self.rook_extra
        };
        mobility::Totals::from_sums(normal, more.weighted(extra, values), extra.count_ones())
    }

    #[inline]
    fn pressure<const K: usize>(&self, hits: u64) -> i32 {
        let strong = self.direct::<K>().high;
        let base = if K == 1 { 2 } else { 1 };
        8 * (base * hits.count_ones() + (hits & strong).count_ones()) as i32
    }
}

#[test]
fn all_profile_pairs_and_capture_tags_match_independent_scoring() {
    use super::{category, profile_sum, Piece};
    let encode = |code: u8| -> [u64; 8] {
        std::array::from_fn(|bit| if code & (1 << bit) != 0 { u64::MAX } else { 0 })
    };
    let tags = [0xaa, 0xcc, 0xf0, 0];
    for own in 0..=255u8 {
        let x = encode(own);
        let d = count(x);
        for (i, plane) in [d.one, d.two, d.three, d.four, d.five]
            .into_iter()
            .enumerate()
        {
            assert_eq!(
                plane,
                if usize::from(profile_sum(own)) > i {
                    u64::MAX
                } else {
                    0
                }
            );
        }
        for enemy in 0..=255u8 {
            let y = encode(enemy);
            let layers = side(&x, &y, d, count(y), &tags);
            // The queen price shares its first high unit with the low unit.
            assert_eq!(layers.queen.high & layers.queen.low, 0);
            for tag in 0..8u8 {
                let victim = Piece(tag);
                let value =
                    |bits: Bits| (((bits.high >> tag) & 1) * 2 + ((bits.low >> tag) & 1)) as u8;
                assert_eq!(value(layers.minor), category::<1, true>(own, enemy, victim));
                assert_eq!(value(layers.rook), category::<3, true>(own, enemy, victim));
                assert_eq!(value(layers.queen), category::<4, true>(own, enemy, victim));
                assert_eq!(
                    value(layers.bishop_extra),
                    category::<2, false>(own, enemy, victim)
                );
                assert_eq!(
                    value(layers.rook_extra),
                    category::<3, false>(own, enemy, victim)
                );
            }
        }
    }
}

#[test]
fn gathered_slider_weights_match_individual_visits() {
    use super::{influence_rays, Square};

    fn check<const K: usize>(
        layers: &Layers,
        color: Color,
        source: Square,
        king: Square,
        direct: u64,
        extra: u64,
    ) {
        let values = mobility::row::<K>(color, source, king);
        let mut expected = mobility::Totals::default();
        let mut hits = direct | extra;
        while hits != 0 {
            let t = hits.trailing_zeros() as usize;
            let is_direct = direct & (1u64 << t) != 0;
            let bits = match (K, is_direct) {
                (2, true) => layers.minor,
                (2, false) => layers.bishop_extra,
                (3, true) => layers.rook,
                (3, false) => layers.rook_extra,
                _ => unreachable!(),
            };
            let category = 2 * ((bits.high >> t) & 1) as u8 + ((bits.low >> t) & 1) as u8;
            if is_direct {
                expected.direct(category, values[t]);
            } else {
                expected.additional(category, values[t]);
            }
            hits &= hits - 1;
        }
        assert_eq!(layers.measure::<K>(direct, extra, values, color, source, king), expected);
    }

    let mut state = 0xcb71_e944_f67a_7101u64;
    let mut draw = || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state
    };
    for color in [Color::White, Color::Black] {
        for king in [Square(0), Square(13), Square(14), Square(53), Square(54), Square(63)] {
            for source in (0..64).map(Square) {
                let (r, _) = influence_rays(source);
                let diagonals = r[0] | r[1] | r[2] | r[3];
                let orthogonals = r[4] | r[5] | r[6] | r[7];
                // Exercise every subset of each axis in isolation, under
                // ordinary and seventh-rank weights in both orientations.
                if king.0 == 0 || king.0 == 63 {
                    let all = Bits { high: u64::MAX, low: u64::MAX };
                    let layers = Layers {
                        minor: all,
                        rook: all,
                        queen: all,
                        bishop_extra: all,
                        rook_extra: all,
                    };
                    for subset in 0..256u64 {
                        let horizontal = subset << (8 * source.rank());
                        let mut vertical = 0;
                        for rank in 0..8 {
                            vertical |= ((subset >> rank) & 1) << (8 * rank + source.file());
                        }
                        check::<3>(&layers, color, source, king, horizontal & orthogonals, 0);
                        check::<3>(&layers, color, source, king, 0, vertical & orthogonals);
                    }
                }
                for case in 0..32 {
                    let mut bits = || match case {
                        0 => Bits { high: 0, low: 0 },
                        1 => Bits { high: u64::MAX, low: u64::MAX },
                        _ => Bits { high: draw(), low: draw() },
                    };
                    let layers = Layers {
                        minor: bits(),
                        rook: bits(),
                        queen: bits(),
                        bishop_extra: bits(),
                        rook_extra: bits(),
                    };
                    let hits = if case < 4 { u64::MAX } else { draw() };
                    let direct = match case {
                        0 | 2 => 0,
                        1 | 3 => hits,
                        _ => hits & draw(),
                    };
                    let extra = hits & !direct;
                    check::<2>(&layers, color, source, king, direct & diagonals, extra & diagonals);
                    check::<3>(&layers, color, source, king, direct & orthogonals, extra & orthogonals);
                }
            }
        }
    }
}
