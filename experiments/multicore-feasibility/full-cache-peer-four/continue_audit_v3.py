#!/usr/bin/python3
"""Saved-only v3 audit; both compile failures and19 earlier passes stay explicit."""
import sys,types
from pathlib import Path
sys.dont_write_bytecode=True
import continue_v3 as v3
lane=v3.lane;c=lane.c
text=(c.HERE/'audit.py').read_text();needle="str(c.HERE/'audit.py')";assert text.count(needle)==1
text=text.replace(needle,"str(c.HERE/'continue_audit_v3.py')")
old=types.ModuleType('cache_peer_original_saved_audit_v3');old.__file__=str(c.HERE/'audit.py');exec(compile(text,old.__file__,'exec'),old.__dict__)
original_stage=old.stage;original_housekeeping=old.housekeeping;original_audit=old.audit_run
def stage(raw,row,expected,previous,deadline,parent,stack):
    if 'reusedFromRaw' in row:
        prior,prep=lane.prior();index=[s['name'] for s in prior['stages'][:3]].index(row['name'])
        original=prior['stages'][index];assert row==dict(original,reusedFromRaw=str(lane.PRIOR))
        expected=c.test_command(lane.PRIOR,prep['focusedGroups'][index]);expected=[s.replace(str(v3.THIRD_ROOT),str(lane.OLD_ROOT)) for s in expected]
        parent=prior['ownerIdentity']['pid']
    return original_stage(raw,row,expected,previous,deadline,parent,stack)
def housekeeping(raw,count):
    return dict(firstFailed=original_housekeeping(lane.PRIOR,4),secondFailed=original_housekeeping(v3.SECOND,1),continuation=original_housekeeping(raw,count-3))
def audit_run(raw,during=False):
    state=c.read(Path(raw)/'result.json');plan=c.read(Path(raw)/'plan.json');assert state['continuation']==plan['continuation']==v3.record()
    assert state['startedMonotonicNs']==lane.ORIGINAL_START and state['deadlineMonotonicNs']==lane.ORIGINAL_DEADLINE
    result=original_audit(raw,during)
    result.update(continuation=v3.record(),priorPipelineFailed=True,priorCompileFailures=2,fixtureSourceRepairs=2,
        retries=2,searchRetries=0,successfulSearchRepeats=0,reusedFocusedControls=19,newFocusedControls=19,
        scope='Original900s deadline;19 earlier default/branch controls reused through two cfg-child-only test paths. Both compile failures retained; no successful search repeated.')
    return result
old.stage=stage;old.housekeeping=housekeeping;old.audit_run=audit_run
if __name__=='__main__':old.main()
