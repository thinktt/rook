#!/usr/bin/env python3
"""Admit read-T0 hints in the actual optimized ordinary body; no engine run."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from common import sha, read, write


def inspect(disassembly):
    functions = {}
    current = None
    hints = []
    unrelated = []
    for line in disassembly.splitlines():
        match = re.match(r'^([0-9a-f]+) <(.+)>:$', line)
        if match:
            current = (int(match[1],16), match[2])
            functions[current] = []
        instruction = re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S+)(.*)$', line)
        if instruction and current:
            address, _, mnemonic, operands = instruction.groups()
            functions[current].append(line)
            if mnemonic.startswith('prefetch'):
                item = dict(address=int(address,16), functionStart=current[0], function=current[1], instruction=line)
                if all(part in current[1] for part in ['rook2::ordinary::','Search','::visit_ordinary_impl']):
                    assert mnemonic == 'prefetcht0', ('unexpected ordinary hint',line)
                    assert '(' in operands and ')' in operands, ('non-memory ordinary hint',line)
                    hints.append(item)
                else:
                    unrelated.append(item)
    assert hints, 'no optimized read-prefetch lowering'
    grouped = {}
    for hint in hints:
        name = hint['function']
        assert all(part in name for part in ['rook2::ordinary::','Search','::visit_ordinary_impl']), ('hint outside actual ordinary body',hint)
        grouped.setdefault((hint['functionStart'],name),[]).append(hint)
    assert all(len(rows)>0 and len(rows)%2==0 for rows in grouped.values()), 'unpaired hints in ordinary instantiation'
    # Register allocation/address materialization are deliberately unconstrained.
    # Pinned source proves live group endpoint provenance; disassembly admits the
    # real read-T0 lowering, not timing, cache geometry or runtime execution count.
    contexts = {f'{start:x} {name}':lines for (start,name),lines in functions.items() if (start,name) in grouped}
    return dict(hintSites=hints, unrelatedHintSites=unrelated, staticPairs=len(hints)//2,
        ordinaryInstantiations=len(grouped), contexts=contexts)


def audit(directory, image):
    value = read(directory/'result.json')
    assert value['complete'] and value['image'] == str(image) and value['imageSha256'] == sha(image)
    for name,digest in value['rawSha256'].items():
        assert sha(directory/name) == digest
    for name,digest in value['toolSha256'].items():
        assert sha(name) == digest
    assert value['inspection'] == inspect((directory/'disassembly.txt').read_text())
    assert value['commands'] == [
        ['/usr/bin/objdump','-d','-C',str(image)],
        ['/usr/bin/nm','-S','-C','--defined-only',str(image)]]
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    image,directory = args.image.resolve(),args.output.resolve()
    directory.mkdir()
    # Keep raw instruction bytes for the parser and independent inspection.
    commands = [['/usr/bin/objdump','-d','-C',str(image)],
                ['/usr/bin/nm','-S','-C','--defined-only',str(image)]]
    value = dict(complete=False,image=str(image),imageSha256=sha(image),commands=commands,
        toolSha256={path:sha(path) for path in ['/usr/bin/objdump','/usr/bin/nm']},failure=None)
    write(directory/'attempt.json',value)
    try:
        for command,name in zip(commands,['disassembly.txt','symbols.txt']):
            with (directory/name).open('xb') as stdout, (directory/(name+'.stderr')).open('xb') as stderr:
                result = subprocess.run(command,stdout=stdout,stderr=stderr,timeout=20,check=True)
            assert (directory/name).stat().st_size <= 32*1024*1024
            assert (directory/(name+'.stderr')).stat().st_size == 0
        value['inspection'] = inspect((directory/'disassembly.txt').read_text())
        value['rawSha256'] = {name:sha(directory/name) for name in ['disassembly.txt','symbols.txt','disassembly.txt.stderr','symbols.txt.stderr']}
        assert sha(image) == value['imageSha256']
        assert all(sha(path)==digest for path,digest in value['toolSha256'].items())
        value['complete'] = True
    except BaseException as error:
        value['failure'] = repr(error)
        raise
    finally:
        write(directory/'result.json',value)
    print('optimized ordinary read-T0 lowering admitted',flush=True)


if __name__ == '__main__':
    main()
