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
p=c.prospective();assert p['sourceFileCount']==78 and p['expectedExecutions']==12 and len(p['groups'])==4
assert [len(g['expectedTests']) for g in p['groups']]==[7,3,1,1]
assert [g['features'] for g in p['groups']]==[[],[],['branch-transactions'],['child-preparation']]
assert p['newGenericBuilds']==1 and p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90) and p['compilerReviewRequired']
assert p['helperCpus']==[0,1,8,9,10,11,12,13]
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and 'RUST_MIN_STACK' not in c.environment()
assert not any(k.startswith('ROOK2_') for k in c.environment(True))
assert c.codegen(c.effective(c.OLD_RAW/'candidate-build'))==c.codegen(c.retained()['effectiveOptions'])
namespace=c.housekeeping_namespace()
assert namespace==p['actualHousekeepingNamespace'] and namespace['actualH']==p['helperCpus'] and namespace['actualNativeHelpers']==p['helperCpus']
assert namespace['isMeasurementNamespace'] and c.UTIL.housekeeping.__globals__['c'] is c.measure
assert p['reusedNumeric']['executions']==6 and p['reusedNumeric']['newExecutions']==0
# Pure saved-view parser fixture rejects the byte-only continuation row; no tool run.
fixture='0000000000001000 <rook2::influence::coherent::build>:\n    1000:\t48 83 ec 08          \tsub    $0x8,%rsp\n    1004:\t00 00 00 \n'
view=lowering.inspect(fixture,'0000000000001000 0000000000000004 t rook2::influence::coherent::build',c.SOURCE_ROOT)
assert len(view['functions'])==1 and next(iter(view['functions'].values()))['parsedMnemonicRows']==1
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),sourceFiles=78,groups=4,executions=12,reusedPairedNumeric=6,newReusedExecutions=0,seconds=900,sourceOnly=True,freeze=False,native=False,compilerReviewRequired=True,actualHousekeepingNamespace=namespace),sort_keys=True))
