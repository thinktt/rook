#!/usr/bin/python3
"""One exact-image short lane. Native execution requires a reviewed fresh plan."""
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HELPERS=[0,1,8,9,10,11,12,13]
def load(path):return json.loads(Path(path).read_text())
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def put(path,value):
    with Path(path).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def gone(group):
    try:os.killpg(group,0);return False
    except ProcessLookupError:return True
def reap():
    rows=[]
    while True:
        try:
            pid,status=os.waitpid(-1,os.WNOHANG)
            if not pid:break
            rows.append(dict(pid=pid,waitStatus=status))
        except ChildProcessError:break
    return rows
def stop(child):
    record=dict(term=True,kill=False)
    try:os.killpg(child.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:child.wait(timeout=3)
    except subprocess.TimeoutExpired:pass
    if not gone(child.pid):
        record['kill']=True
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    if child.poll() is None:child.wait(timeout=5)
    record['orphanWaits']=reap();return record

def main():
    started=time.monotonic_ns()
    assert len(sys.argv)==2
    base=Path(sys.argv[1]).resolve();plan=load(base/'plan.json')
    deadline=min(started+900*10**9,int(os.environ['ROOK2_BEHAVIOR_DEADLINE_NS']))
    assert plan['schema']=='rook2-paired-influence-behavior-short-v1' and plan['aggregateSeconds']==900
    assert base==Path(plan['rawRoot']) and base.parent.parent==Path('/home/legolas/rook2-experiments')
    assert base.name in ['short1','short3','short4']
    assert plan['helperCpus']==HELPERS and sorted(os.sched_getaffinity(0))==HELPERS
    assert plan['nativeStageOrder']==['continuous','seed-command-controls','seed-persistence-controls','wire']
    assert plan['selectedNativeLifetimes']==21 and plan['gatedSearchLifetimes']==10
    assert plan['threads'] in [1,3,4] and plan['baseOptions']==[f"--threads={plan['threads']}",'--owner-local-inventory','--q-owner-local-inventory']+(['--tt-prefetch'] if plan['threads']>1 else [])
    assert plan['stageSeconds']=={'continuous':300,'seed-command-controls':75,'seed-persistence-controls':120,'wire':300,'independent':90}
    kit=Path('/home/legolas/king-spec/conformance/gate-replay')
    image='/home/legolas/rook2-experiments/paired-influence-own-pgo-20261103-01/rook2-pgo'
    launcher=['/usr/bin/python3',str(HERE/'native_launch.py'),image,*plan['baseOptions'],'--']
    assert plan['image']==image and plan['launcherCommand']==launcher
    expected={}
    for name,script in [('continuous','continuous.mjs'),('seed-command-controls','seed-command-controls.mjs'),
        ('seed-persistence-controls','seed-persistence-controls.mjs')]:
        command=['/usr/bin/node','--import',str(Path('/home/legolas/rook2-multicore/experiments/multicore-feasibility/paired-influence-behavior/capture.mjs')),str(kit/script)]
        if name=='continuous':command += ['--report',str(base/name/'report.json')]
        expected[name]=[*command,'--',*launcher]
    expected['wire']=['/usr/bin/python3',str(HERE/'run_wire.py'),str(base)]
    expected['independent']=['/usr/bin/python3',str(HERE/'reconcile.py'),str(base)]
    assert plan['stages']==expected
    assert not any(os.environ.get(k) for k in ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','NODE_OPTIONS','ROOK2_COLORS_REPORT'])
    assert not any(k.startswith('OWNER_SAMPLER_') for k in os.environ)
    state=dict(schema='rook2-paired-influence-behavior-short-outcome-v1',complete=False,failure=None,
        stages=[],ownedGroups=[],orphanWaits=[],performanceMeasurement=False,retries=0)
    put(base/'lane-start.json',dict(monotonicNs=started,deadlineMonotonicNs=deadline,
        aggregateLimitSeconds=900,driverPid=os.getpid(),planSha256=sha(base/'plan.json'),
        basis='run entry before pin validation/housekeeping; all subsequent gaps, cleanup and independent audit included'))
    placement=None;restored=False;unresolved=set();active=None
    house=dict(helperCpus=HELPERS,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save_house():
        # Single mutable progress receipt; immutable before/after raw lives stay separate.
        temporary=base/'housekeeping.json.pending'
        with temporary.open('x') as stream:json.dump(house,stream,indent=2);stream.write('\n')
        temporary.replace(base/'housekeeping.json')
    def place():
        house['applies'].append(placement.apply(set(HELPERS)))
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in sorted(placement.original.items())]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in sorted(placement.leaders.items())]
        save_house()
    def restore():
        nonlocal restored
        house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        restored=True;save_house()
    def stage(name,environment):
        nonlocal active
        directory=base/name;command=plan['stages'][name]
        begin=time.monotonic_ns();limit=min(deadline,begin+plan['stageSeconds'][name]*10**9)
        assert begin<limit
        code=None;cleanup=None
        with (directory/'comparator.stdout').open('xb') as out,(directory/'comparator.stderr').open('xb') as err:
            active=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=environment,start_new_session=True)
            child=active;state['ownedGroups'].append(child.pid);unresolved.add(child.pid)
            put(directory/'launch.json',dict(pid=child.pid,pgid=child.pid,argv=command,helperAffinity=sorted(os.sched_getaffinity(child.pid))))
            try:
                while child.poll() is None:
                    if time.monotonic_ns()>=limit:raise TimeoutError(name+' original stage/total deadline')
                    if out.tell()+err.tell()>8*1024**2:raise RuntimeError('comparator stream cap')
                    retained=sum(p.stat().st_size for p in base.rglob('*') if p.is_file() and
                        (p.suffix=='.raw' or p.name in ['comparator.stdout','comparator.stderr']))
                    if retained>plan['retainedStreamBytes']:raise RuntimeError('retained stream cap')
                    time.sleep(.05)
                code=child.wait()
            except BaseException:
                cleanup=stop(child);code=child.returncode;raise
            finally:
                terminal=dict(pid=child.pid,returncode=code,cleanup=cleanup,argv=command,
                    startedMonotonicNs=begin,endedMonotonicNs=time.monotonic_ns(),deadlineMonotonicNs=limit)
                put(directory/'terminal.json',terminal);state['stages'].append(dict(name=name,**terminal));active=None
                if gone(child.pid):unresolved.discard(child.pid)
        assert code==0,(name,code)
        assert child.pid not in unresolved,'owned process group survives comparator exit'
        assert time.monotonic_ns()<=limit
        print(json.dumps(dict(stage=name,returncode=code)),flush=True)
    def interrupted(number,_frame):raise InterruptedError('external signal '+str(number))
    try:
        for path,digest in plan['pins'].items():assert sha(path)==digest,path
        assert sha(plan['image'])==plan['imageSha256']=='4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0'
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.prctl(36,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),'cannot become owned-tree subreaper')
        resource.setrlimit(resource.RLIMIT_AS,(plan['memoryPerProcessBytes'],)*2)
        resource.setrlimit(resource.RLIMIT_FSIZE,(plan['perFileBytes'],)*2)
        for number in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(number,interrupted)
        path='/home/legolas/rook2-multicore/experiments/multicore-feasibility/coarse-pure-salvage/housekeeping.py'
        spec=importlib.util.spec_from_file_location('c242_smoke_housekeeping',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);placement=module.Placement()
        environment={**os.environ,'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1'}
        for name in plan['nativeStageOrder']:
            place()
            local={**environment,'ROOK2_FOCUSED_NATIVE_DIR':str(base/name/'native'),
                'ROOK2_FOCUSED_IMAGE':plan['image'],'ROOK2_QUALIFICATION_THREADS':str(plan['threads']),
                'ROOK2_QUALIFICATION_FAST_CONTROL':'1' if name=='seed-command-controls' else '0'}
            if name!='wire':local['ROOK2_FOCUSED_TAP_CONFIG']=str(base/name/'tap-config.json')
            stage(name,local)
        restore()
        stage('independent',environment)
        assert load(base/'independent-reconciliation.json')['verified']
        for path,digest in plan['pins'].items():assert sha(path)==digest,path
        assert time.monotonic_ns()<deadline
        state['complete']=True
    except BaseException as error:
        state['failure']=repr(error)
        with (base/'lane-error.txt').open('x') as stream:stream.write(traceback.format_exc())
    finally:
        if active is not None:
            state['activeCleanup']=stop(active);active=None
        for group in list(unresolved):
            if not gone(group):
                try:os.killpg(group,signal.SIGKILL)
                except ProcessLookupError:pass
        cleanup_deadline=time.monotonic()+5
        while unresolved and time.monotonic()<cleanup_deadline:
            state['orphanWaits']+=reap();unresolved={group for group in unresolved if not gone(group)}
            if unresolved:time.sleep(.05)
        state['allOwnedGroupsTerminal']=not unresolved
        if placement is not None and not restored:
            try:restore()
            except BaseException as error:
                house['failure']=repr(error);state['housekeepingFailure']=repr(error);save_house()
        state['orphanWaits']+=reap()
        state['elapsedForResourceLimitNs']=time.monotonic_ns()-started
        state['deadlineSatisfied']=time.monotonic_ns()<deadline
        state['housekeepingRestored']=restored and house['failure'] is None
        if not (state['deadlineSatisfied'] and state['allOwnedGroupsTerminal'] and state['housekeepingRestored']):
            state['complete']=False
            if state['failure'] is None:state['failure']='terminal resource/group/housekeeping failure'
        put(base/'lane-outcome.json',state)
        print(json.dumps(state),flush=True)
    return 0 if state['complete'] and state['deadlineSatisfied'] and state['allOwnedGroupsTerminal'] and state['housekeepingRestored'] else 1

if __name__=='__main__':raise SystemExit(main())
