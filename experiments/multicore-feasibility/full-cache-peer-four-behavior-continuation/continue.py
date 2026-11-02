#!/usr/bin/python3
"""Continue only unstarted work after missing executable bit; original clocks fixed."""
import inspect,os,signal,time
from support import *
import prepare
check();old=c.read(RAW/'pipeline.json');assert old['startedMonotonicNs']==START and old['deadlineMonotonicNs']==DEADLINE
assert old['failure']=="AssertionError(('short4', 1))" and [r['complete'] for r in old['stages']]==[True,True,False]
assert old['remainingDirectChildren']==[] and old['restoredAffinity']==c.H and not Path('/proc/174456').exists()
prep=c.preparation(RAW/'preparation.json');STOP=[]
for n in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(n,lambda number,_f:STOP.append(number))
state=dict(old,complete=False,failure=None,active=None,stages=old['stages'][:2],ownerIdentity=c.ownership.identity(os.getpid()),signals=STOP,nativeCollectionComplete=False,
    originalFailedPipeline=c.bind(RAW/'pipeline.json'),metadataOnlyLauncherRepair=c.bind(REPAIR/'repair.json'),continuationStartedMonotonicNs=time.monotonic_ns())
def save():c.write(REPAIR/'continuation.json',state)
save();environment=c.repeat.environment();environment['ROOK2_BEHAVIOR_DEADLINE_NS']=str(DEADLINE-120*10**9)
def stage(name,argv,cap,audit=False):
    check();begin=time.monotonic_ns();end=min(DEADLINE if audit else DEADLINE-120*10**9,begin+cap*10**9)
    if name=='short4':end=min(end,c.read(SHORT/'lane-start.json')['deadlineMonotonicNs'])
    assert begin<end-8*10**9 and not STOP
    row=dict(name=name,argv=argv,startedMonotonicNs=begin,deadlineMonotonicNs=end,complete=False,failure=None);state['stages'].append(row);state['active']=name;save();owner=c.SINGLE()
    try:
        with (REPAIR/(name+'.stdout')).open('xb') as out,(REPAIR/(name+'.stderr')).open('xb') as err:
            child=owner.launch(argv,out,err,environment);row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
            while not owner.exited(child.pid):assert not STOP and time.monotonic_ns()<end-8*10**9;time.sleep(.05)
            row['wait']=owner.finish_normal();assert row['wait']['exit']==row['wait']['waitStatus']==0,(name,row['wait']['exit'])
        row['complete']=True
    except BaseException as error:row['failure']=repr(error);row['cleanup']=owner.stop(end);raise
    finally:
        owner.close();row.update(endedMonotonicNs=time.monotonic_ns(),stdoutSha256=c.sha(REPAIR/(name+'.stdout')),stderrSha256=c.sha(REPAIR/(name+'.stderr')))
        row['complete'] &= row['endedMonotonicNs']<end and not STOP;save()
    assert row['complete'];print(name+' repaired/continued complete',flush=True)
placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
def house_save():
    house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
    house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()];c.write(REPAIR/'housekeeping.json',house)
try:
    house['applies'].append(placement.apply(set(c.H)));house_save()
    stage('short4',['/usr/bin/python3','-B',str(TOOLS/'short_tail.py')],900)
    # Exact frozen setup body; only resolved short receipt/terminal paths and saved auditor differ.
    source=inspect.getsource(prepare.regular)
    source=source.replace("smoke/'lane-outcome.json'","REPAIR/'short4-outcome.json'").replace("smoke/'independent-reconciliation.json'","REPAIR/'short4-audit.json'")
    source=source.replace("c.read(smoke/row['name']/'terminal.json')","c.read(short_terminal(row['name']))")
    source=source.replace("str(c.HERE/'regular12/reconcile.py')","str(TOOLS/'reconcile_regular.py')")
    namespace=dict(c=c,put=prepare.put,launcher=prepare.launcher,REPAIR=REPAIR,TOOLS=TOOLS,short_terminal=short_terminal)
    exec(compile(source,str(BASE/'prepare.py'),'exec'),namespace)
    plan=namespace['regular'](RAW/'regular12',SHORT,prep['inputSha256'])
    # Bind exact new tools and resolved short records in addition to original failures.
    plan['pins'].update(c.read(REPAIR/'repair.json')['tools'])
    plan['pins'].update({str(REPAIR/n):c.sha(REPAIR/n) for n in ['repair.json','short4-outcome.json','short4-audit.json','short-audit-terminal.json']})
    c.write(RAW/'regular12/plan.json',plan)
    stage('regular12',['/usr/bin/python3','-B',str(TOOLS/'run_regular.py'),str(RAW/'regular12')],1800)
    for mode in [1,3]:stage('short'+str(mode),['/usr/bin/python3','-B',str(BASE/'short/run.py'),str(RAW/f'short{mode}')],900)
    state['nativeCollectionComplete']=True
except BaseException as error:state['failure']=repr(error)
finally:
    try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
    except BaseException as error:house['failure']=repr(error);state['failure']=state['failure'] or repr(error)
    house_save();state['collectionEndedMonotonicNs']=time.monotonic_ns();save()
try:
    assert state['nativeCollectionComplete'] and state['failure'] is None and house['failure'] is None
    stage('saved-audit',['/usr/bin/python3','-B',str(TOOLS/'close.py'),str(RAW),'--output',str(REPAIR/'saved-audit.json'),'--during'],120,True)
    assert c.read(REPAIR/'saved-audit.json')['complete'];state.update(complete=True,active=None)
except BaseException as error:state['failure']=state['failure'] or repr(error)
finally:
    state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=c.ownership.direct_children())
    state['deadlineSatisfied']=state['endedMonotonicNs']<DEADLINE
    state['complete'] &= state['deadlineSatisfied'] and not STOP and not state['remainingDirectChildren'] and state['restoredAffinity']==c.H
    save()
if not state['complete']:raise SystemExit(1)
