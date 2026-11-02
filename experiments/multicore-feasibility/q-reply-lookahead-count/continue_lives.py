#!/usr/bin/python3
"""Fixed import repair: reuse completed controls/build, run only unstarted lives."""
import argparse,os,shutil,signal,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'repair-03'))
import common as c
PRIOR=c.RAW/'q-reply-lookahead-counts-20261102-04'
PRIOR_PREP=c.RAW/'q-reply-lookahead-preparation-20261102-04.json'
PRIOR_SHA='6044a6227c410001436b1f61bc46c1aa8a2732af2e5df74e5401862f090ab6ee'
def prior():
    assert c.sha(PRIOR/'result.json')==PRIOR_SHA
    v=c.read(PRIOR/'result.json');prep=c.preparation(PRIOR_PREP)
    assert v['failure']=='''ModuleNotFoundError("No module named 'collector_common'")''' and not v['complete'] and not v['collectionComplete']
    assert v['runs']==[] and [s['name'] for s in v['stages']]==['q-reply-lookahead','tt-prefetch','generic-build']
    assert all(s['complete'] and s['exit']==0 and s['failure'] is None for s in v['stages'])
    assert v['inputsUnchanged'] and v['restoredAffinity']==c.H and v['remainingDirectChildren']==[] and not v['signals']
    assert v['startedMonotonicNs']==64479698899778 and v['deadlineMonotonicNs']==65379698899778 and v['endedMonotonicNs']<v['deadlineMonotonicNs']
    b=c.build.admit(PRIOR/'candidate-build');assert c.sha(v['image'])==v['imageSha256']==b['binarySha256']
    return v,prep
def inputs():
    v,p=prior();paths=[HERE/n for n in ['continue_lives.py','continue_audit.py','continuation-plan.md']]
    paths += [PRIOR/n for n in ['result.json','plan.json','housekeeping.json','candidate-build/receipt.json','candidate-build/stdout','candidate-build/stderr','rook2-census']]
    paths += [PRIOR/(s['name']+'.'+stream) for s in v['stages'] for stream in ['stdout','stderr']]
    paths += [PRIOR_PREP]
    return dict(p['inputSha256'],**{str(p):c.sha(p) for p in paths})
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    assert sorted(os.sched_getaffinity(0))==c.H
    previous,prep=prior();pins=inputs();out=args.output.resolve();assert out.parent==c.RAW and not out.exists();out.mkdir();(out/'lives').mkdir()
    start=time.monotonic_ns();deadline=previous['deadlineMonotonicNs'];stop=[]
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,lambda n,_f:stop.append(n))
    state=dict(schema='rook2-q-reply-lookahead-lives-continuation-v1',complete=False,collectionComplete=False,failure=None,prior=str(PRIOR),priorResultSha256=PRIOR_SHA,
        originalStartedMonotonicNs=previous['startedMonotonicNs'],startedMonotonicNs=start,deadlineMonotonicNs=deadline,inputSha256=pins,signals=stop,runs=[],finalAudit=None,
        image=previous['image'],imageSha256=previous['imageSha256'],schedule=c.schedule(),ownerIdentity=c.ownership.identity(os.getpid()))
    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)
    placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save():c.write(out/'result.json',state)
    def save_house():
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()];c.write(out/'housekeeping.json',house)
    try:
        # The unchanged module's absolute import must resolve BEFORE module exec.
        sys.modules['collector_common']=c
        life=c.load('q_reply_remaining_fixed_lives',c.FEAS/'depth3-packet-census/collector_life.py');assert life.c is c
        for label in c.schedule():
            assert not stop and time.monotonic_ns()<deadline-128*10**9 and inputs()==pins
            house['applies'].append(placement.apply(set(c.H)));save_house();directory=out/'lives'/c.name_of(label)
            life.run(directory,label,dict(path=state['image'],sha256=state['imageSha256']),deadline-120*10**9,prep['inputSha256'],stop)
            state['runs'].append(dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json')));save()
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state['collectionComplete']=False
        save_house();state['collectionEndedMonotonicNs']=time.monotonic_ns();save()
    owner=None
    try:
        assert state['collectionComplete'] and state['failure'] is None and house['failure'] is None and not stop
        argv=['/usr/bin/python3','-B',str(HERE/'continue_audit.py'),str(out),'--output',str(out/'audit.json'),'--collection-stage']
        began=time.monotonic_ns();end=min(deadline,began+120*10**9);row=dict(argv=argv,complete=False,failure=None,startedMonotonicNs=began,deadlineMonotonicNs=end)
        state['finalAudit']=row;save();owner=c.SingleLifeOwner()
        with (out/'audit.stdout').open('xb') as stdout,(out/'audit.stderr').open('xb') as stderr:
            child=owner.launch(argv,stdout,stderr,c.environment());row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
            while not owner.exited(child.pid):
                assert not stop and time.monotonic_ns()<end-8*10**9 and stdout.tell()<=32*1024**2 and stderr.tell()<=32*1024**2
                time.sleep(.05)
            row['wait']=owner.finish_normal();assert row['wait']['exit']==row['wait']['waitStatus']==0
        row['complete']=True
    except BaseException as error:
        state['failure']=state['failure'] or repr(error)
        if state['finalAudit'] is not None:state['finalAudit']['failure']=repr(error)
        if owner is not None:
            try:state['finalAudit']['cleanup']=owner.stop(deadline)
            except BaseException as failure:state['finalAudit']['cleanupFailure']=repr(failure)
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as error:state['failure']=state['failure'] or repr(error)
        if state['finalAudit'] is not None:
            state['finalAudit']['endedMonotonicNs']=time.monotonic_ns()
            for stream in ['stdout','stderr']:state['finalAudit'][stream+'Sha256']=c.sha(out/('audit.'+stream))
        state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=c.ownership.direct_children())
        state['inputsUnchanged']=inputs()==pins
        state['complete']=state['collectionComplete'] and state['failure'] is None and state['finalAudit']['complete'] and state['endedMonotonicNs']<deadline and state['inputsUnchanged'] and not stop and not state['remainingDirectChildren'] and state['restoredAffinity']==c.H;save()
    print('continuation complete' if state['complete'] else 'continuation failed: '+str(state['failure']),flush=True)
    if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
