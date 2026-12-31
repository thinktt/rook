//! Private placement-coherent Activity. Physical tags determine blockers and
//! capture overrides. Supplied influence bytes remain the numerical authority.
use super::*;
use crate::attacks::{influence_knight_targets, influence_rays};
use crate::attacks::visibility::orthogonals;

mod layers;
mod mobility;
mod queen;
mod targets;

// A direct category is a pure function of the side, kind and target.
// Even if several pieces of this kind visit a square, they all give it
// the same mark. Resolve strength only for distinct king-visible hits.
// These are adjusted direct lookups, which carry no relation charge.
#[inline]
fn pressure<const K: usize>(
    keys: &targets::Keys,
    mut hits: u64,
) -> i32 {
    let mut units = 0;
    while hits != 0 {
        let t = hits.trailing_zeros() as usize;
        let c = targets::category_at::<K, true>(keys[t]);
        units += 1 + i32::from(K == 1) + i32::from(c >> 1);
        hits &= hits - 1;
    }
    8 * units
}

#[inline]
fn diagonals(source: Square, blockers: u64) -> u64 {
    crate::attacks::visibility::diagonals(source, blockers).0
}

// Relations depend on the cheapest enemy tier and multiplicity capped at four.
// Bytes 0..3 are already distinct. The next two groups encode rook and minor
// influence respectively, with four multiplicities each. A pawn attacks for
// less than every Activity piece, so any pawn profile is unfavorable.
const fn opponent_class(enemy: u8) -> u8 {
    match enemy {
        0..=3 => enemy,
        4..=15 => 3 + capped_count(enemy),
        16..=63 => 7 + capped_count(enemy),
        _ => 12,
    }
}

const fn capped_count(code: u8) -> u8 {
    let count = profile_sum(code);
    if count < 4 {
        count
    } else {
        4
    }
}

// A forced 2 is equivalent to facing no enemy support. A forced 3
// has its own column beyond all ordinary relations.
const HIGH_CAPTURE: u8 = 13;
type TargetClasses = [[u8; 256]; 8];

const fn target_classes(floors: [u8; 8]) -> TargetClasses {
    let mut classes = [[0; 256]; 8];
    let mut tag = 0;
    while tag < 8 {
        let mut enemy = 0;
        while enemy < 256 {
            classes[tag][enemy] = match floors[tag] {
                3 => HIGH_CAPTURE,
                2 => 0,
                _ => opponent_class(enemy as u8),
            };
            enemy += 1;
        }
        tag += 1;
    }
    classes
}

// Physical tags are empty, pawn, knight, bishop, rook, queen, king, unused.
static MINOR_TARGET: TargetClasses = target_classes([0, 0, 2, 2, 3, 3, 3, 0]);
static ROOK_TARGET: TargetClasses = target_classes([0, 0, 0, 0, 2, 3, 3, 0]);
static QUEEN_TARGET: TargetClasses = target_classes([0, 0, 0, 0, 0, 2, 0, 0]);

type Categories = [u8; 256 * 16];

const fn categories(tier: usize, remove: u8) -> Categories {
    // One exact profile per opponent class. Class 0 also covers enemy=0
    // shortcuts. Direct visits subtract from the normalized byte with
    // saturation, while additional visits use unadjusted support.
    let representatives = [0, 1, 2, 3, 4, 8, 12, 13, 16, 32, 48, 49, 64];
    let mut result = [0; 256 * 16];
    let mut own = 0;
    while own < 256 {
        let adjusted = (own as u8).saturating_sub(remove) as usize;
        let mut class = 0;
        while class < representatives.len() {
            let index = (adjusted << 8) | representatives[class];
            result[(own << 4) | class] = crate::relation_table::RELATIONS[tier][index] as u8;
            class += 1;
        }
        result[(own << 4) | HIGH_CAPTURE as usize] = 3;
        own += 1;
    }
    result
}

static MINOR_DIRECT: Categories = categories(1, Contribution::Minor as u8);
static ROOK_DIRECT: Categories = categories(2, Contribution::Rook as u8);
static QUEEN_DIRECT: Categories = categories(3, Contribution::Queen as u8);
static MINOR_EXTRA: Categories = categories(1, 0);
static ROOK_EXTRA: Categories = categories(2, 0);

#[cfg(test)]
#[inline]
fn category<const K: usize, const DIRECT: bool>(own: u8, enemy: u8, victim: Piece) -> u8 {
    let (classes, scores) = match (K, DIRECT) {
        (1 | 2, true) => (&MINOR_TARGET, &MINOR_DIRECT),
        (2, false) => (&MINOR_TARGET, &MINOR_EXTRA),
        (3, true) => (&ROOK_TARGET, &ROOK_DIRECT),
        (3, false) => (&ROOK_TARGET, &ROOK_EXTRA),
        (4, true) => (&QUEEN_TARGET, &QUEEN_DIRECT),
        _ => unreachable!(),
    };
    let class = classes[(victim.0 & 7) as usize][enemy as usize];
    scores[((own as usize) << 4) | class as usize]
}

#[derive(Clone, Copy)]
struct Side {
    occupied: u64,
    own: u64,
    bishop_stops: u64,
    rook_stops: u64,
    rook_forward_stops: u64,
}

impl Side {
    #[inline]
    fn new(position: &Position, color: Color) -> Self {
        let [a, b, c, black] = *position.attack_planes();
        let occupied = a | b | c;
        let own = if color == Color::Black {
            black
        } else {
            occupied ^ black
        };
        let knights_and_rooks = !a & (b ^ c);
        let rooks = c & !b & !a;
        let pawns = a & !(b | c);
        let kings = b & c & !a;
        Self {
            occupied,
            own,
            // A bishop sees through all enemies and friendly N/R.
            bishop_stops: own & !knights_and_rooks,
            // A rook sees through friendly rooks and all enemy nonpawns.
            rook_stops: (own & !rooks) | pawns,
            // Forward also sees through friendly N/B/Q.
            rook_forward_stops: (own & kings) | pawns,
        }
    }

    #[inline]
    fn destinations<const K: usize>(self, source: Square, color: Color) -> (u64, u64) {
        let (direct, visible) = match K {
            1 => (influence_knight_targets(source), 0),
            2 => (
                diagonals(source, self.occupied),
                diagonals(source, self.bishop_stops),
            ),
            3 => {
                let (r, _) = influence_rays(source);
                let forward = r[4 + color.index()];
                let vertical = (self.rook_stops & !forward) | self.rook_forward_stops;
                (
                    orthogonals(source, self.occupied, self.occupied),
                    orthogonals(source, self.rook_stops, vertical),
                )
            }
            4 => (
                diagonals(source, self.occupied)
                    | orthogonals(source, self.occupied, self.occupied),
                0,
            ),
            _ => unreachable!(),
        };
        // The first occupied square, including a transparent one, is direct.
        // An additional target is strictly beyond it. Filter friendly squares
        // after this distinction so they still affect occlusion.
        (direct & !self.own, visible & !(direct | self.own))
    }
}

// Separate monomorphs for adjacently generated planes and arbitrary
// prefilled maps. The inventory walk, marking and scoring stay shared.
trait Rating {
    fn measure<const K: usize>(&self, direct: u64, extra: u64, values: &[u16; 64], color: Color, source: Square, king: Square) -> mobility::Totals;
    fn pressure<const K: usize>(&self, hits: u64) -> i32;
}

impl Rating for targets::Keys {
    #[inline]
    fn measure<const K: usize>(
        &self, mut direct: u64, mut extra: u64, values: &[u16; 64], _color: Color, _source: Square, _king: Square,
    ) -> mobility::Totals {
        let keys = self;
        let mut result = mobility::Totals::default();
        if direct != 0 {
            let t = direct.trailing_zeros() as usize;
            let c = targets::category_at::<K, true>(keys[t]);
            result.direct(c, values[t]);
            direct &= direct - 1;
        }
        while direct != 0 {
            let t = direct.trailing_zeros() as usize;
            let c = targets::category_at::<K, true>(keys[t]);
            result.direct(c, values[t]);
            direct &= direct - 1;
        }
        while extra != 0 {
            let t = extra.trailing_zeros() as usize;
            let c = targets::category_at::<K, false>(keys[t]);
            result.additional(c, values[t]);
            extra &= extra - 1;
        }
        result
    }

    #[inline]
    fn pressure<const K: usize>(&self, hits: u64) -> i32 {
        pressure::<K>(self, hits)
    }
}

// Consume the maintained groups in N/B/R/Q order, skipping pawns once.
struct Scoring<'a> {
    remaining: &'a [Square],
    king: Square,
    curve: &'static mobility::Curve,
    score: i64,
    queries: u64,
}

#[inline]
fn accumulate<const K: usize>(
    position: &Position,
    map: &Influence,
    side: Side,
    color: Color,
    keys: &impl Rating,
    scoring: &mut Scoring<'_>,
) -> u64 {
    let mut marked = 0;
    let (sources, remaining) = scoring
        .remaining
        .split_at(position.counts[color.index()][K] as usize);
    scoring.remaining = remaining;
    for &source in sources {
        let values = mobility::row::<K>(color, source, scoring.king);
        let (direct, extra) = side.destinations::<K>(source, color);
        marked |= direct;
        let result = keys.measure::<K>(direct, extra, values, color, source, scoring.king);
        let (piece, work) = result.score::<K>(map, color, source, scoring.curve);
        scoring.score += piece;
        scoring.queries += work;
    }
    marked
}

#[cfg(test)]
pub(crate) fn compute(
    position: &Position,
    map: &Influence,
    material: i32,
    weights: [i32; 2],
) -> Activity {
    compute_with_phase(position, map, material, weights, position.phase(), None)
}

pub(crate) fn compute_with_phase(
    position: &Position,
    map: &Influence,
    material: i32,
    weights: [i32; 2],
    phase: Phase,
    profiles: Option<&[[u64; 8]; 2]>,
) -> Activity {
    if let Some(profiles) = profiles {
        let rows = layers::prepare(profiles, position.attack_planes());
        score(position, map, material, weights, phase, &rows)
    } else {
        let indices = targets::prepare(&position.board, map);
        score(position, map, material, weights, phase, &indices)
    }
}

fn score<R: Rating>(
    position: &Position,
    map: &Influence,
    material: i32,
    weights: [i32; 2],
    phase: Phase,
    indices: &[R; 2],
) -> Activity {
    let curve = mobility::curve(phase.endgame);
    let mut raw = [0i64; 2];
    let mut pressures = [0i32; 2];
    let mut queries = 0;
    for color in [Color::White, Color::Black] {
        let s = Side::new(position, color);
        let keys = &indices[color.index()];
        let king = position.plane_king(color.opponent());
        let pawns = position.counts[color.index()][PieceKind::Pawn.index()] as usize;
        let mut scoring = Scoring {
            remaining: &position.squares[color.index()][pawns..],
            king,
            curve,
            score: 0,
            queries: 0,
        };
        let n = accumulate::<1>(position, map, s, color, keys, &mut scoring);
        let b = accumulate::<2>(position, map, s, color, keys, &mut scoring);
        let r = accumulate::<3>(position, map, s, color, keys, &mut scoring);
        let q = accumulate::<4>(position, map, s, color, keys, &mut scoring);
        raw[color.index()] = scoring.score;
        queries += scoring.queries;
        let diagonal = diagonals(king, s.occupied);
        let orthogonal = orthogonals(king, s.occupied, s.occupied);
        // All direct masks already exclude attacker-occupied squares.
        let sum = keys.pressure::<1>(n & influence_knight_targets(king))
            + keys.pressure::<2>(b & diagonal)
            + keys.pressure::<3>(r & orthogonal)
            + keys.pressure::<4>(q & (diagonal | orthogonal));
        pressures[color.opponent().index()] = (sum - 12).max(0);
    }
    // Signed right shift is floor division, including negative totals.
    let pieces = raw.map(|score| ((276 * score + 128) >> 8) as i32);
    Activity {
        pieces,
        pressure: pressures,
        weighted: weighted(pieces, material, weights, phase),
        relation_queries: queries,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn random(state: &mut u64) -> u64 {
        *state ^= *state << 13;
        *state ^= *state >> 7;
        *state ^= *state << 17;
        *state
    }
    fn empty_square(board: &[Piece; 64], state: &mut u64, pawn: bool) -> usize {
        loop {
            let square = random(state) as usize % 64;
            if board[square].is_empty() && (!pawn || (8..56).contains(&square)) {
                return square;
            }
        }
    }
    fn constructed(state: &mut u64) -> Position {
        let mut board = [Piece::EMPTY; 64];
        for side in [Color::White, Color::Black] {
            let square = empty_square(&board, state, false);
            board[square] = Piece::new(side, PieceKind::King);
            let mut pawns = 0;
            for _ in 0..(random(state) % 16) {
                let mut kind = PieceKind::ALL[random(state) as usize % 5];
                if kind == PieceKind::Pawn && pawns == 8 {
                    kind = PieceKind::Knight;
                }
                if kind == PieceKind::Pawn {
                    pawns += 1;
                }
                let square = empty_square(&board, state, kind == PieceKind::Pawn);
                board[square] = Piece::new(side, kind);
            }
        }
        let mut placement = String::new();
        for rank in (0..8).rev() {
            if rank != 7 {
                placement.push('/');
            }
            let mut empty = 0u8;
            for file in 0..8 {
                let piece = board[rank * 8 + file];
                if piece.is_empty() {
                    empty += 1;
                    continue;
                }
                if empty != 0 {
                    placement.push((b'0' + empty) as char);
                    empty = 0;
                }
                placement.push(piece.fen_char());
            }
            if empty != 0 {
                placement.push((b'0' + empty) as char);
            }
        }
        Position::from_fen(&format!(
            "{placement} {} KQkq - 0 1",
            if random(state) & 1 == 0 { "w" } else { "b" }
        ))
        .unwrap()
    }

    #[test]
    fn repeated_direct_target_marks_once_per_kind_even_when_weak() {
        // Both white knights reach c3, which a knight on e4 could hit.
        // Black's king is on e4. The white bishop on b2 also reaches c3.
        let p = Position::from_fen("8/8/8/8/4k3/8/NB2N3/K7 w - - 0 1").unwrap();
        let mut map = Influence { profiles: [[0; 64]; 2] };
        let target = Square::parse("c3").unwrap();
        let bit = 1u64 << target.0;
        let color = Color::White;
        let side = Side::new(&p, color);
        for &n in p.piece_squares(color, PieceKind::Knight) {
            assert_ne!(side.destinations::<1>(n, color).0 & bit, 0);
        }
        assert_ne!(influence_knight_targets(Square::parse("e4").unwrap()) & bit, 0);
        for (enemy, expected) in [(64, 16), (0, 24)] {
            map.profiles[1][target.0 as usize] = enemy;
            let keys = targets::prepare(&p.board, &map);
            assert_eq!(pressure::<1>(&keys[color.index()], bit), expected);
            assert_eq!(compute(&p, &map, 0, [1024; 2]),
                       super::super::compute(&p, &map, 0, [1024; 2]));
        }
    }

    #[test]
    fn coherent_order_full_groups_and_supplied_profile_bytes() {
        let mut state = 0x19cf_fec0_93a2_4b17u64;
        for fen in [
            "7k/8/8/8/8/8/8/K7 w - - 0 1",
            "qnnbrbbk/qrrnnbbq/8/8/8/8/QRRNNBBQ/QNNBRBBK w - - 0 1",
            "7k/8/8/8/8/8/QQQQQQQQ/KQQQQQQQ b - - 0 1",
            "rrrrrrrk/rrrrrrrr/8/8/8/8/8/K7 w - - 0 1",
            "7k/8/8/8/8/8/NNNNNNNN/KNNNNNNN w - - 0 1",
            "bbbbbbbk/bbbbbbbb/8/8/8/8/8/K7 w - - 0 1",
        ] {
            let mut p = Position::from_fen(fen).unwrap();
            for i in 0..192 {
                for side in 0..2 {
                    let mut start = 0;
                    for count in p.counts[side] {
                        let end = start + usize::from(count);
                        p.squares[side][start..end].reverse();
                        start = end;
                    }
                }
                p.validate().unwrap();
                let mut map = Influence::build(&p);
                if i != 0 {
                    for byte in map.profiles.iter_mut().flatten() {
                        *byte = random(&mut state) as u8 & [255, 3, 0, 63][i % 4];
                    }
                }
                let planes = core::array::from_fn(|c| core::array::from_fn(|bit| {
                    let mut mask = 0u64;
                    for t in 0..64 {
                        mask |= u64::from((map.profiles[c][t] >> bit) & 1) << t;
                    }
                    mask
                }));
                let expected = super::super::compute(&p, &map, -145, [1600, 8192]);
                for data in [Some(&planes), None] {
                    assert_eq!(compute_with_phase(&p, &map, -145, [1600, 8192], p.phase(), data),
                               expected);
                }
            }
        }
    }

    #[test]
    fn activity_from_normalized_planes_matches_public_scoring() {
        let mut state = 0x2ebf_5170_a21c_be3a;
        for p in [
            "7k/8/8/8/8/8/8/KQQQQQQQ w - - 0 1",
            "k7/6q1/1q3q2/8/8/2Q3Q1/1Q6/7K b - - 0 1",
            "7k/8/3N1N2/2N3N1/8/2NP1PN1/3N1N2/K3Q3 w - - 0 1",
            "8/8/3N1N2/2N1k1N1/8/2NP1PN1/3N1N2/K3Q3 b - - 0 1",
        ].iter().map(|fen| Position::from_fen(fen).unwrap())
            .chain((0..2048).map(|_| constructed(&mut state)))
        {
            let mut planes = [[u64::MAX; 8]; 2];
            let map = crate::influence::build_with_planes(&p, Some(&mut planes));
            assert_eq!(map, Influence::build(&p));
            for side in 0..2 {
                for t in 0..64 {
                    for bit in 0..8 {
                        assert_eq!((planes[side][bit] >> t) & 1,
                                   u64::from((map.profiles[side][t] >> bit) & 1));
                    }
                }
            }
            assert_eq!(
                compute_with_phase(&p, &map, 31, [1337, 4096], p.phase(), Some(&planes)),
                super::super::compute(&p, &map, 31, [1337, 4096]), "{}", p.placement(),
            );
        }
    }

    #[test]
    fn exact_comparison_random_positions_and_maps() {
        let mut state = 0xd6f7_f04d_5a77_a86a;
        for _ in 0..10000 {
            let p = constructed(&mut state);
            let native = Influence::build(&p);
            let mut custom = native;
            for byte in custom.profiles.iter_mut().flatten() {
                *byte = random(&mut state) as u8;
            }
            for map in [&native, &custom] {
                let material = random(&mut state) as i32;
                let weights = [10240, 1024];
                assert_eq!(
                    compute(&p, map, material, weights),
                    super::super::compute(&p, map, material, weights),
                    "{}",
                    p.placement()
                );
            }
        }
    }

    #[test]
    fn exact_comparison_every_relation_byte_pair() {
        let mut map = Influence {
            profiles: [[0; 64]; 2],
        };
        for own in 0..=255 {
            map.profiles[0][0] = own;
            for enemy in 0..=255 {
                map.profiles[1][0] = enemy;
                for v in 0..=6 {
                    let victim = Piece(if v == 0 { 0 } else { v | 8 });
                    for kind in [
                        PieceKind::Knight,
                        PieceKind::Bishop,
                        PieceKind::Rook,
                        PieceKind::Queen,
                    ] {
                        let expected = direct_category(&map, Color::White, kind, Square(0), victim);
                        let actual = match kind {
                            PieceKind::Knight => category::<1, true>(own, enemy, victim),
                            PieceKind::Bishop => category::<2, true>(own, enemy, victim),
                            PieceKind::Rook => category::<3, true>(own, enemy, victim),
                            PieceKind::Queen => category::<4, true>(own, enemy, victim),
                            _ => unreachable!(),
                        };
                        assert_eq!(expected, actual as i64);
                        if matches!(kind, PieceKind::Bishop | PieceKind::Rook) {
                            let expected =
                                capture_priority(kind, victim, relation(own, enemy, kind) as i64);
                            let actual = if kind == PieceKind::Bishop {
                                category::<2, false>(own, enemy, victim)
                            } else {
                                category::<3, false>(own, enemy, victim)
                            };
                            assert_eq!(expected, actual as i64);
                        }
                    }
                }
            }
        }
    }
}
