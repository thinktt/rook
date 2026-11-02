"""Fixed checker362f versus Q-entry-borrow fa49 generic screen; no native work on import."""
import importlib.util,re
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
shared=load('entry_borrow_saved_shared_screen',FEAS/'q-screen-retained-deferral/screen_common.py')
old=shared.old
sha,read,write=shared.sha,shared.read,shared.write
epoch,ACCOUNT,GATE,TAP,SPEC=shared.epoch,shared.ACCOUNT,shared.GATE,shared.TAP,shared.SPEC
audit,audit_placement,native_receipt=shared.audit,shared.audit_placement,shared.native_receipt
readiness,housekeeping,SingleLifeOwner=shared.readiness,shared.housekeeping,shared.SingleLifeOwner
H,METRICS=shared.H,shared.METRICS
CASES=['profile-35','profile-08','profile-43']
NAMES=['old1','old3','new1','new3']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
LIMITS=dict(pipelineSeconds=1800,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120)
REFERENCE=shared.CHECKER
REFERENCE_SHA=shared.CHECKER_SHA
CANDIDATE_ROOT=RAW/'q-entry-position-borrow-focused-20261102-01'
CANDIDATE=CANDIDATE_ROOT/'rook2-candidate'
CANDIDATE_SHA='fa49d19c5662edf7bbbf4e3acf16d5cfded0a64c3226260b85f7556e260eba9d'
CANDIDATE_SETUP=FEAS/'q-entry-position-borrow'
CANDIDATE_READY=CANDIDATE_SETUP/'source-ready.json'
CANDIDATE_READY_SHA='8cdfe7865c20f8883b07737618894e6aba752eb0ae49dea6f3102d95378e9c76'
CANDIDATE_CLOSURE=CANDIDATE_SETUP/'closure.json'
CANDIDATE_CLOSURE_SHA='b314f6a9c74787673c51848b902d42283b78bf6e2681fa8bdc3227acaeb9297c'

def schedule():
    result=[]
    for repeat in range(5):
        for case_index,case in enumerate(CASES):
            rotation=(case_index+repeat)%4
            for slot in range(4):
                result.append(dict(ordinal=len(result),case=case,variant=NAMES[(slot+rotation)%4],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(result)==60 and sum(row['warmup'] for row in result)==12
    for case in CASES:
        for name in NAMES:
            assert sorted(row['slot'] for row in result if row['case']==case and row['variant']==name and not row['warmup'])==[0,1,2,3]
    return result

def name_of(row):return shared.name_of(row)
def variants():
    images={'old':(REFERENCE,REFERENCE_SHA),'new':(CANDIDATE,CANDIDATE_SHA)}
    return {name:dict(path=str(images[name[:-1]][0]),sha256=images[name[:-1]][1],budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS],report=True) for name in NAMES}
def code_paths():
    return sorted(set(shared.code_paths()+[HERE/name for name in ['screen_common.py','screen_life.py','screen.py','screen_audit.py','screen-plan.md']]))

def housekeeping_saved(value):
    original={};leaders={}
    for event in value['housekeepingApply']:
        assert event['cpus']==event['selfAffinity']==H
        for row in event['selectedTasks']:
            key=row['pid'],row['tid'],row['starttime']
            assert row['after']==H and row['before']==(H if key in original else row['before'])
            original.setdefault(key,row['before'])
            if row['pid']==row['tid']:leaders.setdefault((row['pid'],row['starttime']),row['before'])
    for row in value['housekeepingRestored']:
        key=row['pid'],row['tid'],row['starttime']
        if key in original:assert not row['inheritedNewThread'] and row['restored']==original[key]
        else:
            masks=[mask for (pid,_),mask in leaders.items() if pid==row['pid']]
            assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]
    assert value['restoredAffinity']==H and value['sourceUnchanged'] and value['inputsUnchanged'] and not value['receivedSignals']
def bind_tree(value,paths):
    if isinstance(value,dict):
        if {'path','sha256'}<=set(value):assert sha(value['path'])==value['sha256'];paths.append(Path(value['path']))
        for v in value.values():bind_tree(v,paths)
    elif isinstance(value,list):
        for v in value:bind_tree(v,paths)


def candidate_evidence(ready):
    assert sha(CANDIDATE_CLOSURE)==CANDIDATE_CLOSURE_SHA
    closure=read(CANDIDATE_CLOSURE);paths=[CANDIDATE_CLOSURE];bind_tree(closure,paths)
    assert closure['complete'] and closure['compilerMechanismPassed'] and closure['entry160CopyRemovedNotMoved']
    assert closure['testExecutions']==51 and closure['all24StagesExitWait0'] and closure['noCleanupOrSurvivors']
    assert closure['affinityRestorationVerified'] and closure['repairs']==closure['retries']==0
    assert closure['candidateImage']==dict(path=str(CANDIDATE),sha256=CANDIDATE_SHA)
    assert closure['sourceReady']==dict(path=str(CANDIDATE_READY),sha256=CANDIDATE_READY_SHA)
    manifest=read(closure['externalHashes']['path'])
    assert manifest['hashCount']==len(manifest['hashes'])==360
    for path,digest in manifest['hashes'].items():assert sha(path)==digest;paths.append(Path(path))
    terminal=read(closure['terminalAudit']['path']);value=read(closure['rawResult']['path'])
    assert terminal['complete'] and terminal['nativePipelineExit0'] and terminal['tests']==51 and terminal['stageCount']==24
    assert terminal['rawResultSha256']==sha(closure['rawResult']['path'])
    assert value['complete'] and value['failure'] is None and len(value['stages'])==24
    assert value['sourceReadySha256']==CANDIDATE_READY_SHA and value['imageSha256']==CANDIDATE_SHA
    assert value['buildReceiptSha256']==sha(CANDIDATE_ROOT/'candidate-build/receipt.json')
    assert value['testThreadStackBytes']==16777216 and value['buildRustMinStack'] is None
    housekeeping_saved(value)
    expected={name:ready['focused']['expectedTests'] for name in ['checker','checker-branch','checker-combined']}
    expected.update({name:ready['reusedTests']['quiescence::tests::'] for name in ['quiescence','quiescence-branch']})
    expected['q-inventory']=ready['reusedTests']['quiescence::q_inventory_tests::']
    expected['tt-prefetch']=read(FEAS/'tt-prefetch/preparation.json')['focused'][0]['expectedTests']
    expected.update({'node-'+str(i):[name] for i,name in enumerate(ready['nodeTests'])})
    total=0;seen=[];previous=value['startedMonotonicNs']
    for row in value['stages']:
        assert row['exit']==row['waitStatus']==0 and row['reaped'] and row['remainingIdentities']==[] and row['cleanup']==[]
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=value['deadlineMonotonicNs'];previous=row['endedMonotonicNs']
        for stream in ['stdout','stderr']:
            path=CANDIDATE_ROOT/(row['name']+'.'+stream);assert sha(path)==row[stream+'Sha256'];paths.append(path)
        if row['name'] in expected:
            text=(CANDIDATE_ROOT/(row['name']+'.stdout')).read_text();passed=sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))
            assert passed==sorted(expected[row['name']])==row['passedTests']
            assert re.search(r'^test result: ok\. '+str(len(passed))+r' passed; 0 failed; 0 ignored;',text,re.M)
            assert str(Path(ready['sourceRoot'])/'Cargo.toml') in row['argv'] and row['rustMinStack']=='16777216'
            total+=len(passed);seen.append(row['name'])
    assert set(seen)==set(expected) and total==51 and value['endedMonotonicNs']<value['deadlineMonotonicNs']
    for path,digest in value['inputSha256'].items():assert sha(path)==digest;paths.append(Path(path))
    return dict(closure=dict(path=str(CANDIDATE_CLOSURE),sha256=CANDIDATE_CLOSURE_SHA),focusedExecutions=51,newExecutions=0,compilerMechanism='Actual Q entry160B snapshot removed, not moved; no elapsed claim.'),paths


def prepare(args):
    output=args.output.resolve();assert output.parent==RAW and not output.exists()
    assert sha(CANDIDATE_READY)==CANDIDATE_READY_SHA and sha(shared.CHECKER_READY)==shared.CHECKER_READY_SHA
    candidate,reference=read(CANDIDATE_READY),read(shared.CHECKER_READY)
    assert candidate['sourceBefore']==reference['sourceAfter'] and candidate['modified']==['src/quiescence.rs']
    assert candidate['added']==candidate['removed']==[]
    paths=code_paths()+[CANDIDATE_READY,shared.CHECKER_READY,REFERENCE,CANDIDATE]
    new_evidence,more=candidate_evidence(candidate);paths+=more
    old_evidence,more=shared.checker_evidence(reference);paths+=more
    receipts={};options={}
    for label,image,root,source in [('old',REFERENCE,Path(reference['sourceRoot']),reference['sourceAfter']),('new',CANDIDATE,Path(candidate['sourceRoot']),candidate['sourceAfter'])]:
        build=image.parent/'candidate-build'
        receipts[label],options[label]=old.admit_image(image,build,root,source)
        paths += [build/'receipt.json',build/'build.stdout',build/'build.stderr',*[root/name for name in source],*[build/'source-before'/name for name in source]]
    assert options['old']==options['new']
    for tool in ['rustc','cargo']:
        assert receipts['old']['toolchain'][tool]==receipts['new']['toolchain'][tool]
        assert receipts['old']['toolchain'][tool+'_executable_sha256']==receipts['new']['toolchain'][tool+'_executable_sha256']
    protected=old.saved.baseline();paths += [Path(path) for path in protected]
    value=dict(schema='rook2-q-entry-position-borrow-screen-preparation-v1',variants=variants(),schedule=schedule(),cases=CASES,names=NAMES,
        limits=LIMITS,housekeeping=H,sourceEvidence=dict(old=dict(path=str(shared.CHECKER_READY),sha256=shared.CHECKER_READY_SHA),new=dict(path=str(CANDIDATE_READY),sha256=CANDIDATE_READY_SHA)),
        focusedEvidence=dict(old=old_evidence,new=new_evidence),actualEffectiveOptions=options,protectedArtifacts=protected,
        inputSha256={str(path):sha(path) for path in sorted(set(paths))},scope='60 original replays:12 warmups+48 measured; exact checker362f versus entry-borrow fa49 generic images; no new test/build/PGO/observer/cold final N/R ledger or qualification')
    write(output,value);return value

def preparation(path):
    value=read(path);assert value['schema']=='rook2-q-entry-position-borrow-screen-preparation-v1'
    assert value['variants']==variants() and value['schedule']==schedule() and value['names']==NAMES and value['cases']==CASES
    assert value['limits']==LIMITS and value['housekeeping']==H and value['protectedArtifacts']==old.saved.baseline()
    assert value['sourceEvidence']==dict(old=dict(path=str(shared.CHECKER_READY),sha256=shared.CHECKER_READY_SHA),new=dict(path=str(CANDIDATE_READY),sha256=CANDIDATE_READY_SHA))
    assert set(map(str,code_paths()))<=set(value['inputSha256'])
    for item,digest in value['inputSha256'].items():assert sha(item)==digest,item
    for image,digest in [(REFERENCE,REFERENCE_SHA),(CANDIDATE,CANDIDATE_SHA)]:assert sha(image)==digest
    return value
