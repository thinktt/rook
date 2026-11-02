#!/usr/bin/env python3
"""Collect exactly72 supervised original replays; no idle or retry path."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode = True
from common import (HELPERS, CASES, NAMES, METRICS, LIMITS, CONTROL_BUILD, admission,
    baseline, code_paths, dist, housekeeping, image_layout, preparation, read,
    run_lifetime, schedule, sha, variants, write)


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
    deadline = pipeline['pipelineDeadlineMonotonicNs']
    assert pipeline['pipelineStartMonotonicNs'] <= time.monotonic_ns() < deadline
    assert set(os.sched_getaffinity(0)) == HELPERS
    candidate = root/'rook2-candidate'
    receipts = admission(root/'candidate-build', candidate, prepared)
    out = root/'comparison'
    out.mkdir()
    modes, steps = variants(candidate), schedule()
    inputs = code_paths()+[prepared_path]+[Path(row['path']) for row in modes.values()]
    inputs += [Path(item) for key in ['inputSha256', 'reusedEvidenceSha256', 'protectedArtifacts'] for item in prepared[key]]
    for directory, receipt in zip([CONTROL_BUILD, root/'candidate-build'], receipts):
        inputs += [directory/'receipt.json', directory/'build.stderr']
        inputs += [directory/'source-before'/name for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
    inputs += [root/'lowering/result.json', root/'lowering/disassembly.txt', root/'lowering/symbols.txt', root/'cold/result.json']
    began = time.monotonic_ns()
    plan = dict(schema='rook2-tt-prefetch-comparison-v1', sourcePreparation=str(prepared_path),
        preparationSha256=sha(prepared_path), source=prepared['candidateSource'], controlSource=prepared['controlSource'],
        variants=modes, schedule=steps, images={name: image_layout(Path(row['path'])) for name,row in modes.items()},
        coordinatorCpu=14, helperCpus=[6,4], idleOwnedSiblings=[5,7,15], helperAffinity=sorted(HELPERS),
        nativePreExecAffinities={'1':[6,14], '2':[6,14], '3':[4,6,14]}, limits=LIMITS,
        candidateBuild=str(root/'candidate-build'), protectedArtifacts=baseline(),
        pipelineStartMonotonicNs=pipeline['pipelineStartMonotonicNs'], pipelineDeadlineMonotonicNs=deadline,
        streamStartMonotonicNs=began, inputSha256={str(path):sha(path) for path in sorted(set(inputs))})
    write(out/'plan.json', plan)
    state = dict(complete=False, failure=None, runs=[], rowBindings=[], streamStartMonotonicNs=began)
    placement = housekeeping.Placement()
    house = dict(applies=[], restored=None, failure=None, helperCpus=sorted(HELPERS))

    def place():
        assert preparation(prepared_path) == prepared and baseline() == plan['protectedArtifacts']
        assert time.monotonic_ns() < deadline
        house['applies'].append(placement.apply(HELPERS))
        house['originals'] = [dict(pid=pid,tid=tid,starttime=start,affinity=mask)
            for (pid,tid,start),mask in placement.original.items()]
        house['leaders'] = [dict(pid=pid,starttime=start,affinity=mask)
            for (pid,start),mask in placement.leaders.items()]
        write(out/'housekeeping.json',house)

    write(out/'progress.json',state)
    (out/'proc-stat-before').write_text(Path('/proc/stat').read_text())
    try:
        for index, step in enumerate(steps):
            place()
            value = modes[step['variant']]
            directory = out/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
            state['activeLife'] = dict(index=index, **step)
            write(out/'progress.json',state)
            row = run_lifetime(directory, step, Path(value['path']), value, deadline/1e9, plan['inputSha256'])
            state['runs'].append(row)
            assert row['replayRunnerExit'] == 0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
            native = read(directory/'native.json')
            state['rowBindings'].append(dict(kind='replay', **step, engine=native['engine'],
                engineSha256=native['engine_sha256_before'], argv=native['argv'], threadBudget=native['expected_threads'],
                nativePid=native['native_pid'], supervisorPid=native['supervisor_pid'], nativeReceiptSha256=sha(directory/'native.json')))
            state.pop('activeLife')
            write(out/'progress.json',state)
        state['terminalNativeReceipts'] = len(state['rowBindings'])
        assert len(state['runs']) == state['terminalNativeReceipts'] == 72
        state['summaries'] = [dict(case=case, variant=name, **{key:dist([row[key] for row in state['runs']
            if row['case']==case and row['variant']==name and not row['warmup']]) for key in METRICS})
            for case in CASES for name in NAMES]
        assert all(sha(path)==digest for path,digest in plan['inputSha256'].items())
        admission(root/'candidate-build', candidate, prepared)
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
            write(out/'housekeeping.json', house)
            (out/'proc-stat-after').write_text(Path('/proc/stat').read_text())
            state['streamEndMonotonicNs'] = time.monotonic_ns()
            if state['streamEndMonotonicNs'] >= deadline:
                state.update(complete=False,failure='original1800s deadline')
            write(out/'result.json',state)
    assert state['complete'] and state['failure'] is None
    print('complete72 fixed replays',flush=True)


if __name__ == '__main__':
    main()
