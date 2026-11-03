#!/usr/bin/python3
"""Saved72-life generic screen reparse; no new observer, engine or compiler launch."""
import argparse,math,statistics,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
dist=c.UTIL.dist
def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-bmi1-influence-screen-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for key in ['preparation','inputSha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','variants','priorEvidence','clocksAreSeparate']:assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['schedule']==prep['schedule']==c.schedule() and state['variants']==prep['variants']==c.variants()
    assert state['priorEvidence']==prep['admission'] and state['clocksAreSeparate'] is True
    assert state['initialAffinity']==c.H and state['collectionComplete'] and state['failure'] is None and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+600*10**9
    assert start<state['collectionEndedMonotonicNs']<deadline
    if during:assert not state['complete'] and not state['accepted'] and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
        assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    assert len(state['runs'])==72 and 'idle' not in state
    rows=[];native_pids=set();runner_pids=set();posts=0;previous=start
    for label,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(label)
        assert saved==dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        cfg=prep['variants'][label['variant']];row=c.read(directory/'row.json');step={k:label[k] for k in ['case','variant','warmup','repeat']}
        native,count=c.audit.lifetime(directory,row,step,Path(cfg['path']),cfg['budget'],cfg['options'],prep['inputSha256'])
        assert row['orderedPosts']==count and row['placement']==c.audit_placement(directory,native,prep['inputSha256']);posts+=count
        previous=c.UTIL.owned(directory,row,previous,deadline,state['ownerIdentity']['pid']);assert previous<=state['collectionEndedMonotonicNs']
        assert native['native_pid'] not in native_pids and row['replayRunnerPid'] not in runner_pids
        native_pids.add(native['native_pid']);runner_pids.add(row['replayRunnerPid'])
        assert all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in c.METRICS)
        assert 'colors' not in row and not (directory/'colors.json').exists()
        rows.append(dict(label,**{k:row[k] for k in c.METRICS},nativePid=native['native_pid'],
            nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s'],nativeReceipt=c.bind(directory/'native.json')))
    assert posts==840 and sum(r['warmup'] for r in rows)==18
    assert len(native_pids)==len(runner_pids)==72
    guards=c.reparse_guards(state,rows)
    housekeeping=c.UTIL.housekeeping(raw,72)
    terminal=state['finalAudit'];argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert terminal['argv']==argv and state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['deadlineMonotonicNs']<=deadline
    assert terminal['deadlineMonotonicNs']==min(deadline,terminal['startedMonotonicNs']+90*10**9)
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
            assert [r['repeat'] for r in values]==[1,2,3] and len({r['slot'] for r in values})==3
            distributions.append(dict(case=case,variant=name,metrics={k:dist([r[k] for r in values]) for k in c.METRICS}))
    sums={name:{k:sum(g['metrics'][k]['median'] for g in distributions if g['variant']==name) for k in c.METRICS if k!='rssKiB'} for name in c.NAMES}
    pairs=[('generic1_vs_old1_complete_drift','generic1','old1'),('generic4_vs_old4_complete_drift','generic4','old4'),
        ('bmi1_vs_generic1','bmi1','generic1'),('bmi4_vs_generic4','bmi4','generic4'),('bmi1_vs_old1','bmi1','old1'),('bmi4_vs_old4','bmi4','old4'),
        ('old4_vs_old1','old4','old1'),('generic4_vs_generic1','generic4','generic1'),('bmi4_vs_bmi1','bmi4','bmi1')]
    ratios={label:{k:sums[a][k]/sums[b][k] for k in sums[a]} for label,a,b in pairs}
    comparisons={label:{k:100*(v-1) for k,v in values.items()} for label,values in ratios.items()}
    percase=[]
    for case in c.CASES:
        values={g['variant']:g['metrics'] for g in distributions if g['case']==case}
        percase.append(dict(case=case,comparisons={label:{k:values[a][k]['median']/values[b][k]['median'] for k in sums[a]} for label,a,b in pairs}))
    return dict(schema='rook2-bmi1-influence-screen-audit-v1',complete=True,terminalPipelineVerified=not during,
        measurementStartedMonotonicNs=start,measurementDeadlineMonotonicNs=deadline,measurementSeconds=600,clocksAreSeparate=True,
        admission=prep['admission'],newTests=0,newBuilds=0,newTraining=0,newPgo=0,searchLives=72,idleLives=0,measuredLives=54,warmups=18,extraRetryLives=0,orderedPosts=840,
        actualRolesVerified=True,coldColorsReportWritten=False,perLifeColdCacheRecoveredClaim=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,selectedEnvironmentColdGate=True,
        rows=rows,environmentGuards=guards,environmentGuardAccepted=True,actualNativeEnvironmentVerified=True,nativeEnvironmentWitnesses=[c.read(raw/'lives'/c.name_of(label)/'native.json.input-gate.json')['native_environment'] for label in c.schedule()],distributions=distributions,sumsOfCaseMedians=sums,ratios=ratios,comparisonsPercent=comparisons,perCase=percase,
        nativeTotals=dict(allSearchCpuSeconds=sum(r['wholeCpuSeconds'] for r in rows),allWholeWallNs=sum(r['wholeWallNs'] for r in rows),
            measuredCpuSeconds=sum(r['wholeCpuSeconds'] for r in rows if not r['warmup']),maxPerLifeRssKiB=max(r['rssKiB'] for r in rows),rssPeaksAreNotAdditive=True),
        workScope=prep['workScope'],limits='One fixed3-case generic screen with1warm+3observations/cell and six configurations; three distinct measured slots per cell and identical per-case slot histograms within each thread budget, not full6-slot balance. Matching generic controls price complete pointer/dispatch/code drift; no causal subtraction. Actual BMI1 unit witness, source constructor and advertised CPU metadata support entry selection; actual engine env key captured before input is not a per-life instruction trace. Existing native readiness sampling stays unchanged; only cold report serialization omitted. No retune/rescue/PGO/full54/regular12/significance/qualification/adoption or hot sampling-cost-removal claim.')

def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['measurementDeadlineMonotonicNs']
    c.write(args.output,result)
if __name__=='__main__':main()
