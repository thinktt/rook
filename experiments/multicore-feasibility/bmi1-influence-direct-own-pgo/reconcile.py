#!/usr/bin/env python3
"""Independent saved982-life/profile audit; never rerun a merge or native life."""
import argparse
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
from common import (ROOT, HELPERS, LIMITS, METRICS, NAMES, SPEC, audit, audit_placement, baseline, cases,
    code_paths, drift, housekeeping_audit, image_layout, preparation, prepared_run, read,
    readiness, readiness_summary, enabled_readiness, schedule, sha, stage_specs, variants, write, stage_deadline, native_receipt, LIFE, measure, enforce_search_guard, enforce_aggregate_guards, aggregate_guards)
from recipe import audit_saved_training

PAIRS=[('generic1','serial1'),('bmi1','generic1'),('bmi3','generic3'),('bmi4','generic4'),('bmi3','ccc3on'),('bmi4','ccc3on'),('bmi4','current4on'),('generic4','current4on'),('current4on','ccc3on'),('bmi4','bmi3')]
PAIRS += [(name,'bmi1') for name in ['bmi2','bmi3','bmi4']]
PAIRS += [(name,'serial1') for name in ['ccc3on','current4on','generic1','bmi1','bmi2','generic3','bmi3','generic4','bmi4']]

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
        assert row['deadlineMonotonicNs']==stage_deadline(name,row['capStartMonotonicNs'],state['pipelineDeadlineMonotonicNs'],cap)
        assert not Path(f'/proc/{row["pid"]}').exists()
        for stream in ['stdout','stderr']:
            assert sha(directory/stream)==row[stream+'Sha256'] and (directory/stream).stat().st_size<=64*1024*1024
        previous=row['endedMonotonicNs']


def audit_run(base,during=False):
    began=time.monotonic_ns()
    base=Path(base).resolve()
    root=base.parent
    state=read(root/'pipeline.json')
    assert state['schema']=='rook2-bmi1-influence-direct-own-pgo-pipeline-v1' and state['failure'] is None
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
    assert plan['schema']=='rook2-bmi1-influence-direct-own-pgo-full54-v1' and plan['study']=='descriptive-original54'
    assert result['complete'] and result['failure'] is None and len(result['idle'])==10
    expected=schedule()
    assert plan['schedule']==expected and plan['cases']==cases() and len(result['runs'])==540
    slots={name:[0]*10 for name in NAMES}
    for index,step in enumerate(expected):
        slots[step['variant']][index%10]+=1
    assert all(sorted(counts)==[5]*6+[6]*4 for counts in slots.values()) and plan['rotationSlotCounts']==slots
    assert plan['rotationSemantics']=='54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced'
    assert plan['sourcePreparation']==str(prepared_path) and plan['preparationSha256']==sha(prepared_path)
    assert plan['preparedRun']==str(root/'prepared-run.json') and plan['candidateBuild']==str(root/'use-build')
    assert plan['source']==prepared['candidateSource'] and len(plan['source'])==77
    assert plan['evidenceReuse']==prepared['evidenceReuse'] and plan['readinessSemantics']==prepared['readinessSemantics']
    assert plan['profileSha256']==record['profileSha256'] and plan['effectiveRustcOptions']==effective
    assert plan['drift']==drift(prepared,root/'training/merged.profdata')
    assert plan['coordinatorCpu']==14 and plan['helperCpus']==[6,4,2] and plan['idleOwnedSiblings']==[3,5,7,15]
    assert plan['helperAffinity']==sorted(HELPERS) and plan['nativePreExecAffinities']=={'1':[14],'2':[6,14],'3':[4,6,14],'4':[2,4,6,14]}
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
    assert plan['comparisonDeadlineMonotonicNs']==min(deadline-120*10**9,start+1800*10**9) and end<plan['comparisonDeadlineMonotonicNs']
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
        enforce_search_guard(row)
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
    assert len(training_pids)==432 and not training_pids & pids
    assert len(bindings)==len(pids)==540 and result['terminalNativeReceipts']==550 and result['rowBindings']==bindings
    assert len(set(posts_by_variant.values()))==1
    assert result['environmentGuardSummary']==enforce_aggregate_guards(result['runs'])
    idle_pids=set()
    for name,row in zip(NAMES,result['idle']):
        directory=base/('idle-'+name);mode=modes[name]
        assert read(directory/'probe.json')==row and row['variant']==name
        native=native_receipt(directory/'native.json',Path(mode['path']),mode['budget'],mode['options'],hashes)
        assert row['nativePid']==native['native_pid'] and row['supervisorPid']==native['supervisor_pid']
        assert native['native_pid'] not in pids|training_pids|idle_pids;idle_pids.add(native['native_pid'])
        measure.UTIL.owned(directory,row,previous,plan['comparisonDeadlineMonotonicNs']+120*10**9,state['stages'][-1]['pid'] if during else next(r['pid'] for r in state['stages'] if r['stage']=='comparison'),True)
        previous=row['controllerEndMonotonicNs']
        assert (directory/'stdin.raw').read_bytes()==b'cm_parm\nquit\n' and (directory/'stdout.raw').read_bytes()==b'cm_parm\n'
        assert row['idleCpuTicks']==row['shutdownStartCpuTicks']-row['startupCpuTicks']>=0 and row['idleCpuSeconds']==row['idleCpuTicks']/row['tickHz']
        assert row['idleNs']==row['idleEndMonotonicNs']-row['idleStartMonotonicNs']>=250000000
        assert row['wholeCpuSeconds']==native['total_cpu_s'] and row['wholeWallNs']==native['wall_ns'] and row['rssKiB']==native['maxrss_linux_kib']
        assert row['placement']==audit_placement(directory,native,hashes)
        for p,d in row['sha256'].items():assert sha(directory/p)==d
        assert row['environmentGuard']==dict(applicable=False,reason='deliberate-idle',accepted=None)
        readiness(directory,row['colors'],mode['budget'],mode['report'],True)
    assert len(idle_pids)==10 and len(pids|training_pids|idle_pids)==982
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
    wanted={'cpu2','cpu3','cpu4','cpu5','cpu6','cpu7','cpu14','cpu15'}
    def ticks(path):
        return {items[0]:[int(n) for n in items[1:]] for line in path.read_text().splitlines()
                if (items:=line.split()) and items[0] in wanted}
    before,after=ticks(base/'proc-stat-before'),ticks(base/'proc-stat-after')
    assert set(before)==set(after)==wanted
    deltas={cpu:[b-a for a,b in zip(before[cpu],after[cpu])] for cpu in sorted(wanted)}
    assert all(len(before[cpu])==len(after[cpu]) and all(n>=0 for n in deltas[cpu]) for cpu in wanted)
    house=housekeeping_audit(base/'housekeeping.json',550)
    if not during:
        housekeeping_audit(root/'housekeeping-pipeline.json',6)
        assert state['endedMonotonicNs']<deadline
    assert time.monotonic_ns()<audit_deadline
    return dict(schema='rook2-bmi1-influence-direct-own-pgo-audit-v1',complete=True,raw=str(root),duringPipeline=during,
        trainingLives=432,replayLives=540,totalNewNativeLives=982,originalCases=54,observationsPerCell=1,warmups=0,idleProcesses=10,
        reusedFocusedPassed=21,newFocusedExecutions=0,canonicalMergeCount=1,independentAuditMergeCount=1,
        nativeProcesses=982,terminalNativeReceipts=982,comparisonNativeReceipts=550,rowBindingsVerified=540,rowBindings=bindings,
        orderedPosts=posts,orderedPostsByVariant=posts_by_variant,rotationSlotCounts=slots,variants=modes,images=plan['images'],
        idle=result['idle'],table=table,totals=totals,ratios=ratios,caseRatios=case_ratios,gainsLosses=gains,memory=memory,
        work=[dict(case=case,orderedPosts=len(oracle[case]['posts']),finalPost=oracle[case]['posts'][-1],selectedMove=oracle[case]['move']) for case in cases()],
        readiness=enabled_readiness([by[case,name] for case in cases() for name in NAMES],modes),
        readinessReporting=dict(coldReportsEmitted=0,allBudgetReportsAbsent=True,existingNativeReadinessSamplingUnchanged=True,absentFieldsImputed=False),
        environmentGuardSummary=dict(training=aggregate_guards(read(root/'training/training.json')['runs']),comparison=result['environmentGuardSummary'],fixedExcludedCases=['profile-03','profile-12'],perLifeActiveChecks=260,weightedAggregateChecks=5,idleInapplicable=10,shortActiveInapplicable=10),
        primaryPairs=[list(pair) for pair in PAIRS[:10]],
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
    print('independent982-life/profile audit complete;one saved remerge,none repeated',flush=True)


if __name__=='__main__':
    main()
