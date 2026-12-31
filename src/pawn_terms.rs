//! Current consumers of retained pawn structure, before progress and weighting.

use crate::influence::{profile_sum, relation, Influence, Relation};
use crate::pawn_structure::{PawnStructure, Weakness};
use crate::position::Position;
use crate::types::{Color, Piece, PieceKind, Square};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct PawnTerms {
    pub structure: [i32; 2],
    pub raw_piece: [i32; 2],
    pub piece: [i32; 2],
    pub relation_queries: u64,
}

const ADVANCE: [[i32; 8]; 6] = [
    [5, 10, 20, 25, 25, 20, 10, 5],
    [6, 12, 20, 25, 25, 20, 12, 6],
    [4, 8, 14, 16, 16, 14, 8, 4],
    [3, 4, 5, 6, 6, 5, 4, 3],
    [0; 8],
    [0; 8],
];
const ISOLATED: [[i32; 8]; 6] = [
    [5, 10, 10, 4, 4, 7, 7, 3],
    [5, 10, 10, 4, 4, 7, 7, 3],
    [5, 10, 10, 4, 4, 7, 7, 3],
    [5, 10, 10, 4, 4, 7, 7, 3],
    [2, 5, 5, 2, 2, 3, 3, 1],
    [0; 8],
];
const EXPOSED: [[i32; 8]; 6] = [
    [3, 3, 4, 6, 6, 4, 3, 3],
    [3, 3, 4, 6, 6, 4, 3, 3],
    [2, 2, 3, 4, 4, 3, 2, 2],
    [1, 1, 2, 3, 3, 2, 1, 1],
    [0; 8],
    [0; 8],
];
const KNIGHT: [[i32; 8]; 8] = [
    [0; 8],
    [0; 8],
    [0, 0, 2, 4, 4, 2, 0, 0],
    [0, 0, 6, 10, 10, 6, 0, 0],
    [0, 0, 10, 16, 16, 10, 0, 0],
    [0, 0, 12, 20, 20, 12, 0, 0],
    [0, 0, 0, 12, 12, 0, 0, 0],
    [0; 8],
];
const SLIDER: [[i32; 8]; 8] = [
    [0; 8],
    [0; 8],
    [0; 8],
    [0, 0, 5, 9, 9, 5, 0, 0],
    [0, 7, 10, 15, 15, 10, 7, 0],
    [0, 9, 13, 15, 15, 13, 9, 0],
    [0, 4, 6, 9, 9, 6, 4, 0],
    [0; 8],
];
const OCCUPIED: [[i32; 4]; 4] = [[5, 10, 5, 5], [1, 5, 5, 5], [1, 2, 3, 2], [1, 5, 5, 5]];

#[inline]
fn normalized_rank(square: Square, side: Color) -> usize {
    if side == Color::White {
        square.rank() as usize + 1
    } else {
        8 - square.rank() as usize
    }
}

#[inline]
fn advance(square: Square, side: Color) -> Square {
    square
        .offset(0, if side == Color::White { 1 } else { -1 })
        .expect("pawn on a promotion rank")
}

const fn influence_class(code: u8) -> u8 {
    if code >= 16 {
        0
    } else if code & 12 != 0 {
        1
    } else if code & 2 != 0 {
        2
    } else {
        3
    }
}

// Decode each wrapped profile byte once, including the different extra
// points for advancing against a pawn and for knight support.
#[derive(Clone, Copy)]
struct Profile {
    sum: u8,
    class: u8,
    advance: u8,
    knight: u8,
}

static PROFILES: [Profile; 256] = {
    let mut table = [Profile {
        sum: 0,
        class: 0,
        advance: 0,
        knight: 0,
    }; 256];
    let mut i = 0;
    while i < table.len() {
        let code = i as u8;
        let sum = profile_sum(code);
        table[i] = Profile {
            sum,
            class: influence_class(code),
            advance: sum + (code >> 6 != 0) as u8,
            knight: sum + (code & 14 != 0) as u8,
        };
        i += 1;
    }
    table
};

fn advance_pressure(
    position: &Position,
    influence: &Influence,
    side: Color,
    square: Square,
) -> i32 {
    let target = advance(square, side);
    let own = influence.code(side, target);
    let opponent = influence.code(side.opponent(), target);
    let occupant = position.board[target.0 as usize];
    let pressure = (PROFILES[opponent as usize].advance as i32 - PROFILES[own as usize].sum as i32
        + i32::from(!occupant.is_empty() && occupant.color() != side))
    .clamp(0, 4);
    ADVANCE[normalized_rank(square, side) - 2][square.file() as usize] * pressure / 4
}

fn rook_line(position: &Position, influence: &Influence, side: Color, square: Square) -> i32 {
    let mut best = 0;
    for (df, dr) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
        let mut empty = 0;
        let mut found = false;
        let mut next = square.offset(df, dr);
        while let Some(target) = next {
            let piece = position.board[target.0 as usize];
            if piece == Piece::new(side, PieceKind::Rook) {
                found = true;
            } else if piece.is_empty() {
                if influence.code(side.opponent(), target) >> 6 == 0 {
                    empty += 1;
                }
            } else {
                break;
            }
            next = target.offset(df, dr);
        }
        if found {
            let value = match empty {
                0 => 20,
                1 => 10,
                _ => 5,
            };
            best = best.max(if df == 0 { value * 2 } else { value });
        }
    }
    best
}

fn occupied_pressure(
    position: &Position,
    influence: &Influence,
    side: Color,
    square: Square,
) -> i32 {
    let own = PROFILES[influence.code(side, square) as usize];
    let enemy = PROFILES[influence.code(side.opponent(), square) as usize];
    if enemy.sum < own.sum.max(1) {
        return 0;
    }
    let base = OCCUPIED[enemy.class as usize][own.class as usize];
    base + if own.class == 1 {
        rook_line(position, influence, side, square)
    } else {
        0
    }
}

/// Local native contributors, observed independently of structural selection.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct PawnPressure {
    pub advance: i32,
    pub occupied: i32,
    pub rook_line: i32,
}

/// The caller supplies a present pawn on ranks 2–7. This diagnostic seam uses
/// the same pressure producers as selected structural penalties; it does not
/// change which contributors ordinary evaluation selects or charges.
pub fn pressure_observed(
    position: &Position,
    influence: &Influence,
    square: Square,
) -> PawnPressure {
    let pawn = position.board[square.0 as usize];
    debug_assert!(!pawn.is_empty() && pawn.kind() == PieceKind::Pawn);
    debug_assert!((1..=6).contains(&square.rank()));
    let side = pawn.color();
    PawnPressure {
        advance: advance_pressure(position, influence, side, square),
        occupied: occupied_pressure(position, influence, side, square),
        rook_line: rook_line(position, influence, side, square),
    }
}

fn structural_penalty(
    position: &Position,
    influence: &Influence,
    side: Color,
    square: Square,
    weakness: Weakness,
) -> (i32, u64) {
    match weakness {
        Weakness::None => (0, 0),
        Weakness::Isolated => {
            let mut penalty = ISOLATED[normalized_rank(square, side) - 2][square.file() as usize]
                + occupied_pressure(position, influence, side, square);
            if position.board[advance(square, side).0 as usize]
                != Piece::new(side.opponent(), PieceKind::Pawn)
            {
                penalty += 5 * advance_pressure(position, influence, side, square) / 8;
            }
            (penalty, 0)
        }
        Weakness::BlockedBackward => (occupied_pressure(position, influence, side, square), 0),
        Weakness::ExposedBackward => (
            occupied_pressure(position, influence, side, square)
                + advance_pressure(position, influence, side, square)
                + EXPOSED[normalized_rank(square, side) - 2][square.file() as usize],
            0,
        ),
        Weakness::ExposedLevel => {
            let target = advance(square, side);
            if !position.board[target.0 as usize].is_empty() {
                return (occupied_pressure(position, influence, side, square) + 4, 0);
            }
            let outcome = relation(
                influence.code(side, target),
                influence.code(side.opponent(), target),
                PieceKind::Pawn,
            );
            if outcome == Relation::Unfavorable {
                (occupied_pressure(position, influence, side, square) + 4, 1)
            } else {
                (0, 1)
            }
        }
    }
}

// Cost depends on the two classes and the sign of enemy - max(own, 1).
// Sum the high class fields and the biased five-bit difference without
// a carry. All byte profiles have a sum from zero through eleven.
const ROOK_WALK: u8 = 16;
static DEFEND: [u8; 256] = {
    let mut out = [0; 256];
    let mut i = 0;
    while i < 256 {
        let sum = profile_sum(i as u8);
        assert!(sum <= 11);
        out[i] = (influence_class(i as u8) << 5) + 11 - if sum == 0 { 1 } else { sum };
        i += 1;
    }
    out
};
static ATTACK: [u16; 256] = {
    let mut out = [0; 256];
    let mut i = 0;
    while i < 256 {
        out[i] = ((influence_class(i as u8) as u16) << 7) + profile_sum(i as u8) as u16;
        i += 1;
    }
    out
};
static OCCUPIED_COST: [u8; 512] = {
    let mut cost = [0; 512];
    let mut i = 0;
    while i < 512 {
        let own = (i >> 5) & 3;
        let enemy = i >> 7;
        if i & 31 >= 11 {
            cost[i] = OCCUPIED[enemy][own] as u8 | if own == 1 { ROOK_WALK } else { 0 };
        }
        i += 1;
    }
    cost
};

// A normalized sum ranges from 0 to 11. Add 11 before subtracting
// support, then include the opposing pawn tier and physical obstruction.
// The biased difference is in 0..=24. Slot 0 also suppresses advance
// pressure for an isolated pawn blocked by an opposing pawn.
static ADVANCE_COST: [[[u8; 32]; 64]; 2] = {
    let mut costs = [[[0; 32]; 64]; 2];
    let mut t = 8;
    while t < 56 {
        let r = t / 8 - 1;
        let f = t % 8;
        let mut d = 0;
        while d < 32 {
            let pressure = if d < 11 {
                0
            } else if d > 15 {
                4
            } else {
                d as i32 - 11
            };
            let base = ADVANCE[r][f] * pressure / 4;
            costs[0][t][d] = (EXPOSED[r][f] + base) as u8;
            costs[1][t][d] = (ISOLATED[r][f] + 5 * base / 8) as u8;
            d += 1;
        }
        t += 1;
    }
    costs
};

#[inline(always)]
fn live_penalty(
    position: &Position,
    influence: &Influence,
    side: Color,
    square: Square,
    weakness: Weakness,
) -> (i32, u64) {
    let i = side.index();
    let t = square.0 as usize;
    let next = if i == 0 { t + 8 } else { t - 8 };
    let (extra, queries) = match weakness {
        Weakness::None => return (0, 0),
        Weakness::BlockedBackward => (0, 0),
        Weakness::ExposedLevel => {
            let empty = position.board[next].is_empty();
            if empty
                && relation(
                    influence.profiles[i][next],
                    influence.profiles[i ^ 1][next],
                    PieceKind::Pawn,
                ) != Relation::Unfavorable
            {
                return (0, 1);
            }
            (4, u64::from(empty))
        }
        Weakness::Isolated | Weakness::ExposedBackward => {
            let isolated = weakness == Weakness::Isolated;
            let front = position.board[next];
            let delta = if isolated && front == Piece::new(side.opponent(), PieceKind::Pawn) {
                0
            } else {
                let own = PROFILES[influence.profiles[i][next] as usize].sum;
                let enemy = PROFILES[influence.profiles[i ^ 1][next] as usize].advance;
                11 - own + enemy + u8::from(!front.is_empty() && front.color() != side)
            };
            let norm = t ^ (i * 56);
            (
                i32::from(ADVANCE_COST[isolated as usize][norm][usize::from(delta & 31)]),
                0,
            )
        }
    };
    let own = DEFEND[influence.profiles[i][t] as usize] as usize;
    let enemy = ATTACK[influence.profiles[i ^ 1][t] as usize] as usize;
    let value = OCCUPIED_COST[(own + enemy) & 511];
    let line = if value & ROOK_WALK != 0 {
        rook_line(position, influence, side, square)
    } else {
        0
    };
    (extra + i32::from(value & 15) + line, queries)
}

// Viewed from White. For Black, swapping the bytes of both retained pawn
// masks reverses ranks, and XOR 56 makes the corresponding square lookup.
#[derive(Clone, Copy)]
struct PieceGeometry {
    left_ahead: u64,
    right_ahead: u64,
    behind: u64,
    knight: i32,
    slider: i32,
}

const fn adjacent_file(square: Square, file_step: i8, rank_step: i8) -> u64 {
    let mut mask = 0;
    let mut next = square.offset(file_step, rank_step);
    while let Some(target) = next {
        mask |= 1u64 << target.0;
        next = target.offset(0, rank_step);
    }
    mask
}

const fn piece_geometry() -> [PieceGeometry; 64] {
    let mut table = [PieceGeometry {
        left_ahead: 0,
        right_ahead: 0,
        behind: 0,
        knight: 0,
        slider: 0,
    }; 64];
    let mut i = 0;
    while i < table.len() {
        let square = Square(i as u8);
        table[i] = PieceGeometry {
            left_ahead: adjacent_file(square, -1, 1),
            right_ahead: adjacent_file(square, 1, 1),
            behind: adjacent_file(square, -1, -1) | adjacent_file(square, 1, -1),
            knight: KNIGHT[i / 8][i % 8],
            slider: SLIDER[i / 8][i % 8],
        };
        i += 1;
    }
    table
}

static GEOMETRY: [PieceGeometry; 64] = piece_geometry();

// Give each side physical masks. A mixed-color cursor can then visit
// both sets of pieces without swapping either retained pawn board.
static BLACK_GEOMETRY: [PieceGeometry; 64] = {
    let source = piece_geometry();
    let mut result = source;
    let mut t = 0;
    while t < 64 {
        let g = source[t ^ 56];
        result[t] = PieceGeometry {
            left_ahead: g.left_ahead.swap_bytes(),
            right_ahead: g.right_ahead.swap_bytes(),
            behind: g.behind.swap_bytes(),
            ..g
        };
        t += 1;
    }
    result
};

impl PieceGeometry {
    #[inline]
    fn slider_value(&self, enemy_pawns: u64) -> i32 {
        if enemy_pawns & (self.left_ahead | self.right_ahead) == 0 {
            self.slider
        } else {
            0
        }
    }
}

/// Raw, ungated piece activity and its own selected rook-relation queries.
/// Ordinary composition must apply the phase gate before invoking this seam.
pub fn raw_piece_terms(
    position: &Position,
    influence: &Influence,
    retained: &PawnStructure,
) -> ([i32; 2], u64) {
    let mut pawns = [0u64; 2];
    for side in [Color::White, Color::Black] {
        for pawn in retained.pawn_slice(side) {
            pawns[side.index()] |= 1u64 << pawn.square.0;
        }
    }
    piece_terms::<false>(position, influence, pawns)
}

// A zero source value cannot score, including with a multiplier or
// favorable rook relation. Such a rook never pays a query either.
const fn active(values: &[[i32; 8]; 8]) -> [u64; 2] {
    let mut white = 0u64;
    let mut t = 0;
    while t < 64 {
        if values[t / 8][t % 8] != 0 {
            white |= 1u64 << t;
        }
        t += 1;
    }
    [white, white.swap_bytes()]
}

const ACTIVE_KNIGHT: [u64; 2] = active(&KNIGHT);
const ACTIVE_SLIDER: [u64; 2] = active(&SLIDER);

// A rook can never score against a normalized pawn or minor tier.
// Each of the remaining sixteen enemy bytes occupies one bit. Compile
// the combined favorable-or-supported-contested predicate once.
static ROOK_SCORES: [u16; 256] = {
    let mut masks = [0; 256];
    let mut own = 0;
    while own < 256 {
        let mut enemy = 0;
        while enemy < 16 {
            let outcome = crate::relation_table::RELATIONS[2][(own << 8) | enemy];
            if matches!(outcome, Relation::Favorable)
                || (matches!(outcome, Relation::Contested) && own & 12 != 0)
            {
                masks[own] |= 1 << enemy;
            }
            enemy += 1;
        }
        own += 1;
    }
    masks
};

#[inline(always)]
fn rook_scores(own: u8, enemy: u8) -> bool {
    (enemy < 16) & ((ROOK_SCORES[own as usize] >> (enemy & 15)) & 1 != 0)
}

// On a coherent placement the live tag gives the side and piece kind.
// Only the retained pawn masks determine the adjacent-file geometry.
#[inline(always)]
fn live_terms(
    position: &Position,
    influence: &Influence,
    pawns: [u64; 2],
) -> ([i32; 2], u64) {
    const DARK: u64 = 0xaa55_aa55_aa55_aa55;
    let [a, b, c, black] = *position.attack_planes();
    let minor = b & !c;
    let all_knights = minor & !a;
    let bishops = minor & a;
    let rooks = c & !(a | b);
    let active = |mask: [u64; 2]| (mask[0] & !black) | (mask[1] & black);
    let mut knights = all_knights & active(ACTIVE_KNIGHT);
    let mut sliders = (bishops | rooks) & active(ACTIVE_SLIDER);
    let mut scores = [0; 2];
    let mut queries = 0;
    while knights != 0 {
        let t = knights.trailing_zeros() as usize;
        knights &= knights - 1;
        let side = position.board[t].color();
        let i = side.index();
        let j = i ^ 1;
        let g = if i == 0 { &GEOMETRY[t] } else { &BLACK_GEOMETRY[t] };
        let unguarded = |file: u64| (pawns[j] & file != 0) & (pawns[i] & file == 0);
        if unguarded(g.left_ahead) | unguarded(g.right_ahead) {
            continue;
        }
        let own = influence.profiles[i][t];
        // All active squares have a forward neighbor in this orientation.
        let front = if i == 0 { t + 8 } else { t - 8 };
        let blocked = position.board[front] == Piece::new(side.opponent(), PieceKind::Pawn);
        let mut factor = 2 + i32::from(PROFILES[own as usize].knight)
            + 2 * i32::from(pawns[i] & g.behind != 0) + 3 * i32::from(blocked);
        if own >= 64 {
            let enemy = if i == 0 { black } else { !black };
            let theirs = bishops & enemy;
            let shade = if (1u64 << t) & DARK != 0 { DARK } else { !DARK };
            let unsafe_minors = (all_knights & enemy) | (theirs & shade)
                | (theirs & theirs.wrapping_sub(1));
            factor += 2 * i32::from(unsafe_minors == 0);
        }
        scores[i] += factor * g.knight / 4;
    }
    while sliders != 0 {
        let t = sliders.trailing_zeros() as usize;
        sliders &= sliders - 1;
        let piece = position.board[t];
        let i = piece.color().index();
        let j = i ^ 1;
        let g = if i == 0 { &GEOMETRY[t] } else { &BLACK_GEOMETRY[t] };
        if pawns[j] & (g.left_ahead | g.right_ahead) != 0 {
            continue;
        }
        if piece.kind() == PieceKind::Rook {
            queries += 1;
            if !rook_scores(influence.profiles[i][t], influence.profiles[j][t]) {
                continue;
            }
        }
        scores[i] += g.slider;
    }
    (scores, queries)
}

fn piece_terms<const COHERENT: bool>(
    position: &Position,
    influence: &Influence,
    pawns: [u64; 2],
) -> ([i32; 2], u64) {
    if COHERENT {
        return live_terms(position, influence, pawns);
    }
    let mut scores = [0; 2];
    let mut queries = 0;
    for side in [Color::White, Color::Black] {
        let opponent = side.opponent();
        let (own_pawns, enemy_pawns, flip) = match side {
            Color::White => (pawns[0], pawns[1], 0),
            Color::Black => (pawns[1].swap_bytes(), pawns[0].swap_bytes(), 56),
        };
        let score = &mut scores[side.index()];
        for &square in position.piece_squares(side, PieceKind::Knight) {
            let geometry = &GEOMETRY[(square.0 ^ flip) as usize];
            let left = geometry.left_ahead;
            let right = geometry.right_ahead;
            // An own pawn guards only its own file against a hostile pawn.
            if geometry.knight == 0
                || (enemy_pawns & left != 0 && own_pawns & left == 0)
                || (enemy_pawns & right != 0 && own_pawns & right == 0)
            {
                continue;
            }
            let own = influence.code(side, square);
            let mut factor = if own_pawns & geometry.behind != 0 {
                4
            } else {
                2
            };
            factor += PROFILES[own as usize].knight as i32;
            // Every non-zero KNIGHT entry has a valid forward square.
            if position.board[advance(square, side).0 as usize]
                == Piece::new(opponent, PieceKind::Pawn)
            {
                factor += 3;
            }
            let counts = &position.counts[opponent.index()];
            if own >> 6 != 0 && counts[PieceKind::Knight.index()] == 0 {
                let bishops = position.piece_squares(opponent, PieceKind::Bishop);
                if bishops.is_empty()
                    || (bishops.len() == 1
                        && (bishops[0].file() + bishops[0].rank()) % 2
                            != (square.file() + square.rank()) % 2)
                {
                    factor += 2;
                }
            }
            *score += factor * geometry.knight / 4;
        }
        for &square in position.piece_squares(side, PieceKind::Bishop) {
            *score += GEOMETRY[(square.0 ^ flip) as usize].slider_value(enemy_pawns);
        }
        for &square in position.piece_squares(side, PieceKind::Rook) {
            let value = GEOMETRY[(square.0 ^ flip) as usize].slider_value(enemy_pawns);
            if value == 0 {
                continue;
            }
            queries += 1;
            let own = influence.code(side, square);
            let outcome = relation(own, influence.code(opponent, square), PieceKind::Rook);
            if outcome == Relation::Favorable || (outcome == Relation::Contested && own & 12 != 0) {
                *score += value;
            }
        }
    }
    (scores, queries)
}

/// Current selected penalties, retaining cached base scores even when some
/// descriptors no longer name a same-color pawn. Includes only this work's R.
pub fn structure_terms(
    position: &Position,
    influence: &Influence,
    retained: &PawnStructure,
) -> ([i32; 2], u64) {
    let (scores, queries, _) = structure_and_pawns(position, influence, retained);
    (scores, queries)
}

fn structure_and_pawns(
    position: &Position,
    influence: &Influence,
    retained: &PawnStructure,
) -> ([i32; 2], u64, [u64; 2]) {
    let mut scores = retained.base_score;
    let mut relation_queries = 0;
    let mut pawns = [0u64; 2];
    for side in [Color::White, Color::Black] {
        for descriptor in retained.pawn_slice(side) {
            let square = descriptor.square;
            let current = position.board[square.0 as usize];
            // Piece activity needs every retained square, even stale ones.
            // Only structural penalties test present-day membership.
            pawns[side.index()] |= 1u64 << square.0;
            if descriptor.weakness == Weakness::None || current != Piece::new(side, PieceKind::Pawn)
            {
                continue;
            }
            let (penalty, queries) =
                structural_penalty(position, influence, side, square, descriptor.weakness);
            scores[side.index()] -= penalty;
            relation_queries += queries;
        }
    }
    (scores, relation_queries, pawns)
}

pub fn compute(position: &Position, influence: &Influence, retained: &PawnStructure) -> PawnTerms {
    compute_with_phase(position, influence, retained, position.phase())
}

pub fn compute_with_phase(
    position: &Position,
    influence: &Influence,
    retained: &PawnStructure,
    phase: crate::position::Phase,
) -> PawnTerms {
    let (structure, relation_queries, pawns) = structure_and_pawns(position, influence, retained);
    finish::<false>(position, influence, structure, relation_queries, pawns, phase)
}

/// Requires coherent current placement. The selected pawn entry may be stale.
#[cfg_attr(target_arch = "wasm32", inline(never))]
pub(crate) fn from_retained(
    position: &Position,
    influence: &Influence,
    retained: &crate::pawn_structure::Retained,
    phase: crate::position::Phase,
) -> PawnTerms {
    let mut scores = retained.base_score;
    let mut queries = 0;
    for side in [Color::White, Color::Black] {
        for (square, weakness) in retained.weak(side) {
            if position.board[square.0 as usize] == Piece::new(side, PieceKind::Pawn) {
                let (penalty, work) = live_penalty(position, influence, side, square, weakness);
                scores[side.index()] -= penalty;
                queries += work;
            }
        }
    }
    // Piece geometry depends on *all* retained squares, even after
    // a full identity collision with different present-day pawns.
    finish::<true>(position, influence, scores, queries, retained.pawns, phase)
}

fn finish<const COHERENT: bool>(
    position: &Position,
    influence: &Influence,
    structure: [i32; 2],
    relation_queries: u64,
    pawns: [u64; 2],
    phase: crate::position::Phase,
) -> PawnTerms {
    let mut result = PawnTerms {
        structure,
        relation_queries,
        ..PawnTerms::default()
    };
    let weight = (phase.opening + phase.middlegame) as i32;
    if weight > 16 {
        let (raw, queries) = piece_terms::<COHERENT>(position, influence, pawns);
        result.raw_piece = raw;
        result.relation_queries += queries;
        for side in [Color::White, Color::Black] {
            result.piece[side.index()] = (raw[side.index()] * weight + 128) / 256;
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::pawn_structure::{fresh, PawnCache};

    fn position(placement: &str) -> Position {
        Position::from_fen(&format!("{placement} w - - 0 1")).unwrap()
    }

    fn compare_prices(p: &Position, map: &Influence, side: Color, at: Square) {
        for weakness in [
            Weakness::None,
            Weakness::Isolated,
            Weakness::BlockedBackward,
            Weakness::ExposedBackward,
            Weakness::ExposedLevel,
        ] {
            assert_eq!(
                live_penalty(p, map, side, at, weakness),
                structural_penalty(p, map, side, at, weakness),
                "{side:?} {at:?} {weakness:?} {map:?}"
            );
        }
    }

    #[test]
    fn all_pressure_profile_pairs_keep_rook_line_and_relation_work() {
        let p = position("7k/8/8/8/3P4/3R4/8/K7");
        let at = Square::parse("d4").unwrap();
        let mut map = Influence::build(&p);
        for own in 0..=255u8 {
            for enemy in 0..=255u8 {
                for t in [at, advance(at, Color::White)] {
                    map.profiles[0][t.0 as usize] = own;
                    map.profiles[1][t.0 as usize] = enemy;
                }
                compare_prices(&p, &map, Color::White, at);
            }
        }
    }

    #[test]
    fn pawn_pressure_matches_all_orientations_and_blockers() {
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        for side in [Color::White, Color::Black] {
            for t in 8..56 {
                let at = Square(t);
                let front = advance(at, side);
                for blocker in [
                    Piece::EMPTY,
                    Piece::new(side, PieceKind::Knight),
                    Piece::new(side.opponent(), PieceKind::Rook),
                    Piece::new(side.opponent(), PieceKind::Pawn),
                ] {
                    if blocker == Piece::new(side.opponent(), PieceKind::Pawn)
                        && matches!(front.rank(), 0 | 7)
                    {
                        continue;
                    }
                    let mut p = position(if front.0 == 0 || front.0 == 63 {
                        "6k1/8/8/8/8/8/8/1K6"
                    } else {
                        "7k/8/8/8/8/8/8/K7"
                    });
                    for (sq, piece) in [(at, Piece::new(side, PieceKind::Pawn)), (front, blocker)] {
                        if !piece.is_empty() {
                            let i = piece.color().index();
                            let n = p.counts[i].iter().map(|&v| usize::from(v)).sum::<usize>();
                            p.squares[i][n] = p.squares[i][n - 1];
                            p.squares[i][n - 1] = sq;
                            p.counts[i][piece.kind().index()] += 1;
                            p.board[sq.0 as usize] = piece;
                        }
                    }
                    p.recompute_derived();
                    p.validate().unwrap();
                    let bytes = [0, 1, 2, 3, 4, 7, 15, 31, 63, 127, 255];
                    for own in bytes {
                        for enemy in bytes {
                            map.profiles[side.index()][front.0 as usize] = own;
                            map.profiles[side.opponent().index()][front.0 as usize] = enemy;
                            compare_prices(&p, &map, side, at);
                        }
                    }
                }
            }
        }
    }

    fn fresh_terms(placement: &str) -> PawnTerms {
        let p = position(placement);
        let influence = Influence::build(&p);
        compute(&p, &influence, &fresh(&p, &influence, [1024; 2]))
    }

    #[test]
    fn isolated_advance_rounding_is_staged_and_backward_rows_do_not_stack() {
        let p = position("2r4k/8/8/8/2P5/8/8/K7");
        let influence = Influence::build(&p);
        let square = Square::parse("c4").unwrap();
        assert_eq!(advance_pressure(&p, &influence, Color::White, square), 3);
        assert_eq!(occupied_pressure(&p, &influence, Color::White, square), 5);
        assert_eq!(fresh_terms("2r4k/8/8/8/2P5/8/8/K7").structure[0], -19);
        assert_eq!(fresh_terms("7k/8/8/5p2/3P4/4P3/8/K7").structure[0], -18);
        assert_eq!(fresh_terms("7k/8/8/3p4/3Pp3/4P3/8/K7").structure[0], 0);
    }

    #[test]
    fn isolated_files_are_asymmetric_and_black_structure_is_not_negated() {
        for (placement, side, expected) in [
            ("7k/8/8/8/8/8/P7/K7", Color::White, -8),
            ("7k/8/8/8/8/8/7P/K7", Color::White, -6),
            ("7k/p7/8/8/8/8/8/K7", Color::Black, -8),
            ("7k/7p/8/8/8/8/8/K7", Color::Black, -6),
        ] {
            assert_eq!(
                fresh_terms(placement).structure[side.index()],
                expected,
                "{placement}"
            );
        }
    }

    #[test]
    fn exposed_level_queries_count_even_when_the_relation_suppresses_penalty() {
        let original = position("7k/8/8/5p2/8/3PP3/8/K7");
        let influence = Influence::build(&original);
        let retained = fresh(&original, &influence, [1024; 2]);
        let contested = compute(&original, &influence, &retained);
        assert_eq!((contested.structure[0], contested.relation_queries), (4, 1));
        let missing_support = position("7k/8/8/5p2/8/4P3/8/K7");
        let unfavorable = compute(
            &missing_support,
            &Influence::build(&missing_support),
            &retained,
        );
        assert_eq!(
            (unfavorable.structure[0], unfavorable.relation_queries),
            (0, 1)
        );
        let occupied = position("7k/8/8/5p2/4N3/3PP3/8/K7");
        let blocked = compute(&occupied, &Influence::build(&occupied), &retained);
        assert_eq!((blocked.structure[0], blocked.relation_queries), (0, 0));
        let missing_enemy = position("7k/8/8/8/8/3PP3/8/K7");
        let favorable = compute(&missing_enemy, &Influence::build(&missing_enemy), &retained);
        assert_eq!((favorable.structure[0], favorable.relation_queries), (4, 1));
    }

    #[test]
    fn rook_lines_use_maximum_and_only_augment_rook_class_pressure() {
        let p = position("7k/8/8/8/3P3r/3R4/3N4/K7");
        let influence = Influence::build(&p);
        let pawn = Square::parse("d4").unwrap();
        assert_eq!(rook_line(&p, &influence, Color::White, pawn), 40);
        assert_eq!(occupied_pressure(&p, &influence, Color::White, pawn), 45);
        let priority = position("3r3k/8/8/8/3P3r/2PR4/3N4/K7");
        let ip = Influence::build(&priority);
        assert_eq!(rook_line(&priority, &ip, Color::White, pawn), 40);
        assert_eq!(occupied_pressure(&priority, &ip, Color::White, pawn), 1);
        // Empty squares before the first rook count; a queen terminates the ray.
        let long = position("7k/8/8/8/3P4/7r/8/K2R4");
        assert_eq!(
            rook_line(&long, &Influence::build(&long), Color::White, pawn),
            10
        );
        let queen = position("7k/8/8/8/3P4/3Q4/8/K2R4");
        assert_eq!(
            rook_line(&queen, &Influence::build(&queen), Color::White, pawn),
            0
        );
    }

    #[test]
    fn retained_collision_keeps_base_and_skips_missing_current_descriptors() {
        let a = position("7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K7");
        let b = position("7k/8/2p4P/2p5/7P/1p6/p5PP/K7");
        let mut cache = PawnCache::new();
        let retained = cache.select(&a, &Influence::build(&a));
        let selected = cache.select(&b, &Influence::build(&b));
        assert!(selected.reused);
        assert_eq!(a.pawn, b.pawn);
        let terms = compute(&b, &Influence::build(&b), &selected.structure);
        assert_eq!(terms.structure, retained.structure.base_score);
        assert_eq!(
            (terms.raw_piece, terms.piece, terms.relation_queries),
            ([0; 2], [0; 2], 0)
        );
    }

    #[test]
    fn filtered_piece_groups_equal_live_lists_even_with_unrelated_retained_pawns() {
        let mut seed = 0xd4b3_92bc_facc_7481u64;
        let mut random = || {
            seed ^= seed << 7;
            seed ^= seed >> 9;
            seed
        };
        let mut check = |p: &Position| {
            let mut map = Influence::build(p);
            for _ in 0..24 {
                let pawns = [random() & random(), random() & random()];
                assert_eq!(
                    piece_terms::<true>(p, &map, pawns),
                    piece_terms::<false>(p, &map, pawns),
                    "{} {pawns:?}", p.placement()
                );
                for byte in map.profiles.iter_mut().flatten() {
                    *byte = random() as u8;
                }
            }
        };
        for side in [Color::White, Color::Black] {
            let i = side.index();
            for kind in [PieceKind::Knight, PieceKind::Bishop, PieceKind::Rook] {
                for t in 1..63 {
                    let mut p = position("7k/8/8/8/8/8/8/K7");
                    p.squares[i][1] = p.squares[i][0];
                    p.squares[i][0] = Square(t);
                    p.counts[i][kind.index()] = 1;
                    p.board[t as usize] = Piece::new(side, kind);
                    p.recompute_derived();
                    check(&p);
                }
            }
        }
        for fen in [
            "1b5k/8/1r2p3/4N3/2bP1R2/4B3/8/K7",
            "7k/3N3r/1NBRBR2/2R1BN2/2nrbn2/1brbrrn1/R6n/K7",
            "7k/8/3r4/2b5/4R3/5B2/8/K7",
        ] {
            check(&position(fen));
        }
    }

    #[test]
    fn piece_eligibility_uses_retained_geometry_not_current_pawn_membership() {
        let old = position("7k/8/p7/8/8/8/8/K7");
        let retained = fresh(&old, &Influence::build(&old), [1024; 2]);
        let current = position("1r5q/8/3p4/4B3/8/8/8/NK4k1");
        let influence = Influence::build(&current);
        let fresh_current = fresh(&current, &influence, [1024; 2]);
        assert_eq!(raw_piece_terms(&current, &influence, &retained).0[0], 15);
        assert_eq!(
            raw_piece_terms(&current, &influence, &fresh_current).0[0],
            0
        );
        let terms = compute(&current, &influence, &retained);
        assert_eq!(terms.structure[1], retained.base_score[1]);
        assert_eq!(terms.raw_piece[0], 15);
    }

    #[test]
    fn knight_file_guards_factors_and_current_opposing_minor_material() {
        let p = position("7k/8/3p1P2/4N3/8/8/8/K7");
        let i = Influence::build(&p);
        assert_eq!(raw_piece_terms(&p, &i, &fresh(&p, &i, [1024; 2])).0[0], 0);
        for (back_rank, expected) in [
            ("7k", 48),
            ("6bk", 48),
            ("5b1k", 40),
            ("2b3bk", 40),
            ("n6k", 40),
        ] {
            let p = position(&format!("{back_rank}/8/4p3/4N3/3P4/8/8/K3R3"));
            let i = Influence::build(&p);
            assert_eq!(
                raw_piece_terms(&p, &i, &fresh(&p, &i, [1024; 2])).0[0],
                expected,
                "{back_rank}"
            );
        }
        let before = position("7k/8/4p3/4N3/3P4/8/8/K3R3");
        let retained = fresh(&before, &Influence::build(&before), [1024; 2]);
        let after = position("7k/8/8/4N3/3P4/8/8/K3R3");
        assert_eq!(
            raw_piece_terms(&after, &Influence::build(&after), &retained).0[0],
            36
        );
        let rounded = position("7k/8/8/8/8/2N2N2/1P4P1/K7");
        let i = Influence::build(&rounded);
        assert_eq!(
            raw_piece_terms(&rounded, &i, &fresh(&rounded, &i, [1024; 2])).0[0],
            6
        );
    }

    #[test]
    fn rook_contested_support_requires_normalized_rook_category_and_counts_queries() {
        for (support, expected) in [("3R4", 15), ("3Q4", 0)] {
            let p = position(&format!("7k/8/8/3R3r/8/8/{support}/K7"));
            let i = Influence::build(&p);
            let retained = fresh(&p, &i, [1024; 2]);
            assert_eq!(raw_piece_terms(&p, &i, &retained), ([expected, 0], 1));
        }
    }

    #[test]
    fn current_phase_gate_suppresses_raw_work_and_rounds_after_color_sum() {
        let gated = position("1r5q/8/8/3R4/8/8/P6P/K6k");
        let pg = gated.phase();
        assert_eq!(pg.opening + pg.middlegame, 16);
        let i = Influence::build(&gated);
        let retained = fresh(&gated, &i, [1024; 2]);
        assert_eq!(raw_piece_terms(&gated, &i, &retained), ([15, 0], 1));
        let skipped = compute(&gated, &i, &retained);
        assert_eq!(
            (skipped.raw_piece, skipped.piece, skipped.relation_queries),
            ([0; 2], [0; 2], 0)
        );
        let active = position("1r5q/8/8/3R4/8/8/P3P2P/K6k");
        let phase = active.phase();
        assert_eq!(phase.opening + phase.middlegame, 24);
        let terms = fresh_terms("1r5q/8/8/3R4/8/8/P3P2P/K6k");
        assert_eq!(
            (terms.raw_piece, terms.piece, terms.relation_queries),
            ([15, 0], [1, 0], 1)
        );
        let summed = fresh_terms("1r5q/8/8/8/2B2B2/8/P7/K6k");
        assert_eq!((summed.raw_piece[0], summed.piece[0]), (10, 1));
    }

    #[test]
    fn mirrored_geometry_matches_relative_files_for_all_piece_pawn_pairs() {
        for side in [Color::White, Color::Black] {
            let flip = if side == Color::White { 0 } else { 56 };
            for square in (0..64).map(Square) {
                let geometry = &GEOMETRY[(square.0 ^ flip) as usize];
                let rank = normalized_rank(square, side);
                let file = square.file() as usize;
                assert_eq!(geometry.knight, KNIGHT[rank - 1][file]);
                if geometry.knight != 0 {
                    assert!((2..=7).contains(&rank));
                }
                for pawn in (0..64).map(Square) {
                    let bit = 1u64 << (pawn.0 ^ flip);
                    let ahead = normalized_rank(pawn, side) > rank;
                    let behind = normalized_rank(pawn, side) < rank;
                    let left = pawn.file() + 1 == square.file();
                    let right = pawn.file() == square.file() + 1;
                    assert_eq!(geometry.left_ahead & bit != 0, left && ahead);
                    assert_eq!(geometry.right_ahead & bit != 0, right && ahead);
                    assert_eq!(geometry.behind & bit != 0, (left || right) && behind);
                    let slider = if (left || right) && ahead {
                        0
                    } else {
                        SLIDER[rank - 1][file]
                    };
                    assert_eq!(geometry.slider_value(bit), slider);
                }
            }
        }
    }

    #[test]
    fn duplicates_charge_each_descriptor_but_block_a_rook_only_once() {
        use crate::pawn_structure::PawnDescriptor;
        let p = position("7k/8/8/3R4/8/8/4P3/K7");
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        map.profiles[1][Square::parse("e3").unwrap().0 as usize] = 64;
        let mut retained = PawnStructure::EMPTY;
        retained.base_score = [6, 12];
        retained.pawns[0][..2].fill(PawnDescriptor {
            square: Square::parse("e2").unwrap(),
            candidate: false,
            weakness: Weakness::ExposedLevel,
        });
        retained.pawns[1][..2].fill(PawnDescriptor {
            square: Square::parse("c6").unwrap(),
            candidate: false,
            weakness: Weakness::Isolated,
        });
        retained.lengths = [2, 2];
        let phase = crate::position::Phase {
            opening: 256,
            middlegame: 0,
            endgame: 0,
        };
        let terms = compute_with_phase(&p, &map, &retained, phase);
        assert_eq!(terms.structure, [-2, 12]);
        assert_eq!(terms.raw_piece, [0, 0]);
        assert_eq!(terms.relation_queries, 2);
        retained.lengths[1] = 0;
        let empty = compute_with_phase(&p, &map, &retained, phase);
        assert_eq!(empty.raw_piece, [15, 0]);
        assert_eq!(empty.relation_queries, 3);
    }
}

#[test]
fn compact_rook_outcome_matches_all_normalized_profiles() {
    for own in 0..=255u8 {
        for enemy in 0..=255u8 {
            let outcome = relation(own, enemy, PieceKind::Rook);
            assert_eq!(
                rook_scores(own, enemy),
                outcome == Relation::Favorable || (outcome == Relation::Contested && own & 12 != 0),
                "own={own} enemy={enemy}",
            );
        }
    }
}

#[test]
fn mixed_live_sources_match_lists_with_knight_shades_and_promotions() {
    let mut state = 0x56c4_daab_18c3_f7a8u64;
    let mut draw = || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state
    };
    for fen in [
        "7k/8/3p4/3N4/4R3/8/8/K7",
        "7k/8/3p4/3N4/4R3/2b5/8/K7",
        "7k/8/3p4/3N4/4R3/3b4/8/K7",
        "7k/8/3p4/3N4/4R3/3b1b2/8/K7",
        "7k/8/3p4/3N4/4R3/4n3/8/K7",
        "7k/2NNNN2/1BRBRBR1/2nnnn2/1rbrbrb1/2NNNN2/8/K7",
    ] {
        for reflected in [false, true] {
            let placement = if reflected {
                fen.split('/').rev().collect::<Vec<_>>().join("/").chars().map(|c| {
                    if c.is_ascii_lowercase() { c.to_ascii_uppercase() } else { c.to_ascii_lowercase() }
                }).collect::<String>()
            } else {
                fen.to_owned()
            };
            let p = Position::from_fen(&format!("{placement} w - - 0 1")).unwrap();
            p.validate().unwrap();
            for sample in 0..256 {
                let map = Influence { profiles: std::array::from_fn(|_| {
                    std::array::from_fn(|_| draw() as u8 | 64 * u8::from(sample < 16))
                }) };
                let pawns = if sample < 16 { [0; 2] } else { [draw() & draw(), draw() & draw()] };
                assert_eq!(live_terms(&p, &map, pawns), piece_terms::<false>(&p, &map, pawns));
            }
        }
    }
}
