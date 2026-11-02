#!/usr/bin/env python3
"""Reparse saved strict replay and bounded observer reports; never rerun work."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CRATE, HELPERS, SPEC, BUILD_ADAPTER, OPTIONS, MODES,
    REPORT, MODE_ENV, REPORT_ENV, EXPECTED_N, EXPECTED_R, POSTS, LIFE_SECONDS,
    admit_build, audit, audit_placement, baseline, image_layout, preparation, read, sha, step)

FAMILIES = ['coherent_map', 'child', 'null_child', 'tt_probe', 'tt_store',
            'ordinary_score', 'ordinary_permutation', 'q_score', 'q_permutation']
ORDER_FAMILIES = FAMILIES[5:]
LIMITATION = ('Fixed-stride sampled wall brackets include clock cost, delivery/readiness and cache/layout '
    'effects; periodic aliasing and one observation per mode prevent confidence intervals. '
    'Sample-weighted totals are descriptive proxies, never an exclusive whole-search wall partition '
    'or c242 attribution. Raw cold bracket overhead is reported and never subtracted.')


def integer(value, maximum=2**64-1):
    assert type(value) is int and 0 <= value <= maximum, value
    return value


def timing(value):
    assert set(value) == {'samples', 'total_ns', 'min_ns', 'max_ns', 'histogram'}
    for key in ['samples', 'total_ns', 'min_ns', 'max_ns']:
        integer(value[key])
    hist = value['histogram']
    assert len(hist) == 64 and all(type(n) is int and 0 <= n <= 2**64-1 for n in hist)
    count = value['samples']
    assert sum(hist) == count
    if not count:
        assert value['total_ns'] == value['min_ns'] == value['max_ns'] == 0
    else:
        low, high = value['min_ns'], value['max_ns']
        assert low <= high and low*count <= value['total_ns'] <= high*count
        bucket = lambda ns: max(0, ns.bit_length()-1)
        occupied = [index for index, n in enumerate(hist) if n]
        assert bucket(low) == occupied[0] and bucket(high) == occupied[-1]
        lower = sum(n*(0 if index == 0 else 1 << index) for index, n in enumerate(hist))
        upper = sum(n*((1 << (index+1))-1) for index, n in enumerate(hist))
        assert lower <= value['total_ns'] <= upper
    return dict(value, meanNs=value['total_ns']/count if count else None)


def report_audit(report, mode, search_ns):
    assert set(report) == {'schema', 'mode', 'initialized', 'closed', 'owner_tid', 'stride',
                           'errors', 'valid', 'bracket', 'families', 'outcome'}
    assert report['schema'] == 'rook2-owner-phases-v1' and report['mode'] == mode
    assert report['initialized'] is report['closed'] is report['valid'] is True
    assert integer(report['owner_tid'], 2**31-1) > 0 and integer(report['errors']) == 0
    assert report['stride'] == 256
    bracket = timing(report['bracket'])
    assert bracket['samples'] == 256
    assert [family['name'] for family in report['families']] == FAMILIES
    families = []
    for family in report['families']:
        assert set(family) == {'name', 'calls', 'selected', 'rejected', 'time', 'inventory_calls',
                              'inventory_total', 'inventory_max', 'inventory_histogram'}
        for key in ['calls', 'selected', 'rejected', 'inventory_calls', 'inventory_total', 'inventory_max']:
            integer(family[key])
        calls, selected, rejected = family['calls'], family['selected'], family['rejected']
        measured = timing(family['time'])
        hist = family['inventory_histogram']
        assert len(hist) == 11 and all(type(n) is int and 0 <= n <= 2**64-1 for n in hist)
        assert sum(hist) == family['inventory_calls'] <= calls
        if mode != 'off' and family['name'] in ORDER_FAMILIES:
            assert family['inventory_calls'] == calls
        assert family['inventory_max'] <= 512
        lower = sum(n*(0 if index == 0 else 1 << (index-1)) for index, n in enumerate(hist))
        upper = sum(n*(0 if index == 0 else min(512, (1 << index)-1)) for index, n in enumerate(hist))
        assert lower <= family['inventory_total'] <= upper
        if family['inventory_calls']:
            assert family['name'] in ORDER_FAMILIES
            maximum = family['inventory_max']
            bucket = 0 if maximum == 0 else maximum.bit_length()
            assert max(index for index, n in enumerate(hist) if n) == bucket
            assert family['inventory_total'] <= family['inventory_calls']*maximum
        else:
            assert family['inventory_total'] == family['inventory_max'] == 0
        if mode == 'off':
            assert calls == selected == rejected == measured['samples'] == family['inventory_calls'] == 0
        elif mode == 'counters':
            assert selected == rejected == measured['samples'] == 0
        else:
            assert selected == calls//256 == measured['samples']+rejected
            assert rejected == 0, 'sample capacity/scope rejection invalidates this observation'
            assert measured['max_ns'] <= search_ns
        families.append(dict(name=family['name'], calls=calls, selected=selected, rejected=rejected,
            timing=measured, inventoryCalls=family['inventory_calls'], inventoryTotal=family['inventory_total'],
            inventoryMax=family['inventory_max'], inventoryBins=hist,
            meanInventorySize=(family['inventory_total']/family['inventory_calls'])
                if family['inventory_calls'] else None,
            sampleWeightedTotalNsProxy=(measured['total_ns']*calls/measured['samples'])
                if measured['samples'] else None,
            proxyFormula='sampled total ns * calls / recorded samples; unobserved costs are unknown'))
    outcome = report['outcome']
    assert set(outcome) == {'N', 'R', 'completedIterationsMask', 'lastIterationDepth', 'stopPoint',
        'stopDepth', 'stopRootIndex', 'stopReason', 'stopElapsedCs', 'selected', 'publications'}
    assert integer(outcome['N']) == EXPECTED_N and integer(outcome['R']) == EXPECTED_R
    assert integer(outcome['completedIterationsMask']) == 510 and integer(outcome['publications']) == POSTS
    for key in ['lastIterationDepth', 'stopDepth']:
        assert 1 <= integer(outcome[key]) <= 62
    for key in ['stopElapsedCs']:
        integer(outcome[key])
    if outcome['stopRootIndex'] is not None:
        integer(outcome['stopRootIndex'])
    assert outcome['stopPoint'] in ['root', 'iteration', 'poll']
    assert isinstance(outcome['stopReason'], str) and outcome['stopReason']
    selected = outcome['selected']
    assert set(selected) == {'depth', 'rootIndex', 'score', 'searchUnits', 'elapsedCs', 'move'}
    assert integer(selected['depth']) == 8 and integer(selected['searchUnits']) == 2974350
    integer(selected['rootIndex'])
    integer(selected['elapsedCs'])
    assert type(selected['score']) is int
    if selected['move'] is not None:
        integer(selected['move'], 65535)
    return dict(complete=True, mode=mode, ownerTid=report['owner_tid'], bracket=bracket,
        families=families, outcome=outcome,
        inventoryBinBounds=[[0,0]]+[[1 << (index-1), min(512, (1 << index)-1)] for index in range(1,11)],
        uncertainty=LIMITATION)


def audit_run(root, during=False):
    root = Path(root).resolve()
    state = read(root/'pipeline.json')
    prepared_path = Path(state['preparation'])
    prepared = preparation(prepared_path)
    assert state['schema'] == 'rook2-owner-phases-pipeline-v1' and state['sourcePreparation'] == prepared
    assert state['preparationSha256'] == sha(prepared_path) and state['protectedArtifacts'] == baseline()
    started, deadline = state['pipelineStartMonotonicNs'], state['pipelineDeadlineMonotonicNs']
    assert deadline == started+900*10**9 and state['failure'] is None
    names = ['unit-tests', 'candidate-build', 'observe']+([] if during else ['audit'])
    assert [row['stage'] for row in state['stages']] == names
    assert (state['active'] == 'audit' and not state['complete']) if during else (state['complete'] and state['active'] is None)
    expected = [
        ['/usr/bin/cargo', 'test', '--offline', '--locked', '--lib', '--target', 'x86_64-unknown-linux-gnu',
         '--jobs', '4', '--target-dir', str(root/'test-target'), '--manifest-path', str(CRATE/'Cargo.toml'),
         prepared['focused']['selector'], '--', '--test-threads=1'],
        ['/usr/bin/python3', str(BUILD_ADAPTER), '--crate', str(CRATE), '--mode', 'generic', '--bin', 'rook2',
         '--jobs', '4', '--output', str(root/'candidate-build')],
        ['/usr/bin/python3', str(HERE/'pipeline.py'), '--preparation', str(prepared_path), '--output', str(root), '--observe-only'],
        ['/usr/bin/python3', str(HERE/'reconcile.py'), str(root), '--during-pipeline']]
    previous = started
    for row, argv, cap in zip(state['stages'], expected, [300,300,560,60]):
        assert row['argv'] == argv and row['cwd'] == str(ROOT) and row['exit'] == 0
        assert previous <= row['startedMonotonicNs'] < row['endedMonotonicNs'] < row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs'] == min(deadline, row['startedMonotonicNs']+cap*10**9)
        previous = row['endedMonotonicNs']
        assert not Path(f'/proc/{row["pid"]}').exists()
        for suffix in ['stdout', 'stderr']:
            assert sha(root/(row['stage']+'.'+suffix)) == row[suffix+'Sha256']
    text = (root/'unit-tests.stdout').read_text()
    passed = re.findall(r'^test (\S+) \.\.\. ok$', text, re.M)
    assert sorted(passed) == sorted(prepared['focused']['expectedTests'])
    assert state['stages'][0]['passedTests'] == passed
    assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;', text, re.M) == [
        (str(prepared['focused']['expectedPassed']), '0', '0')]
    image = root/'rook2-candidate'
    admit_build(root/'candidate-build', image, CRATE, prepared['candidateSource'])
    plan = read(root/'observation-plan.json')
    assert plan['schema'] == 'rook2-owner-phases-observation-v1'
    assert plan['case'] == 'profile-35' and plan['modes'] == MODES and plan['options'] == OPTIONS and plan['budget'] == 3
    assert plan['source'] == prepared['candidateSource'] and plan['engine'] == image_layout(image)
    assert plan['pipelineStartMonotonicNs'] == started and plan['pipelineDeadlineMonotonicNs'] == deadline
    assert plan['sourcePreparation'] == str(prepared_path) and plan['preparationSha256'] == sha(prepared_path)
    assert plan['protectedArtifacts'] == baseline()
    for path, digest in plan['inputSha256'].items():
        assert sha(path) == digest, path
    progress = read(root/'observation-progress.json')
    assert progress['complete'] and progress['failure'] is None
    assert [row['mode'] for row in progress['runs']] == MODES
    rows, summaries, identities = [], [], []
    previous_end = state['stages'][2]['startedMonotonicNs']
    for mode, saved in zip(MODES, progress['runs']):
        directory = root/mode
        row = read(directory/'result.json')
        assert saved['resultSha256'] == sha(directory/'result.json')
        native, count = audit.lifetime(directory, row, step(mode), image, 3, OPTIONS, plan['inputSha256'])
        assert count == row['orderedPosts'] == POSTS and native['wall_ns'] <= LIFE_SECONDS*10**9
        assert row['placement'] == audit_placement(directory, native, plan['inputSha256'])
        assert row['replayRunnerExit'] == 0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert previous_end <= row['controllerStartMonotonicNs'] < row['controllerEndMonotonicNs'] <= state['stages'][2]['endedMonotonicNs']
        previous_end = row['controllerEndMonotonicNs']
        assert read(directory/'observer-env.json') == dict(schema='rook2-owner-phases-environment-v1', mode=mode,
            variables={MODE_ENV: mode, REPORT_ENV: str(directory/REPORT), 'ROOK2_COLORS_REPORT': str(directory/'colors.json')})
        report = read(directory/REPORT)
        assert row['ownerPhaseReport'] == dict(path=str(directory/REPORT), sha256=sha(directory/REPORT))
        summary = report_audit(report, mode, row['searchWallNs'])
        assert row['ownerPhases'] == summary and summary['ownerTid'] == native['native_pid']
        assert row['colors']['path'] == str(directory/'colors.json') and row['colors']['sha256'] == sha(directory/'colors.json')
        assert row['colors']['report'] == read(directory/'colors.json')
        identities.append(dict(mode=mode, nativePid=native['native_pid'], supervisorPid=native['supervisor_pid'],
            replayRunnerPid=row['replayRunnerPid'], taskAffinities=native['native_post_exec']['task_affinities']))
        rows.append(row)
        summaries.append(summary)
    assert len({row['nativePid'] for row in identities}) == 3
    assert summaries[0]['outcome'] == summaries[1]['outcome'] == summaries[2]['outcome']
    for left, right in zip(summaries[1]['families'], summaries[2]['families']):
        for key in ['name', 'calls', 'inventoryCalls', 'inventoryTotal', 'inventoryMax', 'inventoryBins']:
            assert left[key] == right[key], (key, left['name'])
    if not during:
        house = read(root/'housekeeping.json')
        assert house['failure'] is None and house['helperCpus'] == house['postRestoreSelfAffinity'] == sorted(HELPERS)
        assert len(house['applies']) == 4 and house['restored'] is not None
        assert all(event['cpus'] == event['selfAffinity'] == sorted(HELPERS) for event in house['applies'])
        assert state['endedMonotonicNs'] < deadline
    wall = {mode: row['searchWallNs'] for mode, row in zip(MODES, rows)}
    comparisons = {mode: dict(searchWallNs=wall[mode], differenceFromOffNs=wall[mode]-wall['off'],
        relativeToOff=wall[mode]/wall['off']) for mode in MODES}
    mutable = {'pipeline.json', 'audit.stdout', 'audit.stderr', 'housekeeping.json'} if during else set()
    pins = {str(path): sha(path) for path in root.rglob('*') if path.is_file()
            and path.name not in mutable and 'test-target' not in path.parts and 'candidate-build' not in path.parts}
    assert time.monotonic_ns() < deadline
    oracle = next(case for case in read(SPEC/'replay-oracle.json')['cases'] if case['id'] == 'profile-35')
    return dict(schema='rook2-owner-phases-audit-v1', complete=True, raw=str(root), duringPipeline=during,
        focusedPassed=prepared['focused']['expectedPassed'], replayLives=3, orderedPosts=39,
        perLifePosts=POSTS, move=oracle['move'], N=EXPECTED_N, R=EXPECTED_R,
        identities=identities, terminalNativeReceipts=3, source=prepared['candidateSource'], image=plan['engine'],
        modes=MODES, reports=summaries, descriptiveSameImageComparisons=comparisons,
        wholeLifeMetrics={mode: {key: row[key] for key in ['wholeCpuSeconds', 'wholeWallNs', 'rssKiB', 'searchWallNs']}
                          for mode, row in zip(MODES, rows)},
        protectedArtifacts=state['protectedArtifacts'], stageExits={item['stage']: item['exit'] for item in state['stages']},
        pipelineStartMonotonicNs=started, pipelineDeadlineMonotonicNs=deadline,
        terminalAuditMonotonicNs=time.monotonic_ns(), rawSha256=pins,
        uncertainty=LIMITATION,
        scope='Exactly three ordered source-derivative original35 lives, same generic image; no retry, PGO, significance, c242 percentages or qualification claim.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--during-pipeline', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    output = root/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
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
    print(json.dumps({name: value[name] for name in ['complete', 'replayLives', 'modes', 'N', 'R']}, indent=2))


if __name__ == '__main__':
    main()
