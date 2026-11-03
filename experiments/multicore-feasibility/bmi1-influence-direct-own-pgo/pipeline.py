#!/usr/bin/env python3
"""One3600-second unchanged-source joint-PGO/full54 lane; no retry or tuning."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import sys
import time

sys.dont_write_bytecode=True
from common import (HERE, ROOT, TT, HELPERS, PIPELINE_SECONDS, admit_build, baseline, housekeeping,
    image_layout, module, preparation, prepared_run, read, sha, stage_specs, tt, write, stage_deadline, clean_environment)

supervision=module('tt_pgo_saved_supervision',TT/'pipeline.py',tt)
supervision.clean_environment=clean_environment


def main():
    began=time.monotonic_ns()
    def interrupted(signum,_frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:
        signal.signal(signum,interrupted)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    prepared_path,root=args.preparation.resolve(),args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    prepared=preparation(prepared_path)
    assert prepared['exclusivePreflight'] is not None,'Fresh parent exclusive preflight must be pinned before native RUN'
    assert set(os.sched_getaffinity(0))==HELPERS
    root.mkdir()
    state=dict(schema='rook2-bmi1-influence-direct-own-pgo-pipeline-v1',complete=False,failure=None,active=None,stages=[],
        runner=supervision.identity(os.getpid()),preparation=str(prepared_path),preparationSha256=sha(prepared_path),
        sourcePreparation=prepared,protectedArtifacts=baseline(),evidenceReuse=prepared['evidenceReuse'],
        pipelineStartMonotonicNs=began,pipelineDeadlineMonotonicNs=began+PIPELINE_SECONDS*10**9,
        scope='Separate3600s fixed432 training+540 comparison+10idle;one merge/remerge/use build;21 controls reused;old evidence remains frozen;no controls/retry/adoption')
    write(root/'pipeline.json',state)
    placement=housekeeping.Placement()
    house=dict(schema='rook2-single-owner-own-pgo-housekeeping-v1',helperCpus=sorted(HELPERS),
        applies=[],originals=[],leaders=[],restored=None,failure=None)
    try:
        for name,command,cap in stage_specs(root,prepared_path,began,state['pipelineDeadlineMonotonicNs']):
            assert preparation(prepared_path)==prepared and sha(prepared_path)==state['preparationSha256']
            assert baseline()==state['protectedArtifacts']
            house['applies'].append(placement.apply(HELPERS))
            house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=mask) for (p,t,s),mask in placement.original.items()]
            house['leaders']=[dict(pid=p,starttime=s,affinity=mask) for (p,s),mask in placement.leaders.items()]
            write(root/'housekeeping-pipeline.json',house)
            start=time.monotonic_ns()
            deadline=stage_deadline(name,start,state['pipelineDeadlineMonotonicNs'],cap)
            assert start<deadline
            state.update(active=name,activeCommand=command)
            write(root/'pipeline.json',state)
            directory=root/('stage-'+name)
            directory.mkdir()
            # Both native controllers have the reviewed three-edge descendant
            # hierarchy. Pure compiler/tool stages use their own session only.
            cleanup_kind='collect' if name in ['training','comparison'] else name
            row=supervision.supervise(command,directory,deadline,cleanup_kind)
            row.update(stage=name,capStartMonotonicNs=start)
            state['stages'].append(row)
            state.pop('activeCommand')
            write(root/'pipeline.json',state)
            assert row['exit']==0,(name,row['exit'])
            if name in ['instrumented-build','use-build']:
                mode='instrumented' if name=='instrumented-build' else 'profile-use'
                target=root/('rook2-instrumented' if mode=='instrumented' else 'rook2-pgo')
                receipt=read(root/name/'receipt.json')
                assert not target.exists()
                shutil.copy2(receipt['binary_output']['path'],target)
                admit_build(root/name,target,mode,prepared)
            if name=='use-build':
                proof=read(root/'training/reconciled.json')
                assert proof['complete'] and proof['nativeProcesses']==432
                files=[root/('stage-'+r['stage'])/stream for r in state['stages'] for stream in ['stdout','stderr','attempt.json']]
                files += [root/'training'/n for n in ['plan.json','training.json','reconciled.json','merged.profdata',
                    'independent-remerge/receipt.json','independent-remerge/merged.profdata','independent-remerge/stdout','independent-remerge/stderr']]
                for directory_name in ['instrumented-build','use-build']:
                    saved=read(root/directory_name/'receipt.json')
                    files += [root/directory_name/n for n in ['receipt.json','build.stderr']]
                    files += [root/directory_name/'source-before'/n for n in (saved['source_sha256_before'] | saved['tool_sha256_before'])]
                record=dict(schema='rook2-bmi1-influence-direct-own-pgo-prepared-run-v1',complete=True,sourcePreparation=str(prepared_path),
                    preparationSha256=sha(prepared_path),source=prepared['candidateSource'],evidenceReuse=prepared['evidenceReuse'],
                    stages=list(state['stages']),candidate=image_layout(root/'rook2-pgo'),instrumented=image_layout(root/'rook2-instrumented'),
                    profileSha256=sha(root/'training/merged.profdata'),trainingAudit=proof,pipelineStartMonotonicNs=began,
                    pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs'],preparedMonotonicNs=time.monotonic_ns(),
                    inputSha256={str(p):sha(p) for p in sorted(set(files))})
                write(root/'prepared-run.json',record)
                prepared_run(root/'prepared-run.json',prepared_path,prepared)
            assert preparation(prepared_path)==prepared
            print(name+' exit0',flush=True)
        assert read(root/'full54/audit-before-restore.json')['complete']
        state.update(complete=True,active=None)
    except BaseException as error:
        state['failure']=repr(error)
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
            write(root/'housekeeping-pipeline.json',house)
            state['endedMonotonicNs']=time.monotonic_ns()
            if state['endedMonotonicNs']>=state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False,failure='original3600s deadline')
            write(root/'pipeline.json',state)
    try:
        assert state['complete'] and state['failure'] is None
        from reconcile import audit_run
        write(root/'reconciled.json',audit_run(root/'full54'))
    except BaseException as error:
        state.update(complete=False,failure=repr(error),terminalAuditFailedMonotonicNs=time.monotonic_ns())
        write(root/'pipeline.json',state)
        raise
    print('complete fixed432+540+10 own-PGO/full54 and independent raw audit',flush=True)


if __name__=='__main__':
    main()
