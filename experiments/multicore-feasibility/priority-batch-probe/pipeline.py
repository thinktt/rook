#!/usr/bin/env python3
"""Build one standalone generic probe, then12 fixed fresh native lives."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, FIXTURE, WORKLOADS, HELPERS, BUILD_ADAPTER, LIMITS,
    WARMUP, MEASURE, admit_build, baseline, code_paths, effective_options, housekeeping,
    preparation, read, schedule, sha, write)

cleanup_path = HERE.parent/'owner-phases/pipeline.py'
cleanup_nodes = [n for n in ast.parse(cleanup_path.read_text()).body
    if isinstance(n, ast.FunctionDef) and n.name in ['identity', 'cleanup_stage']]
assert len(cleanup_nodes) == 2
exec(compile(ast.Module(body=cleanup_nodes, type_ignores=[]), str(cleanup_path), 'exec'), globals())


def environment():
    env = {key:value for key,value in os.environ.items()
        if not key.startswith(('ROOK2_', 'CARGO_PROFILE_', 'OWNER_SAMPLER_')) and key not in
        ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
         'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64', CARGO_INCREMENTAL='0')
    return env


def native_life(directory, image, step, deadline_ns):
    """Direct fork/exec and wait4; all native threads belong to one child."""
    directory.mkdir()
    command = [str(image), '--mode', step['mode'], '--warmup', str(WARMUP), '--measure', str(MEASURE)]
    mask = [6,14] if step['mode'] in ['idle2', 'split2'] else [14]
    began = time.monotonic_ns()
    deadline = min(deadline_ns, began+LIMITS['perLifeSeconds']*10**9)
    assert began < deadline
    engine_sha = sha(image)
    write(directory/'launch.json', dict(argv=command, step=step, stdin=str(FIXTURE), stdinSha256=sha(FIXTURE),
        nativePreExecMask=mask, startedMonotonicNs=began, deadlineMonotonicNs=deadline))
    read_fd, write_fd = os.pipe2(os.O_CLOEXEC)
    os.set_blocking(read_fd, False)
    pid, status, usage, failure, cleanup = None, None, None, None, []
    reap_unknown = False
    with FIXTURE.open('rb') as source, (directory/'stdout.raw').open('xb') as stdout, (directory/'stderr.raw').open('xb') as stderr:
        pid = os.fork()
        if pid == 0:
            os.close(read_fd)
            try:
                for signum in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
                    signal.signal(signum, signal.SIG_DFL)
                os.setsid()
                os.sched_setaffinity(0, set(mask))
                os.write(write_fd, (json.dumps(dict(pid=os.getpid(), pgid=os.getpgrp(), affinity=sorted(os.sched_getaffinity(0))))+'\n').encode())
                for stream, target in [(source,0), (stdout,1), (stderr,2)]:
                    os.dup2(stream.fileno(), target)
                os.execve(str(image), command, environment())
            except BaseException as error:
                os.write(write_fd, (json.dumps(dict(exec_error=repr(error)))+'\n').encode())
                os._exit(127)
        os.close(write_fd)

        def poll():
            nonlocal status, usage, failure, reap_unknown
            try:
                got, found_status, found_usage = os.wait4(pid, os.WNOHANG)
            except ChildProcessError:
                # A signal can interrupt Python after the syscall reaped but
                # before it stored the result. Never signal an unowned PID.
                reap_unknown = True
                failure = failure or 'native reap result unavailable'
                return True
            if got:
                status, usage = found_status, found_usage
                return True
            return False

        try:
            while not poll():
                assert time.monotonic_ns() < deadline, 'native life/total deadline'
                assert (directory/'stdout.raw').stat().st_size <= 1024*1024
                assert (directory/'stderr.raw').stat().st_size <= 256*1024
                time.sleep(.01)
        except BaseException as error:
            failure = repr(error)
            if status is None:
                poll()  # Confirm direct-child ownership before any signal.
            # An unreaped direct child protects PID identity until wait4.
            for signum in [signal.SIGTERM, signal.SIGKILL]:
                if status is not None or reap_unknown:
                    break
                try:
                    if os.getpgid(pid) == pid:
                        os.killpg(pid, signum)
                    else:
                        os.kill(pid, signum)
                    cleanup.append(signum)
                except ProcessLookupError:
                    pass
                until = time.monotonic()+5
                while status is None and time.monotonic() < until:
                    if poll():
                        break
                    time.sleep(.01)
                if status is not None:
                    break
        ended = time.monotonic_ns()
    private = bytearray()
    while True:
        try:
            chunk = os.read(read_fd, 8193-len(private))
        except BlockingIOError:
            break
        if not chunk:
            break
        private.extend(chunk)
        if len(private) >= 8192:
            failure = failure or 'private startup metadata cap'
            break
    os.close(read_fd)
    metadata = [json.loads(line) for line in private.splitlines()]
    code = os.waitstatus_to_exitcode(status) if status is not None else None
    expected = dict(pid=pid, pgid=pid, affinity=mask)
    if metadata != [expected]:
        failure = failure or 'native pre-exec/exec metadata mismatch'
    if code != 0:
        failure = failure or 'native abnormal or unconfirmed exit'
    if sha(image) != engine_sha:
        failure = failure or 'image changed'
    if ended >= deadline:
        failure = failure or 'native deadline exceeded'
    if (directory/'stdout.raw').stat().st_size > 1024*1024 or (directory/'stderr.raw').stat().st_size > 256*1024:
        failure = failure or 'native output cap'
    receipt = dict(schema='rook2-priority-probe-wait4-v1', argv=command, step=step, nativePid=pid,
        image=str(image), imageSha256Before=engine_sha, imageSha256After=sha(image),
        supervisorPid=os.getpid(), supervisorAffinity=sorted(os.sched_getaffinity(0)),
        nativePreExec=metadata, waitStatus=status, exit=code, joined=status is not None,
        startedMonotonicNs=began, reapedMonotonicNs=ended, deadlineMonotonicNs=deadline, wholeWallNs=ended-began,
        userCpuSeconds=usage.ru_utime if usage else None, systemCpuSeconds=usage.ru_stime if usage else None,
        wholeCpuSeconds=usage.ru_utime+usage.ru_stime if usage else None, rssKiB=usage.ru_maxrss if usage else None,
        cleanupSignals=cleanup, failure=failure,
        rawSha256={name:sha(directory/name) for name in ['stdout.raw', 'stderr.raw']},
        scope='Direct native wait4, all joined threads plus Python pre-exec prefix; no stream relay. Driver verifies owner/helper placement. Failure cleanup is bounded; no continuous descendant/host-exclusivity claim.')
    write(directory/'native.json', receipt)
    assert failure is None and status is not None and not Path(f'/proc/{pid}').exists(), failure
    assert (directory/'stderr.raw').read_bytes() == b''
    return receipt


def main():
    def interrupted(signum, _frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(signum, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepared_path, root = args.preparation.resolve(), args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    prepared = preparation(prepared_path)
    assert set(os.sched_getaffinity(0)) == HELPERS
    root.mkdir()
    start = time.monotonic_ns()
    state = dict(schema='rook2-priority-probe-pipeline-v1', complete=False, failure=None, active=None, stages=[], lives=[],
        supervisorPid=os.getpid(),
        preparation=str(prepared_path), preparationSha256=sha(prepared_path), sourcePreparation=prepared,
        protectedArtifacts=baseline(), pipelineStartMonotonicNs=start, pipelineDeadlineMonotonicNs=start+900*10**9)
    placement = housekeeping.Placement()
    house = dict(applies=[], originals=[], leaders=[], restored=None, failure=None, helperCpus=sorted(HELPERS))

    def check():
        assert preparation(prepared_path) == prepared and sha(prepared_path) == state['preparationSha256']
        assert baseline() == state['protectedArtifacts'] and time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']

    def place():
        house['applies'].append(placement.apply(HELPERS))
        house['originals'] = [dict(pid=p, tid=t, starttime=s, affinity=mask) for (p,t,s),mask in sorted(placement.original.items())]
        house['leaders'] = [dict(pid=p, starttime=s, affinity=mask) for (p,s),mask in sorted(placement.leaders.items())]
        write(root/'housekeeping.json', house)

    def stage(name, command, cap, focused=None):
        check()
        place()
        began = time.monotonic_ns()
        deadline = min(state['pipelineDeadlineMonotonicNs'], began+cap*10**9)
        row = dict(stage=name, argv=[str(x) for x in command], cwd=str(ROOT), startedMonotonicNs=began, deadlineMonotonicNs=deadline)
        state.update(active=name, activeCommand=row)
        write(root/'pipeline.json', state)
        with (root/(name+'.stdout')).open('xb') as stdout, (root/(name+'.stderr')).open('xb') as stderr:
            child = subprocess.Popen(row['argv'], cwd=ROOT, stdout=stdout, stderr=stderr, env=environment(), start_new_session=True)
            row['pid'] = child.pid
            write(root/'pipeline.json', state)
            try:
                row['exit'] = child.wait(timeout=max(.001, (deadline-time.monotonic_ns())/1e9))
            except BaseException:
                row['cleanup'] = cleanup_stage(child, name)
                raise
        row.update(endedMonotonicNs=time.monotonic_ns(), stdoutSha256=sha(root/(name+'.stdout')), stderrSha256=sha(root/(name+'.stderr')))
        state['stages'].append(row)
        state.pop('activeCommand', None)
        write(root/'pipeline.json', state)
        assert row['exit'] == 0 and row['endedMonotonicNs'] < deadline
        if focused:
            text = (root/(name+'.stdout')).read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
            assert sorted(passed) == focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [(str(focused['expectedPassed']), '0', '0')]
            row['passedTests'] = passed
        check()

    try:
        for index, focused in enumerate(prepared['focused']):
            command = ['/usr/bin/cargo', 'test', '--offline', '--locked', *focused['target'], '--target', 'x86_64-unknown-linux-gnu',
                '--jobs', '4', '--target-dir', root/'test-target', '--manifest-path', CRATE/'Cargo.toml']
            if focused.get('features'):
                command += ['--features', ','.join(focused['features'])]
            command += [focused['selector'], '--', '--test-threads=1']
            stage(f'tests-{index:02d}-{focused["name"]}', command, focused.get('limitSeconds',300), focused)
        stage('candidate-build', ['/usr/bin/python3', BUILD_ADAPTER, '--crate', CRATE, '--mode', 'generic',
            '--bin', prepared['binaryName'], '--jobs', '4', '--output', root/'candidate-build'], LIMITS['buildSeconds'])
        receipt = read(root/'candidate-build/receipt.json')
        image = root/prepared['binaryName']
        shutil.copy2(receipt['binary_output']['path'], image)
        admit_build(root/'candidate-build', image, prepared)
        paths = code_paths()+[prepared_path, image, root/'candidate-build/receipt.json', root/'candidate-build/build.stderr']
        paths += [Path(path) for section in ['inputSha256', 'reusedEvidenceSha256', 'protectedArtifacts'] for path in prepared[section]]
        paths += [root/'candidate-build/source-before'/name for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
        plan = dict(schema='rook2-priority-probe-plan-v1', schedule=schedule(), image=str(image), imageSha256=sha(image),
            fixture=prepared['fixture'], source=prepared['candidateSource'], effectiveOptions=effective_options(root/'candidate-build', prepared['binaryName']),
            pipelineStartMonotonicNs=start, pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs'],
            inputSha256={str(path):sha(path) for path in sorted(set(paths))})
        write(root/'plan.json', plan)
        from reconcile import report_audit
        reference = None
        for index, step in enumerate(schedule()):
            check()
            assert all(sha(path) == digest for path,digest in plan['inputSha256'].items())
            place()
            state['active'] = f'life-{index:02d}-{step["mode"]}'
            write(root/'pipeline.json', state)
            directory = root/state['active']
            native = native_life(directory, image, step, state['pipelineDeadlineMonotonicNs'])
            summary = report_audit(read(directory/'stdout.raw'), native, step)
            cohort = {key:summary[key] for key in ['selectedCases', 'expectedDigest', 'expectedWarmupDigest']}
            if reference is None:
                reference = cohort
            assert cohort == reference, 'cohort or native output digest changed'
            row = dict(step=step, directory=str(directory), nativeReceiptSha256=sha(directory/'native.json'), report=summary)
            state['lives'].append(row)
            write(root/'pipeline.json', state)
        check()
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
            write(root/'housekeeping.json', house)
            state['endedMonotonicNs'] = time.monotonic_ns()
            if state['endedMonotonicNs'] >= state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False, failure='original900s deadline')
            write(root/'pipeline.json', state)
    assert state['complete'] and state['failure'] is None
    from reconcile import audit_run
    write(root/'reconciled.json', audit_run(root))
    print('complete12 standalone priority kernel lives; no Search/PGO', flush=True)


if __name__ == '__main__':
    main()
