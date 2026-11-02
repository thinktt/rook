#!/usr/bin/env python3
"""Saved-raw replay and same-frame histogram/accounting audit; no reruns."""
import argparse
import ast
import json
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode=True
from common import (HERE,ROOT,CRATE,CONTROL_BUILD,CONTROL_IMAGE,HELPERS,BUILD_ADAPTER,SPEC,
    OPTIONS,REPORT,MODE_ENV,REPORT_ENV,CASES,MODES,admit_build,audit,audit_placement,
    baseline,preparation,read,schedule,sha,normal_stack)

ledger_path=HERE.parent/'owner-early-order/reconcile.py'
ledger_node=next(n for n in ast.parse(ledger_path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='housekeeping_audit')
exec(compile(ast.Module(body=[ledger_node],type_ignores=[]),str(ledger_path),'exec'),globals())
SCALARS=['first_attempts','ordinary_bound','direct_q','frontier_skips','retries','selected','settled',
    'charge_stop','draw','tt','fast_demand','normal_demand','coherent','scalar','prepared',
    'selected_no_map','selected_demanded','selected_rejected','demanded_ok','demanded_error','q_ok','q_error',
    'policy_requests','policy_results','policy_discards']
STOP_ARRAYS=['charge_stops','demanded_stops','q_stops']
METRICS=['child','lead_pre','lead_owned','map','min_pre_map','min_owned_map']
LIMITATION=('Stride-scaled sampled min sums are optimistic observed-policy indicators with zero publication, '
    'reconstruction, pickup, queue/backlog, output-copy and retirement cost and equal local/remote map service. '
    'They are not c242 times, bounds, readiness rates, READY-only benefit, uncertainty estimates or speedup predictions. '
    'Fixed-stride aliasing, wall interruption, clock overhead, stack/layout/inlining and inventory readiness perturbation remain. '
    'No empty-bracket subtraction; no-map selections contribute zero benefit without invented L/M pairs.')


def integer(value,maximum=2**64-1):
    assert type(value) is int and 0<=value<=maximum,value
    return value


def distribution(value):
    assert set(value)=={'samples','sum_ns','min_ns','max_ns','histogram'}
    for key in ['samples','sum_ns','min_ns','max_ns']:integer(value[key])
    hist=value['histogram'];assert len(hist)==64
    assert sum(integer(n) for n in hist)==value['samples']
    n=value['samples']
    if not n:assert value['sum_ns']==value['min_ns']==value['max_ns']==0
    else:
        low,high=value['min_ns'],value['max_ns']
        assert low<=high and low*n<=value['sum_ns']<=high*n
        occupied=[i for i,x in enumerate(hist) if x]
        assert max(0,low.bit_length()-1)==occupied[0] and max(0,high.bit_length()-1)==occupied[-1]
        lower=sum(x*(0 if i==0 else 1<<i) for i,x in enumerate(hist))
        upper=sum(x*((1<<(i+1))-1) for i,x in enumerate(hist))
        assert lower<=value['sum_ns']<=upper
    return value


def joint(value,lead,map_distribution,minimum,paired):
    assert len(value)==64 and all(len(row)==64 for row in value)
    for row in value:
        for n in row:integer(n)
    assert sum(map(sum,value))==paired
    assert [sum(row) for row in value]==lead['histogram']
    assert [sum(row[i] for row in value) for i in range(64)]==map_distribution['histogram']
    min_hist=[0]*64
    for i,row in enumerate(value):
        for j,count in enumerate(row):min_hist[min(i,j)]+=count
    assert min_hist==minimum['histogram']


def outcome_audit(value,case):
    assert set(value)=={'N','R','completedIterationsMask','lastIterationDepth','stopPoint','stopDepth',
        'stopRootIndex','stopReason','stopElapsedCs','publications','selected'}
    for key in ['N','R','completedIterationsMask','lastIterationDepth','stopDepth','stopElapsedCs','publications']:integer(value[key])
    assert value['stopPoint'] in ['root','iteration','poll'] and isinstance(value['stopReason'],str) and value['stopReason']
    if value['stopRootIndex'] is not None:integer(value['stopRootIndex'])
    oracle=next(row for row in read(SPEC/'replay-oracle.json')['cases'] if row['id']==case)
    selected=value['selected'];assert set(selected)=={'depth','rootIndex','score','searchUnits','elapsedCs','move'}
    for key in ['depth','rootIndex','searchUnits','elapsedCs']:integer(selected[key])
    assert type(selected['score']) is int
    if selected['move'] is not None:integer(selected['move'],65535)
    assert value['publications']==len(oracle['posts'])
    assert selected['depth']==oracle['posts'][-1]['depth']//1000
    assert selected['searchUnits']==oracle['posts'][-1]['searchId']<=value['N']
    assert 1<=value['lastIterationDepth']<=62 and 1<=value['stopDepth']<=62
    return value


def report_audit(value,mode,case,search_ns,native_pid):
    assert set(value)=={'schema','mode','stride','initialized','closed','valid','owner_tid','errors','in_flight',
        'features','bracket','counts','samples','owned_policy','outcome'}
    assert value['schema']=='rook2-main-child-map-lead-v1' and value['mode']==mode and value['stride']==256
    assert value['initialized'] is value['closed'] is value['valid'] is True
    assert integer(value['errors'])==integer(value['in_flight'])==0 and value['owner_tid']==native_pid
    assert value['features']==dict(branch_transactions=False,child_preparation=False)
    assert distribution(value['bracket'])['samples']==256
    c=value['counts'];assert set(c)==set(SCALARS+STOP_ARRAYS)
    for key in SCALARS:integer(c[key])
    for key in STOP_ARRAYS:assert len(c[key])==6 and all(integer(n)>=0 for n in c[key])
    assert c['first_attempts']==c['settled']==c['ordinary_bound']+c['direct_q']
    assert c['ordinary_bound']==c['charge_stop']+c['draw']+c['tt']+c['fast_demand']+c['normal_demand']
    demanded=c['fast_demand']+c['normal_demand']
    assert demanded==c['coherent']+c['scalar']+c['prepared']==c['demanded_ok']+c['demanded_error']
    assert c['direct_q']==c['q_ok']+c['q_error']
    assert sum(c['charge_stops'])==c['charge_stop'] and sum(c['demanded_stops'])==c['demanded_error'] and sum(c['q_stops'])==c['q_error']
    assert c['policy_requests']==c['policy_results']+c['policy_discards']<=c['ordinary_bound']
    assert c['policy_results']<=c['coherent'] and c['policy_discards']<=c['charge_stop']+c['draw']+c['tt']
    assert c['selected']==c['selected_no_map']+c['selected_demanded']
    samples=value['samples'];assert set(samples)=={'paired',*METRICS,'joint_pre_map','joint_owned_map'}
    paired=integer(samples['paired'])
    assert c['selected_demanded']==paired+c['selected_rejected']
    for key in METRICS:
        assert distribution(samples[key])['samples']==paired
        assert samples[key]['max_ns']<=search_ns
    joint(samples['joint_pre_map'],samples['lead_pre'],samples['map'],samples['min_pre_map'],paired)
    joint(samples['joint_owned_map'],samples['lead_owned'],samples['map'],samples['min_owned_map'],paired)
    assert samples['lead_pre']['sum_ns']==samples['child']['sum_ns']+samples['lead_owned']['sum_ns']
    assert samples['min_owned_map']['sum_ns']<=samples['min_pre_map']['sum_ns']<=min(samples['lead_pre']['sum_ns'],samples['map']['sum_ns'])
    assert samples['min_owned_map']['sum_ns']<=min(samples['lead_owned']['sum_ns'],samples['map']['sum_ns'])
    if mode=='off':assert all(c[key]==0 for key in SCALARS) and all(not any(c[key]) for key in STOP_ARRAYS)
    if mode in ['off','counters']:assert c['selected']==paired==0
    else:assert c['selected']==c['ordinary_bound']//256
    policy=value['owned_policy'];assert set(policy)=={'request_position_bytes','result_map_bytes','retirements','descriptor_and_transport_cost_measured'}
    assert 0<integer(policy['request_position_bytes'])<=1024*1024 and 0<integer(policy['result_map_bytes'])<=1024*1024
    assert policy['retirements']==c['policy_requests'] and policy['descriptor_and_transport_cost_measured'] is False
    return dict(mode=mode,counts=c,bracket=value['bracket'],samples=samples,ownedPolicy=policy,
        outcome=outcome_audit(value['outcome'],case),
        optimisticObservedPolicyIndicators=dict(stride=256,preNs=256*samples['min_pre_map']['sum_ns'],
            ownedNs=256*samples['min_owned_map']['sum_ns'],selectedNoMap=c['selected_no_map'],noMapBenefitNs=0,
            selectedRejected=c['selected_rejected'],pairedDemandSamples=paired),
        reasonArrayOrder=['node_limit','work_poll','iio','host_stop','host_abort','host_io'],
        assurance='Pairing and domains: frozen source/proof plus eight focused controls. Saved raw histograms do not reconstruct individual t0/tc/td events.',
        scope=LIMITATION)


def audit_run(root,during=False):
    root=Path(root).resolve();state=read(root/'pipeline.json');prepared_path=Path(state['preparation']);prepared=preparation(prepared_path)
    assert state['schema']=='rook2-main-child-map-lead-pipeline-v1' and state['failure'] is None
    assert (state['active']=='audit' and not state['complete']) if during else (state['complete'] and state['active'] is None)
    assert state['sourcePreparation']==prepared and state['preparationSha256']==sha(prepared_path) and state['protectedArtifacts']==baseline()
    start,deadline=state['pipelineStartMonotonicNs'],state['pipelineDeadlineMonotonicNs'];assert deadline==start+900*10**9
    assert state['stackEnvironment']==normal_stack() and state['clockPolicy']=='fresh-independent-900s'
    assert state['priorFailureSha256']==prepared['priorFailureSha256']
    assert all(start>read(Path('/home/legolas/rook2-experiments')/name/'pipeline.json')['endedMonotonicNs']
        for name in ['main-child-map-lead-20261101-01','main-child-map-lead-20261101-02'])
    prior_housekeeping=[housekeeping_audit(Path('/home/legolas/rook2-experiments')/name/'housekeeping.json',1)
        for name in ['main-child-map-lead-20261101-01','main-child-map-lead-20261101-02']]
    commands=[['/usr/bin/cargo','test','--offline','--locked','--lib','--target','x86_64-unknown-linux-gnu','--jobs','4',
        '--target-dir',str(root/'test-target'),'--manifest-path',str(CRATE/'Cargo.toml'),'main_child_map_lead','--','--test-threads=1'],
        ['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(CRATE),'--mode','generic','--bin','rook2','--jobs','4','--output',str(root/'candidate-build')],
        ['/usr/bin/python3',str(HERE/'pipeline.py'),'--preparation',str(prepared_path),'--output',str(root),'--observe-only'],
        ['/usr/bin/python3',str(HERE/'reconcile.py'),str(root),'--during-pipeline']]
    names=['unit-tests','candidate-build','observe']+([] if during else ['audit'])
    assert [row['stage'] for row in state['stages']]==names
    previous=start
    for row,command,cap in zip(state['stages'],commands,[300,300,900,60]):
        assert row['argv']==command and row['cwd']==str(ROOT) and row['exit']==0
        expected_env=dict(state['stackEnvironment'],rustMinStack='16777216' if row['stage']=='unit-tests' else None)
        assert read(root/(row['stage']+'.environment.json'))==expected_env
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']==min(deadline,row['startedMonotonicNs']+cap*10**9)
        previous=row['endedMonotonicNs'];assert not Path(f'/proc/{row["pid"]}').exists()
        for suffix in ['stdout','stderr']:assert sha(root/(row['stage']+'.'+suffix))==row[suffix+'Sha256']
    tests=(root/'unit-tests.stdout').read_text();passed=re.findall(r'^test (\S+) \.\.\. ok$',tests,re.M)
    assert sorted(passed)==prepared['focused']['expectedTests'] and state['stages'][0]['passedTests']==passed
    assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',tests,re.M)==[('8','0','0')]
    candidate=root/'rook2-candidate'
    actual,_=admit_build(root/'candidate-build',candidate,CRATE,prepared['candidateSource'])
    old,_=admit_build(CONTROL_BUILD,CONTROL_IMAGE,Path(prepared['controlCrate']),prepared['controlSource'])
    base=root/'observations';plan,result=read(base/'plan.json'),read(base/'result.json')
    assert plan['schema']=='rook2-main-child-map-lead-observation-v1' and result['complete'] and result['failure'] is None
    assert plan['schedule']==schedule() and plan['options']==OPTIONS and len(result['runs'])==8
    assert plan['source']==prepared['candidateSource'] and plan['sourcePreparation']==str(prepared_path) and plan['preparationSha256']==sha(prepared_path)
    assert plan['actualBuilderOutput']==actual['binary_output'] and plan['actualPreservedBuilderOutput']==old['binary_output']
    assert plan['derivativeImage']==dict(path=str(candidate),sha256=sha(candidate)) and plan['preservedImage']==dict(path=str(CONTROL_IMAGE),sha256=sha(CONTROL_IMAGE))
    assert plan['pipelineStartMonotonicNs']==start and plan['pipelineDeadlineMonotonicNs']==deadline
    for path,digest in plan['inputSha256'].items():assert sha(path)==digest,path
    previous=state['stages'][2]['startedMonotonicNs'];rows=[];outcomes={};counter_counts={};pids=set()
    for index,(step,saved) in enumerate(zip(schedule(),result['runs'])):
        directory=base/f'{index:02d}-{step["case"]}-{step["variant"]}';row=read(directory/'result.json')
        assert saved==dict(step=step,directory=str(directory),resultSha256=sha(directory/'result.json'))
        image=CONTROL_IMAGE if step['variant']=='preserved' else candidate
        native,count=audit.lifetime(directory,row,step,image,3,OPTIONS,plan['inputSha256'])
        assert count==row['orderedPosts'] and row['placement']==audit_placement(directory,native,plan['inputSha256'])
        assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert previous<=row['controllerStartMonotonicNs']<=native['start_monotonic_ns']<native['reaped_monotonic_ns']<=row['controllerEndMonotonicNs']<=state['stages'][2]['endedMonotonicNs']
        assert native['wall_ns']<=180*10**9 and native['native_pid'] not in pids
        pids.add(native['native_pid']);previous=row['controllerEndMonotonicNs']
        variables={'ROOK2_COLORS_REPORT':str(directory/'colors.json')}
        if step['variant']=='preserved':assert row['mapLead'] is None and not (directory/REPORT).exists()
        else:
            variables.update({MODE_ENV:step['variant'],REPORT_ENV:str(directory/REPORT)})
            summary=report_audit(read(directory/REPORT),step['variant'],step['case'],row['searchWallNs'],native['native_pid'])
            assert row['mapLead']==dict(path=str(directory/REPORT),sha256=sha(directory/REPORT),summary=summary)
            outcomes.setdefault(step['case'],summary['outcome']);assert outcomes[step['case']]==summary['outcome']
            if step['variant']=='counters':counter_counts[step['case']]=summary['counts']
            if step['variant']=='timed':
                for key in SCALARS+STOP_ARRAYS:
                    if key not in ['selected','selected_no_map','selected_demanded','selected_rejected']:
                        assert summary['counts'][key]==counter_counts[step['case']][key],key
        assert read(directory/'stack-environment.json')==state['stackEnvironment']
        assert read(directory/'observer-env.json')==dict(schema='rook2-main-map-lead-environment-v1',mode=step['variant'],variables=variables)
        assert row['colors']['sha256']==sha(directory/'colors.json') and row['colors']['report']==read(directory/'colors.json')
        rows.append(dict(case=step['case'],mode=step['variant'],nativePid=native['native_pid'],supervisorPid=native['supervisor_pid'],
            replayRunnerPid=row['replayRunnerPid'],nativeReceiptSha256=sha(directory/'native.json'),taskAffinities=native['native_post_exec']['task_affinities'],
            orderedPosts=count,searchWallNs=row['searchWallNs'],wholeCpuSeconds=row['wholeCpuSeconds'],wholeWallNs=row['wholeWallNs'],rssKiB=row['rssKiB'],
            mapLead=row['mapLead'],colors=row['colors']))
    inner_house=housekeeping_audit(base/'housekeeping.json',8)
    if not during:
        outer_house=housekeeping_audit(root/'housekeeping.json',4)
        assert state['endedMonotonicNs']<deadline
    else:outer_house=None
    assert result['endedMonotonicNs']<=time.monotonic_ns()<deadline
    wall={(row['case'],row['mode']):row['searchWallNs'] for row in rows}
    comparisons=[dict(case=case,mode=mode,wallRelativeToPreserved=wall[case,mode]/wall[case,'preserved'],
        wallRelativeToDerivativeOff=wall[case,mode]/wall[case,'off']) for case in CASES for mode in MODES]
    return dict(schema='rook2-main-child-map-lead-audit-v1',complete=True,raw=str(root),duringPipeline=during,
        focusedPassed=8,replayLives=8,terminalNativeReceipts=8,rows=rows,derivativeOutcomes=outcomes,
        priorFailures=read(CRATE/'fixture-repair.json')['priorFailures'],priorFailureSha256=prepared['priorFailureSha256'],
        priorHousekeeping=prior_housekeeping,stackEnvironment=state['stackEnvironment'],
        stackEvidenceSha256={str(path):sha(path) for path in
            [root/(name+'.environment.json') for name in names]+
            [base/f'{i:02d}-{s["case"]}-{s["variant"]}'/'stack-environment.json' for i,s in enumerate(schedule())]},
        testStackCaveat='All8 libtest controls use16MiB test-thread stacks; production main stack inherits normal8MiB soft limit. Finite launch inheritance evidence only; normal-stack release replays must independently pass.',
        clockPolicy='fresh-independent-900s',
        actualBuilderOutput=actual['binary_output'],actualPreservedBuilderOutput=old['binary_output'],
        descriptiveSingleObservationComparisons=comparisons,observationHousekeeping=inner_house,pipelineHousekeeping=outer_house,
        protectedArtifacts=baseline(),source=prepared['candidateSource'],sourceReady=prepared['reusedEvidenceSha256'][str(CRATE/'source-ready.json')],
        pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=deadline,
        rawSha256={str(path):sha(path) for path in [base/'plan.json',base/'result.json',base/'housekeeping.json']},
        assurance='All four configurations/case reparse exact original wire/posts/work. Final N/R and full native outcome are compared across the three derivative modes; preserved d71 has no observer final-N/R report.',
        scope=LIMITATION)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('--during-pipeline',action='store_true')
    args=parser.parse_args();root=args.root.resolve();out=root/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
    assert not out.exists()
    try:
        value=audit_run(root,args.during_pipeline)
        with out.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    except BaseException as error:
        with (root/'audit-failure.json').open('x') as stream:json.dump(dict(complete=False,failure=repr(error)),stream);stream.write('\n')
        raise
    print(json.dumps({key:value[key] for key in ['complete','replayLives','derivativeOutcomes']},indent=2))


if __name__=='__main__':main()
