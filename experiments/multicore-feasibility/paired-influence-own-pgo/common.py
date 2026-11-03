"""Unchanged paired source76 joint-PGO/full54; existing recipes, no process on import."""
import ast,importlib.util,os,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
RECIPE=FEAS/'single-owner-own-pgo'
PRIOR=FEAS/'q-entry-position-borrow-own-pgo'
MEASUREMENT=FEAS/'paired-influence-screen'
TT=FEAS/'tt-prefetch'
DEFAULT_CRATE=SOURCE_ROOT=RAW/'workspaces/paired-influence-20261102-01'
READY=FEAS/'paired-influence/source-ready.json'
READY_SHA=SOURCE_CHECKPOINT='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
SCOPE=Path('/home/legolas/agent-memos/imp2-paired-influence-own-pgo-full54-scope-20261103.md')
SCOPE_SHA='5d1833ec2d66486101f6350e5210fbe73aa2344debd1f8760f0f0d39653d9b95'
TOOL_REVIEW=Path('/home/legolas/agent-memos/imp2-paired-own-pgo-final-tool-review-20261103.md')
TOOL_REVIEW_SHA='a8328c6b03d0211b5fb3e55717d660e79da9822bd468418815ff1b4aa47f8d5a'
GUARD_ENVELOPE_SHA='cffd5c143dd813e41cf530cb050572d359c72e5bdcf1c34bc99016372e379e3f'
SERIAL_BUILD=RAW/'first-main-cutoff-production-20261020-01/use-build'
PREVIOUS_BUILD=RETAINED_BUILD=RAW/'q-entry-position-borrow-own-pgo-20261102-01/use-build'
CURRENT_ROOT=RAW/'full-cache-peer-four-own-pgo-20261102-01'
CURRENT_BUILD=CURRENT_ROOT/'use-build'
SERIAL_IMAGE=SERIAL_BUILD/'rook2-exact'
PREVIOUS_IMAGE=PREVIOUS_BUILD.parent/'rook2-pgo'
CURRENT_IMAGE=CURRENT_ROOT/'rook2-pgo'
SERIAL_SHA='5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
PREVIOUS_SHA='cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf'
CURRENT_SHA='450e0bc5097c55a685b5e6dc37bee66a075877279c35a1b165798a0ce36c4d87'
HELPERS={0,1,8,9,10,11,12,13}
PIPELINE_SECONDS,TRAIN_SECONDS=3000,1500
LIMITS=dict(perLifeSeconds=180,totalSeconds=1800,supervisorPlacementSeconds=10,inputGateSeconds=12)
LIFE_LIMITS=dict(lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,idleNs=250000000)
LIMITS.update(LIFE_LIMITS)
GUARD_SKIP_CASES=['profile-03','profile-12']
GUARD_MINIMUM=0.80
EXCLUSIVE_PREFLIGHT=RAW/'paired-influence-own-pgo-exclusive-preflight-20261103-01.json'
EXCLUSIVE_PREFLIGHT_SHA='47eaf4461b0cab8c907ed10d0ebcc0b6acb07897de1b9ceb5edd0a7b4727a672'
PREFLIGHT_SCRIPT=ROOT/'tools/exclusive_guest_preflight.py'
NAMES=['serial1','ccc3on','current1','new1','current2','new2','current3','new3','current4','new4']
HOOKS=['--owner-local-inventory','--q-owner-local-inventory']
TRAINING_MODES=[dict(variant='new'+str(budget),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget>1 else []),report=False) for budget in [1,2,3,4]]

def module(name,path,binding=None):
    prior=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if prior is None:sys.modules.pop('common',None)
            else:sys.modules['common']=prior
measure=module('paired_pgo_h8_saved_measurement',FEAS/'full-cache-peer-four-measurement/common.py')
old=module('paired_pgo_preserved_recipe',PRIOR/'common.py')
screen=module('paired_pgo_admitted_screen',MEASUREMENT/'common.py')
tt,recipe=old.tt,old.recipe
sha,read,write,snapshot=old.sha,old.read,old.write,old.snapshot
SPEC=measure.SPEC
METRICS=old.METRICS
ACCOUNT=HERE/'account_threads.py'
GATE=TAP=HERE/'placement_gate.mjs'
BUILD_ADAPTER=HERE/'build_adapter.py'
roles=module('paired_pgo_declared_roles',ACCOUNT)
epoch=types.SimpleNamespace(supervisor=lambda image,budget,directory,options:supervisor(image,budget,directory,options))
housekeeping=measure.housekeeping
ownership,SingleLifeOwner=measure.ownership,measure.SingleLifeOwner
image_layout=old.image_layout
source=screen.admit.source

placement_globals=dict(measure.audit_placement.__globals__,ACCOUNT=ACCOUNT,GATE=GATE,HELPERS=set(HELPERS),IDLE_GATE=HERE/'life.py',preexec_mask=roles.native_mask_for,validate_snapshot=roles.validate_snapshot)
_base_placement=types.FunctionType(measure.audit_placement.__code__,placement_globals,measure.audit_placement.__name__,measure.audit_placement.__defaults__,measure.audit_placement.__closure__)
audit_placement=_base_placement
native_globals=dict(measure.native_receipt.__globals__,ACCOUNT=ACCOUNT,HELPERS=set(HELPERS),preexec_mask=roles.native_mask_for,validate_snapshot=roles.validate_snapshot,audit_placement=audit_placement)
native_receipt=types.FunctionType(measure.native_receipt.__code__,native_globals,measure.native_receipt.__name__,measure.native_receipt.__defaults__,measure.native_receipt.__closure__)
lifetime_globals=dict(measure.audit.lifetime.__globals__,ACCOUNT=ACCOUNT,TAP=TAP,native_receipt=native_receipt)
_raw_lifetime=types.FunctionType(measure.audit.lifetime.__code__,lifetime_globals,measure.audit.lifetime.__name__,measure.audit.lifetime.__defaults__,measure.audit.lifetime.__closure__)
def search_guard(row,budget):
    import math
    cpu,wall=row['wholeCpuSeconds'],row['wholeWallNs'];assert math.isfinite(cpu) and cpu>=0 and type(wall) is int and wall>0
    ratio=cpu/(wall/1e9)
    applicable=budget==1 and row['case'] not in GUARD_SKIP_CASES
    return dict(applicable=applicable,reason='fixed52case-cohort' if applicable else 'fixed-short-case' if budget==1 else 'budget-not1',ratio=ratio,minimum=GUARD_MINIMUM,accepted=ratio>=GUARD_MINIMUM if applicable else None)
def enforce_search_guard(row):
    guard=row['environmentGuard'];assert guard==search_guard(row,row['requestedThreads'])
    if guard['applicable']:assert guard['accepted'],'fixed-cohort CPU/wall guard failed; preserve whole stream, no filtering/retry'
def aggregate_guards(rows):
    result=[]
    for name in sorted({r['variant'] for r in rows if r['requestedThreads']==1}):
        selected=[r for r in rows if r['variant']==name];assert len(selected)==54 and {r['case'] for r in selected}==set(cases())
        cpu=sum(r['wholeCpuSeconds'] for r in selected);wall=sum(r['wholeWallNs'] for r in selected);ratio=cpu/(wall/1e9)
        result.append(dict(variant=name,caseCount=54,includesShortCases=True,wholeCpuSeconds=cpu,wholeWallNs=wall,ratio=ratio,minimum=GUARD_MINIMUM,accepted=ratio>=GUARD_MINIMUM))
    return result
def enforce_aggregate_guards(rows):
    result=aggregate_guards(rows);assert all(r['accepted'] for r in result),'weightedfull54 CPU/wall guard failed; all samples retained'
    return result

def _owned_lifetime(directory,row,*args,**kwargs):
    result=_raw_lifetime(directory,row,*args,**kwargs);own=read(directory/'ownership.json');wait=own['wait']
    assert own['complete'] and own['failure'] is None and not any(k in own for k in ['cleanup','cleanupFailure','closeFailure'])
    assert row['ownershipSha256']==sha(directory/'ownership.json') and own['pid']==wait['pid']==row['replayRunnerPid'] and wait['exit']==wait['waitStatus']==row['replayRunnerExit']==0
    assert not Path('/proc/'+str(wait['pid'])).exists()
    assert row['environmentGuard']==search_guard(row,row['requestedThreads'])
    return result
audit=types.SimpleNamespace(lifetime=_owned_lifetime,check_build=measure.audit.check_build)
colors_report=measure.colors_report
readiness_summary=old.readiness_summary
def readiness(directory,row,budget,enabled,idle=False):
    assert not enabled and row is None and not (directory/'colors.json').exists();return None
def enabled_readiness(rows,modes):return []
def environment(stack=False):return measure.environment(stack)
def clean_environment():return environment()
def supervisor(image,budget,directory,options):return ['/usr/bin/python3',str(ACCOUNT),'--engine',str(image),'--record',str(directory/'native.json'),'--known-single-process','--thread-budget',str(budget),*options]
LIFE=module('paired_pgo_profile_and_idle_life',HERE/'life.py',sys.modules[__name__])
def run_lifetime(directory,step,image,variant,deadline,hashes,profile_pattern=None):
    cfg=dict(variant,path=str(image),sha256=sha(image),report=False)
    return LIFE.run(directory,step,cfg,int(deadline*10**9),hashes,[],profile_pattern)
def cases():
    rows=[r['id'] for r in read(SPEC/'workloads.json')['cases']];assert len(rows)==len(set(rows))==54;return rows
def training_schedule():
    rows=[]
    for index,case in enumerate(cases()):
        rotation=index%4
        for mode in TRAINING_MODES[rotation:]+TRAINING_MODES[:rotation]:rows.append(dict(case=case,variant=mode['variant'],budget=mode['budget'],options=list(mode['options'])))
    assert len(rows)==len({(r['case'],r['variant']) for r in rows})==216;return rows
def variants(candidate):
    result={'serial1':dict(path=str(SERIAL_IMAGE),budget=1,options=[],report=False),'ccc3on':dict(path=str(PREVIOUS_IMAGE),budget=3,options=['--threads=3',*HOOKS,'--tt-prefetch'],report=False)}
    for budget in [1,2,3,4]:
        for prefix,image in [('current',CURRENT_IMAGE),('new',candidate)]:
            result[prefix+str(budget)]=dict(path=str(image),budget=budget,options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget>1 else []),report=False)
    assert list(result)==NAMES;return result
def schedule():
    rows=[]
    for index,case in enumerate(cases()):rows += [dict(case=case,variant=name,warmup=False,repeat=1) for name in NAMES[index%10:]+NAMES[:index%10]]
    assert len(rows)==len({(r['case'],r['variant']) for r in rows})==540;return rows

def baseline():
    result=old.baseline()
    bmi_root=RAW/'bmi1-influence-direct-own-pgo-20261103-01'
    controls=[(SERIAL_BUILD,SERIAL_IMAGE,SERIAL_SHA),(PREVIOUS_BUILD,PREVIOUS_IMAGE,PREVIOUS_SHA),(CURRENT_BUILD,CURRENT_IMAGE,CURRENT_SHA),
        (bmi_root/'use-build',bmi_root/'rook2-pgo','af9658e0049d962f1d7b5566e80e4e5d29251d40a3fd5d44626d1d75c9802fe9')]
    for directory,image,digest in controls:
        r=read(directory/'receipt.json');assert sha(image)==r['binary_output']['sha256']==digest
        result[str(image)]=digest;result[str(directory/'receipt.json')]=sha(directory/'receipt.json')
        for path,d in r['pgo']['input_sha256_before'].items():assert sha(path)==d;result[path]=d
    for path,digest in read(MEASUREMENT/'closure.json')['evidence'].items():assert sha(path)==digest;result[path]=digest
    return result

def reused_evidence_paths():
    r=read(MEASUREMENT/'closure.json');paths=[MEASUREMENT/n for n in ['report.md','results.json','closure.json','common.py','pipeline.py','audit.py','safe_import.py','plan.md','life.py']]
    paths+=list(map(Path,r['evidence']))+list(map(Path,r['frozenInputSha256']))+[READY,SCOPE,CURRENT_ROOT/'full54/result.json',CURRENT_ROOT/'pipeline.json']
    paths += [PRIOR/n for n in ['common.py','recipe.py','pipeline.py','collect.py','reconcile.py','train.py','training_reconcile.py','closure.json','results.json']]
    paths += [CURRENT_BUILD/'receipt.json',PREVIOUS_BUILD/'receipt.json',SERIAL_BUILD/'receipt.json']
    paths += list((PREVIOUS_BUILD.parent/'full54').glob('*-new2-r1/native.json'))
    return sorted(set(paths))

def generic_evidence(prepared=None):
    screen.admission();r=read(MEASUREMENT/'closure.json')
    assert r['complete'] and r['originalPipelineComplete'] and r['independentTerminalComplete']
    assert sha(MEASUREMENT/'closure.json')=='18c821f74ac1def1ee53ffb41d5a3ff2d596bcda54c119d3ac9bfc524925274c'
    assert r['counts']==dict(native=64,search=60,warmup=12,measured=48,idle=4,mode1Guards=30,orderedPosts=700,retries=0,failures=0)
    assert r['terminalAudit']['sha256']=='9e54b0b893aae72f7075c1d212d233823207237305ea58d64950197f7e1f5e40'
    for path,digest in r['evidence'].items():assert sha(path)==digest
    if prepared is not None:
        for path,digest in prepared['reusedEvidenceSha256'].items():assert sha(path)==digest
    assert snapshot(DEFAULT_CRATE)==read(READY)['sourceAfter'] and sha(READY)==READY_SHA
    return dict(sourceFiles=76,sourceChangesAgainstGeneric=[],reusedFocusedPassed=6,newFocusedExecutions=0,
        measurementClosure=dict(path=str(MEASUREMENT/'closure.json'),sha256=sha(MEASUREMENT/'closure.json')),terminalAudit=r['terminalAudit'],
        admissionClosure=screen.bind(screen.CLOSURE),admissionEvidenceFiles=126,genericReplayLives=60,genericIdleLives=4,
        scope='Bounded paired generic evidence reused; unchanged source76. No current own-PGO result/independent cold N/R ledger or per-PGO opcode trace.')
def guard_envelope():
    path=CURRENT_ROOT/'full54/result.json';assert sha(path)==GUARD_ENVELOPE_SHA;state=read(path);result={}
    for name in ['serial1','ccc1off','new1off']:
        rows=[r for r in state['runs'] if r['variant']==name];assert len(rows)==54
        ratios=[r['wholeCpuSeconds']/(r['wholeWallNs']/1e9) for r in rows]
        assert {r['case'] for r in rows if r['wholeWallNs']<100000000}==set(GUARD_SKIP_CASES)
        long=[r for r in rows if r['case'] not in GUARD_SKIP_CASES]
        result[name]=dict(minRatio=min(ratios),weightedRatio=sum(r['wholeCpuSeconds'] for r in rows)/(sum(r['wholeWallNs'] for r in rows)/1e9),long52MinRatio=min(r['wholeCpuSeconds']/(r['wholeWallNs']/1e9) for r in long))
    return dict(evidence=dict(path=str(path),sha256=sha(path)),fixedExcludedCases=GUARD_SKIP_CASES,perLifeThreshold=GUARD_MINIMUM,activeCohortCases=52,activePerLifeChecks=208,activeShortCaseInapplicable=8,idleInapplicable=10,aggregateChecks=4,aggregateIncludesAll54=True,referenceEnvelope=result,noPostDataDurationSelection=True)
def saved_readiness_check():
    paths=sorted((PREVIOUS_BUILD.parent/'full54').glob('*-new2-r1/native.json'));assert len(paths)==54
    first=read(paths[0]);observed=first['native_post_exec'];names=observed['task_names'];assert list(names.values()).count('rook2-eval-rese')==1
    rejected=[]
    import copy
    for label,boundary in [('native_receipt',native_receipt),('audit_placement',_base_placement)]:
        namespace=boundary.__globals__;assert namespace['validate_snapshot'] is roles.validate_snapshot and namespace['preexec_mask'](2)==[6,14]
        namespace['validate_snapshot'](first['native_pid'],observed['tasks'],names,observed['task_affinities'],2)
        helper=next(t for t in observed['tasks'] if t!=str(first['native_pid']))
        for kind in ['wrong-name','wrong-mask']:
            n=copy.deepcopy(names);m=copy.deepcopy(observed['task_affinities'])
            if kind=='wrong-name':n[helper]='rook2-eval-pawn'
            else:m[helper]=[2]
            try:namespace['validate_snapshot'](first['native_pid'],observed['tasks'],n,m,2)
            except RuntimeError:rejected.append(label+':'+kind)
            else:raise AssertionError('bad budget2 fixture accepted')
    return dict(savedBudget2Receipts=54,exactBudget2Role='rook2-eval-rese@6',firstNativeReceipt=dict(path=str(paths[0]),sha256=sha(paths[0])),reboundBoundaryFixturesRejected=rejected,coldReportsAbsent=True,existingNativeSamplerUnchanged=True)
def code_paths():
    own=['common.py','build_adapter.py','account_threads.py','placement_gate.mjs','life.py','recipe.py','train.py','training_reconcile.py','collect.py','reconcile.py','pipeline.py','freeze_source.py','safe_import.py','plan.md','policy.json']
    return sorted(set([HERE/n for n in own]+measure.code_paths()+old.code_paths()+screen.code_paths()+[ROOT/'tools/build.py',Path('/usr/bin/llvm-profdata-19')]))
def preflight():
    if EXCLUSIVE_PREFLIGHT is None:return None
    path=Path(EXCLUSIVE_PREFLIGHT);assert sha(path)==EXCLUSIVE_PREFLIGHT_SHA
    value=read(path);assert value['complete'] and value['failure'] is None and value['reservedCpus']==[2,4,6,14]
    assert not value['busyUserThreadsObservedOnReservedCpus'] and all(value['priorPidsAbsent'].values())
    assert value['housekeepingCpus']==value['selfAffinity']==sorted(HELPERS)
    assert value['sampleEndedMonotonicNs']-value['sampleStartedMonotonicNs']>=10**9
    assert Path(value['sourceScript']['path'])==PREFLIGHT_SCRIPT and sha(PREFLIGHT_SCRIPT)==value['sourceScript']['sha256']
    return dict(path=str(path),sha256=EXCLUSIVE_PREFLIGHT_SHA)
def prospective():
    assert sha(SCOPE)==SCOPE_SHA
    paths=code_paths()+[READY,SCOPE]+[DEFAULT_CRATE/n for n in snapshot(DEFAULT_CRATE)];protected=baseline();reuse=reused_evidence_paths();evidence=generic_evidence();exclusive=preflight()
    review=None
    if TOOL_REVIEW is not None:
        assert sha(TOOL_REVIEW)==TOOL_REVIEW_SHA;review=dict(path=str(TOOL_REVIEW),sha256=TOOL_REVIEW_SHA);paths.append(TOOL_REVIEW)
    if exclusive is not None:paths += [Path(exclusive['path']),PREFLIGHT_SCRIPT]
    return dict(schema='rook2-paired-influence-own-pgo-preparation-v1',reviewedSource=True,candidateCrate=str(DEFAULT_CRATE),sourceCheckpoint=SOURCE_CHECKPOINT,checkpointKind='source-ready-sha256',candidateSource=snapshot(DEFAULT_CRATE),sourceChangesAgainstGeneric=[],trainingModes=TRAINING_MODES,trainingSchedule=training_schedule(),names=NAMES,cases=cases(),pipelineSeconds=3000,protectedArtifacts=protected,readinessSemantics=dict(allBudgets='cold report absent; existing unconditional research sampler unchanged',inventory='unchanged'),inputSha256={str(p):sha(p) for p in sorted(set(paths))},reusedEvidenceSha256={str(p):sha(p) for p in reuse},evidenceReuse=evidence,savedReadinessCheck=saved_readiness_check(),environmentGuard=guard_envelope(),freshParentPreflightRequired=True,exclusivePreflight=exclusive,scopeMemo=dict(path=str(SCOPE),sha256=SCOPE_SHA),sourceToolReview=review,policy=read(HERE/'policy.json'),pendingFinalInputs=[name for name,ready in [('independentToolReview',review is not None),('exclusivePreflight',exclusive is not None)] if not ready])
def preparation(path):
    value=read(path);assert not value['pendingFinalInputs'] and value==prospective();return value

def admit_build(directory,image,mode,prepared):
    r,effective=audit.check_build(directory,mode);assert mode in ['instrumented','profile-use'] and r['mode']=='generic'
    assert r['source_sha256_before']==r['source_sha256_after']==prepared['candidateSource']==snapshot(DEFAULT_CRATE) and Path(r['crate'])==DEFAULT_CRATE
    assert sha(image)==r['binary_output']['sha256'] and r['helper_sha256']==sha(ROOT/'tools/build.py')
    assert r['initial_affinity']==r['build_affinity']==r['restored_affinity']==sorted(HELPERS)
    assert r['affinity_adapter']==dict(path=str(BUILD_ADAPTER),sha256=sha(BUILD_ADAPTER),original_tool=str(ROOT/'tools/build.py'),original_tool_sha256=sha(ROOT/'tools/build.py'),only_override='HELPERS',original_helpers=[0,1,2,3,4,5,8,9,10,11,12,13],helpers=sorted(HELPERS))
    assert r['git_metadata_disabled'] is True and r['git_before']==r['git_after']==dict(available=False,disabledByExperiment=True)
    assert not any('feature=' in token for line in (directory/'build.stderr').read_text().splitlines() if 'Running `' in line and '--crate-name rook2 ' in line for token in __import__('shlex').split(line.split('Running `',1)[1].rsplit('`',1)[0]))
    for control in [SERIAL_BUILD,PREVIOUS_BUILD,CURRENT_BUILD]:
        saved=read(control/'receipt.json')
        for tool in ['rustc','cargo']:
            assert saved['toolchain'][tool]==r['toolchain'][tool] and saved['toolchain'][tool+'_executable_sha256']==r['toolchain'][tool+'_executable_sha256']
    return r,effective
_housekeeping=recipe.housekeeping_audit
housekeeping_audit=types.FunctionType(_housekeeping.__code__,dict(_housekeeping.__globals__,HELPERS=set(HELPERS)),_housekeeping.__name__,_housekeeping.__defaults__,_housekeeping.__closure__)
def drift(prepared,profile):
    result={}
    for name,directory in [('serial1',SERIAL_BUILD),('CCC',PREVIOUS_BUILD),('current4',CURRENT_BUILD)]:
        r=read(directory/'receipt.json');before,after=r['source_sha256_before'],prepared['candidateSource']
        result[name]=dict(sourceChanges=sorted(n for n in before.keys()&after.keys() if before[n]!=after[n]),sourceAdded=sorted(after.keys()-before.keys()),sourceRemoved=sorted(before.keys()-after.keys()),profile=r['pgo']['profile'],profileSha256=sha(r['pgo']['profile']),trainingRecord=r['pgo']['training_record'],trainingRecordSha256=sha(r['pgo']['training_record']))
    result['candidate']=dict(profile=str(profile),profileSha256=sha(profile),modes=TRAINING_MODES,trainingLives=216,sourceChangesAgainstGeneric=[])
    return result
def stage_deadline(name,start,deadline,cap):return min(deadline if name=='comparison-audit' else deadline-120*10**9,start+cap*10**9)
def stage_specs(root,prepared_path,start,deadline):
    clock=['--pipeline-start-ns',str(start),'--pipeline-deadline-ns',str(deadline)]
    return [('instrumented-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic','--bin','rook2','--jobs','4','--pgo-generate',str(root/'profile-raw'),'--output',str(root/'instrumented-build')],300),
        ('training',['/usr/bin/python3',str(HERE/'train.py'),'--build',str(root/'instrumented-build'),'--engine',str(root/'rook2-instrumented'),'--preparation',str(prepared_path),*clock,'--output',str(root/'training')],1500),
        ('training-audit',['/usr/bin/python3',str(HERE/'training_reconcile.py'),str(root/'training'),'--pipeline-deadline-ns',str(deadline)],120),
        ('use-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic','--bin','rook2','--jobs','4','--pgo-use',str(root/'training/merged.profdata'),'--training-record',str(root/'training/training.json'),'--ext-tsp-profiled','--output',str(root/'use-build')],300),
        ('comparison',['/usr/bin/python3',str(HERE/'collect.py'),'--preparation',str(prepared_path),'--prepared-run',str(root/'prepared-run.json'),'--output',str(root/'full54')],1800),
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
    assert value['schema']=='rook2-paired-influence-own-pgo-prepared-run-v1' and value['complete']
    assert value['sourcePreparation']==str(prepared_path) and value['preparationSha256']==sha(prepared_path)
    assert value['source']==prepared['candidateSource'] and value['evidenceReuse']==prepared['evidenceReuse']
    root=path.parent
    start,deadline=value['pipelineStartMonotonicNs'],value['pipelineDeadlineMonotonicNs']
    assert deadline==start+3000*10**9 and start<value['preparedMonotonicNs']<deadline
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
    assert proof['schema']=='rook2-paired-influence-own-pgo-training-audit-v1'
    assert proof['nativeProcesses']==proof['rowBindingsVerified']==proof['rawProfiles']==216
    assert proof['canonicalMergeCount']==proof['independentAuditMergeCount']==1
    assert proof['pipelineStartMonotonicNs']==start and proof['pipelineDeadlineMonotonicNs']==deadline
    assert training['streamEndMonotonicNs']<=proof['auditStartMonotonicNs']<proof['auditEndMonotonicNs']<=value['preparedMonotonicNs']
    assert proof['auditEndMonotonicNs']<=proof['auditDeadlineMonotonicNs']<=deadline
    assert proof['auditDeadlineMonotonicNs']-proof['auditStartMonotonicNs']<=120*10**9
    assert training['complete'] and training['original_lifetimes']==len(training['runs'])==len(training['raw_profiles_sha256'])==216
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
