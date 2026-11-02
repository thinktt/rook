#!/usr/bin/env python3
"""Freeze the reviewed source, controls and fixed comparison; launches no processes."""
import difflib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True


def forbidden(*_args, **_kwargs):
    raise AssertionError('source freeze cannot launch a process')


for name in ['Popen', 'run', 'call', 'check_call', 'check_output']:
    setattr(subprocess, name, forbidden)

from common import (HERE, CRATE, CONTROL_CRATE, CASES, NAMES, FLAG, baseline,
                    code_paths, preparation, read, reused_paths, sha, snapshot)

CHANGED = ['src/bin/rook2.rs', 'src/evaluator.rs', 'src/ordinary.rs', 'src/session.rs']
ADDED = ['src/evaluator/owner_order_tests.rs', 'src/ordinary/owner_order_tests.rs']
GROUPS = [
    ('evaluator-inventory', 'evaluator::owner_inventory_tests', 'evaluator/owner_inventory_tests.rs'),
    ('ordinary-inventory', 'ordinary::owner_inventory_tests', 'ordinary/owner_inventory_tests.rs'),
    ('evaluator-q', 'evaluator::q_inventory_tests', 'evaluator/q_inventory_tests.rs'),
    ('quiescence-q', 'quiescence::q_inventory_tests', 'quiescence/q_inventory_tests.rs'),
    ('activation', 'evaluator::activation_tests', 'evaluator/activation_tests.rs'),
    ('colors', 'evaluator::colors_tests', 'evaluator/colors_tests.rs'),
]


def tests(module, file):
    source = (CRATE/'src'/file).read_text()
    names = re.findall(r'#\[test\]\s*fn\s+(\w+)\s*\(', source)
    assert names and len(names) == len(set(names)), file
    return [module+'::'+name for name in names]


def row(name, selector, names, features=None):
    value = dict(name=name, target=['--lib'], selector=selector,
                 expectedTests=sorted(names), expectedPassed=len(names), limitSeconds=300)
    if features:
        value['features'] = features
    return value


def main():
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    leader = read(HERE.parent/'single-owner-own-pgo/preparation.json')
    failed = Path('/home/legolas/rook2-experiments/owner-early-order-20261101-01')
    repair_path = failed/'repair-01/repair.json'
    repair = read(repair_path)
    assert repair['schema'] == 'rook2-owner-early-order-compile-repair-v1'
    assert repair['testsExecuted'] == repair['replayLivesExecuted'] == 0
    assert repair['failedStage']['exit'] == 101 and repair['failedStage']['stage'] == 'tests-00-new-order'
    assert time.monotonic_ns() < repair['originalPipelineDeadlineMonotonicNs']
    for path, digest in repair['frozenSha256'].items():
        assert sha(path) == digest, path
    prior = read(failed/'repair-01/preparation.json')['candidateSource']
    assert sorted(name for name in prior if prior[name] != after[name]) == ['src/ordinary/owner_order_tests.rs']
    old_test = (failed/'repair-01/failed-owner-order-tests.rs').read_text()
    old_call = 'search.evaluator.set_threads_with_affinity(3, || Ok(3)).unwrap();'
    assert old_test.count(old_call) == 1
    assert old_test.replace(old_call, 'search.evaluator.set_threads(3).unwrap();') == (CRATE/'src/ordinary/owner_order_tests.rs').read_text()
    assert before == leader['candidateSource'] and len(before) == 69
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == CHANGED
    assert sorted(after.keys()-before.keys()) == ADDED and not (before.keys()-after.keys())
    ordering = tests('evaluator::owner_order_tests', 'evaluator/owner_order_tests.rs')
    ordering += tests('ordinary::owner_order_tests', 'ordinary/owner_order_tests.rs')
    focused = [row('new-order', 'owner_order_tests', ordering),
               row('transaction-fallback', 'owner_order_tests', ordering, ['branch-transactions'])]
    focused += [row(name, module, tests(module, file)) for name, module, file in GROUPS]
    changes = []
    for name in sorted(CHANGED+ADDED):
        old = (CONTROL_CRATE/name).read_text().splitlines(True) if name in before else []
        new = (CRATE/name).read_text().splitlines(True)
        changes.extend(difflib.unified_diff(old, new, fromfile='a/'+name if name in before else '/dev/null',
                                            tofile='b/'+name, n=0))
    (HERE/'source.patch').write_text(''.join(changes))
    hooks = ['--owner-local-inventory', '--q-owner-local-inventory', FLAG, '--inspect-threads']
    cold = [dict(name='threads-one', options=['--threads=1', *hooks], mask=[14], expectedExit=0,
                 expectedStdout='{"requested_threads":1,"configured_threads":1}\n', expectedStderr='', limitSeconds=10),
            dict(name='threads-three', options=['--threads=3', *hooks], mask=[4,6,14], expectedExit=0,
                 expectedStdout='{"requested_threads":3,"configured_threads":3}\n', expectedStderr='', limitSeconds=10)]
    inputs = code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch', repair_path]
    inputs += [Path(path) for path in repair['frozenSha256']]
    evidence = reused_paths()+[HERE.parent/'owner-phases/report.md', HERE.parent/'owner-phases/results.json',
                               HERE.parent/'owner-phases/closure.json']
    evidence += [repair_path]+[Path(path) for path in repair['frozenSha256']]
    value = dict(schema='rook2-owner-early-order-preparation-v1', candidateCrate=str(CRATE),
        controlCrate=str(CONTROL_CRATE), baseSourceCheckpoint=leader['sourceCheckpoint'],
        controlSource=before, candidateSource=after, sourceChanges=CHANGED, sourceAdded=ADDED, sourceRemoved=[],
        focused=focused, coldChecks=cold, cases=CASES, names=NAMES, flag=FLAG, pipelineSeconds=1800,
        perLifeSeconds=180, protectedArtifacts=baseline(),
        repair=dict(path=str(repair_path), sha256=sha(repair_path),
                    originalPipelineStartMonotonicNs=repair['originalPipelineStartMonotonicNs'],
                    originalPipelineDeadlineMonotonicNs=repair['originalPipelineDeadlineMonotonicNs']),
        inputSha256={str(path): sha(path) for path in sorted(set(inputs))},
        reusedEvidenceSha256={str(path): sha(path) for path in sorted(set(evidence))},
        scope='One fixed generic early ordinary-order comparison; no timed activation census, PGO, qualification or adoption.')
    destination = HERE/'preparation.json'
    destination.write_text(json.dumps(value, indent=2)+'\n')
    assert preparation(destination) == value
    print(json.dumps(dict(sourceFiles=len(after), focusedRows=len(focused),
                          focusedExecutions=sum(item['expectedPassed'] for item in focused),
                          coldChecks=len(cold), replayLives=60, idleProbes=5,
                          protectedArtifacts=len(value['protectedArtifacts']),
                          preparationSha256=sha(destination)), indent=2))


if __name__ == '__main__':
    main()
