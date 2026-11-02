#!/usr/bin/python3
"""Guarded repeat imports, saved native bodies and actual guard/reparse fixtures."""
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
import pipeline,audit
assert pipeline.c is audit.c is c and pipeline.life is c.LIFE
assert c.LIFE.c is c.BASE_AUDIT.c is c.UTIL.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert p['schedule']==c.base.schedule() and p['variants']==c.base.variants()
assert p['limits']==dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90)
# Existing native-receipt/role/oracle parsing bodies on saved1/4 lives.
saved=c.RAW/'full-cache-peer-four-measurement-20261102-01';state=c.read(saved/'result.json');positive=None
for name in ['new1','new4']:
    item=next(r for r in state['runs'] if r['variant']==name);directory=c.Path(item['directory']);row=c.read(directory/'row.json');cfg=state['variants'][name]
    native,count=c.audit.lifetime(directory,row,{k:item[k] for k in ['case','variant','warmup','repeat']},c.Path(cfg['path']),cfg['budget'],cfg['options'],state['inputSha256'])
    assert row['placement']==c.audit_placement(directory,native,state['inputSha256'])
    if name=='new1':positive=row
labels=c.schedule();rows=[dict(positive) for _ in labels]
checks=[c.guard_record(label,row) for label,row in zip(labels,rows) if c.variants()[label['variant']]['budget']==1]
assert len(checks)==36 and all(x['accepted'] for x in checks)
assert c.reparse_guards({'environmentGuards':checks},rows)==checks
# Real contaminated saved metric rejects through both live guard and saved reparse.
prior=c.read(c.RAW/'lazy-color-influence-screen-20261102-01/terminal-audit.json')
negative=next(r for r in prior['rows'] if r['variant']=='old1');label=next(x for x in labels if x['variant']=='old1')
assert not c.guard_record(label,negative)['accepted']
badrows=list(rows);badrows[0]=negative
badchecks=[c.guard_record(label,row) for label,row in zip(labels,badrows) if c.variants()[label['variant']]['budget']==1]
try:c.reparse_guards({'environmentGuards':badchecks},badrows)
except AssertionError:pass
else:raise AssertionError('negative saved guard accepted')
for value in [0.799999,0.80,0.800001]:
    row=dict(positive,wholeWallNs=10**9,wholeCpuSeconds=value)
    assert c.guard_record(label,row)['accepted']==(value>=0.80)
try:c.reparse_guards({'environmentGuards':checks[:-1]},rows)
except AssertionError:pass
else:raise AssertionError('missing guard accepted')
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),lives=72,oneThreadGuards=36,
    threshold=0.80,actualLiveAndSavedGuardPositiveNegative=True,thresholdBoundaryVerified=True,
    savedNativeBudgetsVerified=[1,4],frozenLifeAndAuditRebound=True,subprocesses=0,freeze=False,engine=False),sort_keys=True))
