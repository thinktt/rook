#!/usr/bin/python3
"""Fixed focused controls, generic build,60 searches+5 idle lives, saved audit."""
import argparse,os,shutil,signal,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
STOP=[]
import life as LIFE
def main():
    start=time.monotonic_ns();p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('run');q.add_argument('--preparation',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    args=p.parse_args();assert sorted(os.sched_getaffinity(0))==c.H
    out=args.output.resolve();assert out.parent==c.RAW and not out.exists()
    if args.action=='prepare':c.write(out,c.prospective());print('Prepared source/tool pins only; native starts0');return
    assert out.name.startswith('full-cache-peer-four-')
    prep=c.preparation(args.preparation);ready=c.source();deadline=start+c.LIMITS['pipelineSeconds']*10**9
    out.mkdir();(out/'lives').mkdir();(out/'source-before').mkdir();(out/'setup').mkdir()
    for name,digest in ready['sourceAfter'].items():
        dest=out/'source-before'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(ready['sourceRoot'])/name,dest);assert c.sha(dest)==digest
    for i,path in enumerate(map(Path,prep['inputSha256'])):
        if path.suffix in ['.py','.mjs','.md','.json','.patch']:shutil.copy2(path,out/'setup'/('%03d-'%i+path.name))
    state=dict(schema='rook2-full-cache-peer-four-pipeline-v1',complete=False,collectionComplete=False,accepted=False,failure=None,
        preparation=str(args.preparation.resolve()),preparationSha256=c.sha(args.preparation),inputSha256=prep['inputSha256'],
        sourceReadySha256=c.READY_SHA,startedMonotonicNs=start,deadlineMonotonicNs=deadline,ownerIdentity=c.ownership.identity(os.getpid()),
        initialAffinity=c.H,signals=STOP,schedule=c.schedule(),options=c.FLAGS,stages=[],runs=[],idle=[],finalAudit=None)
    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,lambda n,_f:STOP.append(n))
    placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save():c.write(out/'result.json',state)
    def save_house():
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()]
        c.write(out/'housekeeping.json',house)
    def apply():house['applies'].append(placement.apply(set(c.H)));save_house()
    def restore():
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);raise
        finally:save_house()
    def stage(name,argv,env,final=False):
        assert not STOP and c.preparation(args.preparation)==prep
        if not final:apply()
        began=time.monotonic_ns();limit=c.LIMITS['auditSeconds'] if final else c.LIMITS['stageSeconds']
        stop=min(deadline,began+limit*10**9)
        if not final:stop=min(stop,deadline-c.LIMITS['auditSeconds']*10**9)
        row=dict(name=name,argv=argv,cwd=os.getcwd(),startedMonotonicNs=began,deadlineMonotonicNs=stop,
            rustMinStack=env.get('RUST_MIN_STACK'),complete=False,failure=None)
        state['stages'].append(row);save();owner=None
        try:
            assert began<stop-c.LIMITS['cleanupSeconds']*10**9 and not STOP
            owner=c.SingleLifeOwner()
            with (out/(name+'.stdout')).open('xb') as stdout,(out/(name+'.stderr')).open('xb') as stderr:
                child=owner.launch(argv,stdout,stderr,env);row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
                while not owner.exited(child.pid):
                    assert not STOP and time.monotonic_ns()<stop-c.LIMITS['cleanupSeconds']*10**9,'stage stop/deadline'
                    assert stdout.tell()<=32*1024**2 and stderr.tell()<=32*1024**2,'stage output cap'
                    time.sleep(.05)
                row['wait']=owner.finish_normal();row['exit']=row['wait']['exit'];assert row['exit']==row['wait']['waitStatus']==0 and not STOP
            row['complete']=True
        except BaseException as error:
            row['failure']=repr(error)
            if owner is not None:
                try:row['cleanup']=owner.stop(stop)
                except BaseException as failure:row['cleanupFailure']=repr(failure)
            raise
        finally:
            if owner is not None:
                try:owner.close()
                except BaseException as error:row.update(complete=False,ownershipCloseFailure=repr(error))
            row['endedMonotonicNs']=time.monotonic_ns();row['remainingDirectChildren']=c.ownership.direct_children()
            for stream in ['stdout','stderr']:
                path=out/(name+'.'+stream)
                if path.exists():row[stream+'Sha256']=c.sha(path)
            row['complete'] &= row['endedMonotonicNs']<stop and not STOP and not row['remainingDirectChildren'];save()
        assert row['complete'] and c.preparation(args.preparation)==prep
        return row
    try:
        for group in prep['focusedGroups']:
            name=group['name'];row=stage(name,c.test_command(out,group),c.environment(True));row['passedTests']=c.passed_tests(out,name,group['expectedTests']);save()
        stage('generic-build',c.build_command(out),c.environment())
        receipt=c.build.admit(out/'candidate-build');image=out/'rook2-candidate';shutil.copy2(receipt['binary'],image)
        assert c.sha(image)==receipt['binarySha256']
        state.update(image=str(image),imageSha256=c.sha(image),buildReceiptSha256=c.sha(out/'candidate-build/receipt.json'));save()
        life=LIFE
        for label in c.schedule():
            assert not STOP and time.monotonic_ns()<deadline-c.LIMITS['auditSeconds']*10**9-c.LIMITS['cleanupSeconds']*10**9
            assert c.preparation(args.preparation)==prep;apply();directory=out/'lives'/c.name_of(label)
            life.run(directory,label,c.variants(image,state['imageSha256'])[label['variant']],deadline-c.LIMITS['auditSeconds']*10**9,prep['inputSha256'],STOP)
            state['runs'].append(dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json')));save()
        for name,cfg in c.variants(image,state['imageSha256']).items():
            assert not STOP and time.monotonic_ns()<deadline-128*10**9
            apply();directory=out/'lives'/('idle-'+name)
            life.idle(directory,name,cfg,deadline-c.LIMITS['auditSeconds']*10**9,prep['inputSha256'],STOP)
            state['idle'].append(dict(variant=name,directory=str(directory),rowSha256=c.sha(directory/'probe.json'),ownershipSha256=c.sha(directory/'ownership.json')));save()
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        try:restore()
        except BaseException as error:state['failure']=state['failure'] or repr(error);state['collectionComplete']=False
        state['collectionEndedMonotonicNs']=time.monotonic_ns();save()
    try:
        assert state['collectionComplete'] and state['failure'] is None and not STOP and house['failure'] is None
        argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(out),'--output',str(out/'audit.json'),'--collection-stage']
        row=stage('saved-audit',argv,c.environment(),True);state['finalAudit']=dict(row)
        assert c.read(out/'audit.json')['complete'];state['complete']=True
    except BaseException as error:state['failure']=state['failure'] or repr(error)
    finally:
        state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=c.ownership.direct_children())
        try:state['inputsUnchanged']=c.preparation(args.preparation)==prep
        except BaseException as error:state['inputsUnchanged']=False;state['failure']=state['failure'] or repr(error)
        state['deadlineSatisfied']=state['endedMonotonicNs']<deadline
        state['complete'] &= state['deadlineSatisfied'] and state['inputsUnchanged'] and not STOP and not state['remainingDirectChildren'] and state['restoredAffinity']==c.H and state['failure'] is None
        state['accepted']=state['complete'];save()
    print('cache-peer screen complete' if state['complete'] else 'cache-peer screen failed: '+str(state['failure']),flush=True)
    if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
