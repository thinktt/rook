"""Paired76 early actual-child TT admission; no source import executes native tools."""
from pathlib import Path
LAZY=Path(__file__).resolve().parent.parent/'lazy-low-partition-admission'
exec(compile((LAZY/'common.py').read_text(),str(LAZY/'common.py'),'exec'))
SOURCE=FEAS/'actual-child-early-tt-prefetch-paired'
SOURCE_ROOT=RAW/'workspaces/actual-child-early-tt-prefetch-paired-20261103-01'
READY=SOURCE/'source-ready.json';READY_SHA='f9ab33f6e0736608a0f5849f2e3fc5851a9b82a5880b79364cb7b88cac196c32'
REVIEW=FEAS/'actual-child-early-tt-prefetch/authority-proof.md'
PARENT_REVIEW=SOURCE/'parent-admission-review.md';PARENT_REVIEW_SHA='ebc7813ede25a1f2eb5e3b9a1222bc3b6e009a5241e4014ec637e6d6572c3a2a'
SOURCE_IDENTITY='source-ready:'+READY_SHA
EXCLUSIVE_PREFLIGHT=RAW/'early-tt-paired-admission-preflight-20261103-01.json'
EXCLUSIVE_PREFLIGHT_SHA='4776ad0091cd0c93d35bc28d13cb861c99b8b94558d1c4a6f4a6818be36e6677'
EXPECTED_CHANGED=['src/ordinary.rs','src/ordinary/tt_prefetch_tests.rs','src/position.rs','src/remembered.rs']
LINEAGE=['baselineSourceReady','sourcePatch','rebaseNote','oldAuthorityProof','oldDerivative','oldParentSourceReview','oldReviewedReserve','oldSourcePatch']
DEFAULT_GROUPS=[
  {
    "expectedTests": [
      "remembered::tt_prefetch_tests::tt_prefetch_offsets_cover_only_live_group_endpoints_and_never_mutate_records",
      "ordinary::tt_prefetch_tests::tt_prefetch_default_off_and_native_ordinary_gate_are_exact",
      "ordinary::tt_prefetch_tests::tt_prefetch_special_children_use_real_ep_castle_promotion_rights_and_group_identity",
      "ordinary::tt_prefetch_tests::tt_prefetch_actual_main_recursion_preserves_output_work_and_all_observed_state",
      "ordinary::tt_prefetch_tests::tt_prefetch_special_root_searches_preserve_on_off_result_and_state",
      "engine::tt_prefetch_tests::tt_prefetch_option_survives_host_conversion_and_table_replacement",
      "session::tt_prefetch_tests::tt_prefetch_session_default_host_roundtrip_and_active_rejection",
      "ordinary::tt_prefetch_tests::tt_prefetch_early_quiet_group_matches_actual_legal_child_for_both_sides_and_real_group_counts",
      "ordinary::tt_prefetch_tests::tt_prefetch_early_quiet_group_expires_ep_and_applies_both_rights_masks",
      "ordinary::tt_prefetch_tests::tt_prefetch_early_quiet_admission_and_pre_prediction_gates_are_exact",
      "ordinary::tt_prefetch_tests::tt_prefetch_early_or_late_issues_once_and_preserves_actual_child_and_table"
    ],
    "features": [],
    "name": "default-tt-prefetch",
    "selector": "tt_prefetch"
  },
  {
    "expectedTests": [
      "ordinary::tt_prefetch_tests::tt_prefetch_early_quiet_admission_and_pre_prediction_gates_are_exact"
    ],
    "features": [
      "branch-transactions"
    ],
    "name": "branch-1",
    "selector": "ordinary::tt_prefetch_tests::tt_prefetch_early_quiet_admission_and_pre_prediction_gates_are_exact"
  },
  {
    "expectedTests": [
      "ordinary::tt_prefetch_tests::tt_prefetch_early_or_late_issues_once_and_preserves_actual_child_and_table"
    ],
    "features": [
      "branch-transactions"
    ],
    "name": "branch-2",
    "selector": "ordinary::tt_prefetch_tests::tt_prefetch_early_or_late_issues_once_and_preserves_actual_child_and_table"
  }
]
LOWERING_SPANS=[
 ['early-hook','src/ordinary.rs','fn prefetch_main_child_early('],['late-hook','src/ordinary.rs','fn prefetch_main_child('],
 ['predictor','src/remembered.rs','fn group_for_quiet_child('],['early-table-hook','src/remembered.rs','fn prefetch_quiet_child('],
 ['late-table-hook','src/remembered.rs','fn prefetch_position('],['owned-endpoints','src/remembered.rs','fn prefetch_group('],
 ['native-group','src/remembered.rs','fn group_for('],['native-child','src/evaluator.rs','fn child('],
 ['native-apply','src/position.rs','fn apply_unchecked('],['native-primary-keys','src/identity.rs','fn piece_keys('],
 ['native-rights-mask','src/position.rs','fn rights_mask('],['native-query','src/remembered.rs','pub struct Query {'],
 ['native-probe','src/remembered.rs','pub fn probe(']]
def definition(text,needle):
    start=text.index(needle);opened=False;depth=0
    for end in range(start,len(text)):
        char=text[end];depth+=int(char=='{')-int(char=='}');opened |= char=='{'
        if opened and depth==0:return text[start:end+1]
    raise AssertionError('unterminated source span')
def source():
    assert sha(READY)==READY_SHA and sha(PARENT_REVIEW)==PARENT_REVIEW_SHA;r=read(READY)
    assert r['schema']=='rook2-actual-child-early-tt-prefetch-paired-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    m=r['sourceMaps'];assert sha(m['path'])==m['sha256'];maps=read(m['path']);before,after=maps['sourceBefore'],maps['sourceAfter']
    assert len(before)==len(after)==76 and set(before)==set(after)
    assert BUILD.source_snapshot(SOURCE_ROOT)==after and BUILD.source_snapshot(Path(r['baselineRoot']))==before
    assert r['changedFiles']==EXPECTED_CHANGED==sorted(n for n in before if before[n]!=after[n]) and not r['addedFiles'] and not r['removedFiles']
    for key in LINEAGE:assert sha(r[key]['path'])==r[key]['sha256']
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==before and r['baselineSourceReady']['sha256']=='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
    assert r['sourcePatch']['sha256']==r['oldSourcePatch']['sha256'] and Path(r['oldAuthorityProof']['path'])==REVIEW
    assert after['src/evaluator.rs']==before['src/evaluator.rs']
    for filename,needles in [('src/position.rs',['pub fn apply_unchecked(']),('src/remembered.rs',['pub struct Query {','pub fn group_for(','pub fn probe(','pub fn store('])]:
        old=(Path(r['baselineRoot'])/filename).read_text();new=(SOURCE_ROOT/filename).read_text()
        for needle in needles:assert definition(new,needle)==definition(old,needle)
    return dict(r,sourceBefore=before,sourceAfter=after)
def groups():
    r=source();assert r['focusedGroups']==DEFAULT_GROUPS and [len(g['expectedTests']) for g in DEFAULT_GROUPS]==[11,1,1]
    assert [g['features'] for g in DEFAULT_GROUPS]==[[],['branch-transactions'],['branch-transactions']]
    for g in DEFAULT_GROUPS:
        for name in g['expectedTests']:
            module=name.split('::',1)[0];filename='src/ordinary/tt_prefetch_tests.rs' if module=='ordinary' else 'src/'+module+'.rs'
            assert re.search(r'#\[test\]\s*fn '+re.escape(name.rsplit('::',1)[1])+r'\s*\(', (SOURCE_ROOT/filename).read_text())
    return [dict(g,ignored=[]) for g in DEFAULT_GROUPS]
def caps():return dict(CAPS,**{g['name']:90 for g in groups()})
def code_paths():
    return sorted(set(_base_code_paths()+list(REUSE.glob('*.py'))+[REUSE/'plan.md',LAZY/'common.py',LAZY/'lowering.py',FEAS/'all-three-inventory-readiness-admission/lowering.py',PREFLIGHT_SCRIPT,HERE/'preparation-status.json']))
def prospective(require_final=False):
    r=source();old=retained();selected=groups();namespace=housekeeping_namespace();preflight=None
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,Path(r['sourceMaps']['path']),OLD_IMAGE,PAIRED_RESULTS,PAIRED_CLOSURE,Path(old['receipt']['path']),Path(old['terminalAudit']['path']),OLD_RAW/'candidate-build/build.stderr']
    paths += [SOURCE_ROOT/n for n in r['sourceAfter']]+[Path(r['baselineRoot'])/n for n in r['sourceBefore']]+[Path(r[k]['path']) for k in LINEAGE]
    paths += [SAVED_LOWERING/n for n in ['disassembly.txt','symbols.txt','sections.txt']]+[OLD_RAW/'lowering/result.json']+list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v['complete'] and v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values()) and v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert v['sourceScript']==bind(PREFLIGHT_SCRIPT) and v['placementCommon']==bind(measure.HERE/'common.py');preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(Path(EXCLUSIVE_PREFLIGHT))
    if require_final:assert preflight is not None,'fresh parent preflight unbound'
    return dict(schema='rook2-actual-child-early-tt-prefetch-paired-admission-preparation-v2',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),
        source=r['sourceAfter'],baseline=r['sourceBefore'],retained=old,limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,
        expectedExecutions=13,sourceFileCount=76,testsOnlyStackBytes=16777216,testPanic='unwind',testsTotalAllocatedSeconds=270,
        newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,loweringSpans=LOWERING_SPANS,
        exclusivePreflight=preflight,pendingFinalInputs=[] if preflight else ['exclusivePreflight'],codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
