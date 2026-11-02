//! Search-wide ownership shared by ordinary and tactical recursion.
use crate::evaluator::Evaluator;
use crate::history::SearchHistory;
use crate::host::{Host, NoHost};
use crate::movegen::{MoveList, MOVE_CAPACITY};
use crate::ordinary_policy::Learning;
use crate::position::Position;
use crate::quiescence::{Limits, Outcome, Stats, Stopped, Work};
use crate::remembered::RememberedTable;
use crate::tactical::OrderingScratch;
use crate::types::Move;

pub(crate) const PLIES: usize = 64;

#[cfg(test)]
mod tt_prefetch_tests {
    use super::*;
    struct AlternateHost;
    impl Host for AlternateHost { const ACTIVE: bool = false; }

    #[test]
    fn tt_prefetch_option_survives_host_conversion_and_table_replacement() {
        let position = Position::from_fen("7k/8/8/8/8/8/8/7K w - - 0 1").unwrap();
        let mut search = Search::<false>::new(&position);
        assert!(!search.tt_prefetch);
        search.set_tt_prefetch(true);
        search.config.tts_bytes = 96;
        search.ensure_table().unwrap();
        let (mut active, _) = search.map_host(AlternateHost);
        assert!(active.tt_prefetch);
        active.config.tts_bytes = 144;
        active.ensure_table().unwrap();
        assert_eq!(active.remembered.as_ref().unwrap().group_count(), 3);
        assert!(active.tt_prefetch);
        let (mut saved, _) = active.map_host(NoHost);
        assert!(saved.tt_prefetch);
        saved.set_tt_prefetch(false);
        saved.config.tts_bytes = 96;
        saved.ensure_table().unwrap();
        assert!(!saved.tt_prefetch);
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Config {
    pub selectivity: i32,
    pub maximum_depth: usize,
    pub analysis: i32,
    pub tts_bytes: usize,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            selectivity: 14,
            maximum_depth: 99,
            analysis: 0,
            tts_bytes: 67_108_864,
        }
    }
}

pub struct Search<const DIAGNOSTICS: bool = true, H: Host = NoHost> {
    pub evaluator: Evaluator<DIAGNOSTICS>,
    pub config: Config,
    pub(crate) candidates: Box<[MoveList]>,
    pub(crate) extension_flags: Box<[[u8; MOVE_CAPACITY]]>,
    pub(crate) ordering: OrderingScratch,
    pub(crate) learning: Learning,
    pub(crate) remembered: Option<RememberedTable>,
    table_bytes: usize,
    // Private physical-only experiment, disabled for every default/public caller.
    pub(crate) tt_prefetch: bool,
    #[cfg(test)]
    pub(crate) tt_prefetch_test_calls: usize,
    // Valid only inside a guarded owned-root call; never a Node certificate.
    coherent_geometry: bool,
    pub(crate) pv: [[Move; PLIES]; PLIES],
    pub(crate) pv_len: [usize; PLIES],
    pub(crate) stats: Stats,
    pub(crate) limits: Limits,
    pub(crate) timing: Option<crate::timed::Clock>,
    pub(crate) host: H,
    pub(crate) control: Option<crate::host::Control>,
}

/// Only this module can construct the facade or use the enclosing callback.
/// Fixed forwarders call audited bodies; none replaces or configures a worker.
/// There is deliberately no Deref, receiver accessor or reference return.
struct ActiveSearch<'a, const D: bool, H: Host> {
    search: &'a mut Search<D, H>,
}

impl<const D: bool, H: Host> ActiveSearch<'_, D, H> {
    fn iterations<const SEEDED: bool, F: FnMut(i32)>(
        self, position: Position, history: &mut SearchHistory, completed: u8,
        limits: Limits, seed: u32, randomness: u32, observe_raw: F,
    ) -> Result<crate::ordinary::Outcome, crate::ordinary::Error> {
        self.search.run_iterations_body::<SEEDED, F>(
            position, history, completed, limits, seed, randomness, observe_raw,
        )
    }

    fn timed<const ALLOW_IIO: bool>(
        self, position: Position, history: &mut SearchHistory,
        controls: crate::timed::Controls, limits: Limits,
    ) -> Result<crate::timed::Outcome, crate::ordinary::Error> {
        self.search.run_work_timed_inner::<ALLOW_IIO>(position, history, controls, limits)
    }

    fn prepare_root(self, position: Position) -> crate::evaluator::Node {
        self.search.prepare_root_body(position)
    }

    fn subtree(self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, limits: Limits,
    ) -> Result<Outcome, Stopped> {
        self.search.search_subtree_body(node, history, entry, limits)
    }

    fn subtree_observed<O: crate::quiescence::Observer>(
        self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, limits: Limits,
        parent: &crate::evaluator::Retained, observer: &mut O,
    ) -> Result<Outcome, Stopped> {
        self.search.search_subtree_observed_body(node, history, entry, limits, parent, observer)
    }

    #[cfg(test)]
    fn ordinary_visit(self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        request: crate::ordinary::Request, predecessor: crate::ordinary::Predecessor<'_>,
    ) -> Result<i32, Stopped> {
        self.search.visit_ordinary(node, history, request, predecessor)
    }

    #[cfg(test)]
    fn q_visit(self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, checked: Option<bool>, replies: bool,
    ) -> Result<i32, Stopped> {
        self.search.visit_q(node, history, entry, checked, replies)
    }

    #[cfg(test)]
    fn q_visit_observed<O: crate::quiescence::Observer>(
        self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, checked: Option<bool>, replies: bool,
        parent: O::Parent, observer: &mut O,
    ) -> Result<i32, Stopped> {
        self.search.test_visit_q_observed_body(node, history, entry, checked, replies, parent, observer)
    }

    fn continue_subtree(self, node: &mut crate::evaluator::Node,
        history: &mut SearchHistory, entry: crate::quiescence::Entry,
    ) -> Result<Outcome, Stopped> {
        self.search.continue_subtree_body(node, history, entry)
    }
}

impl<const D: bool> ActiveSearch<'_, D, NoHost> {
    fn first_iteration(self, position: Position, history: &mut SearchHistory, limits: Limits)
        -> Result<crate::first_iteration::Outcome, crate::first_iteration::Error> {
        crate::first_iteration::run_inner(self.search, position, history, limits)
    }
}

impl<const DIAGNOSTICS: bool> Search<DIAGNOSTICS, NoHost> {
    #[cfg(feature = "branch-transactions")]
    pub(crate) fn research_clone(&self) -> Self {
        assert!(self.timing.is_none() && self.limits.nodes.is_none() && self.control.is_none());
        Self {
            evaluator: self.evaluator.research_clone(),
            config: self.config,
            candidates: self.candidates.clone(),
            extension_flags: self.extension_flags.clone(),
            // Sorting writes its scratch before reading it. It is not shared
            // search state and need not preserve unused bytes from an earlier call.
            ordering: OrderingScratch::new(),
            learning: self.learning.research_clone(),
            remembered: self
                .remembered
                .as_ref()
                .map(RememberedTable::research_clone),
            table_bytes: self.table_bytes,
            tt_prefetch: self.tt_prefetch,
            #[cfg(test)]
            tt_prefetch_test_calls: self.tt_prefetch_test_calls,
            coherent_geometry: self.coherent_geometry,
            pv: self.pv,
            pv_len: self.pv_len,
            stats: self.stats,
            limits: self.limits,
            timing: None,
            host: NoHost,
            control: None,
        }
    }

    #[cfg(feature = "branch-transactions")]
    pub(crate) fn research_attach_sink(&mut self, sink: Option<crate::branch_journal::Sink>) {
        self.learning.attach_sink(sink.clone());
        self.evaluator.research_attach_sink(sink.clone());
        if let Some(table) = &mut self.remembered {
            table.attach_sink(sink);
        }
    }

    /// Relevant persistent state and the selected root child's output PV.
    /// Deeper PV rows, generated lists and extension/ordering arrays are private
    /// recursive scratch: a fresh entry initializes them before consumption.
    #[cfg(feature = "branch-transactions")]
    pub(crate) fn research_eq(&self, other: &Self) -> bool {
        self.stats == other.stats
            && self.evaluator.research_eq(&other.evaluator)
            && self.learning.research_eq(&other.learning)
            && (match (&self.remembered, &other.remembered) {
                (Some(a), Some(b)) => a.research_eq(b),
                (None, None) => true,
                _ => false,
            })
            && self.pv[1][..self.pv_len[1]] == other.pv[1][..other.pv_len[1]]
    }

    #[cfg(feature = "branch-transactions")]
    pub(crate) fn research_bytes(&self) -> usize {
        // Embedded evaluator, pawn and learning storage are already in Self.
        std::mem::size_of::<Self>()
            + self.candidates.len() * std::mem::size_of::<MoveList>()
            + self.extension_flags.len() * std::mem::size_of::<[u8; MOVE_CAPACITY]>()
            + self
                .remembered
                .as_ref()
                .map_or(0, |table| table.research_bytes() - std::mem::size_of::<RememberedTable>())
    }

    pub(crate) fn first_iteration_activated(&mut self, position: Position,
        history: &mut SearchHistory, limits: Limits,
    ) -> Result<crate::first_iteration::Outcome, crate::first_iteration::Error> {
        self.with_full_activation(|active| active.first_iteration(position, history, limits))
    }

    pub fn new(root: &Position) -> Self {
        Self {
            evaluator: Evaluator::new(root),
            config: Config::default(),
            candidates: (0..PLIES).map(|_| MoveList::new()).collect(),
            extension_flags: vec![[0; MOVE_CAPACITY]; PLIES].into_boxed_slice(),
            ordering: OrderingScratch::new(),
            learning: Learning::default(),
            remembered: None,
            table_bytes: 0,
            tt_prefetch: false,
            #[cfg(test)]
            tt_prefetch_test_calls: 0,
            coherent_geometry: false,
            pv: [[Move::NONE; PLIES]; PLIES],
            pv_len: [0; PLIES],
            stats: Stats::default(),
            limits: Limits::default(),
            timing: None,
            host: NoHost,
            control: None,
        }
    }
}

impl<const DIAGNOSTICS: bool, H: Host> Search<DIAGNOSTICS, H> {
    fn with_full_activation<R>(
        &mut self, operation: impl for<'a> FnOnce(ActiveSearch<'a, DIAGNOSTICS, H>) -> R,
    ) -> R {
        self.with_full_activation_cleanup(false, operation)
    }

    fn with_full_activation_cleanup<R>(
        &mut self, clear_timing: bool,
        operation: impl for<'a> FnOnce(ActiveSearch<'a, DIAGNOSTICS, H>) -> R,
    ) -> R {
        let mut checkpoint = self.evaluator.full_activation_checkpoint();
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            // Opening is protected too: even partially awakened readers are
            // restored through this same original Search after a panic/error.
            self.evaluator.open_full_activation(&mut checkpoint)
                .unwrap_or_else(|error| panic!("FULL worker activation failed: {error}"));
            operation(ActiveSearch { search: self })
        }));
        self.clear_geometry_permission();
        // Timed normal/error returns retire timing before closing the worker,
        // preserving the original public entry's cleanup order.
        if clear_timing && result.is_ok() { self.timing = None; }
        let cleanup = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            self.evaluator.restore_full_activation(checkpoint)
        }));
        crate::evaluator::finish_activation(result, cleanup)
    }

    pub(crate) fn run_iterations_activated<const SEEDED: bool, F: FnMut(i32)>(
        &mut self, position: Position, history: &mut SearchHistory, completed: u8,
        limits: Limits, seed: u32, randomness: u32, observe_raw: F,
    ) -> Result<crate::ordinary::Outcome, crate::ordinary::Error> {
        self.clear_geometry_permission();
        self.with_full_activation(|active| active.iterations::<SEEDED, F>(
            position, history, completed, limits, seed, randomness, observe_raw,
        ))
    }

    pub(crate) fn run_work_timed_activated<const ALLOW_IIO: bool>(
        &mut self, position: Position, history: &mut SearchHistory,
        controls: crate::timed::Controls, limits: Limits,
    ) -> Result<crate::timed::Outcome, crate::ordinary::Error> {
        self.clear_geometry_permission();
        self.with_full_activation_cleanup(true, |active| active.timed::<ALLOW_IIO>(
            position, history, controls, limits,
        ))
    }

    pub(crate) fn prepare_root_activated(&mut self, position: Position) -> crate::evaluator::Node {
        self.with_full_activation(|active| active.prepare_root(position))
    }

    pub(crate) fn search_subtree_activated(&mut self, node: &mut crate::evaluator::Node,
        history: &mut SearchHistory, entry: crate::quiescence::Entry, limits: Limits,
    ) -> Result<Outcome, Stopped> {
        self.with_full_activation(|active| active.subtree(node, history, entry, limits))
    }

    pub(crate) fn search_subtree_observed_activated<O: crate::quiescence::Observer>(
        &mut self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, limits: Limits,
        parent: &crate::evaluator::Retained, observer: &mut O,
    ) -> Result<Outcome, Stopped> {
        self.with_full_activation(|active| active.subtree_observed(
            node, history, entry, limits, parent, observer,
        ))
    }

    pub(crate) fn continue_subtree_activated(&mut self, node: &mut crate::evaluator::Node,
        history: &mut SearchHistory, entry: crate::quiescence::Entry,
    ) -> Result<Outcome, Stopped> {
        self.with_full_activation(|active| active.continue_subtree(node, history, entry))
    }

    // Fixed test entry forwards preserve internal ordinary/Q demand controls
    // without reintroducing a generic mutable-receiver or independent close API.
    #[cfg(test)]
    pub(crate) fn test_visit_ordinary_activated(&mut self, node: &mut crate::evaluator::Node,
        history: &mut SearchHistory, request: crate::ordinary::Request,
        predecessor: crate::ordinary::Predecessor<'_>,
    ) -> Result<i32, Stopped> {
        self.with_full_activation(|active| active.ordinary_visit(node, history, request, predecessor))
    }

    #[cfg(test)]
    pub(crate) fn test_visit_q_activated(&mut self, node: &mut crate::evaluator::Node,
        history: &mut SearchHistory, entry: crate::quiescence::Entry,
        checked: Option<bool>, replies: bool,
    ) -> Result<i32, Stopped> {
        self.with_full_activation(|active| active.q_visit(node, history, entry, checked, replies))
    }

    #[cfg(test)]
    pub(crate) fn test_visit_q_observed_activated<O: crate::quiescence::Observer>(
        &mut self, node: &mut crate::evaluator::Node, history: &mut SearchHistory,
        entry: crate::quiescence::Entry, checked: Option<bool>, replies: bool,
        parent: O::Parent, observer: &mut O,
    ) -> Result<i32, Stopped> {
        self.with_full_activation(|active| active.q_visit_observed(
            node, history, entry, checked, replies, parent, observer,
        ))
    }

    /// Positive total request; the research capacity is at most three.
    pub fn set_threads(&mut self, requested: usize) -> Result<(), String> {
        self.evaluator.set_threads(requested)
    }

    pub fn requested_threads(&self) -> usize { self.evaluator.requested_threads() }

    pub fn configured_threads(&self) -> usize { self.evaluator.configured_threads() }

    /// Default-off physical-only research option; no table value is inspected.
    #[doc(hidden)]
    pub fn set_tt_prefetch(&mut self, enabled: bool) { self.tt_prefetch = enabled; }

    /// Transfer reusable storage; changing a host neither clones nor allocates search buffers.
    pub fn map_host<N: Host>(self, host: N) -> (Search<DIAGNOSTICS, N>, H) {
        let Self {
            evaluator,
            config,
            candidates,
            extension_flags,
            ordering,
            learning,
            remembered,
            table_bytes,
            tt_prefetch,
            #[cfg(test)]
            tt_prefetch_test_calls,
            coherent_geometry: _,
            pv,
            pv_len,
            stats,
            limits,
            timing,
            host: previous,
            control,
        } = self;
        (
            Search {
                evaluator,
                config,
                candidates,
                extension_flags,
                ordering,
                learning,
                remembered,
                table_bytes,
                tt_prefetch,
                #[cfg(test)]
                tt_prefetch_test_calls,
                coherent_geometry: false,
                pv,
                pv_len,
                stats,
                limits,
                timing,
                host,
                control,
            },
            previous,
        )
    }

    pub(crate) fn clear_geometry_permission(&mut self) {
        self.coherent_geometry = false;
    }

    pub(crate) fn bind_geometry_permission(&mut self, position: &Position) {
        self.coherent_geometry = position.validate().is_ok();
    }

    #[inline]
    pub(crate) fn geometry_permission(&self) -> bool {
        self.coherent_geometry
    }

    pub(crate) fn ensure_table(&mut self) -> Result<(), String> {
        if self.remembered.is_none() || self.table_bytes != self.config.tts_bytes {
            self.remembered = Some(RememberedTable::from_tts(self.config.tts_bytes)?);
            self.table_bytes = self.config.tts_bytes;
        }
        Ok(())
    }

    pub fn work(&self) -> Work {
        Work {
            charged_search_units: self.stats.nodes,
            charged_relation_queries: self.evaluator.stats.relation_queries,
        }
    }

    pub(crate) fn charge_node(&mut self, history: &SearchHistory) -> Result<(), Stopped> {
        if crate::work_clock::charge_search_unit(&mut self.stats.nodes,self.limits.nodes)? {
            let work = self.work();
            self.work_poll(history, work)?;
        }
        Ok(())
    }

    pub(crate) fn outcome(&self, ply: usize, score: i32) -> Outcome {
        Outcome {
            score,
            pv: self.pv[ply][..self.pv_len[ply]].to_vec(),
            work: self.work(),
            stats: self.stats,
            evaluations: self.evaluator.stats,
        }
    }

    pub(crate) fn replace_pv(&mut self, ply: usize, movement: Move) {
        let child_len = self.pv_len[ply + 1];
        let (parents, children) = self.pv.split_at_mut(ply + 1);
        parents[ply][0] = movement;
        parents[ply][1..1 + child_len].copy_from_slice(&children[0][..child_len]);
        self.pv_len[ply] = child_len + 1;
    }
}

#[cfg(test)]
#[path = "engine/geometry_tests.rs"]
mod geometry_tests;
