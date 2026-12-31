//! Current progress, ordered paths and selected pawn ending contributions.
use crate::influence::Influence;
use crate::pawn_structure::PawnStructure;
use crate::position::{Phase, Position};
use crate::types::{Color, Piece, PieceKind, Square};

pub fn distance(a: Square, b: Square) -> i32 {
    (a.file() as i32 - b.file() as i32)
        .abs()
        .max((a.rank() as i32 - b.rank() as i32).abs())
}

const COEFFICIENT: [[i32; 8]; 6] = [
    [55, 60, 55, 50, 50, 55, 60, 55],
    [55, 60, 55, 50, 50, 55, 60, 55],
    [72, 78, 72, 65, 65, 72, 78, 72],
    [88, 96, 88, 80, 80, 88, 96, 88],
    [105, 114, 105, 95, 95, 105, 114, 105],
    [110, 120, 110, 100, 100, 110, 120, 110],
];

// Relative tag index: 1..6 friendly, 9..14 enemy. Empty becomes either
// 0 or 8. The rear scan uses only its first nonempty square.
const REAR: [i32; 16] = [0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, -2, -1, 0, 0];

// Each step packs three sums in disjoint fields. The modifier is biased by
// four so a weak step stays nonnegative. Six steps sum to at most 48, with
// at most six occupied steps and six unprotected steps. No field can carry
// into its neighbor. Only the first/last step needs special treatment.
const OCCUPIED: u16 = 1 << 6;
const UNPROTECTED: u16 = 1 << 9;
const AHEAD: usize = 16;
const BEHIND: usize = 32;
const SUPPORTED: usize = 64;
const FIRST: usize = 128;
const LAST: usize = 256;

// Influence bytes are compared literally, including on a retained
// collision.
// The order flags depend only on the signed difference. Keep the
// independent zero test on the friendly profile to account for protection.
#[inline]
fn profile_flags(own: u8, other: u8) -> usize {
    static ORDER: [u8; 511] = {
        let mut row = [0; 511];
        let mut i = 0;
        while i < row.len() {
            row[i] = if i < 255 { BEHIND as u8 } else if i > 255 { AHEAD as u8 } else { 0 };
            i += 1;
        }
        row
    };
    usize::from(ORDER[own as usize + 255 - other as usize])
        | (SUPPORTED * usize::from(own != 0))
}

// Retained path squares are all physical squares on the current board.
static DISTANCE: [[u8; 64]; 64] = {
    let mut table = [[0; 64]; 64];
    let mut i = 0;
    while i < 64 {
        let mut j = 0;
        while j < 64 {
            let a = Square(i as u8);
            let b = Square(j as u8);
            let df = a.file().abs_diff(b.file());
            let dr = a.rank().abs_diff(b.rank());
            table[i][j] = if df > dr { df } else { dr };
            j += 1;
        }
        i += 1;
    }
    table
};

#[inline]
fn path_distance<const RETAINED: bool>(target: Square, king: Square) -> i32 {
    if RETAINED {
        i32::from(DISTANCE[king.0 as usize][target.0 as usize])
    } else {
        distance(target, king)
    }
}

static STEPS: [u16; 512] = {
    let mut values = [0; 512];
    let mut i = 0;
    while i < values.len() {
        let tag = i & 15;
        let mut score = 4;
        if tag == 4 {
            score -= 2;
        }
        if tag == 12 {
            score += 2;
        }
        if i & AHEAD != 0 {
            score += if i & LAST != 0 { 2 } else { 1 };
        } else {
            if i & BEHIND != 0 {
                score -= 1;
            }
            if tag > 8 {
                score -= if i & FIRST != 0 { 2 } else { 1 };
            }
        }
        if tag & 7 != 0 {
            score += OCCUPIED;
        }
        if tag != 6 && i & SUPPORTED == 0 {
            score += UNPROTECTED;
        }
        values[i] = score;
        i += 1;
    }
    values
};

#[inline]
fn path_measure<const RACE: bool>(
    position: &Position,
    map: &Influence,
    side: Color,
    pawn: Square,
    rank: u8,
) -> (i32, bool, i32) {
    let own = &map.profiles[side.index()];
    let other = &map.profiles[side.opponent().index()];
    let color_bit = side.index() << 3;
    // Normalized coordinates increase toward promotion for both colors.
    let flip = side.index() * 56;
    let start = (pawn.0 as usize) ^ flip;
    // Only a rook or opposing queen can contribute behind the pawn.
    // Keep *all* intervening occupants when resolving the nearest tag.
    let [a, b, c, black] = *position.attack_planes();
    let enemy = if side == Color::White { black } else { !black };
    let relevant = c & !b & (!a | enemy);
    let (rays, _) = crate::attacks::influence_rays(pawn);
    let rear = rays[5 - side.index()];
    let mut measure = rank as i32 - 4;
    if relevant & rear != 0 {
        let blockers = (a | b | c) & rear;
        let nearest = if side == Color::White {
            63 - blockers.leading_zeros()
        } else {
            blockers.trailing_zeros()
        };
        measure += REAR[(position.board[nearest as usize].0 as usize & 15) ^ color_bit];
    }
    let mut sums = 0;
    let mut cursor = start + 8;
    while cursor < 64 {
        let index = cursor ^ flip;
        let occupant = (position.board[index].0 as usize & 15) ^ color_bit;
        let a = own[index];
        let b = other[index];
        // SUPPORTED affects only the highest field. Fix it when no
        // ending can consume protection, leaving both lower sums intact.
        let flags = profile_flags(a, b) | if RACE { 0 } else { SUPPORTED };
        let key = occupant
            | flags
            | FIRST * usize::from(cursor == start + 8)
            | LAST * usize::from(cursor >= 56);
        sums += STEPS[key];
        cursor += 8;
    }
    let steps = 8 - rank as i32;
    let path = steps + i32::from((sums / OCCUPIED) & 7);
    let protected = sums < UNPROTECTED;
    measure += i32::from(sums & (OCCUPIED - 1)) - 4 * steps;
    let preliminary =
        COEFFICIENT[rank as usize - 2][pawn.file() as usize] * (measure.max(-2) + 4) * 11 / 64;
    let factor = if own[pawn.0 as usize] >= 64 {
        11
    } else if own[(start + 8) ^ flip] >= 64 {
        10
    } else {
        8
    };
    (path, protected, preliminary * factor / 8)
}

// Columns bound a relation difference to -2..3, saturating outside.
const RELATION: [(i32, i32); 6] = [(54, 0), (59, 0), (64, 0), (70, 480), (76, 960), (83, 1440)];

pub fn raw(position: &Position, map: &Influence, pawn: Square) -> i32 {
    let side = position.board[pawn.0 as usize].color();
    let forward = if side == Color::White { 1 } else { -1 };
    let rank = if side == Color::White {
        pawn.rank() + 1
    } else {
        8 - pawn.rank()
    };
    let mut measure = rank as i32 - 4;
    let mut next = pawn.offset(0, -forward);
    while let Some(square) = next {
        let piece = position.board[square.0 as usize];
        if !piece.is_empty() {
            measure += if piece.kind() == PieceKind::Rook {
                if piece.color() == side {
                    2
                } else {
                    -2
                }
            } else if piece.kind() == PieceKind::Queen && piece.color() != side {
                -1
            } else {
                0
            };
            break;
        }
        next = square.offset(0, -forward);
    }
    let mut next = pawn.offset(0, forward);
    while let Some(square) = next {
        let piece = position.board[square.0 as usize];
        if !piece.is_empty() && piece.kind() == PieceKind::Rook {
            measure += if piece.color() == side { -2 } else { 2 };
        }
        let own = map.code(side, square);
        let other = map.code(side.opponent(), square);
        if own > other {
            measure += if square.rank() == 0 || square.rank() == 7 {
                2
            } else {
                1
            };
        } else {
            if own < other {
                measure -= 1;
            }
            if !piece.is_empty() && piece.color() != side {
                measure -= if square == pawn.offset(0, forward).unwrap() {
                    2
                } else {
                    1
                };
            }
        }
        next = square.offset(0, forward);
    }
    let preliminary =
        COEFFICIENT[rank as usize - 2][pawn.file() as usize] * (measure.max(-2) + 4) * 11 / 64;
    if map.code(side, pawn) >> 6 != 0 {
        preliminary * 11 / 8
    } else if map.code(side, pawn.offset(0, forward).unwrap()) >> 6 != 0 {
        preliminary * 10 / 8
    } else {
        preliminary
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Paths {
    pub score: i32,
    pub minimum: i32,
    pub best: i32,
    pub terminal: Option<Square>,
}
impl Default for Paths {
    fn default() -> Self {
        Self {
            score: 0,
            minimum: 100,
            best: 100,
            terminal: None,
        }
    }
}

pub fn candidates(position: &Position, map: &Influence, side: Color, pawns: &[Square]) -> Paths {
    paths_from::<false, true>(position, map, side, pawns.iter().copied())
}

// The private retained iterator verifies the current occupant before emitting
// each pawn. Public arbitrary lists keep the original two independent scans.
#[inline]
fn paths_from<const RETAINED: bool, const RACE: bool>(
    position: &Position,
    map: &Influence,
    side: Color,
    pawns: impl Iterator<Item = Square>,
) -> Paths {
    let mut result = Paths::default();
    let (mut highest, mut second) = (0, 0);
    let king = position.king_for_search(side, RETAINED);
    let enemy_king = position.king_for_search(side.opponent(), RETAINED);
    let counts = position.counts[side.opponent().index()];
    let lone_rook = counts[1] | counts[2] | (counts[3] ^ 1) | counts[4] == 0;
    let forward = if side == Color::White { 1 } else { -1 };
    let turn = i32::from(position.side == side);
    for pawn in pawns {
        let rank = if side == Color::White {
            pawn.rank() + 1
        } else {
            8 - pawn.rank()
        };
        let terminal = Square(pawn.file() + if side == Color::White { 56 } else { 0 });
        let (path, protected, score) = if RETAINED {
            path_measure::<RACE>(position, map, side, pawn, rank)
        } else {
            let mut path = 0;
            let mut protected = true;
            let mut next = pawn.offset(0, forward);
            while let Some(square) = next {
                let piece = position.board[square.0 as usize];
                path += if piece.is_empty() { 1 } else { 2 };
                protected &=
                    piece == Piece::new(side, PieceKind::King) || map.code(side, square) != 0;
                next = square.offset(0, forward);
            }
            (path, protected, raw(position, map, pawn))
        };
        let adjusted = 2 * path - if rank == 2 { 2 } else { 0 } - turn;
        let relation = 2 * path_distance::<RETAINED>(terminal, enemy_king) - adjusted - 2;
        let (multiplier, offset) = RELATION[(relation.clamp(-2, 3) + 2) as usize];
        let intermediate = (score * multiplier + offset) / 64;
        let advance = if RETAINED {
            Square(if side == Color::White { pawn.0 + 8 } else { pawn.0 - 8 })
        } else {
            pawn.offset(0, forward).unwrap()
        };
        let king_distance = (2 * path_distance::<RETAINED>(advance, king) - turn).clamp(1, 8);
        let mut score = (76 - 3 * king_distance) * intermediate / 64;
        if relation > 2
            && rank == 7
            && lone_rook
            && [-1, 1].iter().any(|&df| {
                pawn.offset(df, 0).is_some_and(|square| {
                    let piece = position.board[square.0 as usize];
                    piece == Piece::new(side, PieceKind::Pawn)
                        || (piece.is_empty()
                            && square.offset(0, -forward).is_some_and(|behind| {
                                position.board[behind.0 as usize]
                                    == Piece::new(side, PieceKind::Pawn)
                            }))
                })
            })
        {
            score += 400;
        }
        if RACE {
            result.minimum = result.minimum.min(path);
            if (relation > 0 || protected) && adjusted < result.best {
                result.best = adjusted;
                result.terminal = Some(terminal);
            }
        }
        second = second.max(highest.min(score));
        highest = highest.max(score);
    }
    result.score = (16 * highest + 12 * second + 8) / 16;
    result
}

fn aligned(a: Square, b: Square) -> bool {
    let df = (a.file() as i32 - b.file() as i32).abs();
    let dr = (a.rank() as i32 - b.rank() as i32).abs();
    df == 0 || dr == 0 || df == dr
}

pub fn pawn_ending(position: &Position, map: &Influence, paths: [Paths; 2]) -> i32 {
    if paths[0].best == paths[1].best {
        return 0;
    }
    let leader = usize::from(paths[0].best > paths[1].best);
    let other = 1 - leader;
    let sign = if leader == 0 { 1 } else { -1 };
    if paths[other].best == 100 {
        return sign * 480;
    }
    let side = if other == 0 {
        Color::White
    } else {
        Color::Black
    };
    let terminal = paths[leader].terminal.unwrap();
    let enemy_terminal = paths[other].terminal.unwrap();
    if paths[other].best - paths[leader].best > 2
        || aligned(terminal, position.piece_squares(side, PieceKind::King)[0])
        || (aligned(terminal, enemy_terminal) && map.code(side, enemy_terminal) == 0)
    {
        sign * 400
    } else {
        0
    }
}

pub fn queen_ending(position: &Position, paths: [Paths; 2]) -> i32 {
    let w = paths[0].minimum;
    let b = paths[1].minimum;
    if w == 100 && b == 100 {
        return 0;
    }
    let difference = w - b;
    let score = match difference {
        i32::MIN..=-2 => 500 - 92 * w.min(5),
        -1 => 200 - 36 * w.min(5),
        0 => 0,
        1 => 36 * b.min(5) - 200,
        _ => 92 * b.min(5) - 500,
    } + if position.side == Color::White {
        20
    } else {
        -20
    };
    if difference == 0 {
        return score;
    }
    let pawns = position.counts[usize::from(difference > 0)][0];
    score
        / if pawns <= 1 {
            4
        } else if pawns == 2 {
            2
        } else {
            1
        }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Progress {
    pub paths: [Paths; 2],
    pub ending: i32,
    pub weighted: i32,
}

/// Select surviving current pawns in retained descriptor order. Missing or
/// recolored squares are skipped; current pawns absent from the retained entry
/// are never appended. The fixed buffer covers the native eight-pawn capacity.
pub fn current_candidates(
    position: &Position,
    structure: &PawnStructure,
    side: Color,
    selected: &mut [Square; 8],
) -> usize {
    let mut len = 0;
    for descriptor in structure.pawn_slice(side) {
        if descriptor.candidate
            && position.board[descriptor.square.0 as usize] == Piece::new(side, PieceKind::Pawn)
        {
            selected[len] = descriptor.square;
            len += 1;
        }
    }
    len
}

pub fn selected(
    position: &Position,
    map: &Influence,
    structure: &PawnStructure,
    phase: Phase,
    material: i32,
    weights: [i32; 2],
) -> Progress {
    let mut paths = [Paths::default(); 2];
    let mut lengths = [0; 2];
    for side in [Color::White, Color::Black] {
        let mut selected = [Square(0); 8];
        let len = current_candidates(position, structure, side, &mut selected);
        lengths[side.index()] = len;
        paths[side.index()] = candidates(position, map, side, &selected[..len]);
    }
    let ending = ending(position, map, paths, lengths[0] + lengths[1] != 0);
    let ending = fallback(position, ending);
    Progress {
        paths,
        ending,
        weighted: weighted(
            phase,
            material,
            weights,
            [paths[0].score, paths[1].score],
            ending,
        ),
    }
}

/// Validated placement only. The retained structure can still refer to a
/// different placement, and the caller's map is authoritative.
#[cfg_attr(target_arch = "wasm32", inline(never))]
pub(crate) fn weighted_retained(
    position: &Position,
    map: &Influence,
    structure: &crate::pawn_structure::Retained,
    phase: Phase,
    material: i32,
    weights: [i32; 2],
) -> i32 {
    let (scores, ending) = if has_minor_or_rook(position) {
        (retained_scores(position, map, structure), 0)
    } else {
        let paths = retained_paths(position, map, structure);
        ([paths[0].score, paths[1].score], retained_ending(position, map, paths))
    };
    // Includes both an empty set and pure-pawn imbalance fallback.
    if ending == 0 && scores == [0, 0] {
        return 0;
    }
    weighted(phase, material, weights, scores, ending)
}

#[inline]
fn has_minor_or_rook(position: &Position) -> bool {
    let [w, b] = position.counts;
    w[1] | w[2] | w[3] | b[1] | b[2] | b[3] != 0
}

// A minor or rook rules out both endings and the imbalance fallback.
// Keep all live scoring, including the connected pawn bonus vs a lone rook.
#[inline]
fn retained_scores(
    position: &Position,
    map: &Influence,
    structure: &crate::pawn_structure::Retained,
) -> [i32; 2] {
    let mut scores = [0; 2];
    for side in [Color::White, Color::Black] {
        if structure.has_candidates(side) {
            let matching = structure.candidates(side).filter(|&square| {
                position.board[square.0 as usize] == Piece::new(side, PieceKind::Pawn)
            });
            scores[side.index()] = paths_from::<true, false>(position, map, side, matching).score;
        }
    }
    scores
}

#[inline]
fn retained_paths(position: &Position, map: &Influence, structure: &crate::pawn_structure::Retained) -> [Paths; 2] {
    let mut paths = [Paths::default(); 2];
    for side in [Color::White, Color::Black] {
        // Descriptor order decides the first terminal on a tied path.
        // A retained hit can have missing, moved, or recolored pawns.
        let mut matching = structure.candidates(side).filter(|&square| {
            position.board[square.0 as usize] == Piece::new(side, PieceKind::Pawn)
        });
        if let Some(first) = matching.next() {
            paths[side.index()] =
                paths_from::<true, true>(position, map, side, std::iter::once(first).chain(matching));
        }
    }
    paths
}

#[inline]
fn retained_ending(position: &Position, map: &Influence, paths: [Paths; 2]) -> i32 {
    let [white, black] = position.counts;
    // Both endings return zero on a pair of default paths. Pawn-only
    // fallback still applies even if a collision dropped all candidates.
    if has_minor_or_rook(position) {
        0
    } else if (white[4] | black[4]) == 0 {
        fallback(position, pawn_ending(position, map, paths))
    } else if white[4] == 1 && black[4] == 1 {
        queen_ending(position, paths)
    } else {
        0
    }
}

pub fn ending(position: &Position, map: &Influence, paths: [Paths; 2], nonempty: bool) -> i32 {
    let mut ending = 0;
    if nonempty {
        if position
            .counts
            .iter()
            .all(|c| c[1..5].iter().all(|&n| n == 0))
        {
            ending = pawn_ending(position, map, paths);
        } else if position
            .counts
            .iter()
            .all(|c| c[1] == 0 && c[2] == 0 && c[3] == 0 && c[4] == 1)
        {
            ending = queen_ending(position, paths);
        }
    }
    ending
}

pub fn structure_weighted(
    phase: Phase,
    structure: [i32; 2],
    pieces: [i32; 2],
    weights: [i32; 2],
) -> i32 {
    let first = ((structure[0] - pieces[1]) as i64 * weights[0] as i64
        - (structure[1] - pieces[0]) as i64 * weights[1] as i64
        + 512)
        .div_euclid(1024);
    (first * (13 * phase.opening as i64 + 14 * phase.middlegame as i64 + 19 * phase.endgame as i64)
        + 2048)
        .div_euclid(4096) as i32
}

pub fn fallback(position: &Position, ending: i32) -> i32 {
    if ending != 0
        || position
            .counts
            .iter()
            .any(|c| c[1..5].iter().any(|&n| n != 0))
    {
        return ending;
    }
    let d = position.counts[0][0] as i32 - position.counts[1][0] as i32;
    d.signum() * if d.abs() >= 2 { 160 } else { 100 }
}

pub fn weighted(
    phase: Phase,
    material: i32,
    weights: [i32; 2],
    scores: [i32; 2],
    ending: i32,
) -> i32 {
    let m = material.clamp(-256, 256) as i64;
    let w = ((1024 - m) * weights[0] as i64 + 512).div_euclid(1024);
    let b = ((1024 + m) * weights[1] as i64 + 512).div_euclid(1024);
    let balance =
        (w * scores[0] as i64 - b * scores[1] as i64 + 512).div_euclid(1024) + ending as i64;
    (balance * (phase.middlegame as i64 + 2 * phase.endgame as i64) + 256).div_euclid(512) as i32
}
#[cfg(test)]
mod tests {
    use super::*;
    use crate::pawn_structure::{fresh, PawnCache};

    fn check(p: &Position, map: &Influence, retained: &PawnStructure) {
        let material = if p.side == Color::White { -9999 } else { 204 };
        let phase = Phase {
            opening: 0,
            middlegame: 113,
            endgame: 143,
        };
        let weights = [10240, -9999];
        let expected = selected(p, map, retained, phase, material, weights);
        let packed = crate::pawn_structure::Retained::pack(p.pawn, retained);
        let actual = retained_paths(p, map, &packed);
        assert_eq!(actual, expected.paths);
        assert_eq!(retained_scores(p, map, &packed), expected.paths.map(|path| path.score));
        assert_eq!(retained_ending(p, map, actual), expected.ending);
        assert_eq!(
            weighted_retained(p, map, &packed, phase, material, weights),
            expected.weighted
        );
    }

    #[test]
    fn score_only_keeps_duplicate_bonus_and_filters_stale_slots() {
        let map = Influence { profiles: [[0; 64]; 2] };
        for (side, fen, pawn, stale) in [
            (Color::White, "7k/3PP3/8/5r2/8/8/8/K7 w - - 0 1", "d7", "f5"),
            (Color::Black, "k7/8/8/8/5R2/8/3pp3/7K b - - 0 1", "d2", "f4"),
        ] {
            let p = Position::from_fen(fen).unwrap();
            let i = side.index();
            let mut retained = PawnStructure::EMPTY;
            retained.lengths[i] = 3;
            for (slot, at) in [pawn, stale, pawn].into_iter().enumerate() {
                retained.pawns[i][slot].square = Square::parse(at).unwrap();
                retained.pawns[i][slot].candidate = true;
            }
            let packed = crate::pawn_structure::Retained::pack(p.pawn, &retained);
            // Two equal scores of 144 + 400 contribute at 16/16 and 12/16.
            assert_eq!(retained_scores(&p, &map, &packed)[i], 952);
            check(&p, &map, &retained);
            retained.pawns[i][0].candidate = false;
            retained.pawns[i][2].candidate = false;
            check(&p, &map, &retained);
        }
    }

    #[test]
    fn retained_order_collisions_and_empty_imbalance() {
        let p = Position::from_fen("8/P1P5/8/8/3K3k/8/p7/8 w - - 0 1").unwrap();
        let map = Influence::build(&p);
        let mut retained = fresh(&p, &map, [1024; 2]);
        check(&p, &map, &retained);
        let a = retained_paths(&p, &map, &crate::pawn_structure::Retained::pack(p.pawn, &retained));
        retained.pawns[0].swap(0, 1);
        let b = retained_paths(&p, &map, &crate::pawn_structure::Retained::pack(p.pawn, &retained));
        check(&p, &map, &retained);
        assert_ne!(a[0].terminal, b[0].terminal);
        assert_eq!(retained_ending(&p, &map, a), 400);
        assert_eq!(pawn_ending(&p, &map, b), 0);
        assert_eq!(retained_ending(&p, &map, b), 100);
        check(&p, &map, &PawnStructure::EMPTY);
        assert_eq!(retained_ending(&p, &map, [Paths::default(); 2]), 100);
        let a = Position::from_fen("7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K7 w - - 0 1").unwrap();
        let b = Position::from_fen("7k/8/2p4P/2p5/7P/1p6/p5PP/K7 w - - 0 1").unwrap();
        assert_eq!(a.pawn, b.pawn);
        let mut cache = PawnCache::new();
        let first = cache.select(&a, &Influence::build(&a));
        let map = Influence::build(&b);
        let stale = cache.select(&b, &map);
        assert!(stale.reused);
        assert_eq!(stale.structure, first.structure);
        check(&b, &map, &stale.structure);
    }

    #[test]
    fn every_profile_pair_and_king_distance_match_unpacked_rules() {
        for a in 0..=255usize {
            for b in 0..=255usize {
                let expected = AHEAD * usize::from(a > b)
                    | BEHIND * usize::from(a < b)
                    | SUPPORTED * usize::from(a != 0);
                assert_eq!(profile_flags(a as u8, b as u8), expected);
            }
        }
        for a in (0..64).map(Square) {
            for b in (0..64).map(Square) {
                assert_eq!(path_distance::<true>(a, b), distance(a, b));
            }
        }
    }

    #[test]
    fn nearest_rear_piece_masks_more_distant_heavy_pieces() {
        let base = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 0 1").unwrap();
        let map = Influence { profiles: [[0; 64]; 2] };
        for side in [Color::White, Color::Black] {
            let flip = if side == Color::White { 0 } else { 56 };
            for file in 0..8 {
                let pawn = Square((48 + file) ^ flip);
                for near in 0..6 {
                    for tag in [0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14] {
                        for heavy in [4, 5, 12, 13] {
                            let mut p = base;
                            p.board[pawn.0 as usize] = Piece::new(side, PieceKind::Pawn);
                            p.board[(file ^ flip) as usize] = Piece(heavy);
                            p.board[((near * 8 + file) ^ flip) as usize] = Piece(tag);
                            p.recompute_derived();
                            let actual = path_measure::<true>(&p, &map, side, pawn, 7);
                            assert_eq!(actual.2, raw(&p, &map, pawn), "{pawn:?} {near} {tag} {heavy}");
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn supplied_map_and_mixed_front_rear_tags_match_scalar() {
        let mut state = 0x0597_6c76_04d3_49a1u64;
        let mut rand = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state as usize
        };
        for fen in [
            "7k/PP3PP1/2PP3P/8/8/p5p1/2pppp2/K7 w - - 0 1",
            "7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K7 b - - 0 1",
            "7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K6r w - - 0 1",
            "q6k/6P1/1p1pP3/4pP2/8/2p5/4P3/K6Q b - - 0 1",
        ] {
            let mut p = Position::from_fen(fen).unwrap();
            let mut map = Influence::build(&p);
            let mut retained = fresh(&p, &map, [1024; 2]);
            for i in 0..4096 {
                for byte in map.profiles.iter_mut().flatten() {
                    *byte = rand() as u8;
                }
                for side in [Color::White, Color::Black] {
                    let len = retained.lengths[side.index()] as usize;
                    let slots = &mut retained.pawns[side.index()][..len];
                    for j in 0..len {
                        slots.swap(j, rand() % len);
                        slots[j].candidate = rand() % 4 != 0;
                        let group = p.piece_squares(side, PieceKind::Pawn);
                        slots[j].square = if rand() % 5 == 0 {
                            Square((rand() % 64) as u8)
                        } else {
                            group[rand() % group.len()]
                        };
                    }
                }
                check(&p, &map, &retained);
                // Compare one literal path on synthetic mailbox tags.
                // This kernel consumes coherent tag planes but no lists.
                let side = if i % 2 == 0 {
                    Color::Black
                } else {
                    Color::White
                };
                let sq = Square((8 + rand() % 48) as u8);
                let mut board = p;
                for cell in &mut board.board {
                    *cell = Piece([0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14][rand() % 13]);
                }
                board.board[sq.0 as usize] = Piece::new(side, PieceKind::Pawn);
                board.recompute_derived();
                let rank = if side == Color::White {
                    sq.rank() + 1
                } else {
                    8 - sq.rank()
                };
                let (steps, protected, score) = path_measure::<true>(&board, &map, side, sq, rank);
                assert_eq!(score, raw(&board, &map, sq));
                let mut count = 0;
                let mut all = true;
                let mut cursor = sq;
                while let Some(next) = cursor.offset(0, if side == Color::White { 1 } else { -1 }) {
                    let piece = board.board[next.0 as usize];
                    count += 1 + i32::from(!piece.is_empty());
                    all &= piece == Piece::new(side, PieceKind::King) || map.code(side, next) != 0;
                    cursor = next;
                }
                assert_eq!((steps, protected), (count, all));
                p.side = p.side.opponent();
            }
        }
    }
}

#[cfg(test)]
mod progress_boundary_tests {
    use super::*;
    use crate::pawn_structure::Retained;

    // One retained descriptor isolates the candidate under test even when
    // another current pawn qualifies it for the connected-pawn bonus.
    fn single_candidate(side: Color, pawn: Square) -> PawnStructure {
        let mut structure = PawnStructure::EMPTY;
        let s = side.index();
        structure.lengths[s] = 1;
        structure.pawns[s][0].square = pawn;
        structure.pawns[s][0].candidate = true;
        structure
    }

    #[test]
    fn public_progress_follows_the_mailbox_with_stale_rear_blockers() {
        let map = Influence { profiles: [[0; 64]; 2] };
        for (pawn, blocked, clear) in [
            ("d5", "7k/8/8/3P4/8/3n4/8/K2R4 w - - 0 1",
                   "7k/8/8/3P4/8/4n3/8/K2R4 w - - 0 1"),
            ("d4", "k2r4/8/3N4/8/3p4/8/8/7K b - - 0 1",
                   "k2r4/8/4N3/8/3p4/8/8/7K b - - 0 1"),
        ] {
            let pawn = Square::parse(pawn).unwrap();
            let blocked = Position::from_fen(blocked).unwrap();
            let clear = Position::from_fen(clear).unwrap();
            let side = blocked.side;
            let structure = single_candidate(side, pawn);
            let evaluate = |p: &Position| selected(p, &map, &structure, p.phase(), 0, [1024; 2]);
            // Relative rank five and file d give coefficient 80. Only
            // the visible friendly rook adds two to the initial measure 1.
            assert_eq!(raw(&blocked, &map, pawn), 68);
            assert_eq!(raw(&clear, &map, pawn), 96);
            assert_ne!(evaluate(&blocked).paths, evaluate(&clear).paths);

            for (old, current) in [(blocked, clear), (clear, blocked)] {
                let mut stale = old;
                stale.board = current.board;
                stale.squares = current.squares;
                stale.primary = current.primary;
                stale.secondary = current.secondary;
                assert_ne!(stale.attack_planes(), current.attack_planes());
                let mut rebuilt = stale;
                rebuilt.recompute_derived();
                assert_eq!(rebuilt, current);
                // Only the public API admits this stale input.
                assert_eq!(raw(&stale, &map, pawn), raw(&rebuilt, &map, pawn));
                assert_eq!(evaluate(&stale), evaluate(&rebuilt));
            }
        }
    }

    #[test]
    fn seventh_rank_bonus_requires_one_enemy_rook_and_no_enemy_minor_or_queen() {
        let map = Influence { profiles: [[0; 64]; 2] };
        for side in [Color::White, Color::Black] {
            let white = side == Color::White;
            let pawn = Square::parse(if white { "d7" } else { "d2" }).unwrap();
            let terminal = Square::parse(if white { "d8" } else { "d1" }).unwrap();
            let structure = single_candidate(side, pawn);
            // Vary only off-file enemy material. An extra pawn is allowed.
            for (pieces, bonus) in [
                ("8", 0), ("5r2", 400), ("5rr1", 0), ("5rn1", 0),
                ("5rb1", 0), ("5rq1", 0), ("5rp1", 400),
            ] {
                let fen = if white {
                    format!("7k/3PP3/8/{pieces}/8/8/8/K7 w - - 0 1")
                } else {
                    let pieces = pieces.to_ascii_uppercase();
                    format!("k7/8/8/8/{pieces}/8/3pp3/7K b - - 0 1")
                };
                let p = Position::from_fen(&fen).unwrap();
                p.validate().unwrap();
                // One empty step, pawn to move, enemy king four files
                // away. Relation 5 gives (120 * 83 + 1440) / 64 = 178.
                // The own king distance caps at 8, so 52 * 178 / 64 = 144.
                let expected = Paths {
                    score: 144 + bonus,
                    minimum: 1,
                    best: 1,
                    terminal: Some(terminal),
                };
                assert_eq!(candidates(&p, &map, side, &[pawn]), expected, "{fen}");
                let packed = Retained::pack(p.pawn, &structure);
                assert_eq!(retained_paths(&p, &map, &packed)[side.index()], expected, "{fen}");
            }
        }
    }
}
