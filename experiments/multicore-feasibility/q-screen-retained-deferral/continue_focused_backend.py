#!/usr/bin/env python3
"""One bounded Q-retained focused/build/backend discriminator; never run an engine."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXPERIMENTS = Path('/home/legolas/rook2-experiments')
READY = HERE / 'source-ready-v2.json'
READY_SHA = '1b92b5abb5f2534b5ec091635268c7837e6e640b8061d1156b97faa47fc91db7'
H = {0, 1, 2, 3, 8, 9, 10, 11, 12, 13}
BASE_RAW = EXPERIMENTS / 'tt-prefetch-20261101-01'
BASE_SHA = 'a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e'
ADAPTER = HERE.parent / 'colors-three/build_adapter.py'
EPOCH = HERE.parent / 'epoch-colors/common.py'
HOUSEKEEPING = HERE.parent / 'coarse-pure-salvage/housekeeping.py'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def snapshot(root):
    paths = [root / 'Cargo.toml', root / 'Cargo.lock']
    paths += sorted(p for p in (root / 'src').rglob('*') if p.is_file())
    paths += [root / n for n in ['build.rs', 'rust-toolchain', 'rust-toolchain.toml'] if (root / n).is_file()]
    return {str(p.relative_to(root)): sha(p) for p in paths}


def source():
    assert sha(READY) == READY_SHA
    value = read(READY)
    assert len(value['sourceBefore']) == 70 and len(value['sourceAfter']) == 71
    assert snapshot(Path(value['baselineRoot'])) == value['sourceBefore']
    assert snapshot(Path(value['sourceRoot'])) == value['sourceAfter']
    for ref in [value['baselinePreparation'], value['sourcePatch'], value['proofDocument']]:
        assert sha(ref['path']) == ref['sha256']
    prior=value['priorFailure']
    for path,digest in prior['inputSha256'].items():assert sha(path)==digest,path
    previous=read(prior['sourceReadyPath']);assert snapshot(Path(previous['sourceRoot']))==previous['sourceAfter']
    failed=read(prior['resultPath']);assert not failed['complete'] and failed['sourceUnchanged'] and failed['inputsUnchanged']
    assert [(r['name'],r['exit']) for r in failed['stages']]==[('default',0),('branch-transactions',101)]
    assert all(r['reaped'] and not r['remainingIdentities'] for r in failed['stages'])
    text=(Path(prior['resultPath']).parent/'default.stdout').read_text()
    assert sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))==sorted(value['focused']['expectedTests'])
    assert re.search(r'^test result: ok\. 6 passed; 0 failed; 0 ignored;',text,re.M)

    assert sha(BASE_RAW / 'rook2-candidate') == BASE_SHA
    return value


def effective_options(directory):
    # Reuse the exact released epoch admission logic, without importing its
    # unrelated replay/idle adapters or launching a process during import.
    text = EPOCH.read_text()
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == 'effective_options')
    scope = {'shlex': shlex}
    exec(compile(ast.get_source_segment(text, node), str(EPOCH), 'exec'), scope)
    return scope['effective_options'](directory)


def admit_build(directory, crate, expected, image):
    receipt = read(directory / 'receipt.json')
    assert receipt['outcome'] == 'build-succeeded-with-stable-input-snapshot'
    assert receipt['cargo_exit_code'] == receipt['engine_runs'] == 0
    assert receipt['crate'] == str(crate) and receipt['binary_name'] == 'rook2'
    assert receipt['source_sha256_before'] == receipt['source_sha256_after'] == expected == snapshot(crate)
    assert receipt['mode'] == 'generic' and receipt['target_cpu'] == 'x86-64'
    assert receipt['target_triple'] == 'x86_64-unknown-linux-gnu'
    assert receipt['rust_flags'] == ['-C', 'target-cpu=x86-64'] and receipt['pgo']['mode'] == 'none'
    assert receipt['helper_sha256'] == sha(ROOT / 'tools/build.py')
    assert receipt['initial_affinity'] == receipt['build_affinity'] == receipt['restored_affinity'] == sorted(H)
    assert receipt['affinity_adapter'] == dict(path=str(ADAPTER), sha256=sha(ADAPTER),
        original_tool=str(ROOT / 'tools/build.py'), original_tool_sha256=sha(ROOT / 'tools/build.py'),
        only_override='HELPERS', original_helpers=[0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13], helpers=sorted(H))
    for field in ['source_identity_unchanged', 'tool_identity_unchanged', 'cargo_config_unchanged']:
        assert receipt[field] is True
    for field in ['tool_sha256', 'cargo_config_sha256']:
        assert receipt[field + '_before'] == receipt[field + '_after']
    for rel, digest in (expected | receipt['tool_sha256_before']).items():
        assert sha(directory / 'source-before' / rel) == digest
    assert sha(image) == receipt['binary_output']['sha256'] == sha(receipt['binary_output']['path'])
    for name in ['stdout', 'stderr']:
        assert sha(directory / ('build.' + name)) == receipt['logs']['build.' + name]['sha256']
    return receipt, effective_options(directory)


def identity(pid):
    try:
        text = Path(f'/proc/{pid}/stat').read_text()
        fields = text[text.rfind(')') + 2:].split()
        return {'pid': pid, 'starttime': int(fields[19]), 'pgrp': int(fields[2]), 'state': fields[0]}
    except (FileNotFoundError, ProcessLookupError):
        return None


def group_members(pgrp):
    result = []
    for item in Path('/proc').iterdir():
        if item.name.isdigit():
            row = identity(int(item.name))
            if row and row['pgrp'] == pgrp:
                result.append(row)
    return result


def matching(row):
    current = identity(row['pid'])
    return current and current['starttime'] == row['starttime']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.resolve()
    assert out.parent == EXPERIMENTS and not out.exists()
    ready = source()
    crate = Path(ready['sourceRoot'])
    assert not (crate / 'target/dev-generic').exists(), 'no reuse of a prior generic build'
    old, old_options = admit_build(BASE_RAW / 'candidate-build', Path(ready['baselineRoot']), ready['sourceBefore'], BASE_RAW / 'rook2-candidate')
    paths = [READY, Path(__file__).resolve(), HERE.parent/'q-caller-owned-child/focused_backend.py', ADAPTER, ADAPTER.parent / 'common.py', EPOCH,
             HOUSEKEEPING, ROOT / 'tools/build.py', BASE_RAW / 'candidate-build/receipt.json',
             BASE_RAW / 'candidate-build/build.stderr', HERE / 'source-v2.patch',
             Path(ready['baselinePreparation']['path']), Path(ready['proofDocument']['path']),
             Path('/usr/bin/nm'), Path('/usr/bin/objdump'), Path('/usr/bin/addr2line'), Path('/usr/bin/readelf'), HERE/'focused-plan.md']
    paths += [Path(p) for p in ready['priorFailure']['inputSha256']]
    pins = {str(path): sha(path) for path in paths}
    tt_source = (HERE.parent / 'tt-prefetch/common.py').read_text()
    tt_assignment = next(n for n in ast.parse(tt_source).body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'TESTS' for t in n.targets))
    tt_tests = sorted(ast.literal_eval(tt_assignment.value.args[0]))
    pins[str(HERE.parent / 'tt-prefetch/common.py')] = sha(HERE.parent / 'tt-prefetch/common.py')
    assert len(tt_tests) == 7
    spec = importlib.util.spec_from_file_location('q_screen_retained_housekeeping', HOUSEKEEPING)
    housekeeping = importlib.util.module_from_spec(spec); spec.loader.exec_module(housekeeping)
    placement = housekeeping.Placement()
    original_affinity = sorted(os.sched_getaffinity(0))
    assert H <= set(original_affinity)
    out.mkdir()
    continuation_start=time.monotonic_ns()
    start=ready['priorFailure']['originalStartMonotonicNs'];deadline=ready['priorFailure']['originalDeadlineMonotonicNs']
    assert deadline==start+1800*10**9 and continuation_start<deadline
    state = dict(schema='rook2-q-screen-retained-focused-backend-v1', complete=False, failure=None,
        sourceReadySha256=READY_SHA, inputSha256=pins, startedMonotonicNs=start, continuationStartedMonotonicNs=continuation_start, priorFailure=ready['priorFailure'], reusedDefault=read(ready['priorFailure']['resultPath'])['stages'][0],
        deadlineMonotonicNs=deadline, stages=[], initialAffinity=original_affinity,
        testThreadStackBytes=16777216, buildRustMinStack=None,
        scope='Focused tests, one non-PGO generic build and static backend capture only; no engine life or performance claim.')
    received = []
    def interrupted(number, _frame):
        received.append(number)
    for number in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
        signal.signal(number, interrupted)
    def save():
        temporary = out / 'result.pending'
        temporary.write_text(json.dumps(state, indent=2) + '\n')
        temporary.replace(out / 'result.json')
    def run(name, argv, env):
        assert not received, received
        assert source() == ready
        placement.apply(H)
        begin = time.monotonic_ns(); stage_deadline = min(deadline, begin + 300 * 10**9)
        assert begin < stage_deadline - 8 * 10**9
        row = dict(name=name, argv=argv, cwd=str(ROOT), startedMonotonicNs=begin,
            deadlineMonotonicNs=stage_deadline, rustMinStack=env.get('RUST_MIN_STACK'))
        state['stages'].append(row); save()
        child = None; reaped = False; owned = {}; cleanup = []
        try:
            with (out / (name + '.stdout')).open('xb') as stdout, (out / (name + '.stderr')).open('xb') as stderr:
                assert not received and time.monotonic_ns() < stage_deadline - 8 * 10**9
                child = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, start_new_session=True)
                row['pid'] = child.pid; row['identity'] = identity(child.pid); save()
                while True:
                    for member in group_members(child.pid):
                        owned[(member['pid'], member['starttime'])] = member
                    pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                    if pid:
                        reaped = True; child.returncode = os.waitstatus_to_exitcode(status)
                        row.update(exit=child.returncode, waitStatus=status, userSeconds=usage.ru_utime,
                            systemSeconds=usage.ru_stime, maxRssKiB=usage.ru_maxrss)
                        break
                    assert not received, received
                    assert time.monotonic_ns() < stage_deadline - 8 * 10**9, name + ' deadline'
                    assert stdout.tell() <= 32 * 1024 * 1024 and stderr.tell() <= 32 * 1024 * 1024
                    time.sleep(.05)
            assert row['exit'] == 0, (name, row['exit'])
            assert not [r for r in owned.values() if matching(r)], 'owned process remains after stage'
        finally:
            # A live, unreaped session leader protects killpg identity. After
            # reaping, signal only previously captured PID/start-time matches.
            if child is not None:
                for member in group_members(child.pid) if not reaped else []:
                    owned[(member['pid'], member['starttime'])] = member
                for sig in [signal.SIGTERM, signal.SIGKILL]:
                    live = [r for r in owned.values() if matching(r)]
                    if not live:
                        break
                    cleanup.append(dict(signal=sig, identities=live))
                    if not reaped and matching(row['identity']):
                        try: os.killpg(child.pid, sig)
                        except ProcessLookupError: pass
                    else:
                        for member in live:
                            if matching(member):
                                try: os.kill(member['pid'], sig)
                                except ProcessLookupError: pass
                    time.sleep(.5)
                if not reaped:
                    until = min(stage_deadline/1e9, time.monotonic() + 5)
                    while time.monotonic() < until:
                        pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                        if pid:
                            reaped = True; child.returncode = os.waitstatus_to_exitcode(status)
                            row.update(exit=child.returncode, waitStatus=status, userSeconds=usage.ru_utime,
                                systemSeconds=usage.ru_stime, maxRssKiB=usage.ru_maxrss)
                            break
                        time.sleep(.05)
                row['reaped'] = reaped
            row.update(endedMonotonicNs=time.monotonic_ns(), cleanup=cleanup,
                ownedIdentities=list(owned.values()), remainingIdentities=[r for r in owned.values() if matching(r)])
            for stream in ['stdout', 'stderr']:
                path = out / (name + '.' + stream)
                if path.exists(): row[stream + 'Sha256'] = sha(path)
            save()
        assert row['endedMonotonicNs'] < stage_deadline and not row['remainingIdentities']
        assert source() == ready
        return row
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ROOK2_', 'CARGO_', 'RUST', 'LLVM_', 'OWNER_SAMPLER_'))
           and k not in ['LD_PRELOAD', 'LD_AUDIT', 'CC', 'CFLAGS', 'CXX', 'CXXFLAGS', 'AR', 'LDFLAGS']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', PYTHONDONTWRITEBYTECODE='1')
    test_env = {**env, 'RUST_MIN_STACK': '16777216', 'RUSTFLAGS': '-C target-cpu=x86-64'}
    try:
        save()
        q_source = (Path(ready['baselineRoot'])/'src/quiescence.rs').read_text()
        q_tests = ['quiescence::tests::'+n for n in re.findall(r'    #\[test\]\n    fn ([A-Za-z_][A-Za-z0-9_]*)\(',q_source)]
        inv_source = (Path(ready['baselineRoot'])/'src/quiescence/q_inventory_tests.rs').read_text()
        inv_tests = ['quiescence::q_inventory_tests::'+n for n in re.findall(r'#\[test\]\nfn ([A-Za-z_][A-Za-z0-9_]*)\(',inv_source)]
        assert len(q_tests)==9 and len(inv_tests)==6 and len(ready['focused']['expectedTests'])==6
        for name, feature, selector, expected in [
            ('branch-transactions', 'branch-transactions', 'q_screen_retained_', ready['focused']['expectedTests']),
            ('combined-exclusion', 'branch-transactions,child-preparation', 'q_screen_retained_', ready['focused']['expectedTests']),
            ('quiescence', None, 'quiescence::tests::', q_tests),
            ('q-inventory', None, 'quiescence::q_inventory_tests::', inv_tests),
            ('tt-prefetch', None, 'tt_prefetch', tt_tests),
            ('node-squares', None, 'evaluator::tests::incremental_squares_match_recomputation_through_special_children', ['evaluator::tests::incremental_squares_match_recomputation_through_special_children']),
            ('node-retry', None, 'evaluator::tests::retry_preserves_child_refresh_and_sibling_inherits_unchanged_parent', ['evaluator::tests::retry_preserves_child_refresh_and_sibling_inherits_unchanged_parent']),
        ]:
            command = ['/usr/bin/cargo', 'test', '--offline', '--locked', '--lib', '--target',
                'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', str(out / 'test-target'),
                '--manifest-path', str(crate / 'Cargo.toml')]
            if feature: command += ['--features', feature]
            command += [selector, '--', '--test-threads=1']
            row = run(name, command, test_env)
            text = (out / (name + '.stdout')).read_text()
            passed = sorted(re.findall(r'^test (\S+) \.\.\. ok$', text, re.M))
            assert passed == sorted(expected), (name, passed, expected)
            assert re.search(r'^test result: ok\. ' + str(len(expected)) + r' passed; 0 failed; 0 ignored;', text, re.M)
            row['passedTests'] = passed; save()
            print(name + ': ' + str(len(passed)) + ' passed', flush=True)
        row = run('generic-build', ['/usr/bin/python3', '-B', str(ADAPTER), '--crate', str(crate),
            '--mode', 'generic', '--bin', 'rook2', '--jobs', '4', '--output', str(out / 'candidate-build')], env)
        new, new_options = admit_build(out / 'candidate-build', crate, ready['sourceAfter'],
            crate / 'target/dev-generic/x86_64-unknown-linux-gnu/release/rook2')
        assert old_options == new_options
        for tool in ['rustc', 'cargo']:
            assert old['toolchain'][tool] == new['toolchain'][tool]
            assert old['toolchain'][tool + '_executable_sha256'] == new['toolchain'][tool + '_executable_sha256']
        assert old['cargo_config_sha256_before'] == new['cargo_config_sha256_before']
        image = out / 'rook2-candidate'; shutil.copy2(new['binary_output']['path'], image)
        assert sha(image) == new['binary_output']['sha256']
        state.update(image=str(image), imageSha256=sha(image), buildReceiptSha256=sha(out / 'candidate-build/receipt.json'),
            actualEffectiveOptions=new_options, baselineImageSha256=BASE_SHA)
        state['backend'] = {}
        for label, binary in [('baseline', BASE_RAW / 'rook2-candidate'), ('candidate', image)]:
            run(label + '-nm', ['/usr/bin/nm', '-S', '--defined-only', '-C', str(binary)], env)
            run(label+'-relocations',['/usr/bin/readelf','-rW',str(binary)],env)
            symbols = []
            for line in (out / (label + '-nm.stdout')).read_text().splitlines():
                match = re.fullmatch(r'([0-9a-fA-F]+) ([0-9a-fA-F]+) [tTwW] (.+)', line)
                if match:
                    address, size, name = match.groups()
                    symbols.append(dict(address=int(address,16), bytes=int(size,16), name=name))
            selected = {}
            for role, fragment in [('q', '::visit_q_impl'), ('child', '::evaluator::Node::child'), ('ordinary', '::visit_ordinary_impl'), ('position','::position::Position::apply_unchecked')]:
                rows = [s for s in symbols if fragment in s['name']]
                assert len(rows) == 1, (label, role, rows)
                selected[role] = rows[0]
                start_address, size = rows[0]['address'], rows[0]['bytes']
                run(label + '-' + role + '-objdump', ['/usr/bin/objdump', '-d', '-l', '-C',
                    '--start-address=' + hex(start_address), '--stop-address=' + hex(start_address+size), str(binary)], env)
            for role, fragment in [('played','::position::Position::played_unchecked'),('nonking','::evaluator::Node::child_nonking_squares'),('screened','::quiescence::ScreenedChild::into_node')]:
                rows=[s for s in symbols if fragment in s['name']]
                assert len(rows)<=1,(label,role,rows)
                selected[role]=rows[0] if rows else None
                if rows:
                    start_address,size=rows[0]['address'],rows[0]['bytes']
                    run(label+'-'+role+'-objdump',['/usr/bin/objdump','-d','-l','-C','--start-address='+hex(start_address),'--stop-address='+hex(start_address+size),str(binary)],env)
            q_text = (out / (label + '-q-objdump.stdout')).read_text()
            child_text = (out / (label + '-child-objdump.stdout')).read_text()
            calls = []
            for role, text in [('q', q_text), ('child', child_text)]:
                for line in text.splitlines():
                    match = re.match(r'\s*([0-9a-f]+):.*\bcall\s+.*<([^>]+)>', line)
                    if match:
                        calls.append(dict(role=role, address=int(match.group(1),16), target=match.group(2)))
            points = sorted({c['address'] for c in calls} | ({0x4b1b4,0x4b3b6,0x4a119} if label == 'baseline' else set()))
            run(label + '-addr2line', ['/usr/bin/addr2line', '-a', '-f', '-C', '-i', '-e', str(binary),
                *[hex(point) for point in points]], env)
            state['backend'][label] = dict(image=str(binary), imageSha256=sha(binary), symbols=selected, callSites=calls, allQCallLines=[line for line in q_text.splitlines() if re.search(r'\bcall\b',line)], allChildCallLines=[line for line in child_text.splitlines() if re.search(r'\bcall\b',line)])
            save()
        assert sha(BASE_RAW / 'rook2-candidate') == BASE_SHA and sha(image) == state['imageSha256']
        state['complete'] = True
    except BaseException as error:
        state['failure'] = repr(error)
        state['complete'] = False
        raise
    finally:
        state['housekeepingApply'] = placement.events
        try:
            state['housekeepingRestored'] = placement.restore()
            for row in state['housekeepingRestored']:
                key = (row['pid'], row['tid'], row['starttime'])
                expected = placement.original.get(key)
                if expected is None:
                    process = identity(row['pid'])
                    expected = placement.leaders.get((row['pid'], process['starttime'])) if process else None
                assert expected == row['restored'], (row, expected)
        except BaseException as error:
            state['restorationFailure']=repr(error);state['complete']=False
        finally:
            try:os.sched_setaffinity(0, original_affinity)
            except BaseException as error:state['selfRestorationFailure']=repr(error);state['complete']=False
            state.update(restoredAffinity=sorted(os.sched_getaffinity(0)), endedMonotonicNs=time.monotonic_ns(), receivedSignals=received)
            try:state['sourceUnchanged'] = source() == ready
            except BaseException as error:state['sourceUnchanged']=False;state['sourceFailure']=repr(error)
            state['inputsUnchanged'] = all(sha(p) == digest for p, digest in pins.items())
            if state['endedMonotonicNs'] >= deadline or not state['sourceUnchanged'] or not state['inputsUnchanged'] or received or state['restoredAffinity']!=original_affinity:
                state['complete'] = False
            save()
    assert state['complete']
    print(json.dumps({'complete': True, 'image': state['image'], 'sha256': state['imageSha256'],
        'restoredAffinity': state['restoredAffinity']}), flush=True)


if __name__ == '__main__':
    main()
