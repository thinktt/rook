"""Fixed early-order trial using the unchanged epoch wire/placement harness."""
import ast
import importlib.util
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EPOCH = HERE.parent/'epoch-colors'
CRATE = Path('/home/legolas/rook2-experiments/workspaces/owner-early-order-20261101-01')
CONTROL_CRATE = Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
CONTROL_RAW = Path('/home/legolas/rook2-experiments/single-owner-20261028-01')
CONTROL_BUILD, CONTROL_IMAGE = CONTROL_RAW/'candidate-build', CONTROL_RAW/'rook2-candidate'
CONTROL_SHA = 'd71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d'
RETAINED_RAW = Path('/home/legolas/rook2-experiments/single-owner-own-pgo-20261028-01')
INITIAL_RAW = Path('/home/legolas/rook2-experiments/owner-early-order-20261101-01')
CONTINUATION_RAW = Path('/home/legolas/rook2-experiments/owner-early-order-20261101-02')
CASES = ['profile-35', 'profile-08', 'profile-43']
NAMES = ['preserved1', 'preserved3', 'inline1', 'off3', 'on3']
FLAG = '--owner-local-order'
METRICS = ['searchWallNs', 'wholeCpuSeconds', 'wholeWallNs', 'nonSearchWallNs', 'rssKiB']
PIPELINE_SECONDS = 1800
LIMITS = dict(perLifeSeconds=180, totalSeconds=1800, supervisorPlacementSeconds=10, inputGateSeconds=12)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


epoch = module('owner_early_order_frozen_epoch', EPOCH/'common.py')
sha, read, write, snapshot = epoch.sha, epoch.read, epoch.write, epoch.snapshot
HELPERS, ACCOUNT, GATE, TAP, SPEC = epoch.HELPERS, epoch.ACCOUNT, epoch.GATE, epoch.TAP, epoch.SPEC
BUILD_ADAPTER = epoch.BUILD_ADAPTER
housekeeping, audit, audit_placement = epoch.housekeeping, epoch.audit, epoch.audit_placement
native_receipt, image_layout, dist = epoch.native_receipt, epoch.image_layout, epoch.dist
admit_build = epoch.admit_build
previous = sys.modules.get('common')
try:
    sys.modules['common'] = epoch
    collector = module('owner_early_order_epoch_collector', EPOCH/'collect.py')
    observer = module('owner_early_order_epoch_observer', EPOCH/'reconcile.py')
finally:
    if previous is None:
        sys.modules.pop('common', None)
    else:
        sys.modules['common'] = previous
run_lifetime, idle_probe = collector.run_lifetime, collector.idle_probe
readiness, readiness_summary = observer.readiness, observer.readiness_summary
original_environment = collector.environment


def environment(directory, report):
    env = original_environment(directory, report)
    for key in list(env):
        if key.startswith('OWNER_SAMPLER_') or key in ['LD_PRELOAD', 'LD_AUDIT']:
            env.pop(key)
    return env


collector.environment = environment
collector.LIMITS = LIMITS
# Preserve the frozen lifetime implementation, adding its already-waited Node
# identity to the cold row, as used by the owner-phases diagnostic.
source = (EPOCH/'collect.py').read_text()
node = next(item for item in ast.parse(source).body
            if isinstance(item, ast.FunctionDef) and item.name == 'run_lifetime')
body = ast.get_source_segment(source, node)
needle = "row = dict(**step, directory=str(directory), nativePid=receipt['native_pid'],"
assert body.count(needle) == 1
exec(compile(body.replace(needle, needle+" replayRunnerPid=child.pid,replayRunnerExit=child.returncode,"),
             str(EPOCH/'collect.py'), 'exec'), collector.__dict__)
run_lifetime = collector.run_lifetime


def variants(candidate):
    hooks = ['--owner-local-inventory', '--q-owner-local-inventory']
    return {name: dict(path=str(CONTROL_IMAGE if name.startswith('preserved') else candidate),
        budget=budget, options=['--threads='+str(budget), *hooks]+([FLAG] if name in ['inline1', 'on3'] else []),
        report=True) for name, budget in zip(NAMES, [1,3,1,3,3])}


def schedule():
    rows = []
    for case in CASES:
        rows += [dict(case=case, variant=name, warmup=True, repeat=0) for name in NAMES]
        for rotation in range(3):
            order = NAMES[rotation:]+NAMES[:rotation]
            rows += [dict(case=case, variant=name, warmup=False, repeat=rotation+1) for name in order]
    assert len(rows) == 60
    return rows


def baseline():
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    pin = concise['fullTerminalAudit']
    assert concise['complete'] and sha(pin['path']) == pin['sha256']
    closed = read(pin['path'])
    assert closed['complete']
    values = dict(closed['protectedArtifacts'])
    values[str(CONTROL_IMAGE)] = CONTROL_SHA
    values[str(RETAINED_RAW/'rook2-pgo')] = 'c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
    values[str(RETAINED_RAW/'training/merged.profdata')] = '1a81bdacaeee3ac4b949cb495f8a99f0d68c96579cca4e7b807f83a501169910'
    for path, digest in values.items():
        assert sha(path) == digest, path
    return values


def code_paths():
    return sorted(set([HERE/name for name in ['common.py', 'pipeline.py', 'collect.py', 'reconcile.py', 'freeze_source.py']]
        + epoch.code_paths()+[HERE.parent/'owner-phases/pipeline.py']))


def reused_paths():
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    return [HERE.parent/'single-owner-own-pgo/preparation.json', HERE.parent/'single-owner-own-pgo/closure.json',
            Path(concise['fullTerminalAudit']['path']), CONTROL_BUILD/'receipt.json', CONTROL_BUILD/'build.stderr']


def repair_admission(binding, prepared):
    """Admit only the archived first compiler failure and one test-only repair."""
    path = Path(binding['path'])
    archive = INITIAL_RAW/'repair-01'
    assert path == archive/'repair.json' and sha(path) == binding['sha256']
    record = read(path)
    assert record['schema'] == 'rook2-owner-early-order-compile-repair-v1'
    assert record['testsExecuted'] == record['replayLivesExecuted'] == 0
    assert record['sourceRepairScope'] == 'one test-only call to public set_threads(3)'
    pins = record['frozenSha256']
    required = {str(item) for item in archive.iterdir() if item.is_file() and item != path}
    required.update(str(INITIAL_RAW/name) for name in ['pipeline.json', 'housekeeping-pipeline.json',
        'tests-00-new-order.stdout', 'tests-00-new-order.stderr'])
    assert set(pins) == required
    for item, digest in {str(path): binding['sha256'], **pins}.items():
        assert sha(item) == digest, item
        assert prepared['inputSha256'][item] == prepared['reusedEvidenceSha256'][item] == digest
    initial = read(INITIAL_RAW/'pipeline.json')
    original = read(archive/'preparation.json')
    assert initial['schema'] == 'rook2-owner-early-order-pipeline-v1'
    assert initial['complete'] is False and initial['active'] == 'tests-00-new-order'
    assert initial['failure'] == "AssertionError(('tests-00-new-order', 101))"
    assert 'activeCommand' not in initial
    assert initial['preparationSha256'] == sha(archive/'preparation.json')
    assert initial['sourcePreparation'] == original
    assert initial['stages'] == [record['failedStage']]
    stage = initial['stages'][0]
    focused = original['focused'][0]
    assert focused['name'] == 'new-order' and focused['target'] == ['--lib'] and focused['selector'] == 'owner_order_tests'
    assert not focused.get('features') and not focused.get('exact', False) and not focused.get('ignored', False)
    assert stage['stage'] == 'tests-00-new-order' and stage['exit'] == 101 and 'passedTests' not in stage
    assert stage['cwd'] == str(ROOT) and stage['argv'] == ['/usr/bin/cargo', 'test', '--offline', '--locked',
        '--lib', '--target', 'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', str(INITIAL_RAW/'test-target'),
        '--manifest-path', str(CRATE/'Cargo.toml'), 'owner_order_tests', '--', '--test-threads=1']
    for suffix in ['stdout', 'stderr']:
        assert stage[suffix+'Sha256'] == sha(INITIAL_RAW/(stage['stage']+'.'+suffix))
    assert (INITIAL_RAW/'tests-00-new-order.stdout').read_bytes() == b''
    errors = (INITIAL_RAW/'tests-00-new-order.stderr').read_text()
    assert re.findall(r'^error\[(\w+)\]', errors, re.M) == ['E0624']
    assert 'method `set_threads_with_affinity` is private' in errors
    assert re.findall(r'^\s*--> (src/[^:]+):', errors, re.M) == ['src/ordinary/owner_order_tests.rs']
    assert 'could not compile' in errors and 'running ' not in errors and 'test result:' not in errors
    assert not any((INITIAL_RAW/name).exists() for name in ['rook2-candidate', 'candidate-build', 'cold', 'comparison',
        'candidate-build.stdout', 'candidate-build.stderr', 'collect.stdout', 'collect.stderr'])
    assert sorted(p.name for p in INITIAL_RAW.glob('tests-*.stdout')) == ['tests-00-new-order.stdout']
    assert sorted(p.name for p in INITIAL_RAW.glob('tests-*.stderr')) == ['tests-00-new-order.stderr']
    start, deadline = initial['pipelineStartMonotonicNs'], initial['pipelineDeadlineMonotonicNs']
    assert start == record['originalPipelineStartMonotonicNs'] == binding['originalPipelineStartMonotonicNs']
    assert deadline == record['originalPipelineDeadlineMonotonicNs'] == binding['originalPipelineDeadlineMonotonicNs'] == start+1800*10**9
    assert start <= stage['startedMonotonicNs'] < stage['endedMonotonicNs'] <= initial['endedMonotonicNs'] < deadline
    assert stage['deadlineMonotonicNs'] == min(deadline, stage['startedMonotonicNs']+focused.get('limitSeconds', 300)*10**9)
    assert initial['protectedArtifacts'] == original['protectedArtifacts'] == prepared['protectedArtifacts']
    for key in ['candidateCrate', 'controlCrate', 'baseSourceCheckpoint', 'controlSource', 'sourceChanges',
            'sourceAdded', 'sourceRemoved', 'focused', 'coldChecks', 'cases', 'names', 'flag', 'pipelineSeconds', 'perLifeSeconds']:
        assert original[key] == prepared[key], key
    changed = sorted(name for name in original['candidateSource'] if original['candidateSource'][name] != prepared['candidateSource'][name])
    assert original['candidateSource'].keys() == prepared['candidateSource'].keys()
    assert changed == ['src/ordinary/owner_order_tests.rs']
    old_test = archive/'failed-owner-order-tests.rs'
    assert sha(old_test) == original['candidateSource'][changed[0]]
    old, new = old_test.read_text(), (CRATE/changed[0]).read_text()
    needle = 'search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();'
    assert old.count(needle) == 1 and old.replace(needle, 'search.evaluator.set_threads(3).unwrap();') == new
    # Recheck original tool/input pins against the immutable archived copies.
    for item, digest in original['inputSha256'].items():
        source = Path(item)
        saved = archive/source.relative_to(HERE) if source.is_relative_to(HERE) else source
        assert sha(saved) == digest, saved
    for item, digest in original['reusedEvidenceSha256'].items():
        assert sha(item) == digest, item
    house = read(INITIAL_RAW/'housekeeping-pipeline.json')
    assert house['failure'] is None and house['restored'] is not None
    assert house['helperCpus'] == house['postRestoreSelfAffinity'] == sorted(HELPERS) and len(house['applies']) == 1
    event = house['applies'][0]
    assert event['cpus'] == event['selfAffinity'] == sorted(HELPERS)
    original_masks = {(r['pid'], r['tid'], r['starttime']): r['before'] for r in event['selectedTasks']}
    leader_masks = {r['pid']: r['before'] for r in event['selectedTasks'] if r['pid'] == r['tid']}
    assert all(r['after'] == sorted(HELPERS) for r in event['selectedTasks'])
    for row in house['restored']:
        key = row['pid'], row['tid'], row['starttime']
        if key in original_masks:
            assert not row['inheritedNewThread'] and row['restored'] == original_masks[key]
        else:
            assert row['inheritedNewThread'] and row['restored'] == leader_masks[row['pid']]
    return dict(schema='rook2-owner-early-order-continuation-v1', originalRaw=str(INITIAL_RAW),
        repair=dict(path=str(path), sha256=binding['sha256']), archiveSha256=pins,
        originalFailure=initial['failure'], failedStage=stage, testsPreviouslyExecuted=0, replayLivesPreviouslyExecuted=0,
        originalPipelineStartMonotonicNs=start, originalPipelineDeadlineMonotonicNs=deadline,
        originalEndedMonotonicNs=initial['endedMonotonicNs'], originalHousekeepingSha256=sha(INITIAL_RAW/'housekeeping-pipeline.json'))


def continuation_state(root, state, prepared):
    if 'repair' not in prepared:
        assert 'continuation' not in state and 'continuationStartMonotonicNs' not in state
        return None
    admitted = repair_admission(prepared['repair'], prepared)
    assert Path(root).resolve() == CONTINUATION_RAW and state['continuation'] == admitted
    assert state['pipelineStartMonotonicNs'] == admitted['originalPipelineStartMonotonicNs']
    assert state['pipelineDeadlineMonotonicNs'] == admitted['originalPipelineDeadlineMonotonicNs']
    assert admitted['originalEndedMonotonicNs'] <= state['continuationStartMonotonicNs'] < state['pipelineDeadlineMonotonicNs']
    return admitted


def preparation(path):
    value = read(path)
    assert value['schema'] == 'rook2-owner-early-order-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    assert before == read(HERE.parent/'single-owner-own-pgo/preparation.json')['candidateSource'] and len(before) == 69
    assert value['controlSource'] == before and value['candidateSource'] == after
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == value['sourceChanges']
    assert sorted(after.keys()-before.keys()) == value['sourceAdded']
    assert sorted(before.keys()-after.keys()) == value['sourceRemoved'] == []
    assert value['cases'] == CASES and value['names'] == NAMES
    assert value['flag'] == FLAG and value['pipelineSeconds'] == 1800 and value['perLifeSeconds'] == 180
    focused = value['focused']
    assert isinstance(focused, list) and focused
    assert len({row['name'] for row in focused}) == len(focused)
    for row in focused:
        assert row['name'].replace('-', '').replace('_', '').isalnum()
        assert row['target'] in [['--lib'], ['--bin', 'rook2']] and row['selector']
        assert row['expectedTests'] == sorted(set(row['expectedTests']))
        assert len(row['expectedTests']) == row['expectedPassed'] > 0
        assert 0 < row.get('limitSeconds', 300) <= 300
        features = row.get('features', [])
        assert isinstance(features, list) and len(features) == len(set(features))
        assert all(isinstance(feature, str) and feature and all(c.isalnum() or c in '-_' for c in feature)
                   for feature in features)
        for flag in ['exact', 'ignored']:
            assert type(row.get(flag, False)) is bool
    cold = value.get('coldChecks', [])
    assert isinstance(cold, list) and len({row['name'] for row in cold}) == len(cold)
    for row in cold:
        assert row['name'].replace('-', '').replace('_', '').isalnum()
        assert isinstance(row['options'], list) and all(isinstance(option, str) for option in row['options'])
        assert row['mask'] and set(row['mask']) <= set(range(16))
        assert type(row['expectedExit']) is int and row['expectedExit'] >= 0
        assert isinstance(row['expectedStdout'], str) and isinstance(row['expectedStderr'], str)
        assert 0 < row.get('limitSeconds', 10) <= 30
    assert value['protectedArtifacts'] == baseline()
    for item in code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch']:
        assert value['inputSha256'][str(item)] == sha(item), item
    for section in ['inputSha256', 'reusedEvidenceSha256']:
        for item, digest in value[section].items():
            assert sha(item) == digest, item
    for item in reused_paths():
        assert value['reusedEvidenceSha256'][str(item)] == sha(item), item
    policy = read(HERE/'policy.json')
    for key, expected in dict(cases=CASES, names=NAMES, flag=FLAG, replayLives=60, measuredLives=45,
            idleProbes=5, warmupsPerCell=1, measuredPerCell=3, pipelineSeconds=1800, perLifeSeconds=180,
            ownerCpu=14, helperCpus=[6,4], housekeepingCpus=sorted(HELPERS), pgo=False).items():
        assert policy[key] == expected, key
    if 'repair' in value:
        repair_admission(value['repair'], value)
    return value


def admission(directory, image, prepared):
    old, old_options = admit_build(CONTROL_BUILD, CONTROL_IMAGE, CONTROL_CRATE, prepared['controlSource'])
    new, new_options = admit_build(directory, image, CRATE, prepared['candidateSource'])
    assert old_options == new_options
    for tool in ['rustc', 'cargo']:
        assert old['toolchain'][tool] == new['toolchain'][tool]
        assert old['toolchain'][tool+'_executable_sha256'] == new['toolchain'][tool+'_executable_sha256']
    return old, new
