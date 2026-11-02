#!/usr/bin/env python3
"""Use the existing generic builder with the four-thread housekeeping mask."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = ROOT / 'tools/build.py'
HELPERS = {0, 1, 8, 9, 10, 11, 12, 13}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    digest = sha(ORIGINAL)
    spec = importlib.util.spec_from_file_location('actual_child_map_original_build', ORIGINAL)
    build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
    old_helpers = sorted(build.HELPERS); build.HELPERS = set(HELPERS)
    output = Path(sys.argv[sys.argv.index('--output') + 1]).resolve()
    try:
        return build.main()
    finally:
        assert sha(ORIGINAL) == digest
        receipt = output / 'receipt.json'
        if receipt.exists():
            value = json.loads(receipt.read_text())
            value['affinity_adapter'] = {'path': str(Path(__file__).resolve()), 'sha256': sha(__file__),
                'original_tool': str(ORIGINAL), 'original_tool_sha256': digest, 'only_override': 'HELPERS',
                'original_helpers': old_helpers, 'helpers': sorted(HELPERS)}
            temporary = receipt.with_suffix('.adapter-pending')
            with temporary.open('x') as stream:
                json.dump(value, stream, indent=2); stream.write('\n')
            temporary.replace(receipt)


if __name__ == '__main__':
    raise SystemExit(main())
