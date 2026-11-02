#!/usr/bin/python3
"""Only wire8 and saved audit; retain original short4 start/deadline and13 successes."""
import os,time
from support import *
check();clock=c.read(SHORT/'lane-start.json');deadline=clock['deadlineMonotonicNs'];assert deadline<=DEADLINE
old=c.read(SHORT/'lane-outcome.json');assert not old['complete'] and old['failure']=="AssertionError(('wire', 1))"
assert [r['name'] for r in old['stages']]==['continuous','seed-command-controls','seed-persistence-controls','wire']
assert [r['returncode'] for r in old['stages']]==[0,0,0,1] and c.read(SHORT/'wire/native-pids.json')==[]
WIRE.mkdir();(WIRE/'native').mkdir()
env=c.repeat.environment();env.update(ROOK2_FOCUSED_NATIVE_DIR=str(WIRE/'native'),ROOK2_FOCUSED_IMAGE=str(c.IMAGE),ROOK2_QUALIFICATION_THREADS='4',ROOK2_QUALIFICATION_FAST_CONTROL='0',ROOK2_BEHAVIOR_DEADLINE_NS=str(DEADLINE-120*10**9))
rows=[]
def stage(name,argv,cap,directory):
    check();begin=time.monotonic_ns();end=min(deadline,begin+cap*10**9);assert begin<end-8*10**9
    owner=c.SINGLE();row=dict(pid=None,returncode=None,cleanup=None,argv=argv,startedMonotonicNs=begin,deadlineMonotonicNs=end)
    try:
        with (directory/'comparator.stdout').open('xb') as out,(directory/'comparator.stderr').open('xb') as err:
            child=owner.launch(argv,out,err,env);row['pid']=child.pid
            while not owner.exited(child.pid):assert time.monotonic_ns()<end-8*10**9;time.sleep(.05)
            wait=owner.finish_normal();row['returncode']=wait['exit'];assert wait['exit']==wait['waitStatus']==0,(name,wait['exit'])
        row['ownership']=wait
    except BaseException:
        row['cleanup']=owner.stop(end);raise
    finally:
        owner.close();row['endedMonotonicNs']=time.monotonic_ns();c.write(directory/'terminal.json',row)
    assert row['endedMonotonicNs']<end
    rows.append(dict(name=name,**row));return row
stage('wire',['/usr/bin/python3','-B',str(TOOLS/'run_wire.py'),str(SHORT),str(WIRE)],300,WIRE)
auditdir=REPAIR/'short-audit';auditdir.mkdir();r=stage('independent',['/usr/bin/python3','-B',str(TOOLS/'reconcile_short.py'),str(SHORT)],90,auditdir)
c.write(REPAIR/'short-audit-terminal.json',r)
assert c.read(REPAIR/'short4-audit.json')['verified'] and time.monotonic_ns()<deadline
outcome=dict(old,complete=True,failure=None,stages=old['stages'][:3]+rows,ownedGroups=old['ownedGroups'][:3]+[r['pid'] for r in rows],allOwnedGroupsTerminal=True,deadlineSatisfied=True,housekeepingRestored=True,
    originalFailedOutcome=c.bind(SHORT/'lane-outcome.json'),originalLaneStart=c.bind(SHORT/'lane-start.json'),originalStartMonotonicNs=clock['monotonicNs'],originalDeadlineMonotonicNs=deadline,
    elapsedForResourceLimitNs=time.monotonic_ns()-clock['monotonicNs'],newNativeLives=8,reusedNativeLives=13,metadataOnlyLauncherRepair=c.bind(REPAIR/'repair.json'))
c.write(REPAIR/'short4-outcome.json',outcome)
