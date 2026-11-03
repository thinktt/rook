#!/usr/bin/python3
"""Save old/new generic source/callee/table/ABI evidence; no opcode or tail-call gate."""
import argparse,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def spans(source_root):
    result={}
    for role,filename,needle in [
        ('producer','src/influence/coherent.rs','fn build('),
        ('paired-algebra','src/influence/coherent.rs','fn paired_attacks('),
        ('coherent-entry','src/influence.rs','fn build_coherent('),
        ('cold-factory','src/evaluator.rs','pub fn new('),
        ('selected-factory','src/evaluator.rs','fn new_with_demanded_influence_cache('),
        ('cold-selector','src/evaluator/demanded_influence.rs','fn requested('),
        ('cache-allocation','src/evaluator/demanded_influence.rs','fn new('),
        ('cache-reset','src/evaluator/demanded_influence.rs','fn clear('),
        ('cache-index','src/evaluator/demanded_influence.rs','fn index('),
        ('cache-lookup-hit-miss','src/evaluator/demanded_influence.rs','fn get_or_build('),
        ('evaluator-call','src/evaluator.rs','fn ensure_influence_for_search<'),
        ('evaluator-policy','src/evaluator.rs','fn ensure_influence_for_search_policy<'),
        ('q-observation-guard','src/quiescence.rs','fn visit_q_impl<')]:
        if not (source_root/filename).is_file():result[role]=None;continue
        lines=(source_root/filename).read_text().splitlines();found=[i for i,line in enumerate(lines) if needle in line]
        if not found:result[role]=None;continue
        begin=found[0]
        depth=0;opened=False
        for end in range(begin,len(lines)):
            depth+=lines[end].count('{')-lines[end].count('}');opened |= '{' in lines[end]
            if opened and depth==0:break
        result[role]=dict(filename=filename,first=begin+1,last=end+1)
    return result

def inspect(text,symbols,source_root):
    functions={};current=None;aliases={};tables=[]
    for line in symbols.splitlines():
        match=re.match(r'^([0-9a-f]+)\s+([0-9a-f]+)\s+(\w)\s+(.+)$',line)
        if match:
            address,size=int(match[1],16),int(match[2],16);aliases.setdefault(address,[]).append(match[4])
            if 'RANK_PAIR_ATTACKS' in match[4]:tables.append(dict(address=address,size=size,kind=match[3],name=match[4],line=line))
    for line in text.splitlines():
        match=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
        if match:current=int(match[1],16);functions[current]=dict(name=match[2],lines=[])
        if current is not None:functions[current]['lines'].append(line)
    ranges=spans(source_root);selected={};roles={role:[] for role in ranges};roles['direct-callee']=[]
    for address,fn in functions.items():
        body='\n'.join(fn['lines']);matched=[];names=[fn['name'],*aliases.get(address,[])]
        if any('Influence::build_coherent' in name or re.search(r'influence::coherent::build(?:\.llvm\.\d+)?$',name) for name in names):matched.append('producer')
        for role,span in ranges.items():
            if span is not None:
                # Scan annotations once for this file, rather than recompiling a
                # regex for every source line in a large Q/constructor range.
                locations=re.finditer(re.escape(span['filename'])+r':([0-9]+)(?=\D|$)',body)
                if any(span['first']<=int(m[1])<=span['last'] for m in locations):matched.append(role)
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
            # objdump continuation rows have no mnemonic column. Require its
            # actual tab-separated column; do not count byte-only continuations.
            columns=line.split('\t')
            if len(columns)>=3 and re.match(r'^\s*[0-9a-f]+:$',columns[0]) and re.fullmatch(r'[0-9a-f ]+',columns[1].strip()):
                opcode=columns[2].strip().split(None,1)
                if opcode:instructions.append(dict(mnemonic=opcode[0],operands=opcode[1] if len(opcode)>1 else '',line=line))
        contexts[key]='\n'.join(lines)
        metadata[key]=dict(address=address,name=fn['name'],symbolAliases=aliases.get(address,[]),parsedMnemonicRows=len(instructions),prologueInstructions=[x['line'] for x in instructions[:16]],
            stackAdjustmentInstructions=[x['line'] for x in instructions if x['mnemonic'] in ['sub','add','lea','and'] and re.search(r',\s*%rsp$',x['operands'])],
            callSites=[x['line'] for x in instructions if x['mnemonic'].startswith('call')],jumpSites=[x['line'] for x in instructions if x['mnemonic'].startswith('jmp')],
            namedCopySites=[x['line'] for x in instructions if any(name in x['operands'] for name in ['memcpy','memmove'])],
            vectorMemoryMoveSites=[x['line'] for x in instructions if x['mnemonic'].startswith(('mov','vmov')) and '(' in x['operands'] and re.search(r'%[xyz]mm\d+',x['operands'])],
            rankTableReferences=[x['line'] for x in instructions if 'RANK_PAIR_ATTACKS' in x['operands']],
            sourceLocations=sorted(set(line for line in lines if re.search(r'(coherent|influence|evaluator|demanded_influence|quiescence)\.rs:\d+',line))))
    return dict(roles=roles,functions=metadata,sourceSpans=ranges,rankTables=tables,contexts=contexts,
        availability={role:('symbol-or-source-context-saved' if addresses else 'not-resolved-in-bounded-view') for role,addresses in roles.items()},
        limits='All symbol/source matches and one direct-callee layer saved; no first-symbol selection. Raw relocations and ELF remain available for GOT/indirect-call resolution. Static source/callee/table/hidden-result ABI and visible stores only; no speed, dynamic traffic, runtime stack, tail-call requirement, opcode-count threshold or automatic algorithm rejection.')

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
    result=dict(schema='rook2-demanded-influence-cache-lowering-v1',complete=False,failure=None,engineRuns=0,sourceReady=c.bind(c.READY),sourceProof=c.bind(c.REVIEW),sourceAfter=c.source()['sourceAfter'],
        images={'retained':c.bind(c.OLD_IMAGE),'candidate':c.bind(image)},effectiveOptions=options,retainedEffectiveOptions=c.retained()['effectiveOptions'],
        codegenIdentityFields=sorted(c.IDENTITY_FIELDS),toolSha256={p:c.sha(p) for p in ['/usr/bin/objdump','/usr/bin/nm']},commands={},rawSha256={},inspection={},inspectionStatus='SAVED; PARENT COMPILER REVIEW REQUIRED')
    c.write(out/'attempt.json',result)
    def capture(command,path):
        with path.open('xb') as stdout,path.with_name(path.name+'.stderr').open('xb') as stderr:subprocess.run(command,stdout=stdout,stderr=stderr,timeout=20,check=True)
        assert path.stat().st_size<=64*1024**2 and path.with_name(path.name+'.stderr').stat().st_size==0
    try:
        for label in ['retained','candidate']:
            directory=out/label;directory.mkdir();binary=result['images'][label]['path']
            commands=[['/usr/bin/objdump','-d','-C','-l',binary],['/usr/bin/nm','-S','-C','--defined-only',binary],['/usr/bin/objdump','-h',binary],['/usr/bin/objdump','-R',binary]];result['commands'][label]=commands
            for command,name in zip(commands,['disassembly.txt','symbols.txt','sections.txt','relocations.txt']):capture(command,directory/name)
            inspected=inspect((directory/'disassembly.txt').read_text(),(directory/'symbols.txt').read_text(),Path(c.source()['baselineRoot']) if label=='retained' else c.SOURCE_ROOT);contexts=inspected.pop('contexts')
            for index,(key,body) in enumerate(contexts.items()):(directory/f'context-{index:02d}.txt').write_text(body)
            for index,table in enumerate(inspected['rankTables']):
                command=['/usr/bin/objdump','-s','--start-address='+hex(table['address']),'--stop-address='+hex(table['address']+table['size']),binary]
                commands.append(command);capture(command,directory/f'rank-table-{index:02d}.txt')
            result['inspection'][label]=inspected;result['rawSha256'][label]={p.name:c.sha(p) for p in directory.iterdir() if p.is_file()}
        assert c.source()['sourceAfter']==receipt['source_sha256_after']
        for path,digest in result['toolSha256'].items():assert c.sha(path)==digest
        result['complete']=True
    except BaseException as error:result['failure']=repr(error);raise
    finally:c.write(out/'result.json',result)
    audit(raw);print('demanded-cache source/callee/ABI inspection saved; parent review pending; no engine/timing',flush=True)
if __name__=='__main__':main()
