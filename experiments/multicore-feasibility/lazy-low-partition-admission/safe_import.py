"""Future read-only source/namespace guard; not executed during source preparation."""
import ast,json,os,sys
sys.dont_write_bytecode=True

def guard(event,args):
    if event=="open":
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(x in mode for x in "wax+"))
        assert not flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(("subprocess.","socket.")) or event in {"os.system","os.exec","os.posix_spawn","os.fork","os.forkpty","os.kill","os.killpg","os.sched_setaffinity","os.mkdir","os.remove","os.rmdir","os.rename","os.link","os.symlink","os.chmod","os.chown","os.truncate"}:raise AssertionError("forbidden guarded-import operation: "+event)
sys.addaudithook(guard)
import common as c
import pipeline,audit,lowering,build_adapter
assert pipeline.c is audit.c is lowering.c is build_adapter.c is c
for path in c.HERE.glob("*.py"):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();assert p["sourceFileCount"]==77 and p["expectedExecutions"]==14 and [len(g["expectedTests"]) for g in p["groups"]]==[7,7]
assert [g["selector"] for g in p["groups"]]==["tactical::lazy_low_partition_tests::","tactical::tests::"] and all(g["features"]==g["ignored"]==[] for g in p["groups"])
assert p["limits"]==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90) and p["testsTotalAllocatedSeconds"]==sum(p["stageCaps"][g["name"]] for g in p["groups"])==180
assert p["newGenericBuilds"]==1 and p["newRetainedBuilds"]==p["newEngineLives"]==p["newBenchmarks"]==p["newPgo"]==0
assert c.environment(True)["RUST_MIN_STACK"]=="16777216" and c.environment(True)["RUSTFLAGS"]=="-C target-cpu=x86-64 -C panic=unwind"
assert "RUST_MIN_STACK" not in c.environment() and c.environment()["RUSTFLAGS"]=="-C target-cpu=x86-64"
namespace=c.housekeeping_namespace();assert namespace==p["actualHousekeepingNamespace"] and namespace["actualH"]==namespace["actualNativeHelpers"]==p["helperCpus"]==[0,1,8,9,10,11,12,13]
assert c.UTIL.housekeeping.__globals__["c"] is c.measure and namespace["isMeasurementNamespace"]
assert "if any('Influence::build_coherent'" not in lowering.text and "if False:matched.append('producer')" in lowering.text
fixture="0000000000001000 <sample>:\n/path/src/tactical.rs:348\n    1000:\t48 83 ec 08          \tsub    $0x8,%rsp\n    1004:\t00 00 00 \n"
v=lowering.inspect(fixture,"0000000000001000 0000000000000004 t sample",c.SOURCE_ROOT)
assert len(v["functions"])==1 and next(iter(v["functions"].values()))["parsedMnemonicRows"]==1 and v["roles"]["order-by-all-owners"]==[4096]
print(json.dumps(dict(guardedImports=True,pins=len(p["inputSha256"]),sourceFiles=77,groups=2,executions=14,actualHousekeepingNamespace=namespace,pendingFinalInputs=p["pendingFinalInputs"],native=False,freeze=False),sort_keys=True))
