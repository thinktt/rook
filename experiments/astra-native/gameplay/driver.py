"""Single-image Rook2 focused replay, adapted from first-main-cutoff-gameplay."""
import argparse, ctypes, fcntl, hashlib, json, os, resource, signal, subprocess, sys, time, traceback
from pathlib import Path

S = Path(__file__).resolve().parent
R = Path.home() / 'rook'
K = Path.home() / 'king-spec/conformance/gate-replay'
REF = R / 'experiments/first-main-cutoff-gameplay'
H = [0,1,2,3,4,5,8,9,10,11,12,13]
PY = '/usr/bin/python3'
NODE = '/usr/bin/node'
TIMEOUT = 1200
LIMIT = 512 * 1024**2
LOCK = S.parent / 'replay/measure.lock'
if not __debug__:
    raise RuntimeError('Assertions required')

def load(p):
    return json.loads(Path(p).read_text())

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def put(p, data):
    with p.open('x') as f:
        print(json.dumps(data,indent=2),file=f)

def ready():
    if (S.parent/'STOP').exists():
        raise RuntimeError('campaign STOP')

def boundary():
    return dict(helperCpus=sorted(os.sched_getaffinity(0)),
                isolated=Path('/sys/devices/system/cpu/isolated').read_text().strip(),
                siblings=Path('/sys/devices/system/cpu/cpu6/topology/thread_siblings_list').read_text().strip(),
                cpuStat=[x for x in Path('/proc/stat').read_text().splitlines() if x.startswith(('cpu6 ','cpu7 '))],
                loadavg=Path('/proc/loadavg').read_text().strip(),
                note='Guest observations only. No guarantee of exclusive host access.')

def prepare(image,B,smoke,plan_only):
    ready()
    assert image.is_file() and os.access(image,os.X_OK)
    with image.open('rb') as f:
        assert f.read(5)==b'\x7fELF\x02','expected 64-bit native ELF'
    identity=sha(image)
    fixture=load(K/'accepted-games-v1.json')
    assert len(fixture['games'])==12 and sum(len(g['plies']) for g in fixture['games'])==632
    assert all(sum(g['family']==family for g in fixture['games'])==4 for family in ['main','openings','switching'])
    original=load(REF/'plan.json')['pins']
    historical=['prepare.py','run.py','capture.mjs','run_wire.py','wire_engine.py','native_launch.py','reconcile.py']
    for name in historical:
        assert sha(REF/name)==original['/home/legolas/rook2/experiments/first-main-cutoff-gameplay/'+name]
    for name in ['capture.mjs','run_wire.py','wire_engine.py']:
        assert sha(S/name)==sha(REF/name)
    checker=R/'tools/check_live.py'
    assert sha(checker)==original['/home/legolas/rook2/tools/check_live.py']
    wire=K.parent/'fixtures/interrupted-sessions-v1.json'
    kit=[K/n for n in ['run.mjs','continuous.mjs','combine.mjs','seed-command-controls.mjs','seed-persistence-controls.mjs',
                        'accepted-games-v1.json','continuous-switching-v1.json','README.md']]+[wire]
    released=K.parents[1]/'MANIFEST.sha256'
    published={str(K.parents[1]/name):h for h,name in (line.split('  ',1) for line in released.read_text().splitlines())}
    for file in kit:
        assert sha(file)==published[str(file)]==original[str(file)],file
    launcher=[PY,str(S/'native_launch.py'),str(image),'--']
    commands={}
    counts={'seed-command-controls':11}
    if not smoke:
        counts.update({'seed-persistence-controls':1,'wire':8,'games':12,'continuous':1})
    B.mkdir()
    configs=[]
    for name,count in counts.items():
        d=B/name
        d.mkdir()
        (d/'native').mkdir()
        if name=='wire':
            commands[name]=[PY,str(S/'run_wire.py'),str(B)]
            continue
        (d/'wire').mkdir()
        script=K/('run.mjs' if name=='games' else name+'.mjs')
        flags=['--report',str(d/'report.json')] if name in ['games','continuous'] else []
        commands[name]=[NODE,'--import',str(S/'capture.mjs'),str(script),*flags,'--',*launcher]
        calls=[launcher+([] if name=='seed-command-controls' and i==10 else ['--diagnostic-seed-command']) for i in range(count)]
        config=d/'tap-config.json'
        put(config,dict(rawRoot=str(d/'wire'),image=str(image),expectedCalls=calls,maxBytes=(40 if name=='games' else 9)*1024**2))
        configs.append(config)
    if not smoke:
        (B/'combine').mkdir()
        (B/'independent').mkdir()
        commands['combine']=[NODE,str(K/'combine.mjs'),'--report',str(B/'combine/report.json'),'--continuous',
                            str(B/'continuous/report.json'),str(B/'games/report.json')]
        commands['independent']=[PY,str(S/'reconcile.py'),str(B)]
    files=[PY,NODE,image,checker,released,K.parents[1]/'SOURCE.yaml',REF/'plan.json',*kit,*configs]
    files.extend(REF/name for name in historical)
    files.extend(S/name for name in ['run','driver.py','capture.mjs','run_wire.py','wire_engine.py','native_launch.py','reconcile.py'])
    assert os.access(S/'wire_engine.py',os.X_OK)
    pins={str(f):sha(f) for f in files}
    plan=dict(schema='rook2-astra-local-gameplay-v1',rawRoot=str(B),repo=str(R),kit=str(K),wireChecker=str(checker),
              wireFixture=str(wire),wireLauncher=str(S/'wire_engine.py'),launcherCommand=launcher,image=str(image),
              imageSha256=identity,imageBytes=image.stat().st_size,helperCpus=H,nativeCpus=[4 if smoke else 6],
              nativeStageOrder=list(counts),stages=commands,selectedNativeLifetimes=sum(counts.values()),
              aggregateLimitSeconds=TIMEOUT,retainedStreamBytes=LIMIT,pins=pins,snapshot=boundary(),uname=list(os.uname()),
              retries=0,optionalSequenceConflict=False,performanceMeasurement=False,smoke=smoke,planOnly=plan_only,
              lock=None if smoke else str(LOCK),scope='No-search seed controls only.' if smoke else
              'Finite behavior only. Native image hash binding, no release/source attribution, timing or full gameplay gate.')
    assert pins[str(image)]==identity and plan['snapshot']['helperCpus']==H
    if not smoke:
        assert plan['snapshot']['siblings']=='6-7' and plan['snapshot']['isolated']=='6-7'
    put(B/'plan.json',plan)
    return plan

def reap():
    rows=[]
    while True:
        try:
            pid,status=os.waitpid(-1,os.WNOHANG)
            if pid==0: break
            rows.append(dict(pid=pid,waitStatus=status))
        except ChildProcessError:
            break
    return rows

def group_exists(pid):
    try: os.killpg(pid,0)
    except ProcessLookupError: return False
    return True

def stage(B,name,command,env,state,deadline):
    ready()
    if time.monotonic()>=deadline: raise TimeoutError(name)
    d=B/name
    with (d/'comparator.stdout').open('xb') as out, (d/'comparator.stderr').open('xb') as err:
        p=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env,start_new_session=True)
        state['ownedGroups'].append(p.pid)
        cleanup=None
        try:
            put(d/'launch.json',dict(pid=p.pid,pgid=p.pid,argv=command,helperAffinity=sorted(os.sched_getaffinity(p.pid))))
            while p.poll() is None:
                ready()
                if time.monotonic()>=deadline: raise TimeoutError(name)
                if out.tell()+err.tell()>8*1024**2: raise RuntimeError('comparator storage cap')
                retained=sum(a.stat().st_size for a in B.rglob('*') if a.suffix=='.raw' or a.name in ['comparator.stdout','comparator.stderr'])
                if retained>LIMIT: raise RuntimeError('raw stream storage cap')
                time.sleep(.2)
            if p.returncode or group_exists(p.pid):
                raise RuntimeError(f'{name} exit {p.returncode} or surviving process')
        except BaseException:
            cleanup={'term':True,'kill':False}
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            try: p.wait(timeout=3)
            except subprocess.TimeoutExpired: pass
            if group_exists(p.pid):
                cleanup['kill']=True
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
            p.wait(timeout=5)
            cleanup['reapedOrphans']=reap()
            raise
        finally:
            terminal=dict(pid=p.pid,returncode=p.returncode,cleanup=cleanup,argv=command)
            put(d/'terminal.json',terminal)
            state['stages'].append(dict(name=name,**terminal))
        print(name,'pass',flush=True)

def verify_smoke(B,plan):
    d=B/'seed-command-controls'
    assert load(d/'comparator.stdout')=={'pass':True,'acceptedAssignments':8,'invalidAssignments':8,
                                         'noValueUnknown':True,'normalModeUnknown':True,'conflictChecked':False}
    assert not (d/'comparator.stderr').read_bytes()
    assert load(d/'wire/launch-count.json')=={'expected':11,'observed':11}
    for i in range(11):
        r=load(d/'wire'/f'{i:02d}'/'receipt.json')
        n=load(d/'native'/f"{r['pid']}.json")
        assert n['pre_exec']['affinity']==[4] and n['failure'] is None
        assert not n.get('post_exec') or n['post_exec']['affinity']==[4]
        assert n['image_sha256_before']==n['image_sha256_after']==plan['imageSha256']
        assert r['status']==n['native_exit_code']==int(1<=i<=8)
        assert r['signal'] is None and r['error'] is None and n['signals']==[]
        for v in r['raw'].values(): assert sha(v['path'])==v['sha256']

def execute(B,plan):
    resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
    libc=ctypes.CDLL(None,use_errno=True)
    assert libc.prctl(36,1,0,0,0)==0
    state=dict(complete=False,failure=None,stages=[],ownedGroups=[],performanceMeasurement=False,planSha256=sha(B/'plan.json'))
    def interrupt(signum,_):
        raise InterruptedError(signum)
    for sig in [signal.SIGHUP,signal.SIGTERM]:
        signal.signal(sig,interrupt)
    started=time.monotonic()
    deadline=started+TIMEOUT
    put(B/'lane-start.json',dict(driverPid=os.getpid(),aggregateLimitSeconds=TIMEOUT,monotonic=started))
    env=dict(PATH='/usr/bin:/bin',TMPDIR=str(B),PYTHONDONTWRITEBYTECODE='1',HOME=str(Path.home()),LC_ALL='C.UTF-8')
    try:
        for name,command in plan['stages'].items():
            local=dict(env)
            if name in plan['nativeStageOrder']:
                local.update(ROOK2_FOCUSED_NATIVE_DIR=str(B/name/'native'),ROOK2_FOCUSED_IMAGE=plan['image'],
                             ROOK2_FOCUSED_NATIVE_CPU=str(plan['nativeCpus'][0]))
                if name!='wire':local['ROOK2_FOCUSED_TAP_CONFIG']=str(B/name/'tap-config.json')
            stage(B,name,command,local,state,deadline)
        if plan['smoke']: verify_smoke(B,plan)
        else: assert load(B/'independent-reconciliation.json')['verified']
        assert sha(B/'plan.json')==state['planSha256']
        for p,h in plan['pins'].items(): assert sha(p)==h,p
        ready()
        state['complete']=True
    except BaseException as error:
        state['failure']=repr(error)
        (B/'lane-error.txt').write_text(traceback.format_exc())
    finally:
        state['orphanWaits']=reap()
        state['allOwnedGroupsTerminal']=not any(group_exists(pid) for pid in state['ownedGroups'])
        state['deadlineSatisfied']=time.monotonic()<deadline
        state['snapshot']=boundary()
        state['complete'] &= state['deadlineSatisfied'] and state['allOwnedGroupsTerminal']
        put(B/'lane-outcome.json',state)
        print(json.dumps({k:v for k,v in state.items() if k not in ('stages','snapshot')}),flush=True)
    return 0 if state['complete'] else 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',type=Path)
    parser.add_argument('output',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--plan-only',action='store_true',help='Preflight all dependencies without starting the engine or acquiring the lock.')
    mode.add_argument('--smoke',action='store_true',help='Only the no-search seed checker on housekeeping CPU4.')
    args=parser.parse_args()
    ready()
    if not args.smoke and not args.plan_only:
        lock=LOCK.open('r+')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    B=args.output.resolve()
    plan=prepare(args.image.resolve(strict=True),B,args.smoke,args.plan_only)
    if args.plan_only:
        print('Preflight OK, no engine launches.')
        return 0
    return execute(B,plan)

if __name__=='__main__':
    sys.exit(main())
