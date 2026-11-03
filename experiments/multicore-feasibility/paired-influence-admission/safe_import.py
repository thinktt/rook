#!/usr/bin/python3
"""Later guarded imports/source/flag check only; never called during preparation."""
import ast,json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(ch in mode for ch in 'wax+'))
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden guarded-import operation: '+event)
sys.addaudithook(guard)
import common as c
import pipeline,audit,lowering,build_adapter
assert pipeline.c is audit.c is lowering.c is build_adapter.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert p['sourceFileCount']==76 and p['expectedExecutions']==6 and len(p['groups'])==5
assert all(not g['features'] for g in p['groups']) and p['newGenericBuilds']==1
assert p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90) and p['compilerReviewRequired']
assert p['helperCpus']==[0,1,8,9,10,11,12,13]
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and 'RUST_MIN_STACK' not in c.environment()
saved=c.RAW/'lazy-color-influence-admission-20261102-01/candidate-build'
assert c.codegen(c.effective(saved))==c.codegen(c.retained()['effectiveOptions'])
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),sourceFiles=76,groups=5,executions=6,seconds=900,sourceOnly=True,freeze=False,native=False,compilerReviewRequired=True),sort_keys=True))
