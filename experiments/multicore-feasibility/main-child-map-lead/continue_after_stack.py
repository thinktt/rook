#!/usr/bin/env python3
"""One fixed stack-only libtest continuation; original evidence stays untouched."""
import argparse
import ast
import os
from pathlib import Path
import re
import resource
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import common as c
import pipeline as original
import reconcile as raw

HERE, ROOT = c.HERE, c.ROOT
SELF = Path(__file__).resolve()
OLD = Path('/home/legolas/rook2-experiments/main-child-map-lead-20261101-01')
ELF = OLD/'test-target/x86_64-unknown-linux-gnu/debug/deps/rook2-666b332b9be20cbf'
START, DEADLINE = 41429595698665, 42329595698665
PREP_SHA = '41c732af660627ca2294f0d0563f0a5120cfaf07b64890ce923a925c5207b9e7'
PINS = {
    OLD/'pipeline.json': '434adc55ad10b4b2f07d7da10791b2e4d8b909122b12dce4a55e5ed9e1bb7a2b',
    OLD/'housekeeping.json': 'f0c77e8e675805098e6cd8feb8b1d51c4598eb587114907699473de49467e994',
    OLD/'unit-tests.stdout': 'e5b15f7b81ce9cae6c6e572f60d9464e79d1d2af33e814869f3c98b46f1ea765',
    OLD/'unit-tests.stderr': 'c2b06d830e6f48cca1e1be01e43cd37f439caeb47481e026d5041ea7e4dcfeeb',
    ELF: '8f9e9b2cb7a3606d3420f9f0c3738429b1a24fb0687662cfa65ae32359d3f136',
}
REMAINING = [
    'ordinary::main_child_map_lead_tests::main_child_map_lead_actual_q_charge_draw_and_tt_returns',
    'ordinary::main_child_map_lead_tests::main_child_map_lead_off_counters_timed_keep_search_effects_exact',
]
NAMES = ['remaining-test-1', 'remaining-test-2', 'candidate-build', 'observe', 'audit']
SCHEMA = 'rook2-main-child-map-lead-stack-continuation-v1'
NOTE = ('Only two direct existing-ELF libtest children receive RUST_MIN_STACK=16777216. '
    'The original eight-test attempt remains failed: six passed, seventh overflowed, eighth unstarted. '
    'Build and replay environments remove RUST_MIN_STACK and do not change RLIMIT_STACK. '
    'Debug controls with larger test-thread stacks do not establish production stack safety; '
    'the normal-stack release replays must independently pass. Stack observations are finite '
    'parent/prelaunch inheritance evidence, not post-exec native stack-limit measurements. '
    'Original tap records setup/go but does not capture the end(data) quit write; '
    'native terminal receipts and unchanged original wire checker remain required.')


def stack(environment=None):
    environment = os.environ if environment is None else environment
    limits = list(resource.getrlimit(resource.RLIMIT_STACK))
    assert limits[0] == 8388608, limits
    return dict(rustMinStack=environment.get('RUST_MIN_STACK'), rlimitStack=limits,
        evidence='current process limit; child inherits unchanged; no setrlimit')


def normal_stack():
    value = stack()
    assert value['rustMinStack'] is None
    return value


def original_evidence(prepared_path):
    assert c.sha(prepared_path) == PREP_SHA
    prepared = c.preparation(prepared_path)
    for path, digest in PINS.items():
        assert path.is_file() and not path.is_symlink() and c.sha(path) == digest, path
    old = c.read(OLD/'pipeline.json')
    assert old['schema'] == 'rook2-main-child-map-lead-pipeline-v1'
    assert not old['complete'] and old['active'] == 'unit-tests'
    assert old['failure'] == "AssertionError(('unit-tests', 101))"
    assert old['pipelineStartMonotonicNs'] == START and old['pipelineDeadlineMonotonicNs'] == DEADLINE
    assert old['preparationSha256'] == PREP_SHA and old['sourcePreparation'] == prepared
    assert old['protectedArtifacts'] == c.baseline()
    assert len(old['stages']) == 1
    row = old['stages'][0]
    expected = ['/usr/bin/cargo','test','--offline','--locked','--lib','--target','x86_64-unknown-linux-gnu','--jobs','4',
        '--target-dir',str(OLD/'test-target'),'--manifest-path',str(c.CRATE/'Cargo.toml'),
        'main_child_map_lead','--','--test-threads=1']
    assert row['argv'] == expected and row['stage'] == 'unit-tests' and row['exit'] == 101
    assert row['cwd'] == str(ROOT) and not Path(f'/proc/{row["pid"]}').exists()
    assert START <= row['startedMonotonicNs'] < row['endedMonotonicNs'] <= old['endedMonotonicNs'] < DEADLINE
    for suffix in ['stdout','stderr']:
        assert row[suffix+'Sha256'] == PINS[OLD/('unit-tests.'+suffix)]
    text = (OLD/'unit-tests.stdout').read_text()
    passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
    expected_passed = sorted(set(prepared['focused']['expectedTests']) - set(REMAINING))
    assert len(passed) == 6 and sorted(passed) == expected_passed
    assert text.startswith('\nrunning 8 tests\n') or text.startswith('running 8 tests\n')
    assert text.rstrip().endswith('test '+REMAINING[0]+' ...')
    assert REMAINING[1] not in text and 'test result:' not in text
    error = (OLD/'unit-tests.stderr').read_text()
    assert "thread '"+REMAINING[0]+"' has overflowed its stack" in error
    assert 'signal: 6, SIGABRT' in error and str(ELF) in error
    assert not any((OLD/name).exists() for name in ['candidate-build','rook2-candidate','observations'])
    restoration = raw.housekeeping_audit(OLD/'housekeeping.json',1)
    return dict(originalFailure=str(OLD/'pipeline.json'), originalPassedTests=passed,
        remainingTests=REMAINING, originalHousekeeping=restoration,
        originalPins={str(path):digest for path,digest in PINS.items()},
        originalEndedMonotonicNs=old['endedMonotonicNs'], note=NOTE)


def commands(root, prepared_path):
    return [[str(ELF),name,'--exact','--test-threads=1'] for name in REMAINING] + [
        ['/usr/bin/python3',str(c.BUILD_ADAPTER),'--crate',str(c.CRATE),'--mode','generic','--bin','rook2','--jobs','4','--output',str(root/'candidate-build')],
        ['/usr/bin/python3',str(SELF),'--preparation',str(prepared_path),'--output',str(root),'--observe-only'],
        ['/usr/bin/python3',str(SELF),'--preparation',str(prepared_path),'--output',str(root),'--audit-only']]


def recovery(root, prepared_path):
    manifest = c.read(root/'stack-recovery.json')
    assert manifest['schema'] == SCHEMA and manifest['evidence'] == original_evidence(prepared_path)
    assert manifest['preparationSha256'] == PREP_SHA and manifest['originalStartMonotonicNs'] == START
    assert manifest['originalDeadlineMonotonicNs'] == DEADLINE
    assert manifest['continuationStartMonotonicNs'] >= manifest['evidence']['originalEndedMonotonicNs']
    assert manifest['continuationStartMonotonicNs'] <= time.monotonic_ns() < DEADLINE
    assert manifest['environment'] == normal_stack()
    for path,digest in manifest['additionalInputSha256'].items(): assert c.sha(path) == digest,path
    assert manifest['additionalInputSha256'][str(SELF)] == c.sha(SELF)
    return manifest


def admit_recovery(root,state,prepared_path,prepared,during):
    manifest = recovery(root,prepared_path)
    assert state['schema'] == SCHEMA and state['failure'] is None
    assert (state['active']=='audit' and not state['complete']) if during else (state['complete'] and state['active'] is None)
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == PREP_SHA
    assert state['protectedArtifacts'] == c.baseline()
    assert state['pipelineStartMonotonicNs'] == START and state['pipelineDeadlineMonotonicNs'] == DEADLINE
    assert state['recoverySha256'] == c.sha(root/'stack-recovery.json')
    assert [row['stage'] for row in state['stages']] == NAMES[:4 if during else 5]
    previous = manifest['continuationStartMonotonicNs']
    for index,(row,command,cap) in enumerate(zip(state['stages'],commands(root,prepared_path),[60,60,300,900,60])):
        assert row['argv'] == command and row['cwd'] == str(ROOT) and row['exit'] == 0
        assert previous <= row['startedMonotonicNs'] < row['endedMonotonicNs'] < row['deadlineMonotonicNs'] == min(DEADLINE,row['startedMonotonicNs']+cap*10**9)
        previous = row['endedMonotonicNs']
        assert not Path(f'/proc/{row["pid"]}').exists()
        for suffix in ['stdout','stderr']: assert c.sha(root/(row['stage']+'.'+suffix)) == row[suffix+'Sha256']
        evidence = c.read(root/(row['stage']+'.environment.json'))
        expected = dict(manifest['environment'],rustMinStack='16777216' if index<2 else None)
        assert evidence == expected
        if index < 2:
            text = (root/(row['stage']+'.stdout')).read_text()
            assert re.findall(r'^test (\S+) \.\.\. ok$',text,re.M) == [REMAINING[index]]
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M) == [('1','0','0')]


def adapted_audit(root,during=False):
    # Keep the entire frozen builder/replay/report/placement audit; replace only
    # the original single-unit-stage admission with the transparent recovery.
    source = (HERE/'reconcile.py').read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='audit_run')
    body = ast.get_source_segment(source,node)
    begin = body.index("    assert state['schema']")
    end = body.index("    candidate=root/'rook2-candidate'")
    body = body[:begin] + ('    admit_recovery(root,state,prepared_path,prepared,during)\n'
        '    start,deadline=START,DEADLINE\n') + body[end:]
    assert body.count("state['stages'][2]") == 2
    body = body.replace("state['stages'][2]","state['stages'][3]")
    assert body.count("housekeeping_audit(root/'housekeeping.json',4)") == 1
    body = body.replace("housekeeping_audit(root/'housekeeping.json',4)","housekeeping_audit(root/'housekeeping.json',5)")
    namespace = dict(vars(raw),admit_recovery=admit_recovery,START=START,DEADLINE=DEADLINE)
    exec(compile(body,str(SELF)+'[frozen-raw-audit]','exec'),namespace)
    value = namespace['audit_run'](root,during)
    for index,step in enumerate(c.schedule()):
        path = root/'observations'/f'{index:02d}-{step["case"]}-{step["variant"]}'/'stack-environment.json'
        assert c.read(path) == normal_stack()
    value.update(stackRecovery=c.read(root/'stack-recovery.json'),stackRecoverySha256=c.sha(root/'stack-recovery.json'),
        focusedEvidence=dict(originalPassed=6,remainingDirectPassed=2,originalAttemptExit=101),stackCaveat=NOTE,
        extraClosureSha256={str(path):c.sha(path) for path in [SELF,root/'stack-recovery.json']+
            [root/(name+'.environment.json') for name in NAMES[:4 if during else 5]]+
            [root/'observations'/f'{i:02d}-{s["case"]}-{s["variant"]}'/'stack-environment.json' for i,s in enumerate(c.schedule())]})
    return value


def adapted_observe(root,prepared_path):
    recovery(root,prepared_path)
    old_environment = c.collector.environment
    def environment(directory,report):
        env = old_environment(directory,report)
        env.pop('RUST_MIN_STACK',None)
        value = normal_stack();assert stack(env) == value
        c.write(directory/'stack-environment.json',value)
        return env
    c.collector.environment = environment
    source = (HERE/'pipeline.py').read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='observe')
    body = ast.get_source_segment(source,node)
    needle = "['unit-tests', 'candidate-build']"
    assert body.count(needle) == 1
    body = body.replace(needle,repr(NAMES[:3]))
    extra = [SELF,root/'stack-recovery.json'] + list(PINS)
    namespace = dict(vars(original),code_paths=lambda:c.code_paths()+extra)
    exec(compile(body,str(SELF)+'[frozen-observe]','exec'),namespace)
    namespace['observe'](root,prepared_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--observe-only',action='store_true');mode.add_argument('--audit-only',action='store_true')
    args = parser.parse_args();root,prepared_path=args.output.resolve(),args.preparation.resolve()
    assert root.parent == OLD.parent and root != OLD
    normal_stack()
    if args.observe_only: adapted_observe(root,prepared_path);return
    if args.audit_only: c.write(root/'audit-before-restore.json',adapted_audit(root,True));return
    evidence = original_evidence(prepared_path);prepared = c.preparation(prepared_path)
    assert set(os.sched_getaffinity(0)) == c.HELPERS
    now = time.monotonic_ns();assert evidence['originalEndedMonotonicNs'] <= now < DEADLINE
    root.mkdir()
    manifest = dict(schema=SCHEMA,evidence=evidence,preparationSha256=PREP_SHA,
        originalStartMonotonicNs=START,originalDeadlineMonotonicNs=DEADLINE,
        continuationStartMonotonicNs=now,environment=normal_stack(),
        additionalInputSha256={str(path):c.sha(path) for path in [SELF,HERE/'pipeline.py',HERE/'reconcile.py',prepared_path]})
    c.write(root/'stack-recovery.json',manifest)
    state = dict(schema=SCHEMA,complete=False,failure=None,active=None,stages=[],preparation=str(prepared_path),
        preparationSha256=PREP_SHA,sourcePreparation=prepared,protectedArtifacts=c.baseline(),
        recoverySha256=c.sha(root/'stack-recovery.json'),pipelineStartMonotonicNs=START,pipelineDeadlineMonotonicNs=DEADLINE)
    placement=c.housekeeping.Placement()
    house=dict(applies=[],originals=[],leaders=[],restored=None,failure=None,helperCpus=sorted(c.HELPERS))
    env={key:value for key,value in os.environ.items() if not key.startswith(('ROOK2_','CARGO_PROFILE_','OWNER_SAMPLER_')) and key not in
        ['RUST_MIN_STACK','LD_PRELOAD','LD_AUDIT','LLVM_PROFILE_FILE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0')
    def check():
        recovery(root,prepared_path)
        assert c.preparation(prepared_path)==prepared and c.baseline()==state['protectedArtifacts']
    original_main=next(n for n in original.tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    stage_node=next(n for n in original_main.body if isinstance(n,ast.FunctionDef) and n.name=='stage')
    namespace=dict(vars(original),root=root,prepared=prepared,state=state,placement=placement,house=house,env=env,check=check)
    exec(compile(ast.Module(body=[stage_node],type_ignores=[]),str(original.reuse),'exec'),namespace)
    def interrupted(signum,_frame):raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:signal.signal(signum,interrupted)
    try:
        for index,(name,command,cap) in enumerate(zip(NAMES,commands(root,prepared_path),[60,60,300,900,60])):
            if index<2:env['RUST_MIN_STACK']='16777216'
            else:env.pop('RUST_MIN_STACK',None)
            c.write(root/(name+'.environment.json'),stack(env))
            namespace['stage'](name,command,cap)
            if index<2:
                text=(root/(name+'.stdout')).read_text()
                assert re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)==[REMAINING[index]]
                assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('1','0','0')]
            if name=='candidate-build':
                receipt=c.read(root/'candidate-build/receipt.json')
                shutil.copy2(receipt['binary_output']['path'],root/'rook2-candidate')
                c.admit_build(root/'candidate-build',root/'rook2-candidate',c.CRATE,prepared['candidateSource'])
        assert c.read(root/'audit-before-restore.json')['complete']
        state.update(complete=True,active=None)
    except BaseException as error:state['failure']=repr(error);raise
    finally:
        try:
            house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state.update(complete=False,failure=repr(error));raise
        finally:
            original.house_state(placement,house);c.write(root/'housekeeping.json',house)
            state['endedMonotonicNs']=time.monotonic_ns()
            if state['endedMonotonicNs']>=DEADLINE:state.update(complete=False,failure='original900s deadline')
            c.write(root/'pipeline.json',state)
    c.write(root/'reconciled.json',adapted_audit(root))
    print('complete: original six plus two direct stack-adjusted controls; eight normal-stack replays',flush=True)


if __name__=='__main__':main()
