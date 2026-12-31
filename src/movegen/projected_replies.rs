//! Q asks for zero, the sole legal reply, or at least two. Check status
//! and placement are already known from its projection. A tactical move
//! never advances a pawn two squares, and a checked side cannot castle.
//! Thus no lost history or latent right can affect this inventory.
use super::MoveList;
use crate::attacks::{
    influence_knight_targets, influence_pawn_targets, visibility,
    AttackBits,
};
use crate::types::{Color, Move, MoveKind, PieceKind, Square};

#[inline]
fn pop(bits: &mut u64) -> Square {
    let square = Square(bits.trailing_zeros() as u8);
    *bits &= *bits - 1;
    square
}

pub(crate) fn generate(
    projected: &AttackBits,
    king: Square,
    side: Color,
    single_checker: Option<Square>,
    out: &mut MoveList,
) -> usize {
    out.clear();
    let [a, b, c, black] = *projected.planes();
    let occupied = a | b | c;
    let own = if side == Color::White {
        occupied ^ black
    } else {
        black
    };
    let kings = b & c;
    let mut targets = projected.legal_king_steps(king, side);
    while targets != 0 {
        let to = pop(&mut targets);
        out.push(Move::new(king, to, MoveKind::Ordinary));
        if out.len == 2 {
            return 2;
        }
    }
    // No EP is possible here. With two or more independent checking
    // routes, a non-king move with one destination cannot answer both.
    let Some(checker) = single_checker else {
        return out.len;
    };
    if kings & (1u64 << checker.0) != 0 {
        return out.len;
    }
    // As in full nonking evasion, resolving the sole checker is
    // sufficient unless this source uncovers a second line.
    let own = own & !projected.absolute_pins(king, side);
    let pawns = own & a & !(b | c);
    let knights = own & b & !(a | c);
    let bishops = own & a & (b ^ c);
    let rooks = own & c & !b;
    let df = checker.file() as i8 - king.file() as i8;
    let dr = checker.rank() as i8 - king.rank() as i8;
    let aligned = df == 0 || dr == 0 || df.abs() == dr.abs();
    // Start with the occupied checker square, then interpositions.
    let mut to = checker;
    loop {
        let pawn_sources = if to == checker {
            influence_pawn_targets(side.opponent(), to)
        } else {
            let bit = 1u64 << to.0;
            let (single, double) = if side == Color::White {
                (bit >> 8, (bit >> 16) & 0xff00)
            } else {
                (bit << 8, (bit << 16) & (0xffu64 << 48))
            };
            if single & occupied == 0 {
                single | double
            } else {
                single
            }
        };
        let mut sources = (pawns & pawn_sources)
            | (knights & influence_knight_targets(to))
            | (bishops & visibility::diagonal(to, occupied))
            | (rooks & visibility::straight(to, occupied));
        while sources != 0 {
            let from = pop(&mut sources);
            if (to.rank() == 0 || to.rank() == 7) && pawns & (1u64 << from.0) != 0 {
                for kind in [PieceKind::Queen, PieceKind::Rook] {
                    out.push(Move::new(from, to, MoveKind::Promotion(kind)));
                    if out.len == 2 {
                        return 2;
                    }
                }
            } else {
                out.push(Move::new(from, to, MoveKind::Ordinary));
                if out.len == 2 {
                    return 2;
                }
            }
        }
        if !aligned {
            break;
        }
        to = to.offset(-df.signum(), -dr.signum()).unwrap();
        if to == king {
            break;
        }
    }
    out.len
}
