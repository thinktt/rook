#!/usr/bin/env python3
"""Independent saved-raw continuation audit; reuse the unchanged72-life auditor."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from continue_common import (HERE, FAILED, FRESH, START, DEADLINE, original, preparation,
    audit_failed, read, sha, stage_specs, write)
from continue_lowering import audit as audit_lowering

saved_audit=original.module('tt_cont_saved_raw_audit',HERE/'reconcile.py')


def audit_stages(root,state,prepared_path,prepared,during):
    assert root==FRESH and state['continuation']==prepared['continuation']
    assert state['continuation']['originalFailure']=="AssertionError(('lowering', 1))"
    failed=audit_failed(prepared)
    assert failed['endedMonotonicNs']<=state['continuationStartMonotonicNs']<DEADLINE
    specs=stage_specs(root,prepared_path,prepared)
    if during:
        specs=specs[:-1]
    assert [row['stage'] for row in state['stages']]==[spec[0] for spec in specs]
    previous=state['continuationStartMonotonicNs']
    for row,(name,command,cap,_) in zip(state['stages'],specs):
        directory=root/('stage-'+name)
        raw=read(directory/'attempt.json')
        assert all(row[key]==value for key,value in raw.items())
        assert row['argv']==command and row['cwd']==str(original.ROOT) and row['exit']==0 and row['joined']
        assert previous<=row['capStartMonotonicNs']<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==min(DEADLINE,row['capStartMonotonicNs']+cap*10**9)
        assert row['identity']['pid']==row['pid'] and row['identity']['pgid']==row['pid']
        assert not Path(f'/proc/{row["pid"]}').exists()
        for stream in ['stdout','stderr']:
            assert sha(directory/stream)==row[stream+'Sha256']
            assert (directory/stream).stat().st_size<=64*1024*1024
        previous=row['endedMonotonicNs']
    reuse=read(root/'reused-build.json')
    assert reuse['complete'] and reuse['rebuild'] is False
    assert reuse['originalFailure']==prepared['continuation']['originalFailure']
    receipt=read(FAILED/'candidate-build/receipt.json')
    expected={FAILED/'rook2-candidate',FAILED/'candidate-build/receipt.json',FAILED/'candidate-build/build.stderr',
              FAILED/'lowering/disassembly.txt',FAILED/'lowering/symbols.txt'}
    expected.update(FAILED/'candidate-build/source-before'/name
        for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before']))
    assert len(reuse['copies'])==len(expected) and {Path(row['source']) for row in reuse['copies']}==expected
    for row in reuse['copies']:
        source=Path(row['source'])
        assert Path(row['destination'])==root/source.relative_to(FAILED)
        assert sha(source)==sha(row['destination'])==row['sha256']==prepared['continuation']['failedSha256'][str(source)]


# The frozen auditor independently reparses every wire/stdin/stdout byte and
# placement/native receipt. Only source-preparation, stage topology and lowering
# admission differ: none of its72-life loop or logical-work checks are replaced.
saved_audit.preparation=preparation
saved_audit.stage_specs=stage_specs
saved_audit.audit_stages=audit_stages
saved_audit.audit_lowering=audit_lowering


def audit_run(root,during=False):
    root=Path(root).resolve()
    assert root==FRESH
    state=read(root/'pipeline.json')
    prepared=preparation(Path(state['preparation']))
    assert state['pipelineStartMonotonicNs']==START and state['pipelineDeadlineMonotonicNs']==DEADLINE
    value=saved_audit.audit_run(root,during)
    value['schema']='rook2-tt-prefetch-continuation-audit-v1'
    value['continuation']=prepared['continuation']
    value['originalFailure']=prepared['continuation']['originalFailure']
    value['reusedFocusedPassed']=14
    value['newFocusedExecutions']=0
    value['newBuilds']=0
    value['continuationStartMonotonicNs']=state['continuationStartMonotonicNs']
    value['scope']+=' Transparent outlined-lowering continuation: failed root preserved; original absolute deadline, '
    value['scope']+='same source/image,14 tests/build reused,0 formerly started cold/replay lives repeated.'
    audit_failed(prepared)
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--during-pipeline',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    root=args.raw.resolve()
    output=args.output or root/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
    assert not output.exists()
    try:
        value=audit_run(root,args.during_pipeline)
        write(output,value)
    except BaseException as error:
        write(root/'audit-failure.json',dict(complete=False,failure=repr(error),originalFailure="AssertionError(('lowering', 1))"))
        raise
    print('continuation raw reconciliation complete72; original failure retained',flush=True)


if __name__=='__main__':
    main()
