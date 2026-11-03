"""Prospective guarded import; not authorized or executed during drafting."""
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
p=c.prospective();assert p['sourceFileCount']==76 and len(p['groups'])==2 and all(g['features']==g['ignored']==[] for g in p['groups'])
assert json.loads(json.dumps(p))==p,'prospective preparation must survive JSON round-trip'
assert p['expectedExecutions']==sum(len(g['expectedTests']) for g in p['groups']) and len(p['groups'][1]['expectedTests'])==9
assert [p['stageCaps'][g['name']] for g in p['groups']]==[90,90] and p['stageCaps']['generic-build']==300 and p['stageCaps']['saved-audit']==90
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and c.environment(True)['RUSTFLAGS']=='-C target-cpu=x86-64 -C panic=unwind'
assert c.environment()['RUSTFLAGS']=='-C target-cpu=x86-64' and 'RUST_MIN_STACK' not in c.environment()
assert c.housekeeping_namespace()==p['actualHousekeepingNamespace'] and c.measure.native_receipt.__globals__['HELPERS']==set(c.H)
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),groups=2,executions=p['expectedExecutions'],sourceFiles=76,native=False,freeze=False,pendingFinalInputs=p['pendingFinalInputs'])))
