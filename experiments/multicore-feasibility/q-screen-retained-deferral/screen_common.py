"""Fixed shared-a38 screen; independent candidates, no source combination."""
import importlib.util,json,re
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('q_private_original_screen_common',FEAS/'ordinary-six-merge/screen_common.py')
sha,read,write=old.sha,old.read,old.write
epoch,ACCOUNT,GATE,TAP,SPEC=old.epoch,old.ACCOUNT,old.GATE,old.TAP,old.SPEC
audit,audit_placement,native_receipt=old.audit,old.audit_placement,old.native_receipt
readiness,housekeeping,SingleLifeOwner=old.readiness,old.housekeeping,old.SingleLifeOwner
H=old.H
CASES=['profile-35','profile-08','profile-43']
NAMES=['original1','deferral1','checker1','original3','deferral3','checker3']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
LIMITS=dict(pipelineSeconds=1800,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120)
METRICS=old.METRICS
ORIGINAL=old.ORIGINAL
ORIGINAL_SHA=old.ORIGINAL_SHA
DEFERRAL=RAW/'q-screen-retained-focused-20261102-02/rook2-candidate'
DEFERRAL_SHA='429a5c84cf06dba969f40e1d804fcdfafc6d8ad788334f62d349f9a100aa4ad9'
DEFERRAL_READY=HERE/'source-ready-v2.json'
DEFERRAL_READY_SHA='1b92b5abb5f2534b5ec091635268c7837e6e640b8061d1156b97faa47fc91db7'
DEFERRAL_CLOSURE=HERE/'backend-closure.json'
DEFERRAL_CLOSURE_SHA='1fc6a0c4fe162c4b5a7adcd918a14c6c2c8ef694938d79df7296e2b3be391240'
CHECKER_ROOT=RAW/'q-checker-handoff-focused-20261102-01'
CHECKER=CHECKER_ROOT/'rook2-candidate'
CHECKER_SHA='362f6081b8848e5fa75a25c6302ee62d959f4e2eb7b12df5fcbc4357aeaf9da0'
CHECKER_READY=FEAS/'q-checker-handoff/source-ready-v2.json'
CHECKER_READY_SHA='3420fa2f3c45939dcbb2fdcfabcb0ac05001e26466d7a2a5f7b84dda25ddc364'
CHECKER_FOCUS_SHA='30c5823525e847a6e14911c04e07f74471903b40fa4001fa62318c6994852502'
CHECKER_CLOSURE=FEAS/'q-checker-handoff/focused-backend-closure.json'
CHECKER_CLOSURE_SHA='f555ec9097165b46bfed9f7b00acd13167f3aa36f95fc393ac1a751f8180cfa1'

def schedule():
    result=[]
    for r in range(4):
        cases=CASES if r==0 else CASES[(r-1)%3:]+CASES[:(r-1)%3]
        for case in cases:
            rotation=CASES.index(case)+max(0,r-1)
            for slot in range(6):result.append(dict(ordinal=len(result),case=case,variant=NAMES[(slot+rotation)%6],warmup=r==0,repeat=r,slot=slot))
    assert len(result)==72
    return result
def name_of(row):return old.name_of(row)
def variants():
    images={'original':(ORIGINAL,ORIGINAL_SHA),'deferral':(DEFERRAL,DEFERRAL_SHA),'checker':(CHECKER,CHECKER_SHA)}
    return {name:dict(path=str(images[name[:-1]][0]),sha256=images[name[:-1]][1],budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS],report=True) for name in NAMES}
def code_paths():
    return sorted(set(old.saved.code_paths()+[FEAS/'ordinary-six-merge/screen_common.py',FEAS/'four-thread-placement/ownership.py',
        *[HERE/n for n in ['screen_common.py','screen_life.py','screen.py','screen_audit.py','screen-plan.md']],Path('/usr/bin/python3'),Path('/usr/bin/node')]))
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

def deferral_evidence():
    assert sha(DEFERRAL_CLOSURE)==DEFERRAL_CLOSURE_SHA
    closure=read(DEFERRAL_CLOSURE);paths=[DEFERRAL_CLOSURE];bind_tree(closure,paths)
    summary=read(closure['results']['path'])
    assert closure['complete'] and closure['focusedExecutions']==42 and closure['genericBuilds']==1
    assert summary['lowering']['privateReply2SkipsNonking'] and summary['lowering']['noAddedPreProbePositionCopy']
    assert summary['image']==dict(path=str(DEFERRAL),sha256=DEFERRAL_SHA)
    assert summary['sourceReadyV2']==dict(path=str(DEFERRAL_READY),sha256=DEFERRAL_READY_SHA)
    manifest=read(closure['hashManifest']['path'])
    for p,d in manifest['hashes'].items():assert sha(p)==d;paths.append(Path(p))
    count=0
    for key in ['priorTestFailure','priorSelectorFailure','terminal']:
        state=read(closure[key]['path']);root=Path(closure[key]['path']).parent;housekeeping_saved(state)
        assert state['endedMonotonicNs']<state['deadlineMonotonicNs']
        for row in state['stages']:
            assert row['reaped'] and not row['remainingIdentities'] and row['cleanup']==[]
            assert row['waitStatus']==(101<<8 if row['exit']==101 else 0)
            assert not Path('/proc/'+str(row['pid'])).exists()
            for stream in ['stdout','stderr']:assert sha(root/(row['name']+'.'+stream))==row[stream+'Sha256']
            if row.get('passedTests'):
                text=(root/(row['name']+'.stdout')).read_text();passed=sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))
                assert passed==row['passedTests'];count+=len(passed)
    assert count==42 and read(closure['terminal']['path'])['complete']
    return dict(closure=dict(path=str(DEFERRAL_CLOSURE),sha256=DEFERRAL_CLOSURE_SHA),focusedExecutions=42,preservedFailures=2),paths

def checker_evidence(ready):
    assert sha(CHECKER_CLOSURE)==CHECKER_CLOSURE_SHA
    closure_paths=[CHECKER_CLOSURE];bind_tree(read(CHECKER_CLOSURE),closure_paths)
    focus=CHECKER_ROOT/'result.json';assert sha(focus)==CHECKER_FOCUS_SHA
    value=read(focus);assert value['complete'] and value['failure'] is None
    assert value['sourceReadySha256']==CHECKER_READY_SHA and value['imageSha256']==CHECKER_SHA and value['image']==str(CHECKER)
    assert value['buildReceiptSha256']==sha(CHECKER_ROOT/'candidate-build/receipt.json')
    assert value['startedMonotonicNs']<value['endedMonotonicNs']<value['deadlineMonotonicNs']
    assert value['initialAffinity']==H and value['testThreadStackBytes']==16777216 and value['buildRustMinStack'] is None
    housekeeping_saved(value)
    expected={'default':ready['focused']['expectedTests'],'branch-transactions':ready['focused']['expectedTests'],'combined-exclusion':ready['focused']['expectedTests'],
        'movegen':ready['reusedTests']['movegen::tests::'],'attacks':ready['reusedTests']['attacks::tests::'],
        'quiescence':ready['reusedTests']['quiescence::tests::'],'q-inventory':ready['reusedTests']['quiescence::q_inventory_tests::'],
        'tt-prefetch':read(FEAS/'tt-prefetch/preparation.json')['focused'][0]['expectedTests']}
    paths=[focus,*closure_paths];total=0;seen=[];previous=value['startedMonotonicNs']
    for row in value['stages']:
        assert row['exit']==0 and row['reaped'] and not row['remainingIdentities'] and row['cleanup']==[]
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=value['deadlineMonotonicNs'];previous=row['endedMonotonicNs']
        assert not Path('/proc/'+str(row['pid'])).exists()
        for stream in ['stdout','stderr']:
            path=CHECKER_ROOT/(row['name']+'.'+stream);assert sha(path)==row[stream+'Sha256'];paths.append(path)
        if row['name'] in expected:
            text=(CHECKER_ROOT/(row['name']+'.stdout')).read_text();passed=sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))
            assert passed==sorted(expected[row['name']])==row['passedTests']
            assert re.search(r'^test result: ok\. '+str(len(passed))+r' passed; 0 failed; 0 ignored;',text,re.M)
            assert str(Path(ready['sourceRoot'])/'Cargo.toml') in row['argv'] and row['rustMinStack']=='16777216'
            seen.append(row['name']);total+=len(passed)
    assert set(seen)==set(expected) and total==60
    for p,d in value['inputSha256'].items():assert sha(p)==d;paths.append(Path(p))
    return dict(path=str(focus),sha256=CHECKER_FOCUS_SHA,closure=dict(path=str(CHECKER_CLOSURE),sha256=CHECKER_CLOSURE_SHA),focusedExecutions=60,mechanismReview='Parent independently confirmed tagged-pair fast arm skips second ordered-attacker discovery; raw capture verdict remains historical pending text.'),paths

def prepare(args):
    output=args.output.resolve();assert output.parent==RAW and not output.exists()
    assert sha(DEFERRAL_READY)==DEFERRAL_READY_SHA and sha(CHECKER_READY)==CHECKER_READY_SHA
    dr,cr=read(DEFERRAL_READY),read(CHECKER_READY);assert dr['sourceBefore']==cr['sourceBefore']
    paths=code_paths()+[DEFERRAL_READY,CHECKER_READY,ORIGINAL,DEFERRAL,CHECKER]
    deferral,more=deferral_evidence();paths+=more
    checker,more=checker_evidence(cr);paths+=more
    receipts={};options={}
    for label,image,build,root,source in [
        ('original',ORIGINAL,old.ORIGINAL_BUILD,Path(dr['baselineRoot']),dr['sourceBefore']),
        ('deferral',DEFERRAL,DEFERRAL.parent/'candidate-build',Path(dr['sourceRoot']),dr['sourceAfter']),
        ('checker',CHECKER,CHECKER_ROOT/'candidate-build',Path(cr['sourceRoot']),cr['sourceAfter'])]:
        receipts[label],options[label]=old.admit_image(image,build,root,source)
        paths += [build/'receipt.json',build/'build.stdout',build/'build.stderr',*[root/n for n in source],*[build/'source-before'/n for n in source]]
    assert options['original']==options['deferral']==options['checker']
    for label in ['deferral','checker']:
        for tool in ['rustc','cargo']:
            assert receipts[label]['toolchain'][tool]==receipts['original']['toolchain'][tool]
            assert receipts[label]['toolchain'][tool+'_executable_sha256']==receipts['original']['toolchain'][tool+'_executable_sha256']
    for ready in [dr,cr]:
        for field in ['baselinePreparation','sourcePatch','proofDocument']:
            ref=ready[field];assert sha(ref['path'])==ref['sha256'];paths.append(Path(ref['path']))
    for p,d in cr['priorSourceOnlySnapshot'].items():assert sha(p)==d;paths.append(Path(p))
    value=dict(schema='rook2-q-private-shared-screen-preparation-v1',variants=variants(),schedule=schedule(),cases=CASES,names=NAMES,
        limits=LIMITS,housekeeping=H,sourceEvidence=dict(deferral=dict(path=str(DEFERRAL_READY),sha256=DEFERRAL_READY_SHA),checker=dict(path=str(CHECKER_READY),sha256=CHECKER_READY_SHA)),
        focusedEvidence=dict(deferral=deferral,checker=checker),actualEffectiveOptions=options,
        inputSha256={str(p):sha(p) for p in sorted(set(paths))},scope='72 independent original replays:18 warmups+54 measured; shared a38 versus two separate generic sources/images; no source combination, idle, PGO, cold final N/R ledger or qualification')
    write(output,value);return value
def preparation(path):
    v=read(path);assert v['schema']=='rook2-q-private-shared-screen-preparation-v1'
    assert v['variants']==variants() and v['schedule']==schedule() and v['names']==NAMES and v['cases']==CASES
    assert v['limits']==LIMITS and v['housekeeping']==H
    assert v['sourceEvidence']==dict(deferral=dict(path=str(DEFERRAL_READY),sha256=DEFERRAL_READY_SHA),checker=dict(path=str(CHECKER_READY),sha256=CHECKER_READY_SHA))
    assert set(map(str,code_paths()))<=set(v['inputSha256'])
    for p,d in v['inputSha256'].items():assert sha(p)==d,p
    for image,digest in [(ORIGINAL,ORIGINAL_SHA),(DEFERRAL,DEFERRAL_SHA),(CHECKER,CHECKER_SHA)]:assert sha(image)==digest
    return v
