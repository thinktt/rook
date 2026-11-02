#!/usr/bin/env python3
"""One1800s matched repeat of exact preserved images; no native retry path."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
from common import (HERE, ROOT, NAMES, HELPERS, SECONDS, METRICS, input_hashes, module,
    housekeeping, pgo, preparation, read, run_lifetime, schedule, sha, variants, write)
supervision=pgo.module('serial_repeat_saved_supervision',pgo.TT/'pipeline.py',pgo.tt)


def main():
    def interrupted(signum,_frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:
        signal.signal(signum,interrupted)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    prepared_path,out=args.preparation.resolve(),args.output.resolve()
    assert out.is_relative_to(Path('/home/legolas/rook2-experiments'))
    prepared=preparation(prepared_path)
    assert set(os.sched_getaffinity(0))==HELPERS
    out.mkdir()
    start=time.monotonic_ns()
    deadline=start+SECONDS*10**9
    modes,steps=variants(),schedule()
    state=dict(schema='rook2-one-thread-serial-repeat-pipeline-v1',complete=False,failure=None,active='collect',
        runner=supervision.identity(os.getpid()),preparation=str(prepared_path),preparationSha256=sha(prepared_path),
        pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=deadline)
    write(out/'pipeline.json',state)
    plan=dict(schema='rook2-one-thread-serial-repeat-plan-v1',sourcePreparation=str(prepared_path),
        preparationSha256=sha(prepared_path),priorEvidence=prepared['priorEvidence'],variants=modes,
        images=prepared['images'],schedule=steps,pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=deadline,
        inputSha256=input_hashes(prepared,prepared_path),ownerCpu=14,helperCpus=[],housekeepingCpus=sorted(HELPERS),
        nativePreExecAffinities={'1':[6,14]},idleOwnedSiblings=[5,7,15],perLifeSeconds=180,
        scope='Owner14 with no helper threads; preserved preexec [6,14] then sole task [14]. Two exact mirrored rounds;fresh processes;no warmup/training/build/idle/retune/adoption')
    write(out/'plan.json',plan)
    result=dict(complete=False,failure=None,runs=[],rowBindings=[],streamStartMonotonicNs=time.monotonic_ns())
    write(out/'progress.json',result)
    placement=housekeeping.Placement()
    house=dict(schema='rook2-single-owner-own-pgo-housekeeping-v1',helperCpus=sorted(HELPERS),
        applies=[],originals=[],leaders=[],restored=None,failure=None)
    (out/'proc-stat-before').write_text(Path('/proc/stat').read_text())
    try:
        for index,step in enumerate(steps):
            assert time.monotonic_ns()<deadline,'original1800s deadline'
            house['applies'].append(placement.apply(HELPERS))
            house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=mask) for (p,t,s),mask in placement.original.items()]
            house['leaders']=[dict(pid=p,starttime=s,affinity=mask) for (p,s),mask in placement.leaders.items()]
            write(out/'housekeeping.json',house)
            directory=out/f'{index:03d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
            result['activeLife']=dict(index=index,**step)
            write(out/'progress.json',result)
            mode=modes[step['variant']]
            row=run_lifetime(directory,step,Path(mode['path']),mode,deadline/1e9,plan['inputSha256'])
            result['runs'].append(row)
            assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
            native=read(directory/'native.json')
            result['rowBindings'].append(dict(**step,engine=native['engine'],engineSha256=native['engine_sha256_before'],
                argv=native['argv'],threadBudget=native['expected_threads'],nativePid=native['native_pid'],
                supervisorPid=native['supervisor_pid'],nativeReceiptSha256=sha(directory/'native.json')))
            result.pop('activeLife')
            write(out/'progress.json',result)
        assert len(result['runs'])==len(result['rowBindings'])==len({row['nativePid'] for row in result['runs']})==216
        assert all(sha(path)==digest for path,digest in plan['inputSha256'].items())
        assert preparation(prepared_path)==prepared
        result['complete']=True
    except BaseException as error:
        result.update(complete=False,failure=repr(error))
        state['failure']=repr(error)
        raise
    finally:
        try:
            house['restored']=placement.restore()
            house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure']=repr(error)
            result.update(complete=False,failure=repr(error))
            state['failure']=repr(error)
            raise
        finally:
            write(out/'housekeeping.json',house)
            (out/'proc-stat-after').write_text(Path('/proc/stat').read_text())
            result['streamEndMonotonicNs']=time.monotonic_ns()
            if result['streamEndMonotonicNs']>=deadline:
                result.update(complete=False,failure='original1800s deadline during restoration')
                state['failure']=result['failure']
            write(out/'result.json',result)
            state['collectionEndedMonotonicNs']=result['streamEndMonotonicNs']
            write(out/'pipeline.json',state)
    try:
        assert result['complete'] and result['failure'] is None
        state['active']='audit'
        write(out/'pipeline.json',state)
        command=['/usr/bin/python3',str(HERE/'reconcile.py'),str(out),'--during-pipeline']
        directory=out/'audit-stage'
        directory.mkdir()
        capstart=time.monotonic_ns()
        row=supervision.supervise(command,directory,min(deadline,capstart+120*10**9),'saved-data-audit')
        row['capStartMonotonicNs']=capstart
        state['auditStage']=row
        assert row['exit']==0 and read(out/'reconciled.json')['complete']
        assert time.monotonic_ns()<deadline and preparation(prepared_path)==prepared
        assert all(sha(path)==digest for path,digest in plan['inputSha256'].items())
        state.update(complete=True,active=None)
    except BaseException as error:
        state['failure']=repr(error)
        raise
    finally:
        state['endedMonotonicNs']=time.monotonic_ns()
        if state['endedMonotonicNs']>=deadline:
            state.update(complete=False,failure=state['failure'] or 'original1800s deadline')
        write(out/'pipeline.json',state)
    assert state['complete'] and state['failure'] is None
    print('complete216 matched preserved-image lives and independent raw audit',flush=True)


if __name__=='__main__':
    main()
