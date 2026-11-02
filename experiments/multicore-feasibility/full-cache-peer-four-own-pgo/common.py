"""Fixed source03 joint-PGO/full54 contracts; imports start no process."""
import ast,importlib.util,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
RECIPE=FEAS/'single-owner-own-pgo'
PRIOR=FEAS/'q-entry-position-borrow-own-pgo'
MEASUREMENT=FEAS/'full-cache-peer-four-measurement'
TT=FEAS/'tt-prefetch'
DEFAULT_CRATE=SOURCE_ROOT=RAW/'workspaces/full-cache-peer-four-20261102-03'
READY=SOURCE_ROOT/'source-ready.json'
READY_SHA=SOURCE_CHECKPOINT='73bb3a6b942b871d83ac7ae634f667e3e0c6e13b705294b4185d2dc1598fa41f'
SERIAL_BUILD=RAW/'first-main-cutoff-production-20261020-01/use-build'
PREVIOUS_BUILD=RETAINED_BUILD=RAW/'q-entry-position-borrow-own-pgo-20261102-01/use-build'
SERIAL_IMAGE=SERIAL_BUILD/'rook2-exact'
PREVIOUS_IMAGE=PREVIOUS_BUILD.parent/'rook2-pgo'
SERIAL_SHA='5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
PREVIOUS_SHA='cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf'
HELPERS={0,1,8,9,10,11,12,13}
PIPELINE_SECONDS,TRAIN_SECONDS=3600,2400
LIMITS=dict(perLifeSeconds=180,totalSeconds=1800,supervisorPlacementSeconds=10,inputGateSeconds=12)
LIFE_LIMITS=dict(lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,idleNs=250000000)
LIMITS.update(LIFE_LIMITS)
NAMES=['serial1','ccc1off','ccc2on','ccc3on','new1off','new2on','new3on','new4on']
HOOKS=['--owner-local-inventory','--q-owner-local-inventory']
TRAINING_MODES=[dict(variant=state+str(budget),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if state=='on' else [])) for budget in [1,2,3,4] for state in ['off','on']]
def module(name,path,binding=None):
    prior=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if prior is None:sys.modules.pop('common',None)
            else:sys.modules['common']=prior
measure=module('cache_peer_pgo_measurement_evidence',MEASUREMENT/'common.py')
old=module('cache_peer_pgo_preserved_recipe',PRIOR/'common.py')
tt=old.tt
recipe=old.recipe
sha,read,write,snapshot=old.sha,old.read,old.write,old.snapshot
SPEC=measure.SPEC
METRICS=old.METRICS
ACCOUNT=HERE/'account_threads.py'
GATE=TAP=HERE/'placement_gate.mjs'
BUILD_ADAPTER=HERE/'build_adapter.py'
roles=module('cache_peer_pgo_declared_roles',ACCOUNT)
# Rebind the existing named-role native audit to the same1/2/3/4 declarations.
native_receipt,audit_placement=measure.native_receipt,measure.audit_placement
epoch=measure.epoch
epoch.ACCOUNT=ACCOUNT;epoch.GATE=GATE;epoch.HELPERS=set(HELPERS);epoch.IDLE_GATE=HERE/'life.py'
epoch.preexec_mask=roles.native_mask_for;epoch.validate_snapshot=roles.validate_snapshot
audit=measure.audit;audit.ACCOUNT=ACCOUNT;audit.TAP=TAP;audit.native_receipt=native_receipt
_original_lifetime=audit.lifetime
def _owned_lifetime(directory,row,*args,**kwargs):
    result=_original_lifetime(directory,row,*args,**kwargs)
    own=read(directory/'ownership.json');wait=own['wait']
    assert own['complete'] and own['failure'] is None and not any(k in own for k in ['cleanup','cleanupFailure','closeFailure'])
    assert row['ownershipSha256']==sha(directory/'ownership.json') and own['pid']==wait['pid']==row['replayRunnerPid'] and wait['exit']==wait['waitStatus']==row['replayRunnerExit']==0
    assert not Path('/proc/'+str(wait['pid'])).exists()
    return result
audit.lifetime=_owned_lifetime
housekeeping=measure.housekeeping
ownership,SingleLifeOwner=measure.ownership,measure.SingleLifeOwner
image_layout=old.image_layout
source=measure.source
colors_report=measure.colors_report
readiness_summary=old.readiness_summary
def readiness(directory,row,budget,enabled,idle=False):
    if not enabled:
        assert row is None and not (directory/'colors.json').exists();return None
    return measure.readiness(directory,row,budget,idle)
def enabled_readiness(rows,modes):
    return [dict(case=row['case'],variant=row['variant'],budget=modes[row['variant']]['budget'],**readiness_summary([row]))
        for row in rows if modes[row['variant']]['report'] and modes[row['variant']]['budget'] in [3,4]]
def environment(stack=False):return measure.environment(stack)
def clean_environment():return environment()
def supervisor(image,budget,directory,options):
    return ['/usr/bin/python3',str(ACCOUNT),'--engine',str(image),'--record',str(directory/'native.json'),'--known-single-process','--thread-budget',str(budget),*options]
epoch.supervisor=supervisor
# Life owns every unreaped native tree; only the old profile/serial-report options are added.
LIFE=module('cache_peer_pgo_profile_and_idle_life',HERE/'life.py',sys.modules[__name__])
def run_lifetime(directory,step,image,variant,deadline,hashes,profile_pattern=None):
    cfg=dict(variant,path=str(image),sha256=sha(image))
    return LIFE.run(directory,step,cfg,int(deadline*10**9),hashes,[],profile_pattern)
def cases():
    rows=[r['id'] for r in read(SPEC/'workloads.json')['cases']];assert len(rows)==len(set(rows))==54;return rows
def variants(candidate):
    result={'serial1':dict(path=str(SERIAL_IMAGE),budget=1,options=[],report=False)}
    for budget in [1,2,3]:
        name='ccc'+str(budget)+('off' if budget==1 else 'on')
        result[name]=dict(path=str(PREVIOUS_IMAGE),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget>1 else []),report=True)
    for budget in [1,2,3,4]:
        name='new'+str(budget)+('off' if budget==1 else 'on')
        result[name]=dict(path=str(candidate),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget>1 else []),report=True)
    assert list(result)==NAMES;return result
def schedule():
    rows=[]
    for i,case in enumerate(cases()):rows += [dict(case=case,variant=name,warmup=False,repeat=1) for name in NAMES[i%8:]+NAMES[:i%8]]
    assert len(rows)==432 and len({(r['case'],r['variant']) for r in rows})==432;return rows
def baseline():
    result=old.baseline()
    for directory,image,digest in [(SERIAL_BUILD,SERIAL_IMAGE,SERIAL_SHA),(PREVIOUS_BUILD,PREVIOUS_IMAGE,PREVIOUS_SHA)]:
        r=read(directory/'receipt.json');assert sha(image)==r['binary_output']['sha256']==digest
        result[str(image)]=digest;result[str(directory/'receipt.json')]=sha(directory/'receipt.json')
        for path,d in r['pgo']['input_sha256_before'].items():assert sha(path)==d;result[path]=d
    return result
def reused_evidence_paths():
    r=read(MEASUREMENT/'closure.json')
    paths=[MEASUREMENT/n for n in ['report.md','results.json','closure.json','common.py','pipeline.py','audit.py','safe_import.py','execution-plan.md']]
    paths += list(map(Path,r['evidence']))+[READY,FEAS/'full-cache-peer-four/source-ready-v3.json']
    paths += [PRIOR/n for n in ['common.py','recipe.py','pipeline.py','collect.py','reconcile.py','train.py','training_reconcile.py','closure.json','results.json']]
    paths += [PREVIOUS_BUILD/'receipt.json',SERIAL_BUILD/'receipt.json']
    paths += list((PREVIOUS_BUILD.parent/'full54').glob('*-new2-r1/native.json'))+list((PREVIOUS_BUILD.parent/'full54').glob('*-new2-r1/colors.json'))
    return sorted(set(paths))
def generic_evidence(prepared=None):
    measure.admission();r=read(MEASUREMENT/'closure.json');assert r['complete'] and r['accepted']['searchLives']==60 and r['accepted']['idleLives']==5
    assert r['terminalAudit']['sha256']=='36eb25ae90682ac97e821e9429cfce836ee371bb61708a9296e2bd7a0bf31263'
    for p,d in r['evidence'].items():assert sha(p)==d
    for b in r['localRecords'].values():assert sha(b['path'])==b['sha256']
    if prepared is not None:
        for p,d in prepared['reusedEvidenceSha256'].items():assert sha(p)==d
    assert snapshot(DEFAULT_CRATE)==read(READY)['sourceAfter'] and sha(READY)==READY_SHA
    return dict(sourceFiles=75,sourceChangesAgainstGeneric=[],reusedFocusedPassed=38,newFocusedExecutions=0,
        measurementClosure=dict(path=str(MEASUREMENT/'closure.json'),sha256=sha(MEASUREMENT/'closure.json')),
        terminalAudit=r['terminalAudit'],genericReplayLives=60,genericIdleLives=5,original900sAttemptRemainsFailed=True,
        scope='Positive generic option only. Separate600s measurement passed; source03 fixed. No current own-PGO/full54 result or independent cold final-N/R ledger.')
def saved_readiness_check():
    raw=PREVIOUS_BUILD.parent/'full54';paths=sorted(raw.glob('*-new2-r1/native.json'));assert len(paths)==54
    for p in paths:
        r=read(p);o=r['native_post_exec'];roles.validate_snapshot(r['native_pid'],o['tasks'],o['task_names'],o['task_affinities'],2)
        assert read(p.parent/'colors.json')==dict(schema='rook2-colors-readiness-v1',enabled=False)
    first=read(paths[0]);observed=first['native_post_exec'];name=observed['task_names'];assert sorted(name.values()).count('rook2-eval-rese')==1
    # Exercise the actual lookup namespaces used by both rebound native boundaries.
    import copy
    rejected=[]
    for label,boundary in [('native_receipt',native_receipt),('audit_placement',audit_placement)]:
        globals_=boundary.__globals__
        assert globals_['validate_snapshot'] is roles.validate_snapshot and globals_['preexec_mask'] is roles.native_mask_for
        assert globals_['preexec_mask'](2)==[6,14]
        globals_['validate_snapshot'](first['native_pid'],observed['tasks'],name,observed['task_affinities'],2)
        helper=next(t for t in observed['tasks'] if t!=str(first['native_pid']))
        for kind in ['wrong-name','wrong-mask']:
            names=copy.deepcopy(name);masks=copy.deepcopy(observed['task_affinities'])
            if kind=='wrong-name':names[helper]='rook2-eval-pawn'
            else:masks[helper]=[2]
            try:globals_['validate_snapshot'](first['native_pid'],observed['tasks'],names,masks,2)
            except RuntimeError:rejected.append(label+':'+kind)
            else:raise AssertionError('bad budget2 saved fixture admitted')
    return dict(savedBudget2Receipts=54,exactBudget2Role='rook2-eval-rese@6',firstNativeReceipt=dict(path=str(paths[0]),sha256=sha(paths[0])),
        mode1And2Disabled=True,mode3Original=True,mode4ExtraColdWitness=True,fieldsImputed=False,reboundBoundaryFixturesRejected=rejected)
def code_paths():
    own=['common.py','build_adapter.py','account_threads.py','placement_gate.mjs','life.py','recipe.py','train.py','training_reconcile.py','collect.py','reconcile.py','pipeline.py','freeze_source.py','safe_import.py','plan.md','policy.json']
    return sorted(set([HERE/n for n in own]+measure.code_paths()+old.code_paths()+[ROOT/'tools/build.py',Path('/usr/bin/llvm-profdata-19')]))
def prospective():
    paths=code_paths()+[READY]+[DEFAULT_CRATE/n for n in snapshot(DEFAULT_CRATE)]
    protected=baseline();reuse=reused_evidence_paths();evidence=generic_evidence()
    return dict(schema='rook2-full-cache-peer-four-own-pgo-preparation-v1',reviewedSource=True,candidateCrate=str(DEFAULT_CRATE),
        sourceCheckpoint=SOURCE_CHECKPOINT,checkpointKind='source-ready-sha256',candidateSource=snapshot(DEFAULT_CRATE),sourceChangesAgainstGeneric=[],
        trainingModes=TRAINING_MODES,names=NAMES,cases=cases(),pipelineSeconds=3600,protectedArtifacts=protected,
        readinessSemantics=dict(mode1And2='disabled',mode3='original color pair',mode4='original pair metrics plus all3 join_elapsed and cold cachePeerFour witness',inventory='COLOR_PAIR_ONLY'),
        inputSha256={str(p):sha(p) for p in sorted(set(paths))},reusedEvidenceSha256={str(p):sha(p) for p in reuse},evidenceReuse=evidence,savedReadinessCheck=saved_readiness_check(),policy=read(HERE/'policy.json'))
def preparation(path):
    value=read(path);assert value==prospective();return value
def admit_build(directory,image,mode,prepared):
    r,effective=audit.check_build(directory,mode);assert mode in ['instrumented','profile-use'] and r['mode']=='generic'
    assert r['source_sha256_before']==r['source_sha256_after']==prepared['candidateSource']==snapshot(DEFAULT_CRATE) and Path(r['crate'])==DEFAULT_CRATE
    assert sha(image)==r['binary_output']['sha256'] and r['helper_sha256']==sha(ROOT/'tools/build.py')
    assert r['initial_affinity']==r['build_affinity']==r['restored_affinity']==sorted(HELPERS)
    assert r['affinity_adapter']==dict(path=str(BUILD_ADAPTER),sha256=sha(BUILD_ADAPTER),original_tool=str(ROOT/'tools/build.py'),original_tool_sha256=sha(ROOT/'tools/build.py'),only_override='HELPERS',original_helpers=[0,1,2,3,4,5,8,9,10,11,12,13],helpers=sorted(HELPERS))
    assert r['git_metadata_disabled'] is True and r['git_before']==r['git_after']==dict(available=False,disabledByExperiment=True)
    assert not any('feature=' in token for line in (directory/'build.stderr').read_text().splitlines() if 'Running `' in line and '--crate-name rook2 ' in line for token in __import__('shlex').split(line.split('Running `',1)[1].rsplit('`',1)[0]))
    for control in [SERIAL_BUILD,PREVIOUS_BUILD]:
        saved=read(control/'receipt.json')
        for tool in ['rustc','cargo']:
            assert saved['toolchain'][tool]==r['toolchain'][tool] and saved['toolchain'][tool+'_executable_sha256']==r['toolchain'][tool+'_executable_sha256']
    return r,effective
def housekeeping_audit(path,count):return recipe.housekeeping_audit(path,count)
def drift(prepared,profile):
    result={}
    for name,directory in [('serial1',SERIAL_BUILD),('CCC',PREVIOUS_BUILD)]:
        r=read(directory/'receipt.json');before,after=r['source_sha256_before'],prepared['candidateSource']
        result[name]=dict(sourceChanges=sorted(n for n in before.keys()&after.keys() if before[n]!=after[n]),sourceAdded=sorted(after.keys()-before.keys()),sourceRemoved=sorted(before.keys()-after.keys()),profile=r['pgo']['profile'],profileSha256=sha(r['pgo']['profile']),trainingRecord=r['pgo']['training_record'],trainingRecordSha256=sha(r['pgo']['training_record']))
    result['candidate']=dict(profile=str(profile),profileSha256=sha(profile),modes=TRAINING_MODES,trainingLives=432,sourceChangesAgainstGeneric=[])
    return result
def stage_deadline(name,start,deadline,cap):return min(deadline if name=='comparison-audit' else deadline-120*10**9,start+cap*10**9)
def stage_specs(root,prepared_path,start,deadline):
    clock=['--pipeline-start-ns',str(start),'--pipeline-deadline-ns',str(deadline)]
    return [('instrumented-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic','--bin','rook2','--jobs','4','--pgo-generate',str(root/'profile-raw'),'--output',str(root/'instrumented-build')],300),
        ('training',['/usr/bin/python3',str(HERE/'train.py'),'--build',str(root/'instrumented-build'),'--engine',str(root/'rook2-instrumented'),'--preparation',str(prepared_path),*clock,'--output',str(root/'training')],2500),
        ('training-audit',['/usr/bin/python3',str(HERE/'training_reconcile.py'),str(root/'training'),'--pipeline-deadline-ns',str(deadline)],120),
        ('use-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic','--bin','rook2','--jobs','4','--pgo-use',str(root/'training/merged.profdata'),'--training-record',str(root/'training/training.json'),'--ext-tsp-profiled','--output',str(root/'use-build')],300),
        ('comparison',['/usr/bin/python3',str(HERE/'collect.py'),'--preparation',str(prepared_path),'--prepared-run',str(root/'prepared-run.json'),'--output',str(root/'full54')],1900),
        ('comparison-audit',['/usr/bin/python3',str(HERE/'reconcile.py'),str(root/'full54'),'--during-pipeline'],120)]

def equal_bytes(first,second):
    with first.open('rb') as left,second.open('rb') as right:
        while True:
            a,b=left.read(1024*1024),right.read(1024*1024)
            if a!=b:
                return False
            if not a:
                return True

def prepared_run(path,prepared_path,prepared):
    value=read(path)
    assert value['schema']=='rook2-full-cache-peer-four-own-pgo-prepared-run-v1' and value['complete']
    assert value['sourcePreparation']==str(prepared_path) and value['preparationSha256']==sha(prepared_path)
    assert value['source']==prepared['candidateSource'] and value['evidenceReuse']==prepared['evidenceReuse']
    root=path.parent
    start,deadline=value['pipelineStartMonotonicNs'],value['pipelineDeadlineMonotonicNs']
    assert deadline==start+3600*10**9 and start<value['preparedMonotonicNs']<deadline
    for name,digest in value['inputSha256'].items():
        assert sha(name)==digest,name
    for directory,name,mode in [('instrumented-build','rook2-instrumented','instrumented'),('use-build','rook2-pgo','profile-use')]:
        receipt,effective=admit_build(root/directory,root/name,mode,prepared)
        assert value['instrumented' if mode=='instrumented' else 'candidate']==image_layout(root/name)
    assert receipt['pgo']['profile']==str(root/'training/merged.profdata')
    assert receipt['pgo']['training_record']==str(root/'training/training.json')
    training=read(root/'training/training.json')
    proof=read(root/'training/reconciled.json')
    assert proof==value['trainingAudit'] and proof['complete']
    assert proof['schema']=='rook2-full-cache-peer-four-own-pgo-training-audit-v1'
    assert proof['nativeProcesses']==proof['rowBindingsVerified']==proof['rawProfiles']==432
    assert proof['canonicalMergeCount']==proof['independentAuditMergeCount']==1
    assert proof['pipelineStartMonotonicNs']==start and proof['pipelineDeadlineMonotonicNs']==deadline
    assert training['streamEndMonotonicNs']<=proof['auditStartMonotonicNs']<proof['auditEndMonotonicNs']<=value['preparedMonotonicNs']
    assert proof['auditEndMonotonicNs']<=proof['auditDeadlineMonotonicNs']<=deadline
    assert proof['auditDeadlineMonotonicNs']-proof['auditStartMonotonicNs']<=120*10**9
    assert training['complete'] and training['original_lifetimes']==len(training['runs'])==len(training['raw_profiles_sha256'])==432
    assert training['engine_source_sha256']==prepared['candidateSource']
    assert training['modes']==[dict(**mode,originalCases=54) for mode in TRAINING_MODES]
    assert training['canonical_merge_count']==1 and training['instrumented_engine_sha256']==sha(root/'rook2-instrumented')
    assert proof['profileSha256']==training['profile_sha256']==value['profileSha256']==sha(root/'training/merged.profdata')
    for name,digest in proof['rawSha256'].items():
        assert sha(root/'training'/name)==digest
    for mapping in ['raw_profiles_sha256','input_sha256']:
        for name,digest in training[mapping].items():
            assert sha(name)==digest
    remerge=proof['remerge']
    saved=read(remerge['receipt'])
    assert all(remerge[key]==entry for key,entry in saved.items())
    assert sha(remerge['receipt'])==remerge['receiptSha256']
    assert remerge['byteIdentical'] and remerge['independentAuditMergeCount']==1
    assert sha(remerge['profile'])==remerge['profileSha256']==value['profileSha256']
    assert equal_bytes(root/'training/merged.profdata',Path(remerge['profile']))
    for stream in ['stdout','stderr']:
        assert sha(Path(remerge['receipt']).parent/stream)==remerge[stream+'Sha256']
    state=read(root/'pipeline.json')
    assert state['stages'][:4]==value['stages'] and state['sourcePreparation']==prepared
    specs=stage_specs(root,prepared_path,start,deadline)[:4]
    assert [row['stage'] for row in value['stages']]==[row[0] for row in specs]
    previous=start
    for row,(name,command,cap) in zip(value['stages'],specs):
        assert row['argv']==command and row['exit']==0 and row['joined']
        assert previous<=row['capStartMonotonicNs']<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==stage_deadline(name,row['capStartMonotonicNs'],deadline,cap)
        previous=row['endedMonotonicNs']
    return value,receipt,effective
