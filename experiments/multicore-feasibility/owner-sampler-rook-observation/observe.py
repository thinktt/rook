#!/usr/bin/python3
"""Fixed six-life whole-owner observation; no engine/source rebuild or hot observer."""
import argparse,importlib.util,json,os,signal,sys,time,types
from pathlib import Path
sys.dont_write_bytecode=True
sys.modules.setdefault('observe',sys.modules[__name__])
HERE=Path(__file__).resolve().parent;FEAS=HERE.parent;RAW=Path('/home/legolas/rook2-experiments')
def module(name,path,binding=None):
    previous=sys.modules.get('common');s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        s.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if previous is None:sys.modules.pop('common',None)
            else:sys.modules['common']=previous
base=module('sampler_frozen_h8',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=base.sha,base.read,base.write,base.bind
H,SPEC,roles,ownership,SingleLifeOwner,housekeeping=base.H,base.SPEC,base.roles,base.ownership,base.SingleLifeOwner,base.housekeeping
IMAGE=RAW/'paired-influence-own-pgo-20261103-01/rook2-pgo';IMAGE_SHA='4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0'
LIBRARY=RAW/'owner-sampler-20261101-01/owner-sampler.so';LIBRARY_SHA='ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786'
ORIGINAL=FEAS/'full-cache-peer-four/collect.py';WAIT=FEAS/'colors-three/account_threads.py';ACCOUNT=HERE/'collector.py';GATE=TAP=base.GATE
SMOKE=RAW/'owner-sampler-10ms-rust-20261103-01/rust-armed-10000/validation.json'
STOP=[]
SCOPE=Path('/home/legolas/agent-memos/imp2-owner-sampler-rook-observation-scope-20261103.md')
PREFLIGHT=dict(path='/home/legolas/rook2-experiments/owner-sampler-rook-preflight-20261103-01.json',sha256='55fad8df7df2e60ea5e16b8ebbf63f70ca9e64990bba346e361595b674a27c84')
OPTIONS=['--threads=4','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
LIMITS=dict(pipelineSeconds=600,collectionSeconds=300,lifeSeconds=60,cleanupSeconds=8,auditSeconds=60)
def clone(fn,**updates):return types.FunctionType(fn.__code__,dict(fn.__globals__,**updates),fn.__name__,fn.__defaults__,fn.__closure__)
_base_placement=clone(base.audit_placement,ACCOUNT=ACCOUNT)
def audit_placement(directory,native,hashes):
    result=_base_placement(directory,native,hashes);v=read(directory/'sampler-env.json');gate=read(directory/'native.json.input-gate.json')
    assert v['pid']==native['native_pid'] and v['image']==native['engine'] and v['argv']==native['argv'] and v['supervisorPid']==native['supervisor_pid']
    assert v['startTicks']==read(directory/'wire/receipt.json')['native']['startTicks']
    assert v['beforeReadyPublication'] and int(read(directory/'native.json.ready')['ready_monotonic_ns'])<=v['observedMonotonicNs']<=int(gate['release_monotonic_ns'])
    return dict(result,samplerEnvironment=bind(directory/'sampler-env.json'))
native_receipt=clone(base.native_receipt,ACCOUNT=ACCOUNT,audit_placement=audit_placement)
audit=types.SimpleNamespace(lifetime=clone(base.audit.lifetime,ACCOUNT=ACCOUNT,native_receipt=native_receipt,TAP=TAP))
supervisor=clone(base.supervisor,ACCOUNT=ACCOUNT);epoch=types.SimpleNamespace(supervisor=supervisor)
def environment(tests=False):
    env=base.environment(tests);assert all(k!='LD_PRELOAD' and not k.startswith('OWNER_SAMPLER_') for k in env);return env
LIFE=module('sampler_frozen_replay',FEAS/'lazy-color-influence-screen/life.py',sys.modules[__name__])
PC=module('sampler_saved_mapping',FEAS/'owner-sampler/control_runner.py')
SCHEDULE=[dict(ordinal=i,case=case,variant=mode,warmup=False,repeat=1) for i,(case,mode) in enumerate([('profile-35','unloaded'),('profile-35','armed'),('profile-08','armed'),('profile-08','unloaded'),('profile-43','unloaded'),('profile-43','armed')])]
UTIL=module('sampler_saved_owned',base.SAVED/'audit.py',sys.modules[__name__])
def dirname(row):return f"{row['ordinal']:02d}-{row['case']}-{row['variant']}"
def pins():
    paths=base.code_paths()+[HERE/n for n in ['observe.py','collector.py','review.py','plan.md','source-ready.json']]+[ORIGINAL,WAIT,IMAGE,LIBRARY,SMOKE,SMOKE.parent.parent/'result.json',SMOKE.parent.parent/'joined-controller-observation.json',SCOPE,FEAS/'owner-sampler/control_runner.py',FEAS/'lazy-color-influence-screen/life.py',SPEC/'replay-oracle.json',SPEC/'replay-check.mjs',SPEC/'workloads.json',Path('/usr/bin/readelf'),Path('/usr/bin/addr2line')]
    if PREFLIGHT is not None:paths.append(Path(PREFLIGHT['path']))
    return {str(p):sha(p) for p in sorted(set(paths))}
def verify(prep):
    assert prep['schedule']==SCHEDULE and prep['limits']==LIMITS and prep['preflight']==PREFLIGHT and PREFLIGHT is not None
    for p,h in prep['inputSha256'].items():assert sha(p)==h,p
    assert sha(IMAGE)==IMAGE_SHA and sha(LIBRARY)==LIBRARY_SHA
    counts={r['id']:len(r['posts']) for r in read(SPEC/'replay-oracle.json')['cases']};assert sum(counts[r['case']] for r in SCHEDULE)==70
    assert sha(PREFLIGHT['path'])==PREFLIGHT['sha256'];v=read(PREFLIGHT['path']);assert v['complete'] and not v['busyUserThreadsObservedOnReservedCpus'] and v['failure'] is None
    assert v['reservedCpus']==[2,4,6,14] and v['selfAffinity']==v['housekeepingCpus']==H and all(v['priorPidsAbsent'].values())
    smoke=read(SMOKE);assert smoke['startup']['interval_ns']==10000000 and smoke['final']['structural_ok'] and smoke['final']['error_bits']==0 and smoke['complete']['ok']
    assert native_receipt.__globals__['HELPERS']==set(H) and _base_placement.__globals__['ACCOUNT']==ACCOUNT and audit.lifetime.__globals__['native_receipt'] is native_receipt

def joined(raw,argv,deadline,seconds=60):
    owner=SingleLifeOwner();record=dict(argv=argv,complete=False,failure=None);end=min(deadline,time.monotonic_ns()+seconds*10**9)
    try:
        with (raw/'review.stdout').open('xb') as out,(raw/'review.stderr').open('xb') as err:
            child=owner.launch(argv,out,err,environment());record['identity']=owner.identities[child.pid]
            while not owner.exited(child.pid):
                assert not STOP and time.monotonic_ns()<end-8*10**9 and out.tell()+err.tell()<=32*1024**2;time.sleep(.02)
            record['wait']=owner.finish_normal();assert record['wait']['exit']==record['wait']['waitStatus']==0
        record['complete']=True
        record['stdout']=bind(raw/'review.stdout');record['stderr']=bind(raw/'review.stderr')
    except BaseException as error:
        record['failure']=repr(error);record['cleanup']=owner.stop(end);raise
    finally:
        try:owner.close()
        except BaseException as error:record.update(complete=False,closeFailure=repr(error))
        record['endedMonotonicNs']=time.monotonic_ns();record['complete'] &= record['endedMonotonicNs']<end and not STOP;write(raw/'review-owner.json',record)
    assert record['complete']

def main():
    start=time.monotonic_ns();p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--output',type=Path,required=True);p.add_argument('--preparation',type=Path);a=p.parse_args()
    assert sorted(os.sched_getaffinity(0))==H and not a.output.exists()
    assert all(k!='LD_PRELOAD' and not k.startswith('OWNER_SAMPLER_') for k in os.environ)
    if a.action=='prepare':
        prep=dict(schedule=SCHEDULE,limits=LIMITS,preflight=PREFLIGHT,inputSha256=pins());verify(prep);write(a.output,prep);return
    prep=read(a.preparation);verify(prep);raw=a.output.resolve();assert raw.parent==RAW;raw.mkdir();deadline=start+600*10**9;collection=start+300*10**9
    state=dict(complete=False,failure=None,start=start,deadline=deadline,collectionDeadline=collection,preparation=bind(a.preparation),owner=ownership.identity(os.getpid()),runs=[],review=None)
    signals=STOP;placement=housekeeping.Placement();house=dict(helperCpus=H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save():write(raw/'result.json',state)
    save()
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,lambda n,_:signals.append(n))
    try:
        for label in SCHEDULE:
            verify(prep);assert not signals and time.monotonic_ns()<collection-8*10**9
            house['applies'].append(placement.apply(set(H)))
            d=raw/dirname(label);variant=dict(path=str(IMAGE),sha256=IMAGE_SHA,budget=4,options=OPTIONS)
            row=LIFE.run(d,label,variant,collection,prep['inputSha256'],signals)
            from review import sampler
            item=dict(label,directory=str(d),row=bind(d/'row.json'),quality=None);state['runs'].append(item);save()
            item['quality']=sampler(d,row);save()
            # Exact35 unloaded+armed replay and sampler quality gate precedes08/43.
            if label['ordinal']==1:state['firstPairPassed']=True;save()
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error);raise
    finally:
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state['failure']=state['failure'] or repr(error)
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()];house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()];write(raw/'housekeeping.json',house);save()
    try:
        assert state.get('collectionComplete') and time.monotonic_ns()<collection and house['failure'] is None
        for phase,seconds in [('map',85),('saved',60)]:
            d=raw/phase;d.mkdir();joined(d,['/usr/bin/python3','-B',str(HERE/'review.py'),str(raw),'--'+phase],deadline-8*10**9,seconds)
        assert read(raw/'validation.json')['complete'];state['analysisComplete']=True
    except BaseException as error:
        state['failure']=state['failure'] or repr(error);raise
    finally:
        state.update(ended=time.monotonic_ns(),remainingDirectChildren=ownership.direct_children(),restoredAffinity=sorted(os.sched_getaffinity(0)))
        state['complete']=bool(state.get('analysisComplete') and state['failure'] is None and not signals and state['ended']<deadline and not state['remainingDirectChildren'] and state['restoredAffinity']==H)
        save()
    assert state['complete']
if __name__=='__main__':main()
