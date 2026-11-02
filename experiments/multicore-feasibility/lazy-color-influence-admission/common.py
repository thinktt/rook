"""Finite source77 compile/test/generic/lowering admission; no timing campaign."""
import importlib.util,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require normal Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
SOURCE=FEAS/'lazy-color-influence'
SOURCE_ROOT=RAW/'workspaces/lazy-color-influence-20261102-01'
READY=SOURCE/'source-ready.json'
READY_SHA='1ebeec9abbfcd046e4784d54ed3671a15f612cb8b2706d114632a2db8575e221'
REVIEW=Path('/home/legolas/agent-memos/imp2-lazy-color-source-challenge-20261102.md')
REVIEW_SHA='1f341776745733a1d2abbad8adf318f368962342d3daa4f6346a00cbf40c126a'
SOURCE_CHECKPOINT='5b58c4137c8a769db1d4fc938df3ba9863785a23'
H=[0,1,8,9,10,11,12,13]
LIMITS=dict(pipelineSeconds=900,cleanupSeconds=8,auditSeconds=90)
CAPS={'default-library':300,'branch-fallback':180,'child-fallback':180,'generic-build':300,'lowering':90,'saved-audit':90}
OLD_RAW=RAW/'full-cache-peer-four-20261102-03'
OLD_IMAGE=OLD_RAW/'candidate-build/rook2-census'
OLD_SHA='42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5'
OLD_LIST=RAW/'full-cache-peer-four-behavior-20261102-01/mandatory/library_list/stdout'
IGNORED=['evaluator_worker::lifecycle_tests::helper_delay_beyond_ten_seconds_preserves_result_and_lifecycle']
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
measure=module('lazy_admission_saved_generic',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
ownership,SingleLifeOwner,housekeeping=measure.ownership,measure.SingleLifeOwner,measure.housekeeping
UTIL=measure.UTIL
BUILD=module('lazy_admission_original_build',ROOT/'tools/build.py')

def source():
    assert sha(READY)==READY_SHA and sha(REVIEW)==REVIEW_SHA and sha(SOURCE/'source-review.md')==REVIEW_SHA
    r=read(READY);assert r['schema']=='rook2-lazy-color-influence-source-ready-v1' and Path(r['sourceRoot'])==SOURCE_ROOT
    assert len(r['sourceBefore'])==75 and len(r['sourceAfter'])==77 and BUILD.source_snapshot(SOURCE_ROOT)==r['sourceAfter']
    assert BUILD.source_snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    assert sha(r['baselineSourceReady']['path'])==r['baselineSourceReady']['sha256']
    assert read(r['baselineSourceReady']['path'])['sourceAfter']==r['sourceBefore']
    for name in ['sourcePatch','authorityProof','sourcePlan']:assert sha(r[name]['path'])==r[name]['sha256']
    assert r['option']['cli']=='--lazy-color-influence' and not r['option']['default']
    assert not r['testsExecuted'] and not r['buildExecuted'] and not r['nativeExecuted'] and not r['binutilsExecuted']
    assert sorted(set(r['sourceAfter'])-set(r['sourceBefore']))==sorted(r['addedFiles']) and len(r['changedFiles'])==8
    assert sorted(n for n in r['sourceBefore'] if r['sourceBefore'][n]!=r['sourceAfter'][n])==sorted(r['changedFiles'])
    for g in r['focusedGroups']:
        assert g['features'] in [[],['branch-transactions'],['child-preparation']] and len(g['expectedTests'])==len(set(g['expectedTests']))
    return r

def default_inventory():
    proof=RAW/'full-cache-peer-four-behavior-20261102-01/launcher-repair-01/terminal-audit.json'
    assert sha(proof)=='41e159b2dc42c3fb6efcd9f65fd32f19a32f429f97e42ab7b8ecb211c2ef84e7'
    assert read(proof)['rawSha256'][str(OLD_LIST)]==sha(OLD_LIST)
    old=re.findall(r'^(\S+): test$',OLD_LIST.read_text(),re.M);assert len(old)==len(set(old))==321 and all(n in old for n in IGNORED)
    ready=source();proposed=[n for g in ready['focusedGroups'] if not g['features'] for n in g['expectedTests']]
    assert len(proposed)==len(set(proposed))==16
    added=sorted(set(proposed)-set(old));assert len(added)==12
    names=sorted(old+added);assert len(names)==len(set(names))==333
    return names

def groups():
    r=source();result=[dict(name='default-library',features=[],selector=None,expectedTests=default_inventory(),ignored=IGNORED)]
    for feature,name in [('branch-transactions','branch-fallback'),('child-preparation','child-fallback')]:
        g=next(g for g in r['focusedGroups'] if g['features']==[feature]);assert len(g['expectedTests'])==4
        result.append(dict(g,name=name,ignored=[]))
    return result

def environment(tests=False):
    env=measure.environment(tests)
    if not tests:env.pop('RUST_MIN_STACK',None)
    return env

def test_command(raw,g):
    return ['/usr/bin/cargo','test','--offline','--locked','--verbose','--lib',*(['--features',','.join(g['features'])] if g['features'] else []),
        '--target','x86_64-unknown-linux-gnu','--jobs','4','--target-dir',str(raw/'test-target'),'--manifest-path',str(SOURCE_ROOT/'Cargo.toml'),
        *([g['selector']] if g['selector'] else []),'--','--test-threads='+('4' if g['selector'] is None else '1')]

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

def code_paths():return sorted(set(measure.code_paths()+[HERE/n for n in ['common.py','pipeline.py','build_adapter.py','lowering.py','audit.py','safe_import.py','plan.md']]+
    [ROOT/'tools/build.py',FEAS/'tt-prefetch/lowering.py',FEAS/'q-entry-position-borrow/analyze.py',FEAS/'full-cache-peer-four-own-pgo/build_adapter.py',OLD_LIST,Path('/usr/bin/objdump'),Path('/usr/bin/nm')]))
def prospective():
    ready=source();old=retained();paths=code_paths()+[READY,REVIEW,SOURCE/'source-review.md',RAW/'full-cache-peer-four-behavior-20261102-01/launcher-repair-01/terminal-audit.json',OLD_IMAGE,Path(old['receipt']['path']),Path(old['admission']['path']),Path(old['failedAttempt']['path'])]
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    paths += [Path(ready[n]['path']) for n in ['baselineSourceReady','sourcePatch','authorityProof','sourcePlan']]
    paths += list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    return dict(schema='rook2-lazy-color-influence-admission-preparation-v1',sourceReady=bind(READY),sourceCheckpoint=SOURCE_CHECKPOINT,sourceChallenge=bind(REVIEW),source=ready['sourceAfter'],baseline=ready['sourceBefore'],retained=old,
        limits=LIMITS,stageCaps=CAPS,helperCpus=H,groups=groups(),defaultInventory=333,expectedDefaultPassed=332,expectedDefaultIgnored=1,featurePasses=8,
        sourceFileCount=77,testsOnlyStackBytes=16777216,newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,
        codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
