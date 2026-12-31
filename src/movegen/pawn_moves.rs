//! Ordinary pawn moves on coherent, unchecked boards. Use four source
//! masks and retain the exact source chronology when expanding them.
use super::{GenerationSafety, MoveList, MOVE_CAPACITY};
use crate::position::Position;
use crate::types::{Color, Move, PieceKind};

// The native order on both sides is capture 9, capture 7, step, double.
// Pack the selected destination deltas into consecutive move lanes.
const fn table() -> [(u64, usize); 16] {
    let mut table = [(0, 0); 16];
    let mut flags = 0;
    while flags < 16 {
        let mut i = 0;
        let mut len = 0;
        let mut deltas = 0;
        while i < 4 {
            if flags & (1 << i) != 0 {
                deltas |= [9u64, 7, 8, 16][i] << (6 + 16 * len);
                len += 1;
            }
            i += 1;
        }
        table[flags] = (deltas, len);
        flags += 1;
    }
    table
}

static OPTIONS: [(u64, usize); 16] = table();

// Two EP and two castle moves at most precede this private scratch region.
// Even the final four-lane write fits, including any uncommitted tail.
const _: () = assert!(2 + 2 + 8 * 4 <= MOVE_CAPACITY);

#[inline]
pub(super) fn try_generate(
    position: &Position,
    list: &mut MoveList,
    safety: &GenerationSafety,
) -> bool {
    debug_assert!(!safety.checked);
    let sources = position.piece_squares(position.side, PieceKind::Pawn);
    if sources.is_empty() {
        return true;
    }
    let [a, b, c, black] = *position.attack_planes();
    let white = position.side == Color::White;
    let own = if white { !black } else { black };
    let pawns = own & a & !(b | c);
    let penultimate = if white { 0xffu64 << 48 } else { 0xffu64 << 8 };
    if pawns & (penultimate | safety.pinned) != 0 {
        return false;
    }

    const A: u64 = 0x0101_0101_0101_0101;
    const H: u64 = A << 7;
    let occupied = a | b | c;
    let victims = occupied & !own & !(b & c);
    let (first, second, single, double) = if white {
        let step = !occupied >> 8;
        ((victims & !A) >> 9, (victims & !H) >> 7, step, step & (step >> 8) & (0xff << 8))
    } else {
        let step = !occupied << 8;
        ((victims & !H) << 9, (victims & !A) << 7, step, step & (step << 8) & (0xff << 48))
    };

    // No pawn is above bit 55, so the three small pre-shifts retain
    // every queried bit. All chosen endpoints are on board. Adding or
    // subtracting the packed deltas cannot carry or borrow across lanes.
    let (second, single, double) = (second << 1, single << 2, double << 3);
    for &from in sources {
        let i = from.0;
        let flags = ((first >> i) & 1)
            | ((second >> i) & 2)
            | ((single >> i) & 4)
            | ((double >> i) & 8);
        let (deltas, count) = OPTIONS[flags as usize];
        // Each lane starts with the same source and destination.
        let base = u64::from(i) * (65 * 0x0001_0001_0001_0001);
        let codes = if white { base + deltas } else { base - deltas };
        let moves = [
            Move(codes as u16),
            Move((codes >> 16) as u16),
            Move((codes >> 32) as u16),
            Move((codes >> 48) as u16),
        ];
        list.moves[list.len..list.len + 4].copy_from_slice(&moves);
        list.len += count;
    }
    true
}

#[test]
fn packed_move_lanes_match_native_encoding_for_every_pattern() {
    use crate::types::{MoveKind, Square};
    // Central source squares have all four geometrically possible moves.
    for (from, sign) in [(Square(11), 1i8), (Square(51), -1i8)] {
        let base = u64::from(from.0) * (65 * 0x0001_0001_0001_0001);
        for (flags, &(deltas, count)) in OPTIONS.iter().enumerate() {
            let codes = if sign == 1 { base + deltas } else { base - deltas };
            let mut index = 0;
            for (i, step) in [9, 7, 8, 16].into_iter().enumerate() {
                if flags & (1 << i) != 0 {
                    let to = Square((from.0 as i8 + sign * step) as u8);
                    assert_eq!(
                        Move((codes >> (16 * index)) as u16),
                        Move::new(from, to, MoveKind::Ordinary)
                    );
                    index += 1;
                }
            }
            assert_eq!(index, count);
        }
    }
}
