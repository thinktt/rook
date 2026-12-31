//! Unordered subset for an unchecked, coherent ordinary parent.
//! Cover every occupied destination and every quiet queen contact.
//! Also try one legal pawn step if needed to rule out a sole move.
//! A full generation is still required on a tie or continuation.
use super::{Checkers, GenerationSafety, MoveList};
use crate::attacks::{
    influence_king_targets, influence_knight_targets, influence_pawn_targets, visibility,
};
use crate::position::{Position, NO_SQUARE};
use crate::types::{Color, Move, MoveKind, PieceKind, Square};

/// Return false without constructing a subset if a special pawn move might exist.
pub(crate) fn generate(position: &Position, out: &mut MoveList) -> bool {
    let [a, b, c, black] = *position.attack_planes();
    let side = position.side;
    let own = if side == Color::White { !black } else { black };
    let pawns = own & a & !(b | c);
    let penultimate: u64 = if side == Color::White {
        0xff << 48
    } else {
        0xff << 8
    };
    if position.ep != NO_SQUARE || pawns & penultimate != 0 {
        return false;
    }

    out.clear();
    let occupied = a | b | c;
    let victims = occupied & !own & !(b & c);
    let king = position.plane_king(side);
    let safety = GenerationSafety::new(
        position,
        king,
        Checkers {
            squares: [Square(0); 2],
            len: 0,
        },
    );
    let mut emit = |from: Square, mut hits: u64| {
        while hits != 0 {
            let to = Square(hits.trailing_zeros() as u8);
            hits &= hits - 1;
            let movement = Move::new(from, to, MoveKind::Ordinary);
            if safety.accepts(position, movement) {
                out.push(movement);
            }
        }
    };

    // Bring victims back a rank, then fan out onto both possible source
    // files. Visit only pawns with a capture, including both hits if forked.
    const FILE_A: u64 = 0x0101_0101_0101_0101;
    const FILE_H: u64 = FILE_A << 7;
    let back = |bits: u64| {
        if side == Color::White {
            bits >> 8
        } else {
            bits << 8
        }
    };
    let adjacent = back(victims);
    let mut sources = pawns & (((adjacent << 1) & !FILE_A) | ((adjacent >> 1) & !FILE_H));
    while sources != 0 {
        let from = Square(sources.trailing_zeros() as u8);
        sources &= sources - 1;
        emit(from, influence_pawn_targets(side, from) & victims);
    }
    for &from in position.piece_squares(side, PieceKind::Knight) {
        emit(from, influence_knight_targets(from) & victims);
    }
    for &from in position.piece_squares(side, PieceKind::Bishop) {
        let moves = visibility::diagonal(from, occupied);
        emit(from, moves & victims);
    }
    for &from in position.piece_squares(side, PieceKind::Rook) {
        let moves = visibility::straight(from, occupied);
        emit(from, moves & victims);
    }
    for &from in position.piece_squares(side, PieceKind::Queen) {
        let moves = visibility::diagonal(from, occupied) | visibility::straight(from, occupied);
        let their_king = position.plane_king(side.opponent());
        let contacts = influence_king_targets(their_king) & !occupied;
        emit(from, moves & (victims | contacts));
    }
    emit(king, influence_king_targets(king) & victims);
    // A single step to an empty square cannot be a recapture. Promotion
    // and en passant have already been excluded. Keep the usual pin test.
    if out.len == 1 {
        let mut steps = pawns & back(!occupied);
        while steps != 0 {
            let from = steps.trailing_zeros() as u8;
            steps &= steps - 1;
            let to = if side == Color::White {
                from + 8
            } else {
                from - 8
            };
            let movement = Move::new(Square(from), Square(to), MoveKind::Ordinary);
            if safety.accepts(position, movement) {
                out.push(movement);
                break;
            }
        }
    }
    true
}
