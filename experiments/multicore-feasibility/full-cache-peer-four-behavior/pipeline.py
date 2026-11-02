#!/usr/bin/python3
"""One serialized4200s behavioral lane; no ordinary rebuild or native retry."""
import argparse,os,signal,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
import prepare
STOP=[]
def main():
    start=time.monotonic_ns();p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);args=p.parse_args();raw=args.raw.resolve()
    assert raw.parent==c.RAW and raw.name.startswith('full-cache-peer-four-behavior-') and not (raw/'pipeline.json').exists()
    assert sorted(os.sched_getaffinity(0))==c.H
    prep=c.preparation(raw/'preparation.json');setup=c.read(raw/'setup.json');deadline=start+c.SECONDS*10**9
    assert setup['preparation']==c.bind(raw/'preparation.json') and setup['aggregateSeconds']==c.SECONDS
    state=dict(schema='rook2-full-cache-peer-four-behavior-pipeline-v1',complete=False,failure=None,active=None,stages=[],signals=STOP,
        ownerIdentity=c.ownership.identity(os.getpid()),startedMonotonicNs=start,deadlineMonotonicNs=deadline,
        preparation=c.bind(raw/'preparation.json'),inputSha256=prep['inputSha256'],nativeCollectionComplete=False,
        ordinaryLifetimes=106,mandatoryNativeLifetimes=prep['mandatoryNativeLifetimes'],performanceMeasurement=False,retries=0)
    def save():c.write(raw/'pipeline.json',state)
    save()
    for n in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(n,lambda number,_f:STOP.append(number))
    environment=c.repeat.environment();environment['ROOK2_BEHAVIOR_DEADLINE_NS']=str(deadline-120*10**9)
    owner=None
    def stage(name,argv,cap,audit=False):
        nonlocal owner
        assert not STOP and c.preparation(raw/'preparation.json')==prep
        begin=time.monotonic_ns();end=min(deadline if audit else deadline-120*10**9,begin+cap*10**9)
        assert begin<end-8*10**9
        row=dict(name=name,argv=argv,startedMonotonicNs=begin,deadlineMonotonicNs=end,complete=False,failure=None)
        state['stages'].append(row);state['active']=name;save();owner=c.SINGLE()
        try:
            with (raw/(name+'.stdout')).open('xb') as out,(raw/(name+'.stderr')).open('xb') as err:
                child=owner.launch(argv,out,err,environment);row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
                while not owner.exited(child.pid):
                    assert not STOP and time.monotonic_ns()<end-8*10**9,'stage stop/deadline'
                    assert out.tell()+err.tell()<=512*1024**2;time.sleep(.05)
                row['wait']=owner.finish_normal();assert row['wait']['exit']==row['wait']['waitStatus']==0,(name,row['wait']['exit'])
            row['complete']=True
        except BaseException as error:
            row['failure']=repr(error);row['cleanup']=owner.stop(end);raise
        finally:
            owner.close();owner=None;row.update(endedMonotonicNs=time.monotonic_ns(),stdoutSha256=c.sha(raw/(name+'.stdout')),stderrSha256=c.sha(raw/(name+'.stderr')))
            row['complete'] &= row['endedMonotonicNs']<end and not STOP;save()
        assert row['complete'] and c.preparation(raw/'preparation.json')==prep
        print(name+' complete',flush=True)
    placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def house_save():
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()];c.write(raw/'housekeeping.json',house)
    try:
        house['applies'].append(placement.apply(set(c.H)));house_save()
        stage('configuration',['/usr/bin/python3','-B',str(c.HERE/'configuration.py'),'--engine',str(c.IMAGE),'--output',str(raw/'configuration')],450)
        stage('mandatory',['/usr/bin/python3','-B',str(c.HERE/'mandatory/run_lane.py'),str(raw/'mandatory')],1850)
        stage('short4',['/usr/bin/python3','-B',str(c.HERE/'short/run.py'),str(raw/'short4')],900)
        prepare.regular(raw/'regular12',raw/'short4',prep['inputSha256'])
        stage('regular12',['/usr/bin/python3','-B',str(c.HERE/'regular12/run.py'),str(raw/'regular12')],1800)
        for mode in [1,3]:stage('short'+str(mode),['/usr/bin/python3','-B',str(c.HERE/'short/run.py'),str(raw/f'short{mode}')],900)
        state['nativeCollectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        if owner is not None:
            try:state['emergencyCleanup']=owner.stop(deadline);owner.close()
            except BaseException as error:state['ownershipFailure']=repr(error)
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state['failure']=state['failure'] or repr(error)
        house_save();state['collectionEndedMonotonicNs']=time.monotonic_ns();save()
    try:
        assert state['nativeCollectionComplete'] and state['failure'] is None and house['failure'] is None
        stage('saved-audit',['/usr/bin/python3','-B',str(c.HERE/'close.py'),str(raw),'--output',str(raw/'saved-audit.json'),'--during'],120,True)
        assert c.read(raw/'saved-audit.json')['complete']
        state.update(complete=True,active=None)
    except BaseException as error:state['failure']=state['failure'] or repr(error)
    finally:
        state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=c.ownership.direct_children())
        state['deadlineSatisfied']=state['endedMonotonicNs']<deadline
        state['complete'] &= state['deadlineSatisfied'] and not STOP and not state['remainingDirectChildren'] and state['restoredAffinity']==c.H and c.preparation(raw/'preparation.json')==prep
        save()
    if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
