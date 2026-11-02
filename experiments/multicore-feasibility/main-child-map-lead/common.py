"""Fixed eight-life MAIN-map diagnostic; imports launch no processes."""
import ast
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRATE = Path('/home/legolas/rook2-experiments/workspaces/main-child-map-lead-20261101-01')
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
        if key.startswith('OWNER_SAMPLER_') or key in ['LD_PRELOAD', 'LD_AUDIT']: env.pop(key)
    variables = {'ROOK2_COLORS_REPORT':str(directory/'colors.json')}
    if mode != 'preserved':
        variables.update({MODE_ENV:mode, REPORT_ENV:str(directory/REPORT)})
    env.update(variables)
    write(directory/'observer-env.json', dict(schema='rook2-main-map-lead-environment-v1', mode=mode, variables=variables))
    return env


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
    return ready


def code_paths():
    return sorted(set([HERE/name for name in ['common.py', 'pipeline.py', 'reconcile.py', 'freeze_source.py']]
        + saved.code_paths()+[HERE.parent/'owner-phases/pipeline.py', HERE.parent/'owner-early-order/reconcile.py']))


def reused_paths():
    return sorted(set(saved.reused_paths()+[CRATE/'source-ready.json', CRATE/'MAIN_CHILD_MAP_LEAD.md',
        CONTROL_BUILD/'receipt.json', CONTROL_BUILD/'build.stderr']))


def preparation(path):
    value, ready = read(path), source_ready()
    assert value['schema'] == 'rook2-main-child-map-lead-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    assert value['candidateSource'] == ready['sourceAfter'] and value['controlSource'] == ready['sourceBefore']
    assert value['sourceChanges'] == ready['modified'] and value['sourceAdded'] == ready['added'] and value['sourceRemoved'] == []
    assert value['focused'] == dict(target=['--lib'], selector='main_child_map_lead', expectedPassed=8, expectedTests=sorted(ready['focusedTests']))
    assert value['cases'] == CASES and value['modes'] == MODES and value['options'] == OPTIONS
    assert value['pipelineSeconds'] == 900 and value['perLifeSeconds'] == 180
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
            housekeepingCpus=sorted(HELPERS), pgo=False, actor=False, retune=False).items():
        assert policy[key] == expected, key
    return value
