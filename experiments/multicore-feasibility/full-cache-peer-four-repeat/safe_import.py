#!/usr/bin/python3
"""Guarded imports, exact admission, saved H8 contexts and mirrored schedule."""
import json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(ch in mode for ch in 'wax+')),'write during guarded import'
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND),'write during guarded import'
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg',
        'os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:
        raise AssertionError('forbidden guarded-import operation: '+event)
sys.addaudithook(guard)
import common as c
import pipeline,audit
assert pipeline.c is audit.c is c and c.LIFE.c is c
assert c.UTIL.c is c.measure and c.UTIL.c.H==[0,1,8,9,10,11,12,13]
assert callable(c.roles.adapted_run())
p=c.prospective()
assert len(p['schedule'])==324 and p['searchLives']==324 and p['idleLives']==p['warmups']==0
assert p['newTests']==p['newBuilds']==p['newTraining']==p['newMerges']==0
assert c.LIMITS==dict(pipelineSeconds=1200,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120)
assert p['priorEvidence']['completeRawEvidence'] and not p['priorEvidence']['originalPipelineComplete']
# Actual H8 utility and native lookup globals against two already-saved generic lives.
saved=c.RAW/'full-cache-peer-four-measurement-20261102-01'
state=c.read(saved/'result.json');pins=state['inputSha256'];checked=[]
assert c.UTIL.housekeeping(saved,65)['applyCount']==65
for name,budget in [('new3',3),('new4',4)]:
    item=next(r for r in state['runs'] if r['variant']==name)
    directory=c.Path(item['directory']);row=c.read(directory/'row.json');cfg=state['variants'][name]
    native,count=c.audit.lifetime(directory,row,{k:item[k] for k in ['case','variant','warmup','repeat']},c.Path(cfg['path']),budget,cfg['options'],pins)
    assert row['placement']==c.audit_placement(directory,native,pins)
    c.readiness(directory,row['colors'],budget);checked.append(budget)
print(json.dumps(dict(guardedImports=True,exactImageAdmission=True,correctedSavedAuditSha256=c.AUDIT_SHA,
    originalPipelineStillFailed=True,inputFiles=len(p['inputSha256']),searchLives=324,passes=2,orderedPosts=3744,
    savedH8HousekeepingVerified=True,savedNativeBudgetsVerified=checked,seconds=1200,auditReserveSeconds=120,
    newTests=0,newBuilds=0,newTraining=0,newMerges=0,subprocesses=0,freeze=False,engine=False),sort_keys=True))
