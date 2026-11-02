#!/usr/bin/env python3
"""Bind the reviewed source and fixed diagnostic plan; launches no processes."""
import difflib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True


def forbidden(*_args, **_kwargs):
    raise AssertionError('source freeze cannot launch a process')


for name in ['Popen', 'run', 'call', 'check_call', 'check_output']:
    setattr(subprocess, name, forbidden)

from common import (HERE, CRATE, CONTROL_CRATE, OPTIONS, MODES, baseline,
                    code_paths, preparation, read, reused_paths, sha, snapshot)

CHANGED = [
    'src/bin/rook2.rs', 'src/evaluator.rs', 'src/lib.rs', 'src/ordinary.rs',
    'src/quiescence.rs', 'src/remembered.rs', 'src/tactical.rs', 'src/timed.rs',
]
TESTS = [
    'evaluator::tests::owner_phase_child_and_null_preserve_native_results',
    'evaluator::tests::owner_phase_coherent_and_supplied_map_routing',
    'owner_phase::tests::cold_outcome_and_stop_close',
    'owner_phase::tests::overlap_rejection_and_saturation_are_sticky',
    'owner_phase::tests::stride_modes_reset_and_bounds',
    'remembered::tests::owner_phase_tt_observation_preserves_results_and_all_record_fields',
    'tactical::tests::owner_phase_order_modes_keep_callback_order_and_native_permutation',
    'tactical::tests::owner_phase_order_uses_current_parent_inputs_and_learning',
]


def main():
    before, after = snapshot(CONTROL_CRATE), snapshot(CRATE)
    leader = read(HERE.parent/'single-owner-own-pgo/preparation.json')
    assert before == leader['candidateSource'] and len(before) == 69
    assert sorted(name for name in before.keys() & after.keys() if before[name] != after[name]) == CHANGED
    assert sorted(after.keys()-before.keys()) == ['src/owner_phase.rs']
    assert sorted(before.keys()-after.keys()) == []
    changes = []
    for name in sorted(CHANGED+['src/owner_phase.rs']):
        old = (CONTROL_CRATE/name).read_text().splitlines(True) if name in before else []
        new = (CRATE/name).read_text().splitlines(True)
        changes.extend(difflib.unified_diff(old, new, fromfile='a/'+name if name in before else '/dev/null',
                                            tofile='b/'+name, n=0))
    (HERE/'source.patch').write_text(''.join(changes))
    inputs = code_paths()+[HERE/'freeze_source.py', HERE/'plan.md', HERE/'policy.json', HERE/'source.patch',
        Path('/home/legolas/agent-memos/imp2-owner-phase-derivative-plan-20261101.md')]
    value = dict(schema='rook2-owner-phases-preparation-v1', candidateCrate=str(CRATE),
        controlCrate=str(CONTROL_CRATE), baseSourceCheckpoint=leader['sourceCheckpoint'],
        controlSource=before, candidateSource=after, sourceChanges=CHANGED,
        sourceAdded=['src/owner_phase.rs'], sourceRemoved=[],
        focused=dict(target=['--lib'], selector='owner_phase', expectedTests=TESTS, expectedPassed=len(TESTS)),
        case='profile-35', options=OPTIONS, modes=MODES, pipelineSeconds=900, perLifeSeconds=180,
        protectedArtifacts=baseline(), inputSha256={str(path): sha(path) for path in sorted(set(inputs))},
        reusedEvidenceSha256={str(path): sha(path) for path in reused_paths()},
        scope='One generic source-derivative image; focused controls and three original35 lives. '
              'No unchanged-c242 attribution, PGO, automatic adoption or performance qualification.')
    path = HERE/'preparation.json'
    path.write_text(json.dumps(value, indent=2)+'\n')
    assert preparation(path) == value
    print(json.dumps(dict(sourceFiles=len(after), focusedTests=len(TESTS), replayLives=len(MODES),
                          protectedArtifacts=len(value['protectedArtifacts']),
                          preparationSha256=sha(path)), indent=2))


if __name__ == '__main__':
    main()
