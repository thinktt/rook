#!/usr/bin/env python3
"""Freeze only after parent review; starts no process or native experiment."""
import argparse
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode=True


def forbidden(*_args,**_kwargs):
    raise AssertionError('source freeze cannot start processes')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)

from common import (HERE, DEFAULT_CRATE, SOURCE_CHECKPOINT, TRAINING_MODES, NAMES,
    baseline, cases, code_paths, generic_evidence, preparation, read,
    reused_evidence_paths, sha, snapshot, write, recipe, saved_readiness_check)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed-source',action='store_true',required=True)
    args=parser.parse_args()
    path=HERE/'preparation.json'
    assert not path.exists(), 'immutable preparation already exists'
    source=snapshot(DEFAULT_CRATE)
    assert source==read(HERE.parent/'q-entry-position-borrow/source-ready.json')['sourceAfter'] and len(source)==71
    inputs=code_paths()+[HERE/'plan.md',HERE/'policy.json']
    inputs += [Path('/usr/bin')/name for name in ['python3','node','cargo','rustc','llvm-profdata-19']]
    value=dict(schema='rook2-q-entry-position-borrow-own-pgo-preparation-v1',reviewedSource=args.reviewed_source,
        candidateCrate=str(DEFAULT_CRATE),sourceCheckpoint=SOURCE_CHECKPOINT,candidateSource=source,
        sourceChangesAgainstGeneric=[],trainingModes=TRAINING_MODES,names=NAMES,cases=cases(),pipelineSeconds=3600,
        protectedArtifacts=baseline(),readinessSemantics=read(recipe.GENERIC/'preparation.json')['readinessSemantics'],
        inputSha256={str(p):sha(p) for p in sorted(set(inputs))},
        reusedEvidenceSha256={str(p):sha(p) for p in reused_evidence_paths()})
    value['evidenceReuse']=generic_evidence(value)
    value['savedReadinessCheck']=saved_readiness_check()
    write(path,value)
    assert preparation(path)==value
    print('source-only freeze complete71 files;324 training and378 comparison lives planned;none executed')


if __name__=='__main__':
    main()
