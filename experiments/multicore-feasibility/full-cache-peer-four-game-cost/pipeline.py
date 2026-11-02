#!/usr/bin/python3
"""Fixed24 paired complete-game lives and saved audit; no build/train."""
import argparse,os,signal,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
import life
STOP=[]
def main():
    start=time.monotonic_ns();p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('run');q.add_argument('--preparation',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    args=p.parse_args();assert sorted(os.sched_getaffinity(0))==c.H
    out=args.output.resolve();assert out.parent==c.RAW and not out.exists()
    if args.action=='prepare':c.write(out,c.prospective());print('Paired-game preparation; engine starts0');return
    prep=c.preparation(args.preparation);assert out.name.startswith('full-cache-peer-four-game-cost-')
    deadline=start+c.LIMITS['pipelineSeconds']*10**9;out.mkdir();(out/'lives').mkdir()
    state=dict(schema='rook2-full-cache-peer-four-game-cost-pipeline-v1',complete=False,accepted=False,collectionComplete=False,failure=None,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,preparation=str(args.preparation.resolve()),preparationSha256=c.sha(args.preparation),
        inputSha256=prep['inputSha256'],ownerIdentity=c.ownership.identity(os.getpid()),initialAffinity=c.H,signals=STOP,
        schedule=prep['schedule'],variants=prep['variants'],priorEvidence=prep['admission'],clocksAreSeparate=True,runs=[],combines=[],finalAudit=None)
    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,lambda n,_f:STOP.append(n))
    placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save():c.write(out/'result.json',state)
    def save_house():
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()];c.write(out/'housekeeping.json',house)
    def apply():house['applies'].append(placement.apply(set(c.H)));save_house()
    def before_life():
        assert not STOP and time.monotonic_ns()<deadline-(c.LIMITS['auditSeconds']+c.LIMITS['cleanupSeconds'])*10**9
        assert c.preparation(args.preparation)==prep;apply()
    try:
        for label in prep['schedule']:
            before_life();directory=out/'lives'/c.name_of(label)
            life.run(directory,label,prep['variants'][label['variant']],deadline-c.LIMITS['auditSeconds']*10**9,prep['inputSha256'],STOP)
            state['runs'].append(dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json')));save()
        for name in c.NAMES:
            cfg=prep['variants'][name];reports=[out/'lives'/c.name_of(step)/'game/report.json' for step in prep['schedule'] if step['variant']==name]
            command=['/usr/bin/node',str(c.KIT/'combine.mjs'),'--report',str(out/('combined-'+name+'.json')),*map(str,reports)]
            begin=time.monotonic_ns();end=min(deadline-c.LIMITS['auditSeconds']*10**9,begin+c.LIMITS['combineSeconds']*10**9)
            assert begin<end-c.LIMITS['cleanupSeconds']*10**9 and not STOP
            owner=c.SingleLifeOwner();row=dict(variant=name,argv=command,startedMonotonicNs=begin,deadlineMonotonicNs=end,complete=False,failure=None);state['combines'].append(row);save()
            try:
                with (out/('combine-'+name+'.stdout')).open('xb') as stdout,(out/('combine-'+name+'.stderr')).open('xb') as stderr:
                    child=owner.launch(command,stdout,stderr,c.environment());row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
                    while not owner.exited(child.pid):
                        assert not STOP and time.monotonic_ns()<end-c.LIMITS['cleanupSeconds']*10**9
                        assert stdout.tell()+stderr.tell()<=8*1024**2;time.sleep(.05)
                    row['wait']=owner.finish_normal();assert row['wait']['exit']==row['wait']['waitStatus']==0
                row['complete']=True
            except BaseException as error:
                row['failure']=repr(error);row['cleanup']=owner.stop(end);raise
            finally:
                owner.close();row.update(endedMonotonicNs=time.monotonic_ns(),stdoutSha256=c.sha(out/('combine-'+name+'.stdout')),stderrSha256=c.sha(out/('combine-'+name+'.stderr')));save()
            assert row['complete'] and row['endedMonotonicNs']<end
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state['failure']=state['failure'] or repr(error);state['collectionComplete']=False
        save_house();state['collectionEndedMonotonicNs']=time.monotonic_ns();save()
    owner=None
    try:
        assert state['collectionComplete'] and state['failure'] is None and not STOP and house['failure'] is None
        assert c.preparation(args.preparation)==prep
        argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(out),'--output',str(out/'audit.json'),'--collection-stage']
        began=time.monotonic_ns();stop=min(deadline,began+c.LIMITS['auditSeconds']*10**9)
        row=dict(argv=argv,startedMonotonicNs=began,deadlineMonotonicNs=stop,complete=False,failure=None)
        state['finalAudit']=row;save();owner=c.SingleLifeOwner()
        with (out/'audit.stdout').open('xb') as stdout,(out/'audit.stderr').open('xb') as stderr:
            assert began<stop-c.LIMITS['cleanupSeconds']*10**9 and not STOP
            child=owner.launch(argv,stdout,stderr,c.environment());row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
            while not owner.exited(child.pid):
                assert not STOP and time.monotonic_ns()<stop-c.LIMITS['cleanupSeconds']*10**9
                assert stdout.tell()<=32*1024**2 and stderr.tell()<=32*1024**2;time.sleep(.05)
            row['wait']=owner.finish_normal();assert row['wait']['exit']==row['wait']['waitStatus']==0
        row['complete']=True
    except BaseException as error:
        state['failure']=state['failure'] or repr(error)
        if state['finalAudit'] is not None:state['finalAudit']['failure']=repr(error)
        if owner is not None:
            try:state['finalAudit']['cleanup']=owner.stop(deadline)
            except BaseException as error:state['finalAudit']['cleanupFailure']=repr(error)
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as error:state['failure']=state['failure'] or repr(error)
        if state['finalAudit'] is not None:
            row=state['finalAudit'];row['endedMonotonicNs']=time.monotonic_ns()
            for stream in ['stdout','stderr']:
                path=out/('audit.'+stream)
                if path.exists():row[stream+'Sha256']=c.sha(path)
        state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=c.ownership.direct_children())
        try:state['inputsUnchanged']=c.preparation(args.preparation)==prep
        except BaseException as error:state['inputsUnchanged']=False;state['failure']=state['failure'] or repr(error)
        state['deadlineSatisfied']=state['endedMonotonicNs']<deadline
        state['complete']=state['collectionComplete'] and state['failure'] is None and state['finalAudit'] is not None and state['finalAudit']['complete'] and state['deadlineSatisfied'] and state['inputsUnchanged'] and not STOP and not state['remainingDirectChildren'] and state['restoredAffinity']==c.H
        state['accepted']=state['complete'];save()
    print('paired games complete' if state['complete'] else 'paired games failed: '+str(state['failure']),flush=True)
    if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
