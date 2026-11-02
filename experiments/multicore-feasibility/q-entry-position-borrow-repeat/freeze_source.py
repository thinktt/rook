#!/usr/bin/env python3
"""Source/metadata-only freeze after parent review; no subprocess or native work."""
import argparse
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode=True


def forbidden(*args,**kwargs):
    raise AssertionError('source freeze cannot launch processes')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)
from common import (HERE, NAMES, cases, code_paths, image_layout, preparation, prior_evidence,
    schedule, sha, variants, write)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed-source',action='store_true',required=True)
    args=parser.parse_args()
    path=HERE/'preparation.json'
    assert not path.exists()
    inputs=code_paths()+[HERE/'plan.md']
    inputs += [Path('/usr/bin')/name for name in ['python3','node']]
    value=dict(schema='rook2-q-entry-position-borrow-matched-repeat-preparation-v1',reviewedSource=args.reviewed_source,
        names=NAMES,cases=cases(),schedule=schedule(),variants=variants(),pipelineSeconds=1800,perLifeSeconds=180,
        priorEvidence=prior_evidence(),images={name:image_layout(Path(mode['path'])) for name,mode in variants().items()},
        codeSha256={str(item):sha(item) for item in sorted(set(inputs))},
        scope='Matched preserved-image repeat only; no training/build/idle/warmup/retune/qualification/adoption')
    write(path,value)
    assert preparation(path)==value
    print('source-only freeze complete;216 fresh lives planned,none executed')


if __name__=='__main__':
    main()
