#!/usr/bin/python3
"""Saved-data-only audit of the two unstarted lives and reused controls/build."""
import argparse,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import continue_lives as lane
c=lane.c
def housekeeping(raw,count):
    v=c.read(raw/'housekeeping.json');assert v['helperCpus']==c.H and v['failure'] is None and v['restored'] is not None
    assert len(v['applies'])==count and v['postRestoreSelfAffinity']==c.H
    original={(r['pid'],r['tid'],r['starttime']):r['affinity'] for r in v['originals']};leaders={(r['pid'],r['starttime']):r['affinity'] for r in v['leaders']};seen=set()
    assert len(original)==len(v['originals']) and len(leaders)==len(v['leaders'])
    for event in v['applies']:
        assert event['cpus']==event['selfAffinity']==c.H
        for row in event['selectedTasks']:
            key=row['pid'],row['tid'],row['starttime'];assert row['after']==c.H and row['before']==(c.H if key in seen else original[key]);seen.add(key)
    assert seen==set(original)
    for row in v['restored']:
        key=row['pid'],row['tid'],row['starttime']
        if key in original:assert not row['inheritedNewThread'] and row['restored']==original[key]
        else:
            masks=[mask for (pid,_),mask in leaders.items() if pid==row['pid']];assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]
    return dict(applyCount=count,originalTasks=len(original),restoredTasks=len(v['restored']),sha256=c.sha(raw/'housekeeping.json'))
def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prior,prep=lane.prior()
    assert state['schema']==plan['schema']=='rook2-q-reply-lookahead-lives-continuation-v1'
    for key in ['prior','priorResultSha256','originalStartedMonotonicNs','startedMonotonicNs','deadlineMonotonicNs','inputSha256','schedule','ownerIdentity','image','imageSha256']:assert state[key]==plan[key]
    assert state['prior']==str(lane.PRIOR) and state['priorResultSha256']==lane.PRIOR_SHA and state['inputSha256']==lane.inputs()
    assert state['originalStartedMonotonicNs']==prior['startedMonotonicNs'] and state['deadlineMonotonicNs']==prior['deadlineMonotonicNs']
    assert state['image']==prior['image'] and state['imageSha256']==prior['imageSha256'] and state['schedule']==c.schedule()
    assert state['collectionComplete'] and state['failure'] is None and not state['signals']
    assert prior['endedMonotonicNs']<state['startedMonotonicNs']<state['collectionEndedMonotonicNs']<state['deadlineMonotonicNs']
    if during:assert not state['complete'] and time.monotonic_ns()<state['deadlineMonotonicNs']
    else:
        assert state['complete'] and state['inputsUnchanged'] and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
        assert state['endedMonotonicNs']<state['deadlineMonotonicNs']
    oldaudit=c.load('q_reply_reused_control_audit',c.HERE/'audit.py');previous=prior['startedMonotonicNs']
    for row,selector,expected in zip(prior['stages'][:2],['q_reply_lookahead','tt_prefetch'],[prep['censusTests'],prep['ttTests']]):
        previous=oldaudit.stage(lane.PRIOR,row,c.test_command(lane.PRIOR,selector),previous,prior['deadlineMonotonicNs'],prior['ownerIdentity']['pid'],'16777216')
        assert row['passedTests']==c.passed_tests(lane.PRIOR,row['name'],expected)
    previous=oldaudit.stage(lane.PRIOR,prior['stages'][2],c.build_command(lane.PRIOR),previous,prior['deadlineMonotonicNs'],prior['ownerIdentity']['pid'],None)
    assert c.build.snapshot(lane.PRIOR/'source-before')==prep['source'];assert prior['validatorControls']==c.rejection_controls()
    assert c.sha(lane.PRIOR/'candidate-build/receipt.json')==prior['buildReceiptSha256']
    assert len(state['runs'])==2;rows=[];pids=set();runners=set();posts=0;previous=state['startedMonotonicNs']
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label);assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        row=c.read(directory/'row.json');step={k:label[k] for k in ['case','variant','warmup','repeat']}
        native,count=c.audit.lifetime(directory,row,step,Path(state['image']),3,c.OPTIONS,prep['inputSha256']);posts+=count
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256'])
        own=c.read(directory/'ownership.json');wait=own['wait'];assert own['complete'] and own['failure'] is None and not any(k in own for k in ['cleanup','cleanupFailure','closeFailure'])
        assert own['argv']==c.read(directory/'launch.json')['argv'] and own['pid']==wait['pid']==row['replayRunnerPid']
        assert wait['exit']==wait['waitStatus']==row['replayRunnerExit']==0 and not Path(f"/proc/{wait['pid']}").exists()
        assert native['native_pid'] not in pids and wait['pid'] not in runners;pids.add(native['native_pid']);runners.add(wait['pid'])
        assert previous<=own['startedMonotonicNs']==row['controllerStartMonotonicNs']<own['endedMonotonicNs']<=row['controllerEndMonotonicNs']<own['deadlineMonotonicNs']
        assert own['deadlineMonotonicNs']==min(state['deadlineMonotonicNs']-120*10**9,own['startedMonotonicNs']+180*10**9);previous=row['controllerEndMonotonicNs']
        assert previous<=state['collectionEndedMonotonicNs']
        colors=c.readiness(directory,row['colors'],3,True)
        assert row['censusEnvironmentSha256']==c.sha(directory/'census-env.json') and c.read(directory/'census-env.json')==c.census_environment(directory)
        report=c.report_audit(directory/c.REPORT,native['native_pid'],label['case']);assert row['censusReport']==report
        rows.append(dict(label,censusReport=report,colors=colors,nativePid=native['native_pid']))
    assert len(pids)==len(runners)==2 and posts==25
    hk=[housekeeping(lane.PRIOR,3),housekeeping(raw,2)]
    terminal=state['finalAudit'];assert terminal['argv']==['/usr/bin/python3','-B',str(lane.HERE/'continue_audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['deadlineMonotonicNs']<=state['deadlineMonotonicNs']
    assert terminal['deadlineMonotonicNs']==min(state['deadlineMonotonicNs'],terminal['startedMonotonicNs']+120*10**9)
    if not during:
        assert terminal['complete'] and terminal['failure'] is None and not any(k in terminal for k in ['cleanup','cleanupFailure'])
        wait=terminal['wait'];ident=terminal['identity'];assert terminal['pid']==wait['pid']==ident['pid'] and wait['exit']==wait['waitStatus']==0
        assert wait['startTicks']==ident['startTicks'] and wait['parent']==state['ownerIdentity']['pid'] and wait['pgid']==terminal['pid'] and not Path(f"/proc/{wait['pid']}").exists()
        assert terminal['endedMonotonicNs']<terminal['deadlineMonotonicNs'] and terminal['endedMonotonicNs']<=state['endedMonotonicNs']
        for stream in ['stdout','stderr']:assert c.sha(raw/('audit.'+stream))==terminal[stream+'Sha256']
        assert (raw/'audit.stderr').stat().st_size==0 and c.read(raw/'audit.json')['complete']
    return dict(schema='rook2-q-reply-lookahead-continuation-audit-v1',complete=True,terminalPipelineVerified=not during,sourceReadySha256=c.build.READY_SHA,
        originalPipelineFailed=True,originalFailure=prior['failure'],priorRaw=str(lane.PRIOR),priorResultSha256=lane.PRIOR_SHA,
        originalStartedMonotonicNs=prior['startedMonotonicNs'],deadlineMonotonicNs=prior['deadlineMonotonicNs'],focusedTests=4,ttTests=7,genericBuilds=1,searchLives=2,orderedPosts=25,
        expectedNativeWork=c.WORK,coldNativeWorkVerified=True,originalReplayAndActualPlacementVerified=True,prefetch=False,
        image=state['image'],imageSha256=state['imageSha256'],validatorControls=c.rejection_controls(),housekeeping=hk,reports=rows,
        scope='Original source70 pre-checker cohort only; disjoint logical N/R lead is not elapsed slack or removable time. No worker/performance/qualification claim. Prior failed attempts and all successful test/build receipts retained; no successful replay repeats.')
def main():
    def forbid(*a,**k):raise AssertionError('saved audit cannot launch subprocesses')
    for key in ['Popen','run','call','check_call','check_output']:setattr(subprocess,key,forbid)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    started=time.monotonic_ns();v=audit_run(args.raw,args.collection_stage);v.update(auditStartedMonotonicNs=started,auditEndedMonotonicNs=time.monotonic_ns());c.write(args.output,v)
if __name__=='__main__':main()
