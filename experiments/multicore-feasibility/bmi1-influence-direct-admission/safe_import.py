#!/usr/bin/python3
"""Guarded affected-name/source/flags/import admission; no engine/compiler/freeze."""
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
import pipeline,audit,lowering,build_adapter
assert pipeline.c is audit.c is lowering.c is build_adapter.c is c
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
p=c.prospective();groups=c.groups();assert p['helperCpus']==[0,1,8,9,10,11,12,13]
assert p['limits']==dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
assert p['newGenericBuilds']==1 and p['newRetainedBuilds']==p['newEngineLives']==p['newBenchmarks']==p['newPgo']==0
assert p['groups']==groups and p['expectedExecutions']==sum(len(g['expectedTests']) for g in groups)
assert c.CAPS==dict(**{'generic-build':300,'lowering':90,'saved-audit':90})
assert all(p['stageCaps'][g['name']]==180 for g in groups)
assert '--show-output' in c.test_command(c.RAW/'never-created',groups[0])
assert c.environment(True)['RUST_MIN_STACK']=='16777216' and 'RUST_MIN_STACK' not in c.environment()
assert 'ROOK2_INFLUENCE_ISA' not in c.environment(True)
# Reconsume actual saved verbose no-feature optimized command flags with the
# same parser; crate metadata/extra-filename remain explicit identity fields.
saved=c.RAW/'lazy-color-influence-admission-20261102-01/candidate-build'
actual=c.effective(saved);assert c.codegen(actual)==c.codegen(c.retained()['effectiveOptions'])
assert not any(k.startswith('profile-') or k=='target-feature' for data in actual.values() for k in data)
print(json.dumps(dict(guardedImports=True,pins=len(p['inputSha256']),groups=len(groups),executions=p['expectedExecutions'],
    exactNamesByFeature=True,helpers=p['helperCpus'],seconds=900,sourceOnly=True,
    actualSavedFlagParserMatched=True,engineLives=0,benchmarks=0,newPgo=0,subprocesses=0,freeze=False),sort_keys=True))
