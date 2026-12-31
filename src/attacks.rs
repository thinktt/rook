//! Placement-owned exact Piece-tag planes for geometric queries.
//! Capped ordered checker identities and evaluation influence keep separate owners.
use crate::geometry::{DIRECTIONS, KNIGHT, KNIGHT_SOURCES};
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, Piece, PieceKind, Square};

pub(crate) mod visibility;
mod q_checks;
pub(crate) use q_checks::QChecks;
mod check_map;
pub(crate) use check_map::CheckMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct AttackBits {
    planes: [u64; 4],
}

#[repr(align(64))]
struct Masks {
    knight: [u64; 64],
    king: [u64; 64],
    pawn_sources: [[u64; 64]; 2],
    rays: [[u64; 8]; 64],
    increasing: [bool; 8],
}

const fn masks() -> Masks {
    let mut result = Masks {
        knight: [0; 64],
        king: [0; 64],
        pawn_sources: [[0; 64]; 2],
        rays: [[0; 8]; 64],
        increasing: [false; 8],
    };
    let mut index = 0;
    while index < 64 {
        let square = Square(index as u8);
        let mut direction = 0;
        while direction < 8 {
            let (df, dr) = DIRECTIONS[direction];
            result.increasing[direction] = df as i16 + 8 * dr as i16 > 0;
            if let Some(target) = square.offset(df, dr) {
                result.king[index] |= 1u64 << target.0;
            }
            let mut cursor = square;
            while let Some(target) = cursor.offset(df, dr) {
                result.rays[index][direction] |= 1u64 << target.0;
                cursor = target;
            }
            let (df, dr) = KNIGHT[direction];
            if let Some(target) = square.offset(df, dr) {
                result.knight[index] |= 1u64 << target.0;
            }
            direction += 1;
        }
        let mut side = 0;
        while side < 2 {
            let back = if side == 0 { -1 } else { 1 };
            if let Some(target) = square.offset(-1, back) {
                result.pawn_sources[side][index] |= 1u64 << target.0;
            }
            if let Some(target) = square.offset(1, back) {
                result.pawn_sources[side][index] |= 1u64 << target.0;
            }
            side += 1;
        }
        index += 1;
    }
    result
}

static MASKS: Masks = masks();

// Interior squares only, empty for unaligned pairs. One row per king.
static BETWEEN: [[u64; 64]; 64] = {
    let geometry = masks();
    let mut rows = [[0; 64]; 64];
    let mut king = 0;
    while king < 64 {
        let mut d = 0;
        while d < 8 {
            let ray = geometry.rays[king][d];
            let mut targets = ray;
            while targets != 0 {
                let to = targets.trailing_zeros() as usize;
                rows[king][to] = ray & geometry.rays[to][d ^ 1];
                targets &= targets - 1;
            }
            d += 1;
        }
        king += 1;
    }
    rows
};

#[inline]
pub(crate) fn between(king: Square, target: Square) -> u64 {
    BETWEEN[king.0 as usize][target.0 as usize]
}


// Sources that could attack any adjacent destination on an empty board.
// Each of the four unions belongs to the king's origin, not its destination.
#[derive(Clone, Copy)]
struct KingZone {
    knights: u64,
    kings: u64,
    diagonal: u64,
    orthogonal: u64,
}

static KING_ZONES: [KingZone; 64] = {
    let geometry = masks();
    let mut zones = [KingZone {
        knights: 0,
        kings: 0,
        diagonal: 0,
        orthogonal: 0,
    }; 64];
    let mut i = 0;
    while i < zones.len() {
        let mut steps = geometry.king[i];
        while steps != 0 {
            let to = steps.trailing_zeros() as usize;
            steps &= steps - 1;
            let r = &geometry.rays[to];
            zones[i].knights |= geometry.knight[to];
            zones[i].kings |= geometry.king[to];
            zones[i].diagonal |= r[0] | r[1] | r[2] | r[3];
            zones[i].orthogonal |= r[4] | r[5] | r[6] | r[7];
        }
        i += 1;
    }
    zones
};

/// Existing immutable geometry for the private coherent evaluation producer.
/// Return references, not a copied per-source ray row or a rebuilt table.
#[inline]
pub(crate) fn influence_rays(square: Square) -> (&'static [u64; 8], &'static [bool; 8]) {
    (&MASKS.rays[square.0 as usize], &MASKS.increasing)
}


/// Existing immutable leaper masks, only for a coherent private producer.
/// Pawn target direction is the opposite-side source row at this square.
#[inline]
pub(crate) fn influence_pawn_targets(side: Color, square: Square) -> u64 {
    MASKS.pawn_sources[side.opponent().index()][square.0 as usize]
}
#[inline]
pub(crate) fn influence_knight_targets(square: Square) -> u64 {
    MASKS.knight[square.0 as usize]
}
#[inline]
pub(crate) fn influence_king_targets(square: Square) -> u64 {
    MASKS.king[square.0 as usize]
}

/// A line runs from the highest occupied square on its descending ray
/// through the lowest occupant on its ascending ray, or to the end of
/// the board on an open ray. Keep only squares on the two rays.
#[inline]
pub(crate) fn line(occupied: u64, up: u64, down: u64) -> u64 {
    let upper = occupied & up;
    // A sentinel at bit zero extends an empty descending ray to the edge.
    let zeros = ((occupied & down) | 1).leading_zeros();
    let interval = if cfg!(target_arch = "wasm32") {
        // The borrow flips exactly the bits from the lower blocker
        // through the first upper blocker inclusive, or through bit 63.
        let lower = (1u64 << 63) >> zeros;
        upper ^ upper.wrapping_sub(lower)
    } else {
        // Double the first upper bit, wrapping to zero at the edge.
        let next = (upper & upper.wrapping_neg()) << 1;
        let lower = 1u64 << (63 - zeros);
        next.wrapping_sub(lower)
    };
    interval & (up | down)
}

impl AttackBits {
    #[inline]
    pub(crate) fn planes(&self) -> &[u64; 4] {
        &self.planes
    }

    pub(crate) const fn empty() -> Self {
        Self { planes: [0; 4] }
    }

    /// Reconstruction uses OR from actual tags, independently of replacement.
    pub(crate) fn from_board(board: &[Piece; 64]) -> Self {
        let mut result = Self::empty();
        for (index, piece) in board.iter().enumerate() {
            if piece.is_empty() {
                continue;
            }
            let square = 1u64 << index;
            for bit in 0..4 {
                if piece.0 & (1 << bit) != 0 {
                    result.planes[bit] |= square;
                }
            }
        }
        result
    }

    /// Local supply can gather ordered lists; the Boolean kernel is identical.
    #[cfg(test)]
    pub(crate) fn from_position(position: &Position) -> Self {
        let mut result = Self::empty();
        for side in [Color::White, Color::Black] {
            for kind in PieceKind::ALL {
                let mut squares = 0;
                for square in position.piece_squares(side, kind) {
                    squares |= 1u64 << square.0;
                }
                let piece = Piece::new(side, kind);
                for bit in 0..4 {
                    if piece.0 & (1 << bit) != 0 {
                        result.planes[bit] |= squares;
                    }
                }
            }
        }
        result
    }

    #[inline]
    pub(crate) fn replace(&mut self, square: Square, old: Piece, next: Piece) {
        // Each low-nibble change has a fixed all-ones mask per plane.
        // Intersecting with the changing square toggles precisely its bits.
        static DELTAS: [[u64; 4]; 16] = {
            let mut out = [[0; 4]; 16];
            let mut i = 0;
            while i < 16 {
                let mut bit = 0;
                while bit < 4 {
                    if i & (1 << bit) != 0 {
                        out[i][bit] = u64::MAX;
                    }
                    bit += 1;
                }
                i += 1;
            }
            out
        };
        let delta = &DELTAS[((old.0 ^ next.0) & 15) as usize];
        let mask = 1u64 << square.0;
        #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
        {
            use core::arch::wasm32::*;
            // SAFETY: the [u64; 4] arrays each hold 32 initialized
            // bytes. These two nonoverlapping unaligned vector accesses
            // cover exactly the two halves of each array.
            unsafe {
                for offset in [0usize, 2] {
                    let ptr = self.planes.as_mut_ptr().add(offset).cast::<v128>();
                    let change = v128_load(delta.as_ptr().add(offset).cast());
                    let change = v128_and(change, u64x2_splat(mask));
                    v128_store(ptr, v128_xor(v128_load(ptr), change));
                }
            }
        }
        #[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
        {
            for (plane, &bits) in self.planes.iter_mut().zip(delta) {
                *plane ^= mask & bits;
            }
        }
    }

    /// Decode each tag and compare with the mailbox; do not call the updater.
    pub(crate) fn matches_board(&self, board: &[Piece; 64]) -> bool {
        board.iter().enumerate().all(|(square, piece)| {
            let mut tag = 0u8;
            for bit in 0..4 {
                tag |= (((self.planes[bit] >> square) & 1) as u8) << bit;
            }
            tag == piece.0
        })
    }

    /// Placement must have coherent canonical tag planes. This does not rely
    /// on either king being safe or on an unchecked flag as a coherence proof.
    #[inline]
    pub(crate) fn absolute_pins(&self, king: Square, side: Color) -> u64 {
        let [a, b, c, black] = self.planes;
        let occupied = a | b | c;
        let enemy = occupied & if side == Color::White { black } else { !black };
        let own = occupied ^ enemy;
        let diagonal = a & (b ^ c) & enemy; // Bishop3 or Queen5.
        let orthogonal = c & !b & enemy; // Rook4 or Queen5.
        let mut aligned = (diagonal & visibility::diagonal_lines(king))
            | (orthogonal & visibility::straight_lines(king));
        let mut pinned = 0;
        // A slider pins exactly when its open interval to the king
        // contains just one occupied square, belonging to our side.
        while aligned != 0 {
            let source = Square(aligned.trailing_zeros() as u8);
            aligned &= aligned - 1;
            let blockers = occupied & between(king, source);
            if blockers.is_power_of_two() {
                pinned |= blockers & own;
            }
        }
        pinned
    }

    /// Return an unordered set of *all* physical attacker identities.
    /// The semantic mailbox order is needed only to resolve the first
    /// two checkers when the moved piece is one of three or more.
    #[inline]
    pub(crate) fn attackers(&self, square: Square, by: Color) -> u64 {
        let [a, b, c, black] = self.planes;
        let side = if by == Color::Black { black } else { !black };
        let idx = square.0 as usize;
        let local = ((a & !b & !c & MASKS.pawn_sources[by.index()][idx])
            | (!a & b & !c & MASKS.knight[idx])
            | (!a & b & c & MASKS.king[idx]))
            & side;
        let d = a & (b ^ c) & side;
        let o = c & !b & side;
        let occ = a | b | c;
        let mut hits = local;
        if d & visibility::diagonal_lines(square) != 0 {
            hits |= d & visibility::diagonal(square, occ);
        }
        if o & visibility::straight_lines(square) != 0 {
            hits |= o & visibility::straight(square, occ);
        }
        hits
    }

    #[inline]
    pub(crate) fn attacked(&self, square: Square, by: Color) -> bool {
        self.attackers(square, by) != 0
    }

    /// All unattacked neighbors of a moving king. The caller still excludes
    /// friendly occupants and king captures. Removing the origin exposes
    /// x-rays. A capture target participates as the inclusive end of a ray,
    /// and no piece attacks its own square, so all targets share one view.
    #[inline]
    pub(crate) fn unattacked_king_steps(self, from: Square, side: Color) -> u64 {
        self.king_steps::<false>(from, side)
    }

    /// A validated placement or its tactical projection. The moving
    /// king cannot be an enemy attacker. Vacate only the occupancy bit,
    /// and combine the geometric test with destination eligibility.
    #[inline]
    pub(crate) fn legal_king_steps(&self, from: Square, side: Color) -> u64 {
        self.king_steps::<true>(from, side)
    }

    #[inline]
    fn king_steps<const OWNED: bool>(mut self, from: Square, side: Color) -> u64 {
        if !OWNED {
            self.replace(from, Piece::new(side, PieceKind::King), Piece::EMPTY);
        }
        let zone = &KING_ZONES[from.0 as usize];
        let [a, b, c, black] = self.planes;
        let enemy = if side == Color::White { black } else { !black };
        let mut occupied = a | b | c;
        let mut targets = MASKS.king[from.0 as usize];
        if OWNED {
            targets &= !((occupied & !enemy) | (b & c));
            if targets == 0 {
                return 0;
            }
            occupied &= !(1u64 << from.0);
        }

        const FILE_A: u64 = 0x0101_0101_0101_0101;
        const FILE_H: u64 = FILE_A << 7;
        let pawns = a & !b & !c & enemy;
        let adjacent = ((pawns & !FILE_A) >> 1) | ((pawns & !FILE_H) << 1);
        let mut attacked = if side == Color::White {
            adjacent >> 8
        } else {
            adjacent << 8
        };

        let mut knights = !a & b & !c & enemy & zone.knights;
        while knights != 0 {
            attacked |= MASKS.knight[knights.trailing_zeros() as usize];
            knights &= knights - 1;
        }
        if OWNED {
            // Exactly one opposing king survives all tactical projections.
            let king = b & c & enemy;
            debug_assert_eq!(king.count_ones(), 1);
            attacked |= MASKS.king[(king.trailing_zeros() & 63) as usize];
            if targets & !attacked == 0 {
                return 0;
            }
        } else {
            let mut kings = !a & b & c & enemy & zone.kings;
            while kings != 0 {
                attacked |= MASKS.king[kings.trailing_zeros() as usize];
                kings &= kings - 1;
            }
        }
        let mut diagonal = a & (b ^ c) & enemy & zone.diagonal;
        while diagonal != 0 {
            let source = Square(diagonal.trailing_zeros() as u8);
            attacked |= visibility::diagonal(source, occupied);
            diagonal &= diagonal - 1;
        }
        let mut orthogonal = c & !b & enemy & zone.orthogonal;
        while orthogonal != 0 {
            let source = Square(orthogonal.trailing_zeros() as u8);
            attacked |= visibility::straight(source, occupied);
            orthogonal &= orthogonal - 1;
        }
        targets & !attacked
    }

    /// Capped geometric identities in the mailbox checker's exact order.
    /// This reads the existing placement planes; it does not rebuild a view.
    #[inline]
    pub(crate) fn ordered_attackers<const LIMIT: usize>(
        &self,
        square: Square,
        by: Color,
    ) -> ([Square; 2], usize) {
        debug_assert!((1..=2).contains(&LIMIT));
        let [a, b, c, black] = self.planes;
        let color = if by == Color::Black { black } else { !black };
        let index = square.0 as usize;
        let pawns = a & !b & !c & color;
        let knights = !a & b & !c & color;
        let adjacent_kings = !a & b & c & color & MASKS.king[index];
        let diagonal = a & (b ^ c) & color;
        let orthogonal = c & !b & color;
        let occupied = a | b | c;
        let mut result = ([Square(0); 2], 0usize);
        let mut emit = |source| {
            result.0[result.1] = source;
            result.1 += 1;
            result.1 == LIMIT
        };

        // The two pawn sources share a rank. Numeric order is exactly the
        // mailbox's source-file offsets [-1,+1] for either attacking color.
        let mut pawn_hits = pawns & MASKS.pawn_sources[by.index()][index];
        while pawn_hits != 0 {
            let source = Square(pawn_hits.trailing_zeros() as u8);
            if emit(source) {
                return result;
            }
            pawn_hits &= pawn_hits - 1;
        }
        let knight_hits = knights & MASKS.knight[index];
        if knight_hits != 0 {
            let leaps = &KNIGHT_SOURCES[index];
            for &source in &leaps.squares[..leaps.len as usize] {
                if knight_hits & (1u64 << source) != 0 && emit(Square(source)) {
                    return result;
                }
            }
        }
        // An adjacent king participates at its ray's original position, after
        // pawns/knights, rather than ahead of earlier-direction sliders.
        for direction in 0..8 {
            let matching = adjacent_kings | if direction < 4 { diagonal } else { orthogonal };
            let ray = MASKS.rays[index][direction];
            if matching & ray == 0 {
                continue;
            }
            let blockers = occupied & ray;
            debug_assert_ne!(blockers, 0);
            let first = if MASKS.increasing[direction] {
                blockers & blockers.wrapping_neg()
            } else {
                1u64 << (63 - blockers.leading_zeros())
            };
            if matching & first != 0 && emit(Square(first.trailing_zeros() as u8)) {
                return result;
            }
        }
        result
    }

    #[inline]
    pub(crate) fn projected(mut self, position: &Position, movement: Move) -> Self {
        let from = movement.from();
        let to = movement.to();
        let mover = position.board[from.0 as usize];
        self.replace(from, mover, Piece::EMPTY);
        let next = match movement.kind() {
            MoveKind::Promotion(kind) => Piece::new(position.side, kind),
            _ => mover,
        };
        self.replace(to, position.board[to.0 as usize], next);
        match movement.kind() {
            MoveKind::EnPassant => {
                let victim = Square(if position.side == Color::White {
                    to.0 - 8
                } else {
                    to.0 + 8
                });
                self.replace(victim, position.board[victim.0 as usize], Piece::EMPTY);
            }
            MoveKind::Castle => {
                let base = from.rank() * 8;
                let (rook_from, rook_to) = if to.file() == 2 {
                    (base, base + 3)
                } else {
                    (base + 7, base + 5)
                };
                let rook = position.board[rook_from as usize];
                self.replace(Square(rook_from), rook, Piece::EMPTY);
                self.replace(Square(rook_to), position.board[rook_to as usize], rook);
            }
            _ => {}
        }
        self
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::movegen::{self, MoveList};

    #[test]
    fn every_physical_attacker_matches_directional_intervals() {
        // Include noncanonical raw tag combinations, missing kings and
        // pre-existing checks. Check identities and multiplicity together.
        let mut state = 0x9ff1_b753_21a0_00a7u64;
        let mut draw = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state
        };
        for _ in 0..256 {
            let view = AttackBits { planes: [draw(), draw(), draw(), draw()] };
            let [a, b, c, black] = view.planes;
            let occ = a | b | c;
            for sq in 0..64 {
                let source = Square(sq as u8);
                let r = MASKS.rays[sq];
                let diag = line(occ, r[0], r[1]) | line(occ, r[2], r[3]);
                let cross = line(occ, r[4], r[5]) | line(occ, r[6], r[7]);
                assert_eq!(visibility::diagonal_lines(source), r[0] | r[1] | r[2] | r[3]);
                assert_eq!(visibility::straight_lines(source), r[4] | r[5] | r[6] | r[7]);
                for by in [Color::White, Color::Black] {
                    let color = if by == Color::White { !black } else { black };
                    let expected = (a & !b & !c & MASKS.pawn_sources[by.index()][sq])
                        | (!a & b & !c & MASKS.knight[sq])
                        | (!a & b & c & MASKS.king[sq])
                        | (a & (b ^ c) & diag)
                        | (c & !b & cross);
                    assert_eq!(view.attackers(source, by), expected & color);
                }
            }
        }
    }

    #[test]
    fn king_steps_match_mailbox_for_every_enemy_source_and_captured_target() {
        for side in [Color::White, Color::Black] {
            for from in (0..64).map(Square) {
                let targets = &crate::geometry::KING_TARGETS[from.0 as usize];
                for enemy in (0..64).map(Square).filter(|&q| q != from) {
                    for kind in PieceKind::ALL {
                        let mut board = [Piece::EMPTY; 64];
                        board[from.0 as usize] = Piece::new(side, PieceKind::King);
                        board[enemy.0 as usize] = Piece::new(side.opponent(), kind);
                        let steps = AttackBits::from_board(&board).unattacked_king_steps(from, side);
                        board[from.0 as usize] = Piece::EMPTY;
                        let mut expected = 0;
                        for &to in &targets.squares[..targets.len as usize] {
                            let old = board[to as usize];
                            board[to as usize] = Piece::new(side, PieceKind::King);
                            if !movegen::attacked(&board, Square(to), side.opponent()) {
                                expected |= 1u64 << to;
                            }
                            board[to as usize] = old;
                        }
                        assert_eq!(steps, expected, "{side:?} {from} {kind:?} {enemy}");
                    }
                }
            }
        }
    }

    #[test]
    fn eligible_king_steps_match_origin_removal_for_mixed_occupancy() {
        let mut rng = 0x61fb_e0aa_7b2f_b2adu64;
        for side in [Color::White, Color::Black] {
            for from in (0..64).map(Square) {
                for other in (0..64).filter(|&sq| sq != from.0) {
                    let mut board = [Piece::EMPTY; 64];
                    for piece in &mut board {
                        rng ^= rng << 13;
                        rng ^= rng >> 7;
                        rng ^= rng << 17;
                        if rng & 3 != 0 {
                            continue;
                        }
                        let color = if rng & 4 == 0 { side } else { side.opponent() };
                        *piece = Piece::new(color, PieceKind::ALL[((rng >> 3) % 5) as usize]);
                    }
                    board[from.0 as usize] = Piece::new(side, PieceKind::King);
                    board[other as usize] = Piece::new(side.opponent(), PieceKind::King);
                    let bits = AttackBits::from_board(&board);
                    let geometric = bits.unattacked_king_steps(from, side);
                    let mut allowed = 0;
                    for (i, &piece) in board.iter().enumerate() {
                        if piece.is_empty() || (piece.color() != side && piece.kind() != PieceKind::King) {
                            allowed |= 1u64 << i;
                        }
                    }
                    assert_eq!(bits.legal_king_steps(from, side), geometric & allowed);
                }
            }
        }
    }

    #[test]
    fn every_tag_replacement_matches_independent_mailbox_decode() {
        let pieces: Vec<_> = std::iter::once(Piece::EMPTY)
            .chain([Color::White, Color::Black].into_iter().flat_map(|side| {
                PieceKind::ALL
                    .into_iter()
                    .map(move |kind| Piece::new(side, kind))
            }))
            .collect();
        for square in 0..64 {
            for old in &pieces {
                let mut board = [Piece::EMPTY; 64];
                board[square] = *old;
                let before = AttackBits::from_board(&board);
                for next in &pieces {
                    let mut changed = before;
                    changed.replace(Square(square as u8), *old, *next);
                    board[square] = *next;
                    assert!(changed.matches_board(&board));
                    assert!(before.matches_board(&{
                        let mut b = board;
                        b[square] = *old;
                        b
                    }));
                }
            }
        }
    }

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
    pub(super) fn constructed(state: &mut u64) -> Position {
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
    fn boolean_queries_and_projections_match_mailbox_on_broad_setups() {
        let mut state = 0x9e3779b97f4a7c15;
        for iteration in 0..10000 {
            let position = constructed(&mut state);
            let bits = position.attack_view();
            assert!(bits.matches_board(&position.board));
            assert_eq!(bits, AttackBits::from_position(&position));
            assert_eq!(bits, AttackBits::from_board(&position.board));
            for side in [Color::White, Color::Black] {
                for square in 0..64 {
                    assert_eq!(
                        bits.attacked(Square(square), side),
                        movegen::attacked(&position.board, Square(square), side)
                    );
                }
            }
            if iteration < 500 {
                let mut moves = MoveList::new();
                movegen::generate_legal(&position, &mut moves);
                for &movement in moves.as_slice() {
                    let projected = bits.projected(&position, movement);
                    let board = movegen::projected_board(&position, movement);
                    assert!(projected.matches_board(&board));
                    let child = position.played_unchecked(movement);
                    child.validate().unwrap();
                    assert_eq!(child.attack_view(), projected);
                    assert!(child.null_child().attack_view().matches_board(&board));
                }
            }
        }
    }

    #[test]
    fn special_and_joined_projections_keep_actual_tags() {
        for (fen, spelling, kind) in [
            (
                "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
                "e1c1",
                MoveKind::Castle,
            ),
            (
                "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
                "e8g8",
                MoveKind::Castle,
            ),
            (
                "1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1",
                "a7b8",
                MoveKind::Promotion(PieceKind::Knight),
            ),
            (
                "4k3/8/8/8/8/8/p7/4K3 b - - 0 1",
                "a2a1",
                MoveKind::Promotion(PieceKind::Queen),
            ),
            (
                "k7/8/8/4KPnr/8/8/8/8 w - g6 0 1",
                "f5g6",
                MoveKind::EnPassant,
            ),
            (
                "7k/8/8/8/8/8/3rP3/K7 w - d3 0 1",
                "e2d3",
                MoveKind::EnPassant,
            ),
            (
                "8/8/8/3kP3/8/8/8/K7 w - d6 0 1",
                "e5d6",
                MoveKind::EnPassant,
            ),
        ] {
            let position = Position::from_fen(fen).unwrap();
            let movement = Move::new(
                Square::parse(&spelling[..2]).unwrap(),
                Square::parse(&spelling[2..]).unwrap(),
                kind,
            );
            let projected = position.attack_view().projected(&position, movement);
            let board = movegen::projected_board(&position, movement);
            assert!(projected.matches_board(&board));
            for side in [Color::White, Color::Black] {
                for square in 0..64 {
                    assert_eq!(
                        projected.attacked(Square(square), side),
                        movegen::attacked(&board, Square(square), side)
                    );
                }
            }
            let child = if fen.starts_with("8/8/8/3kP3") {
                position.exceptional_en_passant(movement)
            } else {
                position.played_unchecked(movement)
            };
            assert!(child.attack_view().matches_board(&board));
            assert_eq!(child.attack_view(), projected);
        }
    }
    /// Compare before own-king legality: rejecting a pseudo-candidate first
    /// would miss the Q path's optimistic-update/unsafe-capture obligation.
    fn compare_pseudo_projection(position: &Position, movement: Move, exhaustive: bool) -> bool {
        let parent = position.attack_view();
        let projected = parent.projected(position, movement);
        let board = movegen::projected_board(position, movement);
        assert!(parent.matches_board(&position.board));
        assert!(projected.matches_board(&board));
        assert_eq!(position.attack_view(), parent);
        let enemy_king = position.piece_squares(position.side.opponent(), PieceKind::King)[0];
        let old = movegen::mailbox_ordered_attackers_for_test::<2>(&board, enemy_king, position.side);
        assert_eq!(projected.ordered_attackers::<2>(enemy_king, position.side), old,
            "Q identities {movement} in {}", position.placement());
        assert_eq!(movegen::check_routes_bits(&projected, enemy_king, position.side, movement.to()),
            movegen::check_routes(&board, enemy_king, position.side, movement.to()),
            "Q routes {movement} in {}", position.placement());
        let own_king = if position.board[movement.from().0 as usize].kind() == PieceKind::King {
            movement.to()
        } else { position.piece_squares(position.side, PieceKind::King)[0] };
        let unsafe_move = movegen::attacked(&board, own_king, position.side.opponent());
        assert_eq!(projected.attacked(own_king, position.side.opponent()), unsafe_move,
            "Q safety {movement} in {}", position.placement());
        if exhaustive {
            for side in [Color::White, Color::Black] {
                for square in 0..64 {
                    let target = Square(square);
                    assert_eq!(projected.ordered_attackers::<1>(target, side),
                        movegen::mailbox_ordered_attackers_for_test::<1>(&board, target, side));
                    assert_eq!(projected.ordered_attackers::<2>(target, side),
                        movegen::mailbox_ordered_attackers_for_test::<2>(&board, target, side));
                    assert_eq!(projected.attacked(target, side), movegen::attacked(&board, target, side));
                    assert_eq!(movegen::check_routes_bits(&projected, target, side, movement.to()),
                        movegen::check_routes(&board, target, side, movement.to()));
                }
            }
        }
        unsafe_move
    }

    #[test]
    fn every_pseudo_tactical_projection_matches_mailbox_before_legality_on_broad_setups() {
        let mut state = 0x63de_492b_18a7_f50d;
        let mut candidates = 0usize;
        let mut unsafe_candidates = 0usize;
        for iteration in 0..10000 {
            let position = constructed(&mut state);
            let mut moves = MoveList::new();
            crate::tactical::generate(&position, &mut moves);
            for &movement in moves.as_slice() {
                candidates += 1;
                unsafe_candidates += usize::from(compare_pseudo_projection(&position, movement, iteration < 500));
            }
        }
        assert!(candidates > 0);
        assert!(unsafe_candidates > 0, "broad pseudo coverage must not silently become legal-only");
    }

    #[test]
    fn fixed_pseudo_projection_keeps_unsafe_special_tags_and_exact_capped_routes() {
        for (fen, spelling, unsafe_move) in [
            ("k3r3/8/8/8/8/8/4R2p/4K3 w - - 0 1", "e2h2", true),
            // c7/f2 block bishop rays to their own kings before promotion.
            ("1b5k/2P5/8/8/8/8/7K/8 w - - 0 1", "c7c8q", true),
            ("1b5k/2P5/8/8/8/8/7K/8 w - - 0 1", "c7b8q", false),
            ("8/k7/8/8/8/8/5p2/K5B1 b - - 0 1", "f2f1q", true),
            ("8/k7/8/8/8/8/5p2/K5B1 b - - 0 1", "f2g1q", false),
            // Joined EP removes an actual non-pawn blocker, for both colors.
            ("k7/8/8/4KPnr/8/8/8/8 w - g6 0 1", "f5g6", true),
            ("8/8/8/8/RNpk4/8/8/7K b - b3 0 1", "c4b3", true),
            ("7k/8/8/8/8/8/3rP3/K7 w - d3 0 1", "e2d3", false),
            ("7k/3pR3/8/8/8/8/8/K7 b - e6 0 1", "d7e6", false),
        ] {
            let position = Position::from_fen(fen).unwrap();
            let mut moves = MoveList::new();crate::tactical::generate(&position, &mut moves);
            let movement = *moves.as_slice().iter().find(|m| m.to_string() == spelling)
                .unwrap_or_else(|| panic!("missing pseudo-candidate {spelling} in {fen}"));
            assert_eq!(compare_pseudo_projection(&position, movement, true), unsafe_move, "{fen}/{spelling}");
        }
        for (fen, spelling, expected, flags, unsafe_move) in [
            // The moved rook is a third route: first pawn, then knight stop
            // discovery. All-attackers membership would wrongly return true.
            ("4k3/3P4/5N2/8/8/8/R7/K7 w - - 0 1", "a2e2", ["d7", "f6"], (true, false), false),
            // KNIGHT_SOURCES, not numeric square order, emits f6 before d2.
            ("8/8/5N2/8/4k3/8/8/K4N2 w - - 0 1", "f1d2", ["f6", "d2"], (true, true), false),
            // An unsafe king capture still participates at its ray's position,
            // after the earlier diagonal bishop, rather than before sliders.
            ("8/8/6B1/8/4k3/2Kp4/8/8 w - - 0 1", "c3d3", ["g6", "d3"], (true, true), true),
        ] {
            let position = Position::from_fen(fen).unwrap();
            let mut moves = MoveList::new();crate::tactical::generate(&position, &mut moves);
            let movement = *moves.as_slice().iter().find(|m| m.to_string() == spelling)
                .unwrap_or_else(|| panic!("missing capped-route pseudo-candidate {spelling} in {fen}"));
            assert_eq!(compare_pseudo_projection(&position, movement, true), unsafe_move);
            let projected = position.attack_view().projected(&position, movement);
            let king = position.piece_squares(position.side.opponent(), PieceKind::King)[0];
            let old_board = movegen::projected_board(&position, movement);
            let old = movegen::mailbox_ordered_attackers_for_test::<2>(&old_board, king, position.side);
            assert_eq!(old.1, 2);
            assert_eq!(old.0, expected.map(|name| Square::parse(name).unwrap()));
            assert_eq!(projected.ordered_attackers::<2>(king, position.side), old);
            assert_eq!(movegen::check_routes_bits(&projected, king, position.side, movement.to()), flags);
        }
    }

    // Independent coordinate/mailbox form of the old pin scan; no MASKS,
    // AttackBits queries, existing ray lists or checked-state admission.
    fn pin_mailbox_oracle(board: &[Piece; 64], king: Square, side: Color) -> u64 {
        let mut pins = 0;
        for (df, dr) in [(1i16,1i16),(-1,-1),(-1,1),(1,-1),(0,1),(0,-1),(1,0),(-1,0)] {
            let mut file = i16::from(king.0 % 8) + df;
            let mut rank = i16::from(king.0 / 8) + dr;
            let mut candidate = None;
            while (0..8).contains(&file) && (0..8).contains(&rank) {
                let square = rank as usize * 8 + file as usize;
                let piece = board[square];
                if !piece.is_empty() {
                    if candidate.is_none() && piece.color() == side {
                        candidate = Some(square);
                    } else {
                        if let Some(blocker) = candidate {
                            let slider = if df != 0 && dr != 0 { PieceKind::Bishop } else { PieceKind::Rook };
                            if piece == Piece::new(side.opponent(), slider)
                                || piece == Piece::new(side.opponent(), PieceKind::Queen) {
                                pins |= 1u64 << blocker;
                            }
                        }
                        break;
                    }
                }
                file += df;
                rank += dr;
            }
        }
        pins
    }

    #[test]
    fn interior_masks_cover_exactly_the_strict_aligned_interval() {
        for a in (0..64).map(Square) {
            for b in (0..64).map(Square) {
                let mut expected = 0;
                for (df, dr) in DIRECTIONS {
                    let mut trail = 0;
                    let mut cursor = a;
                    while let Some(next) = cursor.offset(df, dr) {
                        if next == b {
                            expected = trail;
                            break;
                        }
                        trail |= 1u64 << next.0;
                        cursor = next;
                    }
                }
                assert_eq!(between(a, b), expected);
            }
        }
    }

    #[test]
    fn experiment57_pin_summary_all_king_squares_colors_rays_and_blockers() {
        for king_index in 0u8..64 {
            let king = Square(king_index);
            for side in [Color::White, Color::Black] {
                for (df, dr) in [(1i16,1i16),(-1,-1),(-1,1),(1,-1),(0,1),(0,-1),(1,0),(-1,0)] {
                    let mut ray = Vec::new();
                    let mut file = i16::from(king_index % 8) + df;
                    let mut rank = i16::from(king_index / 8) + dr;
                    while (0..8).contains(&file) && (0..8).contains(&rank) {
                        ray.push(rank as usize * 8 + file as usize);
                        file += df; rank += dr;
                    }
                    for first in 0..ray.len() {
                        for second in first + 1..ray.len() {
                            for own_kind in [PieceKind::Pawn,PieceKind::Knight,PieceKind::Bishop,PieceKind::Rook,PieceKind::Queen] {
                                for enemy_kind in PieceKind::ALL {
                                    let mut board = [Piece::EMPTY;64];
                                    board[king_index as usize] = Piece::new(side,PieceKind::King);
                                    board[ray[first]] = Piece::new(side,own_kind);
                                    board[ray[second]] = Piece::new(side.opponent(),enemy_kind);
                                    let expected = pin_mailbox_oracle(&board,king,side);
                                    let matching = enemy_kind == PieceKind::Queen
                                        || enemy_kind == if df != 0 && dr != 0 { PieceKind::Bishop } else { PieceKind::Rook };
                                    assert_eq!(expected,if matching {1u64 << ray[first]} else {0});
                                    assert_eq!(AttackBits::from_board(&board).absolute_pins(king,side),expected);
                                }
                            }
                            for enemy_first in [true,false] {
                                let mut board = [Piece::EMPTY;64];
                                board[king_index as usize] = Piece::new(side,PieceKind::King);
                                board[ray[first]] = Piece::new(if enemy_first {side.opponent()} else {side},PieceKind::Pawn);
                                board[ray[second]] = Piece::new(side,PieceKind::Queen);
                                assert_eq!(AttackBits::from_board(&board).absolute_pins(king,side),
                                    pin_mailbox_oracle(&board,king,side));
                                assert_eq!(pin_mailbox_oracle(&board,king,side),0);
                            }
                        }
                    }
                    if ray.len() >= 3 {
                        let mut board = [Piece::EMPTY;64];
                        board[king_index as usize] = Piece::new(side,PieceKind::King);
                        board[ray[0]] = Piece::new(side,PieceKind::Knight);
                        board[ray[1]] = Piece::new(side.opponent(),PieceKind::Knight);
                        board[*ray.last().unwrap()] = Piece::new(side.opponent(),PieceKind::Queen);
                        assert_eq!(AttackBits::from_board(&board).absolute_pins(king,side),0);
                        assert_eq!(pin_mailbox_oracle(&board,king,side),0);
                    }
                }
            }
        }
    }

    #[test]
    fn experiment57_joined_pin_summary_captures_and_unsafe_nonmoving_king() {
        let square = |text| Square::parse(text).unwrap();
        for (fen, white_pins) in [
            ("k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1",1u64 << square("e2").0),
            ("7k/8/8/8/3K4/2N5/8/b7 w - - 0 1",1u64 << square("c3").0),
            ("k3b3/8/8/8/8/8/4R3/4K3 w - - 0 1",0),
            ("k3r3/8/8/8/8/4N3/4R3/4K3 w - - 0 1",0),
            ("k3r3/8/8/8/8/8/4p3/4K3 w - - 0 1",0),
            ("k3r3/8/8/8/8/8/8/4K3 w - - 0 1",0),
            ("8/8/8/8/8/4k3/4R3/4K3 w - - 0 1",0),
            ("k7/1b6/8/3N4/4KR1r/8/8/8 w - - 0 1",
                (1u64 << square("d5").0)|(1u64 << square("f4").0)),
        ] {
            let position = Position::from_fen(fen).unwrap();
            for side in [Color::White,Color::Black] {
                let king = position.piece_squares(side,PieceKind::King)[0];
                let expected = pin_mailbox_oracle(&position.board,king,side);
                assert_eq!(position.attack_view().absolute_pins(king,side),expected);
                if side == Color::White {assert_eq!(expected,white_pins);}
            }
        }
        let unsafe_other = Position::from_fen("8/8/8/8/8/4k3/4R3/4K3 w - - 0 1").unwrap();
        assert!(movegen::in_check(&unsafe_other,Color::Black));
        assert!(!movegen::in_check(&unsafe_other,Color::White));
        for (fen,from,to) in [
            ("k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1","e2","e8"),
            ("k3r3/8/8/1B6/8/8/4R3/4K3 w - - 0 1","b5","e8"),
        ] {
            let parent = Position::from_fen(fen).unwrap();
            let movement = Move::new(square(from),square(to),MoveKind::Ordinary);
            let mut legal = MoveList::new(); movegen::generate_legal(&parent,&mut legal);
            assert!(legal.as_slice().contains(&movement));
            let child = parent.played_unchecked(movement);
            let projected = parent.attack_view().projected(&parent,movement);
            assert!(projected.matches_board(&child.board));
            assert_eq!(parent.attack_view().absolute_pins(square("e1"),Color::White),
                1u64 << square("e2").0);
            assert_eq!(child.attack_view().absolute_pins(square("e1"),Color::White),0);
            for side in [Color::White,Color::Black] {
                let king = child.piece_squares(side,PieceKind::King)[0];
                assert_eq!(projected.absolute_pins(king,side),
                    pin_mailbox_oracle(&child.board,king,side));
                assert_eq!(child.null_child().attack_view().absolute_pins(king,side),
                    projected.absolute_pins(king,side));
            }
        }
    }

}
