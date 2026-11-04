"""Eight existing controls/one generic/static admission; no native action on import."""
from pathlib import Path
LAZY=Path(__file__).resolve().parent.parent/'lazy-low-partition-admission'
exec(compile((LAZY/'common.py').read_text(),str(LAZY/'common.py'),'exec'))
SOURCE=FEAS/'ordinary-post-probe-snapshot';SOURCE_ROOT=RAW/'workspaces/ordinary-post-probe-snapshot-20261103-01'
READY=SOURCE/'source-ready.json';READY_SHA='9239d4a7e2b75969e3571e812c805bd82261eb51945419eda35a8776453eb4cf'
REVIEW=SOURCE/'README.md';PARENT_REVIEW=SOURCE/'parent-source-review.md';PARENT_REVIEW_SHA='1a1d5587de79de9cebbf9f5849f2379c229eba953e0d70d38218d5186bbb38a6'
SOURCE_REVIEW=RAW/'ordinary-post-probe-snapshot-source-review-20261103.json';SOURCE_REVIEW_SHA='5b566011678c7e7a64eabcf386c0dc082734bbaae786205b802044b86209a508'
SOURCE_IDENTITY='source-ready:'+READY_SHA
EXCLUSIVE_PREFLIGHT=RAW/'ordinary-post-probe-snapshot-admission-preflight-20261104-01.json'
EXCLUSIVE_PREFLIGHT_SHA='3a75d30ec4eb9710b074064465ac4f450b212f39d4e1b48260e3a7c66aaa378c'
DEFAULT_GROUPS=[
  {
    "name": "default-1",
    "selector": "ordinary_policy::tests::shared_early_draw_preserves_repetition_exception_clearing_and_null_reversal_order",
    "features": [],
    "expectedTests": [
      "ordinary_policy::tests::shared_early_draw_preserves_repetition_exception_clearing_and_null_reversal_order"
    ]
  },
  {
    "name": "default-2",
    "selector": "remembered::tests::exact_interior_is_metadata_only_and_permissions_use_strict_store_bounds",
    "features": [],
    "expectedTests": [
      "remembered::tests::exact_interior_is_metadata_only_and_permissions_use_strict_store_bounds"
    ]
  },
  {
    "name": "default-3",
    "selector": "remembered::tests::inclusive_mate_thresholds_normalize_and_upgrade_depth_after_observation",
    "features": [],
    "expectedTests": [
      "remembered::tests::inclusive_mate_thresholds_normalize_and_upgrade_depth_after_observation"
    ]
  },
  {
    "name": "default-4",
    "selector": "ordinary::tests::entry_lower_metadata_selects_tail_and_retains_its_extension_flags",
    "features": [],
    "expectedTests": [
      "ordinary::tests::entry_lower_metadata_selects_tail_and_retains_its_extension_flags"
    ]
  },
  {
    "name": "default-5",
    "selector": "ordinary::tests::real_ordering_passes_with_collisions_preserve_diagnostic_parity_and_legal_pv",
    "features": [],
    "expectedTests": [
      "ordinary::tests::real_ordering_passes_with_collisions_preserve_diagnostic_parity_and_legal_pv"
    ]
  },
  {
    "name": "default-6",
    "selector": "ordinary::tests::interruption_unwinds_real_ordinary_frames_and_fresh_retry_clears_shared_effects",
    "features": [],
    "expectedTests": [
      "ordinary::tests::interruption_unwinds_real_ordinary_frames_and_fresh_retry_clears_shared_effects"
    ]
  },
  {
    "name": "default-7",
    "selector": "ordinary::tests::diagnostics_preserve_results_work_and_public_history_with_nonempty_game_prefix",
    "features": [],
    "expectedTests": [
      "ordinary::tests::diagnostics_preserve_results_work_and_public_history_with_nonempty_game_prefix"
    ]
  },
  {
    "name": "branch-1",
    "selector": "branch_transactions::tests::semantic_replay_and_late_rollback_controls",
    "features": [
      "branch-transactions"
    ],
    "expectedTests": [
      "branch_transactions::tests::semantic_replay_and_late_rollback_controls"
    ]
  }
]
CAPS=dict(CAPS,lowering=60)
PROTECTED={RAW/'paired-influence-own-pgo-20261103-01/rook2-pgo':'4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0',RAW/'paired-influence-own-pgo-20261103-01/training/merged.profdata':'d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db',RAW/'actual-child-early-tt-prefetch-paired-own-pgo-20261103-01/rook2-pgo':'28f989df1b7e866a136b2cf0819d9d926422518207f2ab4d2faeddbaa8b2c15a',RAW/'actual-child-early-tt-prefetch-paired-own-pgo-20261103-01/training/merged.profdata':'1e6a39b0a37ffda393730c98724c0376cdb3e3eb98cbec0817db3874069e6d01',RAW/'paired-influence-behavior-20261103-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag':'1f3ec3859e2d126a8cc360161259d74a8e7506f908f48fcf0fe5b23a6daefd66'}
LOWERING_SPANS=[['ordinary-main','src/ordinary.rs','fn visit_ordinary_impl<'],['native-probe','src/remembered.rs','pub fn probe('],['native-group','src/remembered.rs','pub fn group_for('],['probe-consider','src/remembered.rs','fn consider('],['native-child','src/evaluator.rs','pub fn child('],['native-apply','src/position.rs','pub fn apply_unchecked(']]
def source():
    assert sha(READY)==READY_SHA and sha(PARENT_REVIEW)==PARENT_REVIEW_SHA and sha(SOURCE_REVIEW)==SOURCE_REVIEW_SHA;r=read(READY)
    assert r['schema']=='rook2-ordinary-post-probe-snapshot-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert len(r['sourceBefore'])==len(r['sourceAfter'])==76 and set(r['sourceBefore'])==set(r['sourceAfter'])
    assert BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter'] and BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert [n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n]]==['src/ordinary.rs']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']=='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for key in ['sourcePatch','originalReviewedPatch','originalReviewedNote','authorityProof']:assert sha(r[key]['path'])==r[key]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW and r['sourcePatch']['sha256']==r['originalReviewedPatch']['sha256']
    assert r['existingTestCodeUnchanged'] and r['newTests']==0 and r['savedGenericCompiledFact']['copyBytes']==160
    return r
def groups():
    r=source();assert r['reusedFocusedFilters']==[dict(selector=g['selector'],features=g['features'],exact=True) for g in DEFAULT_GROUPS]
    assert len(DEFAULT_GROUPS)==8 and [g['features'] for g in DEFAULT_GROUPS]==[[]]*7+[['branch-transactions']]
    for g in DEFAULT_GROUPS:
        module=g['selector'].split('::',1)[0]
        assert re.search(r'#\[test\]\s*fn '+re.escape(g['selector'].rsplit('::',1)[1])+r'\s*\(', (SOURCE_ROOT/('src/'+module+'.rs')).read_text())
    return [dict(g,ignored=[]) for g in DEFAULT_GROUPS]
def caps():return dict(CAPS,**{g['name']:60 for g in groups()})
def code_paths():
    return sorted(set(_base_code_paths()+list(REUSE.glob('*.py'))+[REUSE/'plan.md',LAZY/'common.py',LAZY/'lowering.py',FEAS/'all-three-inventory-readiness-admission/lowering.py',PREFLIGHT_SCRIPT]))
def prospective(require_final=False):
    r=source();old=retained();selected=groups();namespace=housekeeping_namespace();preflight=None
    for path,digest in PROTECTED.items():assert sha(path)==digest
    saved=r['savedGenericCompiledFact'];assert saved['image']==dict(path=str(OLD_IMAGE),sha256=OLD_SHA) and sha(saved['disassembly']['path'])==saved['disassembly']['sha256']
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,SOURCE_REVIEW,OLD_IMAGE,PAIRED_RESULTS,PAIRED_CLOSURE,Path(old['receipt']['path']),Path(old['terminalAudit']['path']),OLD_RAW/'candidate-build/build.stderr',*PROTECTED]
    paths += [SOURCE_ROOT/n for n in r['sourceAfter']]+[Path(r['baselineRoot'])/n for n in r['sourceBefore']]+[Path(r[k]['path']) for k in ['baselineSourceReady','sourcePatch','originalReviewedPatch','originalReviewedNote','authorityProof']]
    paths += [SAVED_LOWERING/n for n in ['disassembly.txt','symbols.txt','sections.txt']]+[OLD_RAW/'lowering/result.json']+list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v['complete'] and v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values()) and v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert v['sourceScript']==bind(PREFLIGHT_SCRIPT) and v['placementCommon']==bind(measure.HERE/'common.py');preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(Path(EXCLUSIVE_PREFLIGHT))
    if require_final:assert preflight is not None,'fresh root preflight unbound'
    return dict(schema='rook2-ordinary-post-probe-snapshot-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),sourceReviewReceipt=bind(SOURCE_REVIEW),source=r['sourceAfter'],baseline=r['sourceBefore'],retained=old,protectedArtifacts={str(k):v for k,v in PROTECTED.items()},
        limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,expectedExecutions=8,sourceFileCount=76,testsOnlyStackBytes=16777216,testPanic='unwind',testsTotalAllocatedSeconds=480,
        newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,compilerCriterion='Prove160B snapshot absent before native draw/TT score returns, present on miss; expose any replacement copy/frame/call costs. No dynamic saving assumed.',loweringSpans=LOWERING_SPANS,
        exclusivePreflight=preflight,pendingFinalInputs=[] if preflight else ['exclusivePreflight'],codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
