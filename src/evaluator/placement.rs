// Only the live search may reuse terms. All four planes are required,
// even when two placements have identical position fingerprints.
// Equal coherent boards imply equal counts, phase and king squares.
// Activity sums per-piece scores and unions marked targets, so order
// within a piece kind cannot affect the result. The ring, shelter and
// center read that same geometry. The currently selected pawn record,
// including stale descriptors, stays entirely outside this reuse.
use super::*;
use crate::position::Phase;

#[derive(Clone, Copy)]
pub(super) struct Terms {
    planes: [u64; 4],
    material: i32,
    pub(super) activity: i32,
    pub(super) pieces: [i32; 2],
    pub(super) queries: u64,
    pub(super) shelter: i32,
    pub(super) central: i32,
}

const N: usize = 4096;
const _: () = assert!(N.is_power_of_two() && std::mem::size_of::<Terms>() == 64);
const EMPTY: Terms = Terms {
    planes: [0; 4], material: i32::MIN, activity: 0, pieces: [0; 2],
    queries: 0, shelter: 0, central: 0,
};

#[derive(Default)]
pub(super) struct Cache {
    rows: Vec<Terms>,
}

impl Cache {
    pub(super) fn bind(&mut self) {
        // Rebinding root parameters may change all three weights.
        self.rows.clear();
        if self.rows.try_reserve_exact(N).is_ok() {
            self.rows.resize(N, EMPTY);
        }
    }

    #[inline(always)]
    fn get(&mut self, position: &Position) -> Option<&mut Terms> {
        self.rows.get_mut(position.primary as usize & (N - 1))
    }
}

impl Terms {
    #[inline(always)]
    pub(super) fn evaluate(
        generated: bool,
        cache: &mut Cache, position: &Position, map: &Influence, material: i32,
        weights: &Weights, coherent: bool, phase: Phase, profiles: Option<&[[u64; 8]; 2]>,
    ) -> Self {
        // Reuse applies only to a map built in this call for a
        // validated search. A caller-supplied map must always win.
        let row = if generated { cache.get(position) } else { None };
        if let Some(old) = &row {
            if old.material == material && old.planes == *position.attack_planes() {
                return **old;
            }
        }
        let activity = if coherent {
            activity::coherent::compute_with_phase(position, map, material, weights.mobility, phase, profiles)
        } else {
            activity::compute(position, map, material, weights.mobility)
        };
        let shelter = shelter::compute_with_phase(
            position, map, activity.pressure, material, weights.shelter, coherent, phase,
        );
        let central = positional_terms::central(map, phase, weights.central);
        let terms = Self {
            planes: *position.attack_planes(), material, pieces: activity.pieces,
            queries: activity.relation_queries, activity: activity.weighted,
            shelter: shelter.weighted, central: central.weighted,
        };
        if let Some(entry) = row { *entry = terms; }
        terms
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_index_distinct_placement_priorities_and_rebinding() {
        let p = Position::from_fen("4k3/2pp4/1r5n/1B6/3Q2R1/5R2/PP2P3/4K3 w - - 0 1").unwrap();
        let mut q = Position::from_fen("4k3/2pp4/1r5n/1B6/3Q2R1/6R1/PP2P3/4K3 w - - 0 1").unwrap();
        q.primary = p.primary;
        q.secondary = p.secondary;
        let mut shifted = p;
        let rooks = shifted.squares[0].iter().position(|&square| square == Square::parse("g4").unwrap()).unwrap();
        let other = shifted.squares[0].iter().position(|&square| square == Square::parse("f3").unwrap()).unwrap();
        shifted.squares[0].swap(rooks, other);
        shifted.side = Color::Black;
        let mut actual = Evaluator::<false>::new(&p);
        let mut direct = Evaluator::<false>::new(&p);
        for weight in [100, 0, 413, 1000] {
            for e in [&mut actual, &mut direct] {
                e.parameters.own[7] = weight;
                e.parameters.opponent[8] = weight;
                e.begin_search(&p);
                assert_eq!(e.placement.get(&p).unwrap().material, i32::MIN);
            }
            for position in [p, shifted, p, q, q, p, p] {
                for initial in [None, Some(Influence { profiles: [[255; 64], [0; 64]] }), None] {
                    let mut node = Node::root(position, &actual.root);
                    let mut baseline = node;
                    let mut map = initial;
                    let mut raw = initial;
                    let value = actual.full_from_scratch(&mut node, &mut map, false, true);
                    let input = direct.ensure_influence_for_search(&position, &mut raw, true);
                    let expected = direct.full_for_search(&mut baseline, input, false, true);
                    assert_eq!((value, node, map), (expected, baseline, raw));
                    assert_eq!(actual.stats, direct.stats);
                    assert_eq!(actual.placement.get(&position).unwrap().planes, *position.attack_planes());
                }
            }
        }
    }
}

#[test]
fn warm_terms_preserve_changed_pawn_groups_and_check_tempo() {
    let p = Position::from_fen("4k3/2pp4/1r5n/1B6/3Q2R1/5R2/PP2P3/4K3 w - - 0 1").unwrap();
    let mut stale = Position::from_fen("4k3/2pp4/1r5n/1B6/3Q2R1/5R2/3P4/4K3 w - - 0 1").unwrap();
    // Put distinct descriptors behind the same pawn identity without
    // evicting the placement row. Geometry stays coherent throughout.
    stale.pawn = p.pawn;
    stale.primary = p.primary ^ 1;
    let mut evict = stale;
    evict.pawn ^= 128;
    let mut warm = Evaluator::<false>::new(&p);
    let mut direct = Evaluator::<false>::new(&p);
    for e in [&mut warm, &mut direct] { e.begin_search(&p); }
    for position in [p, evict, stale, p, evict, p, p] {
        for checked in [false, true, false] {
            let mut node = Node::root(position, &warm.root);
            let mut baseline = node;
            let mut scratch = None;
            let value = warm.full_from_scratch(&mut node, &mut scratch, checked, true);
            let input = Influence::build_coherent(&position);
            let expected = direct.full_for_search(&mut baseline, &input, checked, true);
            assert_eq!(scratch, Some(input));
            assert_eq!((value, node, warm.stats), (expected, baseline, direct.stats));
            assert_eq!(warm.placement.get(&p).unwrap().planes, *p.attack_planes());
        }
    }
}
