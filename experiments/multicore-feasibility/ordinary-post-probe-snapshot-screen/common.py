"""Fixed64 snapshot-deferral screen; native RUN/preparation require fresh final pins."""
from pathlib import Path
TEMPLATE=Path(__file__).resolve().parent.parent/'paired-influence-screen'
exec(compile((TEMPLATE/'common.py').read_text(),str(TEMPLATE/'common.py'),'exec'))
ADMISSION=FEAS/'ordinary-post-probe-snapshot-admission'
ORIGINAL=RAW/'ordinary-post-probe-snapshot-admission-20261104-01'
ADMITTED=RAW/'ordinary-post-probe-snapshot-admission-continuation-20261104-01'
OLD=RAW/'paired-influence-admission-20261103-01/rook2-generic'
OLD_SHA='9eeb6461b91ff5dc9e33a9b915ddfedd162468500c8afe7070f83a2d36c7862e'
IMAGE=ADMITTED/'rook2-generic';IMAGE_SHA='c496e80f012ec5022a7967f2414251010b24673ea9f12d25484d04f7e07e3240'
TERMINAL=ADMITTED/'terminal-audit.json';TERMINAL_SHA='7fca1aaf43c139b3ac08745f2dffc1ed7643c3094a342912b536d304a1d510d2'
CLOSURE=ADMISSION/'closure.json';CLOSURE_SHA='99e3a31ae965fe87bfae189aeb0cd2bc9c25a44a8a6ab35455b268c6125fe194'
EXCLUSIVE_PREFLIGHT=RAW/'ordinary-post-probe-snapshot-screen-preflight-20261104-01.json'
EXCLUSIVE_PREFLIGHT_SHA='ea71abe1f2a0ee1c0c6447ace5db59b5f6d50dcb0484bda59e71b5fbd4507c45'
LIMITS=dict(pipelineSeconds=600,collectionSeconds=450,lifeSeconds=180,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
NAMES=['old1','new1','old4','new4']
PROTECTED={RAW/'paired-influence-own-pgo-20261103-01/rook2-pgo':'4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0',RAW/'paired-influence-own-pgo-20261103-01/training/merged.profdata':'d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db',RAW/'paired-influence-behavior-20261103-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag':'1f3ec3859e2d126a8cc360161259d74a8e7506f908f48fcf0fe5b23a6daefd66'}
WRONG='branch_transactions::tests::semantic_replay_and_late_rollback_controls'
RIGHT='branch_transactions::focused_tests::semantic_replay_and_late_rollback_controls'
def admission(require_final=True):
    assert CLOSURE_SHA is not None,'accepted composed admission closure unbound'
    assert sha(CLOSURE)==CLOSURE_SHA and sha(TERMINAL)==TERMINAL_SHA and sha(OLD)==OLD_SHA and sha(IMAGE)==IMAGE_SHA
    close=read(CLOSURE);t=read(TERMINAL);tools=module('snapshot_screen_accepted_admission',ADMISSION/'common.py');r=tools.source()
    assert close['complete'] and close['numericAdmissionComplete'] and close['compilerAdmissionComplete'] and close['parentAccepted']
    assert close['rawCollectorAccepted'] is False and close['originalPipelineComplete'] is False
    assert close['terminalAudit']==bind(TERMINAL) and close['sourceReady']==bind(tools.READY)==t['sourceReady'] and close['image']==bind(IMAGE)==t['image']
    assert t['complete'] and t['terminal'] and t['totalExecutions']==8 and t['reusedDefaultExecutions']==7 and t['correctedBranchExecutions']==1 and t['ignored']==0
    assert t['originalControllerActualExit']==1 and t['originalPipelineComplete'] is False
    assert close['controls']['defaultExecutions']==7 and close['controls']['branchExecutions']==1
    assert close['controls']['wrongSelector']==WRONG and close['controls']['correctSelector']==RIGHT
    assert len(r['sourceBefore'])==len(r['sourceAfter'])==76 and [n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n]]==['src/ordinary.rs']
    tools.preparation(Path(close['preparation']['path']))
    receipt,options=tools.admit_build(ADMITTED/'candidate-build')
    assert receipt['binary_output']['sha256']==IMAGE_SHA and options==t['actualEffectiveOptions'] and tools.retained()['image']==bind(OLD)
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for path,digest in PROTECTED.items():assert sha(path)==digest,path
    context_checks()
    return dict(terminalAudit=bind(TERMINAL),closure=bind(CLOSURE),sourceReady=bind(tools.READY),image=bind(IMAGE),retainedImage=bind(OLD),focusedControlsReused=8,sourceFiles=76,baselineSourceFiles=76,actualEffectiveOptions=options,compilerParentAccepted=True,originalFailedPipelinePreserved=True,selectorCorrection=dict(wrong=WRONG,correct=RIGHT,reusedDefaults=7,directBranch=1))
def code_paths():
    return sorted(set(measure.code_paths()+[TEMPLATE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py']]+[HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','plan.md']]+[FEAS/'lazy-color-influence-screen/life.py',PREFLIGHT_SCRIPT]))
def prospective(require_final=True):
    a=admission(require_final);preflight=None
    paths=code_paths()+[OLD,IMAGE,CLOSURE,TERMINAL]+list(PROTECTED)+list(map(Path,read(CLOSURE)['evidence']))
    paths+=list(ADMISSION.glob('*.py'))+[ADMISSION/'plan.md',Path(a['sourceReady']['path'])]
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v['complete'] and v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values()) and v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert sha(PREFLIGHT_SCRIPT)==PREFLIGHT_SCRIPT_SHA and v['sourceScript']==bind(PREFLIGHT_SCRIPT) and v['placementCommon']==bind(measure.HERE/'common.py')
        preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(EXCLUSIVE_PREFLIGHT)
    elif require_final:raise AssertionError('fresh coordinated screen preflight unbound; prepare/RUN blocked')
    return dict(schema='rook2-ordinary-post-probe-snapshot-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),searchLives=60,warmups=12,measuredLives=48,idleLives=4,nativeLives=64,orderedPosts=700,
        rotationPolicy='warm offset=caseIndex; measured1..4 offset=(caseIndex+round-1)%4; all four slots once/config/case',newTests=0,newBuilds=0,newTraining=0,newPgo=0,newMerges=0,colorsColdSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=.80,includesWarmups=True,observations=30,timing='after saved row/cursor; rejection stops whole collection, no filtering/retry',idleApplicable=False),exclusivePreflight=preflight,pendingFinalInputs=[] if preflight else ['exclusivePreflight'],
        workScope='Complete ordinary snapshot-deferral generic variant versus retained9eeb. Original strict streams/posts/macro-work projection only; no independent final N/R ledger, causal subtraction, fixed gain gate or automatic PGO.',inputSha256={str(path):sha(path) for path in sorted(set(paths))})
