#!/usr/bin/env python3
"""Independent saved-raw digest/cohort/affinity/timing and wait4 audit."""
import argparse
import ast
import json
import math
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, FIXTURE, WORKLOADS, HELPERS, BUILD_ADAPTER, MODES, WARMUP, MEASURE,
    LIMITS, admit_build, baseline, code_paths, dist, effective_options, preparation, read, schedule, sha)

# Reuse only this pure saved-ledger function; importing the old runner would
# introduce unrelated adapter imports. Its complete source is frozen as input.
ledger_path = HERE.parent/'owner-early-order/reconcile.py'
ledger_node = next(n for n in ast.parse(ledger_path.read_text()).body
    if isinstance(n, ast.FunctionDef) and n.name == 'housekeeping_audit')
exec(compile(ast.Module(body=[ledger_node], type_ignores=[]), str(ledger_path), 'exec'), globals())


def integer(value, maximum=2**64-1):
    assert type(value) is int and 0 <= value <= maximum, value
    return value


def report_audit(report, native, step):
    required = {'schema', 'mode', 'fixtureCases', 'warmupOrders', 'measuredOrders', 'selectedCases', 'cohortSize',
        'expectedDigest', 'warmupDigest', 'measuredDigest', 'expectedWarmupDigest', 'wallNs', 'processCpuNs',
        'warmupWallNs', 'warmupProcessCpuNs', 'ownerPlacement', 'helperPlacement', 'workerReceipt',
        'configuredThreads', 'validationOrders', 'scope', 'timingBoundaries'}
    assert set(report) == required
    assert report['schema'] == 'rook2-priority-probe-v1' and report['mode'] == step['mode']
    assert report['warmupOrders'] == WARMUP and report['measuredOrders'] == MEASURE
    assert report['fixtureCases'] == 54
    selected = report['selectedCases']
    assert integer(report['cohortSize']) == integer(report['validationOrders']) == len(selected) > 0
    fixtures = read(WORKLOADS)['cases']
    order = [case['id'] for case in fixtures]
    assert len({case['id'] for case in selected}) == len(selected)
    assert [case['id'] for case in selected] == [name for name in order if name in {case['id'] for case in selected}]
    inputs = {case['id']:case for case in fixtures}
    for index, case in enumerate(selected):
        assert set(case) == {'id', 'inventorySize', 'side', 'primary', 'secondary', 'historyMoves', 'avd',
                            'own', 'opponent', 'hintPresent', 'validationOrders', 'warmupOrders', 'measuredOrders'}
        assert 32 <= integer(case['inventorySize']) <= 512
        original = inputs[case['id']]
        params, moves = original['personality']['parameters'], original['position']['moves']
        assert case['historyMoves'] == len(moves) and case['side'] == ('black' if len(moves)%2 else 'white')
        assert case['avd'] == params['avd']
        assert case['own'] == [params[key] for key in ['myp', 'myn', 'myb', 'myr', 'myq']]
        assert case['opponent'] == [params[key] for key in ['opp', 'opn', 'opb', 'opr', 'opq']]
        integer(case['primary']); integer(case['secondary'])
        assert type(case['hintPresent']) is bool and case['hintPresent'] == bool(index%2)
        assert case['validationOrders'] == 1
        assert case['warmupOrders'] == WARMUP//len(selected)+(index < WARMUP%len(selected))
        assert case['measuredOrders'] == MEASURE//len(selected)+(index < MEASURE%len(selected))
    if len(selected) >= 2:
        assert {case['hintPresent'] for case in selected} == {False, True}
    for key in ['expectedDigest', 'warmupDigest', 'measuredDigest', 'expectedWarmupDigest']:
        assert isinstance(report[key], str) and re.fullmatch(r'[0-9a-f]{16}', report[key])
    assert report['measuredDigest'] == report['expectedDigest']
    assert report['warmupDigest'] == report['expectedWarmupDigest']
    assert 0 < integer(report['wallNs']) <= native['wholeWallNs']
    assert 0 < integer(report['processCpuNs']) <= native['wholeCpuSeconds']*10**9+100000
    assert 0 < integer(report['warmupWallNs']) and report['warmupWallNs']+report['wallNs'] <= native['wholeWallNs']
    assert 0 < integer(report['warmupProcessCpuNs']) and report['warmupProcessCpuNs']+report['processCpuNs'] <= native['wholeCpuSeconds']*10**9+100000
    owner = report['ownerPlacement']
    assert owner == dict(pid=native['nativePid'], tid=native['nativePid'], cpu=14, affinityCpus=[14])
    multiple = step['mode'] in ['idle2', 'split2']
    assert report['configuredThreads'] == (2 if multiple else 1)
    if multiple:
        helper = report['helperPlacement']
        assert set(helper) == {'tid', 'cpu', 'affinityCount', 'affinityCpus'}
        assert integer(helper['tid'], 2**31-1) > 0 and helper['tid'] != owner['tid']
        assert helper['cpu'] == 6 and helper['affinityCount'] == 1 and helper['affinityCpus'] == [6]
        worker = report['workerReceipt']
        assert set(worker) == {'submitted', 'completed', 'retired', 'closed', 'joined', 'errors'}
        assert worker['closed'] is worker['joined'] is True and integer(worker['errors']) == 0
        requests = len(selected)+WARMUP+MEASURE if step['mode'] == 'split2' else 0
        assert integer(worker['submitted']) == integer(worker['completed']) == integer(worker['retired']) == requests
    else:
        assert report['helperPlacement'] is report['workerReceipt'] is None
    assert all(isinstance(report[key], str) and report[key] for key in ['timingBoundaries', 'scope'])
    return {key:report[key] for key in required if key not in ['schema', 'scope', 'timingBoundaries']}


def audit_run(root):
    root = Path(root).resolve()
    state, plan = read(root/'pipeline.json'), read(root/'plan.json')
    assert state['schema'] == 'rook2-priority-probe-pipeline-v1' and state['complete'] and state['failure'] is None and state['active'] is None
    prepared_path = Path(state['preparation'])
    prepared = preparation(prepared_path)
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == sha(prepared_path)
    assert state['protectedArtifacts'] == baseline()
    start, deadline = state['pipelineStartMonotonicNs'], state['pipelineDeadlineMonotonicNs']
    assert deadline == start+900*10**9 and start < state['endedMonotonicNs'] < deadline
    expected_stages = []
    for index, focused in enumerate(prepared['focused']):
        command = ['/usr/bin/cargo', 'test', '--offline', '--locked', *focused['target'], '--target', 'x86_64-unknown-linux-gnu',
            '--jobs', '4', '--target-dir', str(root/'test-target'), '--manifest-path', str(CRATE/'Cargo.toml')]
        if focused.get('features'):
            command += ['--features', ','.join(focused['features'])]
        command += [focused['selector'], '--', '--test-threads=1']
        expected_stages.append((f'tests-{index:02d}-{focused["name"]}', command, focused.get('limitSeconds',300), focused))
    expected_stages.append(('candidate-build', ['/usr/bin/python3', str(BUILD_ADAPTER), '--crate', str(CRATE), '--mode', 'generic',
        '--bin', prepared['binaryName'], '--jobs', '4', '--output', str(root/'candidate-build')], LIMITS['buildSeconds'], None))
    assert [row['stage'] for row in state['stages']] == [row[0] for row in expected_stages]
    previous = start
    for row, (name, command, cap, focused) in zip(state['stages'], expected_stages):
        assert row['argv'] == command and row['cwd'] == str(ROOT) and row['exit'] == 0
        assert previous <= row['startedMonotonicNs'] < row['endedMonotonicNs'] < row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs'] == min(deadline, row['startedMonotonicNs']+cap*10**9)
        assert not Path(f'/proc/{row["pid"]}').exists()
        previous = row['endedMonotonicNs']
        for suffix in ['stdout', 'stderr']:
            assert sha(root/(name+'.'+suffix)) == row[suffix+'Sha256']
        if focused:
            text = (root/(name+'.stdout')).read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
            assert passed == row['passedTests'] and sorted(passed) == focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [(str(focused['expectedPassed']), '0', '0')]
    image = root/prepared['binaryName']
    admit_build(root/'candidate-build', image, prepared)
    assert plan['schema'] == 'rook2-priority-probe-plan-v1' and plan['schedule'] == schedule()
    assert plan['image'] == str(image) and plan['imageSha256'] == sha(image)
    assert plan['fixture'] == prepared['fixture'] and plan['source'] == prepared['candidateSource']
    assert plan['effectiveOptions'] == effective_options(root/'candidate-build', prepared['binaryName'])
    assert plan['pipelineStartMonotonicNs'] == start and plan['pipelineDeadlineMonotonicNs'] == deadline
    assert all(str(path) in plan['inputSha256'] for path in code_paths())
    for path, digest in plan['inputSha256'].items():
        assert sha(path) == digest, path
    assert len(state['lives']) == 12
    summaries, identities, reference = [], [], None
    for index, (step, row) in enumerate(zip(schedule(), state['lives'])):
        directory = root/f'life-{index:02d}-{step["mode"]}'
        assert row['step'] == step and row['directory'] == str(directory)
        native, launch, raw = read(directory/'native.json'), read(directory/'launch.json'), read(directory/'stdout.raw')
        assert native['schema'] == 'rook2-priority-probe-wait4-v1' and native['step'] == step
        assert row['nativeReceiptSha256'] == sha(directory/'native.json')
        command = [str(image), '--mode', step['mode'], '--warmup', str(WARMUP), '--measure', str(MEASURE)]
        mask = [6,14] if step['mode'] in ['idle2', 'split2'] else [14]
        assert native['argv'] == command and native['image'] == str(image)
        assert native['imageSha256Before'] == native['imageSha256After'] == sha(image)
        assert native['supervisorPid'] == state['supervisorPid'] and native['supervisorAffinity'] == sorted(HELPERS)
        assert native['nativePreExec'] == [dict(pid=native['nativePid'], pgid=native['nativePid'], affinity=mask)]
        assert native['waitStatus'] == native['exit'] == 0 and native['joined'] and native['failure'] is None and native['cleanupSignals'] == []
        assert not Path(f'/proc/{native["nativePid"]}').exists()
        assert previous <= native['startedMonotonicNs'] < native['reapedMonotonicNs'] <= state['endedMonotonicNs']
        assert native['deadlineMonotonicNs'] == min(deadline, native['startedMonotonicNs']+120*10**9)
        assert native['reapedMonotonicNs'] < native['deadlineMonotonicNs']
        assert native['wholeWallNs'] == native['reapedMonotonicNs']-native['startedMonotonicNs'] > 0
        assert all(type(native[key]) in [int,float] and math.isfinite(native[key]) and native[key] >= 0 for key in ['userCpuSeconds', 'systemCpuSeconds', 'wholeCpuSeconds'])
        assert native['wholeCpuSeconds'] == native['userCpuSeconds']+native['systemCpuSeconds'] > 0 and integer(native['rssKiB']) > 0
        assert launch == dict(argv=command, step=step, stdin=str(FIXTURE), stdinSha256=sha(FIXTURE), nativePreExecMask=mask,
            startedMonotonicNs=native['startedMonotonicNs'], deadlineMonotonicNs=native['deadlineMonotonicNs'])
        assert (directory/'stderr.raw').read_bytes() == b'' and (directory/'stdout.raw').read_bytes().endswith(b'\n')
        assert (directory/'stdout.raw').stat().st_size <= 1024*1024
        assert native['rawSha256'] == {name:sha(directory/name) for name in ['stdout.raw', 'stderr.raw']}
        summary = report_audit(raw, native, step)
        assert row['report'] == summary
        cohort = {key:summary[key] for key in ['selectedCases', 'expectedDigest', 'expectedWarmupDigest']}
        if reference is None:
            reference = cohort
        assert cohort == reference
        summaries.append(summary)
        identities.append(dict(mode=step['mode'], round=step['round'], nativePid=native['nativePid'],
            owner=raw['ownerPlacement'], helper=raw['helperPlacement']))
        previous = native['reapedMonotonicNs']
    assert len({row['nativePid'] for row in identities}) == 12
    restored = housekeeping_audit(root/'housekeeping.json', len(prepared['focused'])+1+12)
    metrics = ['wallNs', 'processCpuNs']
    costs = [dict(mode=mode, **{key:dist([row[key] for row in summaries if row['mode'] == mode]) for key in metrics},
        wholeCpuSeconds=dist([read(Path(row['directory'])/'native.json')['wholeCpuSeconds'] for row in state['lives'] if row['step']['mode'] == mode]),
        wholeWallNs=dist([read(Path(row['directory'])/'native.json')['wholeWallNs'] for row in state['lives'] if row['step']['mode'] == mode]),
        rssKiB=dist([read(Path(row['directory'])/'native.json')['rssKiB'] for row in state['lives'] if row['step']['mode'] == mode])) for mode in MODES]
    selected = reference['selectedCases']
    counts = selected
    assert state['endedMonotonicNs'] <= time.monotonic_ns() < deadline
    return dict(schema='rook2-priority-probe-audit-v1', complete=True, raw=str(root), nativeLives=12,
        focusedPassed=sum(row['expectedPassed'] for row in prepared['focused']), modes=MODES, warmup=WARMUP, measure=MEASURE,
        cohort=counts, expectedDigest=reference['expectedDigest'], expectedWarmupDigest=reference['expectedWarmupDigest'],
        summaries=costs, identities=identities, fixture=prepared['fixture'], effectiveOptions=plan['effectiveOptions'],
        image=dict(path=str(image), sha256=sha(image)), source=prepared['candidateSource'], protectedArtifacts=baseline(),
        housekeeping=restored, pipelineStartMonotonicNs=start, pipelineDeadlineMonotonicNs=deadline,
        rawSha256={str(path):sha(path) for path in [root/'pipeline.json', root/'plan.json', root/'housekeeping.json']},
        scope='Standalone kernel only: repeated/warm fixture contexts and synthetic learning; fresh borrowed-input descriptor, '
              'release/acquire and synchronous drain are priced per call. No Search/TT dependencies, color-helper contention, '
              'integrated speedup, PGO, adoption or broad qualification. Three observations/mode, medians/ranges; '
              'actual driver affinity and guest housekeeping do not establish continuous host exclusivity.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output or root/'reconciled.json'
    assert not output.exists()
    value = audit_run(root)
    with output.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({key:value[key] for key in ['complete', 'nativeLives', 'cohort', 'summaries']}, indent=2))


if __name__ == '__main__':
    main()
