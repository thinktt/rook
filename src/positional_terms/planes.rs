//! Search-only pattern terms from maintained placement planes.
use super::PAWN;

// At a given shade each source has a unique forward square on the
// other shade. Mark both with the same three bits of half the weight.
static BISHOP: [[[u64; 3]; 2]; 2] = {
    let mut masks = [[[0u64; 3]; 2]; 2];
    let mut side = 0usize;
    while side < 2 {
        let mut relative = 8usize;
        while relative < 56 {
            let file = relative % 8;
            let value = PAWN[relative / 8 - 1][file];
            assert!(value >= 0 && value <= 14 && value % 2 == 0);
            let square = relative ^ (side * 56);
            let ahead = (relative + 8) ^ (side * 56);
            let shade = (square / 8 + file) & 1;
            let mut bit = 0usize;
            while bit < 3 {
                if value & (2 << bit) != 0 {
                    masks[side][shade][bit] |= (1u64 << square) | (1u64 << ahead);
                }
                bit += 1;
            }
            relative += 1;
        }
        side += 1;
    }
    masks
};

#[inline(always)]
pub(super) fn bishop<const BLACK: bool>(piece: u64, friends: u64, enemies: u64) -> i32 {
    debug_assert_eq!(piece.count_ones(), 1);
    const EVEN: u64 = 0xaa55_aa55_aa55_aa55;
    let odd = piece & EVEN == 0;
    let selected = friends & if odd { !EVEN } else { EVEN };
    let forward = if BLACK { selected >> 8 } else { selected << 8 };
    // A blocked pawn contributes twice. Its enemy blocker occupies
    // the otherwise unused shade, so both copies can be counted at once.
    let hits = selected | (forward & enemies);
    let [a, b, c] = BISHOP[BLACK as usize][odd as usize];
    let half = (hits & a).count_ones()
        + 2 * (hits & b).count_ones()
        + 4 * (hits & c).count_ones();
    let rank = (piece.trailing_zeros() >> 3) ^ if BLACK { 7 } else { 0 };
    let multiplier = [8, 8, 7, 6, 5, 5, 5, 5][rank as usize];
    // floor((2 * half * multiplier - 80) / 16), clipped at zero.
    (((half as i32 * multiplier) >> 3) - 5).max(0)
}

#[inline(always)]
pub(super) fn opening<const BLACK: bool>(knights: u64, friends: u64, enemies: u64) -> i32 {
    // Write the clauses in White coordinates. Relative ranks are one-based.
    let flip = if BLACK { 56 } else { 0 };
    let at = |file: u8, rank: u8| 1u64 << ((file + (rank - 1) * 8) ^ flip);
    let c3 = at(2, 3);
    let f3 = at(5, 3);
    let c5 = at(2, 5);
    if ((knights & (c3 | f3)) | (friends & c5)) == 0 {
        return 0;
    }
    let d4 = friends & at(3, 4) != 0;
    let left = (knights & c3 != 0) & (d4 | ((friends | enemies) & at(3, 5) != 0));
    let right = (knights & f3 != 0)
        & (friends & at(5, 4) != 0)
        & (friends & (at(4, 4) | at(4, 5)) != 0);
    let pair = (friends & c5 != 0) & d4;
    let far = enemies & (at(4, 5) | at(4, 6) | at(4, 7)) != 0;
    let near = enemies & at(4, 4) != 0;
    // Both c-file clauses can apply. On the e-file the far penalty wins.
    7 * i32::from(left & (friends & at(2, 4) != 0))
        - 12 * i32::from(left & (friends & at(2, 2) != 0))
        + 7 * i32::from(right)
        - 18 * i32::from(pair & far)
        - 12 * i32::from(pair & !far & near)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::{Color, Piece, PieceKind};
    use crate::position::Position;

    #[test]
    fn mirrored_bishop_weights_double_only_matching_blockers() {
        let mut state = 0x8a13_56ab_aa9e_520cu64;
        let mut random = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state
        };
        for black in [false, true] {
            let flip = if black { 56 } else { 0 };
            for sq in 0..64usize {
                let rank = (sq ^ flip) / 8;
                let multiplier = match rank {
                    0 | 1 => 8,
                    2 => 7,
                    3 => 6,
                    _ => 5,
                };
                for _ in 0..128 {
                    let friends = random() & 0x00ff_ffff_ffff_ff00;
                    let enemies = random() & !friends & 0x00ff_ffff_ffff_ff00;
                    let mut total = 0;
                    for t in 8..56usize {
                        if friends & (1u64 << t) == 0
                            || ((t / 8 + t + sq / 8 + sq) & 1) != 0
                        {
                            continue;
                        }
                        let ahead = if black { t - 8 } else { t + 8 };
                        let copies = if enemies & (1u64 << ahead) != 0 { 2 } else { 1 };
                        total += PAWN[(t ^ flip) / 8 - 1][t & 7] * copies;
                    }
                    let actual = if black {
                        bishop::<true>(1u64 << sq, friends, enemies)
                    } else {
                        bishop::<false>(1u64 << sq, friends, enemies)
                    };
                    assert_eq!(actual, ((total * multiplier - 80).div_euclid(16)).max(0));
                }
            }
        }
    }

    #[test]
    fn knight_and_pawn_conditions_match_literal_mailbox_in_both_directions() {
        let mut p = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        for side in [Color::White, Color::Black] {
            let flip = side.index() * 56;
            // All ternary pawn combinations on the ten observed sites.
            // With no bishops, only the literal mailbox affects raw.
            for mut code in 0..3usize.pow(10) {
                let mut friends = 0;
                let mut enemies = 0;
                for relative in [10, 26, 27, 28, 29, 34, 35, 36, 44, 52] {
                    let t = relative ^ flip;
                    p.board[t] = match code % 3 {
                        0 => Piece::EMPTY,
                        1 => {
                            friends |= 1u64 << t;
                            Piece::new(side, PieceKind::Pawn)
                        }
                        _ => {
                            enemies |= 1u64 << t;
                            Piece::new(side.opponent(), PieceKind::Pawn)
                        }
                    };
                    code /= 3;
                }
                for both in 0..4 {
                    let mut knights = 0;
                    for (mask, relative) in [(1, 18), (2, 21)] {
                        let t = relative ^ flip;
                        p.board[t] = if both & mask != 0 {
                            knights |= 1u64 << t;
                            Piece::new(side, PieceKind::Knight)
                        } else {
                            Piece::EMPTY
                        };
                    }
                    let expected = super::super::patterns_impl::<false>(&p, 128).raw;
                    // The other side can also have a pawn-pair penalty.
                    let actual = if side == Color::White {
                        opening::<false>(knights, friends, enemies)
                            - opening::<true>(0, enemies, friends)
                    } else {
                        opening::<false>(0, enemies, friends)
                            - opening::<true>(knights, friends, enemies)
                    };
                    assert_eq!(actual, expected);
                }
            }
            p.board.fill(Piece::EMPTY);
        }
    }
}
