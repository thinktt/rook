#!/usr/bin/env python3
"""Five fresh idle probes only; preserve the incomplete original collector."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode = True
import common

REPAIR_SHA = 'bb8ab8b7602d590ac72c2dcbe9a08fe13de8d5cd7a6a62a0f359dead9c61c6dd'


def pins(record):
    for name, digest in record['preservedSha256'].items():
        assert common.sha(name) == digest, name


def verify_original(root, repair_path, prepared_path):
    assert root == common.CONTINUATION_RAW and repair_path == root/'repair-03/repair.json'
    assert common.sha(repair_path) == REPAIR_SHA
    record = common.read(repair_path)
    assert record['schema'] == 'rook2-owner-early-order-idle-import-repair-v1'
    assert record['completedReplayLives'] == 60 and record['completedIdleLives'] == 0
    assert record['failedIdleSucceeded'] is False
    pins(record)
    archive, base = repair_path.parent, root/'comparison'
    for saved, actual in [('pipeline.json', root/'pipeline.json'),
            ('housekeeping-pipeline.json', root/'housekeeping-pipeline.json'),
            ('housekeeping-pipeline-recovery.json', root/'housekeeping-pipeline-recovery.json'),
            ('comparison-result.json', base/'result.json'), ('comparison-progress.json', base/'progress.json'),
            ('comparison-failure.json', base/'failure.json'), ('collect.stdout', root/'collect.stdout'),
            ('collect.stderr', root/'collect.stderr')]:
        assert common.sha(archive/saved) == common.sha(actual)
    prepared = common.preparation(prepared_path)
    state = common.read(root/'pipeline.json')
    assert not state['complete'] and state['active'] == 'collect' and state['failure'] == "AssertionError(('collect', 1))"
    assert state['sourcePreparation'] == prepared and state['preparationSha256'] == common.sha(prepared_path)
    common.continuation_state(root, state, prepared)
    assert state['pipelineStartMonotonicNs'] == record['pipelineStartMonotonicNs']
    assert state['pipelineDeadlineMonotonicNs'] == record['pipelineDeadlineMonotonicNs'] == state['pipelineStartMonotonicNs']+1800*10**9
    common.admission(root/'candidate-build', root/'rook2-candidate', prepared)
    plan, result, progress = [common.read(base/name) for name in ['plan.json', 'result.json', 'progress.json']]
    assert plan['schema'] == 'rook2-owner-early-order-comparison-v1'
    assert plan['sourcePreparation'] == str(prepared_path) and plan['preparationSha256'] == common.sha(prepared_path)
    assert plan['source'] == prepared['candidateSource'] and plan['controlSource'] == prepared['controlSource']
    assert plan['protectedArtifacts'] == state['protectedArtifacts'] == common.baseline()
    assert plan['pipelineStartMonotonicNs'] == record['pipelineStartMonotonicNs']
    assert plan['pipelineDeadlineMonotonicNs'] == record['pipelineDeadlineMonotonicNs']
    assert plan['coordinatorCpu'] == 14 and plan['helperCpus'] == [6,4] and plan['helperAffinity'] == sorted(common.HELPERS)
    modes, steps = common.variants(root/'rook2-candidate'), common.schedule()
    assert plan['variants'] == modes and plan['schedule'] == steps
    for name, digest in plan['inputSha256'].items():
        assert common.sha(name) == digest, name
    assert result['complete'] is False and result['failure'] == record['failure']['error']
    assert common.read(base/'failure.json') == record['failure']
    assert result['idle'] == progress['idle'] == []
    assert result['runs'] == progress['runs'] and result['rowBindings'] == progress['rowBindings']
    assert len(result['runs']) == len(result['rowBindings']) == 60
    previous, bindings, posts = result['streamStartMonotonicNs'], [], 0
    for index, (step, row) in enumerate(zip(steps, result['runs'])):
        value = modes[step['variant']]
        directory = base/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
        native, count = common.audit.lifetime(directory, row, step, Path(value['path']), value['budget'], value['options'], plan['inputSha256'])
        assert row['orderedPosts'] == count and row['placement'] == common.audit_placement(directory, native, plan['inputSha256'])
        assert row['replayRunnerExit'] == 0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert previous <= row['controllerStartMonotonicNs'] <= native['start_monotonic_ns']
        assert native['reaped_monotonic_ns'] <= row['controllerEndMonotonicNs'] <= result['streamEndMonotonicNs']
        assert native['wall_ns'] <= 180*10**9
        common.readiness(directory, row['colors'], value['budget'], True)
        bindings.append(dict(kind='replay', **step, engine=native['engine'], engineSha256=native['engine_sha256_before'],
            argv=native['argv'], threadBudget=native['expected_threads'], nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'], nativeReceiptSha256=common.sha(directory/'native.json')))
        posts += count
        previous = row['controllerEndMonotonicNs']
    assert bindings == result['rowBindings'] and posts == 700
    failed = Path(record['failedIdleDirectory'])
    assert failed == base/'idle-preserved1' and result['activeLife'] == dict(kind='idle', directory=str(failed), variant='preserved1')
    failure, ready, launch = [common.read(failed/name) for name in ['failure.json', 'native.json.ready', 'launch.json']]
    assert failure['error'] == result['failure'] and failure['exit'] == -9
    assert ready['schema'] == 'rook2-external-placement-ready-v1' and ready['supervisor_pid'] == failure['supervisorPid']
    value = modes['preserved1']
    assert ready['engine'] == value['path'] and ready['engine_sha256'] == common.sha(value['path'])
    assert ready['launcher_sha256'] == common.sha(common.ACCOUNT) and ready['expected_threads'] == 1
    common.epoch.check_task_masks(ready['native_post_exec']['task_affinities'], ready['native_pid'], 1)
    assert launch == dict(argv=[common.sys.executable, str(common.ACCOUNT), '--engine', value['path'],
        '--record', str(failed/'native.json'), '--known-single-process', '--thread-budget', '1', *value['options']],
        variant='preserved1', kind='startup-idle-shutdown')
    for name in ['stdin.raw', 'stdout.raw', 'stderr']:
        assert (failed/name).read_bytes() == b''
    assert not (failed/'native.json.input-gate.json').exists() and not (failed/'probe.json').exists()
    assert not (failed/'native.json').exists(), 'this failed attempt has no normal native close receipt'
    for pid in [ready['native_pid'], ready['supervisor_pid']]:
        assert not Path(f'/proc/{pid}').exists(), 'failed idle identity live or reused; stop for inspection'
    assert state['endedMonotonicNs'] <= time.monotonic_ns() < state['pipelineDeadlineMonotonicNs']
    return record, prepared, state, plan, dict(directory=str(failed), nativePid=ready['native_pid'],
        supervisorPid=ready['supervisor_pid'], supervisorExit=-9, bothRecordedPidsAbsent=True,
        beforeInput=True, normalNativeCloseReceipt=False)


def validate_idle(directory, name, row, value, hashes):
    assert common.read(directory/'probe.json') == row and row['variant'] == name
    native = common.native_receipt(directory/'native.json', Path(value['path']), value['budget'], value['options'], hashes)
    assert row['nativePid'] == native['native_pid'] and row['supervisorPid'] == native['supervisor_pid']
    assert row['placement'] == common.audit_placement(directory, native, hashes)
    assert common.read(directory/'launch.json') == dict(argv=[native['python_executable'], str(common.ACCOUNT),
        '--engine', value['path'], '--record', str(directory/'native.json'), '--known-single-process',
        '--thread-budget', str(value['budget']), *value['options']], variant=name, kind='startup-idle-shutdown')
    assert row['wholeCpuSeconds'] == native['total_cpu_s'] and row['wholeWallNs'] == native['wall_ns']
    assert row['rssKiB'] == native['maxrss_linux_kib'] and native['wall_ns'] <= 180*10**9
    assert native['start_monotonic_ns'] < row['idleStartMonotonicNs'] < row['idleEndMonotonicNs'] < native['reaped_monotonic_ns']
    assert row['idleNs'] == row['idleEndMonotonicNs']-row['idleStartMonotonicNs'] >= 250_000_000
    assert row['idleCpuTicks'] == row['shutdownStartCpuTicks']-row['startupCpuTicks'] >= 0
    assert row['tickHz'] == os.sysconf('SC_CLK_TCK') and row['idleCpuSeconds'] == row['idleCpuTicks']/row['tickHz']
    assert row['startupReplyNs'] > 0 and row['shutdownSupervisorNs'] > 0
    assert (directory/'stdin.raw').read_bytes() == b'cm_parm\nquit\n'
    assert (directory/'stdout.raw').read_bytes() == b'cm_parm\n' and (directory/'stderr').read_bytes() == b''
    for file, digest in row['sha256'].items():
        assert common.sha(directory/file) == digest
    common.readiness(directory, row['colors'], value['budget'], True, idle=True)
    return dict(variant=name, nativePid=native['native_pid'], supervisorPid=native['supervisor_pid'],
        argv=native['argv'], taskAffinities=native['native_post_exec']['task_affinities'], nativeReceiptSha256=common.sha(directory/'native.json'))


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
    record, prepared, original, plan, failed = verify_original(root, repair_path, prepared_path)
    assert set(os.sched_getaffinity(0)) == common.HELPERS
    # Repair only this process's adapter namespace; frozen source stays intact.
    assert not hasattr(common, 'check_task_masks')
    common.check_task_masks = common.epoch.check_task_masks
    out = root/'idle-followup'
    out.mkdir()
    start, deadline = time.monotonic_ns(), original['pipelineDeadlineMonotonicNs']
    input_pins = {str(Path(__file__).resolve()): common.sha(Path(__file__)), str(repair_path): REPAIR_SHA,
        str(prepared_path): common.sha(prepared_path), str(root/'comparison/plan.json'): common.sha(root/'comparison/plan.json'),
        **record['preservedSha256']}
    for path in [root/'pipeline.json', root/'housekeeping-pipeline.json', root/'housekeeping-pipeline-recovery.json',
            root/'comparison/result.json', root/'comparison/progress.json', root/'comparison/failure.json',
            root/'collect.stdout', root/'collect.stderr']:
        input_pins[str(path)] = common.sha(path)
    state = dict(schema='rook2-owner-early-order-idle-followup-v1', complete=False, failure=None, rows=[], bindings=[],
        originalCollectorComplete=False, searchLivesRepeated=0, failedIdleAttempt=failed,
        pipelineStartMonotonicNs=original['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=deadline,
        followupStartMonotonicNs=start, inputSha256=input_pins,
        adapterRepair='In-memory common.check_task_masks = common.epoch.check_task_masks; no disk edit')
    common.write(out/'progress.json', state)
    placement = common.housekeeping.Placement()
    house = dict(applies=[], originals=[], leaders=[], restored=None, failure=None, helperCpus=sorted(common.HELPERS))
    modes = common.variants(root/'rook2-candidate')
    try:
        for name in common.NAMES:
            assert common.preparation(prepared_path) == prepared and common.baseline() == plan['protectedArtifacts']
            pins(record)
            assert all(common.sha(path) == digest for path,digest in input_pins.items())
            assert all(common.sha(path) == digest for path,digest in plan['inputSha256'].items())
            assert time.monotonic_ns() < deadline
            house['applies'].append(placement.apply(common.HELPERS))
            house['originals'] = [dict(pid=p, tid=t, starttime=s, affinity=mask) for (p,t,s),mask in sorted(placement.original.items())]
            house['leaders'] = [dict(pid=p, starttime=s, affinity=mask) for (p,s),mask in sorted(placement.leaders.items())]
            common.write(out/'housekeeping.json', house)
            state['activeVariant'] = name
            common.write(out/'progress.json', state)
            directory, value = out/('idle-'+name), modes[name]
            row = common.idle_probe(directory, name, Path(value['path']), value, min(deadline/1e9, time.monotonic()+180), plan['inputSha256'])
            state['bindings'].append(validate_idle(directory, name, row, value, plan['inputSha256']))
            state['rows'].append(row)
            state.pop('activeVariant', None)
            common.write(out/'progress.json', state)
        assert len(state['rows']) == len({row['nativePid'] for row in state['bindings']}) == 5
        state['complete'] = True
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
            common.write(out/'housekeeping.json', house)
            state['followupEndMonotonicNs'] = time.monotonic_ns()
            if state['followupEndMonotonicNs'] >= deadline:
                state.update(complete=False, failure='original inherited1800s deadline')
            common.write(out/'result.json', state)
    assert state['complete'] and state['failure'] is None
    # Reuse the existing saved-ledger restoration audit; original results stay incomplete.
    auditor = common.module('owner_early_order_idle_followup_auditor', common.HERE/'reconcile.py')
    restoration = auditor.housekeeping_audit(out/'housekeeping.json', 5)
    pins(record)
    assert common.read(root/'comparison/result.json')['complete'] is False
    assert all(common.sha(path) == digest for path,digest in input_pins.items())
    assert all(common.sha(path) == digest for path,digest in plan['inputSha256'].items())
    closure = dict(schema='rook2-owner-early-order-idle-followup-closure-v1', complete=True,
        originalCollectorComplete=False, completedSearchesVerified=60, searchLivesRepeated=0,
        freshIdleProbes=5, failedIdleAttempt=failed, bindings=state['bindings'], housekeeping=restoration,
        pipelineStartMonotonicNs=original['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=deadline,
        followupStartMonotonicNs=start, followupEndMonotonicNs=state['followupEndMonotonicNs'],
        inputSha256=input_pins, resultSha256=common.sha(out/'result.json'), housekeepingSha256=common.sha(out/'housekeeping.json'),
        scope='Separate five-probe idle completion; original search collector/pipeline remain incomplete. '
              'Failed pre-input idle retained; point PID/placement evidence and tick resolution, no continuous host-exclusivity claim. '
              'This script/repair are separate bindings, not additions retroactively covered by the frozen preparation.')
    common.write(out/'closure.json', closure)
    print('complete five fresh idle probes; original60 search rows preserved without repeat', flush=True)


if __name__ == '__main__':
    main()
