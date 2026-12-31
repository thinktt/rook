//! Evaluate the direct queen category on every target in parallel.
//! Each bit plane is one bit of the normalized, wrapping profile byte.

#[derive(Clone, Copy)]
pub(super) struct Categories<W> {
    pub(super) favorable: W,
    pub(super) contested: W,
}

#[inline]
pub(super) fn categories<W: super::layers::Plane>(
    own: &[W; 8],
    enemy: &[W; 8],
    queens: W,
) -> Categories<W> {
    let [w, q, r, rr, m, mm, p, pp] = *own;
    // Remove two units by saturating subtraction. Nonempty support
    // afterwards is equivalent to an original byte strictly above two.
    let high_digit = rr | mm | pp;
    let upper = m | p;
    let ordinary = r | upper;
    let one = high_digit | ordinary | (w & q);
    // A digit >=2, two distinct upper digits, or a weak unit paired
    // with any upper digit leaves at least two units. Borrowing from
    // a lone minor or pawn also leaves >=2 units when q is absent.
    // Equivalently own >= 5 except for 6, 18 and 66, whose adjusted
    // profiles contain exactly one rook, minor and pawn respectively.
    let two = high_digit | (r & upper) | (m & p) | (w & ordinary) | (!q & upper);

    // A queen target always scores two. Otherwise enemy bytes 0,1,2,3
    // mean no support, weak only, queen only and queen plus weak. Any
    // higher byte contains a cheaper tier and always scores zero.
    let [a, b, c, d, e, f, g, h] = *enemy;
    let eligible = !(c | d | e | f | g | h);
    let favorable = queens | (eligible & !b & (!a | one));
    let contested = !queens & eligible & b & ((!a & one) | two);
    Categories {
        favorable,
        contested,
    }
}

#[test]
fn every_normalized_profile_pair_and_queen_override() {
    use super::{direct_category, Color, Influence, Piece, PieceKind, Square};
    let encode =
        |code: u8| std::array::from_fn(|bit| if code & (1 << bit) != 0 { u64::MAX } else { 0 });
    let mut map = Influence {
        profiles: [[0; 64]; 2],
    };
    for own in 0..=255u8 {
        map.profiles[0][0] = own;
        for enemy in 0..=255u8 {
            map.profiles[1][0] = enemy;
            let pattern = 0x5a5a_33cc_aa55_00ff;
            let classes = categories(&encode(own), &encode(enemy), pattern);
            let expected = direct_category(
                &map,
                Color::White,
                PieceKind::Queen,
                Square(0),
                Piece::EMPTY,
            );
            assert_eq!(
                classes.favorable,
                if expected == 2 { u64::MAX } else { pattern }
            );
            assert_eq!(classes.contested, if expected == 1 { !pattern } else { 0 });
        }
    }
}
