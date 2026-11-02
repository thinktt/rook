#!/usr/bin/env python3
"""Saved-raw strict replay, placement, lifecycle and descriptive cost audit."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, ACCOUNT, BUILD_ADAPTER, HELPERS, CASES, NAMES,
    METRICS, LIMITS, SPEC, admission, audit, audit_placement, baseline, code_paths,
    dist, image_layout, native_receipt, preparation, read, readiness, readiness_summary,
    continuation_state, schedule, sha, variants)


def housekeeping_audit(path, count):
    value = read(path)
    assert value['failure'] is None and value['helperCpus'] == value['postRestoreSelfAffinity'] == sorted(HELPERS)
    assert len(value['applies']) == count and value['restored'] is not None
    originals = {(row['pid'], row['tid'], row['starttime']): row['affinity'] for row in value['originals']}
    leaders = {(row['pid'], row['starttime']): row['affinity'] for row in value['leaders']}
    assert len(originals) == len(value['originals']) and len(leaders) == len(value['leaders'])
    observed = {}
    for event in value['applies']:
        assert event['cpus'] == event['selfAffinity'] == sorted(HELPERS)
        for row in event['selectedTasks']:
            key = row['pid'], row['tid'], row['starttime']
            assert row['after'] == sorted(HELPERS)
            assert row['before'] == (sorted(HELPERS) if key in observed else originals[key])
            observed[key] = row['before']
    assert set(observed) == set(originals)
    for row in value['restored']:
        key = row['pid'], row['tid'], row['starttime']
        if key in originals:
            assert not row['inheritedNewThread'] and row['restored'] == originals[key]
        else:
            masks = [mask for (pid, _), mask in leaders.items() if pid == row['pid']]
            assert len(masks) == 1 and row['inheritedNewThread'] and row['restored'] == masks[0]
    return dict(applyCount=count, selectedOriginalTasks=len(originals), restoredTasks=len(value['restored']), sha256=sha(path))


def audit_stages(root, state, prepared_path, prepared, during):
    specs = []
    for index, focused in enumerate(prepared['focused']):
        command = ['/usr/bin/cargo', 'test', '--offline', '--locked', *focused['target'], '--target',
            'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', str(root/'test-target'),
            '--manifest-path', str(CRATE/'Cargo.toml')]
        if focused.get('features'):
            command += ['--features', ','.join(focused['features'])]
        command += [focused['selector'], '--', '--test-threads=1']
        command += ['--exact'] if focused.get('exact', False) else []
        command += ['--ignored'] if focused.get('ignored', False) else []
        specs.append((f'tests-{index:02d}-{focused["name"]}', command, focused.get('limitSeconds', 300), focused))
    specs += [('candidate-build', ['/usr/bin/python3', str(BUILD_ADAPTER), '--crate', str(CRATE), '--mode', 'generic',
        '--bin', 'rook2', '--jobs', '4', '--output', str(root/'candidate-build')], 300, None),
        ('cold', ['/usr/bin/python3', str(HERE/'pipeline.py'), '--preparation', str(prepared_path), '--output', str(root), '--cold-only'],
         min(180, 10+sum(row.get('limitSeconds', 10) for row in prepared.get('coldChecks', []))), None),
        ('collect', ['/usr/bin/python3', str(HERE/'collect.py'), '--preparation', str(prepared_path), '--output', str(root)], 1800, None)]
    if not during:
        specs.append(('audit', ['/usr/bin/python3', str(HERE/'reconcile.py'), str(root), '--during-pipeline'], 60, None))
    assert [row['stage'] for row in state['stages']] == [row[0] for row in specs]
    previous = state.get('continuationStartMonotonicNs', state['pipelineStartMonotonicNs'])
    for row, (name, command, cap, focused) in zip(state['stages'], specs):
        assert row['argv'] == command and row['cwd'] == str(ROOT) and row['exit'] == 0
        assert previous <= row['startedMonotonicNs'] < row['endedMonotonicNs'] < row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs'] == min(state['pipelineDeadlineMonotonicNs'], row['startedMonotonicNs']+cap*10**9)
        assert not Path(f'/proc/{row["pid"]}').exists()
        previous = row['endedMonotonicNs']
        for suffix in ['stdout', 'stderr']:
            assert sha(root/(name+'.'+suffix)) == row[suffix+'Sha256']
        if focused is not None:
            text = (root/(name+'.stdout')).read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
            assert passed == row['passedTests'] and sorted(passed) == focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [
                (str(focused['expectedPassed']), '0', '0')]


def audit_cold(root, prepared, image):
    value = read(root/'cold/result.json')
    assert value['schema'] == 'rook2-owner-early-order-cold-v1' and value['complete']
    assert value['image'] == str(image) and value['imageSha256'] == sha(image)
    assert len(value['checks']) == len(prepared.get('coldChecks', []))
    for index, (row, check) in enumerate(zip(value['checks'], prepared.get('coldChecks', []))):
        directory = root/'cold'/f'{index:02d}-{check["name"]}'
        assert read(directory/'attempt.json') == row and row['failure'] is None and row['joined']
        assert row['name'] == check['name'] and row['argv'] == [str(image), *check['options']]
        assert row['requestedMask'] == check['mask'] and row['exit'] == check['expectedExit']
        assert row['startedMonotonicNs'] < row['endedMonotonicNs'] < row['deadlineMonotonicNs']
        assert not Path(f'/proc/{row["nativePid"]}').exists()
        for stream, expected in [('stdout', check['expectedStdout']), ('stderr', check['expectedStderr'])]:
            path = directory/(stream+'.raw')
            assert path.read_bytes() == expected.encode() and sha(path) == row['rawSha256'][path.name]
    return value


def audit_run(root, during=False):
    root = Path(root).resolve()
    state = read(root/'pipeline.json')
    assert state['schema'] == 'rook2-owner-early-order-pipeline-v1' and state['failure'] is None
    assert (not state['complete'] and state['active'] == 'audit') if during else (state['complete'] and state['active'] is None)
    prepared_path = Path(state['preparation'])
    prepared = preparation(prepared_path)
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == sha(prepared_path)
    assert state['protectedArtifacts'] == baseline()
    deadline = state['pipelineDeadlineMonotonicNs']
    assert deadline == state['pipelineStartMonotonicNs']+1800*10**9
    continuation = continuation_state(root, state, prepared)
    assert state.get('continuationStartMonotonicNs', state['pipelineStartMonotonicNs']) <= time.monotonic_ns() < deadline
    audit_stages(root, state, prepared_path, prepared, during)
    image = root/'rook2-candidate'
    admission(root/'candidate-build', image, prepared)
    cold = audit_cold(root, prepared, image)
    base = root/'comparison'
    plan, result = read(base/'plan.json'), read(base/'result.json')
    assert plan['schema'] == 'rook2-owner-early-order-comparison-v1' and result['complete'] and result['failure'] is None
    assert plan['sourcePreparation'] == str(prepared_path) and plan['preparationSha256'] == sha(prepared_path)
    assert plan['source'] == prepared['candidateSource'] and plan['controlSource'] == prepared['controlSource']
    assert plan['pipelineStartMonotonicNs'] == state['pipelineStartMonotonicNs'] and plan['pipelineDeadlineMonotonicNs'] == deadline
    if continuation is not None:
        assert plan['continuation'] == continuation
        assert plan['continuationStartMonotonicNs'] == state['continuationStartMonotonicNs']
    else:
        assert 'continuation' not in plan and 'continuationStartMonotonicNs' not in plan
    assert plan['coordinatorCpu'] == 14 and plan['helperCpus'] == [6,4] and plan['idleOwnedSiblings'] == [5,7,15]
    assert plan['helperAffinity'] == sorted(HELPERS) and plan['limits'] == LIMITS
    assert plan['nativePreExecAffinities'] == {'1':[6,14], '2':[6,14], '3':[4,6,14]}
    assert plan['protectedArtifacts'] == baseline() and plan['candidateBuild'] == str(root/'candidate-build')
    hashes = plan['inputSha256']
    assert all(str(path) in hashes for path in code_paths())
    for path, digest in hashes.items():
        assert sha(path) == digest, path
    modes, steps = variants(image), schedule()
    assert plan['variants'] == modes and list(modes) == NAMES and plan['schedule'] == steps
    assert plan['images'] == {name: image_layout(Path(value['path'])) for name, value in modes.items()}
    assert len(result['runs']) == 60 and len(result['idle']) == 5
    started, ended = result['streamStartMonotonicNs'], result['streamEndMonotonicNs']
    assert started == plan['streamStartMonotonicNs'] and 0 < ended-started < 1800*10**9 and ended < deadline
    collect_stage = next(row for row in state['stages'] if row['stage'] == 'collect')
    assert collect_stage['startedMonotonicNs'] <= started < ended <= collect_stage['endedMonotonicNs']
    previous_end, pids, bindings, posts = started, set(), [], 0
    for index, (step, row) in enumerate(zip(steps, result['runs'])):
        value = modes[step['variant']]
        directory = base/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
        native, count = audit.lifetime(directory, row, step, Path(value['path']), value['budget'], value['options'], hashes)
        assert row['orderedPosts'] == count and row['placement'] == audit_placement(directory, native, hashes)
        assert row['replayRunnerExit'] == 0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert previous_end <= row['controllerStartMonotonicNs'] <= native['start_monotonic_ns']
        assert native['reaped_monotonic_ns'] <= row['controllerEndMonotonicNs'] <= ended and native['wall_ns'] <= 180*10**9
        readiness(directory, row['colors'], value['budget'], True)
        bindings.append(dict(kind='replay', **step, engine=native['engine'], engineSha256=native['engine_sha256_before'],
            argv=native['argv'], threadBudget=native['expected_threads'], nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'], nativeReceiptSha256=sha(directory/'native.json')))
        assert native['native_pid'] not in pids
        pids.add(native['native_pid'])
        posts += count
        previous_end = row['controllerEndMonotonicNs']
    for name, row in zip(NAMES, result['idle']):
        value, directory = modes[name], base/('idle-'+name)
        assert row['variant'] == name and read(directory/'probe.json') == row
        native = native_receipt(directory/'native.json', Path(value['path']), value['budget'], value['options'], hashes)
        assert read(directory/'launch.json') == dict(argv=[native['python_executable'], str(ACCOUNT), '--engine', value['path'],
            '--record', str(directory/'native.json'), '--known-single-process', '--thread-budget', str(value['budget']), *value['options']],
            variant=name, kind='startup-idle-shutdown')
        assert row['nativePid'] == native['native_pid'] and row['supervisorPid'] == native['supervisor_pid']
        assert row['wholeCpuSeconds'] == native['total_cpu_s'] and row['wholeWallNs'] == native['wall_ns'] and row['rssKiB'] == native['maxrss_linux_kib']
        assert row['placement'] == audit_placement(directory, native, hashes)
        assert row['idleCpuTicks'] == row['shutdownStartCpuTicks']-row['startupCpuTicks'] >= 0
        assert row['tickHz'] == read(next(base.glob('*-r0'))/'tap-config.json')['tickHz']
        assert row['idleCpuSeconds'] == row['idleCpuTicks']/row['tickHz']
        assert row['idleNs'] == row['idleEndMonotonicNs']-row['idleStartMonotonicNs'] >= 250_000_000
        assert previous_end <= native['start_monotonic_ns'] < row['idleStartMonotonicNs'] < row['idleEndMonotonicNs'] < native['reaped_monotonic_ns'] <= ended
        assert row['startupReplyNs'] > 0 and row['shutdownSupervisorNs'] > 0
        assert (directory/'stdin.raw').read_bytes() == b'cm_parm\nquit\n' and (directory/'stdout.raw').read_bytes() == b'cm_parm\n'
        assert (directory/'stderr').read_bytes() == b''
        for file, digest in row['sha256'].items():
            assert sha(directory/file) == digest
        readiness(directory, row['colors'], value['budget'], True, idle=True)
        bindings.append(dict(kind='idle', variant=name, engine=native['engine'], engineSha256=native['engine_sha256_before'],
            argv=native['argv'], threadBudget=native['expected_threads'], nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'], nativeReceiptSha256=sha(directory/'native.json')))
        assert native['native_pid'] not in pids
        pids.add(native['native_pid'])
        previous_end = native['reaped_monotonic_ns']
    assert len(pids) == len(bindings) == result['terminalNativeReceipts'] == 65 and result['rowBindings'] == bindings
    oracle = {row['id']: row for row in read(SPEC/'replay-oracle.json')['cases']}
    assert posts == sum(len(oracle[step['case']]['posts']) for step in steps) == 700
    assert sum(row['warmup'] for row in result['runs']) == 15
    summaries = [dict(case=case, variant=name, **{key: dist([row[key] for row in result['runs']
        if row['case'] == case and row['variant'] == name and not row['warmup']]) for key in METRICS})
        for case in CASES for name in NAMES]
    assert summaries == result['summaries']
    by = {(row['case'], row['variant']): row for row in summaries}
    pairs = [('on3','off3'), ('on3','preserved3'), ('off3','preserved3'), ('inline1','preserved1'), ('on3','inline1'), ('preserved3','preserved1')]
    comparisons = [dict(case=case, **{a+'Vs'+b: {key: by[case,a][key]['median']/by[case,b][key]['median'] for key in METRICS}
        for a,b in pairs}) for case in CASES]
    sums = {name: {key: sum(by[case,name][key]['median'] for case in CASES) for key in METRICS} for name in NAMES}
    ratios = {a+'Vs'+b: {key: sums[a][key]/sums[b][key] for key in METRICS} for a,b in pairs}
    ready = [dict(case=case, variant=name, **readiness_summary([row for row in result['runs']
        if row['case'] == case and row['variant'] == name and not row['warmup']]))
        for case in CASES for name in ['preserved3', 'off3', 'on3']]
    cpus = {'cpu4', 'cpu5', 'cpu6', 'cpu7', 'cpu14', 'cpu15'}
    def ticks(path):
        return {parts[0]: [int(item) for item in parts[1:]] for line in path.read_text().splitlines()
                if (parts := line.split()) and parts[0] in cpus}
    before, after = ticks(base/'proc-stat-before'), ticks(base/'proc-stat-after')
    assert set(before) == set(after) == cpus
    deltas = {cpu: [y-x for x,y in zip(before[cpu], after[cpu])] for cpu in sorted(cpus)}
    assert all(len(before[cpu]) == len(after[cpu]) and all(n >= 0 for n in deltas[cpu]) for cpu in cpus)
    housekeeping = housekeeping_audit(base/'housekeeping.json', 65)
    if not during:
        house = read(root/'housekeeping-pipeline.json')
        assert house['failure'] is None and house['restored'] is not None
        assert house['helperCpus'] == house['postRestoreSelfAffinity'] == sorted(HELPERS)
        assert len(house['applies']) == len(prepared['focused'])+4
        assert all(event['cpus'] == event['selfAffinity'] == sorted(HELPERS) for event in house['applies'])
        assert state['endedMonotonicNs'] < deadline
    assert ended <= time.monotonic_ns() < deadline
    return dict(schema='rook2-owner-early-order-audit-v1', complete=True, raw=str(root), duringPipeline=during,
        focusedPassed=sum(row['expectedPassed'] for row in prepared['focused']), coldChecks=len(cold['checks']),
        replayLives=60, measuredLives=45, warmups=15, idleProbes=5, terminalNativeReceipts=65,
        rowBindings=bindings, orderedPosts=posts, variants=modes, images=plan['images'], summaries=summaries,
        comparisons=comparisons, summedMedians=sums, ratios=ratios, readiness=ready, idle=result['idle'],
        guestCpuTickDeltas=deltas,
        work=[dict(case=case, orderedPosts=len(oracle[case]['posts']), selectedMove=oracle[case]['move'], finalPost=oracle[case]['posts'][-1]) for case in CASES],
        candidateSource=prepared['candidateSource'], controlSource=prepared['controlSource'], protectedArtifacts=baseline(),
        housekeeping=housekeeping, stageExits={row['stage']: row['exit'] for row in state['stages']},
        pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=deadline,
        continuation=continuation,
        terminalAuditMonotonicNs=time.monotonic_ns(),
        rawSha256={str(path): sha(path) for path in [base/'plan.json', base/'result.json', base/'housekeeping.json', base/'proc-stat-before', base/'proc-stat-after', root/'cold/result.json']},
        scope='Three-case generic trial; single warmup and three rotated observations/configuration. '
              'Per-case ranges and serial drift are descriptive. No timed-life activation census: frequency/useful overlap unknown; '
              'residual joins cannot prove saved work. Source/layout differences, host interference and tick resolution remain; '
              'no PGO, broad qualification, adoption or significance claim.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--during-pipeline', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.raw.resolve()
    output = args.output or root/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
    assert not output.exists()
    try:
        value = audit_run(root, args.during_pipeline)
        with output.open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write('\n')
    except BaseException as error:
        with (root/'audit-failure.json').open('x') as stream:
            json.dump(dict(complete=False, failure=repr(error)), stream)
            stream.write('\n')
        raise
    print(json.dumps({key: value[key] for key in ['complete', 'replayLives', 'orderedPosts', 'summedMedians']}, indent=2))


if __name__ == '__main__':
    main()
