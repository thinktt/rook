//! Compress legal king or knight steps into an eight-bit key and emit the
//! corresponding displacement template. No particular bit ordering is
//! required in the key. The template itself follows the geometry order.
use super::{MoveList, Square, DIRECTIONS, KNIGHT};
#[cfg(test)]
use super::Move;

#[inline(always)]
const fn key<const IS_KNIGHT: bool>(from: Square, targets: u64) -> u8 {
    if IS_KNIGHT {
        // Normalize displacements [-17,17] to bits 0,2,7,11,23,27,32,34.
        // In the product's high byte those bits land at 5,7,0,4,2,6,1,3.
        // All other terms are either discarded or below bit 53.
        let x = targets.rotate_right((from.0 as u32).wrapping_sub(17));
        const GATHER: u64 = (1 << 61) | (1 << 49) | (1 << 35) | (1 << 25);
        (x.wrapping_mul(GATHER) >> 56) as u8
    } else {
        // Rows occupy bits 0..2, 8 and 10, 16..18. Multiplication by
        // three duplicates the two middle bits into adjacent free bits.
        let x = targets.rotate_right((from.0 as u32).wrapping_sub(9)) as u32;
        ((x & 7) | (((x * 3) >> 6) & 24) | ((x >> 11) & 224)) as u8
    }
}

const fn templates<const IS_KNIGHT: bool>() -> [[u16; 8]; 256] {
    let steps = if IS_KNIGHT { KNIGHT } else { DIRECTIONS };
    // d4 admits all eight steps. Rotating by the source displacement
    // produces the same key at an edge for every on-board subset.
    let from = Square(27);
    let mut table = [[0; 8]; 256];
    let mut seen = [false; 256];
    let mut subset = 0;
    while subset < 256 {
        let mut offsets = [0; 8];
        let mut targets = 0;
        let mut n = 0;
        let mut i = 0;
        while i < 8 {
            if subset & (1 << i) != 0 {
                let (df, dr) = steps[i];
                let displacement = df + 8 * dr;
                targets |= 1u64 << (from.0 as i8 + displacement);
                offsets[n] = ((displacement as i16) * 64) as u16;
                n += 1;
            }
            i += 1;
        }
        let index = key::<IS_KNIGHT>(from, targets) as usize;
        assert!(!seen[index] && index.count_ones() as usize == n);
        table[index] = offsets;
        seen[index] = true;
        subset += 1;
    }
    table
}

static KNIGHTS: [[u16; 8]; 256] = templates::<true>();
static KINGS: [[u16; 8]; 256] = templates::<false>();
static LENGTH: [u8; 256] = {
    let mut lengths = [0; 256];
    let mut i = 0usize;
    while i < 256 {
        lengths[i] = i.count_ones() as u8;
        i += 1;
    }
    lengths
};

/// Only for full private inventories. The caller supplies a subset of
/// legal steps, with off-board and ineligible targets already removed.
#[inline(always)]
pub(super) fn append<const IS_KNIGHT: bool>(from: Square, targets: u64, list: &mut MoveList) {
    let i = key::<IS_KNIGHT>(from, targets) as usize;
    let offsets = if IS_KNIGHT { &KNIGHTS[i] } else { &KINGS[i] };
    super::append_template(from, offsets, LENGTH[i] as usize, list);
}

#[test]
fn every_step_subset_matches_ordered_geometry() {
    use crate::geometry::{KING_TARGETS, KNIGHT_SOURCES};
    use crate::movegen::MOVE_CAPACITY;
    use crate::types::MoveKind;

    fn check<const IS_KNIGHT: bool>() {
        let sources = if IS_KNIGHT { &KNIGHT_SOURCES } else { &KING_TARGETS };
        let mut list = MoveList::new();
        let start = MOVE_CAPACITY - 8;
        let sentinel = Move::new(Square(3), Square(4), MoveKind::Ordinary);
        list.moves[start - 1] = sentinel;
        for (square, row) in sources.iter().enumerate() {
            let from = Square(square as u8);
            for subset in 0..(1usize << row.len) {
                let mut targets = 0;
                let mut expected = [Move::NONE; 8];
                let mut count = 0;
                for (i, &to) in row.squares[..row.len as usize].iter().enumerate() {
                    if subset & (1 << i) != 0 {
                        targets |= 1u64 << to;
                        expected[count] = Move::new(from, Square(to), MoveKind::Ordinary);
                        count += 1;
                    }
                }
                list.len = start;
                append::<IS_KNIGHT>(from, targets, &mut list);
                assert_eq!(list.moves[start - 1], sentinel);
                assert_eq!(&list.as_slice()[start..], &expected[..count]);
            }
        }
    }
    check::<false>();
    check::<true>();
}
