"""Fixed standalone priority probe identities and released-root input extraction."""
import ast
import copy
import importlib.util
from pathlib import Path
import re
import sys
import tomllib

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRATE = Path('/home/legolas/rook2-experiments/workspaces/priority-batch-probe-20261101-01')
CONTROL_CRATE = Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
WORKLOADS = Path('/home/legolas/king-spec/conformance/profiling/workloads.json')
FIXTURE = Path('/home/legolas/rook2-experiments/priority-batch-probe-fixture-20261101.txt')
FORMAT = 'id avd ownP ownN ownB ownR ownQ oppP oppN oppB oppR oppQ moves...'
MODES = ['native1', 'refactored1', 'idle2', 'split2']
WARMUP, MEASURE, ROUNDS = 10000, 200000, 3
LIMITS = dict(totalSeconds=900, perLifeSeconds=120, buildSeconds=300)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


epoch = module('priority_probe_epoch_tools', HERE.parent/'epoch-colors/common.py')
sha, read, write, snapshot = epoch.sha, epoch.read, epoch.write, epoch.snapshot
HELPERS, BUILD_ADAPTER, housekeeping, dist = epoch.HELPERS, epoch.BUILD_ADAPTER, epoch.housekeeping, epoch.dist


def fixture_bytes():
    """Pure extraction: IDs, numeric material settings and supplied history only."""
    cases = read(WORKLOADS)['cases']
    assert len(cases) == len({case['id'] for case in cases}) == 54
    lines = []
    for case in cases:
        assert re.fullmatch(r'profile-\d{2}', case['id'])
        assert case['position']['initial'] == 'standard-start'
        parameters = case['personality']['parameters']
        assert case['personality']['resetToDefaults'] is True
        assert parameters['myk'] == parameters['opk'] == 0
        numbers = [parameters[key] for key in ['avd', 'myp', 'myn', 'myb', 'myr', 'myq', 'opp', 'opn', 'opb', 'opr', 'opq']]
        assert all(type(value) is int for value in numbers)
        moves = case['position']['moves']
        assert all(isinstance(move, str) and re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?', move) for move in moves)
        lines.append(' '.join([case['id'], *map(str, numbers), *moves]))
    return ('\n'.join(lines)+'\n').encode('ascii')


def schedule():
    return [dict(round=rotation+1, mode=mode) for rotation in range(ROUNDS)
            for mode in MODES[rotation:]+MODES[:rotation]]


def baseline():
    retained = Path('/home/legolas/rook2-experiments/single-owner-own-pgo-20261028-01')
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    pin = concise['fullTerminalAudit']
    assert concise['complete'] and sha(pin['path']) == pin['sha256']
    closed = read(pin['path'])
    assert closed['complete']
    values = dict(closed['protectedArtifacts'])
    values[str(retained/'rook2-pgo')] = 'c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
    values[str(retained/'training/merged.profdata')] = '1a81bdacaeee3ac4b949cb495f8a99f0d68c96579cca4e7b807f83a501169910'
    for path, digest in values.items():
        assert sha(path) == digest, path
    return values


def code_paths():
    return sorted(set([HERE/name for name in ['common.py', 'pipeline.py', 'reconcile.py', 'freeze_source.py']]
                      + epoch.code_paths()+[HERE.parent/'owner-phases/pipeline.py', HERE.parent/'owner-early-order/reconcile.py']))


def reused_paths():
    concise = read(HERE.parent/'single-owner-own-pgo/closure.json')
    return [HERE.parent/'single-owner-own-pgo/preparation.json', HERE.parent/'single-owner-own-pgo/closure.json',
            Path(concise['fullTerminalAudit']['path'])]


def preparation(path):
    value = read(path)
    assert value['schema'] == 'rook2-priority-batch-probe-preparation-v1'
    assert value['candidateCrate'] == str(CRATE) and value['controlCrate'] == str(CONTROL_CRATE)
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    assert before == read(HERE.parent/'single-owner-own-pgo/preparation.json')['candidateSource'] and len(before) == 69
    assert value['controlSource'] == before and value['candidateSource'] == after
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == value['sourceChanges']
    assert sorted(after.keys()-before.keys()) == value['sourceAdded']
    assert sorted(before.keys()-after.keys()) == value['sourceRemoved'] == []
    assert isinstance(value['binaryName'], str) and value['binaryName'] and '/' not in value['binaryName']
    assert value['modes'] == MODES and value['rounds'] == ROUNDS and value['warmup'] == WARMUP and value['measure'] == MEASURE
    assert value['limits'] == LIMITS
    assert value['fixture'] == dict(path=str(WORKLOADS), sha256=sha(WORKLOADS), cases=54, format=FORMAT,
        stdinPath=str(FIXTURE), stdinSha256=sha(FIXTURE))
    assert FIXTURE.read_bytes() == fixture_bytes()
    assert value['focused']
    for row in value['focused']:
        assert row['name'].replace('-', '').replace('_', '').isalnum()
        assert row['target'] in [['--lib'], ['--bin', value['binaryName']]] and row['selector']
        assert row['expectedTests'] == sorted(set(row['expectedTests']))
        assert len(row['expectedTests']) == row['expectedPassed'] > 0
        assert 0 < row.get('limitSeconds', 300) <= 300
        assert isinstance(row.get('features', []), list)
    assert len({row['name'] for row in value['focused']}) == len(value['focused'])
    assert value['protectedArtifacts'] == baseline()
    for item in code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch', WORKLOADS, FIXTURE]:
        assert value['inputSha256'][str(item)] == sha(item), item
    for section in ['inputSha256', 'reusedEvidenceSha256']:
        for item, digest in value[section].items():
            assert sha(item) == digest, item
    for item in reused_paths():
        assert value['reusedEvidenceSha256'][str(item)] == sha(item), item
    policy = read(HERE/'policy.json')
    for key, expected in dict(modes=MODES, rounds=3, warmup=10000, measure=200000, nativeLives=12,
            ownerCpu=14, helperCpu=6, housekeepingCpus=sorted(HELPERS), unusedOwnedSiblings=[15,7],
            totalSeconds=900, perLifeSeconds=120, pgo=False, search=False).items():
        assert policy[key] == expected, key
    return value


def admit_build(directory, image, prepared):
    receipt = read(directory/'receipt.json')
    assert receipt['schema'] == 'rook2-development-build-v1' and receipt['cargo_exit_code'] == 0
    assert receipt['outcome'] == 'build-succeeded-with-stable-input-snapshot'
    assert receipt['crate'] == str(CRATE) and receipt['binary_name'] == prepared['binaryName']
    assert receipt['mode'] == 'generic' and receipt['target_cpu'] == 'x86-64'
    assert receipt['target_triple'] == 'x86_64-unknown-linux-gnu' and receipt['pgo']['mode'] == 'none'
    assert receipt['rust_flags'] == ['-C', 'target-cpu=x86-64']
    assert receipt['source_sha256_before'] == receipt['source_sha256_after'] == prepared['candidateSource'] == snapshot(CRATE)
    assert receipt['tool_sha256_before'] == receipt['tool_sha256_after']
    assert receipt['cargo_config_sha256_before'] == receipt['cargo_config_sha256_after']
    assert receipt['source_identity_unchanged'] and receipt['tool_identity_unchanged'] and receipt['cargo_config_unchanged']
    assert receipt['initial_affinity'] == receipt['build_affinity'] == receipt['restored_affinity'] == sorted(HELPERS)
    assert receipt['affinity_adapter']['path'] == str(BUILD_ADAPTER) and receipt['affinity_adapter']['sha256'] == sha(BUILD_ADAPTER)
    assert receipt['helper_sha256'] == sha(ROOT/'tools/build.py')
    assert 'release: 1.85.1\n' in receipt['toolchain']['rustc']['stdout']
    assert 'LLVM version: 19.1.7\n' in receipt['toolchain']['rustc']['stdout']
    for name, digest in (prepared['candidateSource'] | receipt['tool_sha256_before']).items():
        assert sha(directory/'source-before'/name) == digest
    assert tomllib.loads((directory/'source-before/Cargo.toml').read_text())['profile']['release'] == {
        'opt-level':3, 'lto':'thin', 'codegen-units':1, 'panic':'abort', 'debug':1}
    assert sha(image) == receipt['binary_output']['sha256'] == sha(receipt['binary_output']['path'])
    effective_options(directory, prepared['binaryName'])
    return receipt


def effective_options(directory, binary_name):
    """Use the epoch verbose-command checker, changing only binary identity."""
    tree = ast.parse((HERE.parent/'epoch-colors/common.py').read_text())
    node = copy.deepcopy(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'effective_options'))
    class BinaryIdentity(ast.NodeTransformer):
        def visit_Compare(self, value):
            if isinstance(value.left, ast.Constant) and value.left.value == '--crate-name rook2 ':
                return ast.copy_location(ast.parse("any('--crate-name '+name+' ' in line for name in ['rook2', binary_name.replace('-', '_')])", mode='eval').body, value)
            return self.generic_visit(value)
        def visit_Constant(self, value):
            if value.value == 'src/bin/rook2.rs':
                return ast.copy_location(ast.parse("'src/bin/'+binary_name+'.rs'", mode='eval').body, value)
            return value
    node = BinaryIdentity().visit(node)
    namespace = dict(vars(epoch), binary_name=binary_name)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                 str(HERE.parent/'epoch-colors/common.py'), 'exec'), namespace)
    return namespace['effective_options'](directory)
