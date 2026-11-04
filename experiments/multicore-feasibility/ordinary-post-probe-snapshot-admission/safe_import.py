"""Read-only import/source/whole-JSON guard; cannot run native tools or tests."""
import ast,json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(x in mode for x in 'wax+'))
        assert not flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden guarded-import operation: '+event)
sys.addaudithook(guard)
import common as c
import pipeline,audit,lowering,build_adapter
assert pipeline.c is audit.c is lowering.c is build_adapter.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert p['sourceFileCount']==76 and p['expectedExecutions']==8 and len(p['groups'])==8
assert [g['features'] for g in p['groups']]==[[]]*7+[['branch-transactions']] and all(g['ignored']==[] and g['expectedTests']==[g['selector']] for g in p['groups'])
assert [p['stageCaps'][g['name']] for g in p['groups']]==[60]*8 and p['stageCaps']['generic-build']==300 and p['stageCaps']['lowering']==60 and p['stageCaps']['saved-audit']==90
assert p['testsTotalAllocatedSeconds']==480 and p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
assert json.loads(json.dumps(p,allow_nan=False))==p,'whole prospective preparation must survive JSON roundtrip'
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and c.environment(True)['RUSTFLAGS']=='-C target-cpu=x86-64 -C panic=unwind'
assert c.environment()['RUSTFLAGS']=='-C target-cpu=x86-64' and 'RUST_MIN_STACK' not in c.environment()
assert c.housekeeping_namespace()==p['actualHousekeepingNamespace'] and c.measure.native_receipt.__globals__['HELPERS']==set(c.H)
assert p['newGenericBuilds']==1 and p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
for root in [c.SOURCE_ROOT,__import__('pathlib').Path(c.source()['baselineRoot'])]:
    spans=lowering.spans(root);assert all(spans[k] is not None for k in ['ordinary-main','native-probe','native-child','native-apply','ordinary-preprobe-returns-and-miss'])
print(json.dumps(dict(guardedImports=True,wholeJsonRoundtrip=True,pins=len(p['inputSha256']),sourceFiles=76,groups=8,defaultControls=7,branchControls=1,executions=8,stageCaps=p['stageCaps'],nativeStarts=0,freeze=False,sourceReady=p['sourceReady'],pendingFinalInputs=p['pendingFinalInputs']),sort_keys=True))
