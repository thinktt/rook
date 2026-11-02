#!/usr/bin/python3
"""Source-only guarded imports/admission/recipe checks; never prepare or launch."""
import ast,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(ch in mode for ch in 'wax+'))
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden source-only operation: '+event)
sys.addaudithook(guard)
import common as c
import prepare,pipeline,close,configuration
assert prepare.c is pipeline.c is close.c is configuration.c is c
for path in c.HERE.rglob('*.py'):ast.parse(path.read_text(),filename=str(path))
mandatory=c.module('cache_peer_behavior_guard_mandatory',c.HERE/'mandatory/common.py')
m=c.module('cache_peer_behavior_guard_mandatory_prepare',c.HERE/'mandatory/prepare.py',mandatory)
assert callable(m.prepare)
p=c.prospective();s=p['mandatorySelection'];f=p['reusedFocused']
assert (len(s['files']),s['mandatoryCases'],len(s['mandatoryOperations']))==(115,7673,117)
assert len(s['excludedOptionalFiles'])==2 and set(s['optionalOperations'])==c.OPTIONAL
assert len(p['engineSource'])==75 and len(p['diagnosticSource'])==43
assert len(p['skippedDefaultTests'])==26 and sum(len(r['tests']) for r in f)==38
assert all(('defaultComplementExecutable' in r)==(not r['features']) for r in f)
assert all(c.sha(r['originalExecutable'])==r['originalExecutableSha256'] for r in f)
assert p['ordinaryLifetimes']==106 and p['aggregateSeconds']==4200 and p['newOrdinaryBuilds']==p['newTraining']==p['newMerges']==0
assert c.repeat.native_receipt.__globals__['HELPERS']==set(c.H)
# Existing real-role implementation in the exact first-input supervisor; pure data only.
for mode in [1,3,4]:
    pid=100;names={'100':'rook2'}
    for tid,name in zip(['101','102','103'],{1:[],3:['rook2-eval-whit','rook2-eval-blac'],4:['rook2-eval-whit','rook2-eval-blac','rook2-eval-pawn']}[mode]):names[tid]=name
    masks={tid:[14 if tid=='100' else {'rook2-eval-whit':6,'rook2-eval-blac':4,'rook2-eval-pawn':2}[name]] for tid,name in names.items()}
    c.repeat.roles.validate_snapshot(pid,list(names),names,masks,mode)
# Pure saved-CLI validator exercises all29 rows and representative corruption rejection.
cli=[]
for cpus in [[14],[6,14],[4,6,14],[2,4,6,14]]:
    for value in [None,1,2,3,4,8]:
        requested=1 if value is None else value;configured=min(requested,len(cpus),4)
        cli.append(dict(argv=[str(c.IMAGE),*([] if value is None else [f'--threads={value}']),'--inspect-threads'],permittedCpus=cpus,
            requestedThreads=requested,configuredThreads=configured,exit=0,stdout=json.dumps(dict(requested_threads=requested,configured_threads=configured),separators=(',',':'))+'\n',stderr=''))
for value in ['0','-1','','oops','184467440737095516160']:
    cli.append(dict(argv=[str(c.IMAGE),'--threads='+value,'--inspect-threads'],permittedCpus=[14],exit=1,stdout='',stderr='rook2: --threads requires a positive integer\n'))
close.cli(cli)
for index,key,value in [(23,'configuredThreads',3),(0,'stderr','unexpected\n'),(24,'exit',0)]:
    altered=[dict(r) for r in cli];altered[index][key]=value
    try:close.cli(altered)
    except AssertionError:pass
    else:raise AssertionError('corrupt saved CLI accepted')
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),engineSourceFiles=75,diagnosticSourceFiles=43,mandatoryFiles=115,mandatoryCases=7673,mandatoryOperations=117,optionalAnalysisFilesExcluded=2,reusedDefault=26,reusedBranch=2,reusedChild=10,ordinaryLifetimes=106,outerSeconds=4200,mandatoryDefault1DistinctFromMode4=True,newOrdinaryBuilds=0,newTraining=0,newMerges=0,savedCliRowsReconsumed=29,savedCliRejections=3,subprocesses=0,freeze=False,engine=False),sort_keys=True))
