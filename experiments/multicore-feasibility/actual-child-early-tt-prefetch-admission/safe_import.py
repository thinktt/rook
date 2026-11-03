#!/usr/bin/python3
"""Later read-only import/source/flag admission; unexecuted preparation draft."""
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
p=c.prospective();groups=c.groups()
assert p['sourceFileCount']==75 and len(p['baseline'])==75 and p['expectedExecutions']==13 and len(groups)==3
assert sum(len(g['expectedTests']) for g in groups if not g['features'])==11
assert sum(len(g['expectedTests']) for g in groups if g['features']==['branch-transactions'])==2
assert p['groups']==groups and p['newGenericBuilds']==1
assert p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90) and p['compilerReviewRequired']
assert c.CAPS==dict(**{'generic-build':300,'lowering':90,'saved-audit':90})
assert all(p['stageCaps'][g['name']]==180 for g in groups)
assert p['helperCpus']==[0,1,8,9,10,11,12,13]
# Check the actual reused function's bound module, not just the new plan list.
assert c.UTIL.housekeeping.__globals__['c'].H==c.H
assert c.UTIL.housekeeping.__globals__['c'] is c.measure
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and 'RUST_MIN_STACK' not in c.environment()
assert 'ROOK2_INFLUENCE_ISA' not in c.environment(True)
old=c.retained();assert old['image']['sha256']==c.OLD_SHA
for options in old['effectiveOptions'].values():
    assert options['opt-level']=='3' and options['target-cpu']=='x86-64' and options['codegen-units']=='1' and options['debuginfo']=='1' and options['panic']=='abort'
    assert not any(key.startswith('profile-') or key=='target-feature' for key in options)
assert old['effectiveOptions']['src/bin/rook2.rs']['lto']=='thin'
assert old['effectiveOptions']['src/lib.rs']['linker-plugin-lto'] is True
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),sourceFiles=75,baselineFiles=75,groups=3,defaultExecutions=11,branchExecutions=2,executions=13,seconds=900,actualHousekeepingH8=True,freeze=False,native=False,compilerReviewRequired=True),sort_keys=True))
