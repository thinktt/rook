"""Paired Influence numeric/generic/saved compiler inspection; immutable source76."""
import difflib,hashlib,importlib.util,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require normal Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
SOURCE=FEAS/'paired-influence'
SOURCE_ROOT=RAW/'workspaces/paired-influence-20261102-01'
READY=SOURCE/'source-ready.json'
READY_SHA='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
REVIEW=SOURCE/'authority-proof.md'
PARENT_REVIEW=SOURCE/'parent-source-review.md'
SOURCE_IDENTITY='source-ready:'+READY_SHA
H=[0,1,8,9,10,11,12,13]
LIMITS=dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
CAPS={'generic-build':300,'lowering':90,'saved-audit':90}
OLD_RAW=RAW/'full-cache-peer-four-20261102-03'
OLD_IMAGE=OLD_RAW/'candidate-build/rook2-census'
OLD_SHA='42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5'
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
measure=module('paired_influence_admission_saved_generic',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
ownership,SingleLifeOwner,housekeeping=measure.ownership,measure.SingleLifeOwner,measure.housekeeping
UTIL=measure.UTIL
BUILD=module('paired_influence_admission_original_build',ROOT/'tools/build.py')

def source():
    assert sha(READY)==READY_SHA
    r=read(READY);assert r['schema']=='rook2-paired-influence-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert r['sourceFileCounts']==dict(before=75,after=76)
    assert BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter'] and BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for name in ['sourcePatch','authorityProof','sourcePlan']:assert sha(r[name]['path'])==r[name]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW
    assert r['changedFiles']==r['productionChangedFiles']==['src/influence/coherent.rs']
    assert r['addedFiles']==r['testAddedFiles']==['src/influence/paired_tests.rs'] and not r['removedFiles']
    assert sorted(n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n])==r['changedFiles']
    assert sorted(set(r['sourceAfter'])-set(r['sourceBefore']))==r['addedFiles']
    assert r['outerBuildScalarBitSumsTransposeLiteral'] and r['rankTable']['bytes']==2048
    assert not r['newOptions'] and not r['newFeatures'] and r['newWorkers']==0 and not r['combinesBMI1']
    for key in ['compileExecuted','testsExecuted','importsExecuted','engineExecuted','binutilsExecuted','profilingExecuted','gitExecuted']:assert not r[key]
    before=(Path(r['baselineRoot'])/'src/influence/coherent.rs').read_text();after=(SOURCE_ROOT/'src/influence/coherent.rs').read_text()
    assert before[:before.index('#[inline]\nfn first')] == after[:after.index('// Each rank helper')]
    trailer='\n#[cfg(test)]\n#[path = "paired_tests.rs"]\nmod paired_tests;\n'
    assert after.endswith(trailer)
    assert before[before.index('struct BitSums'):]==after[after.index('struct BitSums'):-len(trailer)]
    return r

def groups():
    ready=source();prefix='influence::coherent::paired_tests::'
    pair_names=[prefix+'paired_line_attacks_exhaust_all_occupancies_and_bounded_four_state_mixtures',prefix+'paired_complete_maps_match_scalar_with_wrap_xrays_and_pawn_queen_order']
    assert ready['selectors']==pair_names and ready['newTestDeclarations']==2
    result=[dict(name='paired-numeric',selector=prefix,features=[],expectedTests=pair_names,ignored=[])]
    for short in ['experiment37_slider_masks_and_full_bytes_match_coordinate_ray_controls','experiment37_complete_maps_carries_transitions_null_and_chronology','experiment43_actual_bitplanes_transpose_carries_and_multiplicity','experiment43_zero_one_and_promoted_slider_full_maps']:
        full='influence::coherent_tests::'+short
        result.append(dict(name=short,selector=full,features=[],expectedTests=[full],ignored=[]))
    for g in result:
        relative='src/influence/paired_tests.rs' if g['name']=='paired-numeric' else 'src/influence/coherent_tests.rs'
        for test in g['expectedTests']:assert re.search(r'#\[test\]\s*fn '+re.escape(test.rsplit('::',1)[1])+r'\s*\(', (SOURCE_ROOT/relative).read_text())
    assert sum(len(g['expectedTests']) for g in result)==6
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
    admission,failed=measure.admission();assert sha(OLD_IMAGE)==OLD_SHA
    r=read(OLD_RAW/'candidate-build/receipt.json');assert r['binarySha256']==OLD_SHA and r['sourceBefore']==r['sourceAfter']==source()['sourceBefore']
    assert r['flags']==['-C','target-cpu=x86-64'] and r['features']==[] and r['pgo']=='none'
    return dict(image=bind(OLD_IMAGE),receipt=bind(OLD_RAW/'candidate-build/receipt.json'),admission=bind(measure.ADMISSION),failedAttempt=bind(measure.FAILED_AUDIT),
        effectiveOptions=r['effectiveOptions'],toolchain=r['toolchain'],newRetainedBuilds=0)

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
    ready=source();old=retained();selected=groups()
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,OLD_IMAGE,Path(old['receipt']['path']),Path(old['admission']['path']),Path(old['failedAttempt']['path'])]
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    paths += [Path(ready[n]['path']) for n in ['baselineSourceReady','sourcePatch','authorityProof','sourcePlan']]
    paths += list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    return dict(schema='rook2-paired-influence-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),source=ready['sourceAfter'],baseline=ready['sourceBefore'],retained=old,
        limits=LIMITS,stageCaps=caps(),helperCpus=H,groups=selected,expectedExecutions=6,sourceFileCount=76,
        testsOnlyStackBytes=16777216,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,
        codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
