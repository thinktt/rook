//! Keep only two dynamic masks from tactical generation. Static reverse
//! piece geometry is shared by all candidates and recursive frames.
use super::masks;
use crate::position::Position;
use crate::types::{Color, Move, MoveKind, Square};

// Empty-board attacks into each square by the 16 low-nibble tags.
static DIRECT: [[u64; 16]; 64] = {
    let geometry = masks();
    let mut table = [[0u64; 16]; 64];
    let mut king = 0;
    while king < 64 {
        let rays = geometry.rays[king];
        let bishop = rays[0] | rays[1] | rays[2] | rays[3];
        let rook = rays[4] | rays[5] | rays[6] | rays[7];
        let mut side = 0;
        while side < 2 {
            let base = 8 * side;
            table[king][base + 1] = geometry.pawn_sources[side][king];
            table[king][base + 2] = geometry.knight[king];
            table[king][base + 3] = bishop;
            table[king][base + 4] = rook;
            table[king][base + 5] = bishop | rook;
            table[king][base + 6] = geometry.king[king];
            side += 1;
        }
        king += 1;
    }
    table
};

pub(crate) struct QChecks {
    project_from: u64,
    visible: u64,
}

impl QChecks {
    pub(crate) const PROJECT: Self = Self { project_from: !0, visible: 0 };

    /// Diagonal and straight include the first blocker on every ray.
    #[inline]
    pub(crate) fn from_reach(p: &Position, king: usize, diagonal: u64, straight: u64) -> Self {
        let row = &DIRECT[king];
        let [a, b, c, black] = *p.attack_planes();
        let own = if p.side == Color::Black { black } else { !black };
        let pawn = row[8 * p.side.index() + 1];
        let knights = row[2];
        let leapers = (pawn & a & !(b | c)) | (knights & b & !(a | c)) | (row[6] & b & c);
        let bishops = a & (b ^ c) & own;
        let rooks = c & !b & own;
        if (leapers & own) | (diagonal & bishops) | (straight & rooks) != 0 {
            // A prior attacker could survive in a joined position.
            return Self::PROJECT;
        }
        let mut project_from = 0;
        if row[3] & bishops != 0 {
            project_from |= diagonal;
        }
        if row[4] & rooks != 0 {
            project_from |= straight;
        }
        // Knights lie on neither kind of line. Kings and pawns can
        // check only from immediate neighbors, all included by reach.
        Self { project_from, visible: diagonal | straight | knights }
    }

    /// Away from possible discoveries and pre-existing checks, only
    /// the mover can attack. A slider extending its own ray by vacating
    /// its origin would already have attacked the king on that ray.
    #[inline]
    pub(crate) fn tactical(&self, p: &Position, movement: Move, king: Square) -> Option<bool> {
        if self.project_from & (1u64 << movement.from().0) != 0 {
            return None;
        }
        debug_assert_eq!(movement.kind(), MoveKind::Ordinary);
        let tag = p.board[movement.from().0 as usize].0 & 15;
        let direct = DIRECT[king.0 as usize][tag as usize];
        Some(self.visible & direct & (1u64 << movement.to().0) != 0)
    }
}

// Ray through a candidate origin, or 8 if no slider can be uncovered.
static DIRECTION: [[u8; 64]; 64] = {
    let geometry = masks();
    let mut table = [[8; 64]; 64];
    let mut king = 0;
    while king < 64 {
        let mut dir = 0;
        while dir < 8 {
            let mut ray = geometry.rays[king][dir];
            while ray != 0 {
                table[king][ray.trailing_zeros() as usize] = dir as u8;
                ray &= ray - 1;
            }
            dir += 1;
        }
        king += 1;
    }
    table
};

impl QChecks {
    /// Coherent noncheck parent, ordinary move only. A capture leaves
    /// its destination occupied and a quiet move adds an obstruction.
    #[inline]
    pub(crate) fn unsafe_ordinary(p: &Position, king: Square, movement: Move) -> bool {
        debug_assert_eq!(movement.kind(), MoveKind::Ordinary);
        let from = movement.from();
        let to = movement.to();
        if from == king {
            // A newly uncovered slider behind the origin would already
            // have checked the king there. No victim attacks itself.
            return p.attack_view().attacked(to, p.side.opponent());
        }
        let dir = DIRECTION[king.0 as usize][from.0 as usize] as usize;
        if dir >= 8 {
            return false;
        }
        let ray = super::MASKS.rays[king.0 as usize][dir];
        let [a, b, c, black] = *p.attack_planes();
        let enemy = if p.side == Color::White { black } else { !black };
        let sliders = if dir < 4 { a & (b ^ c) } else { c & !b };
        let target = 1u64 << to.0;
        let threats = ray & sliders & enemy & !target;
        if threats == 0 {
            return false;
        }
        // Only the vacated ray can now expose the stationary king.
        // At least one surviving enemy slider guarantees a blocker.
        let blockers = ray & (((a | b | c) ^ (1u64 << from.0)) | target);
        let first = if dir & 1 == 0 {
            blockers & blockers.wrapping_neg()
        } else {
            1u64 << (63 - blockers.leading_zeros())
        };
        first & threats != 0
    }
}
