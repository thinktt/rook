#!/usr/bin/python3
"""Original PGO build recipe; H8 and explicit no-Git metadata override only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
def main():
    assert 'RUST_MIN_STACK' not in __import__('os').environ
    original=c.ROOT/'tools/build.py';digest=c.sha(original);build=c.module('cache_peer_original_pgo_build',original)
    original_helpers=sorted(build.HELPERS);build.HELPERS=set(c.HELPERS)
    build.git_snapshot=lambda *_args:dict(available=False,disabledByExperiment=True)
    output=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    try:return build.main()
    finally:
        assert c.sha(original)==digest
        if (output/'receipt.json').exists():
            r=c.read(output/'receipt.json');r['affinity_adapter']=dict(path=str(Path(__file__).resolve()),sha256=c.sha(__file__),original_tool=str(original),original_tool_sha256=digest,
                only_override='HELPERS',original_helpers=original_helpers,helpers=sorted(c.HELPERS))
            r['git_metadata_disabled']=True;c.write(output/'receipt.json',r)
if __name__=='__main__':raise SystemExit(main())
