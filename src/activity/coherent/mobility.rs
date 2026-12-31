//! Fixed-point mobility for a single piece on the coherent path.
use super::*;

pub(super) mod population;

#[cfg(any(test, all(target_arch = "wasm32", target_feature = "simd128")))]
pub(super) mod sliders;

// Each destination contributes its category times a weight. Pack the
// numerator of the mobility fraction in bits 0..15, direct categories
// in 15..22 and the number of additional lookups in 22..32.
//
// The direct and additional masks are disjoint subsets of one geometry.
// A rook covers <= 7 horizontal and 7 vertical destinations. Even valuing
// *all* as seventh-rank overrides gives (7 + 2*7)*47*3*5 = 14,805.
// All other pieces are bounded by the queen's 27*23*3*5 = 9,315.
// There are <= 27*3 direct categories and <= 27 additional lookups.
const CATEGORY: u32 = 1 << 15;
const QUERY: u32 = 1 << 22;

type Row = [u16; 64];

// Ordinary N/B/Q rows, then the rook rows indexed by bonus and source file.
// Multiplying the numerator here leaves just the denominator shift after
// summation, preserving truncation before endgame scaling.
static ROWS: [[Row; 19]; 2] = {
    let values = oriented_destination_values();
    let mut rows = [[[0; 64]; 19]; 2];
    let mut side = 0;
    while side < 2 {
        let mut t = 0;
        while t < 64 {
            let value = values[side][0][t] as u16;
            rows[side][0][t] = CATEGORY as u16 + 3 * value;
            rows[side][1][t] = CATEGORY as u16 + value;
            rows[side][2][t] = CATEGORY as u16 + 5 * value;
            let mut rook = 0;
            while rook < 16 {
                let factor = if rook % 8 == t % 8 { 10 } else { 5 };
                rows[side][3 + rook][t] =
                    CATEGORY as u16 + factor * values[side][rook / 8][t] as u16;
                rook += 1;
            }
            t += 1;
        }
        side += 1;
    }
    rows
};

// Every ordinary destination value lies in 6..=13 or 16..=23.
// Encode its excess above six by four binary choices worth 1, 2, 4,
// and 10. The orientation and the source table are shared with ROWS.
static VALUE_BITS: [[u64; 4]; 2] = {
    let values = oriented_destination_values();
    let mut out = [[0; 4]; 2];
    let mut side = 0;
    while side < 2 {
        let mut t = 0;
        while t < 64 {
            let value = values[side][0][t];
            let residual = if value >= 16 {
                out[side][3] |= 1u64 << t;
                value - 16
            } else {
                value - 6
            };
            assert!(residual < 8);
            let mut bit = 0;
            while bit < 3 {
                if residual & (1 << bit) != 0 {
                    out[side][bit] |= 1u64 << t;
                }
                bit += 1;
            }
            t += 1;
        }
        side += 1;
    }
    out
};

#[inline]
pub(super) fn weighted_mask<const K: usize>(color: Color, hits: u64) -> u32 {
    let factor = match K {
        1 => 3,
        2 => 1,
        4 => 5,
        _ => unreachable!(),
    };
    let [a, b, c, d] = VALUE_BITS[color.index()];
    let excess = (a & hits).count_ones() + 2 * (b & hits).count_ones()
        + 4 * (c & hits).count_ones() + 10 * (d & hits).count_ones();
    (CATEGORY + 6 * factor) * hits.count_ones() + factor * excess
}

// A single scale applies to every piece in the position. Keep the first
// division (the raw mobility) and fold the second one into that scale's
// row. From raw 238 onward even the minimum scale reaches the final index.
pub(super) type Curve = [u8; 256];
static SCALED: [Curve; 129] = {
    let mut table = [[CURVE[119]; 256]; 129];
    let mut scale = 128;
    while scale <= 256 {
        let mut raw = 0;
        while raw < 238 {
            let index = (scale * raw + 128) >> 8;
            table[scale - 128][raw] = CURVE[if index < 119 { index } else { 119 }];
            raw += 1;
        }
        scale += 1;
    }
    table
};

#[inline]
pub(super) fn curve(endgame: u16) -> &'static Curve {
    debug_assert!(endgame <= 256);
    let scale = (512 - usize::from(endgame)) / 2;
    &SCALED[scale - 128]
}

// At the source no attacker is removed. Both support price and relation
// depend only on the cheapest tier and the exact profile sum. Include the
// empty profile as its own class. The five disjoint class ranges are
// 0..=1, 2..=3, 4..=8, 9..=16 and 17..=27.
const CLASSES: [u8; 256] = {
    let mut classes = [0; 256];
    let mut i = 0;
    while i < 256 {
        let base = match i {
            0..=1 => 0,
            2..=3 => 1,
            4..=15 => 3,
            16..=63 => 8,
            _ => 16,
        };
        classes[i] = base + profile_sum(i as u8);
        i += 1;
    }
    classes
};

// Low six bits give the full support deduction, including ties and 0/0.
// Unfavorable tiers form a suffix in minor, rook, queen order. Its length
// occupies the top two bits, leaving a single threshold test for each kind.
const SOURCE_CLASS: [u8; 1024] = {
    let mut example = [0u8; 32];
    let mut i = 0;
    while i < 256 {
        example[CLASSES[i] as usize] = i as u8;
        i += 1;
    }
    let mut table = [0; 1024];
    i = 0;
    while i < table.len() {
        let own = example[i >> 5];
        let enemy = example[i & 31];
        let index = ((own as usize) << 8) | enemy as usize;
        let minor = (crate::relation_table::RELATIONS[1][index] as u8 == 0) as u8;
        let rook = (crate::relation_table::RELATIONS[2][index] as u8 == 0) as u8;
        let queen = (crate::relation_table::RELATIONS[3][index] as u8 == 0) as u8;
        assert!(minor <= rook && rook <= queen);
        let count = profile_sum(enemy);
        let price = if profile_sum(own) <= count { 5 * count + 2 } else { 0 };
        assert!(price < 64);
        table[i] = ((minor + rook + queen) << 6) | price;
        i += 1;
    }
    table
};

// Pre-expand the class indices so the live source needs one load.
static SOURCE: [u8; 65536] = {
    let mut table = [0; 65536];
    let mut i = 0;
    while i < table.len() {
        let a = CLASSES[i >> 8] as usize;
        let b = CLASSES[i & 255] as usize;
        table[i] = SOURCE_CLASS[(a << 5) | b];
        i += 1;
    }
    table
};

#[inline]
fn source_info(own: u8, enemy: u8) -> u8 {
    SOURCE[((own as usize) << 8) | enemy as usize]
}

// Orient the source once. The low four index bits encode pawn-supported
// knight, unfavorable relation and direct categories clipped to three.
// Deduction <= 3 * 12 + 21 = 57, so bit six can carry the query count.
static LOW_PENALTIES: [u8; 1024] = {
    let mut table = [0; 1024];
    let mut i = 0;
    while i < table.len() {
        let rank = i >> 7;
        let file = (i >> 4) & 7;
        let exempt = i & 8 != 0
            && ((file >= 2 && file <= 5 && rank >= 2 && rank <= 5)
                || ((file == 3 || file == 4) && rank == 6));
        let categories = (i & 3) as u8;
        if !exempt {
            let mut penalty = LOW_MOBILITY[rank][file] * (3 - categories);
            if categories < 2 {
                if i & 4 != 0 {
                    penalty += if categories == 0 { 21 } else { 6 };
                }
                penalty |= 64;
            }
            table[i] = penalty;
        }
        i += 1;
    }
    table
};

#[inline]
fn low_penalty<const K: usize>(
    color: Color, source: Square, own: u8, info: u8, categories: u32,
) -> u8 {
    let square = source.0 as usize ^ (56 * color.index());
    let limit = match K {
        1 | 2 => 192,
        3 => 128,
        4 => 64,
        _ => unreachable!(),
    };
    let knight = usize::from(K == 1 && own >= 64);
    let unfavorable = usize::from(info >= limit);
    LOW_PENALTIES[(square << 4) | (knight << 3) | (unfavorable << 2) | categories as usize]
}

#[inline]
pub(super) fn row<const K: usize>(color: Color, source: Square, king: Square) -> &'static Row {
    let index = match K {
        1 => 0,
        2 => 1,
        4 => 2,
        3 => {
            let rank = relative_rank(color, king);
            let bonus = rank == 7 || (rank == 6 && king.file() >= 6);
            3 + 8 * usize::from(bonus) + source.file() as usize
        }
        _ => unreachable!(),
    };
    &ROWS[color.index()][index]
}

#[derive(Default, Clone, Copy)]
#[cfg_attr(test, derive(Debug, PartialEq, Eq))]
pub(super) struct Totals(u32);

impl Totals {
    // Each weighted sum contains the numerator plus category units.
    // Extra visits contribute only the numerator and each costs one
    // query, even for a zero category. Geometric bounds above still hold.
    #[inline]
    pub(super) fn from_sums(direct: u32, extra: u32, queries: u32) -> Self {
        Self(direct + (extra & (CATEGORY - 1)) + queries * QUERY)
    }

    #[inline]
    pub(super) fn direct(&mut self, category: u8, weight: u16) {
        self.0 += u32::from(category) * u32::from(weight);
    }

    #[inline]
    pub(super) fn additional(&mut self, category: u8, weight: u16) {
        // Additional visits have no direct category, but always cost a
        // query, even if the category returned is zero.
        self.0 += QUERY + u32::from(category) * (u32::from(weight) & (CATEGORY - 1));
    }

    #[inline]
    pub(super) fn score<const K: usize>(
        self,
        map: &Influence,
        color: Color,
        source: Square,
        curve: &Curve,
    ) -> (i64, u64) {
        let denominator_shift = match K {
            1 => 2,
            2 => 1,
            3 | 4 => 4,
            _ => unreachable!(),
        };
        // All rows reach the maximum by raw 238. Saturate the raw
        // index to a byte to keep the whole table at 129 x 256 bytes.
        let raw = (self.0 & (CATEGORY - 1)) >> denominator_shift;
        let mut score = i32::from(curve[raw.min(255) as usize]);
        let own = map.code(color, source);
        let enemy = map.code(color.opponent(), source);
        let info = source_info(own, enemy);
        score -= i32::from(info & 63);
        let mut queries = self.0 / QUERY;
        let categories = (self.0 % QUERY) / CATEGORY;
        if categories < 3 {
            let low = low_penalty::<K>(color, source, own, info, categories);
            score -= i32::from(low & 63);
            queries += u32::from(low >> 6);
        }
        (i64::from(score), u64::from(queries))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn population_sums_match_each_original_square_and_rank_subset() {
        fn compare_row<const K: usize>(color: Color) {
            let row = row::<K>(color, Square(0), Square(0));
            for rank in 0..8 {
                for subset in 0..256u64 {
                    let hits = subset << (8 * rank);
                    let expected: u32 = (0..8)
                        .filter(|&f| subset & (1u64 << f) != 0)
                        .map(|f| u32::from(row[8 * rank + f]))
                        .sum();
                    assert_eq!(weighted_mask::<K>(color, hits), expected);
                }
            }
            assert_eq!(weighted_mask::<K>(color, u64::MAX),
                       row.iter().map(|&x| u32::from(x)).sum::<u32>());
        }
        for color in [Color::White, Color::Black] {
            compare_row::<1>(color);
            compare_row::<2>(color);
            compare_row::<4>(color);
        }
    }

    #[test]
    fn every_destination_and_king_gate() {
        for color in [Color::White, Color::Black] {
            let values = &DESTINATION_VALUES[color.index()];
            for king in (0..64).map(Square) {
                let oriented = if color == Color::Black {
                    king.0 ^ 56
                } else {
                    king.0
                };
                let bonus = usize::from(oriented >= 54);
                for source in (0..64).map(Square) {
                    let rook = row::<3>(color, source, king);
                    for t in 0..64 {
                        let direction = if source.file() as usize == t % 8 {
                            2
                        } else {
                            1
                        };
                        let base = u32::from(values[0][t]);
                        assert_eq!(
                            u32::from(rook[t]),
                            CATEGORY + 5 * direction * u32::from(values[bonus][t])
                        );
                        assert_eq!(
                            u32::from(row::<1>(color, source, king)[t]),
                            CATEGORY + 3 * base
                        );
                        assert_eq!(u32::from(row::<2>(color, source, king)[t]), CATEGORY + base);
                        assert_eq!(
                            u32::from(row::<4>(color, source, king)[t]),
                            CATEGORY + 5 * base
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn packed_fields_never_carry_at_geometric_extrema() {
        // Deliberately overestimate every horizontal and vertical rook
        // square and every queen destination at once.
        for (count, numerator, vertical, expected) in
            [(14, 5 * 47, 7, 14805), (27, 5 * 23, 0, 9315)]
        {
            for directs in 0..=count {
                let mut totals = Totals::default();
                for t in 0..count {
                    let w = CATEGORY as u16 + numerator * if t < vertical { 2 } else { 1 };
                    if t < directs {
                        totals.direct(3, w);
                    } else {
                        totals.additional(3, w);
                    }
                }
                assert_eq!(totals.0 % CATEGORY, expected);
                assert_eq!((totals.0 % QUERY) / CATEGORY, 3 * directs);
                assert_eq!(totals.0 / QUERY, count - directs);
                totals.additional(0, CATEGORY as u16);
                assert_eq!(totals.0 / QUERY, count - directs + 1);
            }
        }
    }

    fn compare<const K: usize>(
        map: &Influence,
        color: Color,
        source: Square,
        total: u32,
        categories: u32,
        endgame: u16,
    ) {
        let m = Mobility {
            total: total.into(),
            categories: categories.into(),
            queries: 9,
        };
        let numerator = match K {
            1 => 3,
            2 => 1,
            _ => 5,
        };
        let packed = Totals(numerator * total + categories * CATEGORY + 9 * QUERY);
        assert_eq!(
            packed.score::<K>(map, color, source, curve(endgame)),
            piece_score_kind::<K>(map, color, source, m, endgame)
        );
    }

    #[test]
    fn each_scaled_curve_matches_both_rounds_at_every_raw_index() {
        for endgame in 0..=256u16 {
            let scale = (512 - i64::from(endgame)) / 2;
            for raw in 0..1024usize {
                let score = curve(endgame)[raw.min(255)];
                let index = ((scale * raw as i64 + 128) / 256).min(119);
                assert_eq!(score, CURVE[index as usize]);
            }
        }
    }

    #[test]
    fn every_phase_and_total_through_saturation() {
        let map = Influence {
            profiles: [[0; 64]; 2],
        };
        for endgame in 0..=256 {
            for total in 0..=21 * 3 * 47 {
                if total <= 8 * 3 * 23 {
                    compare::<1>(&map, Color::White, Square(0), total, 24, endgame);
                }
                if total <= 13 * 3 * 23 {
                    compare::<2>(&map, Color::White, Square(0), total, 39, endgame);
                }
                compare::<3>(&map, Color::White, Square(0), total, 42, endgame);
                if total <= 27 * 3 * 23 {
                    compare::<4>(&map, Color::White, Square(0), total, 81, endgame);
                }
            }
        }
    }

    #[test]
    fn source_classes_preserve_all_prices_and_unfavorable_tiers() {
        for own in 0..=255u8 {
            for enemy in 0..=255u8 {
                let info = source_info(own, enemy);
                let price = if profile_sum(own) <= profile_sum(enemy) {
                    5 * profile_sum(enemy) + 2
                } else {
                    0
                };
                assert_eq!(info & 63, price);
                for (kind, limit) in [
                    (PieceKind::Knight, 192),
                    (PieceKind::Bishop, 192),
                    (PieceKind::Rook, 128),
                    (PieceKind::Queen, 64),
                ] {
                    assert_eq!(info >= limit, relation(own, enemy, kind) == Relation::Unfavorable);
                }
            }
        }
    }

    #[test]
    fn supported_knight_exemption_uses_the_oriented_square_and_query_gate() {
        let mut map = Influence { profiles: [[0; 64]; 2] };
        for color in [Color::White, Color::Black] {
            for own in [0, 63, 64, 255] {
                map.profiles[color.index()].fill(own);
                for enemy in [0, 64] {
                    map.profiles[color.opponent().index()].fill(enemy);
                    for square in 0..64 {
                        for categories in [0, 1, 2, 3, 24] {
                            compare::<1>(&map, color, Square(square), 37, categories, 99);
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn every_source_profile_pair_and_penalty_threshold() {
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        for own in 0..=255 {
            for enemy in 0..=255 {
                let source = Square((own ^ enemy) & 63);
                let color = if enemy < 128 {
                    Color::White
                } else {
                    Color::Black
                };
                map.profiles[color.index()][source.0 as usize] = own;
                map.profiles[color.opponent().index()][source.0 as usize] = enemy;
                for c in 0..=3 {
                    compare::<1>(&map, color, source, 37, c, 99);
                    compare::<2>(&map, color, source, 37, c, 99);
                    compare::<3>(&map, color, source, 37, c, 99);
                    compare::<4>(&map, color, source, 37, c, 99);
                }
            }
        }
    }
}
