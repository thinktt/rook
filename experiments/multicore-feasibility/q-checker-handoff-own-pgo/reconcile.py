#!/usr/bin/env python3
"""Independent saved864-life/profile audit; never rerun a merge or native life."""
import argparse
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
from common import (ROOT, HELPERS, LIMITS, METRICS, NAMES, SPEC, audit, audit_placement, baseline, cases,
    code_paths, drift, housekeeping_audit, image_layout, preparation, prepared_run, read,
    readiness, readiness_summary, enabled_readiness, schedule, sha, stage_specs, variants, write)
from recipe import audit_saved_training

PAIRS=[(f'on{b}',f'off{b}') for b in [1,2,3]]
PAIRS += [('off1','previous1'),('on2','previous2'),('on3','previous3')]
PAIRS += [(a,b) for a,b in [('on2','on1'),('on3','on1'),('off2','off1'),('off3','off1'),
    ('previous2','previous1'),('previous3','previous1'),('previous1','serial1'),('off1','serial1'),('on1','serial1'),('on3','serial1')]]


def audit_stages(root,state,prepared_path,during):
    specs=stage_specs(root,prepared_path,state['pipelineStartMonotonicNs'],state['pipelineDeadlineMonotonicNs'])
    if during:
        specs=specs[:-1]
    assert [row['stage'] for row in state['stages']]==[spec[0] for spec in specs]
    previous=state['pipelineStartMonotonicNs']
    assert state['runner']['pid']>0 and int(state['runner']['startTicks'])>0
    for row,(name,command,cap) in zip(state['stages'],specs):
        directory=root/('stage-'+name)
        raw=read(directory/'attempt.json')
        assert all(row[key]==value for key,value in raw.items())
        assert row['argv']==command and row['cwd']==str(ROOT) and row['exit']==0 and row['joined']
        assert row['identity']['pid']==row['pid'] and row['identity']['pgid']==row['pid']
        assert previous<=row['capStartMonotonicNs']<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==min(state['pipelineDeadlineMonotonicNs'],row['capStartMonotonicNs']+cap*10**9)
        assert not Path(f'/proc/{row["pid"]}').exists()
        for stream in ['stdout','stderr']:
            assert sha(directory/stream)==row[stream+'Sha256'] and (directory/stream).stat().st_size<=64*1024*1024
        previous=row['endedMonotonicNs']


def audit_run(base,during=False):
    began=time.monotonic_ns()
    base=Path(base).resolve()
    root=base.parent
    state=read(root/'pipeline.json')
    assert state['schema']=='rook2-q-checker-handoff-own-pgo-pipeline-v1' and state['failure'] is None
    assert (not state['complete'] and state['active']=='comparison-audit') if during else (state['complete'] and state['active'] is None)
    deadline=state['pipelineDeadlineMonotonicNs']
    assert deadline==state['pipelineStartMonotonicNs']+3600*10**9 and began<deadline
    audit_deadline=min(deadline,began+120*10**9)
    prepared_path=Path(state['preparation'])
    prepared=preparation(prepared_path)
    assert state['sourcePreparation']==prepared and state['preparationSha256']==sha(prepared_path)
    assert state['protectedArtifacts']==baseline()
    audit_stages(root,state,prepared_path,during)
    record,receipt,effective=prepared_run(root/'prepared-run.json',prepared_path,prepared)
    saved_training=audit_saved_training(root/'training',deadline)
    plan,result=read(base/'plan.json'),read(base/'result.json')
    assert plan['schema']=='rook2-q-checker-handoff-own-pgo-full54-v1' and plan['study']=='descriptive-original54'
    assert result['complete'] and result['failure'] is None and not result.get('idle')
    expected=schedule()
    assert plan['schedule']==expected and plan['cases']==cases() and len(result['runs'])==540
    slots={name:[0]*10 for name in NAMES}
    for index,step in enumerate(expected):
        slots[step['variant']][index%10]+=1
    assert all(sorted(counts)==[5]*6+[6]*4 for counts in slots.values()) and plan['rotationSlotCounts']==slots
    assert plan['rotationSemantics']=='54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced'
    assert plan['sourcePreparation']==str(prepared_path) and plan['preparationSha256']==sha(prepared_path)
    assert plan['preparedRun']==str(root/'prepared-run.json') and plan['candidateBuild']==str(root/'use-build')
    assert plan['source']==prepared['candidateSource'] and len(plan['source'])==71
    assert plan['evidenceReuse']==prepared['evidenceReuse'] and plan['readinessSemantics']==prepared['readinessSemantics']
    assert plan['profileSha256']==record['profileSha256'] and plan['effectiveRustcOptions']==effective
    assert plan['drift']==drift(prepared,root/'training/merged.profdata')
    assert plan['coordinatorCpu']==14 and plan['helperCpus']==[6,4] and plan['idleOwnedSiblings']==[5,7,15]
    assert plan['helperAffinity']==sorted(HELPERS) and plan['nativePreExecAffinities']=={'1':[6,14],'2':[6,14],'3':[4,6,14]}
    assert plan['limits']==LIMITS and plan['protectedArtifacts']==baseline()
    hashes=plan['inputSha256']
    assert all(str(path) in hashes for path in code_paths())
    for path,digest in hashes.items():
        assert sha(path)==digest,path
    modes=variants(Path(record['candidate']['path']))
    assert list(modes)==NAMES and plan['variants']==modes
    assert plan['images']=={name:image_layout(Path(mode['path'])) for name,mode in modes.items()}
    start,end=result['streamStartMonotonicNs'],result['streamEndMonotonicNs']
    assert plan['streamStartMonotonicNs']==start and record['preparedMonotonicNs']<=start<end<deadline
    assert plan['pipelineStartMonotonicNs']==record['pipelineStartMonotonicNs']==state['pipelineStartMonotonicNs']
    assert plan['pipelineDeadlineMonotonicNs']==record['pipelineDeadlineMonotonicNs']==deadline
    assert plan['comparisonDeadlineMonotonicNs']==min(deadline,start+1800*10**9) and end<plan['comparisonDeadlineMonotonicNs']
    stage=next(row for row in state['stages'] if row['stage']=='comparison')
    assert stage['startedMonotonicNs']<=start<end<=stage['endedMonotonicNs']
    previous,pids,posts,bindings=start,set(),0,[]
    posts_by_variant={name:0 for name in NAMES}
    for index,(step,row) in enumerate(zip(expected,result['runs'])):
        assert time.monotonic_ns()<audit_deadline,'terminal raw audit deadline'
        mode=modes[step['variant']]
        directory=base/f'{index:03d}-{step["case"]}-{step["variant"]}-r1'
        native,count=audit.lifetime(directory,row,step,Path(mode['path']),mode['budget'],mode['options'],hashes)
        assert row['requestedThreads']==row['configuredThreads']==native['expected_threads']==len(native['native_post_exec']['task_affinities'])==mode['budget']
        assert row['nativeOptions']==mode['options'] and row['placement']==audit_placement(directory,native,hashes)
        assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert row['orderedPosts']==count and previous<=row['controllerStartMonotonicNs']<=native['start_monotonic_ns']
        assert native['reaped_monotonic_ns']<=row['controllerEndMonotonicNs']<=end and 0<native['wall_ns']<=180*10**9
        readiness(directory,row['colors'],mode['budget'],mode['report'])
        assert bool(native['colors_report_path'])==mode['report']
        bindings.append(dict(kind='replay',**step,engine=native['engine'],engineSha256=native['engine_sha256_before'],
            argv=native['argv'],threadBudget=native['expected_threads'],nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'],nativeReceiptSha256=sha(directory/'native.json')))
        assert native['native_pid'] not in pids
        pids.add(native['native_pid'])
        posts+=count
        posts_by_variant[step['variant']]+=count
        previous=row['controllerEndMonotonicNs']
    training_pids={row['nativePid'] for row in read(root/'training/training.json')['runs']}
    assert len(training_pids)==324 and not training_pids & pids
    assert len(bindings)==len(pids)==result['terminalNativeReceipts']==540 and result['rowBindings']==bindings
    assert len(set(posts_by_variant.values()))==1
    by={(row['case'],row['variant']):row for row in result['runs']}
    assert len(by)==540
    table=[dict(case=case,**{name:{key:by[case,name][key] for key in METRICS} for name in NAMES}) for case in cases()]
    totals={name:{key:sum(by[case,name][key] for case in cases()) for key in METRICS[:-1]} for name in NAMES}
    assert result['table']==table and result['totals']==totals
    ratios={a+'Vs'+b:{key:totals[a][key]/totals[b][key] for key in METRICS[:3]} for a,b in PAIRS}
    case_ratios=[dict(case=case,**{a+'Vs'+b:{key:by[case,a][key]/by[case,b][key] for key in METRICS[:3]}
        for a,b in PAIRS}) for case in cases()]
    gains={}
    for a,b in PAIRS:
        rows=[dict(case=case,searchWallRatio=by[case,a]['searchWallNs']/by[case,b]['searchWallNs'],
            searchWallDeltaNs=by[case,a]['searchWallNs']-by[case,b]['searchWallNs'],
            wholeCpuDeltaSeconds=by[case,a]['wholeCpuSeconds']-by[case,b]['wholeCpuSeconds']) for case in cases()]
        gains[a+'Vs'+b]=dict(faster=sum(row['searchWallDeltaNs']<0 for row in rows),slower=sum(row['searchWallDeltaNs']>0 for row in rows),
            tied=sum(row['searchWallDeltaNs']==0 for row in rows),byWallRatio=sorted(rows,key=lambda row:row['searchWallRatio']),
            byWallDelta=sorted(rows,key=lambda row:row['searchWallDeltaNs']))
    memory={name:dict(sumLifetimePeakRssKiB=sum(by[case,name]['rssKiB'] for case in cases()),
        minRssKiB=min(by[case,name]['rssKiB'] for case in cases()),maxRssKiB=max(by[case,name]['rssKiB'] for case in cases()),
        meanRssKiB=sum(by[case,name]['rssKiB'] for case in cases())/54) for name in NAMES}
    oracle={row['id']:row for row in read(SPEC/'replay-oracle.json')['cases']}
    assert posts==sum(len(oracle[step['case']]['posts']) for step in expected)
    wanted={'cpu4','cpu5','cpu6','cpu7','cpu14','cpu15'}
    def ticks(path):
        return {items[0]:[int(n) for n in items[1:]] for line in path.read_text().splitlines()
                if (items:=line.split()) and items[0] in wanted}
    before,after=ticks(base/'proc-stat-before'),ticks(base/'proc-stat-after')
    assert set(before)==set(after)==wanted
    deltas={cpu:[b-a for a,b in zip(before[cpu],after[cpu])] for cpu in sorted(wanted)}
    assert all(len(before[cpu])==len(after[cpu]) and all(n>=0 for n in deltas[cpu]) for cpu in wanted)
    house=housekeeping_audit(base/'housekeeping.json',540)
    if not during:
        housekeeping_audit(root/'housekeeping-pipeline.json',6)
        assert state['endedMonotonicNs']<deadline
    assert time.monotonic_ns()<audit_deadline
    return dict(schema='rook2-q-checker-handoff-own-pgo-audit-v1',complete=True,raw=str(root),duringPipeline=during,
        trainingLives=324,replayLives=540,totalNewNativeLives=864,originalCases=54,observationsPerCell=1,warmups=0,idleProcesses=0,
        reusedFocusedPassed=60,newFocusedExecutions=0,canonicalMergeCount=1,independentAuditMergeCount=1,
        nativeProcesses=864,terminalNativeReceipts=864,comparisonNativeReceipts=540,rowBindingsVerified=540,rowBindings=bindings,
        orderedPosts=posts,orderedPostsByVariant=posts_by_variant,rotationSlotCounts=slots,variants=modes,images=plan['images'],
        table=table,totals=totals,ratios=ratios,caseRatios=case_ratios,gainsLosses=gains,memory=memory,
        work=[dict(case=case,orderedPosts=len(oracle[case]['posts']),finalPost=oracle[case]['posts'][-1],selectedMove=oracle[case]['move']) for case in cases()],
        readiness=enabled_readiness([by[case,name] for case in cases() for name in NAMES],modes),
        readinessReporting=dict(enabledBudget3Summaries=162,disabledBudget1Or2Validated=324,serialAbsentValidated=54,absentFieldsImputed=False),
        primaryPairs=[['off1','previous1'],['on2','previous2'],['on3','previous3']],
        guestCpuTickDeltas=deltas,housekeeping=house,trainingAudit=record['trainingAudit'],savedTrainingReaudit=saved_training,
        trainingIsTimingEvidence=False,evidenceReuse=prepared['evidenceReuse'],source=prepared['candidateSource'],
        profileSha256=record['profileSha256'],drift=plan['drift'],protectedArtifacts=baseline(),
        pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'],pipelineDeadlineMonotonicNs=deadline,
        terminalAuditMonotonicNs=time.monotonic_ns(),stageExits={row['stage']:row['exit'] for row in state['stages']},
        rawSha256={str(p):sha(p) for p in [base/'plan.json',base/'result.json',base/'housekeeping.json',base/'proc-stat-before',
            base/'proc-stat-after',root/'prepared-run.json',root/'training/training.json',root/'training/reconciled.json']},
        uncertainty='Single observation/cell; complete descriptive sums/deltas/outliers, not medians, confidence, '
            'qualification, significance, thresholds or adoption. Source/profile/layout and host drift remain; peak RSS is not allocation size. '
            'Saved generic lowering proof is not a PGO-image lowering or cache-hit census.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--during-pipeline',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    base=args.raw.resolve()
    output=args.output or base/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
    assert not output.exists()
    try:
        value=audit_run(base,args.during_pipeline)
        write(output,value)
    except BaseException as error:
        write(base/'audit-failure.json',dict(complete=False,failure=repr(error)))
        raise
    print('independent864-life/profile audit complete;one saved remerge,none repeated',flush=True)


if __name__=='__main__':
    main()
