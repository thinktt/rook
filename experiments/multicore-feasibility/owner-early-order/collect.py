#!/usr/bin/env python3
"""Fixed60 strict replay lives and5 idle probes, without retries."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode = True
from common import (HELPERS, CASES, NAMES, METRICS, LIMITS, CONTROL_BUILD, admission,
    baseline, code_paths, dist, housekeeping, idle_probe, image_layout, preparation,
    read, run_lifetime, schedule, sha, variants, write, continuation_state)


def main():
    def interrupted(signum, _frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(signum, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepared_path, root = args.preparation.resolve(), args.output.resolve()
    prepared, pipeline = preparation(prepared_path), read(root/'pipeline.json')
    assert pipeline['active'] == 'collect' and pipeline['failure'] is None and not pipeline['complete']
    assert pipeline['sourcePreparation'] == prepared and pipeline['preparationSha256'] == sha(prepared_path)
    continuation_state(root, pipeline, prepared)
    assert pipeline.get('continuationStartMonotonicNs', pipeline['pipelineStartMonotonicNs']) <= time.monotonic_ns() < pipeline['pipelineDeadlineMonotonicNs']
    assert set(os.sched_getaffinity(0)) == HELPERS
    candidate = root/'rook2-candidate'
    receipts = admission(root/'candidate-build', candidate, prepared)
    out = root/'comparison'
    out.mkdir()
    modes, steps = variants(candidate), schedule()
    inputs = code_paths()+[prepared_path]+[Path(row['path']) for row in modes.values()]
    inputs += [Path(path) for section in ['inputSha256', 'reusedEvidenceSha256', 'protectedArtifacts'] for path in prepared[section]]
    for directory, receipt in zip([CONTROL_BUILD, root/'candidate-build'], receipts):
        inputs += [directory/'receipt.json', directory/'build.stderr']
        inputs += [directory/'source-before'/name for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
    started, deadline_ns = time.monotonic_ns(), pipeline['pipelineDeadlineMonotonicNs']
    plan = dict(schema='rook2-owner-early-order-comparison-v1', variants=modes, schedule=steps,
        sourcePreparation=str(prepared_path), preparationSha256=sha(prepared_path),
        candidateBuild=str(root/'candidate-build'), source=prepared['candidateSource'], controlSource=prepared['controlSource'],
        images={name: image_layout(Path(value['path'])) for name, value in modes.items()},
        coordinatorCpu=14, helperCpus=[6,4], idleOwnedSiblings=[5,7,15], helperAffinity=sorted(HELPERS),
        nativePreExecAffinities={'1':[6,14], '2':[6,14], '3':[4,6,14]}, limits=LIMITS,
        inputSha256={str(path): sha(path) for path in sorted(set(inputs))}, protectedArtifacts=baseline(),
        pipelineStartMonotonicNs=pipeline['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=deadline_ns,
        streamStartMonotonicNs=started,
        scope='Fixed generic source trial. Complete wire/work and point placement; whole native joined CPU. '
              'No timed-life activation census; pending hints/residual joins do not establish useful overlap or saved work.')
    if 'continuation' in pipeline:
        plan.update(continuation=pipeline['continuation'], continuationStartMonotonicNs=pipeline['continuationStartMonotonicNs'])
    write(out/'plan.json', plan)
    state = dict(complete=False, failure=None, runs=[], idle=[], rowBindings=[], streamStartMonotonicNs=started)
    write(out/'progress.json', state)
    placement = housekeeping.Placement()
    house = dict(schema='rook2-owner-early-order-housekeeping-v1', helperCpus=sorted(HELPERS),
        applies=[], originals=[], leaders=[], restored=None, failure=None)

    def place():
        assert preparation(prepared_path) == prepared and baseline() == plan['protectedArtifacts']
        assert time.monotonic_ns() < deadline_ns
        house['applies'].append(placement.apply(HELPERS))
        house['originals'] = [dict(pid=p, tid=t, starttime=s, affinity=mask)
            for (p,t,s), mask in sorted(placement.original.items())]
        house['leaders'] = [dict(pid=p, starttime=s, affinity=mask) for (p,s), mask in sorted(placement.leaders.items())]
        write(out/'housekeeping.json', house)

    def bind(kind, directory, extra):
        native = read(directory/'native.json')
        state['rowBindings'].append(dict(kind=kind, **extra, engine=native['engine'],
            engineSha256=native['engine_sha256_before'], argv=native['argv'],
            threadBudget=native['expected_threads'], nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'], nativeReceiptSha256=sha(directory/'native.json')))
        write(out/'progress.json', state)

    (out/'proc-stat-before').write_text(Path('/proc/stat').read_text())
    try:
        for index, step in enumerate(steps):
            place()
            value = modes[step['variant']]
            directory = out/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
            state['activeLife'] = dict(kind='replay', index=index, directory=str(directory), **step)
            write(out/'progress.json', state)
            state['runs'].append(run_lifetime(directory, step, Path(value['path']), value,
                deadline_ns/1e9, plan['inputSha256']))
            assert state['runs'][-1]['replayRunnerExit'] == 0
            assert not Path(f'/proc/{state["runs"][-1]["replayRunnerPid"]}').exists()
            state.pop('activeLife', None)
            bind('replay', directory, step)
        for name, value in modes.items():
            assert time.monotonic()+35 < deadline_ns/1e9
            place()
            directory = out/('idle-'+name)
            state['activeLife'] = dict(kind='idle', directory=str(directory), variant=name)
            write(out/'progress.json', state)
            state['idle'].append(idle_probe(directory, name, Path(value['path']), value,
                deadline_ns/1e9, plan['inputSha256']))
            state.pop('activeLife', None)
            bind('idle', directory, dict(variant=name))
        state['terminalNativeReceipts'] = len(state['rowBindings'])
        assert state['terminalNativeReceipts'] == 65
        state['summaries'] = [dict(case=case, variant=name,
            **{key: dist([row[key] for row in state['runs'] if row['case'] == case
                         and row['variant'] == name and not row['warmup']]) for key in METRICS})
            for case in CASES for name in NAMES]
        assert all(sha(path) == digest for path, digest in plan['inputSha256'].items())
        admission(root/'candidate-build', candidate, prepared)
        state['complete'] = True
    except BaseException as error:
        state['failure'] = repr(error)
        write(out/'failure.json', dict(error=repr(error), completedReplayLives=len(state['runs']),
            completedIdleLives=len(state['idle'])))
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
            write(out/'housekeeping.json', house)
            (out/'proc-stat-after').write_text(Path('/proc/stat').read_text())
            state['streamEndMonotonicNs'] = time.monotonic_ns()
            if state['streamEndMonotonicNs'] >= deadline_ns:
                state.update(complete=False, failure='original1800s deadline during cleanup')
            write(out/'result.json', state)
    assert state['complete'] and state['failure'] is None
    print('complete60 replay lives +5 idle probes', flush=True)


if __name__ == '__main__':
    main()
