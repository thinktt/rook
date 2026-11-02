//! Bounded cache-owner, composed-numerical and real-search controls; source only.
use super::*;
use crate::movegen::{self, MoveList};
use crate::cache_peer_worker::with_forced_readiness;

const START: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const MIDDLE: &str = "r3k2r/ppp2ppp/2npbn2/3qp3/3PP3/2N1BN2/PPP2PPP/R2Q1RK1 b kq - 0 10";
const ENDING: &str = "6k1/5pp1/6p1/3P4/8/2N5/5P2/6K1 w - - 0 40";
fn position(fen: &str) -> Position { Position::from_fen(fen).unwrap() }
fn configured<const D: bool>(p: &Position, budget: usize) -> Evaluator<D> {
    let mut e=Evaluator::new(p);
    e.set_threads_with_affinity(budget,||Ok(4)).unwrap();
    e.set_owner_local_inventory(true).unwrap();
    e.set_q_owner_local_inventory(true).unwrap();
    e
}
fn details<const D: bool>(e: &mut Evaluator<D>, n: &mut Node, map: &Influence, checked: bool, fresh: bool) -> (Evaluation,FullDetails) {
    let mut d=None;
    let v=if fresh {e.fresh_detailed_observed(n,map,checked,|x|d=Some(x))}
        else {e.full_detailed_observed(n,map,checked,|x|d=Some(x))};
    (v,d.unwrap())
}
fn equal_cache<const D: bool>(a:&mut Evaluator<D>,b:&mut Evaluator<D>) {
    a.set_threads(1).unwrap(); b.set_threads(1).unwrap();
    assert!(a.pawns.as_ref().unwrap().same_entries(b.pawns.as_ref().unwrap()));
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_components_supplied_maps_current_root_weights_and_diagnostics_match() {
    fn verify<const D:bool>() {
        for root in [position(START),position(MIDDLE)] {
            for zero in [false,true] {
                let (mut a,mut b)=(configured::<D>(&root,1),configured::<D>(&root,4));
                let mut params=Parameters::default();
                params.own=if zero {[0;11]} else {[133,73,151,87,200,121,19,313,207,251,49]};
                params.opponent=if zero {[0;11]} else {[91,128,67,142,80,57,183,47,333,107,229]};
                params.draw=-173; params.average_depth=13;
                a.parameters=params.clone();b.parameters=params;
                a.begin_search(&root);b.begin_search(&root);
                for p in [position(START),position(MIDDLE),position(ENDING)] {
                    for map in [Influence::build(&p),Influence {profiles:[[255;64],[0;64]]}] {
                        for (checked,fresh) in [(false,false),(true,false),(false,true)] {
                            let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
                            assert_eq!(details(&mut a,&mut an,&map,checked,fresh),details(&mut b,&mut bn,&map,checked,fresh));
                            assert_eq!(an,bn);assert_eq!(a.stats,b.stats);
                        }
                    }
                }
                equal_cache(&mut a,&mut b);
            }
        }
    }
    verify::<true>();verify::<false>();
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_zero_identity_group_replacement_and_full_collision_chronology_are_exact() {
    let first=position("7k/6P1/1p1pP3/4pP2/8/2p5/4P3/K7 w - - 0 1");
    let collision=position("7k/8/2p4P/2p5/7P/1p6/p5PP/K7 w - - 0 1");
    assert_eq!(first.pawn,collision.pawn);
    let (mut a,mut b)=(configured::<true>(&first,1),configured::<true>(&first,4));
    let mut zero=first;zero.pawn=0;
    let mut group=first;group.pawn=first.pawn.wrapping_add(128);
    for (p,reused,fresh) in [(zero,true,false),(first,false,false),(collision,true,false),
        (group,false,false),(first,false,false),(collision,false,true),(first,true,false)] {
        let map=Influence::build(&p);
        let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
        let x=details(&mut a,&mut an,&map,false,fresh);let y=details(&mut b,&mut bn,&map,false,fresh);
        assert_eq!(x,y);assert_eq!(x.1.pawn_entry_reused,reused);assert_eq!(an,bn);
    }
    equal_cache(&mut a,&mut b);
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_four_three_one_transfer_and_affinity_caps_preserve_actual_entries() {
    let p=position(MIDDLE);let map=Influence::build(&p);
    let (mut a,mut b)=(configured::<true>(&p,1),configured::<true>(&p,4));
    for (requested,allowed,expected) in [(4,4,4),(4,3,3),(4,2,2),(4,1,1),(99,4,4),(3,4,3),(1,4,1)] {
        b.set_threads_with_affinity(requested,||Ok(allowed)).unwrap();
        assert_eq!((b.requested_threads(),b.configured_threads()),(requested,expected));
        assert_eq!(b.pawns.is_none(),expected==4);
        let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
        assert_eq!(details(&mut a,&mut an,&map,false,false),details(&mut b,&mut bn,&map,false,false));
        assert_eq!(a.stats,b.stats);
    }
    equal_cache(&mut a,&mut b);
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_begin_search_remote_clear_and_fast_no_job_are_exact() {
    let p=position(START);let (mut a,mut b)=(configured::<true>(&p,1),configured::<true>(&p,4));
    for root in [p,position(MIDDLE),p] {
        a.begin_search(&root);b.begin_search(&root);
        let map=Influence::build(&root);
        let mut an=Node::root(root,&a.root);let mut bn=Node::root(root,&b.root);
        let x=details(&mut a,&mut an,&map,false,false);let y=details(&mut b,&mut bn,&map,false,false);
        assert_eq!(x,y);assert!(!y.1.pawn_entry_reused);
        assert_eq!(a.fast(&an,false),b.fast(&bn,false));assert_eq!(a.stats,b.stats);
    }
    let report=b.finish_colors_report().unwrap();
    assert!(report.contains("\"requestEpoch\":3,\"doneEpochs\":[3,3,3]"));
    assert!(report.contains("\"cacheRecovered\":true"));
    equal_cache(&mut a,&mut b);
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_startup_failure_leaves_live_prior_mode_and_actual_cache() {
    let p=position(MIDDLE);let map=Influence::build(&p);
    let (mut a,mut b)=(configured::<true>(&p,1),configured::<true>(&p,3));
    let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
    assert_eq!(a.full(&mut an,&map,false),b.full(&mut bn,&map,false));
    crate::cache_peer_worker::fail_next_start();
    assert!(b.set_threads_with_affinity(4,||Ok(4)).is_err());
    assert_eq!(b.configured_threads(),3);assert!(b.pawns.is_some());
    assert_eq!(details(&mut a,&mut an,&map,false,false),details(&mut b,&mut bn,&map,false,false));
    equal_cache(&mut a,&mut b);
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_owner_unwind_abandons_output_without_undoing_completed_selection() {
    let p=position(MIDDLE);let map=Influence::build(&p);
    let (mut a,mut b)=(configured::<true>(&p,1),configured::<true>(&p,4));
    let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
    a.full(&mut an,&map,false);
    let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        with_forced_readiness(false,||b.full_impl_prepare::<false,true,_,_,_>(
            &mut bn,&map,false,|_|{},|_|{},true,true,|_|panic!("owner inventory unwind")))
    }));
    assert!(result.is_err());assert!(b.cache_peer_worker.as_ref().unwrap().is_parked());
    assert_eq!(details(&mut a,&mut an,&map,false,false).0,details(&mut b,&mut bn,&map,false,false).0);
    // Scalar stats were abandoned, but native cache authority was not.
    equal_cache(&mut a,&mut b);
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_existing_ordinary_and_q_inventory_rows_preserve_exact_generation() {
    for p in [position(START),position(ENDING)] {
        let (mut a,mut b)=(configured::<false>(&p,1),configured::<false>(&p,4));
        let map=Influence::build(&p);let mut expected=MoveList::new();movegen::generate_legal(&p,&mut expected);
        let mut actual=MoveList::new();let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
        let value=a.full(&mut an,&map,false);
        let (other,prepared)=with_forced_readiness(false,||b.full_ordinary_inventory(&mut bn,&map,false,true,&mut actual));
        assert!(prepared);assert_eq!(value,other);assert_eq!(an,bn);assert_eq!(actual.as_slice(),expected.as_slice());
        let mut expected=MoveList::new();crate::tactical::generate_for_search(&p,&mut expected,true);
        let mut actual=MoveList::new();let mut an=Node::root(p,&a.root);let mut bn=Node::root(p,&b.root);
        let (mut am,mut bm)=(Some(map),Some(map));
        let value=a.select_noncheck_for_search(&mut an,-10000,10000,true,&mut am,true);
        let (other,prepared)=with_forced_readiness(false,||b.select_noncheck_q_inventory(&mut bn,-10000,10000,true,&mut bm,true,true,&mut actual));
        assert!(prepared);assert_eq!(value,other);assert_eq!(an,bn);assert_eq!(actual.as_slice(),expected.as_slice());
        equal_cache(&mut a,&mut b);
    }
}

#[cfg(not(feature="branch-transactions"))]
#[test]
fn cache_peer_actual_search_one_three_four_preserves_n_r_order_and_stop_cleanup() {
    use crate::{engine::Search,history::SearchHistory,quiescence::Limits};
    fn run<const D:bool>(budget:usize,limit:Option<u64>)->(String,crate::quiescence::Work) {
        let p=position(MIDDLE);let mut s=Search::<D>::new(&p);s.config.tts_bytes=65536;
        s.evaluator.set_threads_with_affinity(budget,||Ok(4)).unwrap();
        s.evaluator.set_owner_local_inventory(true).unwrap();s.evaluator.set_q_owner_local_inventory(true).unwrap();s.set_tt_prefetch(true);
        let mut h=SearchHistory::new(&p);let mut scores=Vec::new();
        let result=s.run_seeded_iterations(p,&mut h,2,Limits {nodes:limit},0x10203040,7,|x|scores.push(x));
        assert_eq!(h.search_ply(),0);
        if budget==4 {assert!(s.evaluator.cache_peer_worker.as_ref().unwrap().is_parked());}
        let outcome=match result {
            Ok(ref out) => {
                let iterations:Vec<_>=out.iterations.iter().map(|x|(x.depth,&x.candidates,&x.steps,x.score,&x.pv,x.work)).collect();
                format!("{:?}",(&out.initial_candidates,out.score,&out.pv,out.work,out.stats,out.evaluations,iterations))
            }
            Err(ref error) => format!("error:{error:?}"),
        };
        // Integer Debug snapshots preserve ordered candidates/PV/steps and exact
        // stats; Work is additionally compared as its concrete unrounded type.
        (format!("{outcome}:{scores:?}:{:?}:{:?}",s.stats,s.evaluator.stats),s.work())
    }
    for limit in [None,Some(0),Some(25)] {
        let a=run::<true>(1,limit);assert_eq!(a,run::<true>(3,limit));assert_eq!(a,run::<true>(4,limit));
        let a=run::<false>(1,limit);assert_eq!(a,run::<false>(3,limit));assert_eq!(a,run::<false>(4,limit));
    }
}

#[test]
fn cache_peer_terminal_poison_blocks_fast_full_reset_and_reconfiguration() {
    let p=position(START);let map=Influence::build(&p);let mut e=Evaluator::<false>::new(&p);
    let mut n=Node::root(p,&e.root);e.pawns=None;e.pawn_poisoned=true;
    assert!(e.set_threads_with_affinity(1,||Ok(4)).is_err());
    assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||e.fast(&n,false))).is_err());
    assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||e.full(&mut n,&map,false))).is_err());
    assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(||e.begin_search(&p))).is_err());
}

#[cfg(feature="branch-transactions")]
#[test]
fn cache_peer_branch_journal_admission_rejects_before_mutation() {
    let p=position(START);let mut e=Evaluator::<true>::new(&p);
    e.set_threads_with_affinity(3,||Ok(4)).unwrap();
    let before=e.pawns.as_ref().unwrap().research_clone();
    assert!(e.set_threads_with_affinity(4,||Ok(4)).is_err());
    assert_eq!(e.configured_threads(),3);assert!(!e.pawn_poisoned);
    assert!(e.pawns.as_ref().unwrap().research_eq(&before));
}

#[cfg(all(feature="child-preparation",not(feature="branch-transactions")))]
#[test]
fn cache_peer_child_preparation_exclusions_remain_bidirectional() {
    let p=position(START);let mut e=Evaluator::<false>::new(&p);
    e.set_child_preparation_budget(2).unwrap();
    assert!(e.set_threads_with_affinity(4,||Ok(4)).is_err());
    e.finish_child_preparation().unwrap();e.set_threads_with_affinity(4,||Ok(4)).unwrap();
    assert!(e.set_child_preparation_budget(2).is_err());
    e.set_threads(1).unwrap();
}
