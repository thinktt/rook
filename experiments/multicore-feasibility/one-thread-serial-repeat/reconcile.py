#!/usr/bin/env python3
"""Independent saved216-life matched repeat audit; no subprocess/native work."""
import argparse
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode=True


def forbidden(*args,**kwargs):
    raise AssertionError('saved-data auditor cannot start subprocesses')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)
from common import (HERE, ROOT, NAMES, HELPERS, SPEC, METRICS, audit, audit_placement,
    cases, code_paths, housekeeping_audit, preparation, read, readiness,
    schedule, sha, variants, write)
PAIRS=[('new1','serial1')]


def audit_run(root,during=False):
    root=Path(root).resolve()
    began=time.monotonic_ns()
    state,plan,result=read(root/'pipeline.json'),read(root/'plan.json'),read(root/'result.json')
    assert state['schema']=='rook2-one-thread-serial-repeat-pipeline-v1' and state['failure'] is None
    assert (state['active']=='audit' and state['complete'] is False) if during else (state['active'] is None and state['complete'] is True)
    start,deadline=state['pipelineStartMonotonicNs'],state['pipelineDeadlineMonotonicNs']
    assert deadline==start+1800*10**9 and began<deadline
    cap=min(deadline,began+120*10**9)
    prepared_path=Path(state['preparation'])
    prepared=preparation(prepared_path)
    assert state['preparationSha256']==plan['preparationSha256']==sha(prepared_path)
    assert plan['sourcePreparation']==str(prepared_path) and plan['priorEvidence']==prepared['priorEvidence']
    assert plan['schema']=='rook2-one-thread-serial-repeat-plan-v1' and plan['variants']==variants()
    assert plan['images']==prepared['images'] and plan['schedule']==schedule()
    assert plan['pipelineStartMonotonicNs']==start and plan['pipelineDeadlineMonotonicNs']==deadline
    assert plan['ownerCpu']==14 and plan['helperCpus']==[] and plan['housekeepingCpus']==sorted(HELPERS)
    assert plan['nativePreExecAffinities']=={'1':[6,14]} and plan['idleOwnedSiblings']==[5,7,15]
    assert plan['perLifeSeconds']==180 and result['complete'] and result['failure'] is None
    assert len(result['runs'])==len(result['rowBindings'])==216
    assert start<=result['streamStartMonotonicNs']<result['streamEndMonotonicNs']==state['collectionEndedMonotonicNs']<deadline
    hashes=plan['inputSha256']
    assert all(str(path) in hashes for path in code_paths())
    for path,digest in hashes.items():
        assert sha(path)==digest,path
    modes,steps=variants(),schedule()
    assert steps[108:]==[dict(step,repeat=2) for step in reversed(steps[:108])]
    slots={str(repeat):{name:[0]*2 for name in NAMES} for repeat in [1,2]}
    previous,pids,bindings,posts=result['streamStartMonotonicNs'],set(),[],0
    readiness_counts=dict(serialAbsent=0,candidateDisabled1=0)
    for index,(step,row) in enumerate(zip(steps,result['runs'])):
        assert time.monotonic_ns()<cap,'original audit/pipeline deadline'
        slots[str(step['repeat'])][step['variant']][index%2]+=1
        mode=modes[step['variant']]
        directory=root/f'{index:03d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
        native,count=audit.lifetime(directory,row,step,Path(mode['path']),mode['budget'],mode['options'],hashes)
        assert mode['budget']==row['requestedThreads']==row['configuredThreads']==native['expected_threads']==1
        assert row['nativeOptions']==mode['options'] and row['placement']==audit_placement(directory,native,hashes)
        assert row['orderedPosts']==count and previous<=row['controllerStartMonotonicNs']<=native['start_monotonic_ns']
        assert native['reaped_monotonic_ns']<=row['controllerEndMonotonicNs']<=result['streamEndMonotonicNs']
        assert native['wall_ns']<=180*10**9 and row['replayRunnerExit']==0
        assert not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        report=readiness(directory,row['colors'],mode['budget'],mode['report'])
        if not mode['report']:
            assert step['variant']=='serial1' and report is None
            readiness_counts['serialAbsent']+=1
        else:
            assert step['variant']=='new1' and report==dict(schema='rook2-colors-readiness-v1',enabled=False)
            readiness_counts['candidateDisabled1']+=1
        bindings.append(dict(**step,engine=native['engine'],engineSha256=native['engine_sha256_before'],
            argv=native['argv'],threadBudget=native['expected_threads'],nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'],nativeReceiptSha256=sha(directory/'native.json')))
        assert native['native_pid'] not in pids
        pids.add(native['native_pid'])
        posts+=count
        previous=row['controllerEndMonotonicNs']
    assert bindings==result['rowBindings'] and len(pids)==216
    assert readiness_counts==dict(serialAbsent=108,candidateDisabled1=108)
    assert all(counts==[27,27] for round_slots in slots.values() for counts in round_slots.values())
    by={(row['repeat'],row['case'],row['variant']):row for row in result['runs']}
    assert len(by)==216 and set(by)=={(repeat,case,name) for repeat in [1,2] for case in cases() for name in NAMES}
    table=[dict(round=repeat,case=case,**{name:{key:by[repeat,case,name][key] for key in METRICS} for name in NAMES})
        for repeat in [1,2] for case in cases()]
    round_totals={str(repeat):{name:{key:sum(by[repeat,case,name][key] for case in cases()) for key in METRICS[:-1]}
        for name in NAMES} for repeat in [1,2]}
    combined={name:{key:sum(round_totals[str(repeat)][name][key] for repeat in [1,2]) for key in METRICS[:-1]} for name in NAMES}
    round_comparisons={}
    for repeat in [1,2]:
        totals=round_totals[str(repeat)]
        comparisons={}
        for a,b in PAIRS:
            rows=[dict(case=case,searchWallRatio=by[repeat,case,a]['searchWallNs']/by[repeat,case,b]['searchWallNs'],
                searchWallDeltaNs=by[repeat,case,a]['searchWallNs']-by[repeat,case,b]['searchWallNs'],
                wholeCpuDeltaSeconds=by[repeat,case,a]['wholeCpuSeconds']-by[repeat,case,b]['wholeCpuSeconds']) for case in cases()]
            comparisons[a+'Vs'+b]=dict(ratios={key:totals[a][key]/totals[b][key] for key in METRICS[:3]},
                faster=sum(row['searchWallDeltaNs']<0 for row in rows),slower=sum(row['searchWallDeltaNs']>0 for row in rows),
                tied=sum(row['searchWallDeltaNs']==0 for row in rows),byWallRatio=sorted(rows,key=lambda row:row['searchWallRatio']),
                byWallDelta=sorted(rows,key=lambda row:row['searchWallDeltaNs']))
        round_comparisons[str(repeat)]=comparisons
    paired=[]
    for case in cases():
        item=dict(case=case,round2VsRound1={name:{key:by[2,case,name][key]/by[1,case,name][key] for key in METRICS[:3]} for name in NAMES},effects={})
        for a,b in PAIRS:
            deltas=[by[repeat,case,a]['searchWallNs']-by[repeat,case,b]['searchWallNs'] for repeat in [1,2]]
            item['effects'][a+'Vs'+b]=dict(roundSearchDeltaNs=deltas,
                roundSearchRatios=[by[repeat,case,a]['searchWallNs']/by[repeat,case,b]['searchWallNs'] for repeat in [1,2]],
                pooledSearchRatio=sum(by[repeat,case,a]['searchWallNs'] for repeat in [1,2])/sum(by[repeat,case,b]['searchWallNs'] for repeat in [1,2]),
                sameDirection=(deltas[0]>0 and deltas[1]>0) or (deltas[0]<0 and deltas[1]<0))
        paired.append(item)
    memory={str(repeat):{name:dict(sumLifetimePeakRssKiB=sum(by[repeat,case,name]['rssKiB'] for case in cases()),minPeakRssKiB=min(by[repeat,case,name]['rssKiB'] for case in cases()),
        maxPeakRssKiB=max(by[repeat,case,name]['rssKiB'] for case in cases()),
        meanPeakRssKiB=sum(by[repeat,case,name]['rssKiB'] for case in cases())/54) for name in NAMES} for repeat in [1,2]}
    combined_memory={name:dict(
        sumLifetimePeakRssKiB=sum(by[repeat,case,name]['rssKiB'] for repeat in [1,2] for case in cases()),
        minPeakRssKiB=min(by[repeat,case,name]['rssKiB'] for repeat in [1,2] for case in cases()),
        maxPeakRssKiB=max(by[repeat,case,name]['rssKiB'] for repeat in [1,2] for case in cases()),
        meanPeakRssKiB=sum(by[repeat,case,name]['rssKiB'] for repeat in [1,2] for case in cases())/108) for name in NAMES}
    variation=dict(round2VsRound1={name:{key:round_totals['2'][name][key]/round_totals['1'][name][key]
        for key in METRICS[:3]} for name in NAMES},
        pooledSearchOverheadPercent=100*(combined['new1']['searchWallNs']/combined['serial1']['searchWallNs']-1),
        roundSearchOverheadPercent=[100*(round_totals[str(repeat)]['new1']['searchWallNs']/round_totals[str(repeat)]['serial1']['searchWallNs']-1) for repeat in [1,2]],
        priorSinglePassSearchOverheadPercent=0.7357974306648307,
        pairedSameDirection=sum(row['effects']['new1Vsserial1']['sameDirection'] for row in paired))
    oracle={row['id']:row for row in read(SPEC/'replay-oracle.json')['cases']}
    assert posts==sum(len(oracle[step['case']]['posts']) for step in steps)
    house=housekeeping_audit(root/'housekeeping.json',216)
    if not during:
        row=state['auditStage']
        assert row['argv']==['/usr/bin/python3',str(HERE/'reconcile.py'),str(root),'--during-pipeline']
        assert row['cwd']==str(ROOT) and row['exit']==0 and row['joined']
        assert row['identity']['pid']==row['pid'] and row['identity']['pgid']==row['pid']
        assert row['deadlineMonotonicNs']==min(deadline,row['capStartMonotonicNs']+120*10**9)
        assert row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert not Path(f'/proc/{row["pid"]}').exists()
        for stream in ['stdout','stderr']:
            assert sha(root/'audit-stage'/stream)==row[stream+'Sha256']
        assert state['endedMonotonicNs']<deadline
    assert all(sha(path)==digest for path,digest in hashes.items()) and preparation(prepared_path)==prepared
    assert time.monotonic_ns()<cap
    return dict(schema='rook2-one-thread-serial-repeat-audit-v1',complete=True,raw=str(root),duringPipeline=during,
        nativeLives=216,originalCases=54,rounds=2,observationsPerCaseConfigPass=1,observationsPerCell=2,warmups=0,idleProbes=0,
        newBuilds=0,newTrainingLives=0,newProfiles=0,newMerges=0,nativeRetries=0,lifeReplacements=0,orderedPosts=posts,variants=modes,images=plan['images'],
        priorEvidence=prepared['priorEvidence'],rotationSlotCounts=slots,table=table,roundTotals=round_totals,combinedTotals=combined,
        roundComparisons=round_comparisons,combinedRatios={a+'Vs'+b:{key:combined[a][key]/combined[b][key] for key in METRICS[:3]} for a,b in PAIRS},
        pairedCases=paired,memory=memory,combinedMemory=combined_memory,variation=variation,
        readiness=dict(**readiness_counts,enabledSummaries=[],absentFieldsImputed=False),housekeeping=house,rowBindings=bindings,
        pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=deadline,auditStartedMonotonicNs=began,auditEndedMonotonicNs=time.monotonic_ns(),
        rawSha256={name:sha(root/name) for name in ['plan.json','result.json','housekeeping.json','proc-stat-before','proc-stat-after']},
        uncertainty='Two prospective mirrored observations/cell; descriptive per-round and paired-case comparisons. '
            'Host drift/order/cache effects remain; no independent fresh PGO lowering/cache-cause or significance/qualification/adoption claim.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--during-pipeline',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    root=args.raw.resolve()
    output=args.output or root/'reconciled.json'
    assert not output.exists()
    try:
        value=audit_run(root,args.during_pipeline)
        write(output,value)
    except BaseException as error:
        failure=(args.output.with_suffix(args.output.suffix+'.failure.json') if args.output else root/'audit-failure.json')
        assert not failure.exists()
        write(failure,dict(complete=False,failure=repr(error)))
        raise
    print('independent216-life mirrored repeat audit complete',flush=True)


if __name__=='__main__':
    main()
