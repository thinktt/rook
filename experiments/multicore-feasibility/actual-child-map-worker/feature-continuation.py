#!/usr/bin/env python3
"""Check the standalone optional feature and test the combined-feature fallback."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('actual_child_map_focused_v2', HERE / 'focused-v2.py')
previous = importlib.util.module_from_spec(spec); spec.loader.exec_module(previous)
PRIOR = Path('/home/legolas/rook2-experiments/actual-child-map-focused-20261102-02')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    out = parser.parse_args().output.resolve()
    assert out.parent == Path('/home/legolas/rook2-experiments') and not out.exists()
    assert set(os.sched_getaffinity(0)) == previous.HELPERS
    prep = previous.read(HERE / 'preparation-v2.json'); ready = previous.source()
    assert prep['runnerSha256'] == previous.sha(HERE / 'focused-v2.py')
    assert prep['sourcePatchSha256'] == previous.sha(HERE / 'source-v2.patch')
    old = previous.read(PRIOR / 'result.json')
    assert not old['complete'] and old['sourceUnchanged'] and old['failure'] == "AssertionError(('child-preparation', 101))"
    assert [(row['name'], row['exit']) for row in old['stages']] == [('default', 0), ('branch-transactions', 0), ('child-preparation', 101)]
    for row in old['stages']:
        for stream in ['stdout', 'stderr']:
            assert previous.sha(PRIOR / (row['name'] + '.' + stream)) == row[stream + 'Sha256']
    for name, expected in [('default', ready['focused']['expectedTests']), ('branch-transactions', ready['featureFallback']['expectedTests'])]:
        text = (PRIOR / (name + '.stdout')).read_text()
        assert sorted(re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)) == sorted(expected)
    assert 'no method named `clone` found for struct `history::SearchHistory`' in (PRIOR / 'child-preparation.stderr').read_text()
    out.mkdir(); start = time.monotonic_ns(); deadline = start + 600 * 10**9
    pins = [Path(__file__).resolve(), HERE / 'focused-v2.py', HERE / 'preparation-v2.json', HERE / 'source-v2.patch',
            PRIOR / 'result.json'] + [PRIOR / (row['name'] + '.' + stream) for row in old['stages'] for stream in ['stdout', 'stderr']]
    state = {'schema': 'rook2-actual-child-map-feature-continuation-v1', 'complete': False, 'failure': None,
             'startedMonotonicNs': start, 'deadlineMonotonicNs': deadline, 'stages': [],
             'priorFailure': old['failure'], 'priorInputSha256': {str(p): previous.sha(p) for p in pins},
             'scope': 'Standalone child-preparation production type-check plus combined-feature focused tests; no release build, replay or standalone child-only test claim.'}
    def save():
        (out / 'result.json').write_text(json.dumps(state, indent=2) + '\n')
    save()
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ROOK2_', 'CARGO_PROFILE_'))
           and k not in ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
                         'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER', 'RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64',
               CARGO_INCREMENTAL='0', PYTHONDONTWRITEBYTECODE='1')
    common = ['--offline', '--locked', '--target', 'x86_64-unknown-linux-gnu', '--jobs', '4',
              '--target-dir', str(out / 'target'), '--manifest-path', str(previous.CRATE / 'Cargo.toml')]
    commands = [
        ('child-check', ['/usr/bin/cargo', 'check', *common, '--lib', '--bin', 'rook2', '--features', 'child-preparation'], False),
        ('combined-tests', ['/usr/bin/cargo', 'test', *common, '--lib', '--features', 'child-preparation,branch-transactions',
                            'actual_child_map', '--', '--test-threads=1'], True),
    ]
    received = []; launching = False; cleaning = False
    def interrupted(number, _frame):
        received.append(number)
        if not launching and not cleaning:
            raise InterruptedError('external signal ' + str(number))
    for number in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
        signal.signal(number, interrupted)
    try:
        for name, args, test in commands:
            begin = time.monotonic_ns(); stage_deadline = min(deadline, begin + 300 * 10**9)
            assert begin < stage_deadline
            local_env = dict(env)
            if test:
                local_env['RUST_MIN_STACK'] = '16777216'
            child = None
            with (out / (name + '.stdout')).open('xb') as stdout, (out / (name + '.stderr')).open('xb') as stderr:
                try:
                    launching = True
                    try:
                        child = subprocess.Popen(args, cwd=previous.CRATE, env=local_env, stdout=stdout, stderr=stderr, start_new_session=True)
                    finally:
                        launching = False
                    if received:
                        raise InterruptedError('external stop requested during launch')
                    code = child.wait(timeout=max(0, (stage_deadline - time.monotonic_ns()) / 1e9))
                except BaseException:
                    cleaning = True
                    if child is not None:
                        try: os.killpg(child.pid, signal.SIGTERM)
                        except ProcessLookupError: pass
                        until = time.monotonic() + 3
                        while time.monotonic() < until: time.sleep(.05)
                        try: os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError: pass
                        child.wait(timeout=5)
                    raise
            row = {'name': name, 'argv': args, 'pid': child.pid, 'exit': code,
                   'startedMonotonicNs': begin, 'endedMonotonicNs': time.monotonic_ns(),
                   'deadlineMonotonicNs': stage_deadline, 'testThreadStackBytes': 16777216 if test else None,
                   'stdoutSha256': previous.sha(out / (name + '.stdout')), 'stderrSha256': previous.sha(out / (name + '.stderr'))}
            state['stages'].append(row); save()
            assert code == 0 and row['endedMonotonicNs'] < stage_deadline, (name, code)
            if test:
                passed = sorted(re.findall(r'^test (\S+) \.\.\. ok$', (out / (name + '.stdout')).read_text(), re.M))
                assert passed == sorted(ready['featureFallback']['expectedTests'])
            assert previous.source() == ready
            print(name + ' passed', flush=True)
        state['complete'] = True
    except BaseException as error:
        state['failure'] = repr(error)
        raise
    finally:
        state['endedMonotonicNs'] = time.monotonic_ns(); state['receivedSignals'] = received
        state['sourceUnchanged'] = previous.source() == ready
        state['priorInputsUnchanged'] = all(previous.sha(p) == digest for p, digest in state['priorInputSha256'].items())
        if state['endedMonotonicNs'] >= deadline or not state['sourceUnchanged'] or not state['priorInputsUnchanged']:
            state['complete'] = False
        save()
    assert state['complete']


if __name__ == '__main__':
    main()
