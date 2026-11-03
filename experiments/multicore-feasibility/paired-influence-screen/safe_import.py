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
assert life.SEARCH.c is c and life.run is life.SEARCH.run
c.context_checks()
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective(require_final=False)
assert p['limits']==dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
assert (p['searchLives'],p['warmups'],p['measuredLives'],p['idleLives'],p['nativeLives'])==(60,12,48,4,64)
assert all(cfg['options']==['--threads='+str(cfg['budget']),*c.FLAGS]+(['--tt-prefetch'] if cfg['budget']==4 else []) for cfg in c.variants().values())
# Existing H8 native receipt/role/oracle parsers against retained saved1/4 lives.
saved=c.RAW/'full-cache-peer-four-measurement-20261102-01';state=c.read(saved/'result.json');positive=None
for name in ['new1','new4']:
    item=next(r for r in state['runs'] if r['variant']==name);directory=c.Path(item['directory']);row=c.read(directory/'row.json');cfg=state['variants'][name]
    native,count=c.audit.lifetime(directory,row,{k:item[k] for k in ['case','variant','warmup','repeat']},c.Path(cfg['path']),cfg['budget'],cfg['options'],state['inputSha256'])
    assert row['placement']==c.audit_placement(directory,native,state['inputSha256'])
    if name=='new1':positive=row
labels=c.schedule();rows=[dict(positive) for _ in labels]
checks=[c.guard_record(label,row) for label,row in zip(labels,rows) if c.variants()[label['variant']]['budget']==1]
assert len(checks)==30 and all(x['accepted'] for x in checks)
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
# Idle is the existing handshake/supervisor body, minus report emission/readback only.
old=(c.measure.SAVED/'life.py').read_text();expected=old[old.index('class IdleOwner'):]
expected=expected.replace("env=c.environment();env['ROOK2_COLORS_REPORT']=str(directory/'colors.json')",'env=c.environment()')
expected=expected.replace("hz=os.sysconf('SC_CLK_TCK');report=dict(path=str(directory/'colors.json'),sha256=c.sha(directory/'colors.json'),report=c.colors_report(directory/'colors.json',budget,True))", "hz=os.sysconf('SC_CLK_TCK');assert not (directory/'colors.json').exists()")
expected=expected.replace(',colors=report,',',').replace("    c.write(directory/'probe.json',row);return row", "    row['environmentGuard']=dict(applicable=False,reason='deliberate-idle',accepted=None)\n    c.write(directory/'probe.json',row);return row")
assert (c.HERE/'life.py').read_text().split('class IdleOwner',1)[1]==expected.split('class IdleOwner',1)[1]
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),searchLives=60,idleLives=4,nativeLives=64,mode1Guards=30,
    pendingFinalInputs=p['pendingFinalInputs'],actualH8LookupContexts=True,savedNativeBudgetsVerified=[1,4],
    fullFourSlotMeasuredBalance=True,fourSampleMedianVerified=True,guardPositiveNegativeBoundaryInvalidMissing=True,
    frozenSearchAndMinimalIdleBodiesVerified=True,subprocesses=0,freeze=False,engine=False),sort_keys=True))
