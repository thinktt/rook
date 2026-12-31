//! One multiplicative projection gathers all relevant blockers on both
//! diagonals. Sources, unrelated squares and terminal endpoints have no
//! effect on the reached prefix (which includes the first blocker).
use crate::types::Square;

// Each input bit has a distinct least set bit in the top n product bits,
// and the sum of all lower remainders fits below that band. Hence distinct
// subsets first differ at the lowest changed valuation. The table builder
// independently checks the entire domain for collisions at compile time.
const FACTOR: [u64; 64] = [
    0x0040_1004_0100_4010, 0x0020_0802_0080_2000, 0x0010_0400_8020_0000, 0x0008_2080_2000_0000,
    0x0004_1044_0000_0000, 0x0002_0804_0400_0000, 0x0004_0404_0404_0000, 0x0002_0202_0202_0200,
    0x0000_4010_0401_0040, 0x0000_2008_0200_8020, 0x0000_1004_0080_2000, 0x0000_0820_8020_0000,
    0x0000_0410_4400_0000, 0x0000_0208_0404_0000, 0x0000_0404_0404_0400, 0x0000_0202_0202_0200,
    0x0040_0020_0802_0080, 0x0020_0010_0401_0040, 0x0010_0008_0080_2008, 0x0008_0004_0420_0800,
    0x0004_0002_0211_0000, 0x0002_0001_0101_0100, 0x0004_0002_0202_0200, 0x0002_0001_0101_0100,
    0x0020_2000_1004_0100, 0x0010_1000_0802_0080, 0x0008_0800_0400_4010, 0x0004_0800_0402_1002,
    0x0002_0400_0201_0840, 0x0010_0100_0080_8080, 0x0008_0200_0101_0100, 0x0004_0100_0080_8080,
    0x0010_1010_0008_0200, 0x0008_0808_0004_0100, 0x0004_0208_0004_8020, 0x0000_2011_0008_0084,
    0x0040_1008_8001_0042, 0x0020_0401_0000_9040, 0x0010_0401_0000_8080, 0x0008_0200_8000_4040,
    0x0008_0808_0800_0400, 0x0004_0404_0400_0200, 0x0002_0201_0400_0240, 0x0000_0202_0200_0420,
    0x0000_4010_4100_0090, 0x0040_1002_0080_0048, 0x0020_0802_0080_0040, 0x0010_0401_0040_0020,
    0x0004_0404_0404_0000, 0x0002_0202_0202_0000, 0x0000_0202_0209_0000, 0x0000_0000_4208_8000,
    0x0000_0040_1082_4000, 0x0000_4010_0401_2000, 0x0040_1004_0100_4000, 0x0020_0802_0080_2000,
    0x0002_0202_0202_0200, 0x0000_0202_0202_0200, 0x0000_0002_0202_0900, 0x0000_0000_0042_0880,
    0x0000_0000_4010_8240, 0x0000_0040_1004_0120, 0x0000_4010_0401_0040, 0x0040_1004_0100_4010,
];

#[derive(Clone, Copy)]
struct Row {
    mask: u64,
    factor: u64,
    lines: u64,
    shift: u32,
    start: u32,
}

impl Row {
    #[inline(always)]
    const fn index(&self, blockers: u64) -> usize {
        let slot = (blockers & self.mask).wrapping_mul(self.factor) >> self.shift;
        self.start as usize + slot as usize
    }
}

const LEN: usize = 5248;
const fn rows() -> [Row; 64] {
    let geometry = super::masks();
    let mut table = [Row { mask: 0, factor: 0, lines: 0, shift: 0, start: 0 }; 64];
    let mut start = 0;
    let mut sq = 0;
    while sq < 64 {
        let r = geometry.rays[sq];
        let lines = r[0] | r[1] | r[2] | r[3];
        let mask = lines & 0x007e_7e7e_7e7e_7e00;
        let count = mask.count_ones();
        table[sq] = Row { mask, factor: FACTOR[sq], lines, shift: 64 - count, start };
        start += 1 << count;
        sq += 1;
    }
    assert!(start as usize == LEN);
    table
}

static ROWS: [Row; 64] = rows();

const fn axis(occupied: u64, up: u64, down: u64) -> u64 {
    let lower = (1u64 << 63) >> ((occupied & down) | 1).leading_zeros();
    let upper = occupied & up;
    (upper ^ upper.wrapping_sub(lower)) & (up | down)
}

static VISIBLE: [u64; LEN] = {
    let geometry = super::masks();
    let meta = rows();
    let mut result = [0; LEN];
    let mut sq = 0;
    while sq < 64 {
        let row = meta[sq];
        let r = geometry.rays[sq];
        let mut subset = 0u64;
        loop {
            let index = row.index(subset);
            // Each source sees at least one neighbor, even on a full board.
            assert!(result[index] == 0);
            result[index] = axis(subset, r[0], r[1]) | axis(subset, r[2], r[3]);
            subset = subset.wrapping_sub(row.mask) & row.mask;
            if subset == 0 { break; }
        }
        sq += 1;
    }
    result
};

/// Return both the inclusive prefixes and the complete, source-free diagonals.
#[inline(always)]
pub(crate) fn diagonals(source: Square, blockers: u64) -> (u64, u64) {
    let row = &ROWS[source.0 as usize];
    (VISIBLE[row.index(blockers)], row.lines)
}

// Each orthogonal axis needs just its six interior blocker bits.
// Keep separate tables so Activity can supply a different file view.
#[derive(Clone, Copy)]
struct Cross {
    lines: u64,
    column: u64,
    factor: u64,
    rank_shift: u32,
}

static CROSSES: [Cross; 64] = {
    let geometry = super::masks();
    let mut result = [Cross { lines: 0, column: 0, factor: 0, rank_shift: 0 }; 64];
    let mut sq = 0;
    while sq < 64 {
        let file = sq & 7;
        let r = geometry.rays[sq];
        result[sq] = Cross {
            lines: r[4] | r[5] | r[6] | r[7],
            column: 0x0001_0101_0101_0100 << file,
            factor: 0x0204_0810_2040_8100 >> file,
            rank_shift: (sq as u32 & 56) + 1,
        };
        sq += 1;
    }
    result
};

#[derive(Clone, Copy)]
struct Reach {
    rank: [u64; 64],
    file: [u64; 64],
}

static REACHED: [Reach; 64] = {
    let geometry = super::masks();
    let mut columns = [0u64; 64];
    let mut code = 1usize;
    while code < 64 {
        let shift = 8 * (code.trailing_zeros() + 1);
        columns[code] = columns[code & (code - 1)] | (1u64 << shift);
        code += 1;
    }
    let mut result = [Reach { rank: [0; 64], file: [0; 64] }; 64];
    let mut sq = 0;
    while sq < 64 {
        let r = geometry.rays[sq];
        let mut key = 0;
        while key < 64 {
            // Spread bits 0..5 into ranks 1..6, then align the file.
            let row = (key as u64) << ((sq & 56) + 1);
            let col = columns[key];
            result[sq].rank[key] = axis(row, r[6], r[7]);
            result[sq].file[key] = axis(col << (sq & 7), r[4], r[5]);
            key += 1;
        }
        sq += 1;
    }
    result
};

#[inline(always)]
pub(crate) fn orthogonals(source: Square, horizontal: u64, vertical: u64) -> u64 {
    let sq = source.0 as usize;
    let row = &CROSSES[sq];
    let reach = &REACHED[sq];
    let rank = (horizontal >> row.rank_shift) & 63;
    // For rank i in 1..=6, the term at coefficient bit 57 - 7*i
    // maps input bit 8*i to product bit 57+i. Other terms land
    // outside the key. All shifts are unique (8 and 7 are coprime).
    let file = (vertical & row.column).wrapping_mul(row.factor) >> 58;
    reach.rank[rank as usize] | reach.file[file as usize]
}

// The physical callers use the same occupancy for both axes.
#[inline(always)]
pub(crate) fn diagonal(source: Square, occupied: u64) -> u64 {
    diagonals(source, occupied).0
}

#[inline(always)]
pub(crate) fn straight(source: Square, occupied: u64) -> u64 {
    orthogonals(source, occupied, occupied)
}

#[inline(always)]
pub(super) fn diagonal_lines(source: Square) -> u64 {
    ROWS[source.0 as usize].lines
}

#[inline(always)]
pub(super) fn straight_lines(source: Square) -> u64 {
    CROSSES[source.0 as usize].lines
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::geometry::DIRECTIONS;

    fn walk(source: Square, occupied: u64, dirs: &[(i8, i8)]) -> u64 {
        let mut result = 0;
        for &(df, dr) in dirs {
            let mut cursor = source;
            while let Some(next) = cursor.offset(df, dr) {
                result |= 1u64 << next.0;
                if occupied & (1u64 << next.0) != 0 {
                    break;
                }
                cursor = next;
            }
        }
        result
    }

    #[test]
    fn diagonal_product_matches_every_subset_including_the_edges() {
        let dirs = &DIRECTIONS[..4];
        for sq in 0..64 {
            let source = Square(sq);
            let lines = walk(source, 0, dirs);
            let mut subset = 0u64;
            loop {
                let expected = (walk(source, subset, dirs), lines);
                assert_eq!(diagonals(source, subset), expected);
                assert_eq!(diagonals(source, subset | !lines), expected);
                subset = subset.wrapping_sub(lines) & lines;
                if subset == 0 { break; }
            }
        }
    }

    #[test]
    fn orthogonals_include_first_stops_for_independent_blockers() {
        for sq in 0..64 {
            let source = Square(sq);
            let file = &DIRECTIONS[4..6];
            let rank = &DIRECTIONS[6..8];
            let column = walk(source, 0, file);
            let row = walk(source, 0, rank);
            let mut v = 0u64;
            loop {
                let visible_file = walk(source, v, file);
                let mut h = 0u64;
                loop {
                    let expected = visible_file | walk(source, h, rank);
                    assert_eq!(orthogonals(source, h, v), expected);
                    assert_eq!(orthogonals(source, h | !row, v | !column), expected);
                    h = h.wrapping_sub(row) & row;
                    if h == 0 { break; }
                }
                v = v.wrapping_sub(column) & column;
                if v == 0 { break; }
            }
        }
    }
}
