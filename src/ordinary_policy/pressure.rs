//! Compare the authoritative enemy profiles, including supplied maps.
//! A move often leaves all or nearly all bytes of the king ring intact.
use super::*;

static MULTIPLICITY: [u8; 256] = {
    let mut counts = [0; 256];
    let mut i = 0;
    while i < 256 {
        counts[i] = profile_sum(i as u8);
        i += 1;
    }
    counts
};

// Each lane represents one square. Test the full byte, including bit 7.
#[inline(always)]
fn masks(old: &[u8; 16], new: &[u8; 16]) -> (u16, u16) {
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    {
        use core::arch::wasm32::*;
        // SAFETY: both arguments have 16 initialized bytes. v128_load
        // accepts unaligned pointers and simd128 is enabled.
        let (x, y) = unsafe {
            (v128_load(old.as_ptr().cast()), v128_load(new.as_ptr().cast()))
        };
        (i8x16_bitmask(i8x16_ne(x, y)), i8x16_bitmask(i8x16_ne(y, u8x16_splat(0))))
    }
    #[cfg(target_arch = "x86_64")]
    {
        use core::arch::x86_64::*;
        // SAFETY: SSE2 is baseline. The unaligned loads read the two
        // complete 16-byte arrays, with no padding or overread.
        unsafe {
            let x = _mm_loadu_si128(old.as_ptr().cast());
            let y = _mm_loadu_si128(new.as_ptr().cast());
            let equal = _mm_movemask_epi8(_mm_cmpeq_epi8(x, y)) as u16;
            let empty = _mm_movemask_epi8(_mm_cmpeq_epi8(y, _mm_setzero_si128())) as u16;
            (!equal, !empty)
        }
    }
    #[cfg(not(any(target_arch = "x86_64", all(target_arch = "wasm32", target_feature = "simd128"))))]
    {
        let (mut diff, mut live) = (0, 0);
        for i in 0..16 {
            diff |= u16::from(old[i] != new[i]) << i;
            live |= u16::from(new[i] != 0) << i;
        }
        (diff, live)
    }
}

#[inline(always)]
fn changed_ring(
    old: &[u8; 64], new: &[u8; 64], mut diff: u64, live: u64,
) -> bool {
    // An increase requires a changed square with nonzero current support.
    if diff & live == 0 {
        return false;
    }
    let mut gain = 0i32;
    while diff != 0 {
        let i = diff.trailing_zeros() as usize;
        diff &= diff - 1;
        let before = MULTIPLICITY[old[i] as usize];
        let after = MULTIPLICITY[new[i] as usize];
        if after > before && after > 1 {
            return true;
        }
        // Unchanged multiplicities cancel. Include removals as well.
        gain += i32::from(after) - i32::from(before);
    }
    // With one live square, a net gain above one unit of final support
    // would already have triggered the individual test on that square.
    // With two or more live squares the new total is at least two.
    gain > 0 && live.count_ones() > 1
}

#[inline(always)]
fn profile_masks(old: &[u8; 64], new: &[u8; 64]) -> (u64, u64) {
    let chunk = |i: usize| masks(
        old[i..i + 16].try_into().unwrap(),
        new[i..i + 16].try_into().unwrap(),
    );
    let (d0, a0) = chunk(0);
    let (d1, a1) = chunk(16);
    let (d2, a2) = chunk(32);
    let (d3, a3) = chunk(48);
    let pack = |a, b, c, d| {
        u64::from(a) | (u64::from(b) << 16) | (u64::from(c) << 32) | (u64::from(d) << 48)
    };
    (pack(d0, d1, d2, d3), pack(a0, a1, a2, a3))
}

#[cfg(test)]
fn pressure(king: Square, old: &[u8; 64], new: &[u8; 64]) -> bool {
    let (diff, live) = profile_masks(old, new);
    let ring = crate::attacks::influence_king_targets(king);
    changed_ring(old, new, diff & ring, live & ring)
}

// Return None when pressure suppresses the threat query. Otherwise the
// caller charges the exact query count, even if the maximum is zero.
#[cfg_attr(target_arch = "wasm32", inline(never))]
pub(crate) fn threat_if_quiet(
    position: &Position, root: &RootContext, previous: &Influence,
    map: &Influence, progress: i32, coherent: bool,
) -> Option<Threat> {
    if !coherent {
        return (!king_pressure(position, previous, map))
            .then(|| material_threat(position, root, map, progress));
    }
    let side = position.side;
    let enemy = side.opponent();
    let [a, b, c, black] = *position.attack_planes();
    let ours = if side == Color::White { (a | b | c) ^ black } else { black };
    let king = Square((ours & b & c).trailing_zeros() as u8);
    let ring = crate::attacks::influence_king_targets(king);
    let old = &previous.profiles[enemy.index()];
    let new = &map.profiles[enemy.index()];
    let (diff, live) = profile_masks(old, new);
    if changed_ring(old, new, diff & ring, live & ring) {
        return None;
    }

    // The same live mask selects every enemy-supported friendly nonking.
    // On an admitted placement tags 1..=5 are the five nonking kinds.
    // The only observable reductions are query count and maximum.
    let mut potential = live & ours & !(b & c);
    let mut result = Threat::default();
    let counts = position.counts[side.index()];
    let sparse = counts[0] <= 2;
    let few_pieces = counts[1..5].iter().map(|&n| n as u16).sum::<u16>() <= 2;
    while potential != 0 {
        let i = potential.trailing_zeros() as usize;
        potential &= potential - 1;
        let kind = position.board[i].kind();
        result.queries += 1;
        let category = relation(map.profiles[side.index()][i], new[i], kind);
        if category == Relation::Favorable {
            continue;
        }
        let mut value = root.squares[side.index()][kind.index()][i] as i32
            + if category == Relation::Contested {
                20
            } else {
                root.values[side.index()][kind.index()]
            };
        if sparse && (kind == PieceKind::Pawn || few_pieces) {
            value += 600;
        }
        result.value = result.value.max(value);
    }

    // An enemy pawn may advance into an empty square or capture one of
    // our pieces on either diagonal (including the king). Only the
    // existence of at least one promotion can affect this maximum.
    let candidates = a & !(b | c) & !ours;
    let adjacent = ((ours << 1) & !0x0101_0101_0101_0101) | ((ours >> 1) & !0x8080_8080_8080_8080);
    let open = !(a | b | c) | adjacent;
    let promote = if enemy == Color::White {
        candidates & (open >> 8) & (0xff << 48)
    } else {
        candidates & (open << 8) & (0xff << 8)
    };
    if promote != 0 {
        result.value = result.value.max(
            750 + if enemy == Color::White {
                (-progress).max(0)
            } else {
                progress.max(0)
            },
        );
    }
    Some(result)
}

#[test]
fn ring_changes_match_absolute_sums_for_all_kings_and_synthetic_bytes() {
    fn check(king: Square, old: &[u8; 64], new: &[u8; 64]) {
        let (mut before, mut after) = (0i32, 0i32);
        let mut individual = false;
        for dy in -1..=1 {
            for dx in -1..=1 {
                if dx == 0 && dy == 0 {
                    continue;
                }
                if let Some(sq) = king.offset(dx, dy) {
                    let x = profile_sum(old[usize::from(sq.0)]);
                    let y = profile_sum(new[usize::from(sq.0)]);
                    individual |= y > x && y > 1;
                    before += i32::from(x);
                    after += i32::from(y);
                }
            }
        }
        assert_eq!(pressure(king, old, new), individual || (after > before && after > 1),
                   "king {king:?}, old {old:?}, new {new:?}");
    }

    let mut state = 0x7873_dda6_84db_4874u64;
    let mut next = || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state
    };
    for square in 0..64 {
        let king = Square(square);
        for i in 0..64 {
            // Isolated gain of one, solitary high bit, new single
            // contested by removed support, unchanged second attack.
            for byte in [1, 2, 4, 16, 64, 128, 255] {
                let mut new = [0; 64];
                new[i] = byte;
                check(king, &[0; 64], &new);
                let mut old = [0; 64];
                old[(i + 1) & 63] = 4;
                check(king, &old, &new);
                new[(i + 1) & 63] = 4;
                check(king, &old, &new);
            }
        }
        for trial in 0..1024 {
            let mask = [0xff, 0x33, 1, 0][trial & 3];
            let old = core::array::from_fn(|_| (next() as u8) & mask);
            let mut new = old;
            for _ in 0..[1, 3, 12, 64][trial / 256] {
                let v = next();
                new[v as usize & 63] = (v >> 23) as u8;
            }
            check(king, &old, &new);
            check(king, &new, &old);
        }
    }
}

#[test]
fn tentative_threat_matches_independent_gates_scores_and_queries() {
    use crate::movegen::{generate_legal, MoveList};
    let mut random = 0xf5bcee1aec46890du64;
    let mut next = || {
        random ^= random << 13;
        random ^= random >> 7;
        random ^= random << 17;
        random
    };
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "r3k2r/pp5p/1q2P3/3pP3/8/8/PPP3P1/R3K2R w KQkq d6 0 1",
        "3k4/P5P1/8/8/8/8/1p5p/3K4 w - - 0 1",
        "1q4k1/1P6/8/8/8/8/6p1/2K4R b - - 0 1",
    ] {
        let start = Position::from_fen(fen).unwrap();
        let mut p = start;
        let mut root = RootContext::neutral(&p);
        let mut list = MoveList::new();
        for i in 0..384 {
            if i % 48 == 0 {
                p = start;
            }
            if i % 2 == 1 {
                root.values = core::array::from_fn(|_| {
                    core::array::from_fn(|_| (next() % 3001) as i32 - 1500)
                });
                root.squares = core::array::from_fn(|_| {
                    core::array::from_fn(|_| core::array::from_fn(|_| next() as i16))
                });
            } else {
                root = RootContext::neutral(&start);
            }
            let generated = Influence::build(&p);
            let supplied = Influence {
                profiles: core::array::from_fn(|_| core::array::from_fn(|_| {
                    let b = next();
                    if b & 3 == 0 { 0 } else { (b >> 8) as u8 }
                })),
            };
            let progress = (next() % 2001) as i32 - 1000;
            for old in [&generated, &supplied] {
                for map in [&generated, &supplied] {
                    let expected = (!king_pressure(&p, old, map))
                        .then(|| material_threat(&p, &root, map, progress));
                    for coherent in [true, false] {
                        assert_eq!(threat_if_quiet(&p, &root, old, map, progress, coherent), expected);
                    }
                }
            }
            generate_legal(&p, &mut list);
            p = if list.len == 0 {
                start
            } else {
                p.played_unchecked(list.moves[next() as usize % list.len])
            };
        }
    }
}

#[test]
fn promotion_targets_stay_on_the_correct_rank_at_the_edge() {
    let zero = Influence { profiles: [[0; 64]; 2] };
    for (fen, value) in [
        ("N7/P6k/8/8/8/8/8/4K3 b - - 0 1", 0),
        ("Nr6/P6k/8/8/8/8/8/4K3 b - - 0 1", 807),
    ] {
        let p = Position::from_fen(fen).unwrap();
        let root = RootContext::neutral(&p);
        for coherent in [false, true] {
            assert_eq!(threat_if_quiet(&p, &root, &zero, &zero, -57, coherent),
                Some(Threat { value, queries: 0 }));
        }
    }
}
