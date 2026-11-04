"""Source-only import/AST/module/wholeJSON/H8 guards; no native tools may launch."""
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
p=c.prospective(require_final=False);assert p['sourceFileCount']==77 and p['expectedExecutions']==10
assert len(p['source'])==77 and len(p['baseline'])==76 and [len(g['expectedTests']) for g in p['groups']]==[1,7,1,1]
assert [g['features'] for g in p['groups']]==[[],[],[],['branch-transactions']] and all(g['ignored']==[] for g in p['groups'])
assert p['groups'][0]['selector']==c.NEW_TEST and p['groups'][1]['selector']=='tactical::tests::' and p['groups'][2]['selector']==c.ORDINARY_TEST and p['groups'][3]['selector']==c.BRANCH_TEST
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
assert [p['stageCaps'][g['name']] for g in p['groups']]==[90]*4 and p['testsTotalAllocatedSeconds']==360
assert p['stageCaps']['generic-build']==300 and p['stageCaps']['lowering']==60 and p['stageCaps']['saved-audit']==90
assert json.loads(json.dumps(p,allow_nan=False))==p,'WHOLE preparation JSON roundtrip'
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and c.environment(True)['RUSTFLAGS']=='-C target-cpu=x86-64 -C panic=unwind'
assert c.environment()['RUSTFLAGS']=='-C target-cpu=x86-64' and 'RUST_MIN_STACK' not in c.environment()
assert p['newGenericBuilds']==1 and p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
namespace=c.housekeeping_namespace();assert namespace==p['actualHousekeepingNamespace'] and namespace['actualH']==namespace['actualNativeHelpers']==c.H
assert c.UTIL.housekeeping.__globals__['c'] is c.measure and namespace['isMeasurementNamespace']
# The previously erroneous branch module must fail before any Cargo invocation.
try:c.test_module((c.SOURCE_ROOT/'src/branch_transactions.rs').read_text(),'tests')
except AssertionError:pass
else:raise AssertionError('wrong branch module accepted')
spans=lowering.spans(c.SOURCE_ROOT);assert all(spans[x] is not None for x in ['order-by-all-owners','public-priority-sequence','packed-priority-sequence','q-order-callback','scratch-initialization','ordinary-consumer','q-consumer','search-layout','search-initialization'])
assert lowering.spans(c.Path(c.source()['baselineRoot']))['packed-priority-sequence'] is None
line=spans['order-by-all-owners']['first']
fixture=f"0000000000001000 <sample>:\n/path/src/tactical.rs:{line}\n    1000:\t48 83 ec 08          \tsub    $0x8,%rsp\n    1004:\t00 00 00 \n"
v=lowering.inspect(fixture,'0000000000001000 0000000000000004 t sample',c.SOURCE_ROOT)
assert len(v['functions'])==1 and next(iter(v['functions'].values()))['parsedMnemonicRows']==1 and v['roles']['order-by-all-owners']==[4096]
if c.EXCLUSIVE_PREFLIGHT is None:
    try:c.prospective(require_final=True)
    except AssertionError as error:assert 'final inputs unbound' in str(error)
    else:raise AssertionError('final preparation allowed unbound preflight')
print(json.dumps(dict(guardedImports=True,wholeJsonRoundtrip=True,pins=len(p['inputSha256']),sourceFiles=77,baselineFiles=76,groups=4,executions=10,counts=[1,7,1,1],enclosingModulesVerified=True,wrongBranchModuleRejected=True,actualH8Namespace=namespace,pendingFinalInputs=p['pendingFinalInputs'],stageCaps=p['stageCaps'],nativeStarts=0,freeze=False),sort_keys=True))
