#!/usr/bin/env python3
"""Independently reparse all saved raw replay/placement receipts; no engine run."""
import argparse
import ast
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, HELPERS, CASES, NAMES, METRICS, LIMITS, SPEC, OLD,
    admission, audit, audit_placement, baseline, code_paths, dist, image_layout,
    preparation, read, readiness, readiness_summary, schedule, sha, stage_specs,
    variants, write)
from lowering import audit as audit_lowering

# Reuse the exact saved restoration proof; no old experiment runs or idle path.
saved_audit = OLD/'reconcile.py'
nodes = [node for node in ast.parse(saved_audit.read_text()).body
         if isinstance(node,ast.FunctionDef) and node.name=='housekeeping_audit']
assert len(nodes)==1
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(saved_audit),'exec'),globals())


def audit_stages(root,state,prepared_path,prepared,during):
    specs = stage_specs(root,prepared_path,prepared)
    if during:
        specs = specs[:-1]
    assert [row['stage'] for row in state['stages']]==[spec[0] for spec in specs]
    previous = state['pipelineStartMonotonicNs']
    for row,(name,command,cap,focused) in zip(state['stages'],specs):
        directory = root/('stage-'+name)
        raw = read(directory/'attempt.json')
        assert all(row[key]==value for key,value in raw.items())
        assert row['argv']==command and row['cwd']==str(ROOT) and row['exit']==0 and row['joined']
        assert previous<=row['capStartMonotonicNs']<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==min(state['pipelineDeadlineMonotonicNs'],row['capStartMonotonicNs']+cap*10**9)
        assert not Path(f'/proc/{row["pid"]}').exists()
        assert row['identity']['pid']==row['pid'] and row['identity']['pgid']==row['pid']
        for stream in ['stdout','stderr']:
            assert sha(directory/stream)==row[stream+'Sha256']
            assert (directory/stream).stat().st_size<=64*1024*1024
        if focused:
            text = (directory/'stdout').read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
            assert passed==row['passedTests'] and sorted(passed)==focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('7','0','0')]
        previous = row['endedMonotonicNs']


def audit_cold(root,prepared,image):
    value = read(root/'cold/result.json')
    assert value['complete'] and value['image']==str(image) and value['imageSha256']==sha(image)
    assert len(value['checks'])==len(prepared['coldChecks'])==2
    for index,(row,check) in enumerate(zip(value['checks'],prepared['coldChecks'])):
        directory = root/'cold'/f'{index:02d}-{check["name"]}'
        assert read(directory/'attempt.json')==row and row['joined'] and row['exit']==check['expectedExit']
        assert row['argv']==[str(image),*check['options']] and row['requestedMask']==check['mask']
        assert row['name']==check['name'] and row['cwd']==str(ROOT)
        assert row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert not Path(f'/proc/{row["pid"]}').exists()
        for stream,key in [('stdout','expectedStdout'),('stderr','expectedStderr')]:
            assert (directory/stream).read_bytes()==check[key].encode()
            assert sha(directory/stream)==row[stream+'Sha256']
    return value


def audit_run(root,during=False):
    root = Path(root).resolve()
    state = read(root/'pipeline.json')
    assert state['schema']=='rook2-tt-prefetch-pipeline-v1' and state['failure'] is None
    assert (not state['complete'] and state['active']=='audit') if during else (state['complete'] and state['active'] is None)
    prepared_path = Path(state['preparation'])
    prepared = preparation(prepared_path)
    assert state['sourcePreparation']==prepared and state['preparationSha256']==sha(prepared_path)
    assert state['protectedArtifacts']==baseline()
    deadline = state['pipelineDeadlineMonotonicNs']
    assert deadline==state['pipelineStartMonotonicNs']+1800*10**9
    assert state['pipelineStartMonotonicNs']<=time.monotonic_ns()<deadline
    assert state['runner']['pid']>0 and int(state['runner']['startTicks'])>0
    audit_stages(root,state,prepared_path,prepared,during)
    image = root/'rook2-candidate'
    admission(root/'candidate-build',image,prepared)
    lowering = audit_lowering(root/'lowering',image)
    cold = audit_cold(root,prepared,image)
    base = root/'comparison'
    plan,result = read(base/'plan.json'),read(base/'result.json')
    assert plan['schema']=='rook2-tt-prefetch-comparison-v1' and result['complete'] and result['failure'] is None
    assert plan['sourcePreparation']==str(prepared_path) and plan['preparationSha256']==sha(prepared_path)
    assert plan['source']==prepared['candidateSource'] and plan['controlSource']==prepared['controlSource']
    assert plan['pipelineStartMonotonicNs']==state['pipelineStartMonotonicNs'] and plan['pipelineDeadlineMonotonicNs']==deadline
    assert plan['coordinatorCpu']==14 and plan['helperCpus']==[6,4] and plan['idleOwnedSiblings']==[5,7,15]
    assert plan['helperAffinity']==sorted(HELPERS) and plan['limits']==LIMITS
    assert plan['nativePreExecAffinities']=={'1':[6,14],'2':[6,14],'3':[4,6,14]}
    assert plan['protectedArtifacts']==baseline() and plan['candidateBuild']==str(root/'candidate-build')
    hashes = plan['inputSha256']
    assert all(str(path) in hashes for path in code_paths())
    for path,digest in hashes.items():
        assert sha(path)==digest,path
    modes,steps = variants(image),schedule()
    assert plan['variants']==modes and list(modes)==NAMES and plan['schedule']==steps
    assert plan['images']=={name:image_layout(Path(row['path'])) for name,row in modes.items()}
    assert len(result['runs'])==72 and not result.get('idle')
    started,ended = result['streamStartMonotonicNs'],result['streamEndMonotonicNs']
    assert started==plan['streamStartMonotonicNs'] and 0<ended-started<1800*10**9 and ended<deadline
    collect_stage = next(row for row in state['stages'] if row['stage']=='collect')
    assert collect_stage['startedMonotonicNs']<=started<ended<=collect_stage['endedMonotonicNs']
    previous,pids,bindings,posts = started,set(),[],0
    for index,(step,row) in enumerate(zip(steps,result['runs'])):
        mode = modes[step['variant']]
        directory = base/f'{index:02d}-{step["case"]}-{step["variant"]}-r{step["repeat"]}'
        native,count = audit.lifetime(directory,row,step,Path(mode['path']),mode['budget'],mode['options'],hashes)
        assert row['orderedPosts']==count and row['placement']==audit_placement(directory,native,hashes)
        assert row['replayRunnerExit']==0 and not Path(f'/proc/{row["replayRunnerPid"]}').exists()
        assert previous<=row['controllerStartMonotonicNs']<=native['start_monotonic_ns']
        assert native['reaped_monotonic_ns']<=row['controllerEndMonotonicNs']<=ended and native['wall_ns']<=180*10**9
        readiness(directory,row['colors'],mode['budget'],True)
        bindings.append(dict(kind='replay',**step,engine=native['engine'],engineSha256=native['engine_sha256_before'],
            argv=native['argv'],threadBudget=native['expected_threads'],nativePid=native['native_pid'],
            supervisorPid=native['supervisor_pid'],nativeReceiptSha256=sha(directory/'native.json')))
        assert native['native_pid'] not in pids
        pids.add(native['native_pid'])
        posts += count
        previous = row['controllerEndMonotonicNs']
    assert len(pids)==len(bindings)==result['terminalNativeReceipts']==72 and result['rowBindings']==bindings
    oracle = {row['id']:row for row in read(SPEC/'replay-oracle.json')['cases']}
    assert posts==sum(len(oracle[step['case']]['posts']) for step in steps)
    assert sum(row['warmup'] for row in result['runs'])==18
    summaries = [dict(case=case,variant=name,**{key:dist([row[key] for row in result['runs']
        if row['case']==case and row['variant']==name and not row['warmup']]) for key in METRICS})
        for case in CASES for name in NAMES]
    assert result['summaries']==summaries
    by = {(row['case'],row['variant']):row for row in summaries}
    pairs = [('on1','off1'),('on3','off3'),('off1','preserved1'),('off3','preserved3'),
             ('on1','preserved1'),('on3','preserved3'),('on3','on1'),('preserved3','preserved1')]
    comparisons = [dict(case=case,**{a+'Vs'+b:{key:by[case,a][key]['median']/by[case,b][key]['median']
        for key in METRICS} for a,b in pairs}) for case in CASES]
    sums = {name:{key:sum(by[case,name][key]['median'] for case in CASES) for key in METRICS} for name in NAMES}
    ratios = {a+'Vs'+b:{key:sums[a][key]/sums[b][key] for key in METRICS} for a,b in pairs}
    cpus = {'cpu4','cpu5','cpu6','cpu7','cpu14','cpu15'}
    def ticks(path):
        return {items[0]:[int(n) for n in items[1:]] for line in path.read_text().splitlines()
                if (items:=line.split()) and items[0] in cpus}
    before,after = ticks(base/'proc-stat-before'),ticks(base/'proc-stat-after')
    assert set(before)==set(after)==cpus
    deltas = {cpu:[b-a for a,b in zip(before[cpu],after[cpu])] for cpu in sorted(cpus)}
    assert all(len(before[cpu])==len(after[cpu]) and all(n>=0 for n in deltas[cpu]) for cpu in cpus)
    house = housekeeping_audit(base/'housekeeping.json',72)
    if not during:
        housekeeping_audit(root/'housekeeping-pipeline.json',len(stage_specs(root,prepared_path,prepared)))
        assert state['endedMonotonicNs']<deadline
    terminal = time.monotonic_ns()
    assert ended<=terminal<deadline
    return dict(schema='rook2-tt-prefetch-audit-v1',complete=True,raw=str(root),duringPipeline=during,
        focusedPassed=14,coldChecks=len(cold['checks']),replayLives=72,measuredLives=54,warmups=18,idleProbes=0,
        terminalNativeReceipts=72,rowBindings=bindings,orderedPosts=posts,variants=modes,images=plan['images'],
        summaries=summaries,comparisons=comparisons,summedMedians=sums,ratios=ratios,
        readiness=[dict(case=case,variant=name,**readiness_summary([row for row in result['runs']
            if row['case']==case and row['variant']==name and not row['warmup']])) for case in CASES for name in ['preserved3','off3','on3']],
        guestCpuTickDeltas=deltas,lowering=lowering,housekeeping=house,candidateSource=prepared['candidateSource'],
        controlSource=prepared['controlSource'],protectedArtifacts=baseline(),
        work=[dict(case=case,orderedPosts=len(oracle[case]['posts']),selectedMove=oracle[case]['move'],finalPost=oracle[case]['posts'][-1]) for case in CASES],
        stageExits={row['stage']:row['exit'] for row in state['stages']},pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'],
        pipelineDeadlineMonotonicNs=deadline,terminalAuditMonotonicNs=terminal,
        rawSha256={str(path):sha(path) for path in [base/'plan.json',base/'result.json',base/'housekeeping.json',
            base/'proc-stat-before',base/'proc-stat-after',root/'cold/result.json',root/'lowering/result.json']},
        scope='Fixed three-case generic Search screen. One warmup and three rotated measurements/cell; '
              'ranges/drift are descriptive. Read hints are not TT value observations. No idle rerun, '
              'cache-hit census, PGO, gain threshold, qualification, significance or retained-leader adoption claim.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--during-pipeline',action='store_true')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    root = args.raw.resolve()
    output = args.output or root/('audit-before-restore.json' if args.during_pipeline else 'reconciled.json')
    assert not output.exists()
    try:
        value = audit_run(root,args.during_pipeline)
        write(output,value)
    except BaseException as error:
        write(root/'audit-failure.json',dict(complete=False,failure=repr(error)))
        raise
    print('raw reconciliation complete72',flush=True)


if __name__=='__main__':
    main()
