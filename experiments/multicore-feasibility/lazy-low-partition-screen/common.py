"""Owner-selected fixed64 lazy-low screen; final admission bound, preflight prospective."""
from pathlib import Path
TEMPLATE=Path(__file__).resolve().parent.parent/'paired-influence-screen'
exec(compile((TEMPLATE/'common.py').read_text(),str(TEMPLATE/'common.py'),'exec'))
# Retain only runtime/saved-evidence machinery; replace paired admission policy.
ADMISSION=FEAS/'lazy-low-partition-admission'
OLD=RAW/'paired-influence-admission-20261103-01/rook2-generic'
OLD_SHA='9eeb6461b91ff5dc9e33a9b915ddfedd162468500c8afe7070f83a2d36c7862e'
IMAGE=RAW/'lazy-low-partition-admission-20261103-01/rook2-generic';IMAGE_SHA='08052dda469b8ca13e7ab87f4abe6ad0f993b623f9a234c7f32aefe2e651f683'
FINAL=dict(terminalAudit=dict(path=str(IMAGE.parent/'terminal-audit.json'),sha256='154a2bf8e6a080b5c66f05e713054f14432c07e1255ffa10dc30d00f891c84c4'),closure=dict(path=str(ADMISSION/'closure.json'),sha256='7c25cd40252ed2d85b93d6ea4bf4cbbc9a9c108de84286787ee5dff83e56ef1e'),image=dict(path=str(IMAGE),sha256=IMAGE_SHA))
EXCLUSIVE_PREFLIGHT=RAW/'lazy-low-partition-screen-preflight-20261103-01.json';EXCLUSIVE_PREFLIGHT_SHA='a0f8e1c5368029e18993f3c5c49ed107a6a3610d7e64f4d8a90631028449f338'
LIMITS=dict(pipelineSeconds=600,collectionSeconds=450,lifeSeconds=180,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
NAMES=['old1','new1','old4','new4']
PROTECTED={RAW/'paired-influence-own-pgo-20261103-01/rook2-pgo':'4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0',
    RAW/'paired-influence-own-pgo-20261103-01/training/merged.profdata':'d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db',
    RAW/'paired-influence-behavior-20261103-01/mandatory/diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag':'1f3ec3859e2d126a8cc360161259d74a8e7506f908f48fcf0fe5b23a6daefd66'}
def checked(binding):
    assert binding and sha(binding['path'])==binding['sha256'];return Path(binding['path'])
def admission(require_final=True):
    global IMAGE,IMAGE_SHA
    assert FINAL is not None,'candidate generic admission and owner acceptance are unbound'
    terminal=checked(FINAL['terminalAudit']);closure=checked(FINAL['closure']);IMAGE=checked(FINAL['image']);IMAGE_SHA=FINAL['image']['sha256']
    tools=module('lazy_low_screen_admission',ADMISSION/'common.py');r=tools.source();t=read(terminal);close=read(closure)
    assert close['complete'] and close['parentAccepted'] is True
    assert close['numericAdmissionComplete'] and close['compilerAdmissionComplete']
    assert close['terminalAudit']==bind(terminal) and close['image']==bind(IMAGE) and close['sourceReady']==bind(tools.READY)
    assert t['complete'] and t['terminalPipelineVerified'] and t['sourceFiles']==77
    assert t['expectedExecutions']==t['totalPassedExecutions']==14 and t['sourceReady']==bind(tools.READY) and t['image']==bind(IMAGE)
    assert sorted(n for row in t['tests'].values() for n in row['passed'])==sorted(n for g in tools.groups() for n in g['expectedTests'])
    assert all(not row['ignored'] for row in t['tests'].values())
    receipt,options=tools.admit_build(terminal.parent/'candidate-build')
    assert receipt['binary_output']['sha256']==IMAGE_SHA and options==t['actualEffectiveOptions'] and t['retained']['image']==bind(OLD)
    assert len(r['sourceBefore'])==76 and len(r['sourceAfter'])==77 and sha(OLD)==OLD_SHA
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for path,digest in PROTECTED.items():assert sha(path)==digest,path
    context_checks()
    return dict(terminalAudit=bind(terminal),closure=bind(closure),sourceReady=bind(tools.READY),image=bind(IMAGE),retainedImage=bind(OLD),
        focusedControlsReused=14,sourceFiles=77,baselineSourceFiles=76,actualEffectiveOptions=options,compilerParentAccepted=True)
def code_paths():
    # Runtime dependencies plus exact text-adapted bodies; no old performance data.
    return sorted(set(measure.code_paths()+[TEMPLATE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py']]+
        [HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','plan.md']]+[FEAS/'lazy-color-influence-screen/life.py',PREFLIGHT_SCRIPT]))
def prospective(require_final=True):
    a=admission(require_final)
    assert EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None,'fresh parent exclusive preflight is unbound'
    assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
    assert v['complete'] and v['failure'] is None and v['reservedCpus']==[2,4,6,14]
    assert v['selfAffinity']==v['housekeepingCpus']==H and not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values())
    assert v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9 and v['sourceScript']==bind(PREFLIGHT_SCRIPT)
    assert sha(PREFLIGHT_SCRIPT)==PREFLIGHT_SCRIPT_SHA
    assert v['placementCommon']==bind(measure.HERE/'common.py')
    paths=code_paths()+[OLD,IMAGE,EXCLUSIVE_PREFLIGHT]+list(PROTECTED)
    paths += [checked(x) for x in FINAL.values()]+list(map(Path,read(FINAL['closure']['path'])['evidence']))
    paths += list(ADMISSION.glob('*.py'))+[ADMISSION/'plan.md',Path(a['sourceReady']['path'])]
    return dict(schema='rook2-lazy-low-partition-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),searchLives=60,warmups=12,measuredLives=48,idleLives=4,nativeLives=64,orderedPosts=700,
        rotationPolicy='warm offset=caseIndex; measured1..4 offset=(caseIndex+round-1)%4; all four slots once/config/case',
        newTests=0,newBuilds=0,newTraining=0,newPgo=0,newMerges=0,colorsColdSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=.80,includesWarmups=True,observations=30,timing='after saved row/cursor; rejection stops whole collection, no filtering/retry',idleApplicable=False),
        exclusivePreflight=bind(EXCLUSIVE_PREFLIGHT),pendingFinalInputs=[],
        workScope='Complete old/new generic variant comparison; original strict streams/posts/macro work projection only, no independent final N/R ledger, causal subtraction or automatic PGO.',
        inputSha256={str(path):sha(path) for path in sorted(set(paths))})
