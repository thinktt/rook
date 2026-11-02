#!/usr/bin/env python3
"""Fixed10+7 focused tests and one feature-only generic build; no engine run."""
import argparse,ast,importlib.util,json,os,re,shutil,signal,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import focused_build as build
HERE=Path(__file__).resolve().parent
HOUSEKEEPING=HERE.parent/'coarse-pure-salvage/housekeeping.py'
OWNERSHIP=HERE.parent/'four-thread-placement/ownership.py'
sys.path.insert(0,str(OWNERSHIP.parent))
from ownership import SingleLifeOwner,identity,direct_children
STOP=[]
def environment(stack):
    env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','OWNER_SAMPLER_','CARGO_PROFILE_','CARGO_TARGET_')) and k not in
        ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0',PYTHONDONTWRITEBYTECODE='1')
    if stack:env['RUST_MIN_STACK']='16777216'
    return env

def main():
    start=time.monotonic_ns();deadline=start+1200*10**9
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();assert out.parent==Path('/home/legolas/rook2-experiments') and not out.exists()
    initial=sorted(os.sched_getaffinity(0));assert initial==sorted(build.H)
    ready=build.source();crate=Path(ready['sourceRoot']);out.mkdir();(out/'source-before').mkdir();(out/'setup').mkdir()
    for name,digest in ready['sourceAfter'].items():
        dest=out/'source-before'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(crate/name,dest);assert build.sha(dest)==digest
    prior=ready['priorSourceReady']
    paths=[Path(__file__).resolve(),HERE/'focused_build.py',build.OLD,HOUSEKEEPING,OWNERSHIP,build.READY,
        crate/'source.patch',crate/ready['proofDocument'],Path(ready['scopeRepair']['path']),Path(prior['path']),Path(prior['sourcePatch']),
        Path(ready['baselinePreparation']['path']),Path('/usr/bin/rustc'),Path('/usr/bin/cargo'),Path('/usr/bin/python3'),HERE.parent/'tt-prefetch/common.py']
    pins={str(p):build.sha(p) for p in paths}
    for i,path in enumerate(paths):
        if path.suffix in ['.py','.json','.patch','.md']:shutil.copy2(path,out/'setup'/('%02d-'%i+path.name))
    text=(HERE.parent/'tt-prefetch/common.py').read_text();assignment=next(n for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TESTS' for t in n.targets))
    tt=sorted(ast.literal_eval(assignment.value.args[0]));assert len(tt)==7 and len(ready['focused']['expectedTests'])==10
    spec=importlib.util.spec_from_file_location('depth3_housekeeping',HOUSEKEEPING);hk=importlib.util.module_from_spec(spec);spec.loader.exec_module(hk);placement=hk.Placement()
    state=dict(schema='rook2-depth3-packet-focused-v1',complete=False,failure=None,sourceReadySha256=build.READY_SHA,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,ownerIdentity=identity(os.getpid()),inputSha256=pins,
        sourceBefore=ready['sourceAfter'],baseBefore=ready['sourceBefore'],stages=[],signals=STOP,initialAffinity=initial,
        testThreadStackBytes=16777216,buildRustMinStack=None,scope='10 census+7 TT controls then one generic census-only build; no search/profiling/PGO/retry')
    def save():
        temporary=out/'result.pending';temporary.write_text(json.dumps(state,indent=2)+'\n');temporary.replace(out/'result.json')
    save()
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,lambda n,_f:STOP.append(n))
    def run(name,argv,env):
        assert not STOP and build.source()==ready;placement.apply(build.H)
        began=time.monotonic_ns();stop=min(deadline,began+300*10**9)
        row=dict(name=name,argv=argv,cwd=str(crate),startedMonotonicNs=began,deadlineMonotonicNs=stop,rustMinStack=env.get('RUST_MIN_STACK'))
        state['stages'].append(row);save();owner=None
        try:
            owner=SingleLifeOwner()
            with (out/(name+'.stdout')).open('xb') as stdout,(out/(name+'.stderr')).open('xb') as stderr:
                child=owner.launch(argv,stdout,stderr,env);row.update(pid=child.pid,identity=owner.identities[child.pid]);save()
                while not owner.exited(child.pid):
                    assert not STOP and time.monotonic_ns()<stop-8*10**9,'stage stop/deadline with8s cleanup reserve'
                    assert (out/(name+'.stdout')).stat().st_size<=32*1024**2 and (out/(name+'.stderr')).stat().st_size<=32*1024**2,'stage output cap'
                    time.sleep(.05)
                row['wait']=owner.finish_normal();row['exit']=row['wait']['exit'];assert row['exit']==0 and not STOP,(name,row['exit'])
        except BaseException as error:
            row['failure']=repr(error)
            if owner is not None:
                try:row['cleanup']=owner.stop(stop)
                except BaseException as failure:row['cleanupFailure']=repr(failure)
            raise
        finally:
            if owner is not None:
                try:owner.close()
                except BaseException as error:row['ownershipCloseFailure']=repr(error)
            row['endedMonotonicNs']=time.monotonic_ns();row['remainingDirectChildren']=direct_children()
            for stream in ['stdout','stderr']:
                path=out/(name+'.'+stream)
                if path.exists():row[stream+'Sha256']=build.sha(path)
            save()
        assert row['endedMonotonicNs']<stop and not row['remainingDirectChildren'] and 'ownershipCloseFailure' not in row
        assert build.source()==ready
        return row
    try:
        for name,selector,expected in [('depth3-packet','depth3_packet',ready['focused']['expectedTests']),('tt-prefetch','tt_prefetch',tt)]:
            cmd=['/usr/bin/cargo','test','--offline','--locked','--verbose','--features',build.FEATURE,'--lib','--target','x86_64-unknown-linux-gnu',
                '--jobs','4','--target-dir',str(out/'test-target'),'--manifest-path',str(crate/'Cargo.toml'),selector,'--','--test-threads=1']
            row=run(name,cmd,environment(True));text=(out/(name+'.stdout')).read_text();passed=sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))
            assert passed==sorted(expected),(name,passed,expected);assert re.search(r'^test result: ok\. '+str(len(expected))+r' passed; 0 failed; 0 ignored;',text,re.M)
            row['passedTests']=passed;save();print(name+': '+str(len(passed))+' passed',flush=True)
        run('generic-build',['/usr/bin/python3','-B',str(HERE/'focused_build.py'),'--crate',str(crate),'--features',build.FEATURE,'--output',str(out/'candidate-build')],environment(False))
        receipt=build.admit(out/'candidate-build');image=out/'rook2-census';shutil.copy2(receipt['binary'],image);assert build.sha(image)==receipt['binarySha256']
        state.update(image=str(image),imageSha256=build.sha(image),buildReceiptSha256=build.sha(out/'candidate-build/receipt.json'),complete=True)
    except BaseException as error:state.update(failure=repr(error),complete=False)
    finally:
        try:state['housekeepingRestored']=placement.restore();os.sched_setaffinity(0,initial)
        except BaseException as error:state.update(complete=False,restoreFailure=repr(error))
        state['housekeepingApplied']=placement.events
        state['housekeepingOriginals']=[dict(pid=pid,tid=tid,starttime=tick,affinity=mask) for (pid,tid,tick),mask in placement.original.items()]
        state['housekeepingLeaders']=[dict(pid=pid,starttime=tick,affinity=mask) for (pid,tick),mask in placement.leaders.items()]
        state.update(endedMonotonicNs=time.monotonic_ns(),restoredAffinity=sorted(os.sched_getaffinity(0)),remainingDirectChildren=direct_children())
        state['sourceUnchanged']=build.source()==ready;state['inputsUnchanged']=all(build.sha(p)==d for p,d in pins.items())
        state['complete'] &= state['endedMonotonicNs']<deadline and state['sourceUnchanged'] and state['inputsUnchanged'] and not STOP and not state['remainingDirectChildren'] and state['restoredAffinity']==initial
        save()
    print(json.dumps(dict(complete=state['complete'],failure=state['failure'],directory=str(out))),flush=True)
    if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
