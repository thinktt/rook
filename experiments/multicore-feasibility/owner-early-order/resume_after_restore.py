#!/usr/bin/env python3
"""Resume only cold/collection/audit after the pinned control-file restoration.

This recovery is bound by its own marker/closure, not by the older preparation.
Completed tests/build and their raw logs are never rerun or replaced.
"""
import argparse
import ast
import copy
import os
from pathlib import Path
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, CONTINUATION_RAW, CONTROL_IMAGE, CONTROL_SHA, CONTROL_BUILD,
    HELPERS, admission, baseline, continuation_state, housekeeping, module,
    preparation, read, sha, write)

REPAIR_SHA = '6ad8eed37c25c460d1c2dba3a37ccc583959478dd2b784075b541bdf1261f2cd'
frozen = module('owner_early_order_frozen_pipeline_recovery', HERE/'pipeline.py')
auditor = module('owner_early_order_frozen_audit_recovery', HERE/'reconcile.py')


def check_pins(record):
    for name, digest in record['preservedSha256'].items():
        assert sha(name) == digest, name


def restoration(value, expected_applies):
    """Independently check one real placement/restoration window's ledger."""
    assert value['failure'] is None and value['restored'] is not None
    assert value['helperCpus'] == value['postRestoreSelfAffinity'] == sorted(HELPERS)
    assert len(value['applies']) == expected_applies
    originals, leaders = {}, {}
    for event in value['applies']:
        assert event['cpus'] == event['selfAffinity'] == sorted(HELPERS)
        for row in event['selectedTasks']:
            key = row['pid'], row['tid'], row['starttime']
            assert row['before'] and row['after'] == sorted(HELPERS)
            if key in originals:
                assert row['before'] == sorted(HELPERS)
            else:
                originals[key] = row['before']
            if row['pid'] == row['tid']:
                leaders.setdefault(row['pid'], row['before'])
    for row in value['restored']:
        key = row['pid'], row['tid'], row['starttime']
        if key in originals:
            assert not row['inheritedNewThread'] and row['restored'] == originals[key]
        else:
            assert row['inheritedNewThread'] and row['restored'] == leaders[row['pid']]
    return dict(applies=expected_applies, restoredRows=len(value['restored']), independentlyChecked=True,
        limit='Saved point identities/restoration rows; exited tasks may be absent. No continuous host-exclusivity claim.')


def completed_prefix(root, state, prepared_path, prepared):
    # Reuse the frozen auditor, selecting only its already completed prefix.
    tree = ast.parse((HERE/'reconcile.py').read_text())
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'audit_stages')
    node = copy.deepcopy(node)
    guard = next(i for i,n in enumerate(node.body) if isinstance(n, ast.Assert)
                 and 'state[\'stages\']' in ast.unparse(n))
    node.body[guard:guard] = ast.parse("specs = specs[:len(prepared['focused'])+1]").body
    ns = dict(vars(auditor))
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                 str(HERE/'reconcile.py'), 'exec'), ns)
    ns['audit_stages'](root, state, prepared_path, prepared, True)


def preflight(root, repair_path, prepared_path):
    assert root == CONTINUATION_RAW and repair_path == root/'repair-02/repair.json'
    assert sha(repair_path) == REPAIR_SHA
    record = read(repair_path)
    assert record['schema'] == 'rook2-owner-early-order-control-restore-v1'
    assert record['reason'] == 'Archived control build output was absent during admission'
    assert record['testsPreviouslyPassed'] == 50 and record['replayLivesPreviouslyExecuted'] == 0
    check_pins(record)
    archive = repair_path.parent
    failed = read(archive/'failed-pipeline.json')
    assert read(root/'pipeline.json') == failed
    assert read(root/'housekeeping-pipeline.json') == read(archive/'failed-housekeeping-pipeline.json')
    assert failed['schema'] == 'rook2-owner-early-order-pipeline-v1' and not failed['complete']
    assert failed['active'] == 'candidate-build' and failed['failure'] == record['previousFailure'] == "FileNotFoundError(2, 'No such file or directory')"
    assert 'activeCommand' not in failed
    prepared = preparation(prepared_path)
    assert failed['sourcePreparation'] == prepared and failed['preparation'] == str(prepared_path)
    assert failed['preparationSha256'] == sha(prepared_path) and failed['protectedArtifacts'] == baseline()
    continuation_state(root, failed, prepared)
    assert failed['pipelineStartMonotonicNs'] == record['pipelineStartMonotonicNs']
    assert failed['pipelineDeadlineMonotonicNs'] == record['pipelineDeadlineMonotonicNs'] == record['pipelineStartMonotonicNs']+1800*10**9
    expected = [f'tests-{i:02d}-{row["name"]}' for i,row in enumerate(prepared['focused'])]+['candidate-build']
    assert len(expected) == len(failed['stages']) == 9
    assert [row['stage'] for row in failed['stages']] == expected
    assert record['previousStages'] == [dict(stage=row['stage'], exit=row['exit']) for row in failed['stages']]
    assert all(row['exit'] == 0 for row in failed['stages'])
    assert sum(len(row['passedTests']) for row in failed['stages'][:-1]) == 50
    completed_prefix(root, failed, prepared_path, prepared)
    required = {str(archive/name) for name in ['failed-pipeline.json', 'failed-housekeeping-pipeline.json']}
    required.update(str(root/(name+'.'+suffix)) for name in expected for suffix in ['stdout', 'stderr'])
    assert set(record['preservedSha256']) == required
    assert not any((root/name).exists() for name in ['cold', 'comparison', 'cold.stdout', 'cold.stderr',
        'collect.stdout', 'collect.stderr', 'audit.stdout', 'audit.stderr', 'audit-before-restore.json', 'reconciled.json'])
    control = Path(record['controlSource'])
    restored = Path(record['restoredPath'])
    assert control == CONTROL_IMAGE and sha(control) == record['controlSha256'] == CONTROL_SHA
    assert sha(restored) == record['restoredSha256'] == CONTROL_SHA
    assert restored.stat().st_size == control.stat().st_size == record['restoredBytes']
    assert stat.S_IMODE(restored.stat().st_mode) == record['restoredMode']
    manifest = Path(record['archivedManifest'])
    receipt_path = Path(record['controlReceipt'])
    assert sha(manifest) == record['archivedManifestSha256']
    assert receipt_path == CONTROL_BUILD/'receipt.json' and sha(receipt_path) == record['controlReceiptSha256']
    entry = read(manifest)[str(restored.relative_to('/home/legolas/rook2-experiments/workspaces'))]
    assert entry == dict(kind='file', mode=record['restoredMode'], sha256=CONTROL_SHA, size=record['restoredBytes'])
    assert read(receipt_path)['binary_output'] == dict(path=str(restored), sha256=CONTROL_SHA)
    admission(root/'candidate-build', root/'rook2-candidate', prepared)
    built = read(root/'candidate-build.stdout')
    receipt = read(root/'candidate-build/receipt.json')
    assert built['receipt'] == str(root/'candidate-build/receipt.json') and built['engine_runs'] == 0
    assert built['outcome'] == receipt['outcome'] and built['binary_output'] == receipt['binary_output']
    phase = read(archive/'failed-housekeeping-pipeline.json')
    restoration(phase, 9)
    now = time.monotonic_ns()
    assert failed['endedMonotonicNs'] <= now < failed['pipelineDeadlineMonotonicNs'], 'original clock mismatch/deadline'
    return record, failed, prepared, phase


def main():
    def interrupted(signum, _frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(signum, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--repair', type=Path, required=True)
    parser.add_argument('--preparation', type=Path, required=True)
    args = parser.parse_args()
    root, repair_path, prepared_path = args.root.resolve(), args.repair.resolve(), args.preparation.resolve()
    record, state, prepared, phase1 = preflight(root, repair_path, prepared_path)
    assert set(os.sched_getaffinity(0)) == HELPERS
    reference = dict(path=str(repair_path), sha256=REPAIR_SHA, wrapper=str(Path(__file__).resolve()),
        wrapperSha256=sha(Path(__file__)), failedStateSha256=sha(repair_path.parent/'failed-pipeline.json'),
        previousFailure=state['failure'], recoveryStartedMonotonicNs=time.monotonic_ns(),
        binding='Separate infrastructure recovery; frozen preparation does not bind this wrapper or repair02.')
    marker = root/'infrastructure-resume-start.json'
    with marker.open('x') as stream:
        import json
        json.dump(reference, stream, indent=2)
        stream.write('\n')
    state = copy.deepcopy(state)
    state.update(complete=False, failure=None, active=None, infrastructureRecovery=reference)
    write(root/'pipeline.json', state)
    placement = housekeeping.Placement()
    house = dict(applies=[], restored=None, failure=None, helperCpus=sorted(HELPERS))

    def check_inputs():
        assert sha(Path(__file__)) == reference['wrapperSha256'] and sha(repair_path) == REPAIR_SHA
        check_pins(record)
        assert sha(record['restoredPath']) == record['restoredSha256'] == CONTROL_SHA
        assert sha(record['archivedManifest']) == record['archivedManifestSha256']
        assert sha(record['controlReceipt']) == record['controlReceiptSha256']
        assert preparation(prepared_path) == prepared and sha(prepared_path) == state['preparationSha256']
        assert baseline() == state['protectedArtifacts']
        continuation_state(root, state, prepared)
        assert reference['recoveryStartedMonotonicNs'] <= time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']

    # Use the frozen stage/env/cleanup implementation with this recovery's state.
    tree = ast.parse((HERE/'pipeline.py').read_text())
    original_main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    stage_node = next(n for n in original_main.body if isinstance(n, ast.FunctionDef) and n.name == 'stage')
    ns = dict(vars(frozen))
    ns.update(root=root, state=state, prepared=prepared, placement=placement, house=house, check_inputs=check_inputs)
    exec(compile(ast.Module(body=[stage_node], type_ignores=[]), str(HERE/'pipeline.py'), 'exec'), ns)
    stage = ns['stage']
    try:
        stage('cold', ['/usr/bin/python3', HERE/'pipeline.py', '--preparation', prepared_path, '--output', root, '--cold-only'],
            min(180, 10+sum(row.get('limitSeconds', 10) for row in prepared.get('coldChecks', []))))
        stage('collect', ['/usr/bin/python3', HERE/'collect.py', '--preparation', prepared_path, '--output', root], 1800)
        stage('audit', ['/usr/bin/python3', HERE/'reconcile.py', root, '--during-pipeline'], 60)
        assert read(root/'audit-before-restore.json')['complete']
        state.update(complete=True, active=None)
    except BaseException as error:
        state['failure'] = repr(error)
        raise
    finally:
        try:
            house['restored'] = placement.restore()
            house['postRestoreSelfAffinity'] = sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure'] = repr(error)
            state.update(complete=False, failure=repr(error))
            raise
        finally:
            phase2_path = root/'housekeeping-pipeline-recovery.json'
            write(phase2_path, house)
            state['endedMonotonicNs'] = time.monotonic_ns()
            if state['endedMonotonicNs'] >= state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False, failure='inherited1800s deadline')
            write(root/'pipeline.json', state)
            # Concatenate real event lists; retain each distinct restoration.
            phases = [dict(name='tests-and-build', path=str(repair_path.parent/'failed-housekeeping-pipeline.json'),
                sha256=sha(repair_path.parent/'failed-housekeeping-pipeline.json'), applies=9),
                dict(name='cold-collection-audit', path=str(phase2_path), sha256=sha(phase2_path), applies=len(house['applies']))]
            if house['failure'] is None:
                phases[0]['restorationCheck'] = restoration(phase1, 9)
                phases[1]['restorationCheck'] = restoration(house, len(house['applies']))
            merged = dict(applies=phase1['applies']+house['applies'], restored=phase1['restored']+(house['restored'] or []),
                helperCpus=sorted(HELPERS), postRestoreSelfAffinity=house.get('postRestoreSelfAffinity'),
                failure=house['failure'], phases=phases,
                restorationSemantics='Two actual placement windows and two independent restorations; event/restore rows concatenated for the frozen terminal auditor.')
            write(root/'housekeeping-pipeline.json', merged)
    assert state['complete'] and state['failure'] is None and len(house['applies']) == 3
    check_inputs()
    terminal = auditor.audit_run(root)
    check_inputs()
    write(root/'reconciled.json', terminal)
    closure = dict(schema='rook2-owner-early-order-infrastructure-recovery-closure-v1', complete=True,
        reference=reference, repairRecord=record, originalFailure=record['previousFailure'],
        pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs'],
        testsReexecuted=0, buildsReexecuted=0, housekeepingPhases=phases,
        preparation=dict(path=str(prepared_path), sha256=sha(prepared_path), claim='Unchanged older frozen preparation'),
        finalAudit=dict(path=str(root/'reconciled.json'), sha256=sha(root/'reconciled.json')),
        extraPins={str(path): sha(path) for path in [Path(__file__).resolve(), repair_path, marker, root/'pipeline.json',
            root/'housekeeping-pipeline.json', root/'housekeeping-pipeline-recovery.json', root/'audit-before-restore.json',
            Path(record['restoredPath']), Path(record['archivedManifest']), Path(record['controlReceipt'])]})
    write(root/'infrastructure-recovery-closure.json', closure)
    print('complete recovery: retained50 tests/build; cold + fixed60 replay/5idle + audit only', flush=True)


if __name__ == '__main__':
    main()
