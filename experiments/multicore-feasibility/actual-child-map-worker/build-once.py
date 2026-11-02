#!/usr/bin/env python3
"""Build one generic experimental image after the recorded focused controls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('actual_child_map_focused_v2', HERE / 'focused-v2.py')
focused = importlib.util.module_from_spec(spec); spec.loader.exec_module(focused)
FIRST = Path('/home/legolas/rook2-experiments/actual-child-map-focused-20261102-02')
FEATURE = Path('/home/legolas/rook2-experiments/actual-child-map-feature-continuation-20261102-01')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    out = parser.parse_args().output.resolve()
    assert out.parent == Path('/home/legolas/rook2-experiments') and not out.exists()
    assert set(os.sched_getaffinity(0)) == focused.HELPERS
    ready = focused.source(); prep = focused.read(HERE / 'preparation-v2.json')
    assert prep['sourceAfter'] == ready['sourceAfter'] and prep['runnerSha256'] == focused.sha(HERE / 'focused-v2.py')
    assert prep['sourcePatchSha256'] == focused.sha(HERE / 'source-v2.patch')
    first, feature = focused.read(FIRST / 'result.json'), focused.read(FEATURE / 'result.json')
    assert not first['complete'] and first['sourceUnchanged']
    assert [(r['name'], r['exit']) for r in first['stages']] == [('default', 0), ('branch-transactions', 0), ('child-preparation', 101)]
    assert feature['complete'] and feature['sourceUnchanged'] and feature['priorInputsUnchanged']
    assert [(r['name'], r['exit']) for r in feature['stages']] == [('child-check', 0), ('combined-tests', 0)]
    for root, state in [(FIRST, first), (FEATURE, feature)]:
        for row in state['stages']:
            for stream in ['stdout', 'stderr']:
                assert focused.sha(root / (row['name'] + '.' + stream)) == row[stream + 'Sha256']
    inputs = [Path(__file__).resolve(), HERE / 'build-adapter.py', HERE / 'focused-v2.py',
              HERE / 'preparation-v2.json', HERE / 'source-v2.patch', FIRST / 'result.json', FEATURE / 'result.json']
    inputs += [FIRST / (row['name'] + '.' + stream) for row in first['stages'] for stream in ['stdout', 'stderr']]
    inputs += [FEATURE / (row['name'] + '.' + stream) for row in feature['stages'] for stream in ['stdout', 'stderr']]
    pins = {str(path): focused.sha(path) for path in inputs}
    out.mkdir(); start = time.monotonic_ns(); deadline = start + 300 * 10**9
    command = ['/usr/bin/python3', '-B', str(HERE / 'build-adapter.py'), '--crate', str(focused.CRATE),
               '--mode', 'generic', '--bin', 'rook2', '--jobs', '4', '--output', str(out / 'build')]
    state = {'complete': False, 'failure': None, 'startedMonotonicNs': start, 'deadlineMonotonicNs': deadline,
             'argv': command, 'sourceReadySha256': focused.READY_SHA, 'inputSha256': pins,
             'scope': 'One generic experimental build; no native search, timing, PGO or qualification.'}
    received = []; launching = False; cleaning = False; child = None
    def interrupted(number, _frame):
        received.append(number)
        if not launching and not cleaning: raise InterruptedError('external signal ' + str(number))
    for number in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]: signal.signal(number, interrupted)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ROOK2_', 'CARGO_PROFILE_'))
           and k not in ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
                         'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER', 'RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin', PYTHONDONTWRITEBYTECODE='1')
    try:
        with (out / 'stdout').open('xb') as stdout, (out / 'stderr').open('xb') as stderr:
            try:
                launching = True
                try: child = subprocess.Popen(command, cwd=focused.CRATE, env=env, stdout=stdout, stderr=stderr, start_new_session=True)
                finally: launching = False
                if received: raise InterruptedError('external stop requested during launch')
                code = child.wait(timeout=max(0, (deadline - time.monotonic_ns()) / 1e9))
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
        state.update(pid=child.pid, exit=code, stdoutSha256=focused.sha(out / 'stdout'), stderrSha256=focused.sha(out / 'stderr'))
        assert code == 0 and time.monotonic_ns() < deadline
        receipt = focused.read(out / 'build/receipt.json')
        assert receipt['source_sha256_before'] == receipt['source_sha256_after'] == ready['sourceAfter']
        assert receipt['mode'] == 'generic' and receipt['target_cpu'] == 'x86-64' and receipt['pgo']['mode'] == 'none'
        assert receipt['initial_affinity'] == receipt['build_affinity'] == receipt['restored_affinity'] == sorted(focused.HELPERS)
        original = Path(receipt['binary_output']['path'])
        assert focused.sha(original) == receipt['binary_output']['sha256']
        image = out / 'rook2-candidate'; shutil.copy2(original, image)
        assert focused.sha(image) == receipt['binary_output']['sha256']
        assert focused.source() == ready and all(focused.sha(p) == digest for p, digest in pins.items())
        state.update(complete=True, image=str(image), imageSha256=focused.sha(image), buildReceiptSha256=focused.sha(out / 'build/receipt.json'))
    except BaseException as error:
        state['failure'] = repr(error)
        raise
    finally:
        state['endedMonotonicNs'] = time.monotonic_ns(); state['receivedSignals'] = received
        if state['endedMonotonicNs'] >= deadline: state['complete'] = False
        (out / 'result.json').write_text(json.dumps(state, indent=2) + '\n')
    assert state['complete']
    print('one generic experimental build complete; no engine run', flush=True)


if __name__ == '__main__': main()
