"""Demanded Influence cache numeric/generic/saved compiler inspection; immutable source78."""
import difflib,hashlib,importlib.util,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require normal Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
SOURCE=FEAS/'demanded-influence-cache'
SOURCE_ROOT=RAW/'workspaces/demanded-influence-cache-20261103-01'
READY=SOURCE/'source-ready.json'
READY_SHA='327723edba0d85c46e7f879b60b75bb0f288b00b99ac22ac444db14f3d6e11c7'
REVIEW=SOURCE/'authority-proof.md'
PARENT_REVIEW=SOURCE/'parent-source-review.md'
SOURCE_IDENTITY='source-ready:'+READY_SHA
H=[0,1,8,9,10,11,12,13]
LIMITS=dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
CAPS={'generic-build':300,'lowering':90,'saved-audit':90}
OLD_RAW=RAW/'paired-influence-admission-20261103-01'
OLD_IMAGE=OLD_RAW/'rook2-generic'
OLD_SHA='9eeb6461b91ff5dc9e33a9b915ddfedd162468500c8afe7070f83a2d36c7862e'
PAIRED_RESULTS=FEAS/'paired-influence-admission/results.json'
PAIRED_RESULTS_SHA='aed565179cd7aac6b71a68751c987c7c4979e3c2cf904ccc79460a810fbcd09f'
PAIRED_CLOSURE=FEAS/'paired-influence-admission/closure.json'
PAIRED_CLOSURE_SHA='2a1ae3e334da1fc1c30dbfb3d44a8d86152e3598c7a0fbc8fcd606230eb00d3c'
SCOPE=Path('/home/legolas/agent-memos/imp2-demanded-influence-cache-admission-scope-20261103.md')
IDENTITY_FIELDS={'metadata','extra-filename'}
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
measure=module('demanded_influence_cache_admission_saved_generic',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
ownership,SingleLifeOwner,housekeeping=measure.ownership,measure.SingleLifeOwner,measure.housekeeping
UTIL=measure.UTIL
BUILD=module('demanded_influence_cache_admission_original_build',ROOT/'tools/build.py')

def source():
    assert sha(READY)==READY_SHA
    r=read(READY);assert r['schema']=='rook2-demanded-influence-cache-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert r['sourceFileCountBefore']==76 and r['sourceFileCountAfter']==78
    assert BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter'] and BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']=='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for name in ['sourcePatch','authorityProof','sourcePlan']:assert sha(r[name]['path'])==r[name]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW
    assert r['changedFiles']==['src/evaluator.rs','src/quiescence.rs']
    assert r['addedFiles']==['src/evaluator/demanded_influence.rs','src/evaluator/demanded_influence_tests.rs']
    assert sorted(n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n])==r['changedFiles']
    assert sorted(set(r['sourceAfter'])-set(r['sourceBefore']))==r['addedFiles'] and not set(r['sourceBefore'])-set(r['sourceAfter'])
    for n in ['src/influence.rs','src/influence/coherent.rs','src/influence/paired_tests.rs','src/influence/coherent_tests.rs','src/attacks.rs','src/geometry.rs','src/position.rs','src/engine.rs','src/host.rs','src/work_clock.rs','src/cache_peer_worker.rs','src/pawn_structure.rs','src/remembered.rs']:
        assert r['sourceBefore'][n]==r['sourceAfter'][n],n
    assert r['cache']['entries']==64 and r['cache']['payloadBytes']==128 and r['focusedDefaultSourceTests']==7
    assert r['selection']['default'] is False and r['selection']['environment']=='ROOK2_DEMANDED_INFLUENCE_CACHE'
    assert r['cache']['hotProductionCounters']==r['cache']['newObservers']==0
    for key in ['nativeExecution','testsRun','buildsRun','importsRun','timingClaim','qualification']:assert not r[key]
    return r

def groups():
    ready=source();draft=ready['focusedGroups']
    geometry=['engine::geometry_tests::'+n for n in ['experiment37_private_supply_selection_and_public_custom_bypass','experiment37_external_entries_clear_even_before_assertion_failure','experiment37_native_root_lifetime_stops_errors_and_host_transfer']]
    result=[dict(draft[0],ignored=[]),dict(name='geometry-permission',selector='engine::geometry_tests::experiment37_',features=[],expectedTests=geometry,ignored=[]),dict(draft[1],ignored=[]),dict(draft[2],ignored=[])]
    assert [len(g['expectedTests']) for g in result]==[7,3,1,1]
    assert [g['features'] for g in result]==[[],[],['branch-transactions'],['child-preparation']]
    for g in result:
        for test in g['expectedTests']:
            relative='src/engine/geometry_tests.rs' if g['name']=='geometry-permission' else ('src/evaluator/demanded_influence.rs' if '::tests::' in test else 'src/evaluator/demanded_influence_tests.rs')
            assert re.search(r'#\[test\]\s*fn '+re.escape(test.rsplit('::',1)[1])+r'\s*\(', (SOURCE_ROOT/relative).read_text())
    assert sum(len(g['expectedTests']) for g in result)==12
    return result

def caps():return dict(CAPS,**{g['name']:180 for g in groups()})

def environment(tests=False):
    env=measure.environment(tests)
    if not tests:env.pop('RUST_MIN_STACK',None)
    return env

def test_command(raw,g):
    return ['/usr/bin/cargo','test','--offline','--locked','--verbose','--lib',*(['--features',','.join(g['features'])] if g['features'] else []),
        '--target','x86_64-unknown-linux-gnu','--jobs','4','--target-dir',str(raw/'test-target'),'--manifest-path',str(SOURCE_ROOT/'Cargo.toml'),
        g['selector'],'--',*(['--exact'] if g['expectedTests']==[g['selector']] else []),'--show-output','--test-threads=1']

def tests(raw,g):
    text=(raw/(g['name']+'.stdout')).read_text()
    passed=re.findall(r'^test (\S+) \.\.\. ok$',text,re.M);ignored=re.findall(r'^test (\S+) \.\.\. ignored(?:,.*)?$',text,re.M)
    assert sorted(passed+ignored)==sorted(g['expectedTests']) and len(passed+ignored)==len(set(passed+ignored))
    assert sorted(ignored)==sorted(g['ignored'])
    assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[(str(len(passed)),'0',str(len(ignored)))]
    return dict(passed=passed,ignored=ignored,inventory=passed+ignored)

def retained():
    assert sha(PAIRED_RESULTS)==PAIRED_RESULTS_SHA and sha(PAIRED_CLOSURE)==PAIRED_CLOSURE_SHA and sha(OLD_IMAGE)==OLD_SHA
    saved=read(PAIRED_RESULTS);assert saved['complete'] and saved['parentAccepted'] and saved['numericAdmissionComplete'] and saved['compilerAdmissionComplete']
    assert saved['sourceReady']==source()['baselineSourceReady'] and saved['image']==bind(OLD_IMAGE)
    assert sha(saved['terminalAudit']['path'])==saved['terminalAudit']['sha256']=='4c0c1e69eb062d1e6e57e4cb21d003062bd2cd4d37d5f48895ae2f3f74a85c02'
    receipt=OLD_RAW/'candidate-build/receipt.json';assert bind(receipt)==saved['buildReceipt']
    r=read(receipt);assert r['binary_output']['sha256']==OLD_SHA and r['source_sha256_before']==r['source_sha256_after']==source()['sourceBefore']
    assert r['rust_flags']==['-C','target-cpu=x86-64'] and r['pgo']==dict(mode='none',training_runs_by_build_helper=0)
    options=effective(OLD_RAW/'candidate-build');assert options==saved['actualEffectiveOptions']
    return dict(image=bind(OLD_IMAGE),receipt=bind(receipt),admission=bind(PAIRED_RESULTS),closure=bind(PAIRED_CLOSURE),terminalAudit=saved['terminalAudit'],
        effectiveOptions=options,toolchain=r['toolchain'],newRetainedBuilds=0)

def reused_numeric():
    saved=read(PAIRED_RESULTS);assert sha(PAIRED_RESULTS)==PAIRED_RESULTS_SHA
    terminal=read(saved['terminalAudit']['path']);rows=[]
    for name,result in sorted(saved['numericTests'].items()):
        assert not result['ignored'] and sorted(result['passed'])==sorted(result['inventory'])
        stdout,stderr=OLD_RAW/(name+'.stdout'),OLD_RAW/(name+'.stderr')
        assert sorted(re.findall(r'^test (\S+) \.\.\. ok$',stdout.read_text(),re.M))==sorted(result['passed'])
        for path in [stdout,stderr]:assert terminal['rawSha256'][str(path)]==sha(path)
        commands=re.findall(r'Running `([^`]+)`',stderr.read_text());assert commands
        elf=Path(commands[-1].split(' ',1)[0]);assert elf==OLD_RAW/'test-target/x86_64-unknown-linux-gnu/debug/deps/rook2-666b332b9be20cbf'
        assert sha(elf)=='d80310700b6b5035b2f25d76b3462aeefb487f6c7be6e02be9a755a7727418b3'
        rows.append(dict(name=name,tests=result['passed'],stdout=bind(stdout),stderr=bind(stderr),executable=bind(elf)))
    assert sum(len(row['tests']) for row in rows)==6
    return dict(results=bind(PAIRED_RESULTS),closure=bind(PAIRED_CLOSURE),executions=6,newExecutions=0,rows=rows,
        scope='Unchanged paired/scalar numeric producer files; historical exact paired76 test ELF/evidence, not fresh cache78 executions.')

def housekeeping_namespace():
    globals_=UTIL.housekeeping.__globals__;actual=globals_['c']
    assert actual is measure and actual.H==H
    assert measure.native_receipt.__globals__['HELPERS']==set(H)
    return dict(function=UTIL.housekeeping.__module__+'.'+UTIL.housekeeping.__name__,namespace=globals_.get('__name__'),
        boundCommon=actual.__name__,actualH=actual.H,actualNativeHelpers=sorted(measure.native_receipt.__globals__['HELPERS']),isMeasurementNamespace=actual is measure)

def effective_text(text):
    commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in text.splitlines() if 'Running `' in line and '--crate-name rook2 ' in line]
    result={}
    for name,kind in [('src/lib.rs','lib'),('src/bin/rook2.rs','bin')]:
        matches=[cmd for cmd in commands if name in cmd];assert len(matches)==1,(name,len(matches));cmd=matches[0]
        assert cmd[cmd.index('--crate-type')+1]==kind and not any(t.startswith('feature=') for t in cmd)
        options={}
        for i,t in enumerate(cmd):
            if t=='-C':value=cmd[i+1]
            elif t.startswith('-C') and len(t)>2:value=t[2:]
            else:continue
            key,sep,value=value.partition('=');assert key not in options;options[key]=value if sep else True
        result[name]=options
    return result

def effective(directory):return effective_text((Path(directory)/'build.stderr').read_text())

def codegen(options):return {name:{k:v for k,v in data.items() if k not in IDENTITY_FIELDS} for name,data in options.items()}
def admit_build(directory):
    directory=Path(directory);r=read(directory/'receipt.json');ready=source();old=retained()
    assert r['schema']=='rook2-development-build-v1' and r['outcome']=='build-succeeded-with-stable-input-snapshot' and r['cargo_exit_code']==0
    assert r['mode']=='generic' and r['target_triple']=='x86_64-unknown-linux-gnu' and r['target_cpu']=='x86-64' and r['binary_name']=='rook2'
    assert r['crate']==str(SOURCE_ROOT) and r['source_sha256_before']==r['source_sha256_after']==ready['sourceAfter']
    assert r['tool_sha256_before']==r['tool_sha256_after'] and r['cargo_config_sha256_before']==r['cargo_config_sha256_after']
    assert r['source_identity_unchanged'] and r['tool_identity_unchanged'] and r['cargo_config_unchanged'] and r['build_affinity']==H
    assert r['pgo']==dict(mode='none',training_runs_by_build_helper=0) and r['rust_flags']==['-C','target-cpu=x86-64'] and r['engine_runs']==0
    assert r['git_metadata_disabled'] and r['git_before']==r['git_after']==dict(available=False,disabledByExperiment=True)
    assert r['affinity_adapter']['helpers']==H and r['helper_sha256']==sha(ROOT/'tools/build.py')
    for name,digest in ready['sourceAfter'].items():assert sha(directory/'source-before'/name)==digest
    for tool in ['rustc','cargo']:
        assert r['toolchain'][tool]['exit_code']==0 and r['toolchain'][tool]['stdout']==old['toolchain'][tool]['stdout'] and r['toolchain'][tool]['stderr']==old['toolchain'][tool]['stderr']
        assert sha('/usr/bin/'+tool)==r['toolchain'][tool+'_executable_sha256']
    assert sha(r['binary_output']['path'])==r['binary_output']['sha256']
    opts=effective(directory);assert codegen(opts)==codegen(old['effectiveOptions'])
    assert not any(k.startswith('profile-') or k=='llvm-args' for d in opts.values() for k in d)
    return r,opts

def code_paths():return sorted(set(measure.code_paths()+[HERE/n for n in ['common.py','pipeline.py','build_adapter.py','lowering.py','audit.py','safe_import.py','plan.md']]+[ROOT/'tools/build.py',Path('/usr/bin/objdump'),Path('/usr/bin/nm')]))
def prospective():
    ready=source();old=retained();selected=groups();reused=reused_numeric();namespace=housekeeping_namespace()
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,SCOPE,OLD_IMAGE,Path(old['receipt']['path']),PAIRED_RESULTS,PAIRED_CLOSURE,Path(old['terminalAudit']['path']),OLD_RAW/'candidate-build/build.stderr']
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    paths += [Path(ready[n]['path']) for n in ['baselineSourceReady','sourcePatch','authorityProof','sourcePlan']]
    paths += [Path(row[key]['path']) for row in reused['rows'] for key in ['stdout','stderr','executable']]
    paths += list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    return dict(schema='rook2-demanded-influence-cache-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),executionScope=bind(SCOPE),source=ready['sourceAfter'],baseline=ready['sourceBefore'],retained=old,reusedNumeric=reused,
        limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,expectedExecutions=12,sourceFileCount=78,
        testsOnlyStackBytes=16777216,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,
        codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
