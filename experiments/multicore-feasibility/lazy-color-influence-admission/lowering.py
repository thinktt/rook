#!/usr/bin/python3
"""Bounded old/new generic disassembly and source identities; no engine execution."""
import argparse,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def inspect(text,symbols,image):
    functions={};current=None
    for line in text.splitlines():
        match=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
        if match:current=(int(match[1],16),match[2]);functions[current]=[]
        if current:functions[current].append(line)
    roles={role:[] for role in ['coherent-producer','ordinary-fast','cli-flag']}
    contexts={};metadata={}
    for (address,name),lines in functions.items():
        source='\n'.join(lines);matched=[]
        if 'rook2::influence::coherent::' in name or re.search(r'(?:^|/)influence/coherent\.rs:\d+',source):matched.append('coherent-producer')
        if 'rook2::ordinary::' in name and ('visit_ordinary_impl' in name or 'fast_influence_trial' in name):matched.append('ordinary-fast')
        if name in ['rook2::run','rook2::main'] or '/src/bin/rook2.rs:' in source:matched.append('cli-flag')
        if not matched:continue
        instructions=[]
        for line in lines:
            match=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S+)(.*)$',line)
            if match:instructions.append(dict(address=int(match[1],16),mnemonic=match[3],operands=match[4].strip(),line=line))
        key=f'{address:x} {name}';contexts[key]=source
        metadata[key]=dict(address=address,name=name,instructionSites=len(instructions),
            prologueInstructions=[r['line'] for r in instructions[:16]],
            stackAdjustmentInstructions=[r['line'] for r in instructions if r['mnemonic'] in ['sub','add','lea','and'] and re.search(r',\s*%rsp$',r['operands'])],
            callSites=[r['line'] for r in instructions if r['mnemonic'].startswith('call')],
            namedMemcpySites=[r['line'] for r in instructions if r['mnemonic'].startswith('call') and any(s in r['operands'] for s in ['memcpy','memmove'])],
            vectorMemoryMoveSites=[r['line'] for r in instructions if r['mnemonic'].startswith(('mov','vmov')) and '(' in r['operands'] and re.search(r'%[xyz]mm\d+',r['operands'])],
            sourceLocations=sorted(set(line for line in lines if re.search(r'(coherent\.rs|ordinary\.rs|ordinary_policy\.rs|bin/rook2\.rs):\d+',line))))
        for role in matched:roles[role].append(key)
    # A private helper may be inlined/outlined; absence of its standalone name
    # is metadata availability, not a semantic/build failure.
    standalone={role:[line for line in symbols.splitlines() if any(part in line for part in parts)] for role,parts in
        {'coherent-producer':['influence::coherent::fill_color','influence::coherent::build'],
         'ordinary-fast':['::fast_influence_trial','::visit_ordinary_impl'], 'cli-flag':['rook2::run','rook2::main']}.items()}
    return dict(roles=roles,functions=metadata,standaloneSymbols=standalone,cliFlagLiteralPresent=b'--lazy-color-influence' in Path(image).read_bytes(),
        availability={role:('standalone-or-source-line-context' if keys else 'not-resolved-in-bounded-view') for role,keys in roles.items()},
        contexts=contexts,limits='Static optimized sites/source-line/frame adjustments only; not dynamic counts, traffic, runtime stack or speed. Missing private symbols alone do not reject.')

def audit(raw):
    raw=Path(raw);r=c.read(raw/'lowering/result.json');assert r['complete'] and r['engineRuns']==0
    for label in ['retained','candidate']:
        d=raw/'lowering'/label;image=Path(r['images'][label]['path']);assert c.sha(image)==r['images'][label]['sha256']
        for name,digest in r['rawSha256'][label].items():assert c.sha(d/name)==digest
        actual=inspect((d/'disassembly.txt').read_text(),(d/'symbols.txt').read_text(),image)
        expected=dict(actual);expected.pop('contexts');assert expected==r['inspection'][label]
        for i,(key,text) in enumerate(actual['contexts'].items()):assert (d/f'context-{i:02d}.txt').read_text()==text
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);args=p.parse_args();raw=args.raw.resolve()
    receipt,opts=c.admit_build(raw/'candidate-build');image=raw/'rook2-generic';assert c.sha(image)==receipt['binary_output']['sha256']
    out=raw/'lowering';assert not out.exists();out.mkdir()
    result=dict(schema='rook2-lazy-color-influence-lowering-v1',complete=False,failure=None,engineRuns=0,sourceReady=c.bind(c.READY),sourceChallenge=c.bind(c.REVIEW),
        images={'retained':c.bind(c.OLD_IMAGE),'candidate':c.bind(image)},effectiveOptions=opts,retainedEffectiveOptions=c.retained()['effectiveOptions'],
        codegenIdentityFields=sorted(c.IDENTITY_FIELDS),toolSha256={p:c.sha(p) for p in ['/usr/bin/objdump','/usr/bin/nm']},commands={},rawSha256={},inspection={})
    c.write(out/'attempt.json',result)
    try:
        for label in ['retained','candidate']:
            d=out/label;d.mkdir();binary=result['images'][label]['path']
            commands=[['/usr/bin/objdump','-d','-C','-l',binary],['/usr/bin/nm','-S','-C','--defined-only',binary]];result['commands'][label]=commands
            for command,name in zip(commands,['disassembly.txt','symbols.txt']):
                with (d/name).open('xb') as stdout,(d/(name+'.stderr')).open('xb') as stderr:subprocess.run(command,stdout=stdout,stderr=stderr,timeout=20,check=True)
                assert (d/name).stat().st_size<=64*1024**2 and (d/(name+'.stderr')).stat().st_size==0
            inspected=inspect((d/'disassembly.txt').read_text(),(d/'symbols.txt').read_text(),binary)
            contexts=inspected.pop('contexts')
            for i,(key,text) in enumerate(contexts.items()):(d/f'context-{i:02d}.txt').write_text(text)
            result['inspection'][label]=inspected;result['rawSha256'][label]={p.name:c.sha(p) for p in d.iterdir() if p.is_file()}
        result['sourceReview']=dict(path=str(c.SOURCE/'authority-proof.md'),sha256=c.sha(c.SOURCE/'authority-proof.md'),
            nativeRows='Shared fill_color writes complete64-byte rows directly; source contains scalar and slider/BitSums paths and wrapping semantics.',
            lazyStorage='Borrowed Position reference, zeroed128-byte Influence storage and ready bits; finish consumes wrapper before complete Some. No partial Influence publication.',
            staticPolicy='king_pressure_with_codes/material_threat_with_codes are statically specialized generic byte-access bodies; current flag gates ordinary coherent FAST only.',
            copyFrameReview='Raw contexts and stack/call/vector-memory sites retained; compiler copies/spills and callshape require reading actual lowered contexts, no speed inference.',
            flagParsing='Source CLI match forwards opt-in through Session to Search; standalone/literal availability above is diagnostic, not an engine argument probe.')
        assert c.source()['sourceAfter']==receipt['source_sha256_after'] and c.sha(c.OLD_IMAGE)==c.OLD_SHA and c.sha(image)==receipt['binary_output']['sha256']
        for path,digest in result['toolSha256'].items():assert c.sha(path)==digest
        result['complete']=True
    except BaseException as error:result['failure']=repr(error);raise
    finally:c.write(out/'result.json',result)
    audit(raw);print('bounded old/new generic lowering inventory saved; no timing/engine execution',flush=True)
if __name__=='__main__':main()
