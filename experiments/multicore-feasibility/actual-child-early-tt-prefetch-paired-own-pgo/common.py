"""Unchanged early-TT paired76 own-PGO; source/tool preparation only."""
from pathlib import Path
TEMPLATE=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo'
text=(TEMPLATE/'common.py').read_text().replace('paired-influence-own-pgo','actual-child-early-tt-prefetch-paired-own-pgo')
text=text.replace('idleInapplicable=10','idleInapplicable=9').replace('for control in [SERIAL_BUILD,PREVIOUS_BUILD,CURRENT_BUILD]:','for control in [SERIAL_BUILD,CURRENT_BUILD]:')
exec(compile(text,str(TEMPLATE/'common.py'),'exec'))
DEFAULT_CRATE=SOURCE_ROOT=RAW/'workspaces/actual-child-early-tt-prefetch-paired-20261103-01'
READY=FEAS/'actual-child-early-tt-prefetch-paired/source-ready.json'
READY_SHA=SOURCE_CHECKPOINT='f9ab33f6e0736608a0f5849f2e3fc5851a9b82a5880b79364cb7b88cac196c32'
SCOPE=Path('/home/legolas/agent-memos/imp2-early-tt-paired-own-pgo-full54-scope-20261103.md')
SCOPE_SHA='29183bfe1108f9030e0bd7da5fd146f02a18e231b3b432ef3b51d7a9f94705e5'
TOOL_REVIEW=Path('/home/legolas/agent-memos/imp2-early-tt-paired-own-pgo-tool-review-20261103.md')
TOOL_REVIEW_SHA='ac75afad9d55e208c07e134f301496ac1ea4c2069cedac4927b075bceb7c38a4'
MEASUREMENT=FEAS/'actual-child-early-tt-prefetch-paired-screen'
screen=module('early_tt_own_pgo_generic_screen',MEASUREMENT/'common.py')
admitted=module('early_tt_own_pgo_numeric_source',FEAS/'actual-child-early-tt-prefetch-paired-admission/common.py')
source=admitted.source
CURRENT_ROOT=RAW/'paired-influence-own-pgo-20261103-01';CURRENT_BUILD=CURRENT_ROOT/'use-build';CURRENT_IMAGE=CURRENT_ROOT/'rook2-pgo'
CURRENT_SHA='4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0'
EXCLUSIVE_PREFLIGHT=RAW/'early-tt-paired-own-pgo-preflight-20261103-01.json'
EXCLUSIVE_PREFLIGHT_SHA='7afda8aae572fa6f1a6e4d1165cd6d72113f4d7ba7f00c913dbce9eebec80ae2'
NAMES=['serial1','current1','new1','current2','new2','current3','new3','current4','new4']
_original_envelope=guard_envelope
guard_envelope=types.FunctionType(_original_envelope.__code__,dict(_original_envelope.__globals__,CURRENT_ROOT=RAW/'full-cache-peer-four-own-pgo-20261102-01'),_original_envelope.__name__,_original_envelope.__defaults__,_original_envelope.__closure__)
def variants(candidate):
    result={'serial1':dict(path=str(SERIAL_IMAGE),budget=1,options=[],report=False)}
    for budget in [1,2,3,4]:
        for prefix,image in [('current',CURRENT_IMAGE),('new',candidate)]:
            result[prefix+str(budget)]=dict(path=str(image),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget>1 else []),report=False)
    assert list(result)==NAMES;return result
def schedule():
    rows=[]
    for index,case in enumerate(cases()):rows += [dict(case=case,variant=name,warmup=False,repeat=1) for name in NAMES[index%9:]+NAMES[:index%9]]
    assert len(rows)==len({(r['case'],r['variant']) for r in rows})==486
    assert all([sum(r['variant']==name and i%9==slot for i,r in enumerate(rows)) for slot in range(9)]==[6]*9 for name in NAMES)
    return rows
def baseline():
    result={}
    for directory,image,digest in [(SERIAL_BUILD,SERIAL_IMAGE,SERIAL_SHA),(CURRENT_BUILD,CURRENT_IMAGE,CURRENT_SHA)]:
        r=read(directory/'receipt.json');assert sha(image)==r['binary_output']['sha256']==digest
        if directory==CURRENT_BUILD:
            assert r['source_sha256_before']==r['source_sha256_after']==source()['sourceBefore']
            assert sha(r['pgo']['profile'])=='d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db'
            assert read(r['pgo']['training_record'])['modes']==[dict(**mode,originalCases=54) for mode in TRAINING_MODES]
        result[str(image)]=digest;result[str(directory/'receipt.json')]=sha(directory/'receipt.json')
        for path,d in r['pgo']['input_sha256_before'].items():assert sha(path)==d;result[path]=d
    for path,digest in screen.PROTECTED.items():assert sha(path)==digest;result[str(path)]=digest
    return result

def reused_evidence_paths():
    close=read(MEASUREMENT/'closure.json');preparation=read(close['preparation']['path'])
    paths=[MEASUREMENT/n for n in ['report.md','results.json','closure.json','common.py','pipeline.py','audit.py','safe_import.py','plan.md','life.py']]
    paths += list(map(Path,close['evidence']))+list(map(Path,preparation['inputSha256']))+[READY,SCOPE,CURRENT_BUILD/'receipt.json',SERIAL_BUILD/'receipt.json']
    paths += [Path(close['admissionClosure']['path'])]+list(map(Path,read(close['admissionClosure']['path'])['evidence']))
    paths += [PRIOR/n for n in ['common.py','recipe.py','pipeline.py','collect.py','reconcile.py','train.py','training_reconcile.py']]
    paths += [p for budget in [2,3,4] for p in sorted((CURRENT_ROOT/'full54').glob('*-new'+str(budget)+'-r1/native.json'))]
    return sorted(set(paths))
def generic_evidence(prepared=None):
    screen.admission();close=read(MEASUREMENT/'closure.json')
    assert sha(MEASUREMENT/'closure.json')=='579b8052a17b4778c0448ff27b18edae6fbe2286abde5c8e5787b5cda497d949' and close['complete']
    assert close['counts']==dict(nativeLives=64,searchLives=60,warmups=12,measured=48,idle=4,posts=700,mode1Guards=30,failedLives=0,retries=0)
    assert close['terminalAudit']['sha256']=='597cf023d3bf9081d82f6394c0e16bcebd3ae917bde69fe34402c5834cdb9deb'
    for path,digest in close['evidence'].items():assert sha(path)==digest
    if prepared is not None:
        for path,digest in prepared['reusedEvidenceSha256'].items():assert sha(path)==digest
    assert sha(READY)==READY_SHA and snapshot(DEFAULT_CRATE)==source()['sourceAfter']
    return dict(sourceFiles=76,sourceChangesAgainstGeneric=[],reusedFocusedPassed=13,newFocusedExecutions=0,measurementClosure=dict(path=str(MEASUREMENT/'closure.json'),sha256=sha(MEASUREMENT/'closure.json')),terminalAudit=close['terminalAudit'],admissionClosure=close['admissionClosure'],genericReplayLives=60,genericIdleLives=4,scope='Exact generic/numeric/compiler evidence reused. No independent final N/R ledger, isolated-prefetch claim or per-PGO lowering/opcode trace.')

def saved_readiness_check():
    import copy
    examples=[];rejected=[]
    for budget in [2,3,4]:
        paths=sorted((CURRENT_ROOT/'full54').glob('*-new'+str(budget)+'-r1/native.json'));assert len(paths)==54
        first=read(paths[0]);observed=first['native_post_exec'];names=observed['task_names']
        examples.append(dict(budget=budget,receipts=54,firstNativeReceipt=dict(path=str(paths[0]),sha256=sha(paths[0]))))
        for label,boundary in [('native_receipt',native_receipt),('audit_placement',_base_placement)]:
            namespace=boundary.__globals__;assert namespace['validate_snapshot'] is roles.validate_snapshot and namespace['preexec_mask'](budget)==roles.native_mask_for(budget)
            namespace['validate_snapshot'](first['native_pid'],observed['tasks'],names,observed['task_affinities'],budget)
            helper=next(t for t in observed['tasks'] if t!=str(first['native_pid']))
            for kind in ['wrong-name','wrong-mask']:
                n=copy.deepcopy(names);m=copy.deepcopy(observed['task_affinities'])
                if kind=='wrong-name':n[helper]='unexpected-helper'
                else:m[helper]=[0]
                try:namespace['validate_snapshot'](first['native_pid'],observed['tasks'],n,m,budget)
                except RuntimeError:rejected.append(str(budget)+':'+label+':'+kind)
                else:raise AssertionError('bad actual-role fixture accepted')
    return dict(savedBudget2Receipts=54,exactBudget2Role='rook2-eval-rese@6',budgetExamples=examples,reboundBoundaryFixturesRejected=rejected,coldReportsAbsent=True,existingNativeSamplerUnchanged=True)

def code_paths():
    own=['common.py','build_adapter.py','account_threads.py','placement_gate.mjs','life.py','recipe.py','train.py','training_reconcile.py','collect.py','reconcile.py','pipeline.py','freeze_source.py','safe_import.py','plan.md','policy.json']
    return sorted(set([HERE/n for n in own]+[TEMPLATE/n for n in own if n not in ['plan.md','policy.json']]+measure.code_paths()+old.code_paths()+screen.code_paths()+[ROOT/'tools/build.py',Path('/usr/bin/llvm-profdata-19')]))
def drift(prepared,profile):
    result={}
    for name,directory in [('serial1',SERIAL_BUILD),('current1to4',CURRENT_BUILD)]:
        r=read(directory/'receipt.json');before,after=r['source_sha256_before'],prepared['candidateSource']
        result[name]=dict(sourceChanges=sorted(n for n in before.keys()&after.keys() if before[n]!=after[n]),sourceAdded=sorted(after.keys()-before.keys()),sourceRemoved=sorted(before.keys()-after.keys()),profile=r['pgo']['profile'],profileSha256=sha(r['pgo']['profile']),trainingRecord=r['pgo']['training_record'],trainingRecordSha256=sha(r['pgo']['training_record']))
        if directory==CURRENT_BUILD:result[name]['trainingModes']=read(r['pgo']['training_record'])['modes']
    result['candidate']=dict(profile=str(profile),profileSha256=sha(profile),modes=TRAINING_MODES,trainingLives=216,sourceChangesAgainstGeneric=[])
    return result

def prospective():
    assert sha(SCOPE)==SCOPE_SHA
    paths=code_paths()+[READY,SCOPE]+[DEFAULT_CRATE/n for n in snapshot(DEFAULT_CRATE)];protected=baseline();reuse=reused_evidence_paths();evidence=generic_evidence();exclusive=preflight()
    if exclusive is not None:paths += [Path(exclusive['path']),PREFLIGHT_SCRIPT]
    review=None
    if TOOL_REVIEW is not None:
        assert sha(TOOL_REVIEW)==TOOL_REVIEW_SHA;review=dict(path=str(TOOL_REVIEW),sha256=TOOL_REVIEW_SHA);paths.append(TOOL_REVIEW)
    return dict(schema='rook2-actual-child-early-tt-prefetch-paired-own-pgo-preparation-v1',reviewedSource=True,candidateCrate=str(DEFAULT_CRATE),sourceCheckpoint=SOURCE_CHECKPOINT,checkpointKind='source-ready-sha256',candidateSource=snapshot(DEFAULT_CRATE),sourceChangesAgainstGeneric=[],trainingModes=TRAINING_MODES,trainingSchedule=training_schedule(),names=NAMES,cases=cases(),pipelineSeconds=3000,protectedArtifacts=protected,readinessSemantics=dict(allBudgets='cold report absent; existing research sampler unchanged',inventory='unchanged'),inputSha256={str(p):sha(p) for p in sorted(set(paths))},reusedEvidenceSha256={str(p):sha(p) for p in reuse},evidenceReuse=evidence,savedReadinessCheck=saved_readiness_check(),environmentGuard=guard_envelope(),freshParentPreflightRequired=True,exclusivePreflight=exclusive,scopeMemo=dict(path=str(SCOPE),sha256=SCOPE_SHA),sourceToolReview=review,policy=read(HERE/'policy.json'),pendingFinalInputs=[] if exclusive is not None else ['exclusivePreflight'])
