//! The caller copies its evaluated parent directly to the slot used for
//! recursion. Mutate that slot instead of returning another large aggregate.
use super::Search;
use crate::evaluator::Node;
use crate::host::Host;
use crate::types::{Move, MoveKind};

impl<const DIAGNOSTICS: bool, H: Host> Search<DIAGNOSTICS, H> {
    #[inline(never)]
    pub(crate) fn advance_frame(&self, child: &mut Node, movement: Move) {
        let coherent = self.geometry_permission();
        if !coherent || movement.kind() != MoveKind::Ordinary {
            *child = child.search_transition(&self.evaluator.root, movement, coherent, &self.q_prices);
            return;
        }
        // An ordinary move has no promotion, separate victim square or rook.
        // Match the subtraction order in Node::transition, including empty
        // and king rows. Apply all geometry via the original position kernel.
        let from = movement.from();
        let to = movement.to();
        let mover = child.position.board[from.0 as usize];
        let victim = child.position.board[to.0 as usize];
        let nonking = child.retained.nonking_squares
            - self.q_prices.square_value(mover.0, from)
            - self.q_prices.square_value(victim.0, to)
            + self.q_prices.square_value(mover.0, to);
        child.position.apply_impl::<true>(movement);
        child.retained.nonking_squares = nonking;
        child.retained.age = child.retained.age.wrapping_add(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::movegen::{generate_legal, MoveList};
    use crate::position::Position;

    #[test]
    fn caller_owned_child_matches_transition_across_rebindings() {
        let mut search = Search::<true>::new(&Position::from_fen(
            "4k3/8/8/8/8/8/8/4K3 w - - 0 1"
        ).unwrap());
        let mut list = MoveList::new();
        for fen in [
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "r3k2r/1P6/8/3pP3/8/8/6p1/R3K2R w KQkq d6 0 1",
            "r3k2r/1P6/8/8/3Pp3/8/6p1/R3K2R b KQkq d3 0 1",
            "4k3/8/8/8/8/8/3r4/3K4 w - - 255 1",
        ] {
            let position = Position::from_fen(fen).unwrap();
            search.bind_geometry_permission(&position);
            assert!(search.geometry_permission());
            let (mut parent, _) = search.prepare_root_with_influence(position);
            parent.retained.age = 255;
            parent.retained.positional = 37;
            parent.retained.pawn_progress = -81;
            generate_legal(&position, &mut list);
            assert!(list.len > 0);
            for owned in [true, false] {
                if !owned {
                    search.clear_geometry_permission();
                    // Preserve stale price rows and modify the public root.
                    search.evaluator.root.squares[0][0].fill(i16::MIN);
                    search.evaluator.root.squares[1][3].fill(i16::MAX);
                }
                for &movement in list.as_slice() {
                    let mut child = parent;
                    search.advance_frame(&mut child, movement);
                    assert_eq!(child, parent.child(&search.evaluator.root, movement));
                    assert_eq!(child.retained.age, 0);
                }
            }
        }
    }
}
