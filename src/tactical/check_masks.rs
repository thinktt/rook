//! Coherent noncheck tactical construction. All occupants are opaque here;
//! these are legal-geometry rays, not transparent evaluation Influence rays.
use crate::attacks::{influence_king_targets, influence_knight_targets, influence_rays};
use crate::geometry::{Leaps, KING_TARGETS, KNIGHT_SOURCES};
use crate::movegen::MoveList;
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, PieceKind, Square};

use crate::attacks::visibility::{diagonal, straight};

#[inline]
fn reach<const KIND: usize>(occupied: u64, source: Square) -> u64 {
    match PieceKind::ALL[KIND] {
        PieceKind::Bishop => diagonal(source, occupied),
        PieceKind::Rook => straight(source, occupied),
        PieceKind::Queen => diagonal(source, occupied) | straight(source, occupied),
        _ => unreachable!(),
    }
}

/// Skip the order walk when no choice is possible.
#[inline]
fn emit_simple(out: &mut MoveList, source: Square, hits: u64) -> bool {
    if hits == 0 {
        return true;
    }
    if hits & (hits - 1) == 0 {
        out.push(Move::new(
            source,
            Square(hits.trailing_zeros() as u8),
            MoveKind::Ordinary,
        ));
        return true;
    }
    false
}

fn emit_leaps(out: &mut MoveList, source: Square, hits: u64, order: &Leaps) {
    if emit_simple(out, source, hits) {
        return;
    }
    for &target in &order.squares[..order.len as usize] {
        if hits & (1u64 << target) != 0 {
            out.push(Move::new(source, Square(target), MoveKind::Ordinary));
        }
    }
}

fn emit_rays(out: &mut MoveList, source: Square, hits: u64, rays: &[u64; 8]) {
    for (dir, &ray) in rays.iter().enumerate() {
        let mut targets = hits & ray;
        while targets != 0 {
            let index = if dir & 1 == 0 {
                targets.trailing_zeros()
            } else {
                63 - targets.leading_zeros()
            };
            targets ^= 1u64 << index;
            out.push(Move::new(source, Square(index as u8), MoveKind::Ordinary));
        }
    }
}

fn sliders<const KIND: usize>(
    position: &Position,
    out: &mut MoveList,
    occupied: u64,
    victims: u64,
    checks: u64,
    enemy_king: Square,
) {
    for &source in position.piece_squares(position.side, PieceKind::ALL[KIND]) {
        // A joined setup can have this source already checking. Vacating it
        // then extends the checking ray, otherwise the king view is unchanged.
        let bit = 1u64 << source.0;
        let direct = if checks & bit != 0 {
            reach::<KIND>(occupied ^ bit, enemy_king)
        } else {
            checks
        };
        let hits = reach::<KIND>(occupied, source) & (victims | (direct & !occupied));
        if !emit_simple(out, source, hits) {
            emit_rays(out, source, hits, influence_rays(source).0);
        }
    }
}

/// All quiet non-promoting pawn checks already occur in the prefix. Compute
/// the remaining emitting sources in parallel, walking chronology only when
/// at least two different pawns can emit.
#[inline]
fn pawn_suffix(position: &Position, out: &mut MoveList, occupied: u64, victims: u64, pawns: u64) {
    const A: u64 = 0x0101010101010101;
    const H: u64 = A << 7;
    let white = position.side == Color::White;
    let (first, second, near, quiet) = if white {
        (
            (victims & !A) >> 9,
            (victims & !H) >> 7,
            0xffu64 << 48,
            !occupied >> 8,
        )
    } else {
        (
            (victims & !H) << 9,
            (victims & !A) << 7,
            0xffu64 << 8,
            !occupied << 8,
        )
    };
    let sources = pawns & (first | second | (near & quiet));
    if sources == 0 {
        return;
    }
    let mut emit = |source: Square| {
        let bit = 1u64 << source.0;
        let to = |offset| {
            Square(if white {
                source.0 + offset
            } else {
                source.0 - offset
            })
        };
        let kind = if bit & near != 0 {
            let promote = MoveKind::Promotion(PieceKind::Queen);
            if bit & quiet != 0 {
                out.push(Move::new(source, to(8), promote));
            }
            promote
        } else {
            MoveKind::Ordinary
        };
        if bit & first != 0 {
            out.push(Move::new(source, to(9), kind));
        }
        if bit & second != 0 {
            out.push(Move::new(source, to(7), kind));
        }
    };
    if sources & (sources - 1) == 0 {
        emit(Square(sources.trailing_zeros() as u8));
    } else {
        for &source in position.piece_squares(position.side, PieceKind::Pawn) {
            if sources & (1u64 << source.0) != 0 {
                emit(source);
            }
        }
    }
}

pub(super) fn generate_suffix(
    position: &Position,
    out: &mut MoveList,
    side: Color,
    enemy_king: Square,
) -> crate::attacks::QChecks {
    let [a, b, c, black] = *position.attack_planes();
    let occupied = a | b | c;
    let enemy = if side == Color::White { black } else { !black };
    let victims = occupied & enemy & !(1u64 << enemy_king.0);
    let pawns = a & !b & !c & !enemy;
    pawn_suffix(position, out, occupied, victims, pawns);

    let knight_destinations = victims | (influence_knight_targets(enemy_king) & !occupied);
    for &source in position.piece_squares(side, PieceKind::Knight) {
        let hits = influence_knight_targets(source) & knight_destinations;
        emit_leaps(out, source, hits, &KNIGHT_SOURCES[source.0 as usize]);
    }
    let bishop = diagonal(enemy_king, occupied);
    let rook = straight(enemy_king, occupied);
    sliders::<2>(position, out, occupied, victims, bishop, enemy_king);
    sliders::<3>(position, out, occupied, victims, rook, enemy_king);
    sliders::<4>(position, out, occupied, victims, bishop | rook, enemy_king);
    for &source in position.piece_squares(side, PieceKind::King) {
        let hits = influence_king_targets(source) & victims;
        emit_leaps(out, source, hits, &KING_TARGETS[source.0 as usize]);
    }
    crate::attacks::QChecks::from_reach(position, enemy_king.0 as usize, bishop, rook)
}

#[cfg(test)]
#[test]
fn line_reach_agrees_with_coordinate_walk_for_every_occupancy() {
    use crate::attacks::line;
    use crate::geometry::DIRECTIONS;
    for index in 0..64 {
        let source = Square(index);
        let (rays, _) = influence_rays(source);
        for pair in (0..8).step_by(2) {
            let up = rays[pair];
            let down = rays[pair + 1];
            let mask = up | down;
            let mut occupied = mask;
            loop {
                let mut expected = 0u64;
                for &(df, dr) in &DIRECTIONS[pair..pair + 2] {
                    let mut cursor = source;
                    while let Some(next) = cursor.offset(df, dr) {
                        expected |= 1u64 << next.0;
                        if occupied & (1u64 << next.0) != 0 {
                            break;
                        }
                        cursor = next;
                    }
                }
                assert_eq!(line(occupied, up, down), expected);
                if occupied == 0 {
                    break;
                }
                occupied = (occupied - 1) & mask;
            }
        }
    }
}
