"""One fixed72-life exact-generic screen; admitted source/build/test proofs reused."""
import importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
ADMISSION=FEAS/'lazy-color-influence-admission'
ADMITTED=RAW/'lazy-color-influence-admission-20261102-01'
CLOSURE=ADMISSION/'closure.json'
CLOSURE_SHA='aad7e20df9c25796d4303911a5eaf9c724352e95f3c251f0810019b176a70db1'
TERMINAL=ADMITTED/'terminal-audit.json'
TERMINAL_SHA='a01490e01cb9d4adee8abf496c3b66459d7521ff644ca0853c67970b1d7474d5'
IMAGE=ADMITTED/'rook2-generic'
IMAGE_SHA='644affbfe20b9e5804eec24287cf75312db95641d30c9940a41cf100277090f8'
LIMITS=dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90)
NAMES=['old1','old4','off1','off4','on1','on4']
CASES=['profile-35','profile-08','profile-43']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
admit=module('lazy_screen_frozen_admission',ADMISSION/'common.py')
measure=admit.measure
sha,read,write,bind=admit.sha,admit.read,admit.write,admit.bind
SOURCE_ROOT,READY,READY_SHA=admit.SOURCE_ROOT,admit.READY,admit.READY_SHA
OLD,OLD_SHA=admit.OLD_IMAGE,admit.OLD_SHA
H,SPEC,METRICS=measure.H,measure.SPEC,measure.METRICS
ACCOUNT,GATE,TAP=measure.ACCOUNT,measure.GATE,measure.TAP
epoch,roles,audit=measure.epoch,measure.roles,measure.audit
native_receipt,audit_placement=measure.native_receipt,measure.audit_placement
housekeeping,ownership,SingleLifeOwner=measure.housekeeping,measure.ownership,measure.SingleLifeOwner
environment,supervisor=measure.environment,measure.supervisor
source=admit.source
UTIL=module('lazy_screen_h8_saved_utilities',measure.SAVED/'audit.py',sys.modules[__name__])
def variants():
    return {name:dict(path=str(OLD if name.startswith('old') else IMAGE),sha256=OLD_SHA if name.startswith('old') else IMAGE_SHA,
        budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS]+(['--lazy-color-influence'] if name.startswith('on') else []),
        coldColorsReport=False) for name in NAMES}
def schedule():
    rows=[]
    for repeat in range(4):
        for index,case in enumerate(CASES):
            offset=index if repeat==0 else (index+2*(repeat-1))%6
            for slot in range(6):rows.append(dict(ordinal=len(rows),case=case,variant=NAMES[(slot+offset)%6],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(rows)==72 and sum(r['warmup'] for r in rows)==18
    for case in CASES:
        for name in NAMES:
            values=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in values]==[1,2,3] and len({r['slot'] for r in values})==3
        for matched in [['old1','off1','on1'],['old4','off4','on4']]:
            histograms=[[sum(r['case']==case and r['variant']==name and not r['warmup'] and r['slot']==slot for r in rows) for slot in range(6)] for name in matched]
            assert histograms[0]==histograms[1]==histograms[2]
    return rows
def name_of(row):return measure.name_of(row)
def admission():
    assert sha(CLOSURE)==CLOSURE_SHA and sha(TERMINAL)==TERMINAL_SHA and sha(IMAGE)==IMAGE_SHA and sha(OLD)==OLD_SHA
    close,t=read(CLOSURE),read(TERMINAL);assert close['complete'] and t['complete'] and t['terminalPipelineVerified']
    assert (t['defaultInventory'],t['defaultPassed'],len(t['defaultIgnored']),t['featurePassed'],t['totalPassedExecutions'])==(333,332,1,8,340)
    assert t['sourceReady']==bind(READY) and t['image']==bind(IMAGE) and t['retained']['image']==bind(OLD)
    ready=source()
    for name in ['src/colors_worker.rs','src/cache_peer_worker.rs']:assert ready['sourceAfter'][name]==ready['sourceBefore'][name]
    receipt,options=admit.admit_build(ADMITTED/'candidate-build');assert receipt['binary_output']['sha256']==IMAGE_SHA
    assert close['sourceRepairs']==0 and close['newGenericBuilds']==1 and close['newRetainedBuilds']==0
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for path,digest in close['protectedArtifacts'].items():assert sha(path)==digest,path
    return dict(closure=bind(CLOSURE),terminalAudit=bind(TERMINAL),sourceReady=bind(READY),sourceChallenge=bind(admit.REVIEW),
        image=bind(IMAGE),retainedImage=bind(OLD),buildReceipt=bind(ADMITTED/'candidate-build/receipt.json'),actualEffectiveOptions=options,
        retainedEffectiveOptions=admit.retained()['effectiveOptions'],codegenIdentityFields=sorted(admit.IDENTITY_FIELDS),
        testsReused=dict(defaultInventory=333,defaultPassed=332,normalIgnored=1,branch=4,child=4),runtimeOnUnitProofReused=True,
        scope='Exact admitted generics only. ON row omission is a bounded actual unit witness, not a census of these benchmark lives.')
def code_paths():return sorted(set(admit.code_paths()+[HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','plan.md']]+[CLOSURE,TERMINAL,measure.SAVED/'life.py']))
def prospective():
    a=admission();ready=source();close=read(CLOSURE);paths=code_paths()+[READY,IMAGE,OLD,Path(a['buildReceipt']['path'])]
    paths += list(map(Path,close['evidence']))+list(map(Path,close['protectedArtifacts']))
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    return dict(schema='rook2-lazy-color-influence-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),rotationPolicy='warmup offset=caseIndex; measured rounds1..3 offset=(caseIndex+2*(round-1))%6; same-thread measured slot histograms identical per case',searchLives=72,warmups=18,measuredLives=54,idleLives=0,
        newTests=0,newBuilds=0,newTraining=0,newPgo=0,colorsColdSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        workScope='Original strict streams/post-work projection and reused typed source/unit proofs; no per-benchmark row-omission count or independent cold final N/R ledger.',
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
