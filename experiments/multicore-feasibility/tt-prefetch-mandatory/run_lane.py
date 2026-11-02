#!/usr/bin/env python3
"""One finite companion-build/mandatory lane; no native retries or ordinary rebuild."""
import argparse
import ctypes
import json
import importlib.util
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode = True
from common import HELPERS, HOUSEKEEPING, read, put, sha, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    args = parser.parse_args()
    base = args.raw.resolve(); plan = read(base/'plan.json')
    assert plan['schema'] == 'rook2-tt-prefetch-mandatory-v1'
    assert sorted(os.sched_getaffinity(0)) == plan['helperCpus'] == HELPERS
    assert not (base/'lane-clock.json').exists()
    assert ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0
    started = time.monotonic_ns(); deadline = started+plan['aggregateSeconds']*10**9
    put(base/'lane-clock.json', dict(startMonotonicNs=started, driverPid=os.getpid(),planSha256=sha(base/'plan.json'),
        seconds=plan['aggregateSeconds'], basis='before source validation/housekeeping; companion build/fixtures/gaps/restore/audit/cleanup included'))
    state = dict(complete=False, failure=None, stages=[], ownedGroups=[], performanceMeasurement=False,
                 stopRequested=False, stopSignals=[])
    artifacts = {}
    placement=None;restored=False
    cleanup_in_progress=False
    def interrupted(number, _frame):
        state['stopSignals'].append(number)
        already_requested=state['stopRequested']
        state['stopRequested']=True;state['complete']=False
        if state['failure'] is None:state['failure']='external signal '+str(number)
        if cleanup_in_progress or already_requested:return
        raise InterruptedError('external signal '+str(number))
    def check_stop():
        if state['stopRequested']:raise InterruptedError('external stop requested')
    house=dict(helperCpus=HELPERS,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save_house():
        temporary=base/'housekeeping.json.pending'
        with temporary.open('x') as stream:json.dump(house,stream,indent=2);stream.write('\n')
        temporary.replace(base/'housekeeping.json')
    def restore():
        nonlocal restored,cleanup_in_progress
        previous_cleanup=cleanup_in_progress;cleanup_in_progress=True
        try:
            house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
            restored=True;save_house()
        finally:
            cleanup_in_progress=previous_cleanup

    def reap():
        rows = []
        while True:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
                if not pid:
                    break
                rows.append(dict(pid=pid, waitStatus=status))
            except ChildProcessError:
                break
        return rows

    def limits():
        resource.setrlimit(resource.RLIMIT_AS, (plan['limits']['addressSpaceBytes'],)*2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (plan['limits']['stageOutputBytes'],)*2)

    def stage(name):
        nonlocal cleanup_in_progress
        check_stop()
        verify(plan)
        cfg, directory = plan['stages'][name], base/name
        env = {**os.environ, **plan['environment']}
        for key in list(env):
            if key.startswith('ROOK2_') or key.startswith('OWNER_SAMPLER_') or key in ['LLVM_PROFILE_FILE','LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','NODE_OPTIONS','RUST_MIN_STACK']:
                env.pop(key,None)
        if name == 'fixtures':
            env.update(ROOK2_FOCUSED_TAP_CONFIG=str(directory/'tap-config.json'),
                       ROOK2_FOCUSED_NATIVE_DIR=str(directory/'native'))
        stage_begin=time.monotonic_ns()
        stage_deadline = min(deadline, stage_begin+cfg['maximumSeconds']*10**9)
        assert time.monotonic_ns() < stage_deadline
        cleanup, code, pid = None, None, None
        with (directory/'stdout').open('xb') as stdout, (directory/'stderr').open('xb') as stderr:
            previous_cleanup=cleanup_in_progress;cleanup_in_progress=True
            try:
                child = subprocess.Popen(cfg['argv'], cwd=cfg['cwd'], stdin=subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr, env=env, start_new_session=True, preexec_fn=limits)
                pid = child.pid; state['ownedGroups'].append(pid)
            finally:
                cleanup_in_progress=previous_cleanup
            try:
                check_stop()
                put(directory/'launch.json', dict(pid=pid, pgid=pid, argv=cfg['argv'], cwd=cfg['cwd'],
                    expectedExit=cfg['expectedExit'], affinity=sorted(os.sched_getaffinity(pid))))
                while child.poll() is None:
                    if time.monotonic_ns() >= stage_deadline:
                        raise TimeoutError('per-stage or aggregate deadline')
                    if stdout.tell()+stderr.tell() > plan['limits']['stageOutputBytes']:
                        raise RuntimeError('stage output storage cap')
                    time.sleep(.05)
                code = child.wait()
            except BaseException:
                cleanup_in_progress=True
                cleanup = dict(term=True, kill=False)
                try:
                    os.killpg(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    code = child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    cleanup['kill'] = True
                    try:
                        os.killpg(pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    code = child.wait(timeout=5)
                cleanup['orphanWaits'] = reap()
                raise
            finally:
                terminal = dict(pid=pid, returncode=code, expectedExit=cfg['expectedExit'],
                                cleanup=cleanup, argv=cfg['argv'],startedMonotonicNs=stage_begin,
                                endedMonotonicNs=time.monotonic_ns(),deadlineMonotonicNs=stage_deadline)
                put(directory/'terminal.json', terminal)
                state['stages'].append(dict(name=name, **terminal))
        assert code == cfg['expectedExit'], (name, code)
        try:
            os.killpg(pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise RuntimeError('owned group survives stage exit')
        verify(plan)
        assert time.monotonic_ns() < deadline
        print(json.dumps(dict(stage=name, returncode=code)), flush=True)

    def artifact(name, key, target_name):
        found = []
        for line in (base/name/'stdout').read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get('reason') == 'compiler-artifact' and row.get('executable') and row['target']['name'] == target_name:
                found.append(row)
        assert len(found) == 1, (name, len(found))
        row = found[0]; path = Path(row['executable'])
        assert path.is_file() and base in path.parents
        value = dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size,
                     target=row['target'], profile=row['profile'])
        artifacts[key] = value; put(base/name/'artifact.json', value)

    try:
        for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,interrupted)
        verify(plan)
        spec=importlib.util.spec_from_file_location('tt_mandatory_housekeeping',HOUSEKEEPING)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);placement=module.Placement()
        house['applies'].append(placement.apply(set(HELPERS)))
        house['originals']=[dict(pid=p,tid=t,starttime=tick,affinity=m) for (p,t,tick),m in sorted(placement.original.items())]
        house['leaders']=[dict(pid=p,starttime=tick,affinity=m) for (p,tick),m in sorted(placement.leaders.items())]
        save_house()
        stage('diagnostic_build'); artifact('diagnostic_build', 'diagnostic', 'rook2-diag')
        assert artifacts['diagnostic']['path'] == plan['diagnosticImage']
        put(base/'artifacts.json', artifacts)
        stage('fixtures')
        restore()
        check_stop()
        stage('independent')
        assert read(base/'independent-reconciliation.json')['pass']
        assert time.monotonic_ns() < deadline
        state['complete'] = True
    except BaseException as error:
        cleanup_in_progress=True
        state['complete']=False
        state['failure'] = repr(error)
        with (base/'lane-error.txt').open('x') as stream:
            stream.write(traceback.format_exc())
    finally:
        cleanup_in_progress=True
        survivors = []
        for pgid in state['ownedGroups']:
            try:
                os.killpg(pgid, 0); survivors.append(pgid)
            except ProcessLookupError:
                pass
        state['forcedCleanupGroups'] = list(survivors)
        for pgid in survivors:
            try:
                os.killpg(pgid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        state['orphanWaits'] = reap(); until = time.monotonic()+5
        while survivors and time.monotonic() < until:
            state['orphanWaits'] += reap(); remaining = []
            for pgid in survivors:
                try:
                    os.killpg(pgid, 0); remaining.append(pgid)
                except ProcessLookupError:
                    pass
            survivors = remaining
            if survivors:
                time.sleep(.05)
        if placement is not None and not restored:
            try:restore()
            except BaseException as error:
                house['failure']=repr(error);state['housekeepingFailure']=repr(error);save_house()
        state['housekeepingRestored']=restored and house['failure'] is None
        state.update(allOwnedGroupsTerminal=not survivors,
                     elapsedResourceLimitNs=time.monotonic_ns()-started)
        state['deadlineSatisfied'] = state['elapsedResourceLimitNs'] < plan['aggregateSeconds']*10**9
        if not (state['allOwnedGroupsTerminal'] and state['deadlineSatisfied'] and state['housekeepingRestored']) or state['stopRequested'] or state['failure'] is not None:
            state['complete']=False
            if state['failure'] is None:state['failure']='terminal group/deadline/housekeeping failure'
        put(base/'lane-outcome.json', state); print(json.dumps(state), flush=True)
    return 0 if state['complete'] and state['allOwnedGroupsTerminal'] and state['deadlineSatisfied'] and state['housekeepingRestored'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
