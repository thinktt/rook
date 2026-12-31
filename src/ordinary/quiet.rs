//! Private ordering for generated moves on a coherent board. Use the same
//! priority function in the full inventory, depth-one subset and filter.
use super::*;
use crate::evaluation::RootContext;
use crate::types::{Piece, PieceKind};

#[inline]
fn promotion(tag: u16) -> u32 {
    // Generated tags 1..4 are knight through queen, 0 is ordinary.
    if tag <= 4 { u32::from(tag) << 8 } else { 0 }
}

#[inline]
fn supported_contact(own: u8, enemy: u8) -> bool {
    // With the queen digit and residual support, removing two leaves
    // at least one defender. Only the weak tier is dearer than a queen,
    // and a weak-only enemy byte has multiplicity one.
    own & 2 != 0 && own > 2 && enemy <= 1
}

// The opposing tier and count capped at four completely specify the
// opposing side of a relation. Empty and weak have one class each,
// queen has two, then rook, minor and pawn have four each.
static CLASS: [u8; 256] = {
    let mut out = [0; 256];
    let mut i = 0;
    while i < 256 {
        let count = crate::influence::profile_sum(i as u8);
        let capped = if count < 4 { count } else { 4 };
        out[i] = match i {
            0..=3 => i as u8,
            4..=15 => 3 + capped,
            16..=63 => 7 + capped,
            _ => 11 + capped,
        };
        i += 1;
    }
    out
};

// One bit per attacking kind. Subtract from the normalized byte before
// consulting the relation, including saturating underflow and borrows.
static LOSSES: [[u8; 16]; 256] = {
    let samples = [0, 1, 2, 3, 4, 8, 12, 13, 16, 32, 48, 49, 64, 128, 192, 193];
    let mut out = [[0; 16]; 256];
    let mut own = 0;
    while own < 256 {
        let mut class = 0;
        while class < 16 {
            let mut k = 0;
            while k < 5 {
                let remove = [64, 16, 16, 4, 2][k];
                let tier = [0, 1, 1, 2, 3][k];
                let support = (own as u8).saturating_sub(remove);
                let index = (support as usize) << 8 | samples[class];
                if crate::relation_table::RELATIONS[tier][index] as u8 == 0 {
                    out[own][class] |= 1 << k;
                }
                k += 1;
            }
            class += 1;
        }
        own += 1;
    }
    out
};

#[inline]
fn magnitude(
    kind: PieceKind, attacker: i32, victim: i32, own: u8, enemy: u8, bonus: u32,
) -> u32 {
    if kind == PieceKind::King {
        return ((victim as u32) << 12).wrapping_sub(160);
    }
    let k = kind.index();
    let lost = LOSSES[own as usize][CLASS[enemy as usize] as usize] & (1 << k) != 0;
    let gain = if lost && victim <= 600 { victim - attacker } else { victim };
    // A gain below -50 implies the nonpositive gate. A gain of 50
    // or more can only meet that same gate via a large victim.
    if gain < -50 {
        return 0;
    }
    let base = if gain >= 50 && victim >= 200 {
        (gain as u32) << 16
    } else {
        (victim as u32) << 12
    };
    let penalty = [99, 24, 25, 40, 72][k];
    base.wrapping_sub(penalty).wrapping_add(bonus)
}

pub(super) struct Ranking<'a> {
    root: &'a RootContext,
    own: &'a [u8; 64],
    enemy: &'a [u8; 64],
    history: &'a [[u32; 64]; 6],
    killers: u64,
    queen_targets: u64,
    hint: u16,
}

impl<'a> Ranking<'a> {
    pub(super) fn new(
        p: &Position,
        root: &'a RootContext,
        map: &'a Influence,
        ply: usize,
        learning: &'a policy::Learning,
        hint: Option<Move>,
    ) -> Self {
        let [a, b] = learning.killers[ply];
        let [c, d] = if ply >= 3 {
            learning.killers[ply - 2]
        } else {
            [Move::NONE; 2]
        };
        let king = p.plane_king(p.side.opponent());
        Self {
            root,
            own: &map.profiles[p.side.index()],
            enemy: &map.profiles[p.side.opponent().index()],
            history: &learning.history[p.side.index()],
            killers: a.0 as u64
                | ((b.0 as u64) << 16)
                | ((c.0 as u64) << 32)
                | ((d.0 as u64) << 48),
            queen_targets: crate::attacks::influence_king_targets(king),
            hint: hint.map_or(0, |m| m.0 & 4095),
        }
    }

    #[inline(always)]
    pub(super) fn score(&self, p: &Position, mv: Move) -> u32 {
        let tag = mv.0 >> 12;
        if self.hint == (mv.0 & 4095) {
            return 0xffff_0000 + promotion(tag);
        }
        let dest = mv.to().0 as usize;
        let mover = p.board[mv.from().0 as usize];
        let victim = p.board[dest];
        if !victim.is_empty()
            || (mover.0 & 7 == 5 && (self.queen_targets >> dest) & 1 != 0)
        {
            return self.contact(mv, mover, victim);
        }
        if (1..=5).contains(&tag) {
            return 0xe000_0000 + if tag == 5 { 2048 } else { promotion(tag) };
        }
        self.learned(mv, mover, victim)
    }

    // Only captures and queen contacts need profile data. Read supplied
    // bytes verbatim, including underflow or carry from profile formation.
    #[inline(never)]
    fn contact(&self, mv: Move, mover: Piece, victim: Piece) -> u32 {
        let dest = mv.to().0 as usize;
        let own = self.own[dest];
        let enemy = self.enemy[dest];
        let kind = mover.kind();
        let value = if victim.is_empty() {
            1
        } else {
            self.root.values[victim.color().index()][victim.kind().index()]
        };
        if kind == PieceKind::Queen && self.queen_targets & (1 << dest) != 0
            && supported_contact(own, enemy) && value != 0
        {
            return 0xf000_0000u32.wrapping_add((value as u32) << 16);
        }
        if !victim.is_empty() {
            let bonus = promotion(mv.0 >> 12);
            let adjustment = self.root.squares[victim.color().index()][victim.kind().index()][dest];
            let attacker = if kind == PieceKind::King {
                0
            } else {
                self.root.values[mover.color().index()][kind.index()]
            };
            let magnitude = magnitude(
                kind, attacker, value + i32::from(adjustment), own, enemy, bonus,
            );
            if magnitude != 0 {
                return 0xe000_0000u32.wrapping_add(magnitude);
            }
            if bonus != 0 {
                return 0xe000_0000 + bonus;
            }
        }
        self.learned(mv, mover, victim)
    }

    #[inline(always)]
    fn learned(&self, mv: Move, mover: Piece, victim: Piece) -> u32 {
        // Subtract one in each lane. Borrow from a lower matching lane
        // can mark a later lane but cannot change the first match.
        let lanes = 0x0001_0001_0001_0001;
        let diff = self.killers ^ ((mv.0 as u64) * lanes);
        let zero = diff.wrapping_sub(lanes) & !diff & 0x8000_8000_8000_8000;
        if zero != 0 {
            return 0xd0000005 - (zero.trailing_zeros() >> 4);
        }
        if !victim.is_empty() {
            return u32::from(victim.0 & 7) + 1;
        }
        // The validated source tag belongs to the moving side.
        self.history[usize::from(mover.0 & 7) - 1][mv.to().0 as usize]
    }
}

#[test]
fn quiet_uses_first_match_and_preserves_authority() {
    let mut p =
        Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap();
    let mut learning = policy::Learning::default();
    let mut list = crate::movegen::MoveList::new();
    let root = crate::evaluation::RootContext::neutral(&p);
    let mut state = 33445566u64;
    for i in 0..4096 {
        movegen::generate_legal(&p, &mut list);
        if list.len == 0 || i % 180 == 179 {
            p = Position::from_fen("r3k2r/pp5p/1q2P3/3pP3/8/8/PPP3P1/R3K2R w KQkq d6 0 1").unwrap();
            continue;
        }
        let ply = i % 63;
        let hint = if i % 3 == 0 {
            Some(list.moves[(i / 2) % list.len])
        } else {
            None
        };
        let mv = list.moves[i % list.len];
        let pair = [mv, Move(mv.0 ^ 1)];
        learning.killers[ply] = if i % 2 == 0 { pair } else { [Move::NONE, mv] };
        if ply >= 3 {
            learning.killers[ply - 2] = [mv, mv];
        }
        learning.history[p.side.index()][p.board[mv.from().0 as usize].kind().index()]
            [mv.to().0 as usize] = state as u32;
        let map = Influence::build(&p);
        let q = Ranking::new(&p, &root, &map, ply, &learning, hint);
        for &m in list.as_slice() {
            assert_eq!(
                q.score(&p, m),
                policy::priority(&p, &root, &map, &learning, ply, hint, m)
            );
        }
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        p = p.played_unchecked(list.moves[state as usize % list.len]);
    }
}

#[test]
fn queen_gate_matches_adjusted_relation_for_every_pair() {
    use crate::influence::{adjusted_relation, Contribution, Relation};
    for own in 0..=u8::MAX {
        for enemy in 0..=u8::MAX {
            let reference = own & 2 != 0 && own > 2
                && adjusted_relation(own, enemy, Contribution::Queen, PieceKind::Queen)
                    == Relation::Favorable;
            assert_eq!(supported_contact(own, enemy), reference, "{own} {enemy}");
        }
    }
}

#[test]
fn contact_special_hint_and_losing_capture_match_full_policy() {
    let mut seen = [false; 7];
    for fen in [
        "7k/6r1/6Q1/8/8/8/8/K7 w - - 0 1",
        "7k/8/8/8/8/1q6/1R6/K7 b - - 0 1",
        "7k/8/6Q1/8/8/8/8/K7 w - - 0 1",
        "1r5k/P7/8/8/8/8/8/K7 w - - 0 1",
        "r3k2r/8/8/3pP3/8/8/8/R3K2R w KQkq d6 0 1",
        "7k/8/8/8/8/8/1r6/K7 w - - 0 1",
    ] {
        let p = Position::from_fen(fen).unwrap();
        let mut list = MoveList::new();
        movegen::generate_legal(&p, &mut list);
        let mut root = RootContext::neutral(&p);
        let mut learned = policy::Learning::default();
        let side = p.side.index();
        for &mv in list.as_slice() {
            seen[(mv.0 >> 12) as usize] = true;
            let stale = Move(mv.0 ^ 0xf000);
            let kind = p.board[mv.from().0 as usize].kind();
            learned.history[side][kind.index()][mv.to().0 as usize] = u32::MAX;
            for (attacker, victim, adjustment) in [
                (0, 0, 0), (100, 0, -51), (100, 150, -100), (250, 200, 0),
                (300, 199, 0), (251, 200, 0), (9000, 600, 1),
                (1, 8192, 1), (0, 9000, i16::MIN), (151, 0, i16::MAX),
            ] {
                root.values[side].fill(attacker);
                root.values[side ^ 1].fill(victim);
                root.squares[side ^ 1].fill([adjustment; 64]);
                for (own, enemy) in [(0, 0), (2, 1), (3, 1), (3, 2), (66, 4), (255, 255)] {
                    let mut map = Influence { profiles: [[0; 64]; 2] };
                    map.profiles[side][mv.to().0 as usize] = own;
                    map.profiles[side ^ 1][mv.to().0 as usize] = enemy;
                    for (killer, hint) in [(stale, None), (mv, None), (mv, Some(stale))] {
                        learned.killers[4] = [stale, killer];
                        learned.killers[2] = [killer, killer];
                        let rank = Ranking::new(&p, &root, &map, 4, &learned, hint);
                        assert_eq!(
                            rank.score(&p, mv),
                            policy::priority(&p, &root, &map, &learned, 4, hint, mv),
                            "{fen} {mv} {attacker} {victim} {adjustment} {own} {enemy}",
                        );
                    }
                }
            }
        }
    }
    assert_eq!(seen, [true; 7]);
}

#[test]
fn loss_mask_preserves_borrow_and_capped_multiplicity() {
    use crate::influence::{adjusted_relation, Contribution, Relation};
    for own in 0..=u8::MAX {
        for enemy in 0..=u8::MAX {
            let flags = LOSSES[own as usize][CLASS[enemy as usize] as usize];
            for (kind, remove) in [
                (PieceKind::Pawn, Contribution::Pawn),
                (PieceKind::Knight, Contribution::Minor),
                (PieceKind::Bishop, Contribution::Minor),
                (PieceKind::Rook, Contribution::Rook),
                (PieceKind::Queen, Contribution::Queen),
            ] {
                let expected = adjusted_relation(own, enemy, remove, kind);
                assert_eq!(flags & (1 << kind.index()) != 0, expected == Relation::Unfavorable);
            }
        }
    }
}

#[test]
fn magnitude_matches_wrapping_penalties_and_strict_cutoffs() {
    for kind in PieceKind::ALL {
        for v in [-32768, -51, -50, -49, 0, 49, 50, 51, 199, 200, 201, 600, 601, 8193, 41767] {
            for a in [0, 49, 50, 51, 100, 150, 249, 250, 251, 9000] {
                for bonus in [0, 256, 512, 768, 1024] {
                    for (own, enemy) in [(0, 0), (1, 1), (0, 16), (255, 255)] {
                        assert_eq!(
                            magnitude(kind, a, v, own, enemy, bonus),
                            policy::capture_magnitude(kind, a, v, own, enemy, bonus)
                        );
                    }
                }
            }
        }
    }
}
