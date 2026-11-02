#!/usr/bin/python3
"""Guarded exact-image/schedule/source admission; no engine, compiler or freeze."""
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
import pipeline,life,audit
assert pipeline.c is life.c is audit.c is c and c.UTIL.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert len(p['schedule'])==72 and sum(r['warmup'] for r in p['schedule'])==18 and p['measuredLives']==54
assert p['limits']==dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90)
for case in c.CASES:
    for matched in [['old1','off1','on1'],['old4','off4','on4']]:
        hist=[[sum(r['case']==case and r['variant']==name and not r['warmup'] and r['slot']==slot for r in p['schedule']) for slot in range(6)] for name in matched]
        assert hist[0]==hist[1]==hist[2]
assert p['newTests']==p['newBuilds']==p['newTraining']==p['newPgo']==p['idleLives']==0
assert p['existingReadinessSamplerUnchanged'] and not p['colorsColdSerialization'] and not p['newObserver'] and not p['newRowCensus']
for name,cfg in c.variants().items():
    assert cfg['options'][:4]==['--threads='+name[-1],*c.FLAGS]
    assert ('--lazy-color-influence' in cfg['options'])==name.startswith('on') and cfg['budget'] in [1,4]
assert c.UTIL.owned.__globals__['c'].LIMITS['lifeSeconds']==90 and c.UTIL.owned.__globals__['c'].LIMITS['auditSeconds']==90
# Saved native/lifetime gate/oracle bodies, with old cold-report field ignored.
saved=c.RAW/'full-cache-peer-four-measurement-20261102-01';state=c.read(saved/'result.json')
for name in ['new1','new4']:
    item=next(r for r in state['runs'] if r['variant']==name);directory=c.Path(item['directory']);row=c.read(directory/'row.json');cfg=state['variants'][name]
    native,count=c.audit.lifetime(directory,row,{k:item[k] for k in ['case','variant','warmup','repeat']},c.Path(cfg['path']),cfg['budget'],cfg['options'],state['inputSha256'])
    assert row['placement']==c.audit_placement(directory,native,state['inputSha256'])
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),exactAdmittedImages=True,source77AdmissionReused=True,actualOnUnitProofReused=True,
    lives=72,warmups=18,measured=54,idle=0,configurations=6,seconds=600,lifeSeconds=90,cleanup=8,auditReserve=90,
    coldColorsSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
    sameThreadMeasuredSlotHistogramsEqual=True,savedNativeBudgetsVerified=[1,4],newTests=0,newBuilds=0,newPgo=0,subprocesses=0,freeze=False,engine=False),sort_keys=True))
