#!/usr/bin/python3
"""Future guarded imports/source/pins/schedule; not authorized during active hold."""
import ast,json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(ch in mode for ch in 'wax+'))
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden guarded operation: '+event)
sys.addaudithook(guard)
import common as c
import pipeline,life,audit
assert pipeline.c is life.c is audit.c is c and c.UTIL.c is c
assert c.native_receipt.__globals__['audit_placement'] is c.audit_placement
assert c.audit.lifetime.__globals__['native_receipt'] is c.native_receipt and c.audit.lifetime.__globals__['TAP']==c.TAP
assert c._base_placement.__globals__['GATE']==c.GATE
assert c.measure.audit_placement.__globals__['GATE']!=c.GATE
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert len(p['schedule'])==72 and p['measuredLives']==54 and p['warmups']==18
for name,cfg in c.variants().items():
    assert cfg['budget'] in [1,4] and cfg['options']==['--threads='+name[-1],*c.FLAGS]
    assert cfg['nativeEnvironment']=={c.ENV_KEY:'bmi1' if name.startswith('bmi') else 'generic'}
assert c.ENV_KEY not in c.environment()
# Existing guard code and saved actual metrics; no process launched.
saved=c.read(c.RAW/'lazy-color-influence-screen-repeat-20261102-01/terminal-audit.json')
positive=next(row for row in saved['rows'] if row['variant']=='old1');label=c.schedule()[0]
assert c.guard_record(label,positive)['accepted']
negative=c.read(c.RAW/'lazy-color-influence-screen-20261102-01/terminal-audit.json')['rows'][0]
assert not c.guard_record(label,negative)['accepted']
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),lives=72,configurations=6,mode1Guards=36,
    nativeEnvironmentKey=c.ENV_KEY,onlySelectedKeyCaptured=True,clonedLookupGlobals=True,direct321PinsRevalidated=True,
    actualAdmissionWitnessReused=True,engine=False,subprocesses=0,freeze=False),sort_keys=True))
