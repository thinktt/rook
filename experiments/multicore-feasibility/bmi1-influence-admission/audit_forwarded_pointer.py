#!/usr/bin/python3
"""Saved-only exact forwarded-result-pointer clarification; original failure retained."""
import argparse,os,re,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
import lowering
START=130304993250475
DEADLINE=131204993250475
PREP_SHA='c8d0a64a90c246ef5f9cf699af96e30c07057bf4f82ff2eeda1f04b3b90c69af'
IMAGE_SHA='39fcf15df6786629d11132f010eb318936c192e2c5ca3e36d426f5016e1b7f13'
THUNK_SHA='a53cd7c6400d60d87523257522fae4bf187f61667fa7a188b1cf7c4d2a0b960f'
def audit(raw):
    state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert c.sha(state['preparation'])==state['preparationSha256']==PREP_SHA
    for key in ['schema','preparation','preparationSha256','inputSha256','sourceReadySha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','groups']:assert state[key]==plan[key]
    assert state['schema']=='rook2-bmi1-influence-admission-pipeline-v1'
    assert state['inputSha256']==prep['inputSha256'] and len(prep['inputSha256'])==241
    assert state['sourceReadySha256']==c.READY_SHA and state['groups']==prep['groups']==c.groups()
    assert state['startedMonotonicNs']==START and state['deadlineMonotonicNs']==DEADLINE==START+900*10**9
    assert state['failure']=='AssertionError()' and not state['complete'] and not state['accepted'] and not state['collectionComplete'] and state['finalAudit'] is None
    assert state['initialAffinity']==state['restoredAffinity']==c.H and state['remainingDirectChildren']==[] and not state['signals']
    assert state['inputsUnchanged'] and state['deadlineSatisfied'] and START<state['collectionEndedMonotonicNs']<=state['endedMonotonicNs']<DEADLINE
    assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    assert c.BUILD.source_snapshot(raw/'source-before')==prep['source']==c.source()['sourceAfter']
    expected=[g['name'] for g in prep['groups']]+['generic-build','lowering'];assert [r['name'] for r in state['stages']]==expected
    group_names={g['name'] for g in prep['groups']};previous=START;pids=set();test_results={}
    for row in state['stages']:
        name=row['name'];wait,identity=row['wait'],row['identity'];failed=name=='lowering'
        assert row['pid']==wait['pid']==identity['pid'] and wait['startTicks']==identity['startTicks']
        assert wait['parent']==identity['parent']==state['ownerIdentity']['pid'] and wait['pgid']==identity['pgid']==row['pid'] and wait['state']=='Z'
        assert row['exit']==wait['exit']==(1 if failed else 0) and wait['waitStatus']==(256 if failed else 0)
        assert row['pid'] not in pids and not Path('/proc/'+str(row['pid'])).exists();pids.add(row['pid'])
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=DEADLINE;previous=row['endedMonotonicNs']
        assert row['deadlineMonotonicNs']==min(DEADLINE-90*10**9,row['startedMonotonicNs']+prep['stageCaps'][name]*10**9)
        assert row['remainingDirectChildren']==[] and row['rustMinStack']==('16777216' if name in group_names else None)
        for stream in ['stdout','stderr']:assert c.sha(raw/(name+'.'+stream))==row[stream+'Sha256'] and (raw/(name+'.'+stream)).stat().st_size<=32*1024**2
        if failed:
            assert not row['complete'] and row['failure']=='AssertionError()'
            clean=row['cleanup'];assert clean['complete'] and clean['remaining']==[] and clean['signals']==[] and clean['waits']==[wait]
            assert row['argv']==['/usr/bin/python3','-B',str(c.HERE/'lowering.py'),'--raw',str(raw)]
        else:
            assert row['complete'] and row['failure'] is None and not any(k in row for k in ['cleanup','cleanupFailure','ownershipCloseFailure'])
            if name in group_names:
                g=next(g for g in prep['groups'] if g['name']==name);assert row['argv']==c.test_command(raw,g)
                test_results[name]=c.tests(raw,g);assert row['testResults']==test_results[name]
            else:assert row['argv']==['/usr/bin/python3','-B',str(c.HERE/'build_adapter.py'),'--crate',str(c.SOURCE_ROOT),'--mode','generic','--jobs','4','--bin','rook2','--output',str(raw/'candidate-build')]
    assert sum(len(v['passed']) for v in test_results.values())==21 and all(not v['ignored'] and not v['unavailableLines'] for v in test_results.values())
    witness=[line for g in prep['groups'] if not g['features'] for line in test_results[g['name']]['enabledWitnessLines']];assert witness
    receipt,options=c.admit_build(raw/'candidate-build')
    assert c.sha(raw/'rook2-generic')==state['imageSha256']==receipt['binary_output']['sha256']==IMAGE_SHA
    assert state['buildReceiptSha256']==c.sha(raw/'candidate-build/receipt.json') and state['effectiveOptions']==options
    original=c.read(raw/'lowering/result.json');assert not original['complete'] and original['failure'].startswith('AssertionError(') and original['engineRuns']==0
    assert original['sourceReady']==c.bind(c.READY) and original['sourceProof']==c.bind(c.REVIEW)
    assert original['images']==dict(retained=c.bind(c.OLD_IMAGE),candidate=c.bind(raw/'rook2-generic'))
    assert original['effectiveOptions']==options and original['retainedEffectiveOptions']==c.retained()['effectiveOptions']
    for label in ['retained','candidate']:
        d=raw/'lowering'/label
        for name,digest in original['rawSha256'][label].items():assert c.sha(d/name)==digest
        actual=lowering.inspect((d/'disassembly.txt').read_text(),(d/'symbols.txt').read_text(),Path(original['images'][label]['path']))
        contexts=actual.pop('contexts');assert actual==original['inspection'][label]
        for i,(key,text) in enumerate(contexts.items()):assert (d/f'context-{i:02d}.txt').read_text()==text
    gate=lowering.compiler_gate(original['inspection']);assert gate==original['compilerGate'] and not gate['complete']
    assert [key for key,value in gate['checks'].items() if not value]==['noExtraThunkReturnCopy']
    candidate=original['inspection']['candidate'];keys=candidate['roles']['bmi1-thunk'];assert keys==['29150 rook2::influence::coherent::build_bmi1_selected']
    thunk=candidate['functions'][keys[0]];context=raw/'lowering/candidate/context-00.txt';assert c.sha(context)==THUNK_SHA
    code=[]
    for line in context.read_text().splitlines():
        match=re.match(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\s*(\S+)\s*(.*)$',line)
        if match:code.append((match[1],re.sub(r'\s+','',match[2])))
    assert code==[('push','%rbx'),('mov','%rdi,%rbx'),('call','29160<rook2::influence::coherent::build_bmi1>'),('mov','%rbx,%rax'),('pop','%rbx'),('ret',''),('xchg','%ax,%ax')]
    assert not thunk['stackAdjustmentInstructions'] and not thunk['namedMemcpySites'] and not thunk['vectorMemoryMoveSites'] and thunk['instructionSites']==7
    assert candidate['roles']['bmi1-producer']==['29160 rook2::influence::coherent::build_bmi1']
    corrected=dict(gate);corrected['checks']=dict(gate['checks'],noExtraThunkReturnCopy=True);corrected.update(complete=True,thunkShape='exact-forwarded-result-pointer-call/return',
        clarification='Exact7-instruction ABI thunk forwards originalRDI/RSI unchanged toBMI, preserves output pointer inRBX, returns it inRAX;8B RBXsave plus real extra call/return, no128B map allocation/copy. Parent actual-copy review accepted; no source or other checker rule changed.')
    house=c.UTIL.housekeeping(raw,len(prep['groups'])+2)
    anchors=[raw/'plan.json',raw/'result.json',raw/'housekeeping.json',raw/'lowering/result.json',raw/'lowering/attempt.json',context,raw/'candidate-build/receipt.json',Path(__file__),Path(state['preparation'])]
    anchors += list(raw.glob('*.stdout'))+list(raw.glob('*.stderr'))
    return dict(schema='rook2-bmi1-forwarded-pointer-saved-admission-v1',complete=True,originalPipelineComplete=False,originalLoweringComplete=False,
        originalFailureAuthoritative=True,originalFailure=state['failure'],originalLoweringExit=1,correctedCompilerAdmission=True,
        startedMonotonicNs=START,deadlineMonotonicNs=DEADLINE,preparation=c.bind(state['preparation']),all241FrozenInputsRevalidated=True,
        helper=c.bind(__file__),helperIdentity=c.ownership.identity(os.getpid()),helperAffinity=sorted(os.sched_getaffinity(0)),
        sourceReady=c.bind(c.READY),sourceProof=c.bind(c.REVIEW),image=c.bind(raw/'rook2-generic'),buildReceipt=c.bind(raw/'candidate-build/receipt.json'),actualEffectiveOptions=options,
        tests=test_results,totalPassedExecutions=21,actualDefaultBmi1EntryWitnesses=witness,originalCompilerGate=gate,correctedCompilerGate=corrected,
        exactThunk=c.bind(context),thunkInstructionPattern=code,housekeeping=house,originalOwnerIdentity=state['ownerIdentity'],originalOwnerAbsent=True,
        remainingOriginalDirectChildren=[],restoredH8=True,originalStageExits={r['name']:r['exit'] for r in state['stages']},
        evidence={str(path):c.sha(path) for path in anchors},newTests=0,newBuilds=0,newBinutils=0,newEngineLives=0,newTimingRuns=0,newPgo=0,
        limits='One exact saved-only ABI clarification; original failed pipeline/lowering bytes preserved. Real8Bsave/call/return overhead remains unpriced; no speed/traffic/runtime-stack or qualification claim.')
def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved-only helper cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    assert not args.output.exists() and sorted(os.sched_getaffinity(0))==c.H
    began=time.monotonic_ns();assert began<DEADLINE;result=audit(args.raw.resolve())
    result.update(auditStartedMonotonicNs=began,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<DEADLINE
    c.write(args.output,result)
if __name__=='__main__':main()
