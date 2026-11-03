#!/usr/bin/env python3
"""Exactly540 original replay lives: ten configs, one observation plus10 idle lives."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode=True
from common import (HELPERS, LIMITS, METRICS, NAMES, SERIAL_BUILD, PREVIOUS_BUILD, CURRENT_BUILD, enforce_search_guard, enforce_aggregate_guards,
    admit_build, baseline, cases, code_paths, drift, housekeeping, image_layout,
    preparation, prepared_run, read, run_lifetime, schedule, sha, variants, write, LIFE)


def main():
    def interrupted(signum,_frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:
        signal.signal(signum,interrupted)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--prepared-run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    prepared_path,record_path=args.preparation.resolve(),args.prepared_run.resolve()
    prepared=preparation(prepared_path)
    record,receipt,effective=prepared_run(record_path,prepared_path,prepared)
    assert set(os.sched_getaffinity(0))==HELPERS
    candidate=Path(record['candidate']['path'])
    modes,steps=variants(candidate),schedule()
    slots={name:[0]*10 for name in NAMES}
    for index,step in enumerate(steps):
        slots[step['variant']][index%10]+=1
    assert all(sorted(counts)==[5]*6+[6]*4 for counts in slots.values())
    out=args.output.resolve()
    out.mkdir()
    inputs=code_paths()+[prepared_path,record_path]
    inputs += [Path(path) for key in ['inputSha256','reusedEvidenceSha256','protectedArtifacts'] for path in prepared[key]]
    inputs += [Path(path) for path in record['inputSha256']]
    inputs += [Path(value['path']) for value in modes.values()]
    inputs += [directory/'receipt.json' for directory in [SERIAL_BUILD,PREVIOUS_BUILD,CURRENT_BUILD]]
    training=read(record_path.parent/'training/training.json')
    inputs += [Path(path) for key in ['raw_profiles_sha256','input_sha256'] for path in training[key]]
    start=time.monotonic_ns()
    deadline_ns=min(record['pipelineDeadlineMonotonicNs']-120*10**9,start+1800*10**9)
    plan=dict(schema='rook2-bmi1-influence-direct-own-pgo-full54-v1',study='descriptive-original54',cases=cases(),
        variants=modes,schedule=steps,rotationSlotCounts=slots,
        rotationSemantics='54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced',
        sourcePreparation=str(prepared_path),preparationSha256=sha(prepared_path),preparedRun=str(record_path),
        candidateBuild=str(record_path.parent/'use-build'),source=prepared['candidateSource'],
        effectiveRustcOptions=effective,profileSha256=record['profileSha256'],evidenceReuse=prepared['evidenceReuse'],
        drift=drift(prepared,record_path.parent/'training/merged.profdata'),
        images={name:image_layout(Path(value['path'])) for name,value in modes.items()},
        readinessSemantics=prepared['readinessSemantics'],inputSha256={str(path):sha(path) for path in sorted(set(inputs))},
        protectedArtifacts=baseline(),coordinatorCpu=14,helperCpus=[6,4,2],idleOwnedSiblings=[3,5,7,15],
        helperAffinity=sorted(HELPERS),nativePreExecAffinities={'1':[14],'2':[6,14],'3':[4,6,14],'4':[2,4,6,14]},limits=LIMITS,
        pipelineStartMonotonicNs=record['pipelineStartMonotonicNs'],pipelineDeadlineMonotonicNs=record['pipelineDeadlineMonotonicNs'],
        streamStartMonotonicNs=start,comparisonDeadlineMonotonicNs=deadline_ns,
        boundaries=dict(search='original go-write through move-data callback',cpu='native direct wait4 joined lifetime',
            rss='whole native lifetime peak',placement='actual named pre-input14/6/4/2',idle='ten250ms process-tick probes'),
        scope='One observation/config/case, complete sums/ranges and per-case deltas; no warmup, repeat, significance or adoption;one idle/config.')
    write(out/'plan.json',plan)
    state=dict(complete=False,failure=None,runs=[],rowBindings=[],idle=[],streamStartMonotonicNs=start)
    write(out/'progress.json',state)
    placement=housekeeping.Placement()
    house=dict(schema='rook2-single-owner-own-pgo-housekeeping-v1',helperCpus=sorted(HELPERS),
        applies=[],originals=[],leaders=[],restored=None,failure=None)
    (out/'proc-stat-before').write_text(Path('/proc/stat').read_text())
    try:
        for index,step in enumerate(steps):
            assert time.monotonic_ns()<deadline_ns,'comparison/pipeline deadline'
            house['applies'].append(placement.apply(HELPERS))
            house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=mask) for (p,t,s),mask in placement.original.items()]
            house['leaders']=[dict(pid=p,starttime=s,affinity=mask) for (p,s),mask in placement.leaders.items()]
            write(out/'housekeeping.json',house)
            mode=modes[step['variant']]
            directory=out/f'{index:03d}-{step["case"]}-{step["variant"]}-r1'
            state['activeLife']=dict(index=index,**step)
            write(out/'progress.json',state)
            row=run_lifetime(directory,step,Path(mode['path']),mode,deadline_ns/1e9,plan['inputSha256'])
            state['runs'].append(row)
            assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
            native=read(directory/'native.json')
            state['rowBindings'].append(dict(kind='replay',**step,engine=native['engine'],engineSha256=native['engine_sha256_before'],
                argv=native['argv'],threadBudget=native['expected_threads'],nativePid=native['native_pid'],
                supervisorPid=native['supervisor_pid'],nativeReceiptSha256=sha(directory/'native.json')))
            state.pop('activeLife')
            write(out/'progress.json',state)
            enforce_search_guard(row)
        assert len(state['runs'])==len(state['rowBindings'])==len({row['nativePid'] for row in state['runs']})==540
        state['environmentGuardSummary']=enforce_aggregate_guards(state['runs']);write(out/'progress.json',state)
        for name in NAMES:
            assert time.monotonic_ns()<deadline_ns-8*10**9,'comparison idle/pipeline deadline'
            house['applies'].append(placement.apply(HELPERS))
            house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
            house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()]
            write(out/'housekeeping.json',house)
            mode=dict(modes[name],sha256=sha(modes[name]['path']))
            state['idle'].append(LIFE.idle(out/('idle-'+name),name,mode,deadline_ns,plan['inputSha256'],[]))
            write(out/'progress.json',state)
        assert len(state['idle'])==10 and len({r['nativePid'] for r in state['idle']})==10
        assert not {r['nativePid'] for r in state['runs']} & {r['nativePid'] for r in state['idle']}
        state['terminalNativeReceipts']=550
        state['table']=[dict(case=case,**{name:{key:next(row[key] for row in state['runs']
            if row['case']==case and row['variant']==name) for key in METRICS} for name in NAMES}) for case in cases()]
        state['totals']={name:{key:sum(row[key] for row in state['runs'] if row['variant']==name) for key in METRICS[:-1]} for name in NAMES}
        assert all(sha(path)==digest for path,digest in plan['inputSha256'].items())
        admit_build(record_path.parent/'use-build',candidate,'profile-use',prepared)
        assert preparation(prepared_path)==prepared and time.monotonic_ns()<deadline_ns
        state['complete']=True
    except BaseException as error:
        state['failure']=repr(error)
        write(out/'failure.json',dict(failure=repr(error),completedReplayLives=len(state['runs']),activeLife=state.get('activeLife')))
        raise
    finally:
        try:
            house['restored']=placement.restore()
            house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure']=repr(error)
            state.update(complete=False,failure=repr(error))
            raise
        finally:
            write(out/'housekeeping.json',house)
            (out/'proc-stat-after').write_text(Path('/proc/stat').read_text())
            state['streamEndMonotonicNs']=time.monotonic_ns()
            if state['streamEndMonotonicNs']>=deadline_ns:
                state.update(complete=False,failure='comparison/pipeline deadline during restoration')
            write(out/'result.json',state)
    assert state['complete'] and state['failure'] is None
    print('complete540 fixed original54 replay lives;10 idle',flush=True)


if __name__=='__main__':
    main()
