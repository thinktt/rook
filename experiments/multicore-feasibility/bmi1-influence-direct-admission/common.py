"""Affected numeric/BMI1 generic/lowering admission; direct unsafe-pointer source77; v1 remains frozen."""
import difflib,hashlib,importlib.util,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require normal Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
SOURCE=FEAS/'bmi1-influence-direct'
SOURCE_ROOT=RAW/'workspaces/bmi1-influence-direct-20261102-01'
READY=SOURCE/'source-ready.json'
READY_SHA='50c81ffac91cc2dbca741b21a11eae0b9887353bed509d2e3b7a824f171a408e'
REVIEW=SOURCE/'authority-proof.md'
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
measure=module('bmi1_direct_admission_saved_generic',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
ownership,SingleLifeOwner,housekeeping=measure.ownership,measure.SingleLifeOwner,measure.housekeeping
UTIL=measure.UTIL
BUILD=module('bmi1_direct_admission_original_build',ROOT/'tools/build.py')

def source():
    assert READY_SHA!='PENDING_SOURCE_READY' and sha(READY)==READY_SHA
    r=read(READY);assert r['schema']=='rook2-bmi1-influence-direct-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert len(r['sourceBefore'])==75 and BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter']
    assert BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for name in ['sourcePatch','authorityProof','sourcePlan']:assert sha(r[name]['path'])==r[name]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW
    assert not r['testsExecuted'] and not r['buildExecuted'] and not r['nativeExecuted'] and not r['loweringExecuted'] and not r['gitExecuted']
    assert sorted(set(r['sourceAfter'])-set(r['sourceBefore']))==sorted(r['addedFiles'])
    assert sorted(n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n])==sorted(r['changedFiles'])
    assert r['sourceAfter']['src/colors_worker.rs']==r['sourceBefore']['src/colors_worker.rs']
    assert r['sourceAfter']['src/cache_peer_worker.rs']==r['sourceBefore']['src/cache_peer_worker.rs']
    assert r['sourceFileCounts']==dict(before=75,after=77) and len(r['changedFiles'])==4 and len(r['addedFiles'])==2
    assert r['retainedGenericImageSha256']==OLD_SHA
    assert r['selector']==dict(environment='ROOK2_INFLUENCE_ISA',values=['generic','bmi1'],absent='generic',invalidOrNonUnicode='generic',unsupported='generic',readBoundary='Evaluator::new only',feature='bmi1',perMapDetection=False,productCliOrApi=False)
    assert r['witness']['enabledLine']=='BMI1_ENABLED_WITNESS evaluator_ensure generic=0 bmi1=1 bytes=128' and r['witness']['testOnly'] and r['witness']['noEnvironmentMutation']
    assert r['sharedArithmetic']['byteIdentical'] and r['sharedArithmetic']['originalHelperTailByteIdentical']
    assert r['newSearchPairs']['budget']==1 and r['newSearchPairs']['pairs']==6
    coherent=(SOURCE_ROOT/'src/influence/coherent.rs').read_text()
    assert re.findall(r'#\[target_feature\(enable\s*=\s*"([^"]+)"\)\]',coherent)==['bmi1']
    frozen=r['frozenV1'];delta=r['directDelta']
    assert sha(frozen['sourceReady']['path'])==frozen['sourceReady']['sha256']=='edeab15cce2c06c61665ed7ff2ac8df700751919fcfbd2dfd0966d5255c5b164'
    prior=read(frozen['sourceReady']['path']);assert prior['sourceAfter']==frozen['sourceMap']
    assert BUILD.source_snapshot(Path(frozen['sourceRoot']))==frozen['sourceMap']
    assert r['sourceBefore']==prior['sourceBefore'] and set(r['sourceAfter'])==set(frozen['sourceMap'])
    changed=sorted(n for n in r['sourceAfter'] if r['sourceAfter'][n]!=frozen['sourceMap'][n])
    assert changed==sorted(delta['changedFiles'])==['src/influence.rs','src/influence/coherent.rs']
    assert not delta['addedFiles'] and not delta['deletedFiles'] and delta['testsLiteralUnchanged'] and delta['evaluatorAndCloneSourceLiteralUnchanged']
    assert r['focusedGroups']==prior['focusedGroups'] and r['selector']==prior['selector']
    assert r['sharedArithmetic']['bodySha256']==prior['sharedArithmetic']['bodySha256']=='9e8f3c211c33ad2dab181cc835d22b2df0dc1998ea2cc7a3897b40b629a40676'
    assert r['sharedArithmetic']['fullV1HelperTailByteIdentical']
    prior_coherent=(Path(frozen['sourceRoot'])/'src/influence/coherent.rs').read_text()
    assert coherent.split('fn build_body',1)[1]==prior_coherent.split('fn build_body',1)[1]
    actual_diff=''.join(''.join(difflib.unified_diff((Path(frozen['sourceRoot'])/name).read_text().splitlines(keepends=True),(SOURCE_ROOT/name).read_text().splitlines(keepends=True),fromfile='v1/'+name,tofile='direct/'+name)) for name in delta['changedFiles'])
    assert actual_diff==delta['diff'] and hashlib.sha256(actual_diff.encode()).hexdigest()==delta['diffSha256']=='47642d848ea6603f819efa5b1af4121d80e05f13a773407a7f3a2c96757331c8'
    assert delta['pointerTypeBefore']=='fn(&Position) -> Influence' and delta['pointerTypeAfter']=='unsafe fn(&Position) -> Influence'
    assert 'entry: unsafe fn(&Position) -> Influence' in (SOURCE_ROOT/'src/influence.rs').read_text() and 'build_bmi1_selected' not in coherent
    assert sha(frozen['admission']['path'])==frozen['admission']['sha256']=='42fae7f6dc466f9e17e40d67bb5eda582d58c30182511f7273efbde744f218ab'
    assert sha(frozen['image']['path'])==frozen['image']['sha256']=='39fcf15df6786629d11132f010eb318936c192e2c5ca3e36d426f5016e1b7f13'


    return r

def groups():
    ready=source();result=[];seen=set();names=set()
    for group in ready['focusedGroups']:
        g=dict(group,ignored=[])
        assert g['features'] in [[],['branch-transactions'],['child-preparation']] and g['selector']
        assert g['name'] not in names and g['name'] not in CAPS;names.add(g['name'])
        assert len(g['expectedTests'])==len(set(g['expectedTests']))>0
        for name in g['expectedTests']:
            key=(tuple(g['features']),name);assert key not in seen,key;seen.add(key)
        result.append(g)
    assert len(result)==10 and sum(len(g['expectedTests']) for g in result)==ready['focusedExecutionCount']==21
    assert {tuple(features):sum(len(g['expectedTests']) for g in result if g['features']==features) for features in [[],['branch-transactions'],['child-preparation']]}=={():18,('branch-transactions',):1,('child-preparation',):2}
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
    return dict(passed=passed,ignored=ignored,inventory=passed+ignored,
        enabledWitnessLines=re.findall(r'BMI1_ENABLED_WITNESS evaluator_ensure generic=0 bmi1=1 bytes=128',text),
        unavailableLines=[line for line in text.splitlines() if 'SKIP' in line and 'BMI1' in line.upper()])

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
    paths=code_paths()+[READY,REVIEW,SOURCE/'parent-source-review.md',OLD_IMAGE,Path(old['receipt']['path']),Path(old['admission']['path']),Path(old['failedAttempt']['path'])]
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    paths += [Path(ready[n]['path']) for n in ['baselineSourceReady','sourcePatch','authorityProof','sourcePlan']]
    frozen=ready['frozenV1'];paths += [Path(frozen[name]['path']) for name in ['sourceReady','admission','image']]
    paths += [Path(frozen['sourceRoot'])/name for name in frozen['sourceMap']]
    paths += list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    return dict(schema='rook2-bmi1-influence-direct-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),source=ready['sourceAfter'],baseline=ready['sourceBefore'],retained=old,
        limits=LIMITS,stageCaps=caps(),helperCpus=H,groups=selected,expectedExecutions=sum(len(g['expectedTests']) for g in selected),
        sourceFileCount=len(ready['sourceAfter']),frozenV1=ready['frozenV1'],directDelta=ready['directDelta'],testsOnlyStackBytes=16777216,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,
        codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
