#!/usr/bin/env python3
"""Bind the standalone probe, fixture, controls and fixed plan without executing them."""
import difflib
import json
import subprocess
import sys

sys.dont_write_bytecode = True


def forbidden(*_args, **_kwargs):
    raise AssertionError('source freeze cannot launch a process')


for name in ['Popen', 'run', 'call', 'check_call', 'check_output']:
    setattr(subprocess, name, forbidden)

from common import (HERE, CRATE, CONTROL_CRATE, WORKLOADS, FIXTURE, FORMAT,
                    MODES, WARMUP, MEASURE, ROUNDS, LIMITS, baseline, code_paths,
                    preparation, read, reused_paths, sha, snapshot)

CHANGED = ['src/lib.rs']
ADDED = ['src/bin/rook2-priority-probe.rs', 'src/priority_probe.rs']
LIB_TESTS = [
    'priority_probe::tests::priority_probe_helper_panic_joins_before_borrow_returns',
    'priority_probe::tests::priority_probe_invalid_slot_and_epoch_do_not_publish',
    'priority_probe::tests::priority_probe_owner_panic_drains_borrow_and_allows_real_reuse',
    'priority_probe::tests::priority_probe_partition_mixed_ties_boundary_sizes',
    'priority_probe::tests::priority_probe_slot_parity_reuse_and_scoped_receipt',
]
DRIVER_TESTS = [
    'tests::priority_probe_fixture_material_follows_actual_root_side_and_coordinate_history',
]


def main():
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    leader = read(HERE.parent/'single-owner-own-pgo/preparation.json')
    assert before == leader['candidateSource'] and len(before) == 69
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == CHANGED
    assert sorted(after.keys()-before.keys()) == ADDED
    assert sorted(before.keys()-after.keys()) == []
    changes = []
    for name in sorted(CHANGED+ADDED):
        old = (CONTROL_CRATE/name).read_text().splitlines(True) if name in before else []
        new = (CRATE/name).read_text().splitlines(True)
        changes.extend(difflib.unified_diff(old, new, fromfile='a/'+name if name in before else '/dev/null',
                                            tofile='b/'+name, n=0))
    (HERE/'source.patch').write_text(''.join(changes))
    inputs = code_paths()+[HERE/'plan.md', HERE/'policy.json', HERE/'source.patch', WORKLOADS, FIXTURE]
    reused = reused_paths()+[
        HERE.parent/'owner-phases/report.md', HERE.parent/'owner-phases/closure.json',
        HERE.parent/'owner-early-order/report.md', HERE.parent/'owner-early-order/closure.json',
    ]
    focused = [
        dict(name='worker', target=['--lib'], selector='priority_probe::tests',
             expectedTests=LIB_TESTS, expectedPassed=len(LIB_TESTS), limitSeconds=300),
        dict(name='fixture', target=['--bin', 'rook2-priority-probe'],
             selector='tests::priority_probe_fixture_material_follows_actual_root_side_and_coordinate_history',
             expectedTests=DRIVER_TESTS, expectedPassed=len(DRIVER_TESTS), limitSeconds=300),
    ]
    value = dict(schema='rook2-priority-batch-probe-preparation-v1', candidateCrate=str(CRATE),
        controlCrate=str(CONTROL_CRATE), baseSourceCheckpoint=leader['sourceCheckpoint'],
        controlSource=before, candidateSource=after, sourceChanges=CHANGED, sourceAdded=ADDED,
        sourceRemoved=[], binaryName='rook2-priority-probe', focused=focused, modes=MODES,
        rounds=ROUNDS, warmup=WARMUP, measure=MEASURE, limits=LIMITS,
        fixture=dict(path=str(WORKLOADS), sha256=sha(WORKLOADS), cases=54, format=FORMAT,
                     stdinPath=str(FIXTURE), stdinSha256=sha(FIXTURE)),
        protectedArtifacts=baseline(), inputSha256={str(path): sha(path) for path in sorted(set(inputs))},
        reusedEvidenceSha256={str(path): sha(path) for path in sorted(set(reused))},
        scope='One generic standalone priority kernel; released roots, synthetic learning/hints, '
              'repeated warm contexts and per-call descriptor publication. No Search, PGO, '
              'automatic adoption or performance qualification.')
    path = HERE/'preparation.json'
    path.write_text(json.dumps(value, indent=2)+'\n')
    assert preparation(path) == value
    print(json.dumps(dict(sourceFiles=len(after), focusedTests=len(LIB_TESTS)+len(DRIVER_TESTS),
                          lives=ROUNDS*len(MODES), protectedArtifacts=len(value['protectedArtifacts']),
                          preparationSha256=sha(path)), indent=2))


if __name__ == '__main__':
    main()
