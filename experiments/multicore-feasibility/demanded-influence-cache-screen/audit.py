#!/usr/bin/python3
"""Saved132-native demanded-cache generic screen reparse; no new observer, engine or compiler launch."""
import argparse,math,statistics,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
dist=c.UTIL.dist
def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-demanded-influence-cache-screen-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for key in ['preparation','inputSha256','startedMonotonicNs','deadlineMonotonicNs','collectionDeadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','variants','priorEvidence','clocksAreSeparate']:assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['schedule']==prep['schedule']==c.schedule() and state['variants']==prep['variants']==c.variants()
    assert state['priorEvidence']==prep['admission'] and state['clocksAreSeparate'] is True
    assert state['initialAffinity']==c.H and state['collectionComplete'] and state['failure'] is None and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+900*10**9
    collection_deadline=state['collectionDeadlineMonotonicNs'];assert collection_deadline==min(deadline-90*10**9,start+650*10**9)
    assert start<state['collectionEndedMonotonicNs']<collection_deadline
    if during:assert not state['complete'] and not state['accepted'] and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
        assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    assert len(state['runs'])==126 and len(state['idle'])==6
    rows=[];idles=[];native_pids=set();runner_pids=set();posts=0;previous=start
    # owned() subtracts its audit reserve from the enclosing deadline. Add that
    # adapter reserve back so its life cap remains the actual collection deadline.
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label)
        assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        cfg=prep['variants'][label['variant']];row=c.read(directory/'row.json');step={k:label[k] for k in ['case','variant','warmup','repeat']}
        native,count=c.audit.lifetime(directory,row,step,Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256']);posts+=count
        previous=c.UTIL.owned(directory,row,previous,collection_deadline+c.LIMITS['auditSeconds']*10**9,state['ownerIdentity']['pid']);assert previous<=state['collectionEndedMonotonicNs']
        assert native['native_pid'] not in native_pids and row['replayRunnerPid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(row['replayRunnerPid'])
        assert all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in c.METRICS)
        assert 'colors' not in row and not (directory/'colors.json').exists()
        rows.append(dict(label,**{k:row[k] for k in c.METRICS},nativePid=native['native_pid'],
            nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s'],nativeReceipt=c.bind(directory/'native.json')))
    assert posts==prep['orderedPosts']==c.ordered_posts()==1470 and sum(r['warmup'] for r in rows)==18
    for name,saved in zip(c.NAMES,state['idle']):
        directory=raw/'lives'/('idle-'+name)
        assert saved==dict(variant=name,directory=str(directory),rowSha256=c.sha(directory/'probe.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        cfg=prep['variants'][name];row=c.read(directory/'probe.json');native=c.native_receipt(directory/'native.json',Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert c.read(directory/'launch.json')==dict(argv=c.supervisor(Path(cfg['path']),cfg['budget'],directory,cfg['options']),variant=name,kind='startup-idle-shutdown')
        previous=c.UTIL.owned(directory,row,previous,collection_deadline+c.LIMITS['auditSeconds']*10**9,state['ownerIdentity']['pid'],True);assert previous<=state['collectionEndedMonotonicNs']
        assert native['native_pid'] not in native_pids and row['supervisorPid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(row['supervisorPid'])
        assert (directory/'stdin.raw').read_bytes()==b'cm_parm\nquit\n' and (directory/'stdout.raw').read_bytes()==b'cm_parm\n' and (directory/'stderr').stat().st_size==0
        for path,digest in row['sha256'].items():assert c.sha(directory/path)==digest
        assert row['nativePid']==native['native_pid'] and row['supervisorPid']==native['supervisor_pid']
        assert row['wholeCpuSeconds']==native['total_cpu_s'] and row['wholeWallNs']==native['wall_ns'] and row['rssKiB']==native['maxrss_linux_kib']
        assert row['idleCpuTicks']==row['shutdownStartCpuTicks']-row['startupCpuTicks']>=0 and row['idleCpuSeconds']==row['idleCpuTicks']/row['tickHz']
        assert row['tickHz']>0 and row['idleNs']==row['idleEndMonotonicNs']-row['idleStartMonotonicNs']>=c.LIMITS['idleNs']
        assert native['start_monotonic_ns']<row['idleStartMonotonicNs']<row['idleEndMonotonicNs']<native['reaped_monotonic_ns']
        assert row['placement']==c.audit_placement(directory,native,prep['inputSha256']);assert 'colors' not in row and not (directory/'colors.json').exists()
        assert row['environmentGuard']==dict(applicable=False,reason='deliberate-idle',accepted=None)
        idles.append(dict(row,nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s']))
    assert len(native_pids)==len(runner_pids)==132
    housekeeping=c.UTIL.housekeeping(raw,132)
    guards=c.reparse_guards(state,rows)
    terminal=state['finalAudit'];argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert terminal['argv']==argv and state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['deadlineMonotonicNs']<=deadline
    assert terminal['deadlineMonotonicNs']==min(deadline-90*10**9,terminal['startedMonotonicNs']+90*10**9)
    if not during:
        assert terminal['complete'] and terminal['failure'] is None and not any(k in terminal for k in ['cleanup','cleanupFailure'])
        wait,identity=terminal['wait'],terminal['identity']
        assert terminal['pid']==wait['pid']==identity['pid'] and wait['exit']==wait['waitStatus']==0
        assert wait['startTicks']==identity['startTicks'] and wait['parent']==identity['parent']==state['ownerIdentity']['pid'] and wait['pgid']==identity['pgid']==terminal['pid']
        assert not Path('/proc/'+str(terminal['pid'])).exists()
        assert terminal['endedMonotonicNs']<terminal['deadlineMonotonicNs'] and terminal['endedMonotonicNs']<=state['endedMonotonicNs']
        for stream in ['stdout','stderr']:assert c.sha(raw/('audit.'+stream))==terminal[stream+'Sha256']
        assert (raw/'audit.stderr').stat().st_size==0 and c.read(raw/'audit.json')['complete']
    distributions=[]
    for case in c.CASES:
        for name in c.NAMES:
            values=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in values]==[1,2,3,4,5,6] and sorted(r['slot'] for r in values)==list(range(6))
            distributions.append(dict(case=case,variant=name,metrics={k:dist([r[k] for r in values]) for k in c.METRICS}))
    sums={name:{k:sum(g['metrics'][k]['median'] for g in distributions if g['variant']==name) for k in c.METRICS if k!='rssKiB'} for name in c.NAMES}
    pairs=[('on1_vs_off1','on1','off1'),('on4_vs_off4','on4','off4'),('off1_vs_old1_drift','off1','old1'),('off4_vs_old4_drift','off4','old4'),('on1_vs_old1_complete','on1','old1'),('on4_vs_old4_complete','on4','old4'),('old4_vs_old1','old4','old1'),('off4_vs_off1','off4','off1'),('on4_vs_on1','on4','on1')]
    ratios={label:{k:sums[a][k]/sums[b][k] for k in sums[a]} for label,a,b in pairs}
    comparisons={label:{k:100*(v-1) for k,v in values.items()} for label,values in ratios.items()}
    percase=[]
    for case in c.CASES:
        values={g['variant']:g['metrics'] for g in distributions if g['case']==case}
        percase.append(dict(case=case,comparisons={label:{k:values[a][k]['median']/values[b][k]['median'] for k in sums[a]} for label,a,b in pairs}))
    return dict(schema='rook2-demanded-influence-cache-screen-audit-v1',complete=True,terminalPipelineVerified=not during,
        measurementStartedMonotonicNs=start,measurementDeadlineMonotonicNs=deadline,measurementSeconds=900,collectionDeadlineMonotonicNs=collection_deadline,collectionMaximumSeconds=650,clocksAreSeparate=True,
        admission=prep['admission'],newTests=0,newBuilds=0,newTraining=0,newPgo=0,nativeLives=132,searchLives=126,idleLives=6,measuredLives=108,warmups=18,extraRetryLives=0,orderedPosts=posts,
        actualRolesVerified=True,coldColorsReportWritten=False,perLifeColdCacheRecoveredClaim=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        housekeeping=housekeeping,actualNativeEnvironmentVerified=True,environmentWitnessIsNotHitCount=True,nativeEnvironmentWitnesses=[c.read(raw/'lives'/c.name_of(label)/'native.json.input-gate.json')['native_environment'] for label in c.schedule()]+[c.read(raw/'lives'/('idle-'+name)/'native.json.input-gate.json')['native_environment'] for name in c.NAMES],environmentGuards=guards,environmentGuardAccepted=True,rows=rows,idle=idles,distributions=distributions,sumsOfCaseMedians=sums,ratios=ratios,comparisonsPercent=comparisons,perCase=percase,
        nativeTotals=dict(allSearchCpuSeconds=sum(r['wholeCpuSeconds'] for r in rows),allWholeWallNs=sum(r['wholeWallNs'] for r in rows),
            measuredCpuSeconds=sum(r['wholeCpuSeconds'] for r in rows if not r['warmup']),idleCpuSeconds=sum(r['wholeCpuSeconds'] for r in idles),idleWholeWallNs=sum(r['wholeWallNs'] for r in idles),maxPerLifeRssKiB=max(r['rssKiB'] for r in rows+idles),rssPeaksAreNotAdditive=True),
        workScope=prep['workScope'],limits='Fixed3-case generic screen,1warm+6measured observations/cell and6idle probes; every config occupies all6 measured slots once/case. Six-value medians/ranges descriptive, not significance. Same-image ON/OFF, OFF/old drift and ON/old complete effects are distinct; no causal subtraction. Actual native env before first input is a label witness, not hit count or instruction trace. Existing readiness sampling unchanged; no cold colors serialization. Mode1 CPU/wall guard rejects without filtering/retry; idle inapplicable. No retune/PGO/full54/regular12/qualification/adoption or host-isolation claim.')

def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['measurementDeadlineMonotonicNs']
    c.write(args.output,result)
if __name__=='__main__':main()
