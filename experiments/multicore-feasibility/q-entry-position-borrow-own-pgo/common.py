"""Fixed unchanged-source Q-entry-borrow own-PGO/full54 contracts; imports start no process."""
import ast
import importlib.util
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RECIPE=HERE.parent/'single-owner-own-pgo'
TT=HERE.parent/'tt-prefetch'
DEFAULT_CRATE=Path('/home/legolas/rook2-experiments/workspaces/q-entry-position-borrow-20261102-01')
SERIAL_BUILD=Path('/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/use-build')
PREVIOUS_BUILD=Path('/home/legolas/rook2-experiments/q-checker-handoff-own-pgo-20261102-01/use-build')
# The unchanged training auditor imports its historical control name.
RETAINED_BUILD=PREVIOUS_BUILD
SERIAL_IMAGE=SERIAL_BUILD/'rook2-exact'
PREVIOUS_IMAGE=PREVIOUS_BUILD.parent/'rook2-pgo'
SERIAL_SHA='5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
PREVIOUS_SHA='9287c579635cc224c84449fc59a74f632db0d2859110cb561935cd88bca5348b'
SOURCE_CHECKPOINT='19a1c1b83f6875064afc0b1677cb0c3e6d5bf303'
PIPELINE_SECONDS,TRAIN_SECONDS=3600,2400
LIMITS=dict(perLifeSeconds=180,totalSeconds=1800,supervisorPlacementSeconds=10,inputGateSeconds=12)
METRICS=['searchWallNs','wholeCpuSeconds','wholeWallNs','nonSearchWallNs','rssKiB']
NAMES=['serial1','previous1','previous2','previous3','new1','new2','new3']
HOOKS=['--owner-local-inventory','--q-owner-local-inventory']
TRAINING_MODES=[dict(variant=state+str(budget),budget=budget,
    options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if state=='on' else []))
    for budget in [1,2,3] for state in ['off','on']]


def module(name,path,binding=None):
    previous=sys.modules.get('common')
    try:
        if binding is not None:
            sys.modules['common']=binding
        spec=importlib.util.spec_from_file_location(name,path)
        value=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(value)
        return value
    finally:
        if binding is not None:
            if previous is None:
                sys.modules.pop('common',None)
            else:
                sys.modules['common']=previous


tt=module('tt_pgo_saved_tt_common',TT/'common.py')
recipe=module('tt_pgo_saved_recipe_common',RECIPE/'common.py')
sha,read,write,snapshot=tt.sha,tt.read,tt.write,tt.snapshot
HELPERS,ACCOUNT,GATE,TAP,SPEC=tt.HELPERS,tt.ACCOUNT,tt.GATE,tt.TAP,tt.SPEC
BUILD_ADAPTER=tt.BUILD_ADAPTER
audit,audit_placement,native_receipt=tt.audit,tt.audit_placement,tt.native_receipt
housekeeping,supervisor=tt.housekeeping,recipe.supervisor
readiness,readiness_summary=tt.readiness,tt.readiness_summary
image_layout,colors_report=tt.image_layout,recipe.colors_report
check_task_masks=recipe.check_task_masks
stop_owned=recipe.stop_owned
PRIOR_SETUP=HERE.parent/'q-checker-handoff-own-pgo'
prior_pgo=module('entry_borrow_prior_pgo_common',PRIOR_SETUP/'common.py')


def baseline():
    result=prior_pgo.baseline()
    for directory in [SERIAL_BUILD,PREVIOUS_BUILD]:
        for path,digest in read(directory/'receipt.json')['pgo']['input_sha256_before'].items():
            assert path not in result or result[path]==digest
            assert sha(path)==digest
            result[path]=digest
    assert sha(SERIAL_IMAGE)==result[str(SERIAL_IMAGE)]==SERIAL_SHA
    assert sha(PREVIOUS_IMAGE)==PREVIOUS_SHA
    result[str(PREVIOUS_IMAGE)]=PREVIOUS_SHA
    return result


def cases():
    result=[row['id'] for row in read(SPEC/'workloads.json')['cases']]
    assert len(result)==len(set(result))==54
    return result


def variants(candidate):
    result={'serial1':dict(path=str(SERIAL_IMAGE),budget=1,options=[],report=False)}
    for budget in [1,2,3]:
        result['previous'+str(budget)]=dict(path=str(PREVIOUS_IMAGE),budget=budget,
            options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget in [2,3] else []),report=True)
    for budget in [1,2,3]:
        result['new'+str(budget)]=dict(path=str(candidate),budget=budget,
            options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if budget in [2,3] else []),report=True)
    assert list(result)==NAMES
    return result


def schedule():
    result=[]
    for index,case in enumerate(cases()):
        rotation=index%7
        result += [dict(case=case,variant=name,warmup=False,repeat=1) for name in NAMES[rotation:]+NAMES[:rotation]]
    assert len(result)==378
    return result


def code_paths():
    own=[HERE/name for name in ['common.py','recipe.py','freeze_source.py','pipeline.py','train.py',
        'training_reconcile.py','collect.py','reconcile.py']]
    return sorted(set(own+tt.code_paths()+recipe.code_paths()+[TT/'continue_common.py',TT/'continue_lowering.py',
        TT/'continue_reconcile.py',TT/'continue_pipeline.py',TT/'continue_freeze.py']+prior_pgo.code_paths()))


SCREEN=HERE.parent/'q-entry-position-borrow-screen'
CANDIDATE_SETUP=HERE.parent/'q-entry-position-borrow'
SCREEN_RAW=Path('/home/legolas/rook2-experiments/q-entry-position-borrow-screen-20261102-01')
SCREEN_PREPARATION=Path('/home/legolas/rook2-experiments/q-entry-position-borrow-screen-preparation-20261102-01.json')
PREVIOUS_RAW=PREVIOUS_BUILD.parent
SCREEN_FINAL={'screen-report.md':'9aaee81e71657059adcd18a8a478df084c5249e4972b115fb4c373ac10f53c73',
    'screen-results.json':'d92efedc56f810319cf7326824103c41bec67c78fe606b8962da8cb44872b7fd',
    'screen-closure.json':'ecaba8cc8ccd69623f7cca1641f802a7588beb1f2a23cb8eb0458b7626660b1f'}
screen_common=module('entry_borrow_pgo_screen_common',SCREEN/'screen_common.py')
previous_screen_binding=sys.modules.get('screen_common')
try:
    sys.modules['screen_common']=screen_common
    screen_audit=module('entry_borrow_pgo_screen_audit',SCREEN/'screen_audit.py')
finally:
    if previous_screen_binding is None:sys.modules.pop('screen_common',None)
    else:sys.modules['screen_common']=previous_screen_binding


def reused_evidence_paths():
    _,paths=screen_common.candidate_evidence(read(CANDIDATE_SETUP/'source-ready.json'))
    paths += [CANDIDATE_SETUP/name for name in ['source-ready.json','source.patch','README.md','preparation.json','report.md','results.json','closure.json']]
    paths += [SCREEN/name for name in SCREEN_FINAL]
    paths += [SCREEN/name for name in ['screen_common.py','screen_audit.py','screen.py','screen_life.py','screen-plan.md']]
    paths += [SCREEN_PREPARATION]
    paths += [SCREEN_RAW/name for name in ['plan.json','result.json','housekeeping.json','audit.json',
        'terminal-audit.json','audit-terminal.json','audit.stdout','audit.stderr','closeout-hashes.json']]
    paths += [Path(path) for path in read(SCREEN_RAW/'closeout-hashes.json')['hashes']]
    paths += [PRIOR_SETUP/name for name in ['preparation.json','report.md','results.json','closure.json']]
    paths += [PREVIOUS_RAW/'full54/plan.json',PREVIOUS_RAW/'full54/result.json',PREVIOUS_RAW/'pipeline.json',
        PREVIOUS_RAW/'reconciled.json',PREVIOUS_RAW/'prepared-run.json',PREVIOUS_BUILD/'receipt.json',PREVIOUS_BUILD/'build.stderr',
        SERIAL_BUILD/'receipt.json',SERIAL_BUILD/'build.stderr']
    paths += list((PREVIOUS_RAW/'full54').glob('*/colors.json'))
    return sorted(set(paths))


def generic_evidence(prepared):
    for path,digest in prepared['reusedEvidenceSha256'].items():assert sha(path)==digest,path
    assert all(str(path) in prepared['reusedEvidenceSha256'] for path in reused_evidence_paths())
    ready=read(CANDIDATE_SETUP/'source-ready.json')
    assert sha(CANDIDATE_SETUP/'source-ready.json')==screen_common.CANDIDATE_READY_SHA
    assert prepared['candidateSource']==ready['sourceAfter']==snapshot(DEFAULT_CRATE) and len(prepared['candidateSource'])==71
    focus,_=screen_common.candidate_evidence(ready)
    for name,digest in SCREEN_FINAL.items():assert sha(SCREEN/name)==digest
    assert sha(SCREEN_PREPARATION)=='c8a6510cfa9b3cbb5f61e206080fd758d220dd5c29f3f6f3ed4bc504379de324'
    closure=read(SCREEN/'screen-closure.json')
    assert closure['complete'] and closure['allHashBindingsVerified'] and closure['actualNativePipelineExit']==0
    assert closure['counts']['nativeLives']==60 and closure['counts']['orderedPosts']==700
    checked=screen_audit.audit_run(SCREEN_RAW,collection_stage=False)
    saved=read(SCREEN_RAW/'terminal-audit.json')
    assert all(saved[key]==value for key,value in checked.items())
    assert checked['complete'] and checked['searchLives']==checked['nativeExit0']==60 and checked['orderedPosts']==700
    previous=read(PREVIOUS_RAW/'reconciled.json')
    assert sha(PREVIOUS_RAW/'reconciled.json')=='f331b3f5d4360002777e8c9c93b915397e0b44bfb068d2d45a199fd6f2ae4066'
    assert previous['complete'] and previous['replayLives']==540 and previous['trainingLives']==324
    assert previous['source']==ready['sourceBefore'] and previous['images']['on3']['sha256']==PREVIOUS_SHA
    assert sha(PREVIOUS_IMAGE)==PREVIOUS_SHA
    assert sha(PRIOR_SETUP/'closure.json')=='457ec89c75872e7f2a0c41dfb6e773a9d38299c680de25eeb70acf5de9ecebae'
    return dict(sourceFiles=71,sourceChangesAgainstGeneric=[],reusedFocusedPassed=51,newFocusedExecutions=0,
        focused=focus,genericReplayLives=60,genericAudit=str(SCREEN_RAW/'terminal-audit.json'),
        genericAuditSha256=sha(SCREEN_RAW/'terminal-audit.json'),genericImageSha256=screen_common.CANDIDATE_SHA,
        screenFinalSha256=SCREEN_FINAL,previousPgoAudit=dict(path=str(PREVIOUS_RAW/'reconciled.json'),sha256=sha(PREVIOUS_RAW/'reconciled.json')),
        previousOriginalPipelineComplete=True,
        scope='Saved generic screen, prefetch ON budgets1/3, exact semantic wire/work projections; no independent final N/R ledger, generic rerun or PGO-image lowering claim.')


def enabled_readiness(rows,modes):
    # Disabled1/2 reports are validated by readiness() per life, never zero-filled.
    return [dict(case=row['case'],variant=row['variant'],**readiness_summary([row]))
        for row in rows if modes[row['variant']]['report'] and modes[row['variant']]['budget']==3]


def saved_readiness_check():
    import copy
    base=PREVIOUS_RAW/'full54'
    plan,result=read(base/'plan.json'),read(base/'result.json')
    assert result['complete'] and len(result['runs'])==540
    counts=dict(absent=0,disabled=0,enabled=0)
    enabled=[]
    for index,(step,row) in enumerate(zip(plan['schedule'],result['runs'])):
        mode=plan['variants'][step['variant']]
        directory=base/f'{index:03d}-{step["case"]}-{step["variant"]}-r1'
        value=readiness(directory,row['colors'],mode['budget'],mode['report'])
        key='absent' if value is None else ('enabled' if value['enabled'] else 'disabled')
        counts[key]+=1
        if key=='enabled': enabled.append(row)
    assert counts==dict(absent=54,disabled=324,enabled=162)
    summary=enabled_readiness(result['runs'],plan['variants'])
    assert len(summary)==162 and all(plan['variants'][row['variant']]['budget']==3 for row in summary)
    # Alter only an in-memory copy: absent mandatory enabled data must fail,
    # never become an imputed zero. Saved bytes remain untouched.
    required=['dispatches','sampled_dispatches','completed_samples','discarded_samples',
        'failed_samples','owner_missing_samples','paired_samples','owner_ready_at_or_after_both',
        'sides_after_owner','white_last','black_last','sides_tied','metrics']
    rejected=[]
    for key in required:
        row=copy.deepcopy(enabled[0]);del row['colors']['report'][key]
        try: enabled_readiness([row],plan['variants'])
        except KeyError: rejected.append(key)
        else: raise AssertionError('missing enabled readiness field accepted: '+key)
    return dict(savedPlanSha256=sha(base/'plan.json'),savedResultSha256=sha(base/'result.json'),
        validatedReports=counts,summaries=162,missingEnabledFieldsRejected=rejected,
        disabledFieldsImputed=False,scope='Saved JSON/Python only; no native rerun or saved-file mutation.')


def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-q-entry-position-borrow-own-pgo-preparation-v1'
    assert value['reviewedSource'] is True
    assert value['sourceCheckpoint']==SOURCE_CHECKPOINT and value['candidateCrate']==str(DEFAULT_CRATE)
    assert value['candidateSource']==snapshot(DEFAULT_CRATE) and len(value['candidateSource'])==71
    assert value['trainingModes']==TRAINING_MODES and value['names']==NAMES and value['cases']==cases()
    assert value['protectedArtifacts']==baseline() and value['pipelineSeconds']==3600
    assert read(HERE/'policy.json')==dict(trainingLives=324,comparisonLives=378,totalNewNativeLives=702,
        originalCases=54,trainingModes=TRAINING_MODES,names=NAMES,pipelineSeconds=3600,
        trainingSeconds=2400,comparisonSeconds=1800,perLifeSeconds=180,rawProfileBytes=268435456,
        canonicalMerges=1,independentRemerges=1,observationsPerCell=1,warmups=0,idleProbes=0,
        ownerCpu=14,helperCpus=[6,4],housekeepingCpus=sorted(HELPERS),repeat=False,
        tuning=False,qualification=False,adoption=False,gainThreshold=None)
    for required in code_paths()+[HERE/'plan.md',HERE/'policy.json']:
        assert value['inputSha256'][str(required)]==sha(required)
    for name,digest in value['inputSha256'].items():
        assert sha(name)==digest,name
    assert generic_evidence(value)==value['evidenceReuse']
    assert saved_readiness_check()==value['savedReadinessCheck']
    return value


def admit_build(directory,image,mode,prepared):
    receipt,effective=audit.check_build(directory,mode)
    assert mode in ['instrumented','profile-use'] and receipt['mode']=='generic'
    assert receipt['source_sha256_before']==receipt['source_sha256_after']==prepared['candidateSource']==snapshot(DEFAULT_CRATE)
    assert Path(receipt['crate']).resolve()==DEFAULT_CRATE and sha(image)==receipt['binary_output']['sha256']
    assert receipt['helper_sha256']==sha(ROOT/'tools/build.py')
    assert receipt['initial_affinity']==receipt['build_affinity']==receipt['restored_affinity']==sorted(HELPERS)
    assert receipt['affinity_adapter']==dict(path=str(BUILD_ADAPTER),sha256=sha(BUILD_ADAPTER),
        original_tool=str(ROOT/'tools/build.py'),original_tool_sha256=sha(ROOT/'tools/build.py'),only_override='HELPERS',
        original_helpers=[0,1,2,3,4,5,8,9,10,11,12,13],helpers=sorted(HELPERS))
    for name,digest in receipt['tool_sha256_before'].items():
        assert sha(directory/'source-before'/name)==digest
    for control in [SERIAL_BUILD,PREVIOUS_BUILD]:
        saved=read(control/'receipt.json')
        for tool in ['rustc','cargo']:
            assert saved['toolchain'][tool]==receipt['toolchain'][tool]
            assert saved['toolchain'][tool+'_executable_sha256']==receipt['toolchain'][tool+'_executable_sha256']
    return receipt,effective


def environment(directory,report,profile_pattern=None):
    env=tt.clean_environment()
    if report:
        env['ROOK2_COLORS_REPORT']=str(directory/'colors.json')
    if profile_pattern is not None:
        env['LLVM_PROFILE_FILE']=str(profile_pattern)
    return env


# Preserve the reviewed per-life replay/wait4 implementation, including its
# profile option, and add only the comparator PID/exit to the cold result row.
node=next(n for n in ast.parse((RECIPE/'common.py').read_text()).body
    if isinstance(n,ast.FunctionDef) and n.name=='run_lifetime')
body=ast.get_source_segment((RECIPE/'common.py').read_text(),node)
needle="row = dict(**step, directory=str(directory), nativePid=receipt['native_pid'],"
assert body.count(needle)==1
recipe.environment=environment
exec(compile(body.replace(needle,needle+' replayRunnerPid=child.pid,replayRunnerExit=child.returncode,'),
    str(RECIPE/'common.py'),'exec'),recipe.__dict__)
run_lifetime=recipe.run_lifetime


def housekeeping_audit(path,count):
    return recipe.housekeeping_audit(path,count)


def drift(prepared,profile):
    result={}
    for name,directory in [('serial1',SERIAL_BUILD),('previous',PREVIOUS_BUILD)]:
        saved=read(directory/'receipt.json')
        before,after=saved['source_sha256_before'],prepared['candidateSource']
        result[name]=dict(sourceChanges=sorted(n for n in before.keys() & after.keys() if before[n]!=after[n]),
            sourceAdded=sorted(after.keys()-before.keys()),sourceRemoved=sorted(before.keys()-after.keys()),
            profile=saved['pgo']['profile'],profileSha256=sha(saved['pgo']['profile']),
            trainingRecord=saved['pgo']['training_record'],trainingRecordSha256=sha(saved['pgo']['training_record']))
    result['candidate']=dict(profile=str(profile),profileSha256=sha(profile),modes=TRAINING_MODES,trainingLives=324,
        sourceChangesAgainstGeneric=[])
    return result


def stage_specs(root,prepared_path,start,deadline):
    clock=['--pipeline-start-ns',str(start),'--pipeline-deadline-ns',str(deadline)]
    return [
        ('instrumented-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic',
            '--bin','rook2','--jobs','4','--pgo-generate',str(root/'profile-raw'),'--output',str(root/'instrumented-build')],300),
        ('training',['/usr/bin/python3',str(HERE/'train.py'),'--build',str(root/'instrumented-build'),
            '--engine',str(root/'rook2-instrumented'),'--preparation',str(prepared_path),*clock,'--output',str(root/'training')],2500),
        ('training-audit',['/usr/bin/python3',str(HERE/'training_reconcile.py'),str(root/'training'),
            '--pipeline-deadline-ns',str(deadline)],120),
        ('use-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(DEFAULT_CRATE),'--mode','generic',
            '--bin','rook2','--jobs','4','--pgo-use',str(root/'training/merged.profdata'),
            '--training-record',str(root/'training/training.json'),'--ext-tsp-profiled','--output',str(root/'use-build')],300),
        ('comparison',['/usr/bin/python3',str(HERE/'collect.py'),'--preparation',str(prepared_path),
            '--prepared-run',str(root/'prepared-run.json'),'--output',str(root/'full54')],1900),
        ('comparison-audit',['/usr/bin/python3',str(HERE/'reconcile.py'),str(root/'full54'),'--during-pipeline'],120),
    ]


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
    assert value['schema']=='rook2-q-entry-position-borrow-own-pgo-prepared-run-v1' and value['complete']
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
    assert proof['schema']=='rook2-q-entry-position-borrow-own-pgo-training-audit-v1'
    assert proof['nativeProcesses']==proof['rowBindingsVerified']==proof['rawProfiles']==324
    assert proof['canonicalMergeCount']==proof['independentAuditMergeCount']==1
    assert proof['pipelineStartMonotonicNs']==start and proof['pipelineDeadlineMonotonicNs']==deadline
    assert training['streamEndMonotonicNs']<=proof['auditStartMonotonicNs']<proof['auditEndMonotonicNs']<=value['preparedMonotonicNs']
    assert proof['auditEndMonotonicNs']<=proof['auditDeadlineMonotonicNs']<=deadline
    assert proof['auditDeadlineMonotonicNs']-proof['auditStartMonotonicNs']<=120*10**9
    assert training['complete'] and training['original_lifetimes']==len(training['runs'])==len(training['raw_profiles_sha256'])==324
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
        assert row['deadlineMonotonicNs']==min(deadline,row['capStartMonotonicNs']+cap*10**9)
        previous=row['endedMonotonicNs']
    return value,receipt,effective
