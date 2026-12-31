//! Concrete tactical recursion over the produced position/evaluation lifetimes.
//!
//! Search policy follows SEARCH-QUIESCENCE-TREE with retained composed evaluation.
//! Charged-work polls service the optional live host and timed interruption.
//! The separate development node budget returns an error, never a partial score.

pub use crate::engine::Search as Quiescence;
use crate::evaluator::{EvalStats, EvaluationStage, Node, Retained};
use crate::history::SearchHistory;
use crate::movegen;
#[cfg(test)]
use crate::movegen::MoveList;
use crate::position::Position;
use crate::quiescence_policy::{self as policy, CaptureContext};
use crate::tactical;
use crate::types::{Move, MoveKind, PieceKind};

const PLIES: usize = 64;
pub const FIDELITY: &str = "retained-neutral-evaluation-quiescence-v2";

#[derive(Clone, Copy, Debug)]
pub struct Entry {
    pub ply: usize,
    pub target: i32,
    pub iteration_depth: i32,
    pub lower: i32,
    pub upper: i32,
    pub analysis: i32,
    /// Classified against the incoming move's parent, before that move.
    pub capture_exception: bool,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Limits {
    pub nodes: Option<u64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stopped {
    NodeLimit(u64),
    WorkPoll,
    /// Bounded diagnostic refused actual internal-iterative-ordering entry.
    InternalIterativeOrdering,
    HostStop,
    HostAbort,
    HostIo(std::io::ErrorKind),
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Stats {
    pub nodes: u64,
    pub generated: u64,
    pub examined: u64,
    pub children: u64,
    pub projections: u64,
    pub reply_probes: u64,
    pub reused_reply_lists: u64,
    pub optimistic_updates: u64,
    pub unsafe_rejections: u64,
    pub cutoffs: u64,
    pub late_endgame_evaluations: u64,
    pub ordinary_nodes: u64,
    pub table_probes: u64,
    pub table_hits: u64,
    pub table_stores: u64,
    pub fast_cutoffs: u64,
    pub shallow_cutoffs: u64,
    pub null_trials: u64,
    pub mate_probes: u64,
    pub iio_passes: u64,
    pub iio_children: u64,
    pub iio_nonzero_fresh_extensions: u64,
    pub iio_initial_phases: u64,
    pub iio_tail_phases: u64,
    pub accumulated_extension_uses: u64,
    pub scout_retries: u64,
    pub refreshed_scout_retries: u64,
    pub frontier_skips: u64,
    pub material_threats: u64,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Work {
    pub charged_search_units: u64,
    pub charged_relation_queries: u64,
}

impl Work {
    pub fn effective_search_count(self) -> u64 {
        self.charged_search_units.min(2_147_483_648)
    }
}

pub struct Outcome {
    pub score: i32,
    pub pv: Vec<Move>,
    pub work: Work,
    pub stats: Stats,
    pub evaluations: EvalStats,
}

/// Cold observation stays outside Search/Node state and uses static dispatch.
/// Methods and all snapshot arguments are guarded by ENABLED in the recursion.
pub trait Observer {
    const ENABLED: bool;
    type Parent: Default;
    type Frame: Default;
    fn parent(retained: &Retained) -> Self::Parent;
    fn enter(&mut self, position: &Position, entry: Entry, movement: Option<Move>,
        parent: Self::Parent, arrival: Retained, checked: bool, work: Work) -> Self::Frame;
    fn stage(&mut self, stage: EvaluationStage);
    fn ordered(&mut self);
    fn leave(&mut self, frame: Self::Frame, departure: Retained,
        score: i32, pv: &[Move], work: Work);
}

struct NoTrace;
impl Observer for NoTrace {
    const ENABLED: bool = false;
    type Parent = ();
    type Frame = ();
    fn parent(_: &Retained) {}
    fn enter(&mut self, _: &Position, _: Entry, _: Option<Move>, _: (),
        _: Retained, _: bool, _: Work) {}
    fn stage(&mut self, _: EvaluationStage) {}
    fn ordered(&mut self) {}
    fn leave(&mut self, _: (), _: Retained, _: i32, _: &[Move], _: Work) {}
}

impl<const DIAGNOSTICS: bool, H: crate::host::Host> Quiescence<DIAGNOSTICS, H> {
    /// Begin one fresh ordinary-search lifetime and fully evaluate its root.
    /// This preparation's relation work is excluded by `search_subtree`.
    pub fn prepare_root(&mut self, position: Position) -> Node {
        self.clear_geometry_permission();
        self.prepare_root_with_influence(position).0
    }

    pub(crate) fn prepare_root_with_influence(
        &mut self,
        position: Position,
    ) -> (Node, crate::influence::Influence) {
        self.evaluator.begin_search(&position);
        // This call just rebound the public evaluator root. Public subtree
        // callers can edit that context later and never use the table.
        if self.geometry_permission() {
            self.q_prices.bind(&self.evaluator.root);
        }
        self.learning.clear();
        if let Some(table) = &mut self.remembered {
            table.clear();
        }
        let mut root = Node::root(position, &self.evaluator.root);
        let mut scratch = None;
        let coherent_geometry = self.geometry_permission();
        let influence = self.evaluator.ensure_influence_for_search(
            &position, &mut scratch, coherent_geometry,
        );
        self.evaluator.full(
            &mut root,
            influence,
            movegen::in_check(&position, position.side),
        );
        (root, scratch.unwrap())
    }

    /// Search one selected node, preserving shared pawn effects and the caller's
    /// history boundary even if a descendant exhausts the explicit budget.
    pub fn search_subtree(
        &mut self,
        node: &mut Node,
        history: &mut SearchHistory,
        entry: Entry,
        limits: Limits,
    ) -> Result<Outcome, Stopped> {
        self.begin_sequence(limits);
        self.continue_subtree(node, history, entry)
    }

    /// Observe a selected subtree with caller-owned typed storage. Parent retained
    /// is sampled by the caller before producing this selected child.
    pub fn search_subtree_observed<O: Observer>(
        &mut self, node: &mut Node, history: &mut SearchHistory,
        entry: Entry, limits: Limits, parent_retained: &Retained, observer: &mut O,
    ) -> Result<Outcome, Stopped> {
        self.clear_geometry_permission();
        assert!((1..PLIES).contains(&entry.ply));
        assert_eq!(entry.ply, history.search_ply());
        assert!(entry.iteration_depth >= 1 && entry.target >= 0);
        assert!(-10000 <= entry.lower && entry.lower < entry.upper && entry.upper <= 10000);
        self.begin_sequence(limits);
        let parent = if O::ENABLED { O::parent(parent_retained) } else { O::Parent::default() };
        let score = self.visit_q_impl(node, history, entry, None, false, parent, observer)?;
        Ok(self.outcome(entry.ply, score))
    }

    /// Start the measured/search-work segment without clearing shared pawns.
    /// Root candidates then use `continue_subtree` in actual visit order.
    pub fn begin_sequence(&mut self, limits: Limits) {
        self.clear_geometry_permission();
        self.begin_owned_sequence(limits);
    }

    /// Native root workers retain their already validated call permission.
    pub(crate) fn begin_owned_sequence(&mut self, limits: Limits) {
        self.timing = None;
        self.stats = Stats::default();
        self.evaluator.stats = EvalStats::default();
        self.pv_len.fill(0);
        self.limits = limits;
    }

    pub fn continue_subtree(
        &mut self,
        node: &mut Node,
        history: &mut SearchHistory,
        entry: Entry,
    ) -> Result<Outcome, Stopped> {
        self.clear_geometry_permission();
        assert!((1..PLIES).contains(&entry.ply));
        assert_eq!(entry.ply, history.search_ply());
        assert!(entry.iteration_depth >= 1 && entry.target >= 0);
        assert!(-10000 <= entry.lower && entry.lower < entry.upper && entry.upper <= 10000);
        let score = self.visit_q(node, history, entry, None, false)?;
        Ok(self.outcome(entry.ply, score))
    }

    #[inline(always)]
    pub(crate) fn visit_q(
        &mut self,
        node: &mut Node,
        history: &mut SearchHistory,
        entry: Entry,
        checked: Option<bool>,
        replies_available: bool,
    ) -> Result<i32, Stopped> {
        self.visit_q_impl(node, history, entry, checked, replies_available, (), &mut NoTrace)
    }

    // Carry Entry as scalar arguments on recursive edges, reconstructing
    // the same typed value for policy and observer calls.
    #[inline(always)]
    fn visit_q_impl<O: Observer>(
        &mut self, node: &mut Node, history: &mut SearchHistory,
        entry: Entry, checked: Option<bool>, replies_available: bool,
        parent: O::Parent, observer: &mut O,
    ) -> Result<i32, Stopped> {
        // Permission is bound or cleared at the root, before recursion.
        // An observer can see positions and retained values but cannot
        // replace this search's placement during descent.
        if self.geometry_permission() {
            self.q_path::<true, O>(node, history, entry, checked, replies_available, parent, observer)
        } else {
            self.q_path::<false, O>(node, history, entry, checked, replies_available, parent, observer)
        }
    }

    #[inline(always)]
    fn q_path<const TRUSTED: bool, O: Observer>(
        &mut self, node: &mut Node, history: &mut SearchHistory,
        entry: Entry, checked: Option<bool>, replies_available: bool,
        parent: O::Parent, observer: &mut O,
    ) -> Result<i32, Stopped> {
        debug_assert_eq!(TRUSTED, self.geometry_permission());
        self.visit_q_frame::<TRUSTED, O>(
            node, history, entry.ply, entry.target, entry.iteration_depth, entry.lower,
            entry.upper, entry.analysis, entry.capture_exception, checked,
            replies_available, parent, observer,
        )
    }

    #[inline(never)]
    fn visit_q_frame<const TRUSTED: bool, O: Observer>(
        &mut self, node: &mut Node, history: &mut SearchHistory,
        ply: usize, target: i32, iteration_depth: i32, lower: i32, upper: i32,
        analysis: i32, capture_exception: bool, checked: Option<bool>, replies_available: bool,
        parent: O::Parent, observer: &mut O,
    ) -> Result<i32, Stopped> {
        let entry = Entry { ply, target, iteration_depth, lower, upper, analysis, capture_exception };
        let entry_work = if O::ENABLED { self.work() } else { Work::default() };
        let mut frame = O::Frame::default();
        // The one shared body retains all early returns. The wrapper observes
        // every successful return; stopped searches never produce partial output.
        let returned = (|| {
            self.charge_node(history)?;
            let ply = entry.ply;
            self.pv_len[ply] = 0;
            let position = &node.position;
            let checked = checked.unwrap_or_else(|| movegen::in_check_for_search(position, TRUSTED));
            if O::ENABLED {
                frame = observer.enter(position, entry, history.previous_move(),
                    parent, node.retained, checked, entry_work);
            }
            if crate::ordinary_policy::early_draw(history,ply,checked,entry.analysis,entry.upper,&mut self.learning) {
                return Ok(0);
            }
            if ply == PLIES - 1 {
                let value = if O::ENABLED {
                    self.evaluator.fast_stage_observed(node, checked, |stage| observer.stage(stage))
                } else {
                    self.evaluator.fast(node, checked)
                };
                if DIAGNOSTICS {
                    self.stats.late_endgame_evaluations += u64::from(value.late_endgame_applied);
                }
                return Ok(value.score);
            }

            let mut influence = None;
            let coherent_geometry = TRUSTED;
            let mut lower = entry.lower;
            let (mut best, standing, evaluation_upper) = if checked {
                (-10000, -10000, 10000)
            } else {
                let value = if O::ENABLED {
                    self.evaluator.select_noncheck_stages_observed(
                        node, lower, entry.upper, entry.capture_exception, &mut influence,
                        |stage| observer.stage(stage),
                    )
                } else {
                    self.evaluator.select_noncheck_for_search(
                        node, lower, entry.upper, entry.capture_exception, &mut influence,
                        coherent_geometry,
                    )
                }.evaluation;
                if DIAGNOSTICS {
                    self.stats.late_endgame_evaluations += u64::from(value.late_endgame_applied);
                }
                if let Some(returned) = policy::evaluation_return(
                    value.lower, value.upper, value.score, lower, entry.upper,
                ) {
                    return Ok(returned.score());
                }
                lower = lower.max(value.score);
                (value.score, value.score, value.upper)
            };

            // The evaluator only refreshes retained state. Reborrow after its mutable call.
            let position = &node.position;
            let checks;
            if checked {
                checks = crate::attacks::QChecks::PROJECT;
                if replies_available {
                    if DIAGNOSTICS {
                        self.stats.reused_reply_lists += 1;
                    }
                } else if coherent_geometry {
                    movegen::generate_known(position, &mut self.candidates[ply], true);
                } else {
                    movegen::generate_legal(position, &mut self.candidates[ply]);
                }
            } else {
                // Beyond the horizon every other candidate is skipped before
                // estimates or projections. An empty list skips the final clip,
                // so shortening to zero is safe only when best is in bounds.
                let recaptures_only = !DIAGNOSTICS && !O::ENABLED && coherent_geometry
                    && ply as i32 > entry.target + entry.iteration_depth
                    && best <= evaluation_upper;
                if !recaptures_only || !tactical::single_recapture(
                    position, history.previous_move(), &mut self.candidates[ply],
                ) {
                    checks = tactical::generate_for_search(position, &mut self.candidates[ply], coherent_geometry);
                } else {
                    checks = crate::attacks::QChecks::PROJECT;
                }
            }
            let count = self.candidates[ply].len;
            if DIAGNOSTICS {
                self.stats.generated += count as u64;
            }
            if count == 0 {
                return Ok(if checked { crate::ordinary_policy::mate_score(ply) } else { best });
            }
            if checked && ply as i32 - 9998 >= entry.upper {
                return Ok(ply as i32 - 9998);
            }
            if coherent_geometry {
                self.q_prices.order(
                    position,
                    &self.learning.history,
                    &mut self.candidates[ply],
                    &mut self.ordering,
                );
            } else {
                tactical::order_with_scratch(
                    position,
                    &self.evaluator.root,
                    &self.learning.history,
                    &mut self.candidates[ply],
                    &mut self.ordering,
                );
            }
            if O::ENABLED { observer.ordered(); }

            let previous = history.previous_move();
            let king = position.king_for_search(position.side, coherent_geometry);
            let enemy_king = position.king_for_search(position.side.opponent(), coherent_geometry);
            'candidate: for index in 0..count {
                let movement = self.candidates[ply].moves[index];
                if DIAGNOSTICS {
                    self.stats.examined += 1;
                }
                let mut prepared_child = None;
                let mut estimated_exception = None;
                let mut child_checked = None;
                let mut complete_replies = false;
                'screen: {
                    if checked {
                        break 'screen;
                    }
                    let recapture = policy::is_recapture(&movement, previous);
                    if ply as i32 > entry.target + entry.iteration_depth && !recapture {
                        continue 'candidate;
                    }
                    let victim = position.board[movement.to().0 as usize];
                    let special = matches!(
                        movement.kind(),
                        MoveKind::Promotion(_) | MoveKind::EnPassant
                    );
                    let mut forced = special;
                    if !special && !victim.is_empty() {
                        let (allowance, exception) = policy::capture_allowance(
                            &self.evaluator.root,
                            position,
                            &movement,
                            node.retained.positional,
                            node.retained.pawn_progress,
                            coherent_geometry.then_some(&mut self.evaluator.material),
                        );
                        estimated_exception = Some(exception);
                        let estimate = standing + allowance;
                        // Preserve the eager lookup for supplied contexts.
                        let supplied = if coherent_geometry {
                            None
                        } else {
                            let value = policy::moving_value(&self.evaluator.root, position, &movement);
                            debug_assert!(value >= 0);
                            Some(value)
                        };
                        let prices = &self.q_prices;
                        let decision = policy::capture_with_price(
                            estimate,
                            || supplied.unwrap_or_else(|| prices.moving_value(position, movement)),
                            CaptureContext {
                                ply: ply as i32,
                                target: entry.target,
                                iteration_depth: entry.iteration_depth,
                                best,
                                alpha: lower,
                            },
                            || {
                                let map = self.evaluator.ensure_influence_for_search(
                                    position, &mut influence, coherent_geometry,
                                );
                                policy::destination_support(position, map, movement.to())
                            },
                        );
                        if DIAGNOSTICS && decision.best > best {
                            self.stats.optimistic_updates += 1;
                        }
                        best = decision.best;
                        forced = decision.force_search;
                    }

                    // Estimates and optimistic updates always precede this screen.
                    // A certified noncheck cannot survive absent force_search.
                    let direct = if DIAGNOSTICS || O::ENABLED || special {
                        None
                    } else {
                        checks.tactical(position, movement, enemy_king)
                    };
                    if let Some(check) = direct {
                        if forced {
                            // The horizon was checked above. These ordinary
                            // captures need no double-check or reply probe.
                            if crate::attacks::QChecks::unsafe_ordinary(position, king, movement) {
                                continue 'candidate;
                            }
                            child_checked = Some(check);
                            break 'screen;
                        }
                        if !check {
                            continue 'candidate;
                        }
                    }
                    let projected = position.attack_view().projected(position, movement);
                    if DIAGNOSTICS {
                        self.stats.projections += 1;
                    }
                    let (checking, double_check, single_checker) = match direct {
                        Some(hit) => (hit, false, hit.then_some(movement.to())),
                        None => movegen::projected_checks(&projected, enemy_king, position.side, movement.to()),
                    };
                    child_checked = Some(checking);
                    // Every quiet item from the non-check producer checks directly;
                    // retain this screen explicitly for the composed policy.
                    if !policy::initial_eligibility(
                        position,
                        &movement,
                        previous,
                        checking,
                        ply as i32,
                        entry.target,
                        entry.iteration_depth,
                    ) {
                        continue 'candidate;
                    }
                    if !forced {
                        if !checking {
                            continue 'candidate;
                        }
                        if !double_check && !recapture {
                            // Captures and pawns reset the clock. Other unforced
                            // checks here are ordinary moves. On the owned path
                            // defer the transition until after reply and safety tests.
                            let repeats = if coherent_geometry {
                                position.halfmove >= 3 && victim.is_empty()
                                    && position.board[movement.from().0 as usize].kind() != PieceKind::Pawn
                                    && history.quiet_check_repeats(position, movement)
                            } else {
                                let child = prepared_child.insert(
                                    node.search_transition(&self.evaluator.root, movement, false, &self.q_prices),
                                );
                                history.push(&child.position, Some(movement));
                                let repeats = history.repetition_count(true) > 0;
                                history.pop();
                                repeats
                            };
                            if !repeats {
                                if DIAGNOSTICS {
                                    self.stats.reply_probes += 1;
                                }
                                let replies = if coherent_geometry {
                                    movegen::projected_replies::generate(&projected, enemy_king,
                                        position.side.opponent(), single_checker,
                                        &mut self.candidates[ply + 1])
                                } else {
                                    movegen::legal_replies_up_to_two(
                                        &prepared_child.as_ref().unwrap().position,
                                        &mut self.candidates[ply + 1],
                                    )
                                };
                                if replies > 1 {
                                    continue 'candidate;
                                }
                                complete_replies = true;
                            }
                        }
                    }
                    let moving = position.board[movement.from().0 as usize];
                    let king_after = if moving.kind() == PieceKind::King {
                        movement.to()
                    } else {
                        king
                    };
                    if projected.attacked(king_after, position.side.opponent()) {
                        if DIAGNOSTICS {
                            self.stats.unsafe_rejections += 1;
                        }
                        continue 'candidate;
                    }
                }
                // Reuse the fallback probe child in place if it exists.
                let mut fresh;
                let child = if let Some(ready) = prepared_child.as_mut() {
                    ready
                } else {
                    fresh = *node;
                    self.advance_frame(&mut fresh, movement);
                    &mut fresh
                };
                let capture_exception = estimated_exception
                    .unwrap_or_else(|| policy::capture_exception(position, &movement));
                history.push(&child.position, Some(movement));
                if DIAGNOSTICS {
                    self.stats.children += 1;
                }
                let child_entry = Entry {
                    ply: ply + 1,
                    target: entry.target + i32::from(checked),
                    lower: -entry.upper,
                    upper: -lower,
                    capture_exception,
                    ..entry
                };
                let returned = if O::ENABLED {
                    let parent = O::parent(&node.retained);
                    self.q_path::<TRUSTED, O>(child, history, child_entry, child_checked,
                        complete_replies, parent, observer)
                } else {
                    self.q_path::<TRUSTED, NoTrace>(
                        child, history, child_entry, child_checked, complete_replies, (), &mut NoTrace,
                    )
                };
                history.pop();
                let score = -returned?;
                if score > best {
                    best = score;
                    if score > lower && score < entry.upper {
                        self.pv[ply][0] = movement;
                        let child_len = self.pv_len[ply + 1];
                        let (parents, children) = self.pv.split_at_mut(ply + 1);
                        parents[ply][1..1 + child_len].copy_from_slice(&children[0][..child_len]);
                        self.pv_len[ply] = child_len + 1;
                    }
                }
                if score > lower {
                    lower = score;
                    if lower >= entry.upper {
                        if DIAGNOSTICS {
                            self.stats.cutoffs += 1;
                        }
                        break;
                    }
                }
            }
            Ok(best.min(evaluation_upper))
        })();
        if O::ENABLED {
            if let Ok(score) = returned {
                observer.leave(frame, node.retained, score,
                    &self.pv[entry.ply][..self.pv_len[entry.ply]], self.work());
            }
        }
        returned
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::{MoveKind, Square};

    fn movement(from: &str, to: &str) -> Move {
        Move::new(
            Square::parse(from).unwrap(),
            Square::parse(to).unwrap(),
            MoveKind::Ordinary,
        )
    }

    fn selected<const D: bool>(
        fen: &str,
        token: &str,
    ) -> (Quiescence<D>, Node, SearchHistory, Entry) {
        let position = Position::from_fen(fen).unwrap();
        let mut search = Quiescence::new(&position);
        let root = search.prepare_root(position);
        let mut history = SearchHistory::new(&position);
        let mut legal = MoveList::new();
        movegen::generate_legal(&position, &mut legal);
        let movement = *legal
            .as_slice()
            .iter()
            .find(|m| m.to_string() == token)
            .unwrap();
        let child = root.child(&search.evaluator.root, movement);
        history.push(&child.position, Some(movement));
        let entry = Entry {
            ply: 1,
            target: 1,
            iteration_depth: 1,
            lower: -10000,
            upper: 10000,
            analysis: 0,
            capture_exception: policy::capture_exception(&position, &movement),
        };
        (search, child, history, entry)
    }

    #[test]
    fn tactical_screens_match_diagnostic_search_and_stops() {
        fn run<const D: bool>(fen: &str, nodes: Option<u64>, lower: i32, upper: i32)
            -> (Result<i32, Stopped>, Vec<Move>, Work, Retained)
        {
            let p = Position::from_fen(fen).unwrap();
            let mut search = Quiescence::<D>::new(&p);
            search.bind_geometry_permission(&p);
            assert!(search.geometry_permission());
            let mut node = search.prepare_root_with_influence(p).0;
            search.begin_owned_sequence(Limits { nodes });
            let mut history = SearchHistory::new(&p.null_child());
            history.push(&p, None);
            let entry = Entry {
                ply: 1, target: 1, iteration_depth: 2, lower, upper, analysis: 0,
                capture_exception: false,
            };
            let score = search.visit_q(&mut node, &mut history, entry, None, false);
            assert_eq!(history.search_ply(), 1);
            (score, search.pv[1][..search.pv_len[1]].to_vec(), search.work(), node.retained)
        }
        for fen in [
            "4k3/8/2p5/8/4B3/8/8/K3R3 w - - 0 1",
            "k3r3/8/8/8/8/8/4R2p/4K3 w - - 0 1",
            "k7/8/8/4KPnr/8/8/8/8 w - g6 0 1",
            "1b5k/2P5/8/8/8/8/7K/8 w - - 0 1",
            "r3k2r/ppp2ppp/2n1bn2/3qp3/3PP3/2N1BN2/PPP2PPP/R2Q1RK1 b kq - 9 1",
            "4k3/3P4/5N2/8/8/8/R7/K7 w - - 0 1",
        ] {
            for nodes in [Some(0), Some(1), Some(9), Some(500)] {
                for (alpha, beta) in [(-10000,10000), (-1,0), (700,701)] {
                    assert_eq!(run::<false>(fen, nodes, alpha, beta),
                        run::<true>(fen, nodes, alpha, beta), "{fen} {nodes:?} [{alpha},{beta}]");
                }
            }
        }
    }

    #[test]
    fn owned_late_recaptures_preserve_full_list_score_pv_and_work() {
        fn late<const D: bool>(fen: &str, token: &str, target: i32) -> (i32, Vec<Move>, Work, Retained) {
            let (mut search, mut node, prior, mut entry) = selected::<D>(fen, token);
            let parent = Position::from_fen(fen).unwrap();
            search.bind_geometry_permission(&parent);
            assert!(search.geometry_permission());
            search.q_prices.bind(&search.evaluator.root);
            search.begin_owned_sequence(Limits::default());
            let mut history = SearchHistory::new(&parent.null_child());
            history.push(&parent, None);
            history.push(&node.position, prior.previous_move());
            entry.ply = history.search_ply();
            entry.target = target;
            let score = search.visit_q(&mut node, &mut history, entry, None, false).unwrap();
            assert_eq!(history.search_ply(), 2);
            let result = search.outcome(entry.ply, score);
            (result.score, result.pv, result.work, node.retained)
        }
        for (fen, token) in [
            ("2r4k/P7/8/8/8/8/8/4K3 b - - 0 1", "c8b8"),
            ("2r4k/P1P5/8/8/8/8/8/4K3 b - - 0 1", "c8b8"),
            ("4r2k/8/8/8/8/2p5/4R3/4K3 b - - 0 1", "c3c2"),
            ("6k1/8/4p3/8/8/8/8/K6R b - - 0 1", "e6e5"),
        ] {
            // ply = 2, iteration = 1. Exercise just past and at the boundary.
            for target in [0, 1] {
                assert_eq!(late::<false>(fen, token, target), late::<true>(fen, token, target));
            }
        }
    }

    #[test]
    fn mate_returns_before_static_and_evasion_boundary_precedes_ordering() {
        let (mut search, mut node, mut history, entry) =
            selected::<true>("7k/8/5KQ1/8/8/8/8/8 w - - 0 1", "g6g7");
        assert!(movegen::in_check(&node.position, node.position.side));
        let out = search
            .search_subtree(&mut node, &mut history, entry, Limits::default())
            .unwrap();
        assert_eq!(
            (out.score, out.work.charged_search_units, out.pv.len()),
            (-9999, 1, 0)
        );
        assert_eq!(out.evaluations, EvalStats::default());

        let (mut search, mut node, mut history, mut entry) =
            selected::<true>("7k/8/8/8/8/8/8/K6R w - - 0 1", "h1h7");
        entry.lower = -10000;
        entry.upper = -9997;
        let out = search
            .search_subtree(&mut node, &mut history, entry, Limits::default())
            .unwrap();
        assert_eq!(
            (out.score, out.stats.nodes, out.stats.examined),
            (-9997, 1, 0)
        );
        assert!(out.stats.generated > 0 && out.pv.is_empty());
    }

    #[test]
    fn explicit_stop_restores_history_and_a_fresh_search_repeats() {
        let fen = "r3k3/1Pr5/8/8/8/8/8/4K3 b - - 0 1";
        let (mut search, mut node, mut history, entry) = selected::<true>(fen, "c7c8");
        assert_eq!(
            search
                .search_subtree(&mut node, &mut history, entry, Limits { nodes: Some(1) })
                .err(),
            Some(Stopped::NodeLimit(1))
        );
        assert_eq!(history.search_ply(), 1);
        let out = search
            .search_subtree(&mut node, &mut history, entry, Limits::default())
            .unwrap();
        assert_eq!(history.search_ply(), 1);
        let (mut fresh, mut fresh_node, mut fresh_history, entry) = selected::<true>(fen, "c7c8");
        let repeated = fresh
            .search_subtree(
                &mut fresh_node,
                &mut fresh_history,
                entry,
                Limits::default(),
            )
            .unwrap();
        assert_eq!(
            (out.score, out.pv, out.work),
            (repeated.score, repeated.pv, repeated.work)
        );
        assert!(out.stats.nodes > 1 && out.evaluations.full > 0);
    }

    #[test]
    fn diagnostic_specialization_preserves_score_pv_and_semantic_work() {
        let fen = "r3k3/1Pr5/8/8/8/8/8/4K3 b - - 0 1";
        let (mut a, mut an, mut ah, entry) = selected::<true>(fen, "c7c8");
        let (mut b, mut bn, mut bh, _) = selected::<false>(fen, "c7c8");
        let x = a
            .search_subtree(&mut an, &mut ah, entry, Limits::default())
            .unwrap();
        let y = b
            .search_subtree(&mut bn, &mut bh, entry, Limits::default())
            .unwrap();
        assert_eq!(
            (x.score, x.pv, x.work, an.retained),
            (y.score, y.pv, y.work, bn.retained)
        );
        assert_eq!(y.stats.examined, 0);
        assert_eq!(y.evaluations.full, 0);
    }

    #[test]
    fn released_mate_summaries_preserve_first_equal_score_pv_and_relation_work() {
        // Summary projections from the released tree cases. These do not claim
        // trace parity, or qualify this partial evaluator on the other cases.
        for (fen, token, nodes, queries) in [
            ("1r5k/7p/6Q1/8/8/3B4/8/K7 b - - 0 1", "b8b6", 6, 1),
            ("1r5k/6pp/6Q1/8/8/3B4/8/K7 b - - 0 1", "b8b7", 5, 0),
        ] {
            let (mut search, mut node, mut history, entry) = selected::<true>(fen, token);
            let out = search
                .search_subtree(&mut node, &mut history, entry, Limits::default())
                .unwrap();
            assert_eq!(out.score, 9998);
            assert_eq!(out.pv, [movement("g6", "h7")]);
            assert_eq!(
                out.work,
                Work {
                    charged_search_units: nodes,
                    charged_relation_queries: queries
                }
            );
        }
    }

    #[test]
    fn terminal_ply_uses_fast_retained_state_after_admission_and_clears_ply64() {
        // Controlled history isolates the terminal boundary; this is not a
        // claim that these repeated zero-halfmove boundaries are a legal game.
        let position = Position::from_fen("7k/8/8/8/8/8/8/K6R b - - 0 1").unwrap();
        let mut search = Quiescence::<true>::new(&position);
        let mut node = search.prepare_root(position);
        node.retained.positional = 123;
        node.retained.pawn_progress = 17;
        node.retained.age = 19;
        let saved = node.retained;
        let expected = search.evaluator.fast(&node, true).score;
        let mut history = SearchHistory::new(&position);
        for _ in 0..63 {
            history.push(&position, None);
        }
        search.learning.killers[64] = [movement("a1", "a2"), Move::NONE];
        let out = search
            .search_subtree(
                &mut node,
                &mut history,
                Entry {
                    ply: 63,
                    target: 63,
                    iteration_depth: 1,
                    lower: -10000,
                    upper: 10000,
                    analysis: 0,
                    capture_exception: false,
                },
                Limits::default(),
            )
            .unwrap();
        assert_eq!(out.score, expected);
        assert_eq!(
            out.work,
            Work {
                charged_search_units: 1,
                charged_relation_queries: 0
            }
        );
        assert_eq!(
            (
                out.evaluations.fast,
                out.evaluations.full,
                out.evaluations.influence_builds
            ),
            (1, 0, 0)
        );
        assert_eq!(node.retained, saved);
        assert_eq!(search.learning.killers[64], [Move::NONE; 2]);
    }

    #[test]
    fn repetition_admission_preserves_killers_before_terminal_fast() {
        let position = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 101 1").unwrap();
        let mut search = Quiescence::<true>::new(&position);
        let mut node = search.prepare_root(position);
        let mut history = SearchHistory::new(&position);
        history.push(&position, None);
        search.learning.killers[2] = [movement("a1", "a2"), Move::NONE];
        let entry = Entry {
            ply: 1,
            target: 1,
            iteration_depth: 1,
            lower: -1,
            upper: 1,
            analysis: 0,
            capture_exception: false,
        };
        let out = search
            .search_subtree(&mut node, &mut history, entry, Limits::default())
            .unwrap();
        assert_eq!(
            (
                out.score,
                out.stats.nodes,
                out.evaluations.full,
                out.evaluations.fast
            ),
            (0, 1, 0, 0)
        );
        assert_eq!(search.learning.killers[2][0], movement("a1", "a2"));
    }

    #[derive(Default)]
    struct ObservedNode {
        parent: Option<usize>, arrival: Retained, current: Retained,
        stages: Vec<EvaluationStage>, entry_work: Work, leave_work: Work,
    }
    #[derive(Default)]
    struct TestTrace { nodes: Vec<ObservedNode>, stack: Vec<usize>, ordered: Vec<usize>, leaves: usize }
    impl Observer for TestTrace {
        const ENABLED: bool = true;
        type Parent = Retained;
        type Frame = usize;
        fn parent(retained: &Retained) -> Retained { *retained }
        fn enter(&mut self, _: &Position, _: Entry, _: Option<Move>, parent: Retained,
            arrival: Retained, _: bool, work: Work) -> usize
        {
            let parent_index = self.stack.last().copied();
            if let Some(index) = parent_index { assert_eq!(parent,self.nodes[index].current); }
            assert_eq!(arrival.positional,parent.positional);
            assert_eq!(arrival.pawn_progress,parent.pawn_progress);
            assert_eq!(arrival.age,parent.age.wrapping_add(1));
            let index = self.nodes.len();
            assert_eq!(work.charged_search_units,index as u64);
            self.nodes.push(ObservedNode { parent:parent_index,arrival,current:arrival,
                entry_work:work,..ObservedNode::default() });
            self.stack.push(index);
            index
        }
        fn stage(&mut self, stage: EvaluationStage) {
            let current = &mut self.nodes[*self.stack.last().unwrap()];
            assert_eq!(stage.before,current.current);
            if stage.kind == crate::evaluator::StageKind::Fast {
                assert_eq!(stage.before,stage.after);
                assert_eq!(stage.evaluation.relation_queries,0);
            } else { assert_eq!(stage.after.age,0); }
            current.current = stage.after;
            current.stages.push(stage);
        }
        fn ordered(&mut self) { self.ordered.push(*self.stack.last().unwrap()); }
        fn leave(&mut self, index:usize, departure:Retained, _:i32, _: &[Move], work:Work) {
            assert_eq!(self.stack.pop(),Some(index));
            assert_eq!(departure,self.nodes[index].current);
            assert!(work.charged_search_units > self.nodes[index].entry_work.charged_search_units);
            self.nodes[index].leave_work = work;
            self.leaves += 1;
        }
    }

    fn observed_input<const D:bool>(fen:&str, token:&str) -> (Quiescence<D>,Node,SearchHistory,Entry,Retained) {
        let position = Position::from_fen(fen).unwrap();
        let mut search = Quiescence::new(&position);
        let root = search.prepare_root(position);
        let mut legal = MoveList::new();
        movegen::generate_legal(&position,&mut legal);
        let movement = *legal.as_slice().iter().find(|m| m.to_string()==token).unwrap();
        let child = root.child(&search.evaluator.root,movement);
        let mut history = SearchHistory::new(&position);
        history.push(&child.position,Some(movement));
        let entry = Entry { ply:1,target:1,iteration_depth:1,lower:-10000,upper:10000,
            analysis:0,capture_exception:policy::capture_exception(&position,&movement) };
        (search,child,history,entry,root.retained)
    }

    #[test]
    fn observed_recursion_matches_plain_state_work_pv_and_shared_pawn_followup() {
        fn check<const D:bool>() {
            for (fen,token) in [
                ("r3k3/1Pr5/8/8/8/8/8/4K3 b - - 0 1","c7c8"),
                ("1N2k3/4r3/8/8/8/8/8/K3R3 w - - 0 1","b8d7"),
                ("1r5k/7p/6Q1/8/8/3B4/8/K7 b - - 0 1","b8b6"),
                ("1r5k/6pp/6Q1/8/8/3B4/8/K7 b - - 0 1","b8b7"),
                ("4k3/8/8/8/3p4/8/4P3/4K3 w - - 0 1","e2e4"),
                ("7k/8/5KQ1/8/8/8/8/8 w - - 0 1","g6g7"),
            ] {
                let (mut plain,mut a,mut ah,entry,_) = observed_input::<D>(fen,token);
                let (mut traced,mut b,mut bh,_,parent) = observed_input::<D>(fen,token);
                let mut trace = TestTrace::default();
                let x = plain.search_subtree(&mut a,&mut ah,entry,Limits::default()).unwrap();
                let y = traced.search_subtree_observed(&mut b,&mut bh,entry,Limits::default(),&parent,&mut trace).unwrap();
                assert_eq!((x.score,&x.pv,x.work,x.stats,x.evaluations),(y.score,&y.pv,y.work,y.stats,y.evaluations));
                assert_eq!(a,b);
                assert_eq!(ah.search_ply(),1);
                assert_eq!(ah.search_path(),bh.search_path());
                assert!(trace.stack.is_empty());
                assert_eq!(trace.leaves,trace.nodes.len());
                assert_eq!(trace.nodes.len() as u64,y.stats.nodes);
                let charges:u64 = trace.nodes.iter().flat_map(|n| &n.stages)
                    .map(|s| s.evaluation.relation_queries).sum();
                assert_eq!(charges,y.work.charged_relation_queries);
                assert_eq!(trace.nodes[0].leave_work,y.work);
                assert_eq!(trace.nodes[0].parent,None);
                assert_eq!(trace.nodes[0].arrival.age,1);
                // A subsequent full evaluation consumes the cache actually left by
                // each recursive visit sequence, rather than a rolled-back copy.
                let map = crate::influence::Influence::build(&a.position);
                let checked = movegen::in_check(&a.position,a.position.side);
                let mut ap = Node::root(a.position,&plain.evaluator.root);
                let mut bp = Node::root(b.position,&traced.evaluator.root);
                let mut ax = None;
                let mut bx = None;
                let av = plain.evaluator.full_detailed_observed(&mut ap,&map,checked,|v| ax=Some(v.pawn_entry_reused));
                let bv = traced.evaluator.full_detailed_observed(&mut bp,&map,checked,|v| bx=Some(v.pawn_entry_reused));
                assert_eq!((av,ap,ax),(bv,bp,bx));
            }
        }
        check::<true>();
        check::<false>();
    }

    #[test]
    fn observation_wraps_draw_static_mate_and_terminal_returns_without_extra_stages() {
        // A repetition admission return has an entry charge, no evaluator,
        // and preserves next-ply killers exactly as the ordinary body does.
        let (mut search,mut node,mut history,entry,parent) = observed_input::<true>(
            "7k/8/8/8/8/8/8/K7 w - - 101 1","a1b1");
        search.learning.killers[2] = [movement("a1","a2"),Move::NONE];
        let mut trace = TestTrace::default();
        let out = search.search_subtree_observed(&mut node,&mut history,entry,Limits::default(),&parent,&mut trace).unwrap();
        assert_eq!((out.score,trace.leaves,trace.nodes[0].stages.len()),(0,1,0));
        assert_eq!(search.learning.killers[2][0],movement("a1","a2"));
        assert!(trace.ordered.is_empty());
        // A wide material position with a very low beta returns from static
        // selection before ordering; all actual fast/full calls remain visible.
        let (mut search,mut node,mut history,mut entry,parent) = observed_input::<true>(
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1","e2e4");
        entry.upper = -9999;
        let mut trace = TestTrace::default();
        let _ = search.search_subtree_observed(&mut node,&mut history,entry,Limits::default(),&parent,&mut trace).unwrap();
        assert_eq!((trace.leaves,trace.nodes[0].stages.len()),(1,1));
        assert_eq!(trace.nodes[0].stages[0].kind,crate::evaluator::StageKind::Fast);
        assert!(trace.ordered.is_empty());
        // Native API permits checked entry even though the standalone tree
        // diagnostic excludes its first child; no-reply mate has no stages.
        let (mut search,mut node,mut history,entry,parent) = observed_input::<true>(
            "7k/8/5KQ1/8/8/8/8/8 w - - 0 1","g6g7");
        let mut trace = TestTrace::default();
        let out = search.search_subtree_observed(&mut node,&mut history,entry,Limits::default(),&parent,&mut trace).unwrap();
        assert_eq!((out.score,trace.leaves,trace.nodes[0].stages.len()),(-9999,1,0));
        assert!(trace.ordered.is_empty());
        // Terminal fast observes a single native call and keeps the aged pair.
        let position = Position::from_fen("7k/8/8/8/8/8/8/K7 w - - 193 1").unwrap();
        let mut search = Quiescence::<true>::new(&position);
        let mut node = search.prepare_root(position);
        let mut history = SearchHistory::new(&position);
        for _ in 0..62 { node=node.null_child();history.push(&node.position,None); }
        let parent = node.retained;
        node=node.null_child();
        history.push(&node.position,None);
        let saved = node.retained;
        let mut trace = TestTrace::default();
        let entry = Entry { ply:63,target:63,iteration_depth:1,lower:-10000,upper:10000,analysis:0,capture_exception:false };
        let _ = search.search_subtree_observed(&mut node,&mut history,entry,Limits::default(),&parent,&mut trace).unwrap();
        assert_eq!((trace.leaves,trace.nodes[0].stages.len()),(1,1));
        assert_eq!(trace.nodes[0].stages[0].kind,crate::evaluator::StageKind::Fast);
        assert_eq!(node.retained,saved);
        assert!(trace.ordered.is_empty());
    }

    #[test]
    fn observed_resource_error_restores_history_and_does_not_invent_returns() {
        let (mut search,mut node,mut history,entry,parent) = observed_input::<true>(
            "r3k3/1Pr5/8/8/8/8/8/4K3 b - - 0 1","c7c8");
        let mut trace = TestTrace::default();
        let stopped = search.search_subtree_observed(&mut node,&mut history,entry,
            Limits { nodes:Some(2) },&parent,&mut trace);
        assert!(matches!(stopped,Err(Stopped::NodeLimit(2))));
        assert_eq!(history.search_ply(),1);
        assert_eq!(search.stats.nodes,2);
        assert_eq!(trace.nodes.len(),2);
        assert!(trace.leaves < trace.nodes.len());
        // The external owner discards this incomplete sink instead of emitting
        // a partial nested trace or treating a stop as a search score.
        assert!(!trace.stack.is_empty());
    }

}
