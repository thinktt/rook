"""Serial paired KingRE selected-game measurements for two single-process Rook2 images."""
import argparse
from collections import Counter
import ctypes
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
from statistics import median
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(HERE))
from wire import game_wire

SPEC = Path.home() / 'king-spec'
GATE = SPEC / 'conformance/gate-replay'
FIXTURE = GATE / 'accepted-games-v1.json'
RUNNER = GATE / 'run.mjs'
ROOT = Path.home() / 'rook'
TAP = ROOT / 'tools/tap_wire.mjs'
NATIVE = HERE / 'account_native.py'
PYTHON = '/usr/bin/python3'
NODE = '/usr/bin/node'
LOCK = D / 'replay/measure.lock'
STOP = D / 'STOP'
BASELINE = '5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
ARCHIVE = Path.home() / 'rook2-experiments/first-main-cutoff-gameplay-20261020-01/games/wire'
H = [0,1,2,3,4,5,8,9,10,11,12,13]
SIDES = ['control','candidate']
OPTION = '--diagnostic-seed-command'
MIB = 1024 ** 2
LIMITS = dict(search_ms=300000, game_s=2700, total_s=43200, cleanup_s=5, raw=32*MIB,
              comparator=8*MIB, report=4*MIB, native=MIB, tap=4*MIB, pool=8192*MIB)
INVENTORY = dict(games=12, searches=632, families=dict(main=4,openings=4,switching=4))

if not __debug__:
    raise RuntimeError('assertions required')


def ready():
    if STOP.exists():
        raise RuntimeError(f'Stop requested by {STOP}')


def read(path):
    return json.loads(Path(path).read_text())


def put(path, data):
    with Path(path).open('x') as f:
        print(json.dumps(data, indent=2, allow_nan=False), file=f)


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def optional(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def context():
    cgroup = Path('/sys/fs/cgroup') / optional('/proc/self/cgroup').splitlines()[-1].split(':')[-1].lstrip('/')
    topology = Path('/sys/devices/system/cpu')
    return dict(utc=datetime.now(timezone.utc).isoformat(), kernel=list(os.uname()),
                helper_cpus=sorted(os.sched_getaffinity(0)), isolated=optional(topology/'isolated'),
                siblings=optional(topology/'cpu6/topology/thread_siblings_list'),
                frequency_governor=optional(topology/'cpu6/cpufreq/scaling_governor'),
                cpuinfo=optional('/proc/cpuinfo').split('\n\n')[0],
                proc_stat=optional('/proc/stat'),load=optional('/proc/loadavg'),cgroup=str(cgroup),
                limits={k:optional(cgroup/k) for k in ['cpu.max','cpu.stat','memory.max','memory.swap.max','cpuset.cpus.effective']},
                scope='Guest observations. No host exclusivity, dedicated memory, swap policy or PMU claim.')


def snapshot():
    lines=[x for x in Path('/proc/stat').read_text().splitlines() if x.startswith(('cpu6 ','cpu7 '))]
    assert len(lines)==2
    return dict(utc=datetime.now(timezone.utc).isoformat(), load=optional('/proc/loadavg'), cpus=lines)


def schedule(games,warmups,rounds):
    assert type(warmups) is int and warmups>=0 and type(rounds) is int and rounds>0
    result=[]
    for i,g in enumerate(games):
        for j in range(warmups+rounds):
            for key in (SIDES if (i+j)%2==0 else SIDES[::-1]):
                result.append(dict(index=len(result),game=g['id'],key=key,repeat=j,warmup=j<warmups))
    return result


def image_meta(path,pins):
    path=path.resolve(strict=True)
    assert os.access(path,os.X_OK)
    with path.open('rb') as f:
        assert f.read(5)==b'\x7fELF\x02'
    digest=sha(path)
    pins[str(path)]=digest
    base=path.parent
    if (base/'receipt.json').exists():
        receipt=read(base/'receipt.json')
        assert receipt['outcome']=='build-succeeded-with-stable-input-snapshot'
        assert digest==receipt['binary_output']['sha256']
        pins[str(base/'receipt.json')]=sha(base/'receipt.json')
        build='recorded stable build'
    else:
        for name in ['compiler','log','sources']:
            pins[str(base/name)]=sha(base/name)
        for file in [base/'sources',base/'profile.sha']:
            if file.name=='profile.sha' and not file.exists():
                continue
            pins[str(file)]=sha(file)
            source_files=set()
            for line in file.read_text().splitlines():
                expected,name=line.split('  ',1)
                item=base/name
                assert sha(item)==expected,item
                pins[str(item)]=expected
                source_files.add(item)
            if file.name=='sources':
                assert source_files=={base/'Cargo.lock',base/'Cargo.toml',*(p for p in (base/'src').rglob('*') if p.is_file())}
        built=base/'target/x86_64-unknown-linux-gnu/release/rook2'
        assert sha(built)==digest
        pins[str(built)]=digest
        build='local snapshot, source list, compiler, Cargo log and matching target'
    return dict(path=str(path),sha256=digest,bytes=path.stat().st_size,build=build)


def reference(games,pins):
    published={str(SPEC/name):h for h,name in (ln.split('  ',1) for ln in (SPEC/'MANIFEST.sha256').read_text().splitlines())}
    for p in [FIXTURE,RUNNER,GATE/'combine.mjs',GATE/'continuous.mjs',SPEC/'performance/selected-games-protocol.md']:
        assert sha(p)==published[str(p)],p
        pins[str(p)]=published[str(p)]
    assert len(games)==12 and len({g['id'] for g in games})==12
    assert Counter(g['family'] for g in games)==INVENTORY['families']
    assert sum(len(g['plies']) for g in games)==632
    assert read(FIXTURE)['launchOption']==OPTION
    refs={}
    posts=0
    for i,game in enumerate(games):
        d=ARCHIVE/f'{i:02d}'
        r=read(d/'receipt.json')
        assert r['imageBefore']==r['imageAfter']==BASELINE and r['status']==0 and r['error'] is None
        pins[str(d/'receipt.json')]=sha(d/'receipt.json')
        streams={}
        refs[game['id']]={}
        for name in ('stdin','stdout','stderr'):
            f=d/(name+'.raw')
            h=sha(f)
            assert h==r['raw'][name]['sha256']
            pins[str(f)]=h
            refs[game['id']][name]=h
            streams[name]=f.read_bytes().decode('ascii')
        posts+=game_wire(streams,[game])['posts']
    assert posts==5801
    return refs


def dependencies():
    files=[PYTHON,NODE,TAP,NATIVE,HERE/'gamecost.py',HERE/'wire.py',HERE/'run',D/'train',
           SPEC/'MANIFEST.sha256',SPEC/'SOURCE.yaml',ROOT/'release/qualification.json',D/'build']
    assert (SPEC/'SOURCE.yaml').read_text().splitlines()[0]=='version: v2.5.0'
    pins={str(p):sha(p) for p in files}
    assert any(a['sha256']==BASELINE for a in read(ROOT/'release/qualification.json')['artifacts'])
    return pins


def check_pins(m):
    for path,digest in m['pins'].items():
        assert sha(path)==digest,path


def supervisor(image):
    return [PYTHON,str(NATIVE),'--cpu','6','--engine',image['path'],'--known-single-process']


def folder(out,step):
    return out/f"{step['index']:03d}-{step['game']}-{step['key']}-r{step['repeat']}"


def config(d,image,hz):
    return dict(version=1,expectedArgv=supervisor(image)+[OPTION],directory=str(d/'wire'),
                nativeExecutable=image['path'],tickHz=hz,maxRawBytes=LIMITS['raw'])


def command(d,image,game):
    return [NODE,'--import',str(TAP),str(RUNNER),'--fixture',str(FIXTURE),'--game',game['id'],
            '--timeout-ms',str(LIMITS['search_ms']),'--report',str(d/'report.json'),'--',*supervisor(image)]


def size(d):
    return sum(x.stat().st_size for x in d.rglob('*') if x.is_file())


def within_caps(d):
    assert (d/'stdout').stat().st_size+(d/'stderr').stat().st_size<=LIMITS['comparator']
    for name,key in [('report.json','report'),('native.json','native'),('wire/receipt.json','tap')]:
        path=d/name
        assert not path.exists() or path.stat().st_size<=LIMITS[key]
    assert not (d/'wire/failure.json').exists()


def group_alive(pgid):
    try: os.killpg(pgid,0)
    except ProcessLookupError: return False
    return True


def reap():
    ids=[]
    while True:
        try: pid,status=os.waitpid(-1,os.WNOHANG)
        except ChildProcessError: break
        if not pid: break
        ids.append([pid,status])
    return ids


def cleanup(proc):
    start=time.monotonic()
    for sig,seconds in [(signal.SIGTERM,2),(signal.SIGKILL,5)]:
        if group_alive(proc.pid):
            try: os.killpg(proc.pid,sig)
            except ProcessLookupError: pass
        while time.monotonic()-start < seconds:
            if proc.poll() is not None:
                reap()
                if not group_alive(proc.pid):
                    return dict(terminal=True,elapsed_s=time.monotonic()-start)
            time.sleep(.02)
    return dict(terminal=False,elapsed_s=time.monotonic()-start)


def invoke(d,argv,deadline,retained,game=True):
    ready()
    if time.monotonic()>=deadline: raise TimeoutError('aggregate deadline')
    env=dict(PATH='/usr/bin:/bin',LC_ALL='C.UTF-8',HOME=str(Path.home()),TMPDIR=str(d),PYTHONDONTWRITEBYTECODE='1')
    if game:
        env.update(ROOK2_WIRE_TAP_CONFIG=str(d/'tap-config.json'),ROOK2_GAME_RECEIPT=str(d/'native.json'))
    put(d/'launch.json',dict(argv=argv,env=env,before=snapshot()))
    final=dict(success=False,cleanup=None)
    until=min(time.monotonic()+LIMITS['game_s'],deadline)
    with (d/'stdout').open('xb') as out,(d/'stderr').open('xb') as err:
        proc=subprocess.Popen(argv,cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        try:
            final['pgid']=proc.pid
            final['affinity']=sorted(os.sched_getaffinity(proc.pid))
            assert final['affinity']==H
            while proc.poll() is None:
                now=time.monotonic()
                if now>=until: raise TimeoutError(str(d))
                ready()
                within_caps(d)
                assert size(d)+retained <= LIMITS['pool']
                time.sleep(.2)
            ready()
            assert proc.returncode==0 and not group_alive(proc.pid)
            assert not reap(),'unexpected adopted children'
            within_caps(d)
            assert time.monotonic()<until
            assert err.tell()==0
            final['success']=True
        except BaseException:
            final['cleanup']=cleanup(proc)
            raise
        finally:
            put(d/'terminal.json',dict(**final,code=proc.returncode,after=snapshot()))


def validate_boundaries(native,tap,game):
    assert tap['native']['pid']==native['native_pid'] and tap['native']['image']==native['engine']
    last=native['start_monotonic_ns']
    unresolved=0
    for i,(s,ply) in enumerate(zip(tap['searches'],game['plies'],strict=True)):
        assert s['index']==i and s['move']==ply['expected']['move']
        start,end=int(s['startMonotonicNs']),int(s['endMonotonicNs'])
        assert last<start<end<native['reaped_monotonic_ns'] and s['wallNs']==end-start
        last=end
        for point in [s['beforeWrite'],s['afterData']]:
            assert point['available'] and point['lastProcessor']==6
            assert all(point[k]==tap['native'][k] for k in ('pid','image','startTicks'))
        ticks=sum(s['afterData'][k]-s['beforeWrite'][k] for k in ['userTicks','systemTicks'])
        if ticks==0:
            unresolved+=1
            assert s['cpuTicks'] is None and s['cpuSeconds'] is None
            assert s['cpuUnavailableReason']=='unresolved-zero-tick-delta'
        else:
            assert ticks>0 and s['cpuTicks']==ticks and s['cpuSeconds']==ticks/tap['tickHz']
            assert s['cpuUnavailableReason'] is None
    return unresolved


def check_game(out,m,step,game):
    image=m['images'][step['key']]
    d=folder(out,step)
    within_caps(d)
    assert not (d/'stderr').stat().st_size
    launch=read(d/'launch.json')
    assert launch['argv']==command(d,image,game)
    assert launch['env']['ROOK2_GAME_RECEIPT']==str(d/'native.json')
    assert launch['env']['ROOK2_WIRE_TAP_CONFIG']==str(d/'tap-config.json')
    term=read(d/'terminal.json')
    assert term['success'] and term['code']==0 and term['cleanup'] is None and term['affinity']==H
    n=read(d/'native.json')
    assert n['engine']==image['path'] and n['argv']==[image['path'],OPTION]
    assert n['engine_sha256_before']==n['engine_sha256_after']==image['sha256']
    assert n['launcher_sha256']==m['pins'][str(NATIVE)]
    assert n['python_executable_sha256']==m['pins'][PYTHON] and n['python_executable']==PYTHON
    assert n['failure'] is None and n['native_exit_code']==n['native_wait_status']==0
    assert n['exec_error'] is None and not n['supervisor_signals']
    assert n['supervisor_affinity']==n['inherited_supervisor_affinity']==H
    assert n['native_pre_exec']==dict(pid=n['native_pid'],pgid=term['pgid'],affinity=[6])
    assert n['native_post_exec']==dict(path=image['path'],affinity=[6],pgid=term['pgid'],tasks=[str(n['native_pid'])])
    assert n['total_cpu_s']==n['user_cpu_s']+n['system_cpu_s']>0
    assert n['wall_ns']==n['reaped_monotonic_ns']-n['start_monotonic_ns']>0
    report=read(d/'report.json')
    assert report['version']==2 and report['mode']=='independent-games' and report['pass']
    assert not any(report[k] for k in ['completeIndependentGames','completeFocusedReplay','completeGameplayQualification'])
    assert report['fixtureSha256']==m['pins'][str(FIXTURE)] and report['runnerSha256']==m['pins'][str(RUNNER)]
    assert report['command']==supervisor(image) and report['executableSha256']==m['pins'][PYTHON]
    assert report['selectedGameIds']==[game['id']] and report['fixtureInventory']==INVENTORY
    assert report['inventory']==dict(games=1,searches=len(game['plies']),families={k:int(k==game['family']) for k in INVENTORY['families']})
    assert report['games']==[{'id':game['id'],'family':game['family'],'searches':len(game['plies']),'pass':True}]
    assert len(report['processes'])==1
    proc=report['processes'][0]
    assert proc['code']==0 and proc['signal'] is None and not proc['forced']
    assert proc['gameIds']==[game['id']] and proc['family']==game['family']
    assert read(d/'stdout')=={'pass':True,'games':1,'searches':len(game['plies']),'processes':[proc],'reportPath':str(d/'report.json')}
    assert read(d/'tap-config.json')==config(d,image,m['tick_hz'])
    tap=read(d/'wire/receipt.json')
    assert tap['configSha256']==sha(d/'tap-config.json') and tap['tickHz']==m['tick_hz']
    assert tap['launcherPid']==n['supervisor_pid'] and tap['launcherExit']==dict(code=0,signal=None)
    assert tap['failure'] is None and tap['pending'] is None and tap['argv']==supervisor(image)+[OPTION]
    unresolved=validate_boundaries(n,tap,game)
    streams={}
    for name in ('stdin','stdout','stderr'):
        r=tap['raw'][name]
        f=d/'wire'/(name+'.raw')
        assert r['path']==str(f) and sha(f)==r['sha256']==m['wire'][game['id']][name],f
        assert r['observedBytes']==r['bytes']==f.stat().st_size and r['discardedObservedBytes']==0
        streams[name]=f.read_bytes().decode('ascii')
    assert sum(map(len,streams.values()))<=LIMITS['raw']
    counts=game_wire(streams,[game])
    assert proc['outputBytes']==len(streams['stdout'])+len(streams['stderr'])
    assert all(proc[k]==counts[k] for k in ('stdoutRecords','stderrRecords'))
    def busy(s): # user,nice,system,irq,softirq,steal. Excludes idle and iowait.
        x=list(map(int,s.split()[1:]))
        return sum(x[:3]+x[5:8])
    sibling=busy(term['after']['cpus'][1])-busy(launch['before']['cpus'][1])
    return dict(**step,**counts,cpu_s=n['total_cpu_s'],user_s=n['user_cpu_s'],system_s=n['system_cpu_s'],
                wall_ns=n['wall_ns'],native_pid=n['native_pid'],supervisor_pid=n['supervisor_pid'],
                unresolved_search_cpu=unresolved,sibling_busy_ticks=sibling,
                files={str(p.relative_to(d)):sha(p) for p in sorted(d.rglob('*')) if p.is_file()})


def bundles(out,m):
    for key in SIDES:
        for j in range(m['rounds']+m['warmups']):
            refs=[folder(out,s)/'report.json' for s in m['schedule'] if s['key']==key and s['repeat']==j]
            assert len(refs)==12
            d=out/f'combined-{key}-r{j}'
            argv=[NODE,str(GATE/'combine.mjs'),'--report',str(d/'report.json'),*map(str,refs)]
            yield key,d,refs,argv


def verify_bundles(out,m):
    result={}
    for key,d,refs,argv in bundles(out,m):
        ready()
        within_caps(d)
        terminal=read(d/'terminal.json')
        assert terminal['affinity']==H
        assert terminal['success'] and terminal['code']==0 and terminal['cleanup'] is None
        assert read(d/'launch.json')['argv']==argv and not (d/'stderr').stat().st_size
        report=read(d/'report.json')
        assert report==read(d/'stdout') and report['pass'] and report['completeIndependentGames']
        assert not report['completeFocusedReplay'] and not report['completeGameplayQualification']
        assert report['command']==supervisor(m['images'][key]) and report['executableSha256']==m['pins'][PYTHON]
        assert report['fixtureSha256']==m['pins'][str(FIXTURE)] and report['runnerSha256']==m['pins'][str(RUNNER)]
        assert report['inventory']==INVENTORY and report['reportCount']==12
        assert report['reports']==[dict(path=str(p),sha256=sha(p)) for p in refs]
        result[d.name]={f.name:sha(f) for f in d.iterdir() if f.is_file()}
    return result


def summarize(rows,games,rounds):
    def describe(values):
        return dict(samples=values,minimum=min(values),median=median(values),maximum=max(values))
    results={}
    totals={key:{'cpu_s':0,'wall_ns':0} for key in SIDES}
    for g in games:
        game=g['id']
        entry={}
        for key in SIDES:
            samples=[r for r in rows if r['game']==game and r['key']==key and not r['warmup']]
            assert len(samples)==rounds
            entry[key]={k:describe([r[k] for r in samples]) for k in ('cpu_s','wall_ns')}
            for metric in totals[key]:
                totals[key][metric]+=entry[key][metric]['median']
        entry['cpu_ratio']=entry['candidate']['cpu_s']['median']/entry['control']['cpu_s']['median']
        entry['paired_cpu_ratios']=[b/a for a,b in zip(entry['control']['cpu_s']['samples'],entry['candidate']['cpu_s']['samples'],strict=True)]
        results[game]=entry
    cpu_ratio=totals['candidate']['cpu_s']/totals['control']['cpu_s']
    return dict(game_medians=results,sums=totals,cpu_ratio=cpu_ratio,cpu_change_percent=(cpu_ratio-1)*100,
                lower=sum(e['cpu_ratio']<1 for e in results.values()),worst_ratio=max(e['cpu_ratio'] for e in results.values()),
                lifetime_count=len(rows),searches=sum(r['searches'] for r in rows),posts=sum(r['posts'] for r in rows),
                sibling_busy_ticks=sum(r['sibling_busy_ticks'] for r in rows),
                unresolved_search_cpu=sum(r['unresolved_search_cpu'] for r in rows))


def reconcile(out,expected_manifest_sha):
    ready()
    assert not (out/'failure.json').exists()
    m=read(out/'manifest.json')
    assert m['schema']=='rook2-astra-gamecost-v1'
    assert sha(out/'manifest.json')==expected_manifest_sha and not m['plan_only']
    check_pins(m)
    pins=dependencies()
    games=read(FIXTURE)['games']
    assert m['schedule']==schedule(games,m['warmups'],m['rounds'])
    assert m['reference_image_sha256']==BASELINE and reference(games,pins)==m['wire']
    assert m['limits']==LIMITS and m['tick_hz']==os.sysconf('SC_CLK_TCK')
    assert m['native_cpu']==6 and m['helper_cpus']==H and m['lock']==str(LOCK)
    assert m['before']['isolated']==m['before']['siblings']=='6-7' and m['before']['helper_cpus']==H
    for key in SIDES:
        assert image_meta(Path(m['images'][key]['path']),pins)==m['images'][key]
    assert pins==m['pins']
    by_id={g['id']:g for g in games}
    rows=[]
    lines=(out/'runs.jsonl').read_text().splitlines()
    for step,line in zip(m['schedule'],lines,strict=True):
        ready()
        row=check_game(out,m,step,by_id[step['game']])
        assert row==json.loads(line),step
        rows.append(row)
    bundles_hash=verify_bundles(out,m)
    result=summarize(rows,games,m['rounds'])
    assert result['searches']==632*2*(m['warmups']+m['rounds'])
    assert result['posts']==5801*2*(m['warmups']+m['rounds'])
    check_pins(m)
    after=read(out/'after.json')
    assert after['isolated']==after['siblings']=='6-7' and after['helper_cpus']==H
    ready()
    return dict(**result,manifest_sha256=expected_manifest_sha,rows_sha256=sha(out/'runs.jsonl'),
                after_sha256=sha(out/'after.json'),
                combined_sha256=bundles_hash,complete=True,scope=m['scope'])


def run(args):
    ready()
    if args.verify:
        assert not args.plan_only and not any([args.control,args.candidate,args.output])
        out=args.verify.resolve(strict=True)
        stored=read(out/'summary.json')
        assert reconcile(out,stored['manifest_sha256'])==stored
        print('Offline verification passed.')
        return
    assert all([args.control,args.candidate,args.output])
    if not args.plan_only:
        # Keep the open descriptor for the whole live run, including closure.
        # A fresh copy may have no lock file yet. Never replace its inode.
        lock=LOCK.open('a+')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # PR_SET_CHILD_SUBREAPER keeps orphans from an owned group reapable.
        libc=ctypes.CDLL(None,use_errno=True)
        assert libc.prctl(36,1,0,0,0)==0
    out=args.output.resolve()
    before=context()
    assert before['isolated']=='6-7' and before['siblings']=='6-7' and before['helper_cpus']==H
    assert not any(os.environ.get(k) for k in ['LD_PRELOAD','LD_LIBRARY_PATH','NODE_OPTIONS','LLVM_PROFILE_FILE'])
    pins=dependencies()
    games=read(FIXTURE)['games']
    wire=reference(games,pins)
    images={key:image_meta(path,pins) for key,path in zip(SIDES,[args.control,args.candidate],strict=True)}
    steps=schedule(games,args.warmups,args.rounds)
    m=dict(schema='rook2-astra-gamecost-v1',plan_only=args.plan_only,warmups=args.warmups,rounds=args.rounds,images=images,
           schedule=steps,wire=wire,reference_image_sha256=BASELINE,pins=pins,limits=LIMITS,helper_cpus=H,native_cpu=6,
           tick_hz=os.sysconf('SC_CLK_TCK'),lock=str(LOCK),before=before,
           scope='Local paired game-unit wait4 user+system, small pre-exec prefix included. Wall prefork through wait4 return. No reference or full gameplay qualification.')
    ready()
    out.mkdir()
    put(out/'manifest.json',m)
    expected=sha(out/'manifest.json')
    print('manifest',expected,len(steps),'planned lifetimes',flush=True)
    if args.plan_only:
        print('No live runs.')
        return
    by_id={g['id']:g for g in games}
    deadline=time.monotonic()+LIMITS['total_s']
    try:
        for s in steps:
            ready()
            image=images[s['key']]
            g=by_id[s['game']]
            d=folder(out,s)
            assert sha(image['path'])==image['sha256']
            for path in [RUNNER,FIXTURE,TAP,NATIVE]:
                assert sha(path)==pins[str(path)]
            d.mkdir()
            put(d/'tap-config.json',config(d,image,m['tick_hz']))
            print('start',d.name,flush=True)
            invoke(d,command(d,image,g),deadline,size(out))
            row=check_game(out,m,s,g)
            for pid in (row['supervisor_pid'],row['native_pid']):
                assert not Path(f'/proc/{pid}').exists()
            with (out/'runs.jsonl').open('a') as f:
                print(json.dumps(row,allow_nan=False),file=f)
            assert size(out)<=LIMITS['pool']
            print('pass',d.name,'cpu_s',round(row['cpu_s'],6),'sibling_busy_ticks',row['sibling_busy_ticks'],flush=True)
        for _,d,_,argv in bundles(out,m):
            d.mkdir()
            invoke(d,argv,deadline,size(out),game=False)
        put(out/'after.json',context())
        summary=reconcile(out,expected)
        assert size(out)+len(json.dumps(summary,indent=2))+1<=LIMITS['pool']
        assert time.monotonic()<deadline
        ready()
        put(out/'summary.json',summary)
        print(json.dumps({k:v for k,v in summary.items() if k not in ['combined_sha256','game_medians']}),flush=True)
    except BaseException as error:
        put(out/'failure.json',dict(failure=repr(error),traceback=traceback.format_exc(),after=context()))
        raise


def interrupt(sig,_frame):
    raise InterruptedError(sig)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['control','candidate','output']:
        parser.add_argument(name,type=Path,nargs='?')
    parser.add_argument('--warmups',default=1,type=int)
    parser.add_argument('--rounds',default=3,type=int)
    parser.add_argument('--plan-only',action='store_true',help='validate inputs and write a schedule without acquiring lock or running a game')
    parser.add_argument('--verify',type=Path,help='reconcile completed output offline')
    for sig in [signal.SIGHUP,signal.SIGTERM]:
        signal.signal(sig,interrupt)
    run(parser.parse_args())
