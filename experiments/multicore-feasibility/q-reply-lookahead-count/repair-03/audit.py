#!/usr/bin/python3
"""Independent raw-data reconciliation; no compiler, engine or subprocess."""
import argparse,os,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
def housekeeping(raw):
    v=c.read(raw/'housekeeping.json');assert v['helperCpus']==c.H and v['failure'] is None and v['restored'] is not None
    assert len(v['applies'])==5 and v['postRestoreSelfAffinity']==c.H
    original={(r['pid'],r['tid'],r['starttime']):r['affinity'] for r in v['originals']}
    leaders={(r['pid'],r['starttime']):r['affinity'] for r in v['leaders']};seen=set()
    assert len(original)==len(v['originals']) and len(leaders)==len(v['leaders'])
    for event in v['applies']:
        assert event['cpus']==event['selfAffinity']==c.H
        for row in event['selectedTasks']:
            key=row['pid'],row['tid'],row['starttime'];assert row['after']==c.H
            assert row['before']==(c.H if key in seen else original[key]);seen.add(key)
    assert seen==set(original)
    for row in v['restored']:
        key=row['pid'],row['tid'],row['starttime']
        if key in original:assert not row['inheritedNewThread'] and row['restored']==original[key]
        else:
            masks=[mask for (pid,_),mask in leaders.items() if pid==row['pid']]
            assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]
    return dict(applyCount=5,originalTasks=len(original),restoredTasks=len(v['restored']),sha256=c.sha(raw/'housekeeping.json'))
def stage(raw,row,expected,previous,deadline,parent,stack):
    assert row['argv']==expected and row['rustMinStack']==stack and row['complete'] and row['failure'] is None
    assert not any(k in row for k in ['cleanup','cleanupFailure','ownershipCloseFailure']) and not row['remainingDirectChildren']
    assert row['exit']==0
    wait,ident=row['wait'],row['identity'];assert wait['exit']==wait['waitStatus']==0
    assert wait['pid']==ident['pid']==row['pid'] and wait['startTicks']==ident['startTicks']
    assert wait['parent']==ident['parent']==parent and wait['pgid']==ident['pgid']==row['pid'] and wait['state']=='Z'
    assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=deadline
    limit=c.LIMITS['auditSeconds'] if row['name']=='saved-audit' else c.LIMITS['stageSeconds']
    cap=deadline if row['name']=='saved-audit' else deadline-c.LIMITS['auditSeconds']*10**9
    assert row['deadlineMonotonicNs']==min(cap,row['startedMonotonicNs']+limit*10**9)
    assert not Path(f"/proc/{row['pid']}").exists()
    for stream in ['stdout','stderr']:
        path=raw/(row['name']+'.'+stream);assert c.sha(path)==row[stream+'Sha256'] and path.stat().st_size<=32*1024**2
    return row['endedMonotonicNs']
def audit_run(raw,collection_stage=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-q-reply-lookahead-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for key in ['preparation','inputSha256','sourceReadySha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','options']:
        assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['sourceReadySha256']==c.build.READY_SHA
    assert state['schedule']==prep['schedule']==c.schedule() and state['options']==prep['options']==c.OPTIONS
    assert state['initialAffinity']==c.H and not state['signals'] and state['failure'] is None and state['collectionComplete']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+900*10**9
    assert start<state['collectionEndedMonotonicNs']<deadline
    assert state['validatorControls']==c.rejection_controls()
    if collection_stage:
        assert not state['complete'] and not state['accepted'] and state['finalAudit'] is None and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and not state['remainingDirectChildren']
    assert state['priorAttempt']==c.build.source()['priorAttempt']
    assert state['startedMonotonicNs']<state['attemptStartedMonotonicNs']<state['collectionEndedMonotonicNs']
    assert state['deadlineMonotonicNs']==state['priorAttempt']['deadlineMonotonicNs']
    root=Path(c.build.source()['sourceRoot'])
    assert c.build.snapshot(raw/'source-before')==prep['source']
    stages=state['stages'];assert [r['name'] for r in stages]==['q-reply-lookahead','tt-prefetch','generic-build','saved-audit']
    previous=start;tool_pids=set()
    for row,selector,expected in zip(stages[:2],['q_reply_lookahead','tt_prefetch'],[prep['censusTests'],prep['ttTests']]):
        previous=stage(raw,row,c.test_command(raw,selector),previous,deadline,state['ownerIdentity']['pid'],'16777216')
        assert row['passedTests']==c.passed_tests(raw,row['name'],expected)
        assert row['pid'] not in tool_pids;tool_pids.add(row['pid'])
    row=stages[2];previous=stage(raw,row,c.build_command(raw),previous,deadline,state['ownerIdentity']['pid'],None)
    assert row['pid'] not in tool_pids;tool_pids.add(row['pid'])
    receipt=c.build.admit(raw/'candidate-build');image=raw/'rook2-census'
    assert receipt['sourceBefore']==receipt['sourceAfter']==prep['source'] and Path(receipt['crate'])==root
    assert state['image']==str(image) and c.sha(image)==state['imageSha256']==receipt['binarySha256']==c.sha(receipt['binary'])
    assert c.sha(raw/'candidate-build/receipt.json')==state['buildReceiptSha256']
    assert len(state['runs'])==2;native_pids=set();runner_pids=set();posts=0;rows=[]
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label)
        assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        row=c.read(directory/'row.json');step={k:label[k] for k in ['case','variant','warmup','repeat']}
        native,count=c.audit.lifetime(directory,row,step,image,3,c.OPTIONS,prep['inputSha256']);posts+=count
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256'])
        own=c.read(directory/'ownership.json');wait=own['wait']
        assert own['complete'] and own['failure'] is None and not any(k in own for k in ['cleanup','cleanupFailure','closeFailure'])
        assert own['argv']==c.read(directory/'launch.json')['argv']
        assert own['pid']==wait['pid']==row['replayRunnerPid'] and wait['exit']==wait['waitStatus']==row['replayRunnerExit']==0
        assert not Path(f"/proc/{wait['pid']}").exists()
        assert native['native_pid'] not in native_pids and wait['pid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(wait['pid'])
        assert previous<=own['startedMonotonicNs']==row['controllerStartMonotonicNs']<own['endedMonotonicNs']<=row['controllerEndMonotonicNs']<own['deadlineMonotonicNs']
        assert own['deadlineMonotonicNs']==min(deadline-c.LIMITS['auditSeconds']*10**9,own['startedMonotonicNs']+180*10**9)
        previous=row['controllerEndMonotonicNs'];assert previous<=state['collectionEndedMonotonicNs']
        colors=c.readiness(directory,row['colors'],3,True)
        assert row['censusEnvironmentSha256']==c.sha(directory/'census-env.json')
        assert c.read(directory/'census-env.json')==c.census_environment(directory)
        report=c.report_audit(directory/c.REPORT,native['native_pid'],label['case']);assert report==row['censusReport']
        rows.append(dict(label,nativePid=native['native_pid'],censusReport=report,colors=colors))
    assert len(native_pids)==len(runner_pids)==2 and posts==25
    hk=housekeeping(raw)
    argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    last=stages[3];assert last['argv']==argv
    assert state['collectionEndedMonotonicNs']<=last['startedMonotonicNs']<last['deadlineMonotonicNs']<=deadline
    if not collection_stage:
        assert state['finalAudit']==last
        stage(raw,last,argv,state['collectionEndedMonotonicNs'],deadline,state['ownerIdentity']['pid'],None)
        assert last['endedMonotonicNs']<=state['endedMonotonicNs'] and (raw/'saved-audit.stderr').stat().st_size==0
        assert c.read(raw/'audit.json')['complete']
    return dict(schema='rook2-q-reply-lookahead-audit-v1',complete=True,terminalPipelineVerified=not collection_stage,
        sourceReadySha256=c.build.READY_SHA,priorAttempt=state['priorAttempt'],sourceFiles=72,baselineSourceFiles=70,feature=c.FEATURE,prefetch=False,
        focusedTests=4,ttTests=7,genericBuilds=1,searchLives=2,warmups=0,retries=0,orderedPosts=25,
        image=str(image),imageSha256=c.sha(image),buildReceiptSha256=c.sha(raw/'candidate-build/receipt.json'),
        originalReplayAndActualPlacementVerified=True,coldNativeWorkVerified=True,expectedNativeWork=c.WORK,
        validatorControls=c.rejection_controls(),housekeeping=hk,reports=rows,
        scope='Source70 pre-checker diagnostic; one unchecked-Q target index per nonnested previous-child interval. ON/OFF equivalence is a focused exact-source control, not extra replay lives. N/R ledger is independent cross-source evidence supported by TT invariance controls. Logical lead and hit counts do not measure time, slack, removable FULL work or current checker9287 producer cost; no speed/worker/qualification claim.')
def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved-data auditor cannot launch subprocesses')
    for key in ['Popen','run','call','check_call','check_output']:setattr(subprocess,key,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());c.write(args.output,result)
if __name__=='__main__':main()
