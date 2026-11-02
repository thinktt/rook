#!/usr/bin/env python3
"""Reuse passed build/tests; admit outlined hints, then only unstarted lives."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import sys
import time

sys.dont_write_bytecode = True
from continue_common import (HERE, FAILED, FRESH, START, DEADLINE, IMAGE_SHA, original,
    preparation, read, sha, stage_specs, write)

saved_pipeline=original.module('tt_cont_saved_pipeline',HERE/'pipeline.py')


def copy_reused(root,prepared):
    sources=[FAILED/'rook2-candidate']
    sources += [FAILED/'candidate-build'/name for name in ['receipt.json','build.stderr']]
    receipt=read(FAILED/'candidate-build/receipt.json')
    sources += [FAILED/'candidate-build/source-before'/name
        for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
    sources += [FAILED/'lowering'/name for name in ['disassembly.txt','symbols.txt']]
    copies=[]
    for source in sorted(set(sources)):
        destination=root/source.relative_to(FAILED)
        destination.parent.mkdir(parents=True,exist_ok=True)
        assert not destination.exists()
        shutil.copy2(source,destination)
        digest=sha(source)
        assert sha(destination)==digest==prepared['continuation']['failedSha256'][str(source)]
        copies.append(dict(source=str(source),destination=str(destination),sha256=digest))
    original.admission(root/'candidate-build',root/'rook2-candidate',prepared)
    assert sha(root/'rook2-candidate')==IMAGE_SHA
    write(root/'reused-build.json',dict(complete=True,rebuild=False,copies=copies,
        originalFailure=prepared['continuation']['originalFailure']))


def main():
    def interrupted(signum,_frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:
        signal.signal(signum,interrupted)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cold-only',action='store_true')
    args=parser.parse_args()
    prepared_path,root=args.preparation.resolve(),args.output.resolve()
    assert root==FRESH
    prepared=preparation(prepared_path)
    if args.cold_only:
        state=read(root/'pipeline.json')
        assert state['continuation']==prepared['continuation']
        assert state['pipelineStartMonotonicNs']==START and state['pipelineDeadlineMonotonicNs']==DEADLINE
        assert time.monotonic_ns()<DEADLINE
        saved_pipeline.cold(root,prepared_path)
        return
    assert set(os.sched_getaffinity(0))==original.HELPERS
    invoked=time.monotonic_ns()
    assert read(FAILED/'pipeline.json')['endedMonotonicNs']<=invoked<DEADLINE,'original deadline expired'
    root.mkdir()
    # Preserve original schema for the unchanged cold/collect adapters. The
    # explicit continuation binding and separate runner expose this provenance.
    state=dict(schema='rook2-tt-prefetch-pipeline-v1',complete=False,failure=None,active=None,stages=[],
        runner=saved_pipeline.identity(os.getpid()),preparation=str(prepared_path),preparationSha256=sha(prepared_path),
        sourcePreparation=prepared,protectedArtifacts=original.baseline(),pipelineStartMonotonicNs=START,
        pipelineDeadlineMonotonicNs=DEADLINE,continuation=prepared['continuation'],continuationStartMonotonicNs=invoked)
    write(root/'pipeline.json',state)
    placement=original.housekeeping.Placement()
    house=dict(applies=[],restored=None,failure=None,helperCpus=sorted(original.HELPERS))
    try:
        copy_reused(root,prepared)
        for name,command,cap,_ in stage_specs(root,prepared_path,prepared):
            assert preparation(prepared_path)==prepared and sha(prepared_path)==state['preparationSha256']
            house['applies'].append(placement.apply(original.HELPERS))
            house['originals']=[dict(pid=pid,tid=tid,starttime=start,affinity=mask)
                for (pid,tid,start),mask in placement.original.items()]
            house['leaders']=[dict(pid=pid,starttime=start,affinity=mask)
                for (pid,start),mask in placement.leaders.items()]
            write(root/'housekeeping-pipeline.json',house)
            start=time.monotonic_ns()
            assert start<DEADLINE
            deadline=min(DEADLINE,start+cap*10**9)
            state.update(active=name,activeCommand=command)
            write(root/'pipeline.json',state)
            directory=root/('stage-'+name)
            directory.mkdir()
            row=saved_pipeline.supervise(command,directory,deadline,name)
            row.update(stage=name,capStartMonotonicNs=start)
            state['stages'].append(row)
            state.pop('activeCommand')
            write(root/'pipeline.json',state)
            assert row['exit']==0,(name,row['exit'])
            assert preparation(prepared_path)==prepared
            print(name+' exit0',flush=True)
        assert read(root/'audit-before-restore.json')['complete']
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
            if state['endedMonotonicNs']>=DEADLINE:
                state.update(complete=False,failure='original1800s deadline')
            write(root/'pipeline.json',state)
    assert state['complete'] and state['failure'] is None
    from continue_reconcile import audit_run
    write(root/'reconciled.json',audit_run(root))
    print('continuation complete; original lowering failure preserved',flush=True)


if __name__=='__main__':
    main()
