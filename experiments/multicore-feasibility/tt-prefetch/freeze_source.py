#!/usr/bin/env python3
"""Freeze final reviewed source and inputs; process creation is forbidden."""
import argparse
import difflib
import re
import subprocess
import sys

sys.dont_write_bytecode = True


def forbidden(*_args,**_kwargs):
    raise AssertionError('source freeze cannot launch a process')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)

from common import (HERE, CRATE, CONTROL_CRATE, CHANGED, ADDED, CASES, NAMES, FLAG, TESTS,
    baseline, code_paths, focused, preparation, read, reused_paths, sha, snapshot, write)
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed-source',action='store_true',required=True,
        help='parent has reviewed the final source and authorized its freeze')
    args = parser.parse_args()
    destination = HERE/'preparation.json'
    assert not destination.exists() and not (HERE/'source.patch').exists(), 'immutable freeze already exists'
    before,after = snapshot(CONTROL_CRATE),snapshot(CRATE)
    leader = read(HERE.parent/'single-owner-own-pgo/preparation.json')
    assert before==leader['candidateSource'] and len(before)==69 and len(after)==70
    assert sorted(n for n in before.keys() & after.keys() if before[n]!=after[n])==CHANGED
    assert sorted(after.keys()-before.keys())==ADDED and not before.keys()-after.keys()
    found = [name for path in (CRATE/'src').rglob('*.rs') for name in
        re.findall(r'#\[test\]\s*fn\s+(tt_prefetch\w+)\s*\(',path.read_text())]
    assert sorted(found)==sorted(name.rsplit('::',1)[1] for name in TESTS) and len(found)==7
    patch = []
    for name in sorted(CHANGED+ADDED):
        old = (CONTROL_CRATE/name).read_text().splitlines(True) if name in before else []
        new = (CRATE/name).read_text().splitlines(True)
        patch.extend(difflib.unified_diff(old,new,fromfile='a/'+name if name in before else '/dev/null',tofile='b/'+name))
    (HERE/'source.patch').write_text(''.join(patch))
    hooks = ['--owner-local-inventory','--q-owner-local-inventory',FLAG,'--inspect-threads']
    checks = [dict(name='threads-'+str(n),options=['--threads='+str(n),*hooks],mask=mask,expectedExit=0,
        expectedStdout='{"requested_threads":'+str(n)+',"configured_threads":'+str(n)+'}\n',
        expectedStderr='',limitSeconds=10) for n,mask in [(1,[14]),(3,[4,6,14])]]
    inputs = code_paths()+[HERE/'plan.md',HERE/'policy.json',HERE/'source.patch']
    inputs += [Path('/usr/bin')/name for name in ['python3','node','cargo','rustc','objdump','nm']]
    evidence = reused_paths()
    value = dict(schema='rook2-tt-prefetch-preparation-v1',candidateCrate=str(CRATE),controlCrate=str(CONTROL_CRATE),
        baseSourceCheckpoint=leader['sourceCheckpoint'],controlSource=before,candidateSource=after,
        sourceChanges=CHANGED,sourceAdded=ADDED,sourceRemoved=[],reviewedSource=args.reviewed_source,
        focused=focused(),coldChecks=checks,cases=CASES,names=NAMES,flag=FLAG,pipelineSeconds=1800,perLifeSeconds=180,
        protectedArtifacts=baseline(),inputSha256={str(path):sha(path) for path in sorted(set(inputs))},
        reusedEvidenceSha256={str(path):sha(path) for path in sorted(set(evidence))},
        scope='Fixed generic actual Search screen; no idle rerun, PGO, gain threshold, qualification or adoption.')
    write(destination,value)
    assert preparation(destination)==value
    print('source-only freeze complete70 files;14 focused executions;72 planned replays;0 native lives')


if __name__=='__main__':
    main()
