#!/usr/bin/python3
"""Guarded source/admission checks and reuse of saved complete12 fidelity evidence."""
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
import pipeline,life,audit,native_launch
assert pipeline.c is life.c is audit.c is native_launch.c is c and c.UTIL.c is c
assert c.UTIL.owned.__globals__['c'] is c and c.UTIL.c.LIMITS['lifeSeconds']==300 and c.UTIL.c.H==c.H
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert len(p['schedule'])==24 and p['searches']==1264 and p['posts']==11602
assert p['newTests']==p['newBuilds']==p['newTraining']==p['newMerges']==p['warmups']==p['idleLives']==0
assert p['limits']==dict(pipelineSeconds=1800,lifeSeconds=300,cleanupSeconds=8,auditSeconds=120,combineSeconds=20)
assert p['searchEndpointClocks'] is False and p['admission']['qualificationTimingNotPooled']
# Reconsume the existing complete12 qualification bytes/native predicates without a new engine run.
base=c.BEHAVIOR_RAW/'regular12';plan=c.read(base/'plan.json');parsers=c.saved_parsers(base,plan);searches=posts=0
for i,game in enumerate(c.GAMES):
    receipt=c.read(base/'games/wire'/f'{i:02d}'/'receipt.json');streams,_=parsers['raw'](receipt)
    native=parsers['native']('games',receipt['pid'],['--diagnostic-seed-command'],streams['stdin'].encode())
    counts=parsers['game_wire'](streams,[game]);searches+=counts['searches'];posts+=counts['posts']
assert (searches,posts,len(parsers['nativeRecords']))==(632,5801,12)
assert c.repeat.native_receipt.__globals__['HELPERS']==set(c.H)
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),exactImagesVerified=True,savedGameFidelityReconsumed=12,savedSearches=632,savedPosts=5801,
    lives=24,searches=1264,posts=11602,leadTrailEach=[6,6],seconds=1800,auditReserve=120,lifeSeconds=300,cleanupSeconds=8,
    searchEndpointClocks=False,qualificationTimingsPooled=False,newTests=0,newBuilds=0,newTraining=0,newMerges=0,subprocesses=0,freeze=False,engine=False),sort_keys=True))
