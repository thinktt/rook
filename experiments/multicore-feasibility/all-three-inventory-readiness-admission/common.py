"""Unfrozen all-three readiness admission; source/test/preflight inputs unbound."""
from pathlib import Path
LAZY=Path(__file__).resolve().parent.parent/'lazy-low-partition-admission'
exec(compile((LAZY/'common.py').read_text(),str(LAZY/'common.py'),'exec'))
SOURCE=FEAS/'all-three-inventory-readiness'
READY=SOURCE/'source-ready.json';READY_SHA='ec185a6878dd6ca97080e92ecc85519d4ddbfa63ff29c360e0049f3e04548edc'
SOURCE_ROOT=RAW/'workspaces/all-three-inventory-readiness-20261103-01'
REVIEW=SOURCE/'authority-proof.md';PARENT_REVIEW=SOURCE/'parent-source-review.md'
PARENT_REVIEW_SHA='d581d31cb91f9dd261c021df93b872b365038caf6bb998703dbb408829370453'
EXPECTED_CHANGED=['src/cache_peer_worker.rs', 'src/cache_peer_worker/cache_peer_tests.rs', 'src/evaluator.rs']
DEFAULT_GROUPS=[
    {
        "name": "cache-peer-worker",
        "selector": "cache_peer_worker::cache_peer_tests::",
        "features": [],
        "expectedTests": [
            "cache_peer_worker::cache_peer_tests::cache_peer_startup_failure_precedes_actual_cache_transfer",
            "cache_peer_worker::cache_peer_tests::cache_peer_rejected_install_recovers_deposited_actual_core",
            "cache_peer_worker::cache_peer_tests::cache_peer_all_three_hint_cannot_retire_pending_pawn_or_reuse_packet",
            "cache_peer_worker::cache_peer_tests::cache_peer_abandoned_completed_output_preserves_cache_selection",
            "cache_peer_worker::cache_peer_tests::cache_peer_reset_ack_clears_entries_and_restores_nested_depth",
            "cache_peer_worker::cache_peer_tests::cache_peer_post_selection_panic_preserves_core_and_terminal_close_is_idempotent",
            "cache_peer_worker::cache_peer_tests::cache_peer_color_failure_does_not_retire_held_pawn_input",
            "cache_peer_worker::cache_peer_tests::cache_peer_epoch_exhaustion_joins_and_returns_actual_core",
            "cache_peer_worker::cache_peer_tests::cache_peer_all_three_hint_validates_real_current_stale_and_terminal_epochs"
        ]
    },
    {
        "name": "cache-peer-evaluator",
        "selector": "evaluator::cache_peer_tests::",
        "features": [],
        "expectedTests": [
            "evaluator::cache_peer_tests::cache_peer_components_supplied_maps_current_root_weights_and_diagnostics_match",
            "evaluator::cache_peer_tests::cache_peer_zero_identity_group_replacement_and_full_collision_chronology_are_exact",
            "evaluator::cache_peer_tests::cache_peer_four_three_one_transfer_and_affinity_caps_preserve_actual_entries",
            "evaluator::cache_peer_tests::cache_peer_begin_search_remote_clear_and_fast_no_job_are_exact",
            "evaluator::cache_peer_tests::cache_peer_startup_failure_leaves_live_prior_mode_and_actual_cache",
            "evaluator::cache_peer_tests::cache_peer_owner_unwind_abandons_output_without_undoing_completed_selection",
            "evaluator::cache_peer_tests::cache_peer_existing_ordinary_and_q_inventory_rows_preserve_exact_generation",
            "evaluator::cache_peer_tests::cache_peer_actual_search_one_three_four_preserves_n_r_order_and_stop_cleanup",
            "evaluator::cache_peer_tests::cache_peer_terminal_poison_blocks_fast_full_reset_and_reconfiguration"
        ]
    }
]
LOWERING_SPANS=[('hint','src/cache_peer_worker.rs','pub(crate) fn is_complete_now('),('completion','src/cache_peer_worker.rs','pub(crate) fn complete('),('all-three-predicate','src/cache_peer_worker.rs','fn all_done('),('owner-hook','src/evaluator.rs','fn cache_peer_prefix<')]
EXCLUSIVE_PREFLIGHT=RAW/'all-three-inventory-readiness-admission-preflight-20261103-01.json'
EXCLUSIVE_PREFLIGHT_SHA='33f284e1b292141b4dbeb8715dcc7de45c680d1decc7abaac6f1780d92d4288a'
SOURCE_IDENTITY='source-ready:'+READY_SHA
def source():
    assert all(x is not None for x in [READY,READY_SHA,SOURCE_ROOT,REVIEW,PARENT_REVIEW,EXPECTED_CHANGED]),'source/proof identities unbound'
    assert sha(READY)==READY_SHA;r=read(READY);assert Path(r['sourceRoot'])==SOURCE_ROOT
    assert sha(PARENT_REVIEW)==PARENT_REVIEW_SHA
    for key in ['sourcePatch','sourcePlan','authorityProof','adviserMemo']:assert sha(r[key]['path'])==r[key]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW
    if 'sourceMaps' in r:
        m=r['sourceMaps'];assert sha(m['path'])==m['sha256'];maps=read(m['path']);before,after=maps['baseline'],maps['candidate']
    else:before,after=r['sourceBefore'],r['sourceAfter']
    assert len(before)==len(after)==76 and set(before)==set(after)
    assert BUILD.source_snapshot(SOURCE_ROOT)==after and BUILD.source_snapshot(Path(r['baselineRoot']))==before
    assert sorted(n for n in before if before[n]!=after[n])==sorted(EXPECTED_CHANGED) and len(EXPECTED_CHANGED)==3
    assert r['baselineSourceReady']['sha256']=='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256'] and read(r['baselineSourceReady']['path'])['sourceAfter']==before
    return dict(r,sourceBefore=before,sourceAfter=after)
def groups():
    source();assert DEFAULT_GROUPS is not None,'literal default test names unbound'
    result=[dict(g,ignored=[]) for g in DEFAULT_GROUPS]
    assert len(result)==2 and all(g['features']==[] and g['expectedTests'] for g in result)
    assert [len(g['expectedTests']) for g in result]==[9,9] and source()['focusedGroups']==DEFAULT_GROUPS
    for g in result:
        filename='src/cache_peer_worker/cache_peer_tests.rs' if g['name']=='cache-peer-worker' else 'src/evaluator/cache_peer_tests.rs'
        for name in g['expectedTests']:assert re.search(r'#\[test\]\s*fn '+re.escape(name.rsplit('::',1)[1])+r'\s*\(', (SOURCE_ROOT/filename).read_text())
    assert all(n.startswith(g['selector']) for g in result for n in g['expectedTests'])
    assert len({n for g in result for n in g['expectedTests']})==sum(len(g['expectedTests']) for g in result)
    return result
def caps():return dict(CAPS,**{g['name']:90 for g in groups()})
def code_paths():
    return sorted(set(_base_code_paths()+list(REUSE.glob('*.py'))+[REUSE/'plan.md',LAZY/'common.py',LAZY/'lowering.py',PREFLIGHT_SCRIPT]))
def prospective(require_final=False):
    r=source();old=retained();selected=groups();namespace=housekeeping_namespace();preflight=None
    assert LOWERING_SPANS is not None,'actual source span associations unbound'
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,OLD_IMAGE,PAIRED_RESULTS,PAIRED_CLOSURE,Path(old['receipt']['path']),Path(old['terminalAudit']['path']),OLD_RAW/'candidate-build/build.stderr']
    paths += [SOURCE_ROOT/n for n in r['sourceAfter']]+[Path(r['baselineRoot'])/n for n in r['sourceBefore']]
    paths += [Path(r[k]['path']) for k in ['baselineSourceReady','sourcePatch','sourcePlan','authorityProof','adviserMemo']]
    if 'sourceMaps' in r:paths.append(Path(r['sourceMaps']['path']))
    paths += [SAVED_LOWERING/n for n in ['disassembly.txt','symbols.txt','sections.txt']]+[OLD_RAW/'lowering/result.json']+list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v['complete'] and v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values()) and v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert v['sourceScript']==bind(PREFLIGHT_SCRIPT) and v['placementCommon']==bind(measure.HERE/'common.py');preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(Path(EXCLUSIVE_PREFLIGHT))
    if require_final:assert preflight is not None,'fresh parent preflight unbound'
    return dict(schema='rook2-all-three-inventory-readiness-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity='source-ready:'+READY_SHA,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),
        source=r['sourceAfter'],baseline=r['sourceBefore'],retained=old,limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,
        expectedExecutions=sum(len(g['expectedTests']) for g in selected),sourceFileCount=76,testsOnlyStackBytes=16777216,testPanic='unwind',testsTotalAllocatedSeconds=180,
        newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,loweringSpans=[list(span) for span in LOWERING_SPANS],
        exclusivePreflight=preflight,pendingFinalInputs=[] if preflight else ['exclusivePreflight'],codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
