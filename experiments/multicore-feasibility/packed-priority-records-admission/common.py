"""Packed-records exact numeric/generic/static admission; imports start no native work."""
from pathlib import Path
LAZY=Path(__file__).resolve().parent.parent/'lazy-low-partition-admission'
exec(compile((LAZY/'common.py').read_text(),str(LAZY/'common.py'),'exec'))
SOURCE=FEAS/'packed-priority-records';SOURCE_ROOT=RAW/'workspaces/packed-priority-records-20261104-01'
READY=SOURCE/'source-ready.json';READY_SHA='c4ffe1244e1048f34e6041a5c160fadafaaba4f9e5ceb1e5df79a65c45acafaf'
REVIEW=SOURCE/'source-proof.md';PARENT_REVIEW=SOURCE/'parent-source-review.md';PARENT_REVIEW_SHA='be7015b39eecfce091a963a24f40112c544969e5bf3fbd48d05624cc26469d62'
SOURCE_IDENTITY='source-ready:'+READY_SHA
EXCLUSIVE_PREFLIGHT=RAW/'packed-priority-records-admission-preflight-20261104-02.json'
EXCLUSIVE_PREFLIGHT_SHA='9814568cf8db99993726506ca3aa552e15140d040d421751ebbe0ffdb7251d56'
CAPS=dict(CAPS,lowering=60)
NEW_TEST='tactical::packed_priority_record_tests::packed_order_by_matches_prescribed_partition_and_permutation'
ORDINARY_TEST='ordinary::tests::real_ordering_passes_with_collisions_preserve_diagnostic_parity_and_legal_pv'
BRANCH_TEST='branch_transactions::focused_tests::semantic_replay_and_late_rollback_controls'
LOWERING_SPANS=[['order-by-all-owners','src/tactical.rs','pub fn order_by('],['public-priority-sequence','src/tactical.rs','pub fn priority_sequence('],['packed-priority-sequence','src/tactical.rs','fn priority_record_sequence('],['q-order-callback','src/tactical.rs','pub fn order_with_scratch('],['scratch-initialization','src/tactical.rs','pub const fn new()'],['ordinary-consumer','src/ordinary.rs','fn visit_ordinary_impl<'],['q-consumer','src/quiescence.rs','fn visit_q_impl<'],['search-layout','src/engine.rs','pub struct Search<'],['search-initialization','src/engine.rs','pub fn new(root: &Position)']]
PROTECTED={RAW/'paired-influence-own-pgo-20261103-01/rook2-pgo':'4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0',RAW/'paired-influence-own-pgo-20261103-01/training/merged.profdata':'d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db',RAW/'actual-child-early-tt-prefetch-paired-own-pgo-20261103-01/rook2-pgo':'28f989df1b7e866a136b2cf0819d9d926422518207f2ab4d2faeddbaa8b2c15a',RAW/'actual-child-early-tt-prefetch-paired-own-pgo-20261103-01/training/merged.profdata':'1e6a39b0a37ffda393730c98724c0376cdb3e3eb98cbec0817db3874069e6d01',RAW/'paired-influence-behavior-20261103-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag':'1f3ec3859e2d126a8cc360161259d74a8e7506f908f48fcf0fe5b23a6daefd66'}
def source():
    assert sha(READY)==READY_SHA;r=read(READY);assert r['schema']=='rook2-packed-priority-records-source-ready-v1'
    assert sha(r['sourceMaps']['path'])==r['sourceMaps']['sha256'];maps=read(r['sourceMaps']['path'])
    assert Path(r['sourceRoot'])==SOURCE_ROOT and maps['candidateRoot']==r['sourceRoot'] and maps['baselineRoot']==r['baselineRoot']
    assert len(maps['baselineCompilerInputs'])==76 and len(maps['candidateCompilerInputs'])==77
    assert BUILD.source_snapshot(SOURCE_ROOT)==maps['candidateCompilerInputs'] and BUILD.source_snapshot(Path(r['baselineRoot']))==maps['baselineCompilerInputs']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']=='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==maps['baselineCompilerInputs']
    assert {n for n in maps['baselineCompilerInputs'] if maps['baselineCompilerInputs'][n]!=maps['candidateCompilerInputs'][n]}=={'src/tactical.rs'}
    assert set(maps['candidateCompilerInputs'])-set(maps['baselineCompilerInputs'])=={'src/tactical/packed_priority_record_tests.rs'} and not set(maps['baselineCompilerInputs'])-set(maps['candidateCompilerInputs'])
    for key in ['sourceProof','sourcePatch']:assert sha(r[key]['path'])==r[key]['sha256']
    assert Path(r['sourceProof']['path'])==REVIEW and r['publicPrioritySequenceLiteralEqual'] and r['existingTacticalTestsLiteralEqual']
    a=(SOURCE_ROOT/'src/tactical.rs').read_text();b=(Path(r['baselineRoot'])/'src/tactical.rs').read_text()
    assert a[a.index('mod tests {'):]==b[b.index('mod tests {'):]
    assert a[a.index('pub fn priority_sequence('):a.index('// The public parallel-slice owner')]==b[b.index('pub fn priority_sequence('):b.index('/// Shared quiescence ranking')]
    if PARENT_REVIEW_SHA is not None:assert sha(PARENT_REVIEW)==PARENT_REVIEW_SHA
    return dict(r,sourceBefore=maps['baselineCompilerInputs'],sourceAfter=maps['candidateCompilerInputs'])
def test_module(text,name):
    # These source-controlled top-level modules close at column zero; checking
    # the enclosing module prevents a valid function under a wrong full path.
    found=re.findall(r'#\[cfg\(test\)\]\s*mod '+re.escape(name)+r' \{\n(.*?)^\}',text,re.M|re.S)
    assert len(found)==1,(name,len(found));return found[0]
def groups():
    r=source();lib=(SOURCE_ROOT/'src/lib.rs').read_text();tactical=(SOURCE_ROOT/'src/tactical.rs').read_text()
    for name in ['tactical','ordinary']:assert re.search(r'^pub mod '+name+r';$',lib,re.M)
    assert '#[cfg(feature = "branch-transactions")]\npub mod branch_transactions;' in lib
    assert '#[cfg(test)]\n#[path = "tactical/packed_priority_record_tests.rs"]\nmod packed_priority_record_tests;' in tactical
    assert r['newTestDeclarations']==[NEW_TEST] and declarations((SOURCE_ROOT/'src/tactical/packed_priority_record_tests.rs').read_text())==[NEW_TEST.rsplit('::',1)[1]]
    legacy=['tactical::tests::'+n for n in LEGACY_TESTS];assert r['preservedExactTestSelectors']==legacy
    assert declarations(test_module(tactical,'tests'))==LEGACY_TESTS
    assert ORDINARY_TEST.rsplit('::',1)[1] in declarations(test_module((SOURCE_ROOT/'src/ordinary.rs').read_text(),'tests'))
    assert declarations(test_module((SOURCE_ROOT/'src/branch_transactions.rs').read_text(),'focused_tests'))==[BRANCH_TEST.rsplit('::',1)[1]]
    rows=[dict(name='packed-record-new',selector=NEW_TEST,features=[],expectedTests=[NEW_TEST]),dict(name='tactical-direct',selector='tactical::tests::',features=[],expectedTests=legacy),dict(name='ordinary-ordering',selector=ORDINARY_TEST,features=[],expectedTests=[ORDINARY_TEST]),dict(name='branch-replay',selector=BRANCH_TEST,features=['branch-transactions'],expectedTests=[BRANCH_TEST])]
    assert [len(g['expectedTests']) for g in rows]==[1,7,1,1] and sum(len(g['expectedTests']) for g in rows)==10
    return [dict(g,ignored=[]) for g in rows]
def caps():return dict(CAPS,**{g['name']:90 for g in groups()})
def code_paths():
    return sorted(set(_base_code_paths()+list(REUSE.glob('*.py'))+[REUSE/'plan.md',LAZY/'common.py',LAZY/'lowering.py',FEAS/'all-three-inventory-readiness-admission/lowering.py',PREFLIGHT_SCRIPT]))
def prospective(require_final=True):
    r=source();old=retained();selected=groups();namespace=housekeeping_namespace();preflight=None;parent=None
    for path,digest in PROTECTED.items():assert sha(path)==digest
    paths=code_paths()+[READY,REVIEW,Path(r['sourceMaps']['path']),OLD_IMAGE,PAIRED_RESULTS,PAIRED_CLOSURE,Path(old['receipt']['path']),Path(old['terminalAudit']['path']),OLD_RAW/'candidate-build/build.stderr',*PROTECTED]
    paths += [SOURCE_ROOT/n for n in r['sourceAfter']]+[Path(r['baselineRoot'])/n for n in r['sourceBefore']]+[Path(r[k]['path']) for k in ['baselineSourceReady','sourcePatch','sourceProof']]
    paths += [SAVED_LOWERING/n for n in ['disassembly.txt','symbols.txt','sections.txt']]+[OLD_RAW/'lowering/result.json']+list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    if PARENT_REVIEW_SHA is not None:parent=bind(PARENT_REVIEW);paths.append(PARENT_REVIEW)
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v['complete'] and v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values()) and v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert v['sourceScript']==bind(PREFLIGHT_SCRIPT) and v['placementCommon']==bind(measure.HERE/'common.py');preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(EXCLUSIVE_PREFLIGHT)
    pending=[n for n,v in [('parentSourceReview',parent),('exclusivePreflight',preflight)] if v is None]
    if require_final:assert not pending,('final inputs unbound',pending)
    return dict(schema='rook2-packed-priority-records-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=parent,source=r['sourceAfter'],baseline=r['sourceBefore'],retained=old,protectedArtifacts={str(k):v for k,v in PROTECTED.items()},limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,expectedExecutions=10,sourceFileCount=77,testsOnlyStackBytes=16777216,testPanic='unwind',testsTotalAllocatedSeconds=360,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,loweringSpans=LOWERING_SPANS,exclusivePreflight=preflight,pendingFinalInputs=pending,codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
