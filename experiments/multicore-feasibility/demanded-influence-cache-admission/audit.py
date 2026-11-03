#!/usr/bin/python3
"""Read-only affected-numeric/demanded Influence cache build/lowering terminal reconciliation."""
import argparse,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
import lowering

def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-demanded-influence-cache-admission-pipeline-v1'
    assert state['preparationSha256']==plan['preparationSha256']==c.sha(state['preparation'])
    for key in ['preparation','inputSha256','sourceReadySha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','groups']:assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['sourceReadySha256']==c.READY_SHA and state['groups']==prep['groups']==c.groups()
    assert state['collectionComplete'] and state['failure'] is None and state['initialAffinity']==c.H and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+900*10**9 and start<state['collectionEndedMonotonicNs']<deadline
    assert c.BUILD.source_snapshot(raw/'source-before')==prep['source']==c.source()['sourceAfter']
    if during:assert not state['complete'] and not state['accepted'] and state['finalAudit'] is None and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and not state['accepted'] and state['compilerReviewRequired'] and state['deadlineSatisfied'] and state['inputsUnchanged'] and state['failure'] is None
        assert state['endedMonotonicNs']<deadline and state['remainingDirectChildren']==[] and state['restoredAffinity']==c.H
        assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    expected=[g['name'] for g in prep['groups']]+['generic-build','lowering','saved-audit'];assert [r['name'] for r in state['stages']]==expected
    previous=start;pids=set();group_names={g['name'] for g in prep['groups']}
    for row in state['stages'][:-1] if during else state['stages']:
        name=row['name'];assert row['complete'] and row['failure'] is None and row['exit']==0 and row['remainingDirectChildren']==[]
        assert not any(k in row for k in ['cleanup','cleanupFailure','ownershipCloseFailure'])
        wait,identity=row['wait'],row['identity'];assert row['pid']==wait['pid']==identity['pid'] and wait['startTicks']==identity['startTicks']
        assert wait['parent']==identity['parent']==state['ownerIdentity']['pid'] and wait['pgid']==identity['pgid']==row['pid'] and wait['state']=='Z'
        assert wait['exit']==wait['waitStatus']==0 and row['pid'] not in pids and not Path('/proc/'+str(row['pid'])).exists();pids.add(row['pid'])
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=deadline;previous=row['endedMonotonicNs']
        assert row['deadlineMonotonicNs']==min(deadline if name=='saved-audit' else deadline-90*10**9,row['startedMonotonicNs']+prep['stageCaps'][name]*10**9)
        assert row['rustMinStack']==('16777216' if name in group_names else None)
        for stream in ['stdout','stderr']:assert c.sha(raw/(name+'.'+stream))==row[stream+'Sha256'] and (raw/(name+'.'+stream)).stat().st_size<=32*1024**2
        if name in group_names:
            g=next(g for g in prep['groups'] if g['name']==name);assert row['argv']==c.test_command(raw,g) and row['testResults']==c.tests(raw,g)
        elif name=='generic-build':assert row['argv']==['/usr/bin/python3','-B',str(c.HERE/'build_adapter.py'),'--crate',str(c.SOURCE_ROOT),'--mode','generic','--jobs','4','--bin','rook2','--output',str(raw/'candidate-build')]
        elif name=='lowering':assert row['argv']==['/usr/bin/python3','-B',str(c.HERE/'lowering.py'),'--raw',str(raw)]
        else:assert row['argv']==['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    tested={g['name']:c.tests(raw,g) for g in prep['groups']}
    assert sum(len(v['passed']) for v in tested.values())==prep['expectedExecutions'] and all(not v['ignored'] for v in tested.values())
    receipt,options=c.admit_build(raw/'candidate-build');assert c.sha(raw/'rook2-generic')==state['imageSha256']==receipt['binary_output']['sha256']
    assert state['buildReceiptSha256']==c.sha(raw/'candidate-build/receipt.json') and state['effectiveOptions']==options
    lowered=lowering.audit(raw);namespace=c.housekeeping_namespace();assert namespace==prep['actualHousekeepingNamespace'];house=c.UTIL.housekeeping(raw,len(prep['groups'])+2)
    if not during:
        assert state['finalAudit']==state['stages'][-1] and c.read(raw/'audit.json')['complete'] and (raw/'saved-audit.stderr').stat().st_size==0
    return dict(schema='rook2-demanded-influence-cache-admission-audit-v1',complete=True,terminalPipelineVerified=not during,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,seconds=900,sourceReady=c.bind(c.READY),sourceProof=c.bind(c.REVIEW),sourceIdentity=c.SOURCE_IDENTITY,
        sourceFiles=prep['sourceFileCount'],expectedExecutions=prep['expectedExecutions'],totalPassedExecutions=sum(len(v['passed']) for v in tested.values()),
        tests=tested,reusedNumeric=c.reused_numeric(),actualHousekeepingNamespace=namespace,newGenericBuilds=1,newRetainedBuilds=0,retained=c.retained(),image=c.bind(raw/'rook2-generic'),buildReceipt=c.bind(raw/'candidate-build/receipt.json'),
        actualEffectiveOptions=options,codegenIdentityFields=sorted(c.IDENTITY_FIELDS),lowering=c.bind(raw/'lowering/result.json'),
        compilerInspection=lowered['inspectionStatus'],compilerReviewRequired=True,housekeeping=house,newEngineLives=0,newTimingRuns=0,newPgo=0,
        rawSha256={str(path):c.sha(path) for path in [raw/'plan.json',raw/'result.json',raw/'housekeeping.json',*list(raw.glob('*.stdout')),*list(raw.glob('*.stderr'))]},
        limits='Affected cache/geometry/clamp tests and one generic/saved compiler inspection; six old paired controls reused unchanged. No timing/mandatory/game/PGO/qualification. Static frame/call/copy findings are not speed or traffic; compiler admission remains pending parent review of actual optimized source/callee/table/ABI evidence; no automatic tail-call/opcode-count decision.')
def main():
    def forbidden(*a,**k):raise AssertionError('saved auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage);result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['deadlineMonotonicNs'];c.write(args.output,result)
if __name__=='__main__':main()
