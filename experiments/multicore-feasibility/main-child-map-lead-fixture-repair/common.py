"""Fixed eight-life MAIN-map diagnostic; imports launch no processes."""
import ast
import os
import resource
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRATE = Path('/home/legolas/rook2-experiments/workspaces/main-child-map-lead-20261101-02')
PARENT_CRATE = CRATE.with_name('main-child-map-lead-20261101-01')
CONTROL_CRATE = Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
CONTROL_RAW = Path('/home/legolas/rook2-experiments/single-owner-20261028-01')
CONTROL_IMAGE, CONTROL_BUILD = CONTROL_RAW/'rook2-candidate', CONTROL_RAW/'candidate-build'
CONTROL_SHA = 'd71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d'
CASES, MODES = ['profile-35', 'profile-08'], ['preserved', 'off', 'counters', 'timed']
OPTIONS = ['--threads=3', '--owner-local-inventory', '--q-owner-local-inventory']
REPORT = 'main-child-map-lead.json'
MODE_ENV, REPORT_ENV = 'ROOK2_MAIN_CHILD_MAP_LEAD_MODE', 'ROOK2_MAIN_CHILD_MAP_LEAD_REPORT'
PIPELINE_SECONDS, LIFE_SECONDS = 900, 180


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


saved = module('main_map_lead_saved_owner_phases', HERE.parent/'owner-phases/common.py')
epoch = saved.epoch
sha, read, write, snapshot = saved.sha, saved.read, saved.write, saved.snapshot
HELPERS, ACCOUNT, GATE, TAP, SPEC = saved.HELPERS, saved.ACCOUNT, saved.GATE, saved.TAP, saved.SPEC
BUILD_ADAPTER, admit_build = saved.BUILD_ADAPTER, saved.admit_build
housekeeping, audit, audit_placement = saved.housekeeping, saved.audit, saved.audit_placement
image_layout, native_receipt, check_task_masks = saved.image_layout, epoch.native_receipt, epoch.check_task_masks
previous = sys.modules.get('common')
try:
    sys.modules['common'] = epoch
    collector = module('main_map_lead_saved_epoch_collector', HERE.parent/'epoch-colors/collect.py')
finally:
    if previous is None: sys.modules.pop('common', None)
    else: sys.modules['common'] = previous
original_environment = collector.environment


def schedule():
    return [dict(case=case, variant=mode, warmup=False, repeat=1) for case in CASES for mode in MODES]


def environment(directory, report):
    assert report is True
    mode = directory.name.rsplit('-', 1)[-1]
    assert mode in MODES
    env = original_environment(directory, report)
    for key in list(env):
        if key.startswith('OWNER_SAMPLER_') or key in ['LD_PRELOAD', 'LD_AUDIT', 'RUST_MIN_STACK']: env.pop(key)
    variables = {'ROOK2_COLORS_REPORT':str(directory/'colors.json')}
    if mode != 'preserved':
        variables.update({MODE_ENV:mode, REPORT_ENV:str(directory/REPORT)})
    env.update(variables)
    write(directory/'observer-env.json', dict(schema='rook2-main-map-lead-environment-v1', mode=mode, variables=variables))
    evidence = normal_stack()
    assert stack_environment(env) == evidence
    write(directory/'stack-environment.json', evidence)
    return env


def stack_environment(environment=None):
    environment = os.environ if environment is None else environment
    limits = list(resource.getrlimit(resource.RLIMIT_STACK))
    assert limits[0] == 8388608, limits
    return dict(rustMinStack=environment.get('RUST_MIN_STACK'), rlimitStack=limits,
        evidence='finite current/prelaunch inheritance observation; no setrlimit or native post-exec stack-limit claim')


def normal_stack():
    value = stack_environment()
    assert value['rustMinStack'] is None
    return value


collector.environment = environment
collector.LIMITS = dict(collector.LIMITS, perLifeSeconds=LIFE_SECONDS)
tree = ast.parse((HERE.parent/'epoch-colors/collect.py').read_text())
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run_lifetime')
body = ast.get_source_segment((HERE.parent/'epoch-colors/collect.py').read_text(), node)
needle = "row = dict(**step, directory=str(directory), nativePid=receipt['native_pid'],"
assert body.count(needle) == 1
exec(compile(body.replace(needle, needle+" replayRunnerPid=child.pid,replayRunnerExit=child.returncode,"),
    str(HERE.parent/'epoch-colors/collect.py'), 'exec'), collector.__dict__)
run_lifetime = collector.run_lifetime


def baseline():
    result = saved.baseline()
    result[str(CONTROL_IMAGE)] = CONTROL_SHA
    for name, digest in result.items(): assert sha(name) == digest, name
    return result


def source_ready():
    path = CRATE/'source-ready.json'
    ready = read(path)
    assert ready['schema'] == 'rook2-main-child-map-lead-source-v1' and ready['status'] == 'source-only-uncompiled'
    assert ready['sourceRoot'] == str(CRATE) and ready['baselineRoot'] == str(CONTROL_CRATE)
    assert ready['sourceBefore'] == snapshot(CONTROL_CRATE) and len(ready['sourceBefore']) == 69
    assert ready['sourceAfter'] == snapshot(CRATE) and len(ready['sourceAfter']) == 72
    assert sha(ready['baselinePreparation']) == ready['baselinePreparationSha256']
    assert ready['sourceBefore'] == read(ready['baselinePreparation'])['candidateSource']
    assert sha(CRATE/ready['proofDocument']) == ready['proofDocumentSha256']
    assert ready['focusedTestSelector'] == 'main_child_map_lead' and len(ready['focusedTests']) == 8
    repair = read(CRATE/ready['testOnlyRepair'])
    assert ready['testOnlyRepair']=='fixture-repair.json' and ready['testOnlyRepairSha256']==sha(CRATE/'fixture-repair.json')
    assert ready['repairDocument']=='FIXTURE_REPAIR.md' and ready['repairDocumentSha256']==sha(CRATE/'FIXTURE_REPAIR.md')
    assert repair['schema']=='rook2-main-child-map-lead-fixture-repair-v1' and repair['status']=='source-only-uncompiled'
    assert repair['parentRoot']==str(PARENT_CRATE) and repair['parentSourceReadySha256']==sha(PARENT_CRATE/'source-ready.json')
    assert repair['parentSource']==snapshot(PARENT_CRATE)
    name='src/ordinary/main_child_map_lead_tests.rs'
    assert repair['repairedPath']==name and repair['productionSourceUnchanged'] is True
    assert repair['beforeSha256']==repair['parentSource'][name] and repair['afterSha256']==ready['sourceAfter'][name]
    assert set(repair['parentSource'])==set(ready['sourceAfter'])
    assert [n for n in ready['sourceAfter'] if ready['sourceAfter'][n]!=repair['parentSource'][n]]==[name]
    for path,digest in repair['priorFailureSha256'].items():assert sha(path)==digest,path
    attempts=[Path('/home/legolas/rook2-experiments/main-child-map-lead-20261101-01'),
        Path('/home/legolas/rook2-experiments/main-child-map-lead-20261101-02')]
    for index,root in enumerate(attempts):
        prior=read(root/'pipeline.json')
        assert not prior['complete'] and len(prior['stages'])==1 and prior['stages'][0]['exit']==101
        assert prior['sourcePreparation']['candidateSource']==repair['parentSource']
        assert sha(prior['preparation'])==prior['preparationSha256'] and read(prior['preparation'])==prior['sourcePreparation']
        for section in ['inputSha256','reusedEvidenceSha256','protectedArtifacts']:
            for path,digest in prior['sourcePreparation'][section].items():assert sha(path)==digest,path
        assert not Path(f'/proc/{prior["stages"][0]["pid"]}').exists()
        assert prior['failure']==["AssertionError(('unit-tests', 101))","AssertionError(('remaining-test-1', 101))"][index]
        assert not any((root/n).exists() for n in ['candidate-build','rook2-candidate','observations'])
    return ready


def code_paths():
    return sorted(set([HERE/name for name in ['common.py', 'pipeline.py', 'reconcile.py', 'freeze_source.py']]
        + saved.code_paths()+[HERE.parent/'owner-phases/pipeline.py', HERE.parent/'owner-early-order/reconcile.py']))


def reused_paths():
    return sorted(set(saved.reused_paths()+[CRATE/'source-ready.json', CRATE/'MAIN_CHILD_MAP_LEAD.md',
        CONTROL_BUILD/'receipt.json', CONTROL_BUILD/'build.stderr', CRATE/'fixture-repair.json', CRATE/'FIXTURE_REPAIR.md',
        PARENT_CRATE/'source-ready.json'] + [Path(path) for path in read(CRATE/'fixture-repair.json')['priorFailureSha256']]))


def preparation(path):
    value, ready = read(path), source_ready()
    assert value['schema'] == 'rook2-main-child-map-lead-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    assert value['candidateSource'] == ready['sourceAfter'] and value['controlSource'] == ready['sourceBefore']
    assert value['sourceChanges'] == ready['modified'] and value['sourceAdded'] == ready['added'] and value['sourceRemoved'] == []
    assert value['focused'] == dict(target=['--lib'], selector='main_child_map_lead', expectedPassed=8, expectedTests=sorted(ready['focusedTests']))
    assert value['cases'] == CASES and value['modes'] == MODES and value['options'] == OPTIONS
    assert value['pipelineSeconds'] == 900 and value['perLifeSeconds'] == 180
    assert value['testEnvironment']=={'RUST_MIN_STACK':'16777216'}
    assert value['normalStackSoftBytes']==8388608 and value['clockPolicy']=='fresh-independent-900s'
    assert value['priorFailureSha256']==read(CRATE/'fixture-repair.json')['priorFailureSha256']
    assert value['protectedArtifacts'] == baseline()
    # Bind the actual preserved builder output, not a reconstructed target path.
    old = read(CONTROL_BUILD/'receipt.json')
    assert old['source_sha256_before'] == ready['sourceBefore']
    assert old['binary_output']['sha256'] == sha(old['binary_output']['path']) == sha(CONTROL_IMAGE) == CONTROL_SHA
    for item in code_paths()+[HERE/'plan.md', HERE/'policy.json']:
        assert value['inputSha256'][str(item)] == sha(item), item
    for section in ['inputSha256', 'reusedEvidenceSha256']:
        for item, digest in value[section].items(): assert sha(item) == digest, item
    for item in reused_paths(): assert value['reusedEvidenceSha256'][str(item)] == sha(item), item
    policy = read(HERE/'policy.json')
    assert policy['schema'] == 'rook2-main-child-map-lead-policy-v1'
    for key, expected in dict(cases=CASES, modes=MODES, replayLives=8, focusedPassed=8, sampleStride=256,
            pipelineSeconds=900, perLifeSeconds=180, ownerCpu=14, helperCpus=[6,4],
            housekeepingCpus=sorted(HELPERS), pgo=False, actor=False, retune=False, retries=False,
            testEnvironment={'RUST_MIN_STACK':'16777216'},normalStackSoftBytes=8388608,
            clockPolicy='fresh-independent-900s').items():
        assert policy[key] == expected, key
    return value
