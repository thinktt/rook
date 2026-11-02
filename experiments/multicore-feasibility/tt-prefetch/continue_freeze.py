#!/usr/bin/env python3
"""Source/receipt-only freeze; no compiler, binutils, tests or engines."""
import subprocess
import sys

sys.dont_write_bytecode = True


def forbidden(*_args,**_kwargs):
    raise AssertionError('continuation freeze cannot launch a process')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)

from continue_common import (HERE, FAILED, FRESH, START, DEADLINE, ORIGINAL_PREPARATION_SHA,
    audit_failed, failed_paths, new_paths, original, preparation, sha, write)


def main():
    destination = HERE/'continuation-preparation.json'
    assert not destination.exists(), 'immutable continuation preparation exists'
    old = original.preparation(HERE/'preparation.json')
    assert sha(HERE/'preparation.json')==ORIGINAL_PREPARATION_SHA
    value = dict(old)
    value['inputSha256'] = {**old['inputSha256'],**{str(path):sha(path) for path in new_paths()}}
    value['continuation'] = dict(schema='rook2-tt-prefetch-lowering-continuation-v1',failedRoot=str(FAILED),freshRoot=str(FRESH),
        originalPreparationSha256=ORIGINAL_PREPARATION_SHA,originalStartMonotonicNs=START,originalDeadlineMonotonicNs=DEADLINE,
        originalFailure="AssertionError(('lowering', 1))",reusedFocusedPassed=14,reusedBuild=True,
        previouslyStartedColdControls=0,previouslyStartedReplayLives=0,
        failedSha256={str(path):sha(path) for path in failed_paths()})
    audit_failed(value)
    write(destination,value)
    assert preparation(destination)==value
    print('continuation source/receipt freeze complete; no native work performed')


if __name__=='__main__':
    main()
