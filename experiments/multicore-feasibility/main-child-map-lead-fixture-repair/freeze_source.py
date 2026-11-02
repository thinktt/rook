#!/usr/bin/env python3
"""Reviewed source/evidence freeze only; compilers and engines cannot launch."""
import difflib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode=True
def forbidden(*_args,**_kwargs):raise AssertionError('source freeze cannot launch a process')
for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)

from common import (HERE,CRATE,CONTROL_CRATE,CONTROL_BUILD,CONTROL_IMAGE,CASES,MODES,OPTIONS,
    baseline,code_paths,epoch,preparation,reused_paths,sha,source_ready)


def main():
    ready=source_ready()
    old,_=epoch.admit_build(CONTROL_BUILD,CONTROL_IMAGE,CONTROL_CRATE,ready['sourceBefore'])
    patch=[]
    for name in sorted(ready['modified']+ready['added']):
        before=(CONTROL_CRATE/name).read_text().splitlines(True) if name in ready['sourceBefore'] else []
        after=(CRATE/name).read_text().splitlines(True)
        patch.extend(difflib.unified_diff(before,after,fromfile='a/'+name if before else '/dev/null',tofile='b/'+name,n=0))
    patch_path=HERE/'source.patch'
    with patch_path.open('x') as stream:stream.write(''.join(patch))
    inputs=code_paths()+[HERE/'plan.md',HERE/'policy.json',patch_path]
    evidence=reused_paths()+[Path(old['binary_output']['path'])]
    evidence += [CONTROL_BUILD/'source-before'/name for name in (old['source_sha256_before']|old['tool_sha256_before'])]
    value=dict(schema='rook2-main-child-map-lead-preparation-v1',candidateCrate=str(CRATE),controlCrate=str(CONTROL_CRATE),
        candidateSource=ready['sourceAfter'],controlSource=ready['sourceBefore'],sourceChanges=ready['modified'],
        sourceAdded=ready['added'],sourceRemoved=[],
        focused=dict(target=['--lib'],selector='main_child_map_lead',expectedPassed=8,expectedTests=sorted(ready['focusedTests'])),
        cases=CASES,modes=MODES,options=OPTIONS,pipelineSeconds=900,perLifeSeconds=180,
        testEnvironment={'RUST_MIN_STACK':'16777216'},normalStackSoftBytes=8388608,clockPolicy='fresh-independent-900s',
        priorFailureSha256=json.loads((CRATE/'fixture-repair.json').read_text())['priorFailureSha256'],
        actualPreservedBuilderOutput=old['binary_output'],protectedArtifacts=baseline(),
        inputSha256={str(path):sha(path) for path in sorted(set(inputs))},
        reusedEvidenceSha256={str(path):sha(path) for path in sorted(set(evidence))},
        scope='Eight source-derivative/preserved generic original replay lives; same-frame sparse timing and policy counts only. '
              'No actor, queue, c242 timing bound, readiness claim, retune, PGO or qualification.')
    destination=HERE/'preparation.json'
    with destination.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    assert preparation(destination)==value
    print(json.dumps(dict(sourceFiles=len(ready['sourceAfter']),focusedPassedExpected=8,replayLives=8,
        actualPreservedBuilderOutput=old['binary_output'],preparationSha256=sha(destination),
        protectedArtifacts=len(value['protectedArtifacts'])),indent=2))


if __name__=='__main__':main()
