#!/usr/bin/env python3
"""Freeze source and run the first bounded actual-child-map focused controls."""
import argparse
import difflib
import hashlib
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
CRATE = Path('/home/legolas/rook2-experiments/workspaces/actual-child-map-20261101-01')
BASE = Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
READY = CRATE / 'source-ready.json'
READY_SHA = 'f308bed30b2e3217f480f20a9e6585b08b1185214f000a4c7816360ceda1d147'
HELPERS = {0, 1, 8, 9, 10, 11, 12, 13}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def snapshot(root):
    names = [Path('Cargo.toml'), Path('Cargo.lock')]
    names += sorted(path.relative_to(root) for path in (root / 'src').rglob('*.rs'))
    return {str(name): sha(root / name) for name in names}


def source():
    assert sha(READY) == READY_SHA
    ready = read(READY)
    assert ready['sourceRoot'] == str(CRATE) and ready['baselineRoot'] == str(BASE)
    assert ready['sourceBefore'] == snapshot(BASE) and ready['sourceAfter'] == snapshot(CRATE)
    assert len(ready['sourceBefore']) == 69 and len(ready['sourceAfter']) == 72
    assert sha(CRATE / ready['proofDocument']) == ready['proofDocumentSha256']
    for path, digest in ready['referencesSha256'].items():
        assert sha(path) == digest, path
    return ready


def prepare():
    ready = source()
    destination = HERE / 'source-v1.patch'
    assert not destination.exists()
    parts = []
    for name in sorted(ready['modified'] + ready['added']):
        before = (BASE / name).read_text().splitlines(keepends=True) if name in ready['sourceBefore'] else []
        after = (CRATE / name).read_text().splitlines(keepends=True)
        assert not before or before[-1].endswith('\n')
        assert not after or after[-1].endswith('\n')
        parts.append(f'diff --git a/{name} b/{name}\n')
        if not before:
            parts.append('new file mode 100644\n')
        parts.extend(difflib.unified_diff(before, after, fromfile=f'a/{name}' if before else '/dev/null', tofile=f'b/{name}'))
    with destination.open('x') as stream:
        stream.write(''.join(parts))
    assert source() == ready
    value = {'schema': 'rook2-actual-child-map-focused-v1', 'sourceReady': str(READY),
             'sourceReadySha256': READY_SHA, 'sourcePatchSha256': sha(destination),
             'runnerSha256': sha(__file__), 'sourceBefore': ready['sourceBefore'],
             'sourceAfter': ready['sourceAfter'], 'focused': ready['focused'],
             'featureFallback': ready['featureFallback'], 'totalSeconds': 900,
             'perStageSeconds': 300, 'testThreadStackBytes': 16777216,
             'scope': 'Focused debug-library tests only; no release build, replay, performance or qualification.'}
    with (HERE / 'preparation.json').open('x') as stream:
        json.dump(value, stream, indent=2); stream.write('\n')
    print('source-only preparation complete; no test or build started', flush=True)


def run(out):
    prep = read(HERE / 'preparation.json')
    assert prep['runnerSha256'] == sha(__file__) and prep['sourcePatchSha256'] == sha(HERE / 'source-v1.patch')
    ready = source()
    assert prep['sourceAfter'] == ready['sourceAfter'] and prep['sourceBefore'] == ready['sourceBefore']
    assert set(os.sched_getaffinity(0)) == HELPERS
    out = out.resolve()
    assert out.parent == Path('/home/legolas/rook2-experiments') and not out.exists()
    out.mkdir()
    start = time.monotonic_ns(); deadline = start + 900 * 10**9
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ROOK2_', 'CARGO_PROFILE_'))
           and k not in ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS',
                         'CARGO_ENCODED_RUSTFLAGS', 'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER',
                         'RUSTC_WORKSPACE_WRAPPER', 'RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64',
               CARGO_INCREMENTAL='0', RUST_MIN_STACK='16777216', PYTHONDONTWRITEBYTECODE='1')
    state = {'complete': False, 'failure': None, 'startedMonotonicNs': start,
             'deadlineMonotonicNs': deadline, 'preparationSha256': sha(HERE / 'preparation.json'),
             'sourceReadySha256': READY_SHA, 'testEnvironment': {'RUST_MIN_STACK': env['RUST_MIN_STACK']},
             'housekeepingAffinity': sorted(HELPERS), 'stages': []}
    def save():
        (out / 'result.json').write_text(json.dumps(state, indent=2) + '\n')
    save()
    try:
        for name, feature in [('default', None), ('branch-transactions', 'branch-transactions'),
                              ('child-preparation', 'child-preparation')]:
            assert time.monotonic_ns() < deadline
            args = ['/usr/bin/cargo', 'test', '--offline', '--locked', '--lib', '--target',
                    'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', str(out / 'target'),
                    '--manifest-path', str(CRATE / 'Cargo.toml')]
            if feature:
                args += ['--features', feature]
            args += ['actual_child_map', '--', '--test-threads=1']
            begin = time.monotonic_ns(); stage_deadline = min(deadline, begin + 300 * 10**9)
            with (out / f'{name}.stdout').open('xb') as stdout, (out / f'{name}.stderr').open('xb') as stderr:
                child = subprocess.Popen(args, cwd=CRATE, env=env, stdout=stdout, stderr=stderr, start_new_session=True)
                try:
                    code = child.wait(timeout=max(0, (stage_deadline - time.monotonic_ns()) / 1e9))
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGTERM)
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL); child.wait(timeout=5)
                    raise TimeoutError(name + ' test deadline')
            row = {'name': name, 'argv': args, 'pid': child.pid, 'exit': code,
                   'startedMonotonicNs': begin, 'endedMonotonicNs': time.monotonic_ns(),
                   'deadlineMonotonicNs': stage_deadline, 'stdoutSha256': sha(out / f'{name}.stdout'),
                   'stderrSha256': sha(out / f'{name}.stderr')}
            state['stages'].append(row); save()
            assert code == 0 and row['endedMonotonicNs'] < stage_deadline, (name, code)
            expected = ready['focused']['expectedTests'] if feature is None else ready['featureFallback']['expectedTests']
            text = (out / f'{name}.stdout').read_text()
            passed = sorted(re.findall(r'^test (\S+) \.\.\. ok$', text, re.M))
            assert passed == sorted(expected), (name, len(passed), len(expected))
            assert source() == ready
            print(name + ': ' + str(len(passed)) + ' focused controls passed', flush=True)
        state['complete'] = True
    except BaseException as error:
        state['failure'] = repr(error)
        raise
    finally:
        state['endedMonotonicNs'] = time.monotonic_ns()
        state['sourceUnchanged'] = snapshot(CRATE) == ready['sourceAfter'] and snapshot(BASE) == ready['sourceBefore']
        if state['endedMonotonicNs'] >= deadline or not state['sourceUnchanged']:
            state['complete'] = False
        save()
    assert state['complete']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    assert args.prepare != (args.output is not None)
    prepare() if args.prepare else run(args.output)
