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
import prepare,pipeline,close
assert prepare.c is pipeline.c is close.c is c
for path in c.HERE.rglob('*.py'):ast.parse(path.read_text(),filename=str(path))
mandatory=c.module('paired_behavior_guard_mandatory',c.HERE/'mandatory/common.py')
m=c.module('paired_behavior_guard_mandatory_prepare',c.HERE/'mandatory/prepare.py',mandatory)
assert callable(m.prepare)
p=c.prospective();s=p['mandatorySelection'];f=p['reusedFocused']
assert (len(s['files']),s['mandatoryCases'],len(s['mandatoryOperations']))==(115,7673,117)
assert len(s['excludedOptionalFiles'])==2 and set(s['optionalOperations'])==c.OPTIONAL
assert len(p['engineSource'])==76 and len(p['diagnosticSource'])==43
assert len(p['skippedDefaultTests'])==6 and sum(len(r['tests']) for r in f)==6
assert all(('defaultComplementExecutable' in r)==(not r['features']) for r in f)
assert all(c.sha(r['originalExecutable'])==r['originalExecutableSha256'] for r in f)
assert p['ordinaryLifetimes']==75 and p['aggregateSeconds']==4200 and p['newOrdinaryBuilds']==p['newTraining']==p['newMerges']==0
assert c.repeat.native_receipt.__globals__['HELPERS']==set(c.H)
# Existing real-role implementation in the exact first-input supervisor; pure data only.
for mode in [1,3,4]:
    pid=100;names={'100':'rook2'}
    for tid,name in zip(['101','102','103'],{1:[],3:['rook2-eval-whit','rook2-eval-blac'],4:['rook2-eval-whit','rook2-eval-blac','rook2-eval-pawn']}[mode]):names[tid]=name
    masks={tid:[14 if tid=='100' else {'rook2-eval-whit':6,'rook2-eval-blac':4,'rook2-eval-pawn':2}[name]] for tid,name in names.items()}
    c.repeat.roles.validate_snapshot(pid,list(names),names,masks,mode)
# The prior31 are retained source75 component evidence, not new exact-image lives.
components=p['priorComponentEvidence']
assert components['exactNewImageEvidence'] is False and components['focusedCount']==38
assert (components['defaultControls'],components['branchControls'],components['childControls'])==(26,2,10)
assert (components['cliQueries'],components['oneCpuOriginal08'])==(29,2)
assert c.repeat.UTIL.housekeeping.__globals__['c'] is c.repeat.measure
assert c.repeat.UTIL.housekeeping.__globals__['c'].H==c.H
assert c.repeat.audit_placement.__globals__['HELPERS']==set(c.H)
assert c.LIB_SHA==p['defaultLibraryElf']['sha256'] and all(r['originalExecutable']==str(c.LIB) for r in f)
assert all(r['features']==[] for r in f)
assert c.options(1)==['--threads=1','--owner-local-inventory','--q-owner-local-inventory']
assert c.options(3)==['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
assert c.options(4)==['--threads=4','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
assert (c.HERE/'short/wire_engine.py').stat().st_mode & 0o777==0o755
assert p['priorPgoEvidence']['actualAuditorWait']['exit']==p['priorPgoEvidence']['actualAuditorWait']['waitStatus']==0
assert p['priorPgoEvidence']['actualControllerWait']['exitCode']==0
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),engineSourceFiles=76,diagnosticSourceFiles=43,mandatoryFiles=115,mandatoryCases=7673,mandatoryOperations=117,optionalAnalysisFilesExcluded=2,reusedPairedDefault=6,priorComponentDefault=26,priorComponentBranch=2,priorComponentChild=10,priorCliQueries=29,priorOneCpu=2,priorComponentIsFreshImage=False,ordinaryLifetimes=75,outerSeconds=4200,mandatoryDefault1DistinctFromMode4=True,newOrdinaryBuilds=0,newTraining=0,newMerges=0,mode1TtPrefetch=False,mode3TtPrefetch=True,mode4TtPrefetch=True,wireExecutable0755=True,actualHousekeepingH8=True,actualPgoAuditorWait=True,subprocesses=0,freeze=False,engine=False),sort_keys=True))
