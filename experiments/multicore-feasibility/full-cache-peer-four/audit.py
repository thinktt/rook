#!/usr/bin/python3
"""Saved-data-only65-life generic screen reconciliation."""
import argparse,os,statistics,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
def housekeeping(raw,count):
    v=c.read(raw/'housekeeping.json');assert v['helperCpus']==c.H and v['failure'] is None and v['restored'] is not None
    assert len(v['applies'])==count and v['postRestoreSelfAffinity']==c.H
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
    return dict(applyCount=count,originalTasks=len(original),restoredTasks=len(v['restored']),sha256=c.sha(raw/'housekeeping.json'))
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

def owned(directory,row,previous,deadline,parent,idle=False):
    own=c.read(directory/'ownership.json');wait=own['wait']
    assert own['complete'] and own['failure'] is None and not any(k in own for k in ['cleanup','cleanupFailure','closeFailure'])
    assert own['argv']==c.read(directory/'launch.json')['argv']
    assert own['pid']==wait['pid']==row['supervisorPid' if idle else 'replayRunnerPid']
    assert wait['exit']==wait['waitStatus']==0 and wait['parent']==parent and wait['pgid']==wait['pid']
    assert not Path(f"/proc/{wait['pid']}").exists()
    if not idle:assert row['replayRunnerExit']==0
    assert previous<=own['startedMonotonicNs']==row['controllerStartMonotonicNs']<own['endedMonotonicNs']<=row['controllerEndMonotonicNs']<own['deadlineMonotonicNs']
    assert own['deadlineMonotonicNs']==min(deadline-c.LIMITS['auditSeconds']*10**9,own['startedMonotonicNs']+c.LIMITS['lifeSeconds']*10**9)
    return row['controllerEndMonotonicNs']
def dist(values):return dict(samples=values,min=min(values),median=statistics.median(values),max=max(values))
def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-full-cache-peer-four-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for k in ['preparation','inputSha256','sourceReadySha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','options']:assert state[k]==plan[k]
    assert state['inputSha256']==prep['inputSha256'] and state['sourceReadySha256']==c.READY_SHA
    assert state['schedule']==prep['schedule']==c.schedule() and state['options']==c.FLAGS and state['initialAffinity']==c.H
    assert state['collectionComplete'] and state['failure'] is None and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+900*10**9
    assert start<state['collectionEndedMonotonicNs']<deadline
    if during:assert not state['complete'] and not state['accepted'] and state['finalAudit'] is None and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
    assert c.build.snapshot(raw/'source-before')==prep['source']
    stages=state['stages'];groups=prep['focusedGroups']
    assert [s['name'] for s in stages]==[g['name'] for g in groups]+['generic-build','saved-audit']
    previous=start;stage_pids=set()
    for row,g in zip(stages,groups):
        previous=stage(raw,row,c.test_command(raw,g),previous,deadline,state['ownerIdentity']['pid'],'16777216')
        assert row['passedTests']==c.passed_tests(raw,row['name'],g['expectedTests']);assert row['pid'] not in stage_pids;stage_pids.add(row['pid'])
    row=stages[-2];previous=stage(raw,row,c.build_command(raw),previous,deadline,state['ownerIdentity']['pid'],None)
    assert row['pid'] not in stage_pids;stage_pids.add(row['pid'])
    receipt=c.build.admit(raw/'candidate-build');image=raw/'rook2-candidate'
    assert receipt['sourceBefore']==receipt['sourceAfter']==prep['source']
    assert state['image']==str(image) and c.sha(image)==state['imageSha256']==receipt['binarySha256']==c.sha(receipt['binary'])
    assert c.sha(raw/'candidate-build/receipt.json')==state['buildReceiptSha256']
    configs=c.variants(image,state['imageSha256']);assert len(state['runs'])==60 and len(state['idle'])==5
    native_pids=set();runner_pids=set();posts=0;rows=[];idles=[]
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label);assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        cfg=configs[label['variant']];row=c.read(directory/'row.json');step={k:label[k] for k in ['case','variant','warmup','repeat']}
        native,count=c.audit.lifetime(directory,row,step,Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256']);posts+=count
        previous=owned(directory,row,previous,deadline,state['ownerIdentity']['pid']);assert previous<=state['collectionEndedMonotonicNs']
        assert native['native_pid'] not in native_pids and row['replayRunnerPid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(row['replayRunnerPid'])
        colors=c.readiness(directory,row['colors'],cfg['budget'])
        rows.append(dict(label,**{k:row[k] for k in c.METRICS},colors=colors,nativePid=native['native_pid'],
            nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s'],
            nativeReceipt=dict(path=str(directory/'native.json'),sha256=c.sha(directory/'native.json'))))
    assert posts==700
    for name,saved in zip(c.NAMES,state['idle']):
        directory=raw/'lives'/('idle-'+name);assert saved==dict(variant=name,directory=str(directory),rowSha256=c.sha(directory/'probe.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        cfg=configs[name];row=c.read(directory/'probe.json');native=c.native_receipt(directory/'native.json',Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert c.read(directory/'launch.json')==dict(argv=c.supervisor(Path(cfg['path']),cfg['budget'],directory,cfg['options']),variant=name,kind='startup-idle-shutdown')
        previous=owned(directory,row,previous,deadline,state['ownerIdentity']['pid'],True);assert previous<=state['collectionEndedMonotonicNs']
        assert native['native_pid'] not in native_pids and row['supervisorPid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(row['supervisorPid'])
        assert (directory/'stdin.raw').read_bytes()==b'cm_parm\nquit\n' and (directory/'stdout.raw').read_bytes()==b'cm_parm\n' and (directory/'stderr').stat().st_size==0
        for path,digest in row['sha256'].items():assert c.sha(directory/path)==digest
        assert row['nativePid']==native['native_pid'] and row['supervisorPid']==native['supervisor_pid']
        assert row['wholeCpuSeconds']==native['total_cpu_s'] and row['wholeWallNs']==native['wall_ns'] and row['rssKiB']==native['maxrss_linux_kib']
        assert row['idleCpuTicks']==row['shutdownStartCpuTicks']-row['startupCpuTicks']>=0 and row['idleCpuSeconds']==row['idleCpuTicks']/row['tickHz']
        assert row['tickHz']>0 and row['idleNs']==row['idleEndMonotonicNs']-row['idleStartMonotonicNs']>=c.LIMITS['idleNs']
        assert native['start_monotonic_ns']<row['idleStartMonotonicNs']<row['idleEndMonotonicNs']<native['reaped_monotonic_ns']
        assert row['placement']==c.audit_placement(directory,native,prep['inputSha256']);c.readiness(directory,row['colors'],cfg['budget'],True)
        idles.append(row)
    assert len(native_pids)==len(runner_pids)==65
    hk=housekeeping(raw,len(groups)+1+65)
    last=stages[-1];argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert last['argv']==argv and state['collectionEndedMonotonicNs']<=last['startedMonotonicNs']<last['deadlineMonotonicNs']<=deadline
    if not during:
        assert state['finalAudit']==last;stage(raw,last,argv,state['collectionEndedMonotonicNs'],deadline,state['ownerIdentity']['pid'],None)
        assert last['endedMonotonicNs']<=state['endedMonotonicNs'] and (raw/'saved-audit.stderr').stat().st_size==0 and c.read(raw/'audit.json')['complete']
    distributions=[]
    for case in c.CASES:
        for name in c.NAMES:
            values=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in values]==[1,2,3]
            distributions.append(dict(case=case,variant=name,metrics={k:dist([r[k] for r in values]) for k in c.METRICS}))
    sums={name:{k:sum(g['metrics'][k]['median'] for g in distributions if g['variant']==name) for k in c.METRICS if k!='rssKiB'} for name in c.NAMES}
    comparisons={label:{k:100*(sums[a][k]/sums[b][k]-1) for k in sums[a]} for label,a,b in
        [('new1_vs_old1','new1','old1'),('new3_vs_old3_complete_refactor_drift','new3','old3'),('new4_vs_new3','new4','new3'),
         ('new4_vs_old3','new4','old3'),('old3_vs_old1_serial','old3','old1'),('new3_vs_new1_serial','new3','new1'),('new4_vs_new1_serial','new4','new1')]}
    return dict(schema='rook2-full-cache-peer-four-audit-v1',complete=True,terminalPipelineVerified=not during,
        originalStartedMonotonicNs=start,deadlineMonotonicNs=deadline,sourceReadySha256=c.READY_SHA,imageSha256=c.sha(image),
        focusedGroups=groups,focusedTestExecutions=sum(len(g['expectedTests']) for g in groups),genericBuilds=1,searchLives=60,idleLives=5,
        measuredLives=45,warmups=15,retries=0,orderedPosts=700,actualRolesVerified=True,housekeeping=hk,
        configurations=configs,rows=rows,idle=idles,distributions=distributions,sumsOfCaseMedians=sums,comparisonsPercent=comparisons,
        workScope=prep['workScope'],mode4ColdActivationJoinAndCacheRecoveryVerified=True,
        limits='Three rotated observations per cell; not full five-slot balance. Generic timing only. New1/new3 price complete pawn-chain refactor and code/layout drift, not solely extra-helper overhead. Mode4 transport copy is temporary research debt. No PGO, full54, exact-all-work qualification, significance, adoption or host-exclusivity claim.')
def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved-data auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['deadlineMonotonicNs']
    c.write(args.output,result)
if __name__=='__main__':main()
