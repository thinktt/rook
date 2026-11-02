#!/usr/bin/python3
"""Guarded source/tool imports only; no freeze, native start or mutation."""
import json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(c in mode for c in 'wax+')),'write during import'
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND),'write during import'
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg',
        'os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:
        raise AssertionError('forbidden guarded-import operation: '+event)
sys.addaudithook(guard)
import common as c
import collect,life,pipeline,focused_build,audit
assert c.roles is collect and pipeline.LIFE is life and life.c is audit.c is pipeline.c is c
assert len(c.schedule())==60 and len(c.NAMES)==5 and c.H==[0,1,8,9,10,11,12,13]
# Prepare the unchanged wait4/build callables, but never invoke them.
assert callable(collect.adapted_run()) and callable(focused_build.loader().main)
source_identity_verified=len(c.READY_SHA)==64
if source_identity_verified:c.source()
print(json.dumps(dict(guardedImports=True,sourceIdentityVerified=source_identity_verified,searchLives=60,warmups=15,measured=45,idleLives=5,
    housekeeping=c.H,roles={'owner':14,'white':6,'black':4,'pawn':2},sourceReadySha256=c.READY_SHA,
    subprocesses=0,freeze=False,tests=False,build=False,engine=False),sort_keys=True))
