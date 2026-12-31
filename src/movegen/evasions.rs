//! Full evasion order for coherent checked positions. Reverse the search:
//! the checker and its interposition squares are usually a very short list.
use super::{Checkers, GenerationSafety, MoveList, PROMOTIONS};
use crate::attacks::influence_pawn_targets;
use crate::geometry::{DIRECTIONS, KNIGHT};
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, Square};

#[inline]
fn take(mask: &mut u64, increasing: bool) -> Square {
    debug_assert_ne!(*mask, 0);
    let square = if increasing {
        mask.trailing_zeros()
    } else {
        63 - mask.leading_zeros()
    };
    *mask ^= 1u64 << square;
    Square(square as u8)
}

// A stride of 16 distinguishes all displacements on an 8x8 board.
// Knight jumps cannot coincide with slider steps. For sliders, nearer
// squares on the same ray precede farther ones.
const fn order_by_delta() -> [u8; 239] {
    let mut order = [0; 239];
    let mut dir = 0;
    while dir < 8 {
        let (df, dr) = KNIGHT[dir];
        order[(119 + 16 * dr as i32 + df as i32) as usize] = dir as u8;
        let (df, dr) = DIRECTIONS[dir];
        let mut step = 1;
        while step <= 7 {
            order[(119 + step * (16 * dr as i32 + df as i32)) as usize] =
                8 * dir as u8 + step as u8;
            step += 1;
        }
        dir += 1;
    }
    order
}

static ORDER: [u8; 239] = order_by_delta();

fn restore_order(position: &Position, moves: &mut [Move]) {
    // Reconstruct the full generator's type and within-type chronology.
    // Compute the secondary direction key only for a shared source.
    let mut slots = [0u8; 64];
    for (i, &from) in position.squares[position.side.index()].iter().enumerate() {
        if from.0 >= 64 {
            break;
        }
        slots[from.0 as usize] = i as u8;
    }
    let index = |s: Square| usize::from(s.0 + 8 * s.rank());
    let precedes = |a: Move, b: Move| {
        if a.from() != b.from() {
            return slots[a.from().0 as usize] < slots[b.from().0 as usize];
        }
        let base = 119 - index(a.from());
        ORDER[base + index(a.to())] < ORDER[base + index(b.to())]
    };
    for i in 1..moves.len() {
        let item = moves[i];
        let mut j = i;
        while j != 0 && precedes(item, moves[j - 1]) {
            moves[j] = moves[j - 1];
            j -= 1;
        }
        moves[j] = item;
    }
}

#[inline]
fn pawn_reply(list: &mut MoveList, from: Square, to: Square) {
    if matches!(to.rank(), 0 | 7) {
        for kind in PROMOTIONS {
            list.push(Move::new(from, to, MoveKind::Promotion(kind)));
        }
    } else {
        list.push(Move::new(from, to, MoveKind::Ordinary));
    }
}

/// EP has already run, even on double checks. The caller appends king
/// moves last. All other candidates must answer one and only one checker.
pub(super) fn nonking(
    position: &Position,
    list: &mut MoveList,
    safety: &GenerationSafety,
    checkers: Checkers,
) {
    let side = position.side;
    let white = side == Color::White;
    let [a, b, c, black] = *position.attack_planes();
    let kings = b & c;
    let targets = safety.evasion_destinations & !kings;
    if targets == 0 {
        return; // Multiple checks, or an adjacent enemy king.
    }
    debug_assert_eq!(checkers.len, 1);
    let checker = checkers.squares[0];
    let own = if white { !black } else { black };
    let pawns = a & !(b | c);
    // Every destination removes the sole check. A new attack can only
    // come from uncovering an enemy slider. No pin ray can contain any
    // evasion target: the checking ray is clear up to its enemy checker.
    // A checking knight lies off every ray. Thus exclude pinned sources
    // once, even for promotion replies. EP was handled separately.
    let view = position.attack_view();
    let pinned = view.absolute_pins(safety.king, side);
    let ours = pawns & own & !pinned;

    // Pawn interpositions come first, outward from the king. A target
    // cannot have both a single and a double push since the latter needs
    // an empty intermediate square. No chronological tie is possible.
    let occupied = a | b | c;
    let (single, double) = if white {
        let one = (ours << 8) & !occupied;
        (one, (one & (0xff << 16)) << 8)
    } else {
        let one = (ours >> 8) & !occupied;
        (one, (one & (0xff << 40)) >> 8)
    };
    let mut blocks = targets & !occupied & (single | double);
    while blocks != 0 {
        let to = take(&mut blocks, checker.0 > safety.king.0);
        let step = if double & (1 << to.0) != 0 { 16 } else { 8 };
        let from = Square(if white { to.0 - step } else { to.0 + step });
        pawn_reply(list, from, to);
    }
    // Pawn captures follow in increasing file order for White, decreasing
    // for Black. All promotions keep the original four-choice expansion.
    let mut captures = influence_pawn_targets(side.opponent(), checker) & ours;
    while captures != 0 {
        let from = take(&mut captures, white);
        pawn_reply(list, from, checker);
    }

    // Knight and slider moves share an exact reverse attack query. Every
    // target here is empty or the opposing nonking checker.
    let start = list.len;
    let mut remaining = targets;
    while remaining != 0 {
        let to = take(&mut remaining, true);
        let mut sources = view.attackers(to, side) & !(pawns | kings | pinned);
        while sources != 0 {
            let from = take(&mut sources, true);
            list.push(Move::new(from, to, MoveKind::Ordinary));
        }
    }
    if list.len > start + 1 {
        restore_order(position, &mut list.moves[start..list.len]);
    }
}
