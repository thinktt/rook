#!/usr/bin/env python3
"""One generic trial, frozen controls and fixed60+5 collection; no retries."""
import argparse
import ast
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, HELPERS, BUILD_ADAPTER, PIPELINE_SECONDS,
    INITIAL_RAW, CONTINUATION_RAW, admission, baseline, housekeeping, preparation,
    read, repair_admission, continuation_state, sha, write)

# Reuse the reviewed failure-only PID/start-time/group cleanup, without importing
# the other experiment's runner or executing any of its stages.
cleanup_source = HERE.parent/'owner-phases/pipeline.py'
cleanup_tree = ast.parse(cleanup_source.read_text())
cleanup_nodes = [node for node in cleanup_tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ['identity', 'cleanup_stage']]
assert len(cleanup_nodes) == 2
exec(compile(ast.Module(body=cleanup_nodes, type_ignores=[]), str(cleanup_source), 'exec'), globals())


def clean_environment():
    env = {key: value for key, value in os.environ.items()
        if not key.startswith(('ROOK2_', 'CARGO_PROFILE_', 'OWNER_SAMPLER_')) and key not in
        ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
         'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64', CARGO_INCREMENTAL='0')
    return env


def cold(root, prepared_path):
    prepared, state = preparation(prepared_path), read(root/'pipeline.json')
    assert state['active'] == 'cold' and state['failure'] is None
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == sha(prepared_path)
    continuation_state(root, state, prepared)
    assert state.get('continuationStartMonotonicNs', state['pipelineStartMonotonicNs']) <= time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']
    image = root/'rook2-candidate'
    admission(root/'candidate-build', image, prepared)
    out = root/'cold'
    out.mkdir()
    rows = []
    for index, check in enumerate(prepared.get('coldChecks', [])):
        directory = out/f'{index:02d}-{check["name"]}'
        directory.mkdir()
        command = [str(image), *check['options']]
        began = time.monotonic_ns()
        deadline = min(state['pipelineDeadlineMonotonicNs'], began+check.get('limitSeconds', 10)*10**9)
        child = None
        attempt = dict(name=check['name'], argv=command, requestedMask=check['mask'],
            startedMonotonicNs=began, deadlineMonotonicNs=deadline, failure=None)
        write(directory/'attempt.json', attempt)
        try:
            with (directory/'stdout.raw').open('xb') as stdout, (directory/'stderr.raw').open('xb') as stderr:
                child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                    env=clean_environment(), start_new_session=True,
                    preexec_fn=lambda: os.sched_setaffinity(0, set(check['mask'])))
                attempt['nativePid'] = child.pid
                write(directory/'attempt.json', attempt)
                while child.poll() is None:
                    assert time.monotonic_ns() < deadline, 'cold semantic deadline'
                    assert all((directory/name).stat().st_size <= 1024*1024 for name in ['stdout.raw', 'stderr.raw'])
                    time.sleep(.01)
            assert child.returncode == check['expectedExit']
            assert (directory/'stdout.raw').read_bytes() == check['expectedStdout'].encode()
            assert (directory/'stderr.raw').read_bytes() == check['expectedStderr'].encode()
            assert not Path(f'/proc/{child.pid}').exists()
        except BaseException as error:
            attempt['failure'] = repr(error)
            if child is not None and child.poll() is None:
                attempt['cleanup'] = cleanup_stage(child, 'cold-native')
            raise
        finally:
            attempt.update(endedMonotonicNs=time.monotonic_ns(), exit=child.returncode if child else None,
                joined=child is not None and child.returncode is not None,
                rawSha256={name: sha(directory/name) for name in ['stdout.raw', 'stderr.raw'] if (directory/name).exists()})
            write(directory/'attempt.json', attempt)
        rows.append(attempt)
        write(out/'progress.json', dict(complete=False, checks=rows))
    write(out/'result.json', dict(schema='rook2-owner-early-order-cold-v1', complete=True,
        image=str(image), imageSha256=sha(image), checks=rows,
        scope='Frozen finite cold semantic checks; native child joined directly. Requested mask is set before exec; these are not timed search or continuous placement evidence.'))


def main():
    def interrupted(signum, _frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(signum, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cold-only', action='store_true')
    parser.add_argument('--continue-from', type=Path)
    args = parser.parse_args()
    prepared_path, root = args.preparation.resolve(), args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    assert not (args.cold_only and args.continue_from)
    if args.cold_only:
        cold(root, prepared_path)
        return
    prepared = preparation(prepared_path)
    assert set(os.sched_getaffinity(0)) == HELPERS
    invoked = time.monotonic_ns()
    continuation = None
    if args.continue_from is not None:
        assert args.continue_from.resolve() == INITIAL_RAW and root == CONTINUATION_RAW
        assert 'repair' in prepared
        continuation = repair_admission(prepared['repair'], prepared)
        began = continuation['originalPipelineStartMonotonicNs']
        deadline = continuation['originalPipelineDeadlineMonotonicNs']
        assert continuation['originalEndedMonotonicNs'] <= invoked < deadline, 'original clock mismatch/deadline'
    else:
        assert 'repair' not in prepared, 'repaired preparation requires explicit --continue-from; clock reset forbidden'
        began, deadline = invoked, invoked+PIPELINE_SECONDS*10**9
    root.mkdir()
    state = dict(schema='rook2-owner-early-order-pipeline-v1', complete=False, failure=None, active=None, stages=[],
        preparation=str(prepared_path), preparationSha256=sha(prepared_path), sourcePreparation=prepared,
        protectedArtifacts=baseline(), pipelineStartMonotonicNs=began,
        pipelineDeadlineMonotonicNs=deadline)
    if continuation is not None:
        state.update(continuation=continuation, continuationStartMonotonicNs=invoked)
    placement = housekeeping.Placement()
    house = dict(applies=[], restored=None, failure=None, helperCpus=sorted(HELPERS))

    def check_inputs():
        assert preparation(prepared_path) == prepared and sha(prepared_path) == state['preparationSha256']
        assert baseline() == state['protectedArtifacts'] and time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']

    def stage(name, command, cap, focused=None):
        check_inputs()
        house['applies'].append(placement.apply(HELPERS))
        start = time.monotonic_ns()
        assert start < state['pipelineDeadlineMonotonicNs']
        deadline = min(state['pipelineDeadlineMonotonicNs'], start+cap*10**9)
        command = [str(part) for part in command]
        attempt = dict(stage=name, argv=command, cwd=str(ROOT), pid=None,
            startedMonotonicNs=start, deadlineMonotonicNs=deadline)
        state.update(active=name, activeCommand=attempt)
        write(root/'pipeline.json', state)
        with (root/(name+'.stdout')).open('xb') as stdout, (root/(name+'.stderr')).open('xb') as stderr:
            child = subprocess.Popen(command, cwd=ROOT, env=clean_environment(), stdout=stdout, stderr=stderr, start_new_session=True)
            attempt['pid'] = child.pid
            write(root/'pipeline.json', state)
            try:
                code = child.wait(timeout=max(.001, (deadline-time.monotonic_ns())/1e9))
            except BaseException:
                attempt['cleanup'] = cleanup_stage(child, 'observe' if name in ['collect', 'cold'] else name)
                attempt.update(exit=child.returncode, cleanupEndedMonotonicNs=time.monotonic_ns())
                write(root/'pipeline.json', state)
                raise
        attempt.update(exit=code, endedMonotonicNs=time.monotonic_ns(),
            stdoutSha256=sha(root/(name+'.stdout')), stderrSha256=sha(root/(name+'.stderr')))
        state['stages'].append(attempt)
        state.pop('activeCommand', None)
        write(root/'pipeline.json', state)
        assert code == 0 and attempt['endedMonotonicNs'] < deadline, (name, code)
        if focused is not None:
            text = (root/(name+'.stdout')).read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
            assert sorted(passed) == focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [
                (str(focused['expectedPassed']), '0', '0')]
            attempt['passedTests'] = passed
        check_inputs()
        print(name+' exit '+str(code), flush=True)

    try:
        for index, focused in enumerate(prepared['focused']):
            command = ['/usr/bin/cargo', 'test', '--offline', '--locked', *focused['target'], '--target',
                'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', root/'test-target',
                '--manifest-path', CRATE/'Cargo.toml']
            if focused.get('features'):
                command += ['--features', ','.join(focused['features'])]
            command += [focused['selector'], '--', '--test-threads=1']
            command += ['--exact'] if focused.get('exact', False) else []
            command += ['--ignored'] if focused.get('ignored', False) else []
            stage(f'tests-{index:02d}-{focused["name"]}', command, focused.get('limitSeconds', 300), focused)
        stage('candidate-build', ['/usr/bin/python3', BUILD_ADAPTER, '--crate', CRATE, '--mode', 'generic',
            '--bin', 'rook2', '--jobs', '4', '--output', root/'candidate-build'], 300)
        receipt = read(root/'candidate-build/receipt.json')
        shutil.copy2(receipt['binary_output']['path'], root/'rook2-candidate')
        admission(root/'candidate-build', root/'rook2-candidate', prepared)
        stage('cold', ['/usr/bin/python3', HERE/'pipeline.py', '--preparation', prepared_path,
            '--output', root, '--cold-only'], min(180, 10+sum(row.get('limitSeconds', 10) for row in prepared.get('coldChecks', []))))
        stage('collect', ['/usr/bin/python3', HERE/'collect.py', '--preparation', prepared_path, '--output', root], 1800)
        stage('audit', ['/usr/bin/python3', HERE/'reconcile.py', root, '--during-pipeline'], 60)
        assert read(root/'audit-before-restore.json')['complete']
        state.update(complete=True, active=None)
    except BaseException as error:
        state['failure'] = repr(error)
        raise
    finally:
        try:
            house['restored'] = placement.restore()
            house['postRestoreSelfAffinity'] = sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure'] = repr(error)
            state.update(complete=False, failure=repr(error))
            raise
        finally:
            write(root/'housekeeping-pipeline.json', house)
            state['endedMonotonicNs'] = time.monotonic_ns()
            if state['endedMonotonicNs'] >= state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False, failure='original1800s deadline')
            write(root/'pipeline.json', state)
    assert state['complete'] and state['failure'] is None
    from reconcile import audit_run
    write(root/'reconciled.json', audit_run(root))
    print('complete fixed early-order trial', flush=True)


if __name__ == '__main__':
    main()
