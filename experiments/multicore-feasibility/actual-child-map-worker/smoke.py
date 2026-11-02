#!/usr/bin/env python3
"""Two real, non-performance startup/placement/retirement checks; no retry."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
FEASIBILITY = HERE.parent
PLACEMENT = FEASIBILITY / 'four-thread-placement'
sys.path.insert(0, str(PLACEMENT))
import audit
import map_report
from ownership import SingleLifeOwner

ROOT = Path('/home/legolas/rook2-experiments')
OUT = ROOT / 'actual-child-map-smoke-20261102-01'
SOURCE = ROOT / 'workspaces/actual-child-map-20261101-02'
IMAGE = ROOT / 'actual-child-map-generic-20261102-01/rook2-candidate'
IMAGE_SHA = '3177eafd18df237cd40f2edf24ad52d3e19a5e350d3d9698ce3d1623f73b3065'
H8 = [0, 1, 8, 9, 10, 11, 12, 13]
LIMIT_NS = 600 * 10**9
SIGNALS = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def on_signal(number, _frame):
    SIGNALS.append({'signal': number, 'monotonicNs': time.monotonic_ns()})


def stage(name, argv, deadline):
    if SIGNALS or time.monotonic_ns() >= deadline - 18 * 10**9:
        raise RuntimeError('stopped before ' + name)
    record = {'name': name, 'argv': argv, 'startedMonotonicNs': time.monotonic_ns()}
    owner = SingleLifeOwner()
    with (OUT / (name + '.stdout')).open('xb') as stdout, (OUT / (name + '.stderr')).open('xb') as stderr:
        try:
            child = owner.launch(argv, stdout, stderr, os.environ.copy())
            record['pid'] = child.pid
            while not owner.exited(child.pid):
                if SIGNALS or time.monotonic_ns() >= deadline - 18 * 10**9:
                    # Give the collector time to perform its own bounded cleanup.
                    owner.signal_owned(child.pid, signal.SIGTERM)
                    record['terminationRequested'] = True
                    grace = min(time.monotonic_ns() + 10 * 10**9, deadline - 8 * 10**9)
                    while not owner.exited(child.pid) and time.monotonic_ns() < grace:
                        time.sleep(.05)
                    raise RuntimeError('stage interrupted or deadline reached')
                time.sleep(.05)
            record['wait'] = owner.finish_normal()
            record['exit'] = record['wait']['exit']
            if record['exit'] != 0 or SIGNALS:
                raise RuntimeError('stage failed or interrupted')
        except BaseException as error:
            record['failure'] = repr(error)
            # Nested subreaper adopts a detached tree if the collector dies.
            try:
                record['cleanup'] = owner.stop(deadline)
            except BaseException as cleanup_error:
                record['cleanupFailure'] = repr(cleanup_error)
        finally:
            try:
                owner.close()
            except BaseException as error:
                record['ownershipCloseFailure'] = repr(error)
    record.update(endedMonotonicNs=time.monotonic_ns(), stdoutSha256=sha(OUT / (name + '.stdout')),
                  stderrSha256=sha(OUT / (name + '.stderr')))
    write(OUT / (name + '.stage.json'), record)
    if record.get('failure') or record.get('ownershipCloseFailure'):
        raise RuntimeError('stage failed or interrupted: ' + name)
    return record


def main():
    for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(signum, on_signal)
    assert sorted(os.sched_getaffinity(0)) == H8
    assert sha(IMAGE) == IMAGE_SHA and sha(map_report.SOURCE_READY) == map_report.SOURCE_READY_SHA
    build = audit.read(ROOT / 'actual-child-map-generic-20261102-01/result.json')
    assert build['complete'] and build['exit'] == 0 and build['imageSha256'] == IMAGE_SHA
    prep = audit.read(HERE / 'preparation-v2.json')
    assert all(sha(SOURCE / path) == digest for path, digest in prep['sourceAfter'].items())
    focused = audit.read(ROOT / 'actual-child-map-focused-20261102-02/result.json')
    assert [(x['name'], x['exit']) for x in focused['stages']] == [
        ('default', 0), ('branch-transactions', 0), ('child-preparation', 101)]
    continuation = audit.read(ROOT / 'actual-child-map-feature-continuation-20261102-01/result.json')
    assert continuation['complete']
    receipts = [ROOT / 'four-thread-placement-pure-controls-20261102-01/receipt.json',
                ROOT / 'four-thread-ownership-pure-controls-20261102-01/receipt.json',
                ROOT / 'four-thread-audit-pure-controls-20261102-01/receipt.json',
                ROOT / 'four-thread-ownership-fault-20261102-01/result.json']
    for path, count in zip(receipts[:3], (10, 6, 12)):
        data = audit.read(path)
        assert data['exit'] == 0 and data['affinity'] == H8
        assert data['sourceBefore'] and data['sourceBefore'] == data['sourceAfter']
        assert sha(path.parent / 'stdout') == data['stdoutSha256']
        assert sha(path.parent / 'stderr') == data['stderrSha256']
        assert f'Ran {count} tests' in (path.parent / 'stderr').read_text()
        for file, digest in data['sourceBefore'].items():
            assert sha(Path(file)) == digest, file
    fault = audit.read(receipts[-1])
    assert fault['complete'] and fault['failure'] is None and fault['deadlineSatisfied']
    assert fault['cleanup']['complete'] and not fault['cleanup']['remaining']
    assert len(fault['cleanup']['waits']) == 3
    post_run_hashes = receipts[-1].parent / 'source-hashes-post-run.json'
    for file, digest in audit.read(post_run_hashes)['sha256'].items():
        assert sha(Path(file)) == digest, file
    inputs = audit.code_paths() + [Path(__file__).resolve(), IMAGE, map_report.SOURCE_READY,
              HERE / 'preparation-v2.json', HERE / 'source-v2.patch',
              ROOT / 'actual-child-map-generic-20261102-01/result.json',
              ROOT / 'actual-child-map-focused-20261102-02/result.json',
              ROOT / 'actual-child-map-feature-continuation-20261102-01/result.json', post_run_hashes] + receipts
    pins = {str(path): sha(path) for path in inputs}
    OUT.mkdir()
    started = time.monotonic_ns()
    deadline = started + LIMIT_NS
    result = {'complete': False, 'failure': None, 'startedMonotonicNs': started,
              'deadlineMonotonicNs': deadline, 'signals': SIGNALS, 'inputSha256': pins,
              'scope': 'profile08, same image3 and4, one life each; functional smoke, no timing claim',
              'housekeepingCpus': H8, 'stages': []}
    write(OUT / 'plan.json', result)
    spec = importlib.util.spec_from_file_location('smoke_housekeeping', FEASIBILITY / 'coarse-pure-salvage/housekeeping.py')
    housekeeping = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(housekeeping)
    placement = housekeeping.Placement()
    try:
        result['housekeepingApplied'] = placement.apply(H8)
        base = ['/usr/bin/python3', '-B', str(PLACEMENT / 'collect.py'), '--engine', str(IMAGE),
                '--expected-sha256', IMAGE_SHA, '--case', 'profile-08', '--actual-child-map-report']
        options = ['--owner-local-inventory', '--q-owner-local-inventory']
        result['stages'].append(stage('candidate3', base + ['--output', str(OUT / 'candidate3'),
            '--thread-budget', '3', '--', '--threads=3', *options], deadline))
        result['stages'].append(stage('audit3', ['/usr/bin/python3', '-B', str(PLACEMENT / 'audit.py'),
            str(OUT / 'candidate3'), '--output', str(OUT / 'audit3.json')], deadline))
        first = audit.read(OUT / 'audit3.json')
        assert first['complete'] and first['actualThreads'] == 3 and first['nativeWork'] is not None
        work = first['nativeWork']
        result['stages'].append(stage('candidate4', base + ['--output', str(OUT / 'candidate4'),
            '--thread-budget', '4', '--expect-n', str(work['N']), '--expect-r', str(work['R']),
            '--', '--threads=4', '--experimental-actual-child-map', *options], deadline))
        result['stages'].append(stage('audit4', ['/usr/bin/python3', '-B', str(PLACEMENT / 'audit.py'),
            str(OUT / 'candidate4'), '--output', str(OUT / 'audit4.json')], deadline))
        second = audit.read(OUT / 'audit4.json')
        assert second['complete'] and second['actualThreads'] == 4 and second['explicitNativeWorkReferenceVerified']
        result['nativeWorkParity'] = map_report.validate_campaign_work([first, second], ['profile-08'])
        assert all(sha(Path(path)) == digest for path, digest in pins.items())
        assert all(sha(SOURCE / path) == digest for path, digest in prep['sourceAfter'].items())
        result['complete'] = True
    except BaseException as error:
        result['failure'] = repr(error)
    finally:
        try:
            result['housekeepingRestored'] = placement.restore()
        except BaseException as error:
            result['complete'] = False
            result['restoreFailure'] = repr(error)
        result['endedMonotonicNs'] = time.monotonic_ns()
        result['deadlineSatisfied'] = result['endedMonotonicNs'] < deadline
        result['complete'] &= result['deadlineSatisfied'] and not SIGNALS
        write(OUT / 'result.json', result)
    print(json.dumps({'complete': result['complete'], 'failure': result['failure'], 'directory': str(OUT)}), flush=True)
    if not result['complete']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
