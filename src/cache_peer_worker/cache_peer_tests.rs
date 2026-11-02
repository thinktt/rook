use super::*;
use crate::pawn_structure::PawnCache;
use std::sync::mpsc;

const ROOT: &str = "r3k2r/pp1n1p2/2b1q1p1/3pP3/2BN1P2/1Q3N2/PP4PP/R3K2R w KQkq - 0 1";
fn fixture() -> (Position, Influence, PawnRequest) {
    let p = Position::from_fen(ROOT).unwrap();
    let m = Influence::build(&p);
    let req = PawnRequest { fresh: false, phase: p.phase(), material: 41,
        structure_weights: [1331, 719], progress_weights: [811, 1717] };
    (p, m, req)
}
fn worker() -> CachePeerWorker {
    let mut w = CachePeerWorker::start().unwrap();
    w.install_cache(&mut Some(PawnCache::new().into_core())).unwrap();
    w.activate().unwrap();
    w
}
fn dispatch(w: &mut CachePeerWorker) -> DispatchToken {
    let (p, m, req) = fixture();
    w.dispatch(&p, &m, req.material, [1771, 333], [919, 2111], req).unwrap()
}
fn block(gate: &Mutex<TestGate>) { gate.lock().unwrap().blocked = true; }
fn entered(shared: &Shared, gate: &Mutex<TestGate>) {
    let mut g = gate.lock().unwrap();
    while !g.entered { g = shared.tests.wake.wait(g).unwrap(); }
}
fn release(shared: &Shared, gate: &Mutex<TestGate>) {
    gate.lock().unwrap().blocked = false;
    shared.tests.wake.notify_all();
}
fn settled(shared: &Shared, generation: u64) {
    while !all_done(shared, generation) && !terminal(shared) { thread::yield_now(); }
}

#[test]
fn cache_peer_startup_failure_precedes_actual_cache_transfer() {
    fn send<T: Send>() {} send::<PawnCacheCore>();
    assert_eq!(std::mem::size_of::<PawnCacheCore>(),8192);
    let (p,m,_) = fixture();
    let mut cache = PawnCache::new();
    cache.select(&p,&m);
    for side in 0..3 {
        for startup in [Startup { fail_spawn: Some(side), ..Startup::default() },
            Startup { fail_entry: Some(side), ..Startup::default() },
            Startup { panic_entry: Some(side), ..Startup::default() }] {
            assert!(CachePeerWorker::start_with(startup).is_err());
            assert!(cache.select(&p,&m).reused);
        }
    }
}

#[test]
fn cache_peer_rejected_install_recovers_deposited_actual_core() {
    let (p,m,_) = fixture();
    let mut cache = PawnCache::new();
    cache.select(&p,&m);
    let mut core = Some(cache.into_core());
    let mut w = CachePeerWorker::start().unwrap();
    w.shutdown().unwrap();
    assert!(w.install_cache(&mut core).is_err());
    assert!(w.take_joined_cache().unwrap().select(&p,&m).reused);
}

#[test]
fn cache_peer_color_hint_cannot_retire_pending_pawn_or_reuse_packet() {
    let mut w = worker();
    block(&w.shared.tests.in_input[2]);
    let token = dispatch(&mut w);
    entered(&w.shared,&w.shared.tests.in_input[2]);
    while !both_done(&w.shared,token.generation) { thread::yield_now(); }
    assert!(w.is_complete_now(token).unwrap());
    assert!(!all_done(&w.shared,token.generation));
    let shared = Arc::clone(&w.shared);
    let (tx,rx) = mpsc::channel();
    let join = thread::spawn(move || { let result=w.complete(); tx.send(()).unwrap(); (w,result) });
    while shared.tests.registrations.load(Ordering::SeqCst)==0 { thread::yield_now(); }
    assert!(rx.try_recv().is_err());
    // Spurious early wake must re-register and retain actual ALL3 predicate.
    shared.waits.completed.notify_all();
    release(&shared,&shared.tests.in_input[2]);
    let (mut w,result) = join.join().unwrap();
    assert!(!result.unwrap().1.reused);
    dispatch(&mut w);
    assert!(w.complete().unwrap().1.reused);
    w.shutdown().unwrap();
    assert!(w.take_joined_cache().is_some());
}

#[test]
fn cache_peer_abandoned_completed_output_preserves_cache_selection() {
    let mut w = worker();
    let token=dispatch(&mut w);
    settled(&w.shared,token.generation);
    w.restore_activation(0).unwrap();
    assert!(w.is_parked());
    w.activate().unwrap();
    dispatch(&mut w);
    assert!(w.complete().unwrap().1.reused);
    w.shutdown().unwrap();
    let (p,m,_)=fixture();
    assert!(w.take_joined_cache().unwrap().select(&p,&m).reused);
}

#[test]
fn cache_peer_reset_ack_clears_entries_and_restores_nested_depth() {
    let mut w=worker();
    w.activate().unwrap();
    dispatch(&mut w); assert!(!w.complete().unwrap().1.reused);
    dispatch(&mut w); assert!(w.complete().unwrap().1.reused);
    w.reset_cache().unwrap();
    assert_eq!(w.activation_depth(),2);
    dispatch(&mut w); assert!(!w.complete().unwrap().1.reused);
    w.shutdown().unwrap();
    assert!(w.take_joined_cache().is_some());
}

#[test]
fn cache_peer_post_selection_panic_preserves_core_and_terminal_close_is_idempotent() {
    let mut w=worker(); w.activate().unwrap();
    w.shared.tests.in_input[2].lock().unwrap().panic=true;
    dispatch(&mut w);
    assert!(w.complete().is_err());
    assert!(w.restore_activation(1).is_err());
    w.restore_activation(2).unwrap();
    w.restore_activation(0).unwrap();
    assert_eq!(w.activation_depth(),0);
    assert!(w.threads.iter().all(Option::is_none));
    let (p,m,_)=fixture();
    assert!(w.take_joined_cache().unwrap().select(&p,&m).reused);
}

#[test]
fn cache_peer_color_failure_does_not_retire_held_pawn_input() {
    let mut w=worker();
    block(&w.shared.tests.in_input[2]);
    block(&w.shared.tests.input[0]);
    w.shared.tests.input[0].lock().unwrap().fail=true;
    dispatch(&mut w);
    entered(&w.shared,&w.shared.tests.in_input[2]);
    entered(&w.shared,&w.shared.tests.input[0]);
    release(&w.shared,&w.shared.tests.input[0]);
    while !terminal(&w.shared) { thread::yield_now(); }
    let shared=Arc::clone(&w.shared);
    let (tx,rx)=mpsc::channel();
    let join=thread::spawn(move || { let result=w.shutdown(); tx.send(()).unwrap(); (w,result) });
    assert!(rx.try_recv().is_err());
    assert_eq!(shared.lifecycle.readers[2].state.load(Ordering::Acquire),IDLE);
    release(&shared,&shared.tests.in_input[2]);
    let (mut w,result)=join.join().unwrap();
    assert!(result.is_err());
    assert!(all_terminal(&shared));
    let (p,m,_)=fixture();
    assert!(w.take_joined_cache().unwrap().select(&p,&m).reused);
}

#[test]
fn cache_peer_epoch_exhaustion_joins_and_returns_actual_core() {
    let mut w=worker(); dispatch(&mut w); w.complete().unwrap();
    w.owner.generation=u64::MAX;
    let (p,m,req)=fixture();
    assert!(w.dispatch(&p,&m,req.material,[1024;2],[1024;2],req).is_err());
    assert!(w.threads.iter().all(Option::is_none));
    assert!(w.take_joined_cache().unwrap().select(&p,&m).reused);
}
