"""Fixed unchanged-source TT own-PGO/full54 contracts; imports start no process."""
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
DEFAULT_CRATE=Path('/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01')
GENERIC_RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01')
FAILED_RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-20261101-01')
SERIAL_BUILD=Path('/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/use-build')
RETAINED_BUILD=Path('/home/legolas/rook2-experiments/single-owner-own-pgo-20261028-01/use-build')
SERIAL_IMAGE=SERIAL_BUILD/'rook2-exact'
RETAINED_IMAGE=RETAINED_BUILD.parent/'rook2-pgo'
SERIAL_SHA='5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
RETAINED_SHA='c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
SOURCE_CHECKPOINT='19a1c1b83f6875064afc0b1677cb0c3e6d5bf303'
PIPELINE_SECONDS,TRAIN_SECONDS=3600,2400
LIMITS=dict(perLifeSeconds=180,totalSeconds=1800,supervisorPlacementSeconds=10,inputGateSeconds=12)
METRICS=['searchWallNs','wholeCpuSeconds','wholeWallNs','nonSearchWallNs','rssKiB']
NAMES=['serial1','retained1','retained2','retained3','off1','on1','off2','on2','off3','on3']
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


def baseline():
    result=tt.baseline()
    for directory in [SERIAL_BUILD,RETAINED_BUILD]:
        for path,digest in read(directory/'receipt.json')['pgo']['input_sha256_before'].items():
            assert path not in result or result[path]==digest
            assert sha(path)==digest
            result[path]=digest
    assert sha(SERIAL_IMAGE)==result[str(SERIAL_IMAGE)]==SERIAL_SHA
    assert sha(RETAINED_IMAGE)==result[str(RETAINED_IMAGE)]==RETAINED_SHA
    return result


def cases():
    result=[row['id'] for row in read(SPEC/'workloads.json')['cases']]
    assert len(result)==len(set(result))==54
    return result


def variants(candidate):
    result={'serial1':dict(path=str(SERIAL_IMAGE),budget=1,options=[],report=False)}
    for budget in [1,2,3]:
        result['retained'+str(budget)]=dict(path=str(RETAINED_IMAGE),budget=budget,
            options=['--threads='+str(budget),*HOOKS],report=True)
    for budget in [1,2,3]:
        for state in ['off','on']:
            result[state+str(budget)]=dict(path=str(candidate),budget=budget,
                options=['--threads='+str(budget),*HOOKS]+(['--tt-prefetch'] if state=='on' else []),report=True)
    assert list(result)==NAMES
    return result


def schedule():
    result=[]
    for index,case in enumerate(cases()):
        rotation=index%10
        result += [dict(case=case,variant=name,warmup=False,repeat=1) for name in NAMES[rotation:]+NAMES[:rotation]]
    assert len(result)==540
    return result


def code_paths():
    own=[HERE/name for name in ['common.py','recipe.py','freeze_source.py','pipeline.py','train.py',
        'training_reconcile.py','collect.py','reconcile.py']]
    return sorted(set(own+tt.code_paths()+recipe.code_paths()+[TT/'continue_common.py',TT/'continue_lowering.py',
        TT/'continue_reconcile.py',TT/'continue_pipeline.py',TT/'continue_freeze.py']))


def reused_evidence_paths():
    result=[TT/'preparation.json',TT/'continuation-preparation.json']
    cont=read(TT/'continuation-preparation.json')
    result += [Path(path) for path in cont['continuation']['failedSha256']]
    result += [Path(path) for key in ['inputSha256','reusedEvidenceSha256'] for path in cont[key]]
    result += [GENERIC_RAW/name for name in ['pipeline.json','reconciled.json','audit-before-restore.json',
        'housekeeping-pipeline.json','reused-build.json','cold/result.json','lowering/result.json',
        'lowering/readelf.stdout','lowering/readelf.stderr','lowering/disassembly.txt','lowering/symbols.txt',
        'comparison/plan.json','comparison/result.json','comparison/housekeeping.json']]
    generic_plan=read(GENERIC_RAW/'comparison/plan.json')
    result += [Path(path) for path in generic_plan['inputSha256']]
    result += [SERIAL_BUILD/'receipt.json',SERIAL_BUILD/'build.stderr',RETAINED_BUILD/'receipt.json',RETAINED_BUILD/'build.stderr']
    return sorted(set(result))


def generic_evidence(prepared):
    for path,digest in prepared['reusedEvidenceSha256'].items():
        assert sha(path)==digest,path
    assert all(str(path) in prepared['reusedEvidenceSha256'] for path in reused_evidence_paths())
    original=read(TT/'preparation.json')
    cont=read(TT/'continuation-preparation.json')
    assert original['candidateSource']==cont['candidateSource']==prepared['candidateSource']==snapshot(DEFAULT_CRATE)
    assert len(prepared['candidateSource'])==70
    failed=read(FAILED_RAW/'pipeline.json')
    assert failed['failure']=="AssertionError(('lowering', 1))" and failed['complete'] is False
    assert [row['stage'] for row in failed['stages']]==['tests-00-tt-prefetch','tests-01-transaction-fallback','candidate-build','lowering']
    for row,focused in zip(failed['stages'][:2],original['focused']):
        assert row['exit']==0 and row['joined']
        directory=FAILED_RAW/('stage-'+row['stage'])
        text=(directory/'stdout').read_text()
        assert sha(directory/'stdout')==row['stdoutSha256'] and sha(directory/'stderr')==row['stderrSha256']
        assert sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))==focused['expectedTests']
        assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('7','0','0')]
    closed=read(GENERIC_RAW/'reconciled.json')
    state=read(GENERIC_RAW/'pipeline.json')
    assert closed['complete'] and state['complete'] and state['failure'] is None
    assert closed['originalFailure']=="AssertionError(('lowering', 1))" and closed['reusedFocusedPassed']==14
    assert closed['replayLives']==closed['terminalNativeReceipts']==72 and closed['idleProbes']==0
    assert closed['candidateSource']==prepared['candidateSource']
    assert closed['pipelineDeadlineMonotonicNs']==state['pipelineDeadlineMonotonicNs']==state['pipelineStartMonotonicNs']+1800*10**9
    assert state['endedMonotonicNs']<closed['terminalAuditMonotonicNs']<closed['pipelineDeadlineMonotonicNs']
    proof=read(GENERIC_RAW/'lowering/result.json')
    assert proof['complete'] and proof['exit']==0 and proof['failure'] is None
    assert proof['imageSha256']==sha(GENERIC_RAW/'rook2-candidate')==closed['images']['off3']['sha256']
    assert proof['inspection']['gotSlot']==0xfdb90 and proof['inspection']['readT0Addresses']==[0x39b0c,0x39b10]
    for name,digest in proof['rawSha256'].items():
        assert sha(GENERIC_RAW/'lowering'/name)==digest
    for path,digest in cont['continuation']['failedSha256'].items():
        assert sha(path)==digest
    plan,result=read(GENERIC_RAW/'comparison/plan.json'),read(GENERIC_RAW/'comparison/result.json')
    assert result['complete'] and result['failure'] is None and len(result['runs'])==72
    assert plan['source']==prepared['candidateSource'] and plan['schedule']==tt.schedule()
    posts=0
    for index,(step,row) in enumerate(zip(plan['schedule'],result['runs'])):
        mode=plan['variants'][step['variant']]
        directory=GENERIC_RAW/'comparison'/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
        _,count=audit.lifetime(directory,row,step,Path(mode['path']),mode['budget'],mode['options'],plan['inputSha256'])
        assert row['orderedPosts']==count
        readiness(directory,row['colors'],mode['budget'],True)
        posts+=count
    assert posts==closed['orderedPosts']
    return dict(sourceFiles=70,sourceChanges=[],reusedFocusedPassed=14,newFocusedExecutions=0,genericReplayLives=72,
        genericAudit=str(GENERIC_RAW/'reconciled.json'),genericAuditSha256=sha(GENERIC_RAW/'reconciled.json'),
        originalFailure=closed['originalFailure'],outlinedProofSha256=sha(GENERIC_RAW/'lowering/result.json'),
        genericImageSha256=proof['imageSha256'],scope='Saved generic evidence only; no native rerun or PGO-image lowering claim.')


def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-tt-prefetch-own-pgo-preparation-v1'
    assert value['reviewedSource'] is True
    assert value['sourceCheckpoint']==SOURCE_CHECKPOINT and value['candidateCrate']==str(DEFAULT_CRATE)
    assert value['candidateSource']==snapshot(DEFAULT_CRATE) and len(value['candidateSource'])==70
    assert value['trainingModes']==TRAINING_MODES and value['names']==NAMES and value['cases']==cases()
    assert value['protectedArtifacts']==baseline() and value['pipelineSeconds']==3600
    assert read(HERE/'policy.json')==dict(trainingLives=324,comparisonLives=540,totalNewNativeLives=864,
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
    for control in [SERIAL_BUILD,RETAINED_BUILD]:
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
    for name,directory in [('serial1',SERIAL_BUILD),('retained',RETAINED_BUILD)]:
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
    assert value['schema']=='rook2-tt-prefetch-own-pgo-prepared-run-v1' and value['complete']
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
    assert proof['schema']=='rook2-tt-prefetch-own-pgo-training-audit-v1'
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
