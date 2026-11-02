#!/usr/bin/env python3
"""H8/name-aware3/4 native audit; original full raw replay/wait4 checks reused."""
import argparse
import ast
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from account_threads import HOUSEKEEPING, native_mask_for, validate_snapshot
import map_report
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ACCOUNT=HERE/'account_threads.py'
GATE=HERE/'placement_gate.mjs'
TAP=HERE/'tools/tap_wire.mjs'
BASE=HERE.parent/'epoch-colors/common.py'


def module(name,path,binding=None):
    old=sys.modules.get('common')
    try:
        if binding is not None:sys.modules['common']=binding
        spec=importlib.util.spec_from_file_location(name,path)
        value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
        return value
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old


base=module('four_thread_saved_epoch',BASE)
sha,read,write=base.sha,base.read,base.write
SPEC=base.SPEC
functions={node.name:node for node in ast.parse(BASE.read_text()).body if isinstance(node,ast.FunctionDef)}


class NamedChecks(ast.NodeTransformer):
    def __init__(self,context):self.context=context;self.calls=0;self.removed=0
    def visit_If(self,node):
        if self.context=='native' and ast.unparse(node.test)=='budget == 3':
            assert 'helper' in ast.unparse(node)
            self.removed+=1
            return None
        return self.generic_visit(node)
    def visit_Call(self,node):
        if isinstance(node.func,ast.Name) and node.func.id=='check_task_masks':
            assert len(node.args)==3
            observed='observed' if self.context=='native' else "ready['native_post_exec']"
            pid="native['native_pid']" if self.context=='native' else "ready['native_pid']"
            args=[ast.parse(text,mode='eval').body for text in [pid,observed+"['tasks']",observed+"['task_names']"]]
            args += [node.args[0],node.args[2]]
            self.calls+=1
            return ast.copy_location(ast.Call(ast.Name('validate_snapshot',ast.Load()),args,[]),node)
        return self.generic_visit(node)


native_changes=NamedChecks('native');placement_changes=NamedChecks('ready')
native_node=native_changes.visit(functions['native_receipt'])
placement_node=placement_changes.visit(functions['audit_placement'])
assert (native_changes.calls,native_changes.removed,placement_changes.calls,placement_changes.removed)==(1,1,1,0)
base.HELPERS=set(HOUSEKEEPING);base.ACCOUNT=ACCOUNT;base.GATE=GATE
base.preexec_mask=native_mask_for;base.validate_snapshot=validate_snapshot
exec(compile(ast.fix_missing_locations(ast.Module(body=[native_node,placement_node],type_ignores=[])),str(BASE),'exec'),base.__dict__)
native_receipt,audit_placement=base.native_receipt,base.audit_placement
base.audit.ROOT=HERE;base.audit.ACCOUNT=ACCOUNT;base.audit.native_receipt=native_receipt
observer=module('four_thread_saved_readiness',HERE.parent/'epoch-colors/reconcile.py',base)


def code_paths():
    return [HERE/name for name in ['account_threads.py','ownership.py','collect.py','audit.py','map_report.py','placement_gate.mjs','tools/tap_wire.mjs']]+[
        HERE.parent/'colors-three/account_threads.py',BASE,HERE.parent/'epoch-colors/reconcile.py',
        HERE.parent/'full-split-production/reconcile.py',ROOT/'tools/tap_wire.mjs',
        SPEC/'replay-check.mjs',SPEC/'benchmark.mjs',SPEC/'workloads.json',SPEC/'replay-oracle.json']


def audit_life(directory,in_collector=False):
    directory=Path(directory).resolve()
    if not in_collector:
        outcome=read(directory/'outcome.json')
        assert outcome['complete'] and outcome['failure'] is None and outcome['deadlineSatisfied']
    plan,row=read(directory/'plan.json'),read(directory/'row.json')
    budget=plan['threadBudget'];image=Path(plan['image'])
    assert budget in [3,4] and plan['housekeepingCpus']==sorted(HOUSEKEEPING)
    assert plan['schema']=='rook2-four-thread-single-life-v1'
    assert plan['imageSha256']==sha(image)
    assert plan['evaluatorBudget']==3
    for path,digest in plan['inputSha256'].items():assert sha(path)==digest,path
    assert all(str(path) in plan['inputSha256'] for path in code_paths())
    native,posts=base.audit.lifetime(directory,row,plan['step'],image,budget,plan['engineArgs'],plan['inputSha256'])
    assert row['orderedPosts']==posts
    assert row['requestedThreads']==row['configuredThreads']==budget
    assert row['colors']['report']==observer.readiness(directory,row['colors'],3,True)
    assert plan['inputSha256'][str(directory/'environment.json')]==sha(directory/'environment.json')
    report=map_report.check_file(directory,plan,row,native,read,sha)
    owner=read(directory/'ownership.json')
    assert owner['complete'] and owner['normal'] and not owner['signals']
    assert len(owner['waits'])==1 and owner['waits'][0]['pid']==row['replayRunnerPid'] and owner['waits'][0]['exit']==row['replayRunnerExit']==0
    assert owner['remaining']==[]
    assert native['wall_ns']<=plan['limitSeconds']*10**9
    assert row['controllerEndMonotonicNs']<plan['deadlineMonotonicNs']
    return dict(schema='rook2-four-thread-single-life-audit-v1',complete=True,directory=str(directory),
        nativePid=native['native_pid'],supervisorPid=native['supervisor_pid'],nodePid=row['replayRunnerPid'],
        case=plan['step']['case'],imageSha256=plan['imageSha256'],
        prototypeReportRequested=plan['actualChildMapReport']['requested'],actualChildMapReport=row['actualChildMapReport'],
        nativeWork=None if report is None else report['native_work'],
        explicitNativeWorkReferenceVerified=report is not None and plan['actualChildMapReport']['expectedNativeWork'] is not None,
        campaignParityRequired=report is not None,campaignNativeWorkParityVerified=False,campaignAccepted=False,
        actualThreads=budget,evaluatorBudget=3,orderedPosts=posts,taskNames=native['native_post_exec']['task_names'],
        taskAffinities=native['native_post_exec']['task_affinities'],wholeCpuSeconds=native['total_cpu_s'],
        wholeWallNs=native['wall_ns'],rssKiB=native['maxrss_linux_kib'],searchWallNs=row['searchWallNs'],
        ownershipSha256=sha(directory/'ownership.json'),nativeReceiptSha256=sha(directory/'native.json'),
        limits='Original raw/oracle/wait4 checks; H8 and helper roles by exact unique comm; color evaluator3 in actual3/4 processes.')


def main():
    import subprocess
    def forbidden(*args,**kwargs):raise AssertionError('saved-data auditor cannot launch processes')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    write(args.output,audit_life(args.directory))


if __name__=='__main__':main()
