#!/usr/bin/python3
"""Guarded imports and saved-image/schedule checks; no freeze or native work."""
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
assert pipeline.c is audit.c is c and c.LIFE.c is c and c.UTIL.c is c
assert callable(c.roles.adapted_run())
a,t=c.admission();p=c.prospective()
assert len(p['schedule'])==60 and sum(r['warmup'] for r in p['schedule'])==15 and len(p['variants'])==5
assert p['newTests']==p['newBuilds']==0 and p['clocksAreSeparate'] and p['originalAttemptRemainsFailed']
assert c.LIMITS==dict(pipelineSeconds=600,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,idleNs=250000000)
print(json.dumps(dict(guardedImports=True,sourceIdentityVerified=True,savedImageAdmissionVerified=True,
    sourceReadySha256=c.READY_SHA,imageSha256=c.IMAGE_SHA,searchLives=60,warmups=15,measured=45,idleLives=5,
    inputFiles=len(p['inputSha256']),measurementSeconds=600,auditReserveSeconds=120,clocksAreSeparate=True,
    originalAttemptRemainsFailed=True,newTests=0,newBuilds=0,subprocesses=0,freeze=False,engine=False),sort_keys=True))
