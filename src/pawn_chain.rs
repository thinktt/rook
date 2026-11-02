//! One numerical pawn body shared by inline, whole-worker, colors3 and cache-peer4.
use crate::{pawn_progress, pawn_structure, pawn_terms};
use crate::influence::Influence;
use crate::position::{Phase, Position};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct PawnOutput {
    pub structure: i32,
    pub progress: i32,
    pub relation_queries: u64,
    pub reused: bool,
}

pub(crate) fn compute(position: &Position, influence: &Influence, phase: Phase,
    material: i32, structure_weights: [i32; 2], progress_weights: [i32; 2],
    selected: pawn_structure::Selection,
) -> PawnOutput {
    let pawn = pawn_terms::compute(position, influence, &selected.structure);
    let structure = pawn_progress::structure_weighted(phase, pawn.structure, pawn.piece, structure_weights);
    let progress = if phase.middlegame == 0 && phase.endgame == 0 { 0 } else {
        pawn_progress::selected(position, influence, &selected.structure, phase, material, progress_weights).weighted
    };
    PawnOutput { structure, progress, relation_queries: pawn.relation_queries, reused: selected.reused }
}
