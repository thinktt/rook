"""Same actual-child early TT hint numeric/generic/saved compiler inspection; immutable source75."""
import difflib,hashlib,importlib.util,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require normal Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
SOURCE=FEAS/'actual-child-early-tt-prefetch'
SOURCE_ROOT=RAW/'workspaces/actual-child-early-tt-prefetch-20261103-01'
READY=SOURCE/'source-ready.json'
READY_SHA='dfad9496c7f9bd8a29ef19b7f6ff1e082ec5a89db03401cb8e124f057933d315'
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
measure=module('early_tt_admission_admission_saved_generic',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
ownership,SingleLifeOwner,housekeeping=measure.ownership,measure.SingleLifeOwner,measure.housekeeping
UTIL=measure.UTIL
BUILD=module('early_tt_admission_admission_original_build',ROOT/'tools/build.py')

def source():
    assert sha(READY)==READY_SHA
    r=read(READY);assert r['schema']=='rook2-actual-child-early-tt-prefetch-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert r['sourceFileCounts']==dict(before=75,after=75)
    assert BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter'] and BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for name in ['sourcePatch','authorityProof','reviewedReserve']:assert sha(r[name]['path'])==r[name]['sha256']
    assert Path(r['authorityProof']['path'])==REVIEW
    expected=['src/ordinary.rs','src/ordinary/tt_prefetch_tests.rs','src/position.rs','src/remembered.rs']
    assert r['changedFiles']==expected and not r['addedFiles'] and not r['removedFiles']
    assert sorted(n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n])==expected
    assert set(r['sourceAfter'])==set(r['sourceBefore'])
    for name in r['authoritativeNativeSourcesUnchanged']:assert r['sourceAfter'][name]==r['sourceBefore'][name]
    assert r['positionOnlyVisibilityChange'] and r['nativeGroupForAndStoreSuffixLiteral'] and r['existingOrdinaryTestsPrefixLiteral'] and r['rightsMaskBodyLiteral']
    assert not r['newOptions'] and not r['newEnvironment'] and not r['newFields'] and not r['newObservers'] and not r['newWorkers']
    assert r['existingFlag']=='tt_prefetch' and r['existingHintIntrinsicCallSites']==2 and not r['newUnsafeOperations'] and not r['pairedAndBmiSourceCombined']
    for key in ['compileExecuted','testsExecuted','importsExecuted','engineExecuted','binutilsExecuted','profilingExecuted','gitExecuted']:assert not r[key]
    before=Path(r['baselineRoot'])
    assert (SOURCE_ROOT/'src/position.rs').read_text()==(before/'src/position.rs').read_text().replace('fn rights_mask(square: Square) -> u8 {','pub(crate) fn rights_mask(square: Square) -> u8 {')
    assert (SOURCE_ROOT/'src/ordinary/tt_prefetch_tests.rs').read_text().startswith((before/'src/ordinary/tt_prefetch_tests.rs').read_text())
    old=(before/'src/remembered.rs').read_text();current=(SOURCE_ROOT/'src/remembered.rs').read_text()
    assert old[old.index('    #[inline]\n    pub fn group_for'):old.index('    // Byte offsets')]==current[current.index('    #[inline]\n    pub fn group_for'):current.index('    /// Exact group')]
    assert old[old.index('    pub fn store('):]==current[current.index('    pub fn store('):]
    assert old.count('_mm_prefetch::<_MM_HINT_T0>')==current.count('_mm_prefetch::<_MM_HINT_T0>')==2
    return r

def groups():
    ready=source();result=[dict(g,ignored=[]) for g in ready['focusedGroups']]
    assert len(result)==3 and result[0]['selector']=='tt_prefetch' and result[0]['features']==[]
    assert len(result[0]['expectedTests'])==ready['focusedDefaultExecutions']==11
    assert sum(len(g['expectedTests']) for g in result[1:])==ready['focusedBranchExecutions']==2
    assert all(g['features']==['branch-transactions'] and g['expectedTests']==[g['selector']] for g in result[1:])
    assert not ready['focusedChildExecutions']
    expected=ready['existingAuthorityTestNames']+ready['newTestNames']
    assert result[0]['expectedTests']==expected and len(set(expected))==11
    for g in result:
        for name in g['expectedTests']:
            module,test=name.rsplit('::',1);root=module.split('::',1)[0]
            relative='src/ordinary/tt_prefetch_tests.rs' if root=='ordinary' else 'src/'+root+'.rs'
            assert re.search(r'#\[test\]\s*fn '+re.escape(test)+r'\s*\(', (SOURCE_ROOT/relative).read_text())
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
    paths += [Path(ready[n]['path']) for n in ['baselineSourceReady','sourcePatch','authorityProof','reviewedReserve']]
    paths += list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    return dict(schema='rook2-actual-child-early-tt-prefetch-admission-preparation-v1',sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),source=ready['sourceAfter'],baseline=ready['sourceBefore'],retained=old,
        limits=LIMITS,stageCaps=caps(),helperCpus=H,groups=selected,expectedExecutions=13,sourceFileCount=75,
        testsOnlyStackBytes=16777216,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,
        codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
