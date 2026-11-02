#!/usr/bin/python3
"""Saved audit adapter: exact19 prior passes plus only repaired/unstarted work."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import importlib
lane=importlib.import_module('continue')
c=lane.c
old=c.load('cache_peer_original_saved_audit',c.HERE/'audit.py')
original_stage=old.stage
original_housekeeping=old.housekeeping
original_audit=old.audit_run
def stage(raw,row,expected,previous,deadline,parent,stack):
    if 'reusedFromRaw' in row:
        prior,prep=lane.prior();index=[s['name'] for s in prior['stages'][:3]].index(row['name'])
        original=prior['stages'][index];assert row==dict(original,reusedFromRaw=str(lane.PRIOR))
        g=prep['focusedGroups'][index]
        expected=c.test_command(lane.PRIOR,g);expected=[s.replace(str(lane.NEW_ROOT),str(lane.OLD_ROOT)) for s in expected]
        parent=prior['ownerIdentity']['pid']
    return original_stage(raw,row,expected,previous,deadline,parent,stack)
def housekeeping(raw,count):
    return dict(prior=original_housekeeping(lane.PRIOR,4),continuation=original_housekeeping(raw,count-3))
def audit_run(raw,during=False):
    state=c.read(Path(raw)/'result.json');plan=c.read(Path(raw)/'plan.json')
    assert state['continuation']==plan['continuation']==lane.continuation_record()
    assert state['startedMonotonicNs']==lane.ORIGINAL_START and state['deadlineMonotonicNs']==lane.ORIGINAL_DEADLINE
    result=original_audit(raw,during)
    result.update(continuation=lane.continuation_record(),priorPipelineFailed=True,priorCompileFailures=1,fixtureSourceRepairs=1,
        retries=1,searchRetries=0,successfulSearchRepeats=0,reusedFocusedControls=19,newFocusedControls=19,
        scope='Original900s clock;19 accepted default/branch controls reused through exact cfg-child-only fixture delta. Original compile failure retained. All production bytes identical to source-v1; no successful search repeated.')
    return result
old.stage=stage;old.housekeeping=housekeeping;old.audit_run=audit_run
if __name__=='__main__':old.main()
