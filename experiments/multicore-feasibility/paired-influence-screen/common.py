"""Fixed paired-ray generic screen; existing H8 native/raw evidence machinery."""
import math,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
# The paired admission loader is pure; it starts no compiler/binutils/native process.
import importlib.util
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
ADMISSION=FEAS/'paired-influence-admission'
admit=module('paired_screen_admitted_generic',ADMISSION/'common.py')
measure=admit.measure
sha,read,write,bind=admit.sha,admit.read,admit.write,admit.bind
ADMITTED=RAW/'paired-influence-admission-20261103-01'
TERMINAL=ADMITTED/'terminal-audit.json'
TERMINAL_SHA='4c0c1e69eb062d1e6e57e4cb21d003062bd2cd4d37d5f48895ae2f3f74a85c02'
IMAGE=ADMITTED/'rook2-generic'
IMAGE_SHA='9eeb6461b91ff5dc9e33a9b915ddfedd162468500c8afe7070f83a2d36c7862e'
OLD,OLD_SHA=admit.OLD_IMAGE,admit.OLD_SHA
READY,READY_SHA,SOURCE_ROOT=admit.READY,admit.READY_SHA,admit.SOURCE_ROOT
CLOSURE=ADMISSION/'closure.json'
CLOSURE_SHA='2a1ae3e334da1fc1c30dbfb3d44a8d86152e3598c7a0fbc8fcd606230eb00d3c'
COMPILER_REVIEW=ADMISSION/'parent-compiler-review.md'
COMPILER_REVIEW_SHA='c0af6b5405fcbec2f124ad298da08a92bab7283818588153a1059eccfb43a0c4'
INDEPENDENT_REVIEW=Path('/home/legolas/agent-memos/imp2-paired-influence-saved-compiler-review-20261103.md')
INDEPENDENT_REVIEW_SHA='1afe0f0cf3aab8267e57dcd0127801bf0d0b44d35d4189f3e6dcbb8bcb060ed4'
EXCLUSIVE_PREFLIGHT=RAW/'paired-influence-screen-exclusive-preflight-20261103-01.json'
EXCLUSIVE_PREFLIGHT_SHA='83bd3ee26f55ca5b562024830f07748959126e47f0148fc44d8f303caa137057'
PREFLIGHT_SCRIPT=HERE.parents[2]/'tools/exclusive_guest_preflight.py'
PREFLIGHT_SCRIPT_SHA='55c6b0e9f2e7d74e3ca79013271a490edb3ac7627255621b28b8af9331a29c43'
H,SPEC,METRICS=measure.H,measure.SPEC,measure.METRICS
ACCOUNT,GATE,TAP=measure.ACCOUNT,measure.GATE,measure.TAP
epoch,roles,audit=measure.epoch,measure.roles,measure.audit
native_receipt,audit_placement=measure.native_receipt,measure.audit_placement
housekeeping,ownership,SingleLifeOwner=measure.housekeeping,measure.ownership,measure.SingleLifeOwner
environment,supervisor=measure.environment,measure.supervisor
LIMITS=dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
NAMES=['old1','old4','new1','new4']
CASES=['profile-35','profile-08','profile-43']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory']
MIN_CPU_WALL=.80
# These functions must look up this actual H8/90-second namespace, not old PGO H10.
UTIL=module('paired_screen_h8_saved_utilities',measure.SAVED/'audit.py',sys.modules[__name__])
epoch.IDLE_GATE=HERE/'life.py'
def context_checks():
    assert native_receipt.__globals__['HELPERS']==audit_placement.__globals__['HELPERS']==set(H)
    assert native_receipt.__globals__['ACCOUNT']==audit_placement.__globals__['ACCOUNT']==ACCOUNT
    assert audit_placement.__globals__['IDLE_GATE']==HERE/'life.py'
    assert audit.lifetime.__globals__['native_receipt'] is native_receipt and audit.lifetime.__globals__['TAP']==TAP
    assert UTIL.housekeeping.__globals__['c'] is UTIL.owned.__globals__['c'] is sys.modules[__name__]
    assert UTIL.owned.__globals__['c'].LIMITS==LIMITS
def variants():
    return {name:dict(path=str(OLD if name.startswith('old') else IMAGE),sha256=OLD_SHA if name.startswith('old') else IMAGE_SHA,
        budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS]+(['--tt-prefetch'] if name.endswith('4') else []),
        coldColorsReport=False) for name in NAMES}
def schedule():
    rows=[]
    for repeat in range(5):
        for index,case in enumerate(CASES):
            offset=index if repeat==0 else (index+repeat-1)%4
            for slot in range(4):rows.append(dict(ordinal=len(rows),case=case,variant=NAMES[(slot+offset)%4],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(rows)==60 and sum(r['warmup'] for r in rows)==12
    assert len({(r['case'],r['variant'],r['repeat']) for r in rows})==60
    for case in CASES:
        for name in NAMES:
            selected=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in selected]==[1,2,3,4] and sorted(r['slot'] for r in selected)==[0,1,2,3]
    return rows
def name_of(row):return measure.name_of(row)
def guard_record(label,row):
    assert variants()[label['variant']]['budget']==1
    cpu,wall=row['wholeCpuSeconds'],row['wholeWallNs']
    assert type(cpu) in [int,float] and math.isfinite(cpu) and cpu>=0
    assert type(wall) is int and wall>0
    ratio=cpu/(wall/1e9);assert math.isfinite(ratio)
    return dict(ordinal=label['ordinal'],case=label['case'],variant=label['variant'],repeat=label['repeat'],warmup=label['warmup'],
        wholeCpuSeconds=cpu,wholeWallNs=wall,cpuToWholeWallRatio=ratio,minimum=MIN_CPU_WALL,accepted=ratio>=MIN_CPU_WALL)
def reparse_guards(state,rows):
    expected=[guard_record(label,row) for label,row in zip(schedule(),rows) if variants()[label['variant']]['budget']==1]
    assert len(rows)==60 and len(expected)==30 and state['environmentGuards']==expected
    assert all(r['accepted'] for r in expected),'one-thread CPU/wall environment guard rejected'
    return expected
def admission(require_final=True):
    context_checks();assert sha(TERMINAL)==TERMINAL_SHA and sha(IMAGE)==IMAGE_SHA and sha(OLD)==OLD_SHA
    assert sha(COMPILER_REVIEW)==COMPILER_REVIEW_SHA and sha(INDEPENDENT_REVIEW)==INDEPENDENT_REVIEW_SHA
    t=read(TERMINAL);ready=admit.source()
    assert t['complete'] and t['terminalPipelineVerified'] and t['sourceFiles']==76
    assert t['expectedExecutions']==t['totalPassedExecutions']==6 and t['sourceReady']==bind(READY)
    assert t['image']==bind(IMAGE) and t['retained']['image']==bind(OLD)
    assert t['newGenericBuilds']==1 and t['newRetainedBuilds']==t['newPgo']==t['newEngineLives']==t['newTimingRuns']==0
    assert sorted(test for row in t['tests'].values() for test in row['passed'])==sorted(test for g in admit.groups() for test in g['expectedTests'])
    assert all(not row['ignored'] for row in t['tests'].values())
    assert len(ready['sourceBefore'])==75 and len(ready['sourceAfter'])==76
    for name in ['src/colors_worker.rs','src/cache_peer_worker.rs','src/evaluator.rs']:assert ready['sourceAfter'][name]==ready['sourceBefore'][name]
    receipt,options=admit.admit_build(ADMITTED/'candidate-build')
    assert receipt['binary_output']['sha256']==IMAGE_SHA and options==t['actualEffectiveOptions']
    assert t['buildReceipt']==bind(ADMITTED/'candidate-build/receipt.json')
    for path,digest in t['rawSha256'].items():assert sha(path)==digest,path
    assert sha(t['lowering']['path'])==t['lowering']['sha256']
    close=None
    if CLOSURE_SHA is not None:
        assert sha(CLOSURE)==CLOSURE_SHA;close=read(CLOSURE);assert close['complete']
        assert close['numericAdmissionComplete'] and close['compilerAdmissionComplete']
        assert close['parentAccepted'] is True and close['rawCollectorAccepted'] is False
        assert close['compiler']['parentAccepted'] is True and close['compiler']['rawCollectorAccepted'] is False
        assert close['acceptanceDecision']==bind(COMPILER_REVIEW)
        assert close['sourceReady']==bind(READY) and close['image']==bind(IMAGE) and close['terminalAudit']==bind(TERMINAL)
        for path,digest in close['evidence'].items():assert sha(path)==digest,path
    elif require_final:raise AssertionError('final paired admission closeout is not pinned')
    return dict(terminalAudit=bind(TERMINAL),sourceReady=bind(READY),sourceProof=bind(admit.REVIEW),parentSourceReview=bind(admit.PARENT_REVIEW),
        image=bind(IMAGE),retainedImage=bind(OLD),buildReceipt=bind(ADMITTED/'candidate-build/receipt.json'),lowering=t['lowering'],
        actualEffectiveOptions=options,retainedEffectiveOptions=t['retained']['effectiveOptions'],codegenIdentityFields=sorted(admit.IDENTITY_FIELDS),
        focusedControlsReused=6,sourceFiles=76,baselineSourceFiles=75,closure=bind(CLOSURE) if close is not None else None,
        parentCompilerDecision=bind(COMPILER_REVIEW),independentSavedReview=bind(INDEPENDENT_REVIEW),rawCollectorAcceptedFalsePreserved=True,
        scope='Exact generic images/source and six actual numeric controls. Parent actual GOT/caller/return-buffer review is required in finalized admission closeout; static evidence is not speed.')
def code_paths():
    return sorted(set(admit.code_paths()+[HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','plan.md']]+[FEAS/'lazy-color-influence-screen/life.py',measure.SAVED/'life.py']))
def prospective(require_final=True):
    a=admission(require_final);ready=admit.source();paths=code_paths()+[READY,TERMINAL,IMAGE,OLD,COMPILER_REVIEW,INDEPENDENT_REVIEW,Path(a['buildReceipt']['path']),Path(a['lowering']['path'])]
    paths += list(map(Path,read(TERMINAL)['rawSha256']))
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    preflight=None
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA
        v=read(EXCLUSIVE_PREFLIGHT);assert v['complete'] and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values())
        assert v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H
        assert v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert sha(PREFLIGHT_SCRIPT)==PREFLIGHT_SCRIPT_SHA and v['sourceScript']==bind(PREFLIGHT_SCRIPT)
        assert v['placementCommon']==bind(ADMISSION/'common.py')
        preflight=bind(EXCLUSIVE_PREFLIGHT);paths += [EXCLUSIVE_PREFLIGHT,PREFLIGHT_SCRIPT]
    elif require_final:raise AssertionError('fresh parent exclusive preflight is not pinned')
    if a['closure'] is not None:
        paths += [CLOSURE]+list(map(Path,read(CLOSURE)['evidence']))
    return dict(schema='rook2-paired-influence-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),rotationPolicy='warmup offset=caseIndex; measured rounds1..4 offset=(caseIndex+round-1)%4; every config occupies every measured slot once per case',
        searchLives=60,warmups=12,measuredLives=48,idleLives=4,nativeLives=64,orderedPosts=700,
        newTests=0,newBuilds=0,newTraining=0,newPgo=0,newMerges=0,colorsColdSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=MIN_CPU_WALL,includesWarmups=True,observations=30,timing='after saved row/cursor; rejection stops collection and preserves every sample',idleApplicable=False),
        exclusivePreflight=preflight,pendingFinalInputs=[name for name,ready in [('admissionCloseout',a['closure'] is not None),('exclusivePreflight',preflight is not None)] if not ready],
        workScope='Original strict streams/post-work projection and reused numeric controls; no independent cold final N/R ledger or all-work qualification. Paired helper/math/ABI/layout change priced as a whole; no causal subtraction.',
        inputSha256={str(path):sha(path) for path in sorted(set(paths))})
def preparation(path):
    p=read(path);assert not p['pendingFinalInputs'] and p==prospective();return p
