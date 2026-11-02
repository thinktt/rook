#!/usr/bin/env python3
"""Exact outlined lowering proof using saved objdump/nm and one new readelf."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from continue_common import FAILED, IMAGE_SHA, preparation, sha, read, write, original

HELPER = 'rook2::remembered::RememberedTable::prefetch_position'
ORDINARY = 'rook2::ordinary::<impl rook2::engine::Search<_,H>>::visit_ordinary_impl'


def inspect(image,disassembly,symbols,relocations):
    assert sha(image)==IMAGE_SHA
    symbol_rows = {}
    for line in symbols.splitlines():
        match = re.match(r'^([0-9a-f]+)\s+([0-9a-f]+)\s+[Tt]\s+(.+)$',line)
        if match and match[3] in [HELPER,ORDINARY]:
            assert match[3] not in symbol_rows
            symbol_rows[match[3]]=(int(match[1],16),int(match[2],16),line)
    assert symbol_rows[HELPER][:2]==(0x39ab0,0x76)
    assert symbol_rows[ORDINARY][:2]==(0x525c0,0x27c4)
    bodies,entries,current = {},{},None
    for line in disassembly.splitlines():
        label = re.match(r'^([0-9a-f]+) <(.+)>:$',line)
        if label:
            current=label[2]
            bodies[current]=[]
        if current in [HELPER,ORDINARY]:
            bodies[current].append(line)
            match = re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}(?:\s+|$))+)(.*)$',line)
            if match:
                address,raw,tail=match.groups()
                address=int(address,16)
                if not tail.strip():
                    previous=next(reversed(entries.values()))
                    assert previous['function']==current and address==previous['address']+len(previous['raw'])
                    previous['raw']+=bytes.fromhex(raw)
                    previous['line']+='\n'+line
                    continue
                parts=tail.strip().split(None,1)
                mnemonic,operands=parts[0],parts[1] if len(parts)>1 else ''
                assert address not in entries
                entries[address]=dict(address=address,raw=bytes.fromhex(raw),mnemonic=mnemonic,
                    operands=operands.strip(),function=current,line=line)
    layout=original.image_layout(image)['sections']['.text']
    data=image.read_bytes()
    for entry in entries.values():
        offset=layout['fileOffset']+entry['address']-layout['address']
        assert offset>=layout['fileOffset'] and offset+len(entry['raw'])<=layout['fileOffset']+layout['bytes']
        assert data[offset:offset+len(entry['raw'])]==entry['raw'],('saved disassembly/image mismatch',entry['line'])
    hints=[entry for entry in entries.values() if entry['mnemonic'].startswith('prefetch')]
    assert [(entry['address'],entry['function'],entry['mnemonic'],entry['raw'].hex()) for entry in hints]==[
        (0x39b0c,HELPER,'prefetcht0','0f180c01'),(0x39b10,HELPER,'prefetcht0','0f184c012f')]
    assert entries[0x39b00]['mnemonic']=='lea' and entries[0x39b04]['raw'].hex()=='48c1e004'
    assert entries[0x39b08]['raw'].hex()=='488b4f08'
    # Actual bytes independently bind read hints to base+48*group and +47.
    assert hints[0]['operands']=='(%rcx,%rax,1)' and hints[1]['operands']=='0x2f(%rcx,%rax,1)'
    call=entries[0x541bc]
    assert call['function']==ORDINARY and call['mnemonic']=='call' and call['raw'].hex()=='ff15ce990a00'
    slot=call['address']+len(call['raw'])+int.from_bytes(call['raw'][2:],'little',signed=True)
    assert slot==0xfdb90 and '# fdb90 ' in call['operands']
    matches=[]
    for line in relocations.splitlines():
        match=re.match(r'^\s*([0-9a-f]+)\s+[0-9a-f]+\s+R_X86_64_RELATIVE\s+([0-9a-f]+)\s*$',line)
        if match and int(match[1],16)==slot:
            matches.append((int(match[2],16),line))
    assert len(matches)==1 and matches[0][0]==symbol_rows[HELPER][0]
    guards=[(0x54171,'jne'),(0x54178,'jle'),(0x54183,'je'),(0x54197,'jae'),(0x541aa,'je')]
    for address,mnemonic in guards:
        entry=entries[address]
        assert entry['function']==ORDINARY and entry['mnemonic']==mnemonic
        assert re.match(r'^541c2\s',entry['operands']),('guard does not bypass call',entry['line'])
    assert entries[0x54169]['raw'].hex()=='4180bec064000001'
    assert entries[0x54173]['raw'].hex()=='837c246000'
    assert entries[0x5417a]['raw'].hex()=='4883bc24c00000003f'
    assert entries[0x54190]['raw'].hex()=='493b8eb0560000'
    window=[entry for entry in entries.values() if 0x54169<=entry['address']<=0x541bc]
    assert [entry['address'] for entry in window if entry['mnemonic'].startswith('j')]==[address for address,_ in guards]
    assert [entry['address'] for entry in window if entry['mnemonic']=='call']==[0x541bc]
    return dict(imageSha256=IMAGE_SHA,helperSymbol=symbol_rows[HELPER][2],ordinarySymbol=symbol_rows[ORDINARY][2],
        readT0Addresses=[entry['address'] for entry in hints],gotSlot=slot,relocation=matches[0][1],
        actualOrdinaryCall=call['line'],guardInstructions=[entries[address]['line'] for address,_ in guards],
        helperContext=bodies[HELPER],ordinaryGuardContext=[entry['line'] for entry in window],
        scope='Exact archived optimized image: outlined live-group endpoint T0 pair and guarded actual MAIN GOT call. '
              'Pinned source supplies field semantics; no runtime hint-frequency, cache-hit, TT-value or performance claim.')


def audit(directory,image):
    value=read(directory/'result.json')
    assert value['complete'] and value['failure'] is None and value['image']==str(image)
    assert value['imageSha256']==IMAGE_SHA==sha(image)
    assert value['command']==['/usr/bin/readelf','-rW',str(image)] and value['exit']==0
    assert value['toolSha256']==sha('/usr/bin/readelf')
    assert (directory/'readelf.stderr').read_bytes()==b''
    for name,digest in value['rawSha256'].items():
        assert sha(directory/name)==digest
    for name in ['disassembly.txt','symbols.txt']:
        assert sha(directory/name)==sha(FAILED/'lowering'/name)
    assert value['inspection']==inspect(image,(directory/'disassembly.txt').read_text(),
        (directory/'symbols.txt').read_text(),(directory/'readelf.stdout').read_text())
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    prepared=preparation(args.preparation.resolve())
    image,directory=args.image.resolve(),args.output.resolve()
    assert directory.is_dir() and not (directory/'result.json').exists()
    assert sha(image)==IMAGE_SHA
    value=dict(complete=False,failure=None,image=str(image),imageSha256=IMAGE_SHA,
        command=['/usr/bin/readelf','-rW',str(image)],toolSha256=sha('/usr/bin/readelf'))
    assert value['toolSha256']==prepared['inputSha256']['/usr/bin/readelf']
    write(directory/'attempt.json',value)
    try:
        with (directory/'readelf.stdout').open('xb') as stdout,(directory/'readelf.stderr').open('xb') as stderr:
            child=subprocess.run(value['command'],stdout=stdout,stderr=stderr,timeout=20,check=True)
        value['exit']=child.returncode
        assert (directory/'readelf.stdout').stat().st_size<=4*1024*1024
        assert (directory/'readelf.stderr').read_bytes()==b''
        value['inspection']=inspect(image,(directory/'disassembly.txt').read_text(),
            (directory/'symbols.txt').read_text(),(directory/'readelf.stdout').read_text())
        value['rawSha256']={name:sha(directory/name) for name in ['disassembly.txt','symbols.txt','readelf.stdout','readelf.stderr']}
        assert sha('/usr/bin/readelf')==value['toolSha256'] and sha(image)==IMAGE_SHA
        value['complete']=True
    except BaseException as error:
        value['failure']=repr(error)
        raise
    finally:
        write(directory/'result.json',value)
    print('outlined lowering and guarded actual ordinary GOT call admitted',flush=True)


if __name__=='__main__':
    main()
