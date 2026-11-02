#!/usr/bin/python3
"""Reparse saved60-life original replay evidence; launches no processes."""
import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import time
sys.dont_write_bytecode=True
import screen_common as c

def dist(values):return dict(min=min(values),median=statistics.median(values),max=max(values))

def housekeeping(raw):
    v=c.read(raw/'housekeeping.json');assert v['helperCpus']==c.H and v['failure'] is None and v['restored'] is not None
    assert len(v['applies'])==60 and v['postRestoreSelfAffinity']==c.H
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
    return dict(applyCount=60,originalTasks=len(original),restoredTasks=len(v['restored']),sha256=c.sha(raw/'housekeeping.json'))

def audit_run(raw,collection_stage=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json')
    assert state['schema']==plan['schema']=='rook2-q-entry-position-borrow-screen-v1'
    prep=c.preparation(state['preparation']);assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    assert state['inputSha256']==plan['inputSha256']==prep['inputSha256']
    assert state['schedule']==plan['schedule']==prep['schedule']==c.schedule()
    assert state['variants']==plan['variants']==prep['variants']
    assert state['startedMonotonicNs']==plan['startedMonotonicNs']
    assert state['deadlineMonotonicNs']==plan['deadlineMonotonicNs']==state['startedMonotonicNs']+1800*10**9
    assert state['collectionComplete'] and state['failure'] is None and not state['signals']
    assert state['startedMonotonicNs']<state['collectionEndedMonotonicNs']<state['deadlineMonotonicNs']
    if collection_stage:
        assert not state['complete'] and not state['accepted'] and state['finalAudit'] is None
        assert time.monotonic_ns()<state['deadlineMonotonicNs']
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputBytesUnchanged']
        assert state['endedMonotonicNs']<state['deadlineMonotonicNs']
    assert len(state['runs'])==60
    native_pids=set();runner_pids=set();posts=0;rows=[];previous=state['startedMonotonicNs']
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label)
        assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        row=c.read(directory/'row.json');step={key:label[key] for key in ['case','variant','warmup','repeat']}
        cfg=prep['variants'][label['variant']]
        assert c.sha(cfg['path'])==cfg['sha256']
        native,count=c.audit.lifetime(directory,row,step,Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256']);posts+=count
        ownership=c.read(directory/'ownership.json');wait=ownership['wait']
        assert ownership['complete'] and ownership['failure'] is None
        assert not any(k in ownership for k in ['cleanup','cleanupFailure','closeFailure'])
        assert ownership['argv']==c.read(directory/'launch.json')['argv']
        assert ownership['pid']==row['replayRunnerPid']==wait['pid'] and wait['exit']==wait['waitStatus']==row['replayRunnerExit']==0
        assert not Path(f"/proc/{wait['pid']}").exists()
        assert native['native_pid'] not in native_pids and wait['pid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(wait['pid'])
        assert previous<=ownership['startedMonotonicNs']==row['controllerStartMonotonicNs']<ownership['endedMonotonicNs']<=row['controllerEndMonotonicNs']<ownership['deadlineMonotonicNs']
        assert ownership['deadlineMonotonicNs']==min(state['deadlineMonotonicNs']-c.LIMITS['auditSeconds']*10**9,ownership['startedMonotonicNs']+180*10**9)
        previous=row['controllerEndMonotonicNs'];assert previous<=state['collectionEndedMonotonicNs']
        colors=c.readiness(directory,row['colors'],cfg['budget'],True)
        rows.append(dict(label,**{k:row[k] for k in c.METRICS},colors=colors))
    assert len(native_pids)==len(runner_pids)==60 and posts==sum(len(row['posts']) for row in c.read(c.SPEC/'replay-oracle.json')['cases'] if row['id'] in c.CASES)*20
    hk=housekeeping(raw)
    if not collection_stage:
        terminal=c.read(raw/'audit-terminal.json');assert terminal==state['finalAudit']
        assert terminal['complete'] and terminal['failure'] is None
        assert not any(k in terminal for k in ['cleanup','cleanupFailure','closeFailure'])
        assert terminal['argv']==['/usr/bin/python3','-B',str(c.HERE/'screen_audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
        wait=terminal['wait'];assert terminal['pid']==wait['pid'] and wait['exit']==wait['waitStatus']==0
        assert not Path(f"/proc/{wait['pid']}").exists()
        assert state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['endedMonotonicNs']<=state['endedMonotonicNs']
        assert terminal['deadlineMonotonicNs']==min(state['deadlineMonotonicNs'],terminal['startedMonotonicNs']+c.LIMITS['auditSeconds']*10**9)
        assert terminal['endedMonotonicNs']<terminal['deadlineMonotonicNs']
        for stream in ['stdout','stderr']:assert c.sha(raw/('audit.'+stream))==terminal[stream+'Sha256']
        assert (raw/'audit.stderr').stat().st_size==0
        assert c.read(raw/'audit.json')['complete']
    measured_slots={case:{name:[0]*4 for name in c.NAMES} for case in c.CASES}
    for row in rows:
        if not row['warmup']: measured_slots[row['case']][row['variant']][row['slot']]+=1
    assert all(counts==[1,1,1,1] for case_slots in measured_slots.values() for counts in case_slots.values())
    groups=[]
    for case in c.CASES:
        for name in c.NAMES:
            selected=[row for row in rows if row['case']==case and row['variant']==name and not row['warmup']]
            assert [r['repeat'] for r in selected]==[1,2,3,4]
            groups.append(dict(case=case,variant=name,metrics={k:dist([r[k] for r in selected]) for k in c.METRICS}))
    sums={name:{k:sum(row['metrics'][k]['median'] for row in groups if row['variant']==name) for k in c.METRICS if k!='rssKiB'} for name in c.NAMES}
    return dict(schema='rook2-q-entry-position-borrow-screen-audit-v1',complete=True,terminalPipelineVerified=not collection_stage,
        searchLives=60,warmups=12,measured=48,orderedPosts=posts,nativeExit0=60,originalReplayAndActualPlacementVerified=True,
        exactFinalNRClaim=False,workScope='Original exact semantic posts/work projection; no independent cold final N/R report exists on these images',
        housekeeping=hk,perCase=groups,sumCaseMedians=sums,perLife=rows,
        candidatePercentVsChecker={str(mode):{metric:100*(sums['new'+str(mode)][metric]/sums['old'+str(mode)][metric]-1) for metric in sums['old'+str(mode)]} for mode in [1,3]},sourceEvidence=prep['sourceEvidence'],
        measuredSlotCounts=measured_slots,readinessReporting=dict(disabledMode1Validated=30,enabledMode3Validated=30,absentFieldsImputed=False),
        limits='Four measured observations/cell; each config occupies all four slots once per case. Only original35/08/43; generic-image screen with host/order/cache drift, not PGO, significance, qualification or adoption.')

def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved auditor cannot launch subprocesses')
    for key in ['Popen','run','call','check_call','check_output']:setattr(subprocess,key,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    began=time.monotonic_ns();value=audit_run(args.raw,args.collection_stage)
    value.update(auditStartedMonotonicNs=began,auditEndedMonotonicNs=time.monotonic_ns());c.write(args.output,value)

if __name__=='__main__':main()
