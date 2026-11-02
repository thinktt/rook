#!/usr/bin/env python3
"""Eight focused controls, one generic image, fixed eight replay lives."""
import argparse
import ast
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import time
import re

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, CONTROL_BUILD, CONTROL_IMAGE, HELPERS, BUILD_ADAPTER,
    OPTIONS, REPORT, admit_build, baseline, code_paths, housekeeping, preparation, read,
    run_lifetime, schedule, sha, write, normal_stack, stack_environment)

reuse = HERE.parent/'owner-phases/pipeline.py'
tree = ast.parse(reuse.read_text())
cleanup = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ['identity', 'cleanup_stage']]
assert len(cleanup) == 2
exec(compile(ast.Module(body=cleanup, type_ignores=[]), str(reuse), 'exec'), globals())


def house_state(placement, value):
    value['originals'] = [dict(pid=p,tid=t,starttime=s,affinity=mask) for (p,t,s),mask in sorted(placement.original.items())]
    value['leaders'] = [dict(pid=p,starttime=s,affinity=mask) for (p,s),mask in sorted(placement.leaders.items())]


def observe(root, prepared_path):
    from reconcile import report_audit
    assert normal_stack()==read(root/'pipeline.json')['stackEnvironment']
    prepared, state = preparation(prepared_path), read(root/'pipeline.json')
    assert state['active'] == 'observe' and state['failure'] is None and not state['complete']
    assert [row['stage'] for row in state['stages']] == ['unit-tests', 'candidate-build']
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == sha(prepared_path)
    candidate = root/'rook2-candidate'
    receipt, _ = admit_build(root/'candidate-build', candidate, CRATE, prepared['candidateSource'])
    old, _ = admit_build(CONTROL_BUILD, CONTROL_IMAGE, Path(prepared['controlCrate']), prepared['controlSource'])
    inputs = code_paths()+[prepared_path,candidate,CONTROL_IMAGE]
    inputs += [Path(path) for section in ['inputSha256','reusedEvidenceSha256','protectedArtifacts'] for path in prepared[section]]
    for directory, saved in [(root/'candidate-build',receipt),(CONTROL_BUILD,old)]:
        inputs += [directory/'receipt.json',directory/'build.stderr',Path(saved['binary_output']['path'])]
        inputs += [directory/'source-before'/name for name in (saved['source_sha256_before']|saved['tool_sha256_before'])]
    out = root/'observations'
    out.mkdir()
    plan = dict(schema='rook2-main-child-map-lead-observation-v1', schedule=schedule(), options=OPTIONS,
        source=prepared['candidateSource'], sourcePreparation=str(prepared_path), preparationSha256=sha(prepared_path),
        derivativeImage=dict(path=str(candidate),sha256=sha(candidate)), preservedImage=dict(path=str(CONTROL_IMAGE),sha256=sha(CONTROL_IMAGE)),
        actualBuilderOutput=receipt['binary_output'], actualPreservedBuilderOutput=old['binary_output'],
        pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs'],
        inputSha256={str(path):sha(path) for path in sorted(set(inputs))}, protectedArtifacts=baseline())
    write(out/'plan.json',plan)
    progress = dict(complete=False,failure=None,runs=[])
    placement = housekeeping.Placement()
    house = dict(applies=[],originals=[],leaders=[],restored=None,failure=None,helperCpus=sorted(HELPERS))
    reference = {}
    write(out/'progress.json',progress)
    try:
        for index, step in enumerate(schedule()):
            assert preparation(prepared_path) == prepared and baseline() == plan['protectedArtifacts']
            assert all(sha(path)==digest for path,digest in plan['inputSha256'].items())
            assert time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']
            house['applies'].append(placement.apply(HELPERS));house_state(placement,house)
            write(out/'housekeeping.json',house)
            directory = out/f'{index:02d}-{step["case"]}-{step["variant"]}'
            progress['active'] = dict(step=step,directory=str(directory));write(out/'progress.json',progress)
            image = CONTROL_IMAGE if step['variant']=='preserved' else candidate
            row = run_lifetime(directory,step,image,dict(budget=3,options=OPTIONS,report=True),
                state['pipelineDeadlineMonotonicNs']/1e9,plan['inputSha256'])
            assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
            if step['variant']=='preserved':
                assert not (directory/REPORT).exists();row['mapLead']=None
            else:
                report = directory/REPORT
                assert report.is_file() and not report.is_symlink() and 0<report.stat().st_size<=1024*1024
                summary = report_audit(read(report),step['variant'],step['case'],row['searchWallNs'],row['nativePid'])
                if step['case'] not in reference: reference[step['case']]=summary['outcome']
                assert summary['outcome']==reference[step['case']], 'derivative mode changed original logical outcome'
                row['mapLead']=dict(path=str(report),sha256=sha(report),summary=summary)
            write(directory/'result.json',row)
            progress['runs'].append(dict(step=step,directory=str(directory),resultSha256=sha(directory/'result.json')))
            progress.pop('active',None);write(out/'progress.json',progress)
        assert len(progress['runs'])==8
        progress['complete']=True
    except BaseException as error:
        progress['failure']=repr(error);raise
    finally:
        try:
            house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure']=repr(error);progress.update(complete=False,failure=repr(error));raise
        finally:
            house_state(placement,house);write(out/'housekeeping.json',house)
            progress['endedMonotonicNs']=time.monotonic_ns()
            if progress['endedMonotonicNs']>=state['pipelineDeadlineMonotonicNs']:
                progress.update(complete=False,failure='original900s deadline')
            write(out/'result.json',progress)
    assert progress['complete'] and progress['failure'] is None


def main():
    def interrupted(signum,_frame): raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]: signal.signal(signum,interrupted)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--observe-only',action='store_true');args=parser.parse_args()
    prepared_path,root=args.preparation.resolve(),args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    if args.observe_only: observe(root,prepared_path);return
    prepared=preparation(prepared_path);assert set(os.sched_getaffinity(0))==HELPERS
    inherited_stack=normal_stack()
    from reconcile import housekeeping_audit
    for name in ['main-child-map-lead-20261101-01','main-child-map-lead-20261101-02']:
        housekeeping_audit(Path('/home/legolas/rook2-experiments')/name/'housekeeping.json',1)
    root.mkdir();start=time.monotonic_ns()
    assert all(start>read(Path('/home/legolas/rook2-experiments')/name/'pipeline.json')['endedMonotonicNs']
        for name in ['main-child-map-lead-20261101-01','main-child-map-lead-20261101-02'])
    state=dict(schema='rook2-main-child-map-lead-pipeline-v1',complete=False,failure=None,active=None,stages=[],
        preparation=str(prepared_path),preparationSha256=sha(prepared_path),sourcePreparation=prepared,
        protectedArtifacts=baseline(),pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=start+900*10**9,
        stackEnvironment=inherited_stack,clockPolicy='fresh-independent-900s',priorFailureSha256=prepared['priorFailureSha256'])
    placement=housekeeping.Placement()
    house=dict(applies=[],originals=[],leaders=[],restored=None,failure=None,helperCpus=sorted(HELPERS))
    env={key:value for key,value in os.environ.items() if not key.startswith(('ROOK2_','CARGO_PROFILE_','OWNER_SAMPLER_')) and key not in
        ['RUST_MIN_STACK','LD_PRELOAD','LD_AUDIT','LLVM_PROFILE_FILE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0')
    def check():
        assert normal_stack()==inherited_stack
        assert preparation(prepared_path)==prepared and sha(prepared_path)==state['preparationSha256']
        assert baseline()==state['protectedArtifacts'] and time.monotonic_ns()<state['pipelineDeadlineMonotonicNs']
    original_main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    stage_node=next(n for n in original_main.body if isinstance(n,ast.FunctionDef) and n.name=='stage')
    namespace=dict(globals(),root=root,prepared=prepared,state=state,placement=placement,house=house,env=env,check=check)
    exec(compile(ast.Module(body=[stage_node],type_ignores=[]),str(reuse),'exec'),namespace)
    original_stage=namespace['stage']
    def stage(name,command,cap):
        env.pop('RUST_MIN_STACK',None)
        if name=='unit-tests':env.update(prepared['testEnvironment'])
        write(root/(name+'.environment.json'),stack_environment(env))
        try:original_stage(name,command,cap)
        finally:env.pop('RUST_MIN_STACK',None)
    try:
        stage('unit-tests',['/usr/bin/cargo','test','--offline','--locked','--lib','--target','x86_64-unknown-linux-gnu','--jobs','4',
            '--target-dir',root/'test-target','--manifest-path',CRATE/'Cargo.toml','main_child_map_lead','--','--test-threads=1'],300)
        stage('candidate-build',['/usr/bin/python3',BUILD_ADAPTER,'--crate',CRATE,'--mode','generic','--bin','rook2','--jobs','4',
            '--output',root/'candidate-build'],300)
        receipt=read(root/'candidate-build/receipt.json')
        shutil.copy2(receipt['binary_output']['path'],root/'rook2-candidate')
        admit_build(root/'candidate-build',root/'rook2-candidate',CRATE,prepared['candidateSource'])
        stage('observe',['/usr/bin/python3',HERE/'pipeline.py','--preparation',prepared_path,'--output',root,'--observe-only'],900)
        stage('audit',['/usr/bin/python3',HERE/'reconcile.py',root,'--during-pipeline'],60)
        assert read(root/'audit-before-restore.json')['complete'];state.update(complete=True,active=None)
    except BaseException as error: state['failure']=repr(error);raise
    finally:
        try:
            house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error: house['failure']=repr(error);state.update(complete=False,failure=repr(error));raise
        finally:
            house_state(placement,house);write(root/'housekeeping.json',house)
            state['endedMonotonicNs']=time.monotonic_ns()
            if state['endedMonotonicNs']>=state['pipelineDeadlineMonotonicNs']:state.update(complete=False,failure='original900s deadline')
            write(root/'pipeline.json',state)
    assert state['complete'] and state['failure'] is None
    from reconcile import audit_run
    write(root/'reconciled.json',audit_run(root))
    print('complete fixed8 MAIN-child/map lead observations; no actor/PGO',flush=True)


if __name__=='__main__':main()
