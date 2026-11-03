#!/usr/bin/python3
"""Guarded source-only adapters, fixed schedule and existing-metric rejection fixtures."""
import ast,json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(ch in mode for ch in 'wax+'))
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden source-only operation: '+event)
sys.addaudithook(guard)
import common as c
import pipeline,audit,life
assert pipeline.c is audit.c is life.c is c and pipeline.life is life
c.context_checks()
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective(require_final=False)
assert p['limits']==dict(pipelineSeconds=900,collectionSeconds=650,lifeSeconds=180,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
assert (p['searchLives'],p['warmups'],p['measuredLives'],p['idleLives'],p['nativeLives'])==(126,18,108,6,132)
assert all(cfg['options']==['--threads='+str(cfg['budget']),*c.FLAGS]+(['--tt-prefetch'] if cfg['budget']==4 else []) for cfg in c.variants().values())
# Pure inherited-owner deadline arithmetic: early, >RUN380, and collection-clipped.
run_start=10**12;collection_deadline=run_start+c.LIMITS['collectionSeconds']*10**9
owned_limits=c.UTIL.owned.__globals__['c'].LIMITS
for offset in [1,381,500]:
    life_start=run_start+offset*10**9
    actual_limit=min(collection_deadline,life_start+c.LIMITS['lifeSeconds']*10**9)
    adapter_deadline=collection_deadline+c.LIMITS['auditSeconds']*10**9
    assert min(adapter_deadline-owned_limits['auditSeconds']*10**9,life_start+owned_limits['lifeSeconds']*10**9)==actual_limit
    if offset>380:assert min(collection_deadline-owned_limits['auditSeconds']*10**9,life_start+owned_limits['lifeSeconds']*10**9)!=actual_limit
# Existing H8 native receipt/role/oracle parsers against retained saved1/4 lives.
saved=c.RAW/'full-cache-peer-four-measurement-20261102-01';state=c.read(saved/'result.json');positive=None
for name in ['new1','new4']:
    item=next(r for r in state['runs'] if r['variant']==name);directory=c.Path(item['directory']);row=c.read(directory/'row.json');cfg=state['variants'][name]
    native,count=c.measure.audit.lifetime(directory,row,{k:item[k] for k in ['case','variant','warmup','repeat']},c.Path(cfg['path']),cfg['budget'],cfg['options'],state['inputSha256'])
    assert row['placement']==c.measure.audit_placement(directory,native,state['inputSha256'])
    if name=='new1':positive=row
labels=c.schedule();rows=[dict(positive) for _ in labels]
checks=[c.guard_record(label,row) for label,row in zip(labels,rows) if c.variants()[label['variant']]['budget']==1]
assert len(checks)==63 and all(x['accepted'] for x in checks)
assert c.reparse_guards({'environmentGuards':checks},rows)==checks
# Actual saved contaminated metric and precise boundary/missing/invalid guards reject.
prior=c.read(c.RAW/'lazy-color-influence-screen-20261102-01/terminal-audit.json')
negative=next(r for r in prior['rows'] if r['variant']=='old1');label=next(x for x in labels if x['variant']=='old1')
assert not c.guard_record(label,negative)['accepted']
badrows=list(rows);badrows[0]=negative
badchecks=[c.guard_record(label,row) for label,row in zip(labels,badrows) if c.variants()[label['variant']]['budget']==1]
try:c.reparse_guards({'environmentGuards':badchecks},badrows)
except AssertionError:pass
else:raise AssertionError('negative saved guard accepted')
for value in [.799999,.80,.800001]:
    assert c.guard_record(label,dict(positive,wholeWallNs=10**9,wholeCpuSeconds=value))['accepted']==(value>=.80)
for row in [dict(positive,wholeWallNs=0),dict(positive,wholeCpuSeconds=float('nan')),dict(positive,wholeCpuSeconds=float('inf'))]:
    try:c.guard_record(label,row)
    except AssertionError:pass
    else:raise AssertionError('invalid guard metric accepted')
try:c.reparse_guards({'environmentGuards':checks[:-1]},rows)
except AssertionError:pass
else:raise AssertionError('missing guard accepted')
assert all(audit.dist([4,1,3,2])[k]==v for k,v in [('median',2.5),('min',1),('max',4)])
# Only the one allowlisted study key is decoded; missing/duplicate/invalid reject.
for value in ['0','1']:
    assert c.selected_environment(b'UNRELATED=ignored\0'+(c.ENV_KEY+'='+value).encode()+b'\0')==value
for data in [b'',(c.ENV_KEY+'=2\0').encode(),(c.ENV_KEY+'=0\0'+c.ENV_KEY+'=1\0').encode()]:
    try:c.selected_environment(data)
    except (AssertionError,UnicodeDecodeError):pass
    else:raise AssertionError('invalid selected environment accepted')
assert c.ENV_KEY not in c.environment()
for name,cfg in c.variants().items():assert cfg['nativeEnvironment']=={c.ENV_KEY:'1' if name.startswith('on') else '0'}
assert len(c.schedule())==126 and p['orderedPosts']==c.ordered_posts()==1470
assert all(audit.dist([6,2,4,1,5,3])[k]==v for k,v in [('median',3.5),('min',1),('max',6)])
# Exact search owner/comparator body from BMI screen, only expected-argv binding added.
old=(c.FEAS/'bmi1-influence-screen/life.py').read_text();expected=old[old.index('def run('):]
expected=expected.replace("nativeExecutable=str(image),nativeEnvironmentExpected=variant['nativeEnvironment']", "nativeExecutable=str(image),nativeArgvExpected=[str(image),*options,*mode],nativeEnvironmentExpected=variant['nativeEnvironment']")
actual=(c.HERE/'life.py').read_text();assert actual[actual.index('def run('):actual.index('class IdleOwner')].strip()==expected.strip()
# Exact paired idle handshake/ownership, only selected env injection/witness added.
old=(c.FEAS/'paired-influence-screen/life.py').read_text();expected=old[old.index('class IdleOwner'):]
expected=expected.replace('    env=c.environment()\n',"    env=c.environment();env.update(variant['nativeEnvironment'])\n")
expected=expected.replace("            release=time.monotonic_ns();sent=b'cm_parm\\n'", "            native_environment=c.capture_native_environment(ready['native_pid'],child.pid,variant['nativeEnvironment'],[str(image),*variant['options']]);assert native_environment['image']==str(image)\n            release=time.monotonic_ns();sent=b'cm_parm\\n'")
expected=expected.replace('release_monotonic_ns=str(release),first_write_bytes','release_monotonic_ns=str(release),native_environment=native_environment,first_write_bytes')
assert actual[actual.index('class IdleOwner'):]==expected
assert p['pendingFinalInputs']==['exclusivePreflight'] or not p['pendingFinalInputs']
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),searchLives=126,idleLives=6,nativeLives=132,orderedPosts=1470,mode1Guards=63,
    pendingFinalInputs=p['pendingFinalInputs'],actualH8LookupContexts=True,clonedLookupGlobals=True,savedNativeBudgetsVerified=[1,4],nativeEnvironmentKey=c.ENV_KEY,
    fullSixSlotMeasuredBalance=True,sixSampleMedianVerified=True,guardPositiveNegativeBoundaryInvalidMissing=True,ownedDeadlineAdapterEarlyAndClipped=True,
    frozenSearchAndMinimalIdleBodiesVerified=True,selectedEnvironmentPositiveMissingDuplicateInvalid=True,environmentLabelNotHitCount=True,subprocesses=0,freeze=False,engine=False),sort_keys=True))
