#!/usr/bin/python3
"""Read-only source/adapter import check; no freeze, tests or native process."""
import json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _path,mode,flags=args
        assert not (isinstance(mode,str) and any(c in mode for c in 'wax+')),'write during guarded import'
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND),'write during guarded import'
    if event.startswith(('subprocess.','socket.')) or event in {
        'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity',
        'os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:
        raise AssertionError('operation forbidden during guarded import: '+event)
sys.addaudithook(guard)
import common as c
import focused_build,pipeline,audit
assert focused_build is c.build and pipeline.c is audit.c is c
assert pipeline.LIFE.c is c and c.load_life().c is c
source=c.build.source()
assert len(source['sourceBefore'])==71 and len(source['sourceAfter'])==73
assert len(source['focused']['expectedTests'])==5 and len(source['ttFocused']['expectedTests'])==7
assert c.OPTIONS==source['planned']['options']
print(json.dumps(dict(guardedImports=True,sourceIdentityVerified=True,sourceReadySha256=c.build.READY_SHA,
    baselineFiles=71,sourceFiles=73,focusedNames=5,ttNames=7,originalLifeBound=True,
    freeze=False,tests=False,build=False,engine=False,subprocesses=0),sort_keys=True))
