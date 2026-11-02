"""Fixed TT-prefetch screen; reuse the saved strict replay and placement tools."""
import importlib.util
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRATE = Path('/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01')
OLD = HERE.parent/'owner-early-order'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


# This import starts no process. In particular, the old continuation/repair and
# idle paths are never called. Its adapter already binds the unchanged auditor
# to the reviewed wait4 supervisor, input gate and exact per-thread placement.
saved = module('tt_prefetch_saved_common', OLD/'common.py')
sha, read, write, snapshot = saved.sha, saved.read, saved.write, saved.snapshot
HELPERS, ACCOUNT, GATE, TAP, SPEC = saved.HELPERS, saved.ACCOUNT, saved.GATE, saved.TAP, saved.SPEC
BUILD_ADAPTER = saved.BUILD_ADAPTER
CONTROL_CRATE, CONTROL_BUILD = saved.CONTROL_CRATE, saved.CONTROL_BUILD
CONTROL_IMAGE, CONTROL_SHA = saved.CONTROL_IMAGE, saved.CONTROL_SHA
housekeeping, audit, audit_placement = saved.housekeeping, saved.audit, saved.audit_placement
native_receipt, image_layout, dist = saved.native_receipt, saved.image_layout, saved.dist
admit_build, baseline, reused_paths = saved.admit_build, saved.baseline, saved.reused_paths
run_lifetime, readiness, readiness_summary = saved.run_lifetime, saved.readiness, saved.readiness_summary
CASES = ['profile-35', 'profile-08', 'profile-43']
NAMES = ['preserved1', 'preserved3', 'off1', 'on1', 'off3', 'on3']
FLAG = '--tt-prefetch'
METRICS = saved.METRICS
PIPELINE_SECONDS = 1800
LIMITS = dict(perLifeSeconds=180, totalSeconds=1800, supervisorPlacementSeconds=10, inputGateSeconds=12)
saved.collector.LIMITS = LIMITS
CHANGED = ['src/bin/rook2.rs', 'src/engine.rs', 'src/ordinary.rs', 'src/remembered.rs', 'src/session.rs']
ADDED = ['src/ordinary/tt_prefetch_tests.rs']
TESTS = sorted([
    'engine::tt_prefetch_tests::tt_prefetch_option_survives_host_conversion_and_table_replacement',
    'session::tt_prefetch_tests::tt_prefetch_session_default_host_roundtrip_and_active_rejection',
    'remembered::tt_prefetch_tests::tt_prefetch_offsets_cover_only_live_group_endpoints_and_never_mutate_records',
    'ordinary::tt_prefetch_tests::tt_prefetch_default_off_and_native_ordinary_gate_are_exact',
    'ordinary::tt_prefetch_tests::tt_prefetch_special_children_use_real_ep_castle_promotion_rights_and_group_identity',
    'ordinary::tt_prefetch_tests::tt_prefetch_actual_main_recursion_preserves_output_work_and_all_observed_state',
    'ordinary::tt_prefetch_tests::tt_prefetch_special_root_searches_preserve_on_off_result_and_state',
])


def focused():
    return [dict(name=name, target=['--lib'], selector='tt_prefetch', expectedTests=TESTS,
                 expectedPassed=7, limitSeconds=300, features=features)
            for name, features in [('tt-prefetch', []), ('transaction-fallback', ['branch-transactions'])]]


def variants(image):
    values = {}
    for name in NAMES:
        budget = 1 if name.endswith('1') else 3
        values[name] = dict(path=str(CONTROL_IMAGE if name.startswith('preserved') else image),
            budget=budget, report=True, options=['--threads='+str(budget),
                '--owner-local-inventory', '--q-owner-local-inventory']+([FLAG] if name.startswith('on') else []))
    return values


def schedule():
    rows = []
    for case in CASES:
        rows += [dict(case=case, variant=name, warmup=True, repeat=0) for name in NAMES]
        for rotation in range(3):
            rows += [dict(case=case, variant=name, warmup=False, repeat=rotation+1)
                     for name in NAMES[rotation:]+NAMES[:rotation]]
    assert len(rows) == 72
    return rows


def code_paths():
    own = [HERE/name for name in ['common.py', 'pipeline.py', 'collect.py', 'reconcile.py',
                                  'freeze_source.py', 'lowering.py']]
    return sorted(set(own+saved.code_paths()+[HERE.parent/'owner-phases/pipeline.py']))


def preparation(path):
    value = read(path)
    assert value['schema'] == 'rook2-tt-prefetch-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    assert len(before) == 69 and len(after) == 70
    assert before == read(HERE.parent/'single-owner-own-pgo/preparation.json')['candidateSource']
    assert value['controlSource'] == before and value['candidateSource'] == after
    assert sorted(n for n in before.keys() & after.keys() if before[n] != after[n]) == value['sourceChanges'] == CHANGED
    assert sorted(after.keys()-before.keys()) == value['sourceAdded'] == ADDED
    assert not before.keys()-after.keys() and value['sourceRemoved'] == []
    assert value['focused'] == focused() and value['protectedArtifacts'] == baseline()
    assert value['cases'] == CASES and value['names'] == NAMES and value['flag'] == FLAG
    assert value['pipelineSeconds'] == 1800 and value['perLifeSeconds'] == 180
    assert value['reviewedSource'] is True
    for required in code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch']:
        assert value['inputSha256'][str(required)] == sha(required), required
    for required in reused_paths():
        assert value['reusedEvidenceSha256'][str(required)] == sha(required), required
    for section in ['inputSha256', 'reusedEvidenceSha256']:
        for item, digest in value[section].items():
            assert sha(item) == digest, item
    policy = read(HERE/'policy.json')
    assert policy == dict(cases=CASES, names=NAMES, flag=FLAG, replayLives=72, measuredLives=54,
        idleProbes=0, warmupsPerCell=1, measuredPerCell=3, pipelineSeconds=1800, perLifeSeconds=180,
        ownerCpu=14, helperCpus=[6,4], housekeepingCpus=sorted(HELPERS), pgo=False,
        repeat=False, qualification=False, gainThreshold=None)
    return value


def admission(directory, image, prepared):
    old, old_options = admit_build(CONTROL_BUILD, CONTROL_IMAGE, CONTROL_CRATE, prepared['controlSource'])
    new, new_options = admit_build(directory, image, CRATE, prepared['candidateSource'])
    assert old_options == new_options
    for tool in ['rustc', 'cargo']:
        assert old['toolchain'][tool] == new['toolchain'][tool]
        assert old['toolchain'][tool+'_executable_sha256'] == new['toolchain'][tool+'_executable_sha256']
    return old, new


def clean_environment():
    env = {key: value for key, value in os.environ.items()
        if not key.startswith(('ROOK2_', 'CARGO_PROFILE_', 'OWNER_SAMPLER_')) and key not in
        ['LD_PRELOAD', 'LD_AUDIT', 'LLVM_PROFILE_FILE', 'RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS',
         'CARGO_BUILD_RUSTFLAGS', 'RUSTC_WRAPPER', 'RUSTC_WORKSPACE_WRAPPER']}
    env.update(PATH='/usr/bin:/bin', RUSTC='/usr/bin/rustc', RUSTFLAGS='-C target-cpu=x86-64', CARGO_INCREMENTAL='0')
    return env


def stage_specs(root, prepared_path, prepared):
    specs = []
    for index, row in enumerate(prepared['focused']):
        command = ['/usr/bin/cargo', 'test', '--offline', '--locked', '--lib', '--target',
            'x86_64-unknown-linux-gnu', '--jobs', '4', '--target-dir', str(root/'test-target'),
            '--manifest-path', str(CRATE/'Cargo.toml')]
        if row['features']:
            command += ['--features', ','.join(row['features'])]
        command += [row['selector'], '--', '--test-threads=1']
        specs.append((f'tests-{index:02d}-{row["name"]}', command, 300, row))
    specs += [
        ('candidate-build', ['/usr/bin/python3', str(BUILD_ADAPTER), '--crate', str(CRATE), '--mode', 'generic',
            '--bin', 'rook2', '--jobs', '4', '--output', str(root/'candidate-build')], 300, None),
        ('lowering', ['/usr/bin/python3', str(HERE/'lowering.py'), '--image', str(root/'rook2-candidate'),
            '--output', str(root/'lowering')], 60, None),
        ('cold', ['/usr/bin/python3', str(HERE/'pipeline.py'), '--preparation', str(prepared_path),
            '--output', str(root), '--cold-only'], 45, None),
        ('collect', ['/usr/bin/python3', str(HERE/'collect.py'), '--preparation', str(prepared_path),
            '--output', str(root)], 1800, None),
        ('audit', ['/usr/bin/python3', str(HERE/'reconcile.py'), str(root), '--during-pipeline'], 60, None),
    ]
    return specs
