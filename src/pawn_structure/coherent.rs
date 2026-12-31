//! Direct construction of the packed entry for a validated position.
//! Only misses reach this code. All order-sensitive fields are produced
//! from the maintained pawn prefix, including on a group replacement.
use super::{Color, Influence, PieceKind, Position, Retained, Weakness};

#[inline]
fn south(mut x: u64) -> u64 {
    x |= x >> 8;
    x |= x >> 16;
    x |= x >> 32;
    x >> 8
}

#[inline]
fn north(mut x: u64) -> u64 {
    x |= x << 8;
    x |= x << 16;
    x |= x << 32;
    x << 8
}

const FILE_A: u64 = 0x0101_0101_0101_0101;
const FILE_H: u64 = FILE_A << 7;

#[inline]
fn adjacent(x: u64) -> (u64, u64) {
    ((x & !FILE_A) >> 1, (x & !FILE_H) << 1)
}

#[inline]
fn either(x: u64) -> u64 {
    let (left, right) = adjacent(x);
    left | right
}

#[inline]
fn count(x: u64) -> i32 {
    x.count_ones() as i32
}

pub(super) fn fresh(
    position: &Position,
    map: &Influence,
    profiles: Option<&[[u64; 8]; 2]>,
) -> Retained {
    let [a, b, c, black] = *position.attack_planes();
    let all = a & !(b | c);
    let pawns = [all & !black, all & black];
    let mut result = Retained { identity: position.pawn, pawns, ..Retained::EMPTY };
    let lower = pawns.map(south);
    let upper = pawns.map(north);
    for side in [Color::White, Color::Black] {
        let i = side.index();
        let enemy = i ^ 1;
        let own = pawns[i];
        if own == 0 {
            continue;
        }
        let (ahead, behind, opposing, blocked) = match side {
            Color::White => (lower[i], upper[i], lower[enemy], pawns[enemy] >> 8),
            Color::Black => (upper[i], lower[i], upper[enemy], pawns[enemy] << 8),
        };
        let candidates = !(ahead | opposing | either(opposing));
        let beside = either(own);
        let (near_l, near_r) = adjacent(own | (own << 8) | (own >> 8));
        // Count each near file once plus once more for a level pawn.
        let supported = beside | (near_l & near_r);
        let support = 2 * count(own & supported) - 3 * count(own & !(near_l | near_r));
        let (left, right) = adjacent(own | ahead | behind);
        let isolated = !(left | right);
        let doubled = own & ahead;
        let alone = doubled & isolated;
        // Search uses weight 1024. At this weight the rounded penalty is
        // the integer penalty, including 34 on an isolated edge file.
        let penalty = 13 * count(doubled & (left ^ right))
            + 19 * count(alone)
            + 15 * count(alone & (FILE_A | FILE_H));
        result.base_score[i] = support - penalty;
        let no_behind = !either(behind);
        let order = position.piece_squares(side, PieceKind::Pawn);
        if let Some(profiles) = profiles {
            // The evaluator already has the normalized bytes as planes.
            // Bit 6 OR bit 7 is exactly code >= 64, including carries.
            let danger = profiles[enemy][6] | profiles[enemy][7];
            let exposed = if side == Color::White { danger >> 8 } else { danger << 8 };
            let eligible = !isolated & no_behind;
            let backward = eligible & !beside;
            let blocked_back = backward & blocked;
            let exposed_back = backward & !blocked & exposed;
            let exposed_level = eligible & beside & exposed;
            // Disjoint classes 1, 2, 3, 4. Project back to chronological
            // descriptor slots only once. Preserve even unflagged squares.
            let lo = isolated | exposed_back;
            let mid = blocked_back | exposed_back;
            let hi = exposed_level;
            if own & (lo | mid | hi | candidates) == 0 {
                result.squares[i][..order.len()].copy_from_slice(order);
                continue;
            }
            const CLASS: [Weakness; 8] = [
                Weakness::None, Weakness::Isolated, Weakness::BlockedBackward,
                Weakness::ExposedBackward, Weakness::ExposedLevel,
                Weakness::None, Weakness::None, Weakness::None,
            ];
            let mut weak = 0u8;
            let mut passed = 0u8;
            for (j, &square) in order.iter().enumerate() {
                let t = square.0;
                let code = ((lo >> t) & 1) | (((mid >> t) & 1) << 1) | (((hi >> t) & 1) << 2);
                result.squares[i][j] = square;
                result.weakness[i][j] = CLASS[code as usize];
                weak |= u8::from(code != 0) << j;
                passed |= (((candidates >> t) & 1) as u8) << j;
            }
            result.weak[i] = weak;
            result.candidates[i] = passed;
            continue;
        }
        for (j, &square) in order.iter().enumerate() {
            let bit = 1u64 << square.0;
            let weakness = if isolated & bit != 0 {
                Weakness::Isolated
            } else if no_behind & bit == 0 {
                Weakness::None
            } else if beside & bit == 0 && blocked & bit != 0 {
                Weakness::BlockedBackward
            } else {
                // A profile may carry into or out of its top two bits.
                // Use the supplied normalized byte even on a cache miss.
                let step = if side == Color::White { 1 } else { -1 };
                let next = square.offset(0, step).expect("pawn on a promotion rank");
                if map.code(side.opponent(), next) < 64 {
                    Weakness::None
                } else if beside & bit == 0 {
                    Weakness::ExposedBackward
                } else {
                    Weakness::ExposedLevel
                }
            };
            result.squares[i][j] = square;
            result.weakness[i][j] = weakness;
            result.weak[i] |= u8::from(weakness != Weakness::None) << j;
            result.candidates[i] |= u8::from(candidates & bit != 0) << j;
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    use super::super::{fresh as reference, PawnCache};
    use crate::types::Piece;

    fn planes(map: &Influence) -> [[u64; 8]; 2] {
        core::array::from_fn(|i| core::array::from_fn(|bit| {
            map.profiles[i].iter().enumerate().fold(0, |mask, (sq, &code)| {
                mask | (u64::from((code >> bit) & 1) << sq)
            })
        }))
    }

    #[test]
    fn high_bits_classify_both_colors_only_on_a_miss() {
        let mut p = Position::from_fen("7k/2pp4/8/8/8/8/2PP4/K7 w - - 0 1").unwrap();
        p.pawn = 128;
        p.squares[0][..2].reverse();
        let mut other = Position::from_fen("7k/8/8/p7/7P/8/8/K7 b - - 0 1").unwrap();
        other.pawn = p.pawn;
        for byte in [0, 63, 64, 127, 128, 191, 192, 255] {
            let mut cache = PawnCache::new();
            let mut map = Influence { profiles: [[0; 64]; 2] };
            map.profiles[1][18] = byte; // c3
            map.profiles[0][43] = byte; // d6
            let expected = reference(&p, &map, [1024; 2]);
            let (stored, hit) = cache.for_search(&p, &map, Some(&planes(&map)));
            assert!(!hit);
            assert_eq!(stored.unpack(), expected);
            for side in [Color::White, Color::Black] {
                let exposed = expected.pawn_slice(side).iter()
                    .filter(|d| d.weakness == Weakness::ExposedLevel).count();
                assert_eq!(exposed, usize::from(byte >= 64));
            }
            let other_map = Influence::build(&other);
            let (stale, hit) = cache.for_search(&other, &other_map, Some(&planes(&other_map)));
            assert!(hit);
            assert_eq!(stale.unpack(), expected);
        }
    }

    #[test]
    fn file_masks_and_order_match_fresh_descriptors() {
        let mut seed = 0x8dea_2bd4_e65c_13a5u64;
        let mut random = || {
            seed ^= seed << 7;
            seed ^= seed >> 9;
            seed ^= seed << 18;
            seed
        };
        let empty = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        for sample in 0..4096 {
            let mut p = empty;
            for side in [Color::White, Color::Black] {
                let i = side.index();
                let n = (random() % 9) as usize;
                p.squares[i][n] = p.squares[i][0];
                p.counts[i][0] = n as u8;
                for slot in 0..n {
                    let index = loop {
                        let sq = (random() % 48 + 8) as usize;
                        if p.board[sq].is_empty() {
                            break sq;
                        }
                    };
                    p.squares[i][slot] = crate::types::Square(index as u8);
                    p.board[index] = Piece::new(side, PieceKind::Pawn);
                }
            }
            p.recompute_derived();
            let mut map = Influence::build(&p);
            if sample % 2 == 0 {
                for byte in map.profiles.iter_mut().flatten() {
                    *byte = random() as u8;
                }
            }
            let expected = reference(&p, &map, [1024; 2]);
            let packed = Retained::pack(p.pawn, &expected);
            let profiles = planes(&map);
            for supplied in [None, Some(&profiles)] {
                let actual = fresh(&p, &map, supplied);
                assert_eq!(actual.unpack(), expected, "{}", p.placement());
                assert_eq!(actual.pawns, packed.pawns);
                assert_eq!(actual.weak, packed.weak);
                assert_eq!(actual.candidates, packed.candidates);
            }
        }
    }

    #[test]
    fn mixed_public_and_search_builders_keep_collisions_and_zero_hits() {
        let mut cache = PawnCache::new();
        let mut control = PawnCache::new();
        let mut a = Position::from_fen("7k/p1p2p2/1p1P4/2P2P2/P6P/P1P5/P7/K7 w - - 0 1").unwrap();
        let mut b = Position::from_fen("7k/7p/2p1pp1p/3p3p/8/4P3/1P1P4/K7 w - - 0 1").unwrap();
        a.squares[0][..8].reverse();
        for (id, use_b) in [(0, false), (128, false), (128, true), (0, true), (0, false)] {
            let p = if use_b { &mut b } else { &mut a };
            p.pawn = id;
            let map = Influence::build(p);
            let (selected, reused) = cache.for_search(p, &map, None);
            let expected = control.select(p, &map);
            assert_eq!((selected.unpack(), reused), (expected.structure, expected.reused));
            assert_eq!(cache.select(p, &map), control.select(p, &map));
        }
        // Publicly inserted order must remain visible even on a stale hit.
        a.pawn = 256;
        b.pawn = a.pawn;
        let map = Influence::build(&a);
        let mut custom = a.squares[0];
        custom[..8].reverse();
        let order = [&custom[..8], a.piece_squares(Color::Black, PieceKind::Pawn)];
        let stored = cache.select_with_order(&a, &map, order);
        assert!(!stored.reused);
        let (stale, hit) = cache.for_search(&b, &Influence::build(&b), None);
        assert!(hit);
        assert_eq!(stale.unpack(), stored.structure);
    }
}
