#!/usr/bin/python3
"""Original tools/build.py recipe with only H8 and no-Git metadata binding."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def main():
    assert sorted(os.sched_getaffinity(0))==c.H and 'RUST_MIN_STACK' not in os.environ
    build=c.module('demanded_influence_cache_admission_native_generic_build',c.ROOT/'tools/build.py');original=sorted(build.HELPERS);build.HELPERS=set(c.H)
    build.git_snapshot=lambda *_args:dict(available=False,disabledByExperiment=True)
    out=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    try:return build.main()
    finally:
        if (out/'receipt.json').exists():
            r=c.read(out/'receipt.json');r.update(git_metadata_disabled=True,affinity_adapter=dict(path=str(Path(__file__).resolve()),sha256=c.sha(__file__),original_tool=str(c.ROOT/'tools/build.py'),original_tool_sha256=c.sha(c.ROOT/'tools/build.py'),original_helpers=original,helpers=c.H,overrides=['HELPERS','git_snapshot']))
            c.write(out/'receipt.json',r)
if __name__=='__main__':raise SystemExit(main())
