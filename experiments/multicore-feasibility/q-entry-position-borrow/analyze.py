#!/usr/bin/env python3
"""Saved-only admission and static inventory; never launch a child process."""
import argparse, hashlib, importlib.util, json, os, re, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--raw',type=Path,required=True)
    a=parser.parse_args();raw=a.raw.resolve();d=read(raw/'result.json');ready=read(HERE/'source-ready.json')
    spec=importlib.util.spec_from_file_location('borrow_saved_admission',HERE/'pipeline.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    assert m.source()==ready
    assert d['complete'] and d['failure'] is None and not d['receivedSignals']
    assert d['sourceUnchanged'] and d['inputsUnchanged'] and d['initialAffinity']==d['restoredAffinity']==sorted(m.H)
    assert d['endedMonotonicNs']<d['deadlineMonotonicNs'] and d['deadlineMonotonicNs']-d['startedMonotonicNs']==900*10**9
    paths={HERE/'preparation.json',HERE/'pipeline.py',HERE/'analyze.py',HERE/'source-ready.json',HERE/'README.md',HERE/'source.patch',raw/'result.json'}
    for name,digest in d['inputSha256'].items():assert sha(name)==digest;paths.add(Path(name))
    tests=[]
    for stage in d['stages']:
        assert stage['exit']==stage['waitStatus']==0 and os.WIFEXITED(stage['waitStatus']) and stage['reaped']
        assert not stage['remainingIdentities'] and not stage['cleanup']
        assert stage['startedMonotonicNs']<stage['endedMonotonicNs']<stage['deadlineMonotonicNs']<=d['deadlineMonotonicNs']
        for stream in ['stdout','stderr']:
            path=raw/(stage['name']+'.'+stream);assert sha(path)==stage[stream+'Sha256'];paths.add(path)
        if 'passedTests' in stage:
            text=(raw/(stage['name']+'.stdout')).read_text();names=sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))
            assert names==sorted(stage['passedTests']) and names
            assert re.search(r'^test result: ok\. '+str(len(names))+r' passed; 0 failed; 0 ignored;',text,re.M)
            tests.extend(names)
    assert len(d['stages'])==24 and len(tests)==51 and len(set(tests))==30
    # Reconstruct exact first-seen task masks, including identity-based new-thread fallback.
    originals={};leaders={}
    for event in d['housekeepingApply']:
        assert event['cpus']==event['selfAffinity']==sorted(m.H)
        for row in event['selectedTasks']:
            assert row['after']==sorted(m.H)
            originals.setdefault((row['pid'],row['tid'],row['starttime']),row['before'])
            if row['pid']==row['tid']:leaders.setdefault(row['pid'],row['before'])
    for row in d['housekeepingRestored']:
        expected=originals.get((row['pid'],row['tid'],row['starttime']),leaders.get(row['pid']))
        assert expected==row['restored'],row
    options=[];metrics={}
    for label,crate,expected in [('baseline',Path(ready['baselineRoot']),ready['sourceBefore']),('candidate',Path(ready['sourceRoot']),ready['sourceAfter'])]:
        directory=m.BASE_RAW/'candidate-build' if label=='baseline' else raw/'candidate-build'
        image=Path(d['backend'][label]['image']);receipt,opts=m.admit_build(directory,crate,expected,image);options.append(opts)
        paths.update([image,directory/'receipt.json',directory/'build.stdout',directory/'build.stderr'])
        for relative in expected|receipt['tool_sha256_before']:paths.add(directory/'source-before'/relative)
        paths.update(crate/relative for relative in expected)
        role_metrics={}
        for role in ['q','child','ordinary','position-apply']:
            text=(raw/f'{label}-{role}-0-objdump.stdout').read_text();instructions=[];code=bytearray()
            for line in text.splitlines():
                parts=line.split('\t')
                if len(parts)>=2 and re.fullmatch(r'\s*[0-9a-f]+:',parts[0]):code.extend(int(x,16) for x in parts[1].split())
                if len(parts)>=3 and re.fullmatch(r'\s*[0-9a-f]+:',parts[0]):instructions.append(dict(address=parts[0].strip()[:-1],assembly=parts[2].strip()))
            symbols=d['backend'][label]['symbols'][role];assert len(symbols)==1 and len(code)==symbols[0]['bytes']
            asm=[x['assembly'] for x in instructions];calls=[x for x in instructions if x['assembly'].startswith('call')]
            fixed=int(re.search(r'^sub\s+\$0x([0-9a-f]+),%rsp$',next(x for x in asm if x.startswith('sub') and x.endswith(',%rsp')))[1],16)
            role_metrics[role]=dict(bytes=len(code),machineBytesSha256=hashlib.sha256(code).hexdigest(),callSites=len(calls),fixedLocalsBytes=fixed,
                rspReferenceSites=sum('%rsp' in x for x in asm),rspMovSites=sum(x.startswith('mov') and '%rsp' in x for x in asm),
                memoryVectorOps=sum(bool(re.search(r'\b(?:mov[au]p[sd]|movdqu|movdqa|rep\s+mov|vmov|movsq)',x)) and '(' in x for x in asm),
                memcpyNamedSites=[x for x in calls if 'memcpy' in x['assembly']])
        rel=(raw/(label+'-relocations.stdout')).read_text();text_size=int(re.search(r'\] \.text\s+PROGBITS\s+\S+\s+\S+\s+([0-9a-f]+)',rel)[1],16)
        metrics[label]=dict(roles=role_metrics,textBytes=text_size,elfBytes=image.stat().st_size,imageSha256=sha(image))
    assert options[0]==options[1]
    for role in ['child','position-apply']:assert metrics['baseline']['roles'][role]['machineBytesSha256']==metrics['candidate']['roles'][role]['machineBytesSha256']
    assert [metrics[x]['roles']['q']['memoryVectorOps'] for x in ['baseline','candidate']]==[31,31]
    assert [len(metrics[x]['roles']['q']['memcpyNamedSites']) for x in ['baseline','candidate']]==[4,3]
    assert '$0xa0,' not in (raw/'candidate-q-0-objdump.stdout').read_text()
    manifest=dict(schema='rook2-q-entry-position-borrow-hashes-v1',hashes={str(p):sha(p) for p in sorted(paths)},hashCount=len(paths))
    manifest_path=raw/'closeout-hashes.json';manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    result=dict(schema='rook2-q-entry-position-borrow-saved-audit-v1',complete=True,rawResultSha256=sha(raw/'result.json'),nativePipelineExit0=True,
        stageCount=len(d['stages']),allStagesExitAndWait0=True,allStagesReaped=True,noCleanupSignals=True,noOwnedSurvivorsAtTerminal=True,
        tests=51,uniqueTestNames=30,testStages=[dict(name=s['name'],count=len(s['passedTests']),tests=s['passedTests']) for s in d['stages'] if 'passedTests' in s],
        sourceAndInputsUnchanged=True,housekeepingRestoredTasks=len(d['housekeepingRestored']),housekeepingRestoreVerified=True,
        elapsedSeconds=(d['endedMonotonicNs']-d['startedMonotonicNs'])/1e9,actualEffectiveOptions=options[1],metrics=metrics,
        externalHashes=dict(path=str(manifest_path),sha256=sha(manifest_path),count=len(paths)),
        limits='Saved static inventory plus separately reviewed dataflow; no dynamic traffic, runtime-stack, speed or qualification claim.')
    (raw/'terminal-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(complete=True,terminalSha256=sha(raw/'terminal-audit.json'),hashCount=len(paths))))
if __name__=='__main__':main()
