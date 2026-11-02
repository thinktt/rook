#!/usr/bin/python3
"""Bounded old/new generic disassembly and source identities; no engine execution."""
import argparse,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def spans():
    result={}
    for role,filename,needle in [('evaluator-call','src/evaluator.rs','fn ensure_influence_for_search'),
        ('pointer-call','src/influence.rs','fn build(&self'),('cold-selector','src/influence.rs','fn from_environment')]:
        lines=(c.SOURCE_ROOT/filename).read_text().splitlines();begin=next(i for i,line in enumerate(lines) if needle in line)
        depth=0;opened=False
        for end in range(begin,len(lines)):
            depth+=lines[end].count('{')-lines[end].count('}');opened |= '{' in lines[end]
            if opened and depth==0:break
        result[role]=dict(filename=filename,first=begin+1,last=end+1)
    return result

def inspect(text,symbols,image):
    functions={};current=None
    for line in text.splitlines():
        match=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
        if match:current=(int(match[1],16),match[2]);functions[current]=[]
        if current:functions[current].append(line)
    aliases={}
    for line in symbols.splitlines():
        match=re.match(r'^([0-9a-f]+)\s+[0-9a-f]+\s+\w\s+(.+)$',line)
        if match:aliases.setdefault(int(match[1],16),[]).append(match[2])
    ranges=spans();roles={role:[] for role in ['generic-producer','bmi1-producer','bmi1-thunk','pointer-wrapper','evaluator-call','cold-selector']}
    contexts={};metadata={}
    for (address,name),lines in functions.items():
        source='\n'.join(lines);matched=[];names=[re.sub(r'\.llvm\.\d+$','',n) for n in [name,*aliases.get(address,[])]]
        if any('influence::Influence::build_coherent' in n or n.endswith('influence::coherent::build') for n in names):matched.append('generic-producer')
        if any('influence::coherent::build_bmi1_selected' in n for n in names):matched.append('bmi1-thunk')
        if any('influence::coherent::build_bmi1' in n and 'build_bmi1_selected' not in n for n in names):matched.append('bmi1-producer')
        if any(n.endswith('influence::CoherentBuilder::build') for n in names):matched.append('pointer-wrapper')
        for role in ['evaluator-call','cold-selector']:
            selected=[ranges[role]]+([ranges['pointer-call']] if role=='evaluator-call' else [])
            if any(re.search(re.escape(span['filename'])+r':'+str(number)+r'(?:\D|$)',source) for span in selected for number in range(span['first'],span['last']+1)):matched.append(role)
        if not matched:continue
        instructions=[]
        for line in lines:
            match=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S+)(.*)$',line)
            if match:instructions.append(dict(address=int(match[1],16),mnemonic=match[3],operands=match[4].strip(),line=line))
        key=f'{address:x} {name}';contexts[key]=source
        metadata[key]=dict(address=address,name=name,symbolAliases=aliases.get(address,[]),instructionSites=len(instructions),
            prologueInstructions=[r['line'] for r in instructions[:16]],
            stackAdjustmentInstructions=[r['line'] for r in instructions if r['mnemonic'] in ['sub','add','lea','and'] and re.search(r',\s*%rsp$',r['operands'])],
            callSites=[r['line'] for r in instructions if r['mnemonic'].startswith('call')],
            jumpSites=[r['line'] for r in instructions if r['mnemonic'].startswith('jmp')],
            indirectCallSites=[r['line'] for r in instructions if r['mnemonic'].startswith('call') and r['operands'].startswith('*')],
            namedMemcpySites=[r['line'] for r in instructions if r['mnemonic'].startswith('call') and any(s in r['operands'] for s in ['memcpy','memmove'])],
            vectorMemoryMoveSites=[r['line'] for r in instructions if r['mnemonic'].startswith(('mov','vmov')) and '(' in r['operands'] and re.search(r'%[xyz]mm\d+',r['operands'])],
            bmi1Sites={op:[r['line'] for r in instructions if r['mnemonic'].startswith(op)] for op in ['blsi','blsmsk','andn']},
            lzcntSites=[r['line'] for r in instructions if r['mnemonic'].startswith('lzcnt')],
            cpuidOrEnvironmentSites=[r['line'] for r in instructions if r['mnemonic']=='cpuid' or (r['mnemonic'].startswith('call') and any(s in r['operands'] for s in ['cpuid','std_detect','from_environment','std::env::']))],
            genericAddressReferences=[r['line'] for r in instructions if 'Influence::build_coherent' in r['operands'] and not r['mnemonic'].startswith(('call','jmp'))],
            specializedAddressReferences=[r['line'] for r in instructions if 'build_bmi1' in r['operands'] and not r['mnemonic'].startswith(('call','jmp'))],
            sourceLocations=sorted(set(line for line in lines if re.search(r'(coherent\.rs|evaluator\.rs|influence\.rs):\d+',line))))
        for role in matched:roles[role].append(key)
    return dict(roles=roles,functions=metadata,sourceSpans=ranges,
        symbolLines=[line for line in symbols.splitlines() if any(x in line for x in ['build_coherent','build_bmi1','CoherentBuilder','ensure_influence'])],
        availability={role:('optimized-symbol-or-source-line-context' if keys else 'not-resolved-in-bounded-view') for role,keys in roles.items()},contexts=contexts,
        limits='Actual optimized source/symbol/call/frame/opcode sites only. Missing standalone metadata alone does not decide admission; no speed/dynamic-count/traffic/runtime-stack inference.')

def compiler_gate(inspected):
    x=inspected['candidate'];f=x['functions'];roles=x['roles']
    bmi=[f[k] for k in roles['bmi1-producer']];generic=[f[k] for k in roles['generic-producer']]
    cold=[f[k] for k in roles['cold-selector']];callers=[f[k] for k in roles['evaluator-call']]
    bmi_addresses={fn['address'] for fn in bmi};generic_addresses={fn['address'] for fn in generic}
    opcodes={op:sum(len(fn['bmi1Sites'][op]) for fn in bmi) for op in ['blsi','blsmsk','andn']}
    def refs(rows,key):
        result=[]
        for fn in rows:
            for line in fn[key]:
                target=re.search(r'#\s*([0-9a-f]+)\s*<',line)
                result.append(dict(line=line,targetAddress=int(target[1],16) if target else None))
        return result
    bmi_refs=refs(cold,'specializedAddressReferences');generic_refs=refs(cold,'genericAddressReferences')
    direct_bmi=bool(bmi_refs) and all(ref['targetAddress'] in bmi_addresses and 'build_bmi1_selected' not in ref['line'] for ref in bmi_refs)
    direct_generic=bool(generic_refs) and all(ref['targetAddress'] in generic_addresses for ref in generic_refs)
    generic_detours=[line for fn in bmi for line in fn['callSites']+fn['jumpSites'] if any(name in line for name in ['Influence::build_coherent','coherent::build_body','coherent::build>'])]
    wrapper_calls=[line for fn in callers for line in fn['callSites']+fn['jumpSites'] if any(name in line for name in ['build_bmi1_selected','CoherentBuilder::build>'])]
    checks=dict(actualGenericBodyResolved=bool(generic) and any(fn['instructionSites']>100 for fn in generic),
        actualSpecializedBodyResolved=bool(bmi) and any(fn['instructionSites']>100 for fn in bmi),
        privateBmi1SubstitutionsPresent=sum(opcodes.values())>0,noNewLzcnt=not any(fn['lzcntSites'] for fn in bmi),
        directColdSpecializedPointer=direct_bmi,portableGenericPointerResolved=direct_generic,
        noSafeThunk=not roles['bmi1-thunk'] and not any('build_bmi1_selected' in line for line in x['symbolLines']),
        noHotDispatchCallReturnWrapper=bool(callers) and not wrapper_calls,
        noOutlinedGenericDetour=bool(bmi) and not generic_detours,
        noExtraDispatchMapCopy=direct_bmi and not wrapper_calls and not any(fn['namedMemcpySites'] for fn in bmi+generic),
        evaluatorIndirectSeamResolved=bool(callers) and any(fn['indirectCallSites'] for fn in callers),
        noHotCpuidOrEnvironment=bool(generic) and bool(bmi) and not any(fn['cpuidOrEnvironmentSites'] for fn in generic+bmi+callers))
    return dict(complete=all(checks.values()),checks=checks,bmi1StaticSites=opcodes,
        specializedPointerReferences=bmi_refs,genericPointerReferences=generic_refs,hotWrapperCalls=wrapper_calls,outlinedGenericDetours=generic_detours,
        dispatchShape='direct-cold-selected-unsafe-function-pointer' if direct_bmi else 'unresolved-or-indirect-wrapper',
        rule='Actual cold address must equal BMI body; generic fallback address also resolved. No old safe thunk or added outlined Builder call/return; direct hidden-result ABI with no dispatch wrapper map copy. Require actual arithmetic/opcode/indirect-seam evidence and no hot CPUID/env/LZCNT. No v1 thunk waiver.',
        limits='Bounded static compiler gate, not dynamic instruction/copy/stack or speed proof. Existing evaluator scratch/map stores remain visible in saved caller contexts; no claim that all unrelated copies disappear. Unresolved shape rejects explicitly for actual review.')

def audit(raw):
    raw=Path(raw);r=c.read(raw/'lowering/result.json');assert r['complete'] and r['engineRuns']==0 and r['compilerGate']['complete']
    for label in ['retained','candidate']:
        d=raw/'lowering'/label;image=Path(r['images'][label]['path']);assert c.sha(image)==r['images'][label]['sha256']
        for name,digest in r['rawSha256'][label].items():assert c.sha(d/name)==digest
        actual=inspect((d/'disassembly.txt').read_text(),(d/'symbols.txt').read_text(),image)
        expected=dict(actual);expected.pop('contexts');assert expected==r['inspection'][label]
        for i,(key,text) in enumerate(actual['contexts'].items()):assert (d/f'context-{i:02d}.txt').read_text()==text
    assert compiler_gate(r['inspection'])==r['compilerGate']
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);args=p.parse_args();raw=args.raw.resolve()
    receipt,opts=c.admit_build(raw/'candidate-build');image=raw/'rook2-generic';assert c.sha(image)==receipt['binary_output']['sha256']
    out=raw/'lowering';assert not out.exists();out.mkdir()
    result=dict(schema='rook2-bmi1-influence-direct-lowering-v1',complete=False,failure=None,engineRuns=0,sourceReady=c.bind(c.READY),sourceProof=c.bind(c.REVIEW),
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
        result['compilerGate']=compiler_gate(result['inspection'])
        result['sourceReview']=dict(proof=c.bind(c.REVIEW),
            boundary='Complete128-byte generic/BMI1 producers share original inline body; private unsafe fn pointer selected cold and invoked through safe Builder::build invariant.',
            safety='Study-only cold environment plus actual runtime BMI1 capability; no global target-feature or LZCNT. Actual reached unit witness is separate from static sites.',
            copies='Actual cold pointer must target BMI body directly, with no selected safe thunk or outlined Builder call/return/copy; saved caller/generic/BMI frames and existing stores require actual review. No inherited v1 allowance.')
        assert result['compilerGate']['complete'],result['compilerGate']
        assert c.source()['sourceAfter']==receipt['source_sha256_after'] and c.sha(c.OLD_IMAGE)==c.OLD_SHA and c.sha(image)==receipt['binary_output']['sha256']
        for path,digest in result['toolSha256'].items():assert c.sha(path)==digest
        result['complete']=True
    except BaseException as error:result['failure']=repr(error);raise
    finally:c.write(out/'result.json',result)
    audit(raw);print('bounded BMI1 compiler gate saved; no timing/engine execution',flush=True)
if __name__=='__main__':main()
