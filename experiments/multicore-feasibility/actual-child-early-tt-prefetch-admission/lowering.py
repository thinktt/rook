#!/usr/bin/python3
"""Save old/new early TT hint/group/actual-constructor/ABI evidence; no opcode or tail-call gate."""
import argparse,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def spans(source_root):
    result={}
    for role,filename,needle in [
        ('early-hook','src/ordinary.rs','fn prefetch_main_child_early('),
        ('late-hook','src/ordinary.rs','fn prefetch_main_child('),
        ('predictor','src/remembered.rs','fn group_for_quiet_child('),
        ('early-table-hook','src/remembered.rs','fn prefetch_quiet_child('),
        ('late-table-hook','src/remembered.rs','fn prefetch_position('),
        ('owned-endpoints','src/remembered.rs','fn prefetch_group('),
        ('native-group','src/remembered.rs','fn group_for('),
        ('native-child','src/evaluator.rs','fn child('),
        ('native-apply','src/position.rs','fn apply_unchecked('),
        ('native-primary-keys','src/identity.rs','fn piece_keys('),
        ('native-rights-mask','src/position.rs','fn rights_mask(')]:
        lines=(source_root/filename).read_text().splitlines();found=[i for i,line in enumerate(lines) if needle in line]
        if not found:result[role]=None;continue
        begin=found[0];depth=0;opened=False
        for end in range(begin,len(lines)):
            depth+=lines[end].count('{')-lines[end].count('}');opened |= '{' in lines[end]
            if opened and depth==0:break
        result[role]=dict(filename=filename,first=begin+1,last=end+1)
    lines=(source_root/'src/ordinary.rs').read_text().splitlines()
    begin=next(i for i,line in enumerate(lines) if 'let score = if estimate.is_some_and' in line)
    end=next(i for i in range(begin,len(lines)) if 'let inherited = child.retained;' in lines[i])
    result['actual-main-child-site']=dict(filename='src/ordinary.rs',first=begin+1,last=end+1)
    return result

def inspect(text,symbols,source_root):
    functions={};current=None;aliases={}
    for line in symbols.splitlines():
        match=re.match(r'^([0-9a-f]+)\s+([0-9a-f]+)\s+(\w)\s+(.+)$',line)
        if match:
            address,size=int(match[1],16),int(match[2],16);aliases.setdefault(address,[]).append(match[4])
    for line in text.splitlines():
        match=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
        if match:current=int(match[1],16);functions[current]=dict(name=match[2],lines=[])
        if current is not None:functions[current]['lines'].append(line)
    ranges=spans(source_root);selected={};roles={role:[] for role in ranges};roles['direct-callee']=[]
    for address,fn in functions.items():
        body='\n'.join(fn['lines']);matched=[];names=[fn['name'],*aliases.get(address,[])]
        for role,span in ranges.items():
            if span is not None and any(re.search(re.escape(span['filename'])+':'+str(n)+r'(?:\D|$)',body) for n in range(span['first'],span['last']+1)):matched.append(role)
        if matched:
            selected[address]=fn
            for role in set(matched):roles[role].append(address)
    # Save a single direct-call edge from reached producer/helper contexts. Missing
    # standalone helpers are recorded as inlining/unresolved, never auto-rejected.
    direct=set()
    for fn in list(selected.values()):
        for line in fn['lines']:
            match=re.search(r'\bcall\w*\s+([0-9a-f]+)\s+<',line)
            if match and int(match[1],16) in functions:direct.add(int(match[1],16))
    for address in sorted(direct):
        if address not in selected:selected[address]=functions[address];roles['direct-callee'].append(address)
    metadata={};contexts={}
    for address,fn in sorted(selected.items()):
        key=f'{address:x} {fn["name"]}';lines=fn['lines'];instructions=[]
        for line in lines:
            match=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S+)(.*)$',line)
            if match:instructions.append(dict(mnemonic=match[3],operands=match[4].strip(),line=line))
        contexts[key]='\n'.join(lines)
        metadata[key]=dict(address=address,name=fn['name'],symbolAliases=aliases.get(address,[]),disassemblyRecordSites=len(instructions),prologueInstructions=[x['line'] for x in instructions[:16]],
            stackAdjustmentInstructions=[x['line'] for x in instructions if x['mnemonic'] in ['sub','add','lea','and'] and re.search(r',\s*%rsp$',x['operands'])],
            callSites=[x['line'] for x in instructions if x['mnemonic'].startswith('call')],jumpSites=[x['line'] for x in instructions if x['mnemonic'].startswith('jmp')],
            namedCopySites=[x['line'] for x in instructions if any(name in x['operands'] for name in ['memcpy','memmove'])],
            vectorMemoryMoveSites=[x['line'] for x in instructions if x['mnemonic'].startswith(('mov','vmov')) and '(' in x['operands'] and re.search(r'%[xyz]mm\d+',x['operands'])],
            prefetchSites=[x['line'] for x in instructions if x['mnemonic'].startswith('prefetch')],
            divisionSites=[x['line'] for x in instructions if x['mnemonic'] in ['div','divq','divl','idiv','idivq','idivl']],
            sourceLocations=sorted(set(line for line in lines if re.search(r'(ordinary|remembered|evaluator|position|identity)\.rs:\d+',line))))
    return dict(roles=roles,functions=metadata,sourceSpans=ranges,contexts=contexts,
        availability={role:('symbol-or-source-context-saved' if addresses else 'not-resolved-in-bounded-view') for role,addresses in roles.items()},
        limits='Static source/callee/constructor/prefetch/group/ABI evidence only; disassemblyRecordSites includes continuation-byte fragments, not exact instructions. No speed/dynamic traffic/stack or automatic tail-call/opcode threshold.')

def audit(raw):
    raw=Path(raw);r=c.read(raw/'lowering/result.json');assert r['complete'] and r['engineRuns']==0 and r['inspectionStatus']=='SAVED; PARENT COMPILER REVIEW REQUIRED'
    for label in ['retained','candidate']:
        directory=raw/'lowering'/label;assert c.sha(r['images'][label]['path'])==r['images'][label]['sha256']
        for name,digest in r['rawSha256'][label].items():assert c.sha(directory/name)==digest
        actual=inspect((directory/'disassembly.txt').read_text(),(directory/'symbols.txt').read_text(),Path(c.source()['baselineRoot']) if label=='retained' else c.SOURCE_ROOT);contexts=actual.pop('contexts');assert actual==r['inspection'][label]
        for index,(key,body) in enumerate(contexts.items()):assert (directory/f'context-{index:02d}.txt').read_text()==body
    assert r['sourceAfter']==c.source()['sourceAfter']
    return r

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);args=parser.parse_args();raw=args.raw.resolve()
    receipt,options=c.admit_build(raw/'candidate-build');image=raw/'rook2-generic';assert c.sha(image)==receipt['binary_output']['sha256']
    out=raw/'lowering';out.mkdir()
    result=dict(schema='rook2-actual-child-early-tt-prefetch-lowering-v1',complete=False,failure=None,engineRuns=0,sourceReady=c.bind(c.READY),sourceProof=c.bind(c.REVIEW),sourceAfter=c.source()['sourceAfter'],
        images={'retained':c.bind(c.OLD_IMAGE),'candidate':c.bind(image)},effectiveOptions=options,retainedEffectiveOptions=c.retained()['effectiveOptions'],
        codegenIdentityFields=sorted(c.IDENTITY_FIELDS),toolSha256={p:c.sha(p) for p in ['/usr/bin/objdump','/usr/bin/nm']},commands={},rawSha256={},inspection={},inspectionStatus='SAVED; PARENT COMPILER REVIEW REQUIRED')
    c.write(out/'attempt.json',result)
    def capture(command,path):
        with path.open('xb') as stdout,path.with_name(path.name+'.stderr').open('xb') as stderr:subprocess.run(command,stdout=stdout,stderr=stderr,timeout=20,check=True)
        assert path.stat().st_size<=64*1024**2 and path.with_name(path.name+'.stderr').stat().st_size==0
    try:
        for label in ['retained','candidate']:
            directory=out/label;directory.mkdir();binary=result['images'][label]['path']
            commands=[['/usr/bin/objdump','-d','-C','-l',binary],['/usr/bin/nm','-S','-C','--defined-only',binary],['/usr/bin/objdump','-h',binary],['/usr/bin/objdump','-r','-R','-C',binary]];result['commands'][label]=commands
            for command,name in zip(commands,['disassembly.txt','symbols.txt','sections.txt','relocations.txt']):capture(command,directory/name)
            inspected=inspect((directory/'disassembly.txt').read_text(),(directory/'symbols.txt').read_text(),Path(c.source()['baselineRoot']) if label=='retained' else c.SOURCE_ROOT);contexts=inspected.pop('contexts')
            for index,(key,body) in enumerate(contexts.items()):(directory/f'context-{index:02d}.txt').write_text(body)
            result['inspection'][label]=inspected;result['rawSha256'][label]={p.name:c.sha(p) for p in directory.iterdir() if p.is_file()}
        assert c.source()['sourceAfter']==receipt['source_sha256_after']
        for path,digest in result['toolSha256'].items():assert c.sha(path)==digest
        result['complete']=True
    except BaseException as error:result['failure']=repr(error);raise
    finally:c.write(out/'result.json',result)
    audit(raw);print('early TT source/callee/constructor/ABI inspection saved; parent review pending; no engine/timing',flush=True)
if __name__=='__main__':main()
