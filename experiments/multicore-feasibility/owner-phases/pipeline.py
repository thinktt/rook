#!/usr/bin/env python3
"""One generic image, focused controls, then OFF/counters/timed; no retries."""
import argparse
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
    LIFE_SECONDS, OPTIONS, MODES, POSTS, REPORT, admit_build, baseline, code_paths,
    housekeeping, image_layout, preparation, read, run_lifetime, sha, step, write)


def identity(pid):
    """A point identity for cleanup only; never infer ownership from a PID alone."""
    try:
        raw = Path(f'/proc/{pid}/stat').read_text()
        fields = raw[raw.rfind(')')+2:].split()
        return dict(pid=pid, startTicks=fields[19], parent=int(fields[1]), pgid=int(fields[2]))
    except (FileNotFoundError, ProcessLookupError):
        return None


def cleanup_stage(child, name):
    # The observe hierarchy is exactly stage -> Node -> supervisor -> native.
    # Snapshot while the stage is live, before interruption can orphan children.
    captured = []
    first = identity(child.pid)
    if first is not None:
        captured.append(first)
        if name == 'observe':
            parents = [first]
            for _depth in range(3):
                following = []
                for parent in parents:
                    if identity(parent['pid']) != parent:
                        continue
                    try:
                        ids = Path(f'/proc/{parent["pid"]}/task/{parent["pid"]}/children').read_text().split()
                    except FileNotFoundError:
                        continue
                    for token in ids:
                        current = identity(int(token))
                        if current is not None and current['parent'] == parent['pid']:
                            following.append(current)
                captured.extend(following)
                parents = following
    events = []

    def send_group(pgid, signum):
        # Reparenting is expected after the stage exits; start time and group
        # membership must still match one captured witness before each signal.
        witnesses = []
        for saved in captured:
            current = identity(saved['pid'])
            if (current is not None and current['startTicks'] == saved['startTicks']
                    and current['pgid'] == saved['pgid'] == pgid):
                witnesses.append(current)
        if not witnesses:
            return
        try:
            os.killpg(pgid, signum)
            events.append(dict(pgid=pgid, signal=signum, witnesses=witnesses))
        except ProcessLookupError:
            pass

    if first is not None and first['pgid'] == child.pid:
        send_group(child.pid, signal.SIGINT)
    try:
        child.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
    # Only groups led by a captured descendant are eligible. A captured native
    # member can witness a still-owned group after its supervisor has exited.
    leaders = {row['pid'] for row in captured}
    for pgid in reversed(list(dict.fromkeys(row['pgid'] for row in captured if row['pgid'] in leaders))):
        send_group(pgid, signal.SIGKILL)
    child.wait(timeout=5)  # Reap the stage: it is our child; descendants are not.
    remaining = []
    for saved in captured:
        current = identity(saved['pid'])
        if current is not None and current['startTicks'] == saved['startTicks']:
            remaining.append(current)
    return dict(captured=captured, signals=events, stageReaped=True, remainingPointObservations=remaining,
        limit='Failure-only point snapshot of the declared three-edge tree; no continuous descendant ownership or descendant-reaping claim. A concurrent new descendant may be missed; normal native close receipts remain mandatory.')


def observe(root, prepared_path):
    from reconcile import report_audit
    prepared, state = preparation(prepared_path), read(root/'pipeline.json')
    assert state['active'] == 'observe' and state['failure'] is None and not state['complete']
    assert [row['stage'] for row in state['stages']] == ['unit-tests', 'candidate-build']
    assert state['preparation'] == str(prepared_path) and state['preparationSha256'] == sha(prepared_path)
    assert state['sourcePreparation'] == prepared and time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']
    image = root/'rook2-candidate'
    receipt, _ = admit_build(root/'candidate-build', image, CRATE, prepared['candidateSource'])
    paths = code_paths()+[prepared_path, image, root/'candidate-build/receipt.json', root/'candidate-build/build.stderr']
    paths += [Path(path) for key in ['inputSha256', 'reusedEvidenceSha256', 'protectedArtifacts'] for path in prepared[key]]
    paths += [root/'candidate-build/source-before'/name
              for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
    plan = dict(schema='rook2-owner-phases-observation-v1', case='profile-35', modes=MODES,
        engine=image_layout(image), options=OPTIONS, budget=3, source=prepared['candidateSource'],
        sourcePreparation=str(prepared_path), preparationSha256=sha(prepared_path),
        pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'],
        pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs'],
        inputSha256={str(path): sha(path) for path in sorted(set(paths))}, protectedArtifacts=baseline())
    write(root/'observation-plan.json', plan)
    progress = dict(complete=False, failure=None, runs=[])
    write(root/'observation-progress.json', progress)
    reference_outcome = None
    try:
        for mode in MODES:
            assert preparation(prepared_path) == prepared and baseline() == plan['protectedArtifacts']
            assert all(sha(path) == digest for path, digest in plan['inputSha256'].items())
            assert time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']
            row = run_lifetime(root/mode, step(mode), image, dict(budget=3, options=OPTIONS, report=True),
                state['pipelineDeadlineMonotonicNs']/1e9, plan['inputSha256'])
            path = root/mode/REPORT
            assert path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 1024*1024
            row['ownerPhaseReport'] = dict(path=str(path), sha256=sha(path))
            assert row['orderedPosts'] == POSTS and row['replayRunnerExit'] == 0
            assert row['wholeWallNs'] <= LIFE_SECONDS*10**9
            row['ownerPhases'] = report_audit(read(path), mode, row['searchWallNs'])
            if reference_outcome is None:
                reference_outcome = row['ownerPhases']['outcome']
            else:
                assert row['ownerPhases']['outcome'] == reference_outcome, 'mode changed native stopping outcome'
            write(root/mode/'result.json', row)
            progress['runs'].append(dict(mode=mode, resultSha256=sha(root/mode/'result.json')))
            write(root/'observation-progress.json', progress)
            print(mode+' original35 joined and independently audited', flush=True)
        assert all(sha(path) == digest for path, digest in plan['inputSha256'].items())
        assert preparation(prepared_path) == prepared
        progress['complete'] = True
    except BaseException as error:
        progress['failure'] = repr(error)
        raise
    finally:
        write(root/'observation-progress.json', progress)


def main():
    def interrupted(signum, _frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(signum, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--observe-only', action='store_true')
    args = parser.parse_args()
    prepared_path, root = args.preparation.resolve(), args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    if args.observe_only:
        observe(root, prepared_path)
        return
    prepared = preparation(prepared_path)
    assert set(os.sched_getaffinity(0)) == HELPERS
    root.mkdir()
    started = time.monotonic_ns()
    state = dict(schema='rook2-owner-phases-pipeline-v1', complete=False, failure=None, active=None, stages=[],
        preparation=str(prepared_path), preparationSha256=sha(prepared_path), sourcePreparation=prepared,
        protectedArtifacts=baseline(), pipelineStartMonotonicNs=started,
        pipelineDeadlineMonotonicNs=started+PIPELINE_SECONDS*10**9)
    placement = housekeeping.Placement()
    house = dict(applies=[], restored=None, failure=None, helperCpus=sorted(HELPERS))
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('ROOK2_', 'CARGO_PROFILE_', 'OWNER_SAMPLER_')) and key not in
           ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
            'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64', CARGO_INCREMENTAL='0')

    def check():
        assert preparation(prepared_path) == prepared and sha(prepared_path) == state['preparationSha256']
        assert baseline() == state['protectedArtifacts'] and time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']

    def stage(name, command, cap):
        check()
        house['applies'].append(placement.apply(HELPERS))
        state['active'] = name
        write(root/'pipeline.json', state)
        began = time.monotonic_ns()
        deadline = min(state['pipelineDeadlineMonotonicNs'], began+cap*10**9)
        state['activeCommand'] = dict(argv=[str(part) for part in command], cwd=str(ROOT),
            startedMonotonicNs=began, deadlineMonotonicNs=deadline, pid=None)
        write(root/'pipeline.json', state)
        with (root/(name+'.stdout')).open('xb') as stdout, (root/(name+'.stderr')).open('xb') as stderr:
            child = subprocess.Popen([str(part) for part in command], cwd=ROOT, env=env,
                stdout=stdout, stderr=stderr, start_new_session=True)
            state['activeCommand']['pid'] = child.pid
            write(root/'pipeline.json', state)
            try:
                code = child.wait(timeout=max(.001, (deadline-time.monotonic_ns())/1e9))
            except BaseException:
                state['activeCommand']['cleanup'] = cleanup_stage(child, name)
                state['activeCommand'].update(exit=child.returncode,
                    cleanupEndedMonotonicNs=time.monotonic_ns())
                write(root/'pipeline.json', state)
                raise
        ended = time.monotonic_ns()
        state['stages'].append(dict(stage=name, argv=[str(part) for part in command], cwd=str(ROOT),
            pid=child.pid, exit=code, startedMonotonicNs=began, endedMonotonicNs=ended,
            deadlineMonotonicNs=deadline, stdoutSha256=sha(root/(name+'.stdout')),
            stderrSha256=sha(root/(name+'.stderr'))))
        state.pop('activeCommand', None)
        write(root/'pipeline.json', state)
        assert code == 0 and ended < deadline, (name, code)
        if name == 'unit-tests':
            text = (root/'unit-tests.stdout').read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
            focused = prepared['focused']
            assert sorted(passed) == sorted(focused['expectedTests'])
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [
                (str(focused['expectedPassed']), '0', '0')]
            state['stages'][-1]['passedTests'] = passed
        print(name+' exit '+str(code), flush=True)
        check()

    try:
        stage('unit-tests', ['/usr/bin/cargo', 'test', '--offline', '--locked', '--lib', '--target',
            'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', root/'test-target',
            '--manifest-path', CRATE/'Cargo.toml', prepared['focused']['selector'], '--', '--test-threads=1'], 300)
        stage('candidate-build', ['/usr/bin/python3', BUILD_ADAPTER, '--crate', CRATE, '--mode', 'generic',
            '--bin', 'rook2', '--jobs', '4', '--output', root/'candidate-build'], 300)
        receipt = read(root/'candidate-build/receipt.json')
        shutil.copy2(receipt['binary_output']['path'], root/'rook2-candidate')
        admit_build(root/'candidate-build', root/'rook2-candidate', CRATE, prepared['candidateSource'])
        stage('observe', ['/usr/bin/python3', HERE/'pipeline.py', '--preparation', prepared_path,
            '--output', root, '--observe-only'], 560)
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
            house['endedMonotonicNs'] = time.monotonic_ns()
            write(root/'housekeeping.json', house)
            state['endedMonotonicNs'] = time.monotonic_ns()
            if state['endedMonotonicNs'] >= state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False, failure='original900s deadline')
            write(root/'pipeline.json', state)
    assert state['complete'] and state['failure'] is None
    from reconcile import audit_run
    terminal = audit_run(root)
    write(root/'reconciled.json', terminal)
    assert terminal['complete']
    print({'complete': True, 'replayLives': 3, 'modes': MODES}, flush=True)


if __name__ == '__main__':
    main()
