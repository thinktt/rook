#!/usr/bin/python3
"""Saved-only repair of one captured H10 housekeeping namespace; native data untouched."""
import argparse,subprocess,sys,time,types
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
def main():
    def forbidden(*_a,**_k):raise AssertionError('H8 saved audit cannot launch a subprocess or repeat a merge')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    root=args.raw.resolve();assert not args.output.exists() and set(__import__('os').sched_getaffinity(0))==c.HELPERS
    state=c.read(root/'pipeline.json');assert not state['complete'] and state['active']=='comparison-audit'
    assert state['failure']=="AssertionError(('comparison-audit', 1))" and len(state['stages'])==6
    assert all(row['exit']==0 for row in state['stages'][:5]) and state['stages'][5]['exit']==1
    failure=(root/'stage-comparison-audit/stderr').read_text()
    assert 'housekeeping_audit' in failure and "record['helperCpus']" in failure and 'AssertionError' in failure
    before=c.sha(root/'pipeline.json');original=c.recipe.housekeeping_audit
    assert original.__globals__['HELPERS']=={0,1,2,3,8,9,10,11,12,13}
    fixed=types.FunctionType(original.__code__,dict(original.__globals__,HELPERS=set(c.HELPERS)),original.__name__,original.__defaults__,original.__closure__)
    assert fixed.__globals__['HELPERS']=={0,1,8,9,10,11,12,13}
    c.housekeeping_audit=fixed
    text=(c.HERE/'reconcile.py').read_text()
    substitutions=[
        ("and row['exit']==0 and row['joined']","and (row['exit']==0 or (name=='comparison-audit' and row['exit']==1)) and row['joined']"),
        ("and state['failure'] is None","and state['failure']==\"AssertionError(('comparison-audit', 1))\""),
        ("assert (not state['complete'] and state['active']=='comparison-audit') if during else (state['complete'] and state['active'] is None)",
         "assert not during and not state['complete'] and state['active']=='comparison-audit'")]
    for old,new in substitutions:assert text.count(old)==1,old;text=text.replace(old,new)
    m=types.ModuleType('cache_peer_original_saved_audit_h8');m.__file__=str(c.HERE/'reconcile.py')
    exec(compile(text,m.__file__,'exec'),m.__dict__)
    began=time.monotonic_ns();assert began<state['pipelineDeadlineMonotonicNs']
    result=m.audit_run(root/'full54',False)
    assert result['complete'] and result['nativeProcesses']==872 and result['canonicalMergeCount']==result['independentAuditMergeCount']==1
    assert c.sha(root/'pipeline.json')==before and original.__globals__['HELPERS']=={0,1,2,3,8,9,10,11,12,13}
    result.update(originalPipelineComplete=False,originalPipelineFailure=state['failure'],originalPureAuditExit=1,
        correctedSavedAuditComplete=True,correctedAuditStartedMonotonicNs=began,correctedAuditEndedMonotonicNs=time.monotonic_ns(),
        correction='FunctionType clone of unchanged housekeeping body with only HELPERS=H8; frozen scripts, legacy baselines, native data and original failure remain unchanged.',
        correctedAuditSource=dict(path=str(Path(__file__).resolve()),sha256=c.sha(__file__)),
        originalReconcileSource=dict(path=str(c.HERE/'reconcile.py'),sha256=c.sha(c.HERE/'reconcile.py')),
        originalPipelineResult=dict(path=str(root/'pipeline.json'),sha256=before),newNativeLives=0,newMerges=0)
    assert result['correctedAuditEndedMonotonicNs']<state['pipelineDeadlineMonotonicNs'];c.write(args.output,result)
    print('Corrected H8 saved audit complete; original pure-audit exit1 retained; no native/merge repeat')
if __name__=='__main__':main()
