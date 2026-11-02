#!/usr/bin/env python3
"""One externally pinned startup/250 ms idle/quit life, with bounded ownership."""
import argparse
import hashlib
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PLACEMENT = HERE.parent / 'four-thread-placement'
sys.path.insert(0, str(PLACEMENT))
import audit
import map_report
from account_threads import HOUSEKEEPING, native_mask_for, validate_snapshot
from ownership import SingleLifeOwner

SIGNALS = []


class PipeOwner(SingleLifeOwner):
    def launch_pipe(self, command, stderr, environment):
        if self.child is not None:
            raise RuntimeError('owner already has a child')
        self.child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=stderr, env=environment, start_new_session=True)
        self.remember(self.child.pid)
        return self.child


def interrupt(number, _frame):
    SIGNALS.append({'signal': number, 'monotonicNs': time.monotonic_ns()})


def alive(owner, child, deadline):
    if SIGNALS or time.monotonic_ns() >= deadline:
        raise RuntimeError('interrupted or idle deadline')
    if owner.exited(child.pid):
        raise RuntimeError('supervisor exited before idle completed')


def proc_ticks(pid):
    raw = Path(f'/proc/{pid}/stat').read_text()
    fields = raw[raw.rfind(')') + 2:].split()
    return int(fields[11]) + int(fields[12])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path, required=True)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--thread-budget', type=int, choices=(3, 4), required=True)
    parser.add_argument('--actual-child-map-report', action='store_true')
    parser.add_argument('engine_args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(number, interrupt)
    started = time.monotonic_ns()
    deadline = started + 30 * 10**9
    work_deadline = deadline - 8 * 10**9
    image, out = args.engine.resolve(), args.output.resolve()
    assert out.is_relative_to(Path('/home/legolas/rook2-experiments'))
    assert sorted(os.sched_getaffinity(0)) == sorted(HOUSEKEEPING)
    assert audit.sha(image) == args.expected_sha256
    options = args.engine_args[1:] if args.engine_args[:1] == ['--'] else args.engine_args
    if args.actual_child_map_report:
        assert audit.sha(map_report.SOURCE_READY) == map_report.SOURCE_READY_SHA
    out.mkdir()
    report_path = out / 'actual-child-map.json'
    command = ['/usr/bin/python3', str(audit.ACCOUNT), '--engine', str(image), '--record',
        str(out / 'native.json'), '--known-single-process', '--thread-budget', str(args.thread_budget), *options]
    inputs = audit.code_paths() + [Path(__file__).resolve(), image, Path('/usr/bin/python3')]
    if args.actual_child_map_report:
        inputs.append(map_report.SOURCE_READY)
    pins = {str(path): audit.sha(path) for path in inputs}
    result = dict(schema='rook2-four-thread-idle-v1', complete=False, failure=None,
        startedMonotonicNs=started, deadlineMonotonicNs=deadline, argv=command,
        imageSha256=args.expected_sha256, threadBudget=args.thread_budget,
        actualChildMapReport=args.actual_child_map_report, inputSha256=pins, signals=SIGNALS,
        scope='One startup/250ms process-tick idle/quit; tick-resolution observation, not search timing')
    audit.write(out / 'plan.json', result)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ROOK2_', 'OWNER_SAMPLER_'))
           and k not in ('LD_PRELOAD', 'LD_AUDIT', 'LD_LIBRARY_PATH', 'LLVM_PROFILE_FILE', 'NODE_OPTIONS')}
    env.update(PATH='/usr/bin:/bin', PYTHONDONTWRITEBYTECODE='1', ROOK2_COLORS_REPORT=str(out / 'colors.json'))
    if args.actual_child_map_report:
        env[map_report.ENV] = str(report_path)
    owner = None
    child = None
    try:
        owner = PipeOwner()
        with (out / 'stderr').open('xb') as stderr:
            child = owner.launch_pipe(command, stderr, env)
            ready_path = out / 'native.json.ready'
            ready_deadline = min(work_deadline, time.monotonic_ns() + 12 * 10**9)
            while not ready_path.exists():
                alive(owner, child, ready_deadline)
                time.sleep(.001)
            ready = audit.read(ready_path)
            pid = ready['native_pid']
            assert ready['schema'] == 'rook2-external-placement-ready-v1'
            assert ready['supervisor_pid'] == child.pid and ready['expected_threads'] == args.thread_budget
            assert ready['engine'] == str(image) and ready['engine_sha256'] == audit.sha(image)
            assert ready['launcher_sha256'] == audit.sha(audit.ACCOUNT)
            assert ready['native_pre_exec'] == dict(pid=pid, pgid=child.pid, affinity=native_mask_for(args.thread_budget))
            observed = ready['native_post_exec']
            assert observed['path'] == str(image) and observed['pgid'] == child.pid and observed['affinity'] == [14]
            validate_snapshot(pid, observed['tasks'], observed['task_names'], observed['task_affinities'], args.thread_budget)
            before = ready['task_affinities_before_pinning']
            assert set(before) == set(observed['task_affinities'])
            assert all(mask and set(mask) <= set(native_mask_for(args.thread_budget)) for mask in before.values())
            first = b'cm_parm\n'
            release = time.monotonic_ns()
            assert int(ready['ready_monotonic_ns']) <= release
            gate = dict(schema='rook2-placement-input-gate-v1', implementation='python-idle-four-v1',
                gate_sha256=audit.sha(Path(__file__).resolve()), ready_path=str(ready_path), ready_sha256=audit.sha(ready_path),
                native_pid=pid, supervisor_pid=child.pid, release_monotonic_ns=str(release),
                first_write_bytes=len(first), first_write_sha256=hashlib.sha256(first).hexdigest())
            audit.write(out / 'native.json.input-gate.json', gate)
            (out / 'stdin.raw').write_bytes(first)
            child.stdin.write(first)
            child.stdin.flush()
            reply = b''
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                reply_deadline = min(work_deadline, time.monotonic_ns() + 10 * 10**9)
                while not reply.endswith(b'\n'):
                    alive(owner, child, reply_deadline)
                    if selector.select(min(.05, max(0, (reply_deadline - time.monotonic_ns()) / 10**9))):
                        chunk = os.read(child.stdout.fileno(), 64)
                        assert chunk
                        reply += chunk
                        assert len(reply) <= 64
            (out / 'stdout.raw').write_bytes(reply)
            assert reply == b'cm_parm\n'
            assert Path(f'/proc/{child.pid}/task/{child.pid}/children').read_text().split() == [str(pid)]
            before_ticks = proc_ticks(pid)
            begin = time.monotonic_ns()
            while time.monotonic_ns() - begin < 250_000_000:
                alive(owner, child, work_deadline)
                time.sleep(.005)
            after_ticks, end = proc_ticks(pid), time.monotonic_ns()
            with (out / 'stdin.raw').open('ab') as stream:
                stream.write(b'quit\n')
            child.stdin.write(b'quit\n')
            child.stdin.close()
            while not owner.exited(child.pid):
                if SIGNALS or time.monotonic_ns() >= work_deadline:
                    raise RuntimeError('idle shutdown deadline')
                time.sleep(.01)
            wait = owner.finish_normal()
            assert wait['exit'] == 0 and not SIGNALS
            assert child.stdout.read() == b''
            child.stdout.close()
        # Use the original native wait4 checks; validate this new gate separately below.
        old_placement = audit.base.audit_placement
        audit.base.audit_placement = lambda _directory, _native, _pins: None
        try:
            native = audit.native_receipt(out / 'native.json', image, args.thread_budget, options, pins)
        finally:
            audit.base.audit_placement = old_placement
        for key in ('native_pid', 'supervisor_pid', 'expected_threads', 'native_pre_exec', 'native_post_exec'):
            assert native[key] == ready[key]
        assert native['ready_sha256'] == audit.sha(ready_path) and native['placement_error'] is None
        assert native['start_monotonic_ns'] <= int(ready['ready_monotonic_ns']) <= release < native['reaped_monotonic_ns']
        assert (out / 'stdin.raw').read_bytes() == b'cm_parm\nquit\n' and (out / 'stderr').stat().st_size == 0
        assert 250_000_000 <= end - begin and 0 <= before_ticks <= after_ticks
        assert all(audit.sha(Path(path)) == digest for path, digest in pins.items())
        colors = dict(path=str(out / 'colors.json'), sha256=audit.sha(out / 'colors.json'),
                      report=audit.read(out / 'colors.json'))
        audit.observer.readiness(out, colors, 3, True, idle=True)
        map_value = None
        if args.actual_child_map_report:
            map_value = map_report.validate(audit.read(report_path), native, args.thread_budget)
            assert map_value['native_work'] == {'N': 0, 'R': 0}
            if map_value['enabled']:
                assert all(map_value[key] == 0 for key in map_report.COUNTERS)
        else:
            assert not report_path.exists()
        hz = os.sysconf('SC_CLK_TCK')
        result.update(complete=True, nativePid=pid, supervisorPid=child.pid, normalWait=wait,
            idleStartMonotonicNs=begin, idleEndMonotonicNs=end, idleTicks=after_ticks-before_ticks,
            tickHz=hz, idleCpuSeconds=(after_ticks-before_ticks)/hz,
            wholeCpuSeconds=native['total_cpu_s'], wholeWallNs=native['wall_ns'], rssKiB=native['maxrss_linux_kib'],
            taskNames=observed['task_names'], taskAffinities=observed['task_affinities'],
            nativeReceiptSha256=audit.sha(out / 'native.json'), colorsSha256=colors['sha256'],
            actualChildMapReportValue=map_value, gate=gate)
    except BaseException as error:
        result['failure'] = repr(error)
        if owner is not None:
            try:
                result['cleanup'] = owner.stop(deadline)
            except BaseException as cleanup_error:
                result['cleanupFailure'] = repr(cleanup_error)
    finally:
        if child is not None:
            for stream in (child.stdin, child.stdout):
                if stream is not None and not stream.closed:
                    try:
                        stream.close()
                    except BaseException as error:
                        result['complete'] = False
                        result.setdefault('pipeCloseFailures', []).append(repr(error))
        if owner is not None:
            try:
                owner.close()
            except BaseException as error:
                result.update(complete=False, ownershipCloseFailure=repr(error))
        result['endedMonotonicNs'] = time.monotonic_ns()
        result['deadlineSatisfied'] = result['endedMonotonicNs'] < deadline
        result['complete'] &= result['deadlineSatisfied'] and not SIGNALS
        audit.write(out / 'result.json', result)
    print('idle complete' if result['complete'] else 'idle failed: ' + str(result['failure']), flush=True)
    if not result['complete']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
