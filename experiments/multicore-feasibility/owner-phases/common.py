"""Fixed three-life source-derivative adapters; imports never launch processes."""
import ast
import importlib.util
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EPOCH = HERE.parent/'epoch-colors'
CRATE = Path('/home/legolas/rook2-experiments/workspaces/owner-phases-20261101-01')
CONTROL_CRATE = Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
RETAINED = Path('/home/legolas/rook2-experiments/single-owner-own-pgo-20261028-01')
OPTIONS = ['--threads=3', '--owner-local-inventory', '--q-owner-local-inventory']
MODES = ['off', 'counters', 'timed']
PIPELINE_SECONDS, LIFE_SECONDS = 900, 180
REPORT, MODE_ENV, REPORT_ENV = 'owner-phases.json', 'ROOK2_OWNER_PHASE_MODE', 'ROOK2_OWNER_PHASE_REPORT'
EXPECTED_N, EXPECTED_R, POSTS = 3746843, 10506351, 13


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


epoch = module('owner_phases_frozen_epoch', EPOCH/'common.py')
sha, read, write, snapshot = epoch.sha, epoch.read, epoch.write, epoch.snapshot
HELPERS, ACCOUNT, GATE, TAP, SPEC = epoch.HELPERS, epoch.ACCOUNT, epoch.GATE, epoch.TAP, epoch.SPEC
BUILD_ADAPTER = epoch.BUILD_ADAPTER
housekeeping, audit, audit_placement = epoch.housekeeping, epoch.audit, epoch.audit_placement
image_layout, admit_build = epoch.image_layout, epoch.admit_build
previous = sys.modules.get('common')
try:
    sys.modules['common'] = epoch
    collector = module('owner_phases_frozen_collector', EPOCH/'collect.py')
finally:
    if previous is None:
        sys.modules.pop('common', None)
    else:
        sys.modules['common'] = previous
original_environment = collector.environment


def step(mode):
    assert mode in MODES
    return dict(case='profile-35', variant=mode, warmup=False, repeat=1)


def environment(directory, report):
    mode = directory.name
    assert mode in MODES and report is True
    env = original_environment(directory, report)
    for key in list(env):
        if key.startswith('OWNER_SAMPLER_') or key in ['LD_PRELOAD', 'LD_AUDIT']:
            env.pop(key)
    env[MODE_ENV], env[REPORT_ENV] = mode, str(directory/REPORT)
    write(directory/'observer-env.json', dict(schema='rook2-owner-phases-environment-v1',
        mode=mode, variables={MODE_ENV: mode, REPORT_ENV: str(directory/REPORT),
                             'ROOK2_COLORS_REPORT': str(directory/'colors.json')}))
    return env


collector.environment = environment
collector.LIMITS = dict(collector.LIMITS, perLifeSeconds=LIFE_SECONDS)
# Retain the proven lifetime body and its exact launch schema. Add only the
# already-waited Node identity to the cold row, as in frontier-scale-count.
source = (EPOCH/'collect.py').read_text()
node = next(item for item in ast.parse(source).body
            if isinstance(item, ast.FunctionDef) and item.name == 'run_lifetime')
body = ast.get_source_segment(source, node)
needle = "row = dict(**step, directory=str(directory), nativePid=receipt['native_pid'],"
assert body.count(needle) == 1
exec(compile(body.replace(needle, needle+" replayRunnerPid=child.pid,replayRunnerExit=child.returncode,"),
             str(EPOCH/'collect.py'), 'exec'), collector.__dict__)
run_lifetime = collector.run_lifetime


def baseline():
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    pin = concise['fullTerminalAudit']
    assert concise['complete'] and sha(pin['path']) == pin['sha256']
    closed = read(pin['path'])
    assert closed['complete']
    result = dict(closed['protectedArtifacts'])
    image = RETAINED/'rook2-pgo'
    profile = RETAINED/'training/merged.profdata'
    result[str(image)] = 'c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
    result[str(profile)] = '1a81bdacaeee3ac4b949cb495f8a99f0d68c96579cca4e7b807f83a501169910'
    for path, digest in result.items():
        assert sha(path) == digest, path
    return result


def code_paths():
    return sorted(set([HERE/name for name in ['common.py', 'pipeline.py', 'reconcile.py', 'freeze_source.py']]
                      + epoch.code_paths()))


def reused_paths():
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    return [HERE.parent/'single-owner-own-pgo/preparation.json',
            HERE.parent/'single-owner-own-pgo/closure.json',
            Path(concise['fullTerminalAudit']['path']), RETAINED/'use-build/receipt.json']


def preparation(path):
    value = read(path)
    assert value['schema'] == 'rook2-owner-phases-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    assert before == read(HERE.parent/'single-owner-own-pgo/preparation.json')['candidateSource']
    assert len(before) == 69 and value['controlSource'] == before and value['candidateSource'] == after
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == value['sourceChanges']
    assert sorted(after.keys()-before.keys()) == value['sourceAdded'] == ['src/owner_phase.rs']
    assert sorted(before.keys()-after.keys()) == value['sourceRemoved'] == []
    focused = value['focused']
    assert focused['target'] == ['--lib'] and focused['selector'] == 'owner_phase'
    assert focused['expectedPassed'] == len(focused['expectedTests']) > 0
    assert len(set(focused['expectedTests'])) == len(focused['expectedTests'])
    source_tests = set()
    for file in (CRATE/'src').rglob('*.rs'):
        source_tests.update(re.findall(r'#\[test\]\s*fn\s+(\w+)\s*\(', file.read_text()))
    assert all('owner_phase' in name and name.rsplit('::', 1)[-1] in source_tests
               for name in focused['expectedTests'])
    assert value['case'] == 'profile-35' and value['options'] == OPTIONS and value['modes'] == MODES
    assert value['pipelineSeconds'] == PIPELINE_SECONDS and value['perLifeSeconds'] == LIFE_SECONDS
    assert value['protectedArtifacts'] == baseline()
    required = code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch']
    for item in required:
        assert value['inputSha256'][str(item)] == sha(item), item
    for section in ['inputSha256', 'reusedEvidenceSha256']:
        for item, digest in value[section].items():
            assert sha(item) == digest, item
    for item in reused_paths():
        assert value['reusedEvidenceSha256'][str(item)] == sha(item), item
    policy = read(HERE/'policy.json')
    for key, expected in dict(case='profile-35', modes=MODES, replayLives=3, orderedPosts=13,
            pipelineSeconds=900, perLifeSeconds=180, ownerCpu=14, helperCpus=[6,4],
            housekeepingCpus=sorted(HELPERS), pgo=False).items():
        assert policy[key] == expected, key
    return value
