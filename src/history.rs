//! Produced pre-root boundaries and the reversible search tail.
//!
//! Equality deliberately uses primary fingerprint, side, rights and EP only.
//! Placement, secondary identity and chronology must not strengthen that rule.

use crate::position::Position;
use crate::types::{Color, Move};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Boundary {
    pub primary: u32,
    pub side: Color,
    pub rights: u8,
    pub ep: u8,
    pub halfmove: u8,
}

impl From<&Position> for Boundary {
    fn from(position: &Position) -> Self {
        Self {
            primary: position.primary,
            side: position.side,
            rights: position.rights,
            ep: position.ep,
            halfmove: position.halfmove,
        }
    }
}

// Pack only the private trail. Every byte remains intact, even for supplied
// rights and EP values outside normal play. No layout or alignment assumption.
#[derive(Clone, Copy)]
struct State {
    primary: u32,
    flags: u32,
}

impl State {
    #[inline]
    fn from_position(p: &Position) -> Self {
        Self {
            primary: p.primary,
            flags: u32::from_le_bytes([p.side as u8, p.rights, p.ep, p.halfmove]),
        }
    }

    #[inline]
    fn halfmove(self) -> u8 {
        (self.flags >> 24) as u8
    }

    #[inline]
    fn same_repetition_state(self, earlier: Self) -> bool {
        self.primary == earlier.primary && (self.flags ^ earlier.flags) & 0x00ff_ffff == 0
    }
}

pub struct SearchHistory {
    boundaries: Vec<State>,
    arrivals: Vec<Option<Move>>,
    root: usize,
}

impl SearchHistory {
    pub fn new(initial: &Position) -> Self {
        let mut boundaries = Vec::with_capacity(864);
        let mut arrivals = Vec::with_capacity(864);
        boundaries.push(State::from_position(initial));
        arrivals.push(None);
        Self {
            boundaries,
            arrivals,
            root: 0,
        }
    }

    /// Append already produced game states before `mark_root`, or recursive
    /// children afterward. Null search transitions use `None` as arrival.
    pub fn push(&mut self, position: &Position, arrival: Option<Move>) {
        self.boundaries.push(State::from_position(position));
        self.arrivals.push(arrival.filter(|m| *m != Move::NONE));
    }

    /// Freeze all available game history at its current root boundary.
    pub fn mark_root(&mut self) {
        self.root = self.boundaries.len() - 1;
    }

    pub fn reset_search(&mut self) {
        self.boundaries.truncate(self.root + 1);
        self.arrivals.truncate(self.root + 1);
    }

    pub fn pop(&mut self) {
        assert!(
            self.boundaries.len() > self.root + 1,
            "cannot remove pre-root history"
        );
        self.boundaries.pop();
        self.arrivals.pop();
    }

    pub fn search_ply(&self) -> usize {
        self.boundaries.len() - self.root - 1
    }
    pub fn pre_root_len(&self) -> usize {
        self.root
    }
    pub fn previous_move(&self) -> Option<Move> {
        *self.arrivals.last().unwrap()
    }

    pub fn search_path(&self) -> &[Option<Move>] {
        &self.arrivals[self.root + 1..]
    }

    /// Only this boundary distinguishes a checked position in the draw rule.
    /// The caller may have supplied a history independent of the current node.
    #[inline]
    pub(crate) fn draw_requires_check(&self) -> bool {
        self.boundaries.last().unwrap().halfmove() == 100
    }

    pub fn repetition_count(&self, in_check: bool) -> u32 {
        let current = *self.boundaries.last().unwrap();
        let h = current.halfmove() as usize;
        if h < 4 {
            return 0;
        }
        if h > 100 || (h == 100 && !in_check) {
            return 50;
        }
        let index = self.boundaries.len() - 1;
        let mut matches = 0;
        for distance in (4..=h.min(index)).step_by(2) {
            matches += u32::from(current.same_repetition_state(self.boundaries[index - distance]));
        }
        if matches == 0 {
            0
        } else {
            matches + 1
        }
    }

    /// Exact repetition_count(true) > 0 after a coherent quiet nonpawn
    /// ordinary move. The hypothetical child index is one past the tail.
    /// A checked child at exactly 100 still scans for a real repetition.
    pub(crate) fn quiet_check_repeats(&self, parent: &Position, movement: Move) -> bool {
        use crate::identity::piece_keys;
        use crate::position::{rights_mask, NO_SQUARE};

        let from = movement.from();
        let to = movement.to();
        let piece = parent.board[from.0 as usize];
        debug_assert_eq!(movement.kind(), crate::types::MoveKind::Ordinary);
        debug_assert!(parent.board[to.0 as usize].is_empty());
        debug_assert_ne!(piece.kind(), crate::types::PieceKind::Pawn);

        let halfmove = parent.halfmove.wrapping_add(1);
        if halfmove > 100 {
            return true;
        }
        let index = self.boundaries.len();
        let limit = index.min(halfmove as usize);
        if limit < 4 {
            return false;
        }
        let rights = parent.rights & !(rights_mask(from) | rights_mask(to));
        let child = State {
            primary: parent.primary ^ piece_keys(piece, from)[0] ^ piece_keys(piece, to)[0],
            flags: u32::from_le_bytes([parent.side.opponent() as u8, rights, NO_SQUARE, halfmove]),
        };
        (4..=limit).step_by(2).any(|distance| {
            child.same_repetition_state(self.boundaries[index - distance])
        })
    }

    pub fn short_reversal(&self) -> bool {
        let p = self.search_ply();
        let index = self.boundaries.len() - 1;
        let current = self.boundaries[index];
        if p < 3 || current.halfmove() < 3 {
            return false;
        }
        let (Some(m), Some(e)) = (self.arrivals[index], self.arrivals[index - 2]) else {
            return false;
        };
        let baseline = self.boundaries[index - 3];
        m.from() == e.to()
            && m.to() == e.from()
            && (current.flags ^ baseline.flags) & 0x00ff_ff00 == 0
    }
}

pub fn repetition_draw(count: u32, search_ply: usize, ana: i32) -> bool {
    count > 0 && (ana == 0 || search_ply >= 3 || count >= 3)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::movegen::{generate_legal, MoveList};
    use crate::types::{MoveKind, Square};
    const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

    fn mv(from: &str, to: &str) -> Move {
        Move::new(
            Square::parse(from).unwrap(),
            Square::parse(to).unwrap(),
            MoveKind::Ordinary,
        )
    }

    #[test]
    fn actual_cycles_cross_root_boundary_and_restore_only_search_tail() {
        let mut position = Position::from_fen(START).unwrap();
        let mut history = SearchHistory::new(&position);
        let cycle = [
            mv("g1", "f3"),
            mv("g8", "f6"),
            mv("f3", "g1"),
            mv("f6", "g8"),
        ];
        for (index, movement) in cycle.into_iter().cycle().take(8).enumerate() {
            let mut legal = MoveList::new();
            generate_legal(&position, &mut legal);
            assert!(legal.as_slice().contains(&movement));
            position = position.played_unchecked(movement);
            history.push(&position, Some(movement));
            if index == 1 {
                history.mark_root();
            }
            if index == 3 {
                assert_eq!(history.repetition_count(false), 2);
            }
        }
        assert_eq!(history.repetition_count(false), 3);
        assert_eq!(history.pre_root_len(), 2);
        history.reset_search();
        assert_eq!(history.search_ply(), 0);
        assert_eq!(history.previous_move(), Some(cycle[1]));
    }

    #[test]
    fn distance_two_and_secondary_geometry_do_not_change_equality() {
        let mut position = Position::from_fen(START).unwrap();
        let mut history = SearchHistory::new(&position);
        for _ in 0..2 {
            position.halfmove += 1;
            history.push(&position, None);
        }
        assert_eq!(history.repetition_count(false), 0);
        for _ in 0..2 {
            position.halfmove += 1;
            history.push(&position, None);
        }
        position.secondary ^= 123;
        assert_eq!(history.repetition_count(false), 2);
        history.pop();
        position.ep = 20;
        history.push(&position, None);
        assert_eq!(history.repetition_count(false), 0);
    }

    #[test]
    fn halfmove_hundred_check_exception_preserves_numeric_count() {
        for (h, check, expected) in [
            (3, false, 0),
            (100, false, 50),
            (100, true, 0),
            (101, true, 50),
            (255, false, 50),
        ] {
            let mut position = Position::from_fen(START).unwrap();
            position.halfmove = h;
            assert_eq!(
                SearchHistory::new(&position).repetition_count(check),
                expected
            );
        }
        assert!(!repetition_draw(2, 1, -1));
        assert!(!repetition_draw(2, 2, 1));
        assert!(repetition_draw(2, 3, 1));
        assert!(repetition_draw(3, 1, -1));
        assert!(repetition_draw(2, 1, 0));
    }

    #[test]
    fn quiet_check_prediction_matches_play_push_probe_and_pop() {
        for (fen, movement) in [
            ("k7/8/8/3pP3/8/8/8/4K2R w K d6 0 1", mv("h1", "h8")),
            ("4k2r/8/8/8/3Pp3/8/8/K7 b k d3 0 1", mv("h8", "h1")),
        ] {
            let mut parent = Position::from_fen(fen).unwrap();
            let child = parent.played_unchecked(movement);
            assert!(crate::movegen::in_check(&child, child.side));
            assert_ne!(child.rights, parent.rights);
            assert_ne!(child.ep, parent.ep);
            for variant in 0..6 {
                let mut candidate = child;
                match variant {
                    0 => {}
                    1 => candidate.secondary ^= 1, // secondary is deliberately ignored
                    2 => candidate.primary ^= 1,
                    3 => candidate.side = parent.side,
                    4 => candidate.rights = parent.rights,
                    _ => candidate.ep = parent.ep,
                }
                for distance in [1, 2, 3, 4, 5, 6, 8, 98, 100, 102] {
                    let mut history = SearchHistory::new(&candidate);
                    for i in 1..distance {
                        history.push(&parent, None);
                        if i == 1 {
                            history.mark_root();
                        }
                    }
                    // Prefix boundaries may be synthetic or extend before the
                    // search root. Use the given parent to compute the child.
                    for h in 0..=u8::MAX {
                        parent.halfmove = h;
                        let predicted = history.quiet_check_repeats(&parent, movement);
                        let actual = parent.played_unchecked(movement);
                        history.push(&actual, Some(movement));
                        let expected = history.repetition_count(true) > 0;
                        history.pop();
                        assert_eq!(predicted, expected, "{fen} d={distance} h={h} variant={variant}");
                    }
                }
            }
        }
    }

    #[test]
    fn reversal_uses_endpoints_and_flags_but_not_side_or_null_equality() {
        let mut position = Position::from_fen(START).unwrap();
        let mut history = SearchHistory::new(&position);
        for movement in [Some(mv("g1", "f3")), None, Some(mv("f3", "g1"))] {
            position.halfmove += 1;
            history.push(&position, movement);
        }
        assert!(history.short_reversal());
        history.pop();
        history.push(&position, None);
        assert!(!history.short_reversal());
        history.pop();
        position.rights = 0;
        history.push(&position, Some(mv("f3", "g1")));
        assert!(!history.short_reversal());
    }

    #[test]
    fn long_history_matches_flat_reference_across_growth_resets_and_branching() {
        let mut p = Position::from_fen(START).unwrap();
        let mut h = SearchHistory::new(&p);
        let mut states = vec![Boundary::from(&p)];
        let mut arrivals = vec![None];
        let mut root = 0;
        for i in 1..=2600u32 {
            p.primary = i % 6;
            p.secondary = i;
            p.rights = (i / 113) as u8 ^ 0xe0;
            p.ep = if i % 19 == 0 { 255 } else { 64 };
            p.side = if i % 3 == 0 { Color::White } else { Color::Black };
            p.halfmove = (i % 103) as u8;
            let arrival = match i % 7 {
                0 => None,
                1 => Some(Move::NONE),
                2 => Some(Move(u16::MAX)),
                3 => Some(mv("f3", "g1")),
                _ => Some(mv("g1", "f3")),
            };
            h.push(&p, arrival);
            states.push(Boundary::from(&p));
            arrivals.push(arrival.filter(|m| m.0 != 0));
            if i == 855 || i == 2001 {
                root = arrivals.len() - 1;
                h.mark_root();
            } else if i == 1960 {
                h.reset_search();
                states.truncate(root + 1);
                arrivals.truncate(root + 1);
            } else if i % 31 == 0 {
                h.pop();
                states.pop();
                arrivals.pop();
            }
            let index = states.len() - 1;
            let now = states[index];
            assert_eq!(h.pre_root_len(), root);
            assert_eq!(h.search_ply(), index - root);
            assert_eq!(h.previous_move(), arrivals[index]);
            assert_eq!(h.search_path(), &arrivals[root + 1..]);
            assert_eq!(h.draw_requires_check(), now.halfmove == 100);
            let reversal = index >= root + 3 && now.halfmove >= 3
                && now.rights == states[index - 3].rights && now.ep == states[index - 3].ep
                && arrivals[index].zip(arrivals[index - 2]).is_some_and(|(m, e)| {
                    m.from() == e.to() && m.to() == e.from()
                });
            assert_eq!(h.short_reversal(), reversal);
            let hits = states[..index].iter().rev().enumerate().filter(|&(k, old)| {
                let d = k + 1;
                d >= 4 && d <= now.halfmove as usize && d % 2 == 0
                    && now.primary == old.primary && now.rights == old.rights
                    && now.ep == old.ep && now.side == old.side
            }).count() as u32;
            for checked in [false, true] {
                let expected = if now.halfmove > 100 || (now.halfmove == 100 && !checked) {
                    50
                } else {
                    hits + u32::from(hits != 0)
                };
                assert_eq!(h.repetition_count(checked), expected);
            }
        }
    }
}
