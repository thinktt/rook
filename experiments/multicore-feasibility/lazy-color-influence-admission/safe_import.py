#!/usr/bin/python3
"""Guarded source/read-only admission; no Cargo, test ELF, binary or binutils call."""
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
import pipeline,build_adapter,lowering,audit
assert pipeline.c is build_adapter.c is lowering.c is audit.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();names=c.default_inventory();assert len(names)==len(set(names))==333
assert p['defaultInventory']==333 and p['expectedDefaultPassed']==332 and p['expectedDefaultIgnored']==1 and p['featurePasses']==8
assert [g['name'] for g in p['groups']]==['default-library','branch-fallback','child-fallback']
assert [len(g['expectedTests']) for g in p['groups']]==[333,4,4]
assert p['newGenericBuilds']==1 and p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
assert c.codegen(c.effective_text((c.OLD_RAW/'candidate-build/stderr').read_text()))==c.codegen(p['retained']['effectiveOptions'])
assert p['codegenIdentityFields']==['extra-filename','metadata']
# Pure unavailable-metadata behavior is deliberate, not a new native probe.
missing=lowering.inspect('','',c.OLD_IMAGE)
assert all(v=='not-resolved-in-bounded-view' for v in missing['availability'].values()) and missing['contexts']=={}
assert c.UTIL.housekeeping.__globals__['c'].H==c.H
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),sourceFiles=77,sourceReadySha256=c.READY_SHA,sourceReviewSha256=c.REVIEW_SHA,
    defaultNames=333,expectedDefaultPassed=332,normalIgnored=1,branchFallback=4,childFallback=4,separateDefaultFocusedStages=0,
    exactRetainedGenericVerified=True,retainedActualFlagsReparsed=True,missingPrivateMetadataIsNotFailure=True,seconds=900,auditReserve=90,
    prospectiveGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,subprocesses=0,freeze=False,build=False,test=False,binutils=False),sort_keys=True))
