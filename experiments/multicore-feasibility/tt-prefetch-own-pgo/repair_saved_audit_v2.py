#!/usr/bin/env python3
"""Saved-data-only repair of readiness aggregation; original pipeline stays failed.

Reuse the entire frozen864-life audit. Change only admission of the actual
failed audit stage/status and the summary filter to enabled mode3. No old file
is written, and no subprocess, native life, profile or merge may be started.
"""
import argparse
import ast
import os
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode=True


def forbidden(*_args,**_kwargs):
    raise AssertionError('saved-data auditor cannot start any subprocess')


for name in ['Popen','run','call','check_call','check_output']:
    setattr(subprocess,name,forbidden)

import common

RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01')
PRIOR_REPAIR=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-saved-audit-20261101-01')
PRIOR_SCRIPT=Path(__file__).resolve().with_name('repair_saved_audit.py')
ORIGINAL=Path(__file__).resolve().with_name('reconcile.py')
FAILURE="AssertionError(('comparison-audit', 1))"
ENABLED=['retained3','off3','on3']
INITIAL_START=41916292179484
INITIAL_DEADLINE=45516292179484


def admit_failed_state(root,state):
    assert root==RAW and state['schema']=='rook2-tt-prefetch-own-pgo-pipeline-v1'
    assert state['complete'] is False and state['failure']==FAILURE and state['active']=='comparison-audit'
    assert state['pipelineStartMonotonicNs']==INITIAL_START
    assert state['pipelineDeadlineMonotonicNs']==INITIAL_DEADLINE==INITIAL_START+3600*10**9
    assert state['endedMonotonicNs']<INITIAL_DEADLINE
    assert len(state['stages'])==6 and [row['exit'] for row in state['stages']]==[0,0,0,0,0,1]
    assert state['stages'][-1]['stage']=='comparison-audit'
    directory=root/'stage-comparison-audit'
    assert (directory/'stdout').read_bytes()==b''
    stderr=(directory/'stderr').read_text()
    assert stderr.startswith('Traceback (most recent call last):\n')
    assert stderr.count('Traceback (most recent call last):')==1 and stderr.endswith("KeyError: 'dispatches'\n")
    assert 'readiness_summary' in stderr and 'epoch-colors/reconcile.py' in stderr
    assert common.read(root/'full54/audit-failure.json')==dict(complete=False,failure="KeyError('dispatches')")
    assert all(not (root/name).exists() for name in ['reconciled.json','full54/reconciled.json','full54/audit-before-restore.json'])
    assert common.read(root/'full54/result.json')['complete'] is True
    assert len(common.read(root/'full54/result.json')['runs'])==540


def adapted_auditor():
    """Three exact source substitutions; data and stored state are never patched."""
    source=ORIGINAL.read_text()
    tree=ast.parse(source,filename=str(ORIGINAL))
    functions={node.name:node for node in tree.body if isinstance(node,ast.FunctionDef)}
    stage=functions['audit_stages']
    audit=functions['audit_run']
    status=[node for node in audit.body if isinstance(node,ast.Assert)]
    assert len(status)>=2
    assert ast.unparse(status[0].test)=="state['schema'] == 'rook2-tt-prefetch-own-pgo-pipeline-v1' and state['failure'] is None"
    assert ast.unparse(status[1].test)=="not state['complete'] and state['active'] == 'comparison-audit' if during else state['complete'] and state['active'] is None"
    audit.body[audit.body.index(status[0])]=ast.Expr(ast.Call(ast.Name('admit_failed_state',ast.Load()),
        [ast.Name('root',ast.Load()),ast.Name('state',ast.Load())],[]))
    # False keeps the original terminal branch, including all6 housekeeping
    # applies/restoration and the actual original ended<deadline checks.
    audit.body[audit.body.index(status[1])]=ast.Assert(test=ast.Compare(ast.Name('during',ast.Load()),
        [ast.Is()],[ast.Constant(False)]),msg=None)

    class FailedStage(ast.NodeTransformer):
        changes=0

        def visit_Compare(self,node):
            if (ast.unparse(node.left)=="row['exit']" and len(node.ops)==1
                    and isinstance(node.ops[0],ast.Eq) and len(node.comparators)==1
                    and isinstance(node.comparators[0],ast.Constant) and node.comparators[0].value==0):
                node.comparators=[ast.parse("1 if name == 'comparison-audit' else 0",mode='eval').body]
                self.changes+=1
            return self.generic_visit(node)

    stages=FailedStage()
    stage=stages.visit(stage)
    assert stages.changes==1

    class EnabledSummary(ast.NodeTransformer):
        changes=0

        def visit_Call(self,node):
            for keyword in node.keywords:
                if keyword.arg=='readiness':
                    assert isinstance(node.func,ast.Name) and node.func.id=='dict'
                    value=keyword.value
                    assert isinstance(value,ast.ListComp) and len(value.generators)==2
                    generator=value.generators[1]
                    assert ast.unparse(generator.target)=='name' and ast.unparse(generator.iter)=='NAMES'
                    assert len(generator.ifs)==1 and ast.unparse(generator.ifs[0])=="name != 'serial1'"
                    generator.ifs=[ast.parse("name in ['retained3', 'off3', 'on3']",mode='eval').body]
                    self.changes+=1
            return self.generic_visit(node)

    summaries=EnabledSummary()
    audit=summaries.visit(audit)
    assert summaries.changes==1
    saved=common.module('tt_pgo_frozen_failed_auditor',ORIGINAL)
    namespace=saved.__dict__
    namespace['admit_failed_state']=admit_failed_state
    selected=ast.Module(body=[stage,audit],type_ignores=[])
    exec(compile(ast.fix_missing_locations(selected),str(ORIGINAL),'exec'),namespace)
    return namespace['audit_run']


def failure_paths():
    return [RAW/'pipeline.json',RAW/'housekeeping-pipeline.json',RAW/'full54/audit-failure.json',
        RAW/'stage-comparison-audit/attempt.json',RAW/'stage-comparison-audit/stdout',RAW/'stage-comparison-audit/stderr',
        ORIGINAL,Path(__file__).resolve(),PRIOR_SCRIPT,PRIOR_REPAIR/'receipt.json',PRIOR_REPAIR/'failure.json']


def prior_repair_binding():
    receipt=common.read(PRIOR_REPAIR/'receipt.json')
    failure=common.read(PRIOR_REPAIR/'failure.json')
    assert receipt['complete'] is False and receipt['failure']=='AssertionError()'
    assert receipt['raw']==str(RAW) and receipt['output']==str(PRIOR_REPAIR)
    assert receipt['pipelineStartMonotonicNs']==INITIAL_START and receipt['pipelineDeadlineMonotonicNs']==INITIAL_DEADLINE
    assert receipt['startedMonotonicNs']<receipt['endedMonotonicNs']<receipt['auditDeadlineMonotonicNs']<=INITIAL_DEADLINE
    assert receipt['originalPipelineComplete'] is False and receipt['originalPipelineFailure']==FAILURE and receipt['originalAuditExit']==1
    assert receipt['newNativeLives']==receipt['newBuilds']==receipt['newProfiles']==receipt['newMerges']==0
    assert common.sha(PRIOR_SCRIPT)==receipt['inputSha256'][str(PRIOR_SCRIPT)]=='1f5ec398ce0f17ec830dd5fc12626ed346a1de6e81fe0e2499f298bfd1eb7836'
    assert all(common.sha(path)==digest for path,digest in receipt['inputSha256'].items())
    assert failure==dict(complete=False,failure='AssertionError()',originalPipelineFailure=FAILURE,
        originalAuditFailure="KeyError('dispatches')",pipelineDeadlineMonotonicNs=INITIAL_DEADLINE)
    assert not (PRIOR_REPAIR/'result.json').exists()
    # The preserved source admitted no ast.Dict readiness node: it asserted
    # changes==1 before returning/calling audit_run. Bind that pre-audit failure.
    prior=ast.parse(PRIOR_SCRIPT.read_text())
    summaries=next(node for node in ast.walk(prior) if isinstance(node,ast.ClassDef) and node.name=='EnabledSummary')
    assert [node.name for node in summaries.body if isinstance(node,ast.FunctionDef)]==['visit_Dict']
    original=ast.parse(ORIGINAL.read_text())
    target=next(node for node in original.body if isinstance(node,ast.FunctionDef) and node.name=='audit_run')
    assert not any(isinstance(node,ast.Dict) and any(isinstance(key,ast.Constant) and key.value=='readiness' for key in node.keys) for node in ast.walk(target))
    assert sum(isinstance(node,ast.Call) and any(keyword.arg=='readiness' for keyword in node.keywords) for node in ast.walk(target))==1
    return dict(directory=str(PRIOR_REPAIR),receiptSha256=common.sha(PRIOR_REPAIR/'receipt.json'),
        failureSha256=common.sha(PRIOR_REPAIR/'failure.json'),script=str(PRIOR_SCRIPT),scriptSha256=common.sha(PRIOR_SCRIPT),
        complete=False,failure='AssertionError()',failureSite='summaries.changes==1',dataAuditStarted=False,
        basis='Preserved receipt and source control flow; readiness AST admission failed before audit_run invocation')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True,help='fresh separate external directory')
    args=parser.parse_args()
    root,out=args.raw.resolve(),args.output.resolve()
    assert root==RAW and out.is_relative_to(Path('/home/legolas/rook2-experiments'))
    assert out!=root and root not in out.parents and out not in root.parents
    assert out!=PRIOR_REPAIR and PRIOR_REPAIR not in out.parents and out not in PRIOR_REPAIR.parents
    assert set(os.sched_getaffinity(0))==common.HELPERS
    started=time.monotonic_ns()
    assert INITIAL_START<started<INITIAL_DEADLINE,'original pipeline deadline expired; clock reset forbidden'
    state=common.read(root/'pipeline.json')
    admit_failed_state(root,state)
    prior=prior_repair_binding()
    pins={str(path):common.sha(path) for path in failure_paths()}
    out.mkdir()
    record=dict(schema='rook2-tt-prefetch-own-pgo-saved-audit-repair-receipt-v2',complete=False,failure=None,priorRepair=prior,
        raw=str(root),output=str(out),argv=sys.argv,runnerPid=os.getpid(),runnerStartTicks=
        Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],selfAffinity=sorted(os.sched_getaffinity(0)),
        originalPipelineComplete=state['complete'],originalPipelineFailure=state['failure'],originalAuditExit=1,
        pipelineStartMonotonicNs=INITIAL_START,pipelineDeadlineMonotonicNs=INITIAL_DEADLINE,
        startedMonotonicNs=started,auditDeadlineMonotonicNs=min(INITIAL_DEADLINE,started+120*10**9),
        inputSha256=pins,sourceChanges='Only failed-status/stage admission and enabled3 summary selection; no stored data/status edits',
        newNativeLives=0,newBuilds=0,newProfiles=0,newMerges=0)
    common.write(out/'receipt.json',record)
    try:
        value=adapted_auditor()(root/'full54',during=False)
        assert value['stageExits']['comparison-audit']==1 and all(value['stageExits'][name]==0
            for name in value['stageExits'] if name!='comparison-audit')
        assert value['trainingLives']==324 and value['replayLives']==540 and value['totalNewNativeLives']==864
        assert len(value['readiness'])==162 and {row['variant'] for row in value['readiness']}==set(ENABLED)
        result=common.read(root/'full54/result.json')
        modes=common.read(root/'full54/plan.json')['variants']
        disabled,absent=0,0
        for row in result['runs']:
            mode=modes[row['variant']]
            if row['variant']=='serial1':
                assert row['colors'] is None
                absent+=1
            elif mode['budget']<3:
                assert row['colors']['report']==dict(schema='rook2-colors-readiness-v1',enabled=False)
                disabled+=1
            else:
                assert row['colors']['report']['enabled'] is True
        assert disabled==324 and absent==54
        value.update(schema='rook2-tt-prefetch-own-pgo-saved-audit-repair-v2',priorRepair=prior,
            originalPipelineComplete=False,originalPipelineFailure=state['failure'],originalAuditExit=1,
            originalAuditFailure="KeyError('dispatches')",originalPipelineActive=state['active'],
            savedDataAuditComplete=True,repairScriptSha256=pins[str(Path(__file__).resolve())],
            originalFailureEvidenceSha256=pins,readinessReporting=dict(enabledModes=ENABLED,enabledSummaries=162,
                validatedDisabledReports=disabled,validatedAbsentSerialReports=absent,
                disabledCounterMeaning='Absent counters are not reported or imputed as zero'),
            savedAuditStartedMonotonicNs=started,savedAuditFinishedMonotonicNs=time.monotonic_ns())
        assert value['savedAuditFinishedMonotonicNs']<record['auditDeadlineMonotonicNs']
        assert common.read(root/'pipeline.json')==state
        assert all(common.sha(path)==digest for path,digest in pins.items())
        common.write(out/'result.json',value)
        record.update(complete=True,resultSha256=common.sha(out/'result.json'))
    except BaseException as error:
        record['failure']=repr(error)
        common.write(out/'failure.json',dict(complete=False,failure=repr(error),originalPipelineFailure=state['failure'],
            originalAuditFailure="KeyError('dispatches')",pipelineDeadlineMonotonicNs=INITIAL_DEADLINE))
        raise
    finally:
        record['endedMonotonicNs']=time.monotonic_ns()
        if record['endedMonotonicNs']>=record['auditDeadlineMonotonicNs']:
            record.update(complete=False,failure=record['failure'] or 'original pipeline/120s audit deadline')
        common.write(out/'receipt.json',record)
    assert record['complete'] and record['failure'] is None
    print('saved-data864-life audit complete; original pipeline failed/exit1 preserved;162 enabled3 summaries',flush=True)


if __name__=='__main__':
    main()
