#!/usr/bin/python3
"""Read-only324-life mirrored repeat audit; no compiler, engine or merge launch."""
import argparse,math,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
dist=c.UTIL.dist
def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-full-cache-peer-four-repeat-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for key in ['preparation','inputSha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','variants','priorEvidence','clocksAreSeparate']:assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['schedule']==prep['schedule']==c.schedule() and state['variants']==prep['variants']==c.variants()
    assert state['priorEvidence']==prep['priorEvidence'] and state['clocksAreSeparate'] is True
    assert state['initialAffinity']==c.H and state['collectionComplete'] and state['failure'] is None and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+1200*10**9
    assert start<state['collectionEndedMonotonicNs']<deadline
    if during:assert not state['complete'] and not state['accepted'] and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
    assert len(state['runs'])==324 and 'idle' not in state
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
        colors=c.readiness(directory,row['colors'],cfg['budget'])
        rows.append(dict(label,**{k:row[k] for k in c.METRICS},colors=colors,nativePid=native['native_pid'],
            nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s'],nativeReceipt=c.bind(directory/'native.json')))
    assert posts==3744 and not any(r['warmup'] for r in rows)
    assert len(native_pids)==len(runner_pids)==324
    housekeeping=c.UTIL.housekeeping(raw,324)
    terminal=state['finalAudit'];argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert terminal['argv']==argv and state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['deadlineMonotonicNs']<=deadline
    assert terminal['deadlineMonotonicNs']==min(deadline,terminal['startedMonotonicNs']+120*10**9)
    if not during:
        assert terminal['complete'] and terminal['failure'] is None and not any(k in terminal for k in ['cleanup','cleanupFailure'])
        wait,identity=terminal['wait'],terminal['identity']
        assert terminal['pid']==wait['pid']==identity['pid'] and wait['exit']==wait['waitStatus']==0
        assert wait['startTicks']==identity['startTicks'] and wait['parent']==identity['parent']==state['ownerIdentity']['pid'] and wait['pgid']==identity['pgid']==terminal['pid']
        assert not Path('/proc/'+str(terminal['pid'])).exists()
        assert terminal['endedMonotonicNs']<terminal['deadlineMonotonicNs'] and terminal['endedMonotonicNs']<=state['endedMonotonicNs']
        for stream in ['stdout','stderr']:assert c.sha(raw/('audit.'+stream))==terminal[stream+'Sha256']
        assert (raw/'audit.stderr').stat().st_size==0 and c.read(raw/'audit.json')['complete']
    comparisons=[('new3_vs_CCC3_drift','new3on','ccc3on'),('new4_vs_CCC3','new4on','ccc3on'),('new4_vs_new3','new4on','new3on')]
    additive=[k for k in c.METRICS if k!='rssKiB']
    def group(selected):
        totals={name:{k:sum(r[k] for r in selected if r['variant']==name) for k in additive} for name in c.NAMES}
        memory={name:dist([r['rssKiB'] for r in selected if r['variant']==name]) for name in c.NAMES}
        cpu={name:dist([r['wholeCpuSeconds'] for r in selected if r['variant']==name]) for name in c.NAMES}
        ratios={label:{k:totals[a][k]/totals[b][k] for k in additive} for label,a,b in comparisons}
        case_values=[];breadth={label:dict(faster=0,slower=0,ties=0) for label,_,_ in comparisons}
        for case in c.CASES:
            for label,a,b in comparisons:
                left={k:sum(r[k] for r in selected if r['case']==case and r['variant']==a) for k in additive}
                right={k:sum(r[k] for r in selected if r['case']==case and r['variant']==b) for k in additive}
                delta=left['searchWallNs']-right['searchWallNs']
                breadth[label]['faster' if delta<0 else 'slower' if delta>0 else 'ties']+=1
                case_values.append(dict(case=case,comparison=label,ratios={k:left[k]/right[k] for k in additive},searchWallDeltaNs=delta))
        outliers={label:dict(largestLosses=sorted([r for r in case_values if r['comparison']==label],key=lambda r:r['searchWallDeltaNs'],reverse=True)[:5],
            largestGains=sorted([r for r in case_values if r['comparison']==label],key=lambda r:r['searchWallDeltaNs'])[:5],
            worstRelative=sorted([r for r in case_values if r['comparison']==label],key=lambda r:r['ratios']['searchWallNs'],reverse=True)[:5]) for label,_,_ in comparisons}
        return dict(totals=totals,ratios=ratios,cpuSeconds=cpu,rssKiB=memory,breadth=breadth,caseRatios=case_values,outliers=outliers)

    perpass={str(p):group([r for r in rows if r['repeat']==p]) for p in [1,2]}
    pooled=group(rows)
    case_ratios=[];consistency={label:dict(bothFaster=0,bothSlower=0,mixed=0,hasTie=0) for label,_,_ in comparisons}
    for case in c.CASES:
        for label,a,b in comparisons:
            pair=[]
            for p in [1,2]:
                ra=next(r for r in rows if r['case']==case and r['variant']==a and r['repeat']==p)
                rb=next(r for r in rows if r['case']==case and r['variant']==b and r['repeat']==p)
                pair.append({k:ra[k]/rb[k] for k in additive})
            values=[r['searchWallNs'] for r in pair]
            kind='bothFaster' if all(x<1 for x in values) else 'bothSlower' if all(x>1 for x in values) else 'hasTie' if any(x==1 for x in values) else 'mixed'
            consistency[label][kind]+=1
            case_ratios.append(dict(case=case,comparison=label,passes=pair,classification=kind))
    assert all(sum(v.values())==54 for v in consistency.values())
    return dict(schema='rook2-full-cache-peer-four-repeat-audit-v1',complete=True,terminalPipelineVerified=not during,
        measurementStartedMonotonicNs=start,measurementDeadlineMonotonicNs=deadline,measurementSeconds=1200,clocksAreSeparate=True,
        priorEvidence=prep['priorEvidence'],reusedFocusedControls=38,newTests=0,newBuilds=0,newTraining=0,newMerges=0,
        searchLives=324,idleLives=0,warmups=0,passes=2,observationsPerCell=2,extraRetryLives=0,orderedPosts=3744,
        actualRolesVerified=True,mode4ColdActivationJoinAndCacheRecoveryVerified=True,housekeeping=housekeeping,
        rows=rows,perPass=perpass,pooled=pooled,caseRatios=case_ratios,caseConsistency=consistency,
        nativeTotals=dict(cpuSeconds=sum(r['wholeCpuSeconds'] for r in rows),wholeWallNs=sum(r['wholeWallNs'] for r in rows),
            searchWallNs=sum(r['searchWallNs'] for r in rows),maxPerLifeRssKiB=max(r['rssKiB'] for r in rows),rssPeaksAreNotAdditive=True),
        workScope=prep['workScope'],limits='Two mirrored descriptive full54 passes. Per-pass and pooled sum ratios; no significance or universal speedup claim. CCC comparison includes complete source/refactor/profile/layout drift; new3/new4 share image/profile. No serial rerun, training, build, merge, idle, warmup, retune, independent cold N/R ledger, qualification or adoption.')

def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['measurementDeadlineMonotonicNs']
    c.write(args.output,result)
if __name__=='__main__':main()
