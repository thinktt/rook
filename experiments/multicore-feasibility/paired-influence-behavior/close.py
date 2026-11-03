#!/usr/bin/python3
"""Read-only terminal bind of configured-full/TT recipe's independent raw audits."""
import argparse,json,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def audit(raw,during=False):
    state=c.read(raw/'pipeline.json');prep=c.preparation(raw/'preparation.json')
    assert state['schema']=='rook2-paired-influence-behavior-pipeline-v1' and state['failure'] is None and not state['signals']
    assert state['preparation']==c.bind(raw/'preparation.json') and state['inputSha256']==prep['inputSha256']
    assert state['deadlineMonotonicNs']==state['startedMonotonicNs']+4200*10**9
    assert state['nativeCollectionComplete'] and state['collectionEndedMonotonicNs']<state['deadlineMonotonicNs']
    expected=['mandatory','short4','regular12','short1','short3','saved-audit'];assert [r['name'] for r in state['stages']]==expected
    if during:assert not state['complete'] and state['active']=='saved-audit'
    else:
        assert state['complete'] and state['active'] is None and state['deadlineSatisfied'] and state['remainingDirectChildren']==[] and state['restoredAffinity']==c.H
        assert state['endedMonotonicNs']<state['deadlineMonotonicNs'] and not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    previous=state['startedMonotonicNs'];bindings={}
    for row in state['stages'][:-1] if during else state['stages']:
        assert row['complete'] and row['failure'] is None and 'cleanup' not in row
        wait,identity=row['wait'],row['identity'];assert wait['pid']==identity['pid']==row['pid'] and wait['startTicks']==identity['startTicks']
        assert wait['parent']==identity['parent']==state['ownerIdentity']['pid'] and wait['pgid']==identity['pgid']==row['pid']
        assert wait['exit']==wait['waitStatus']==0 and not Path('/proc/'+str(row['pid'])).exists()
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=state['deadlineMonotonicNs'];previous=row['endedMonotonicNs']
        for stream in ['stdout','stderr']:
            path=raw/(row['name']+'.'+stream);assert c.sha(path)==row[stream+'Sha256'];bindings[str(path)]=c.sha(path)
    house=c.repeat.UTIL.housekeeping(raw,1)
    components=c.component_evidence()
    m=c.read(raw/'mandatory/independent-reconciliation.json');selection=c.read(raw/'mandatory/selection.json');lane=c.read(raw/'mandatory/lane-outcome.json')
    assert m['pass'] and lane['complete'] and lane['failure'] is None and lane['deadlineSatisfied'] and lane['allOwnedGroupsTerminal']
    assert m['mandatory']['cases']==selection['mandatoryCases']==prep['mandatoryNativeLifetimes'] and m['mandatory']['files']==len(selection['files'])
    assert m['mandatory']['singleRunAllFixtures'] and m['tests']['failures']==0
    assert m['tests']['reusedLibraryPassed']==6 and m['tests']['freshLibraryPassed']+6+len(m['tests']['ignoredLibrary'])==m['tests']['libraryInventory']
    assert m['tests']['ignoredLibrary']==c.IGNORED
    diag=m['diagnostic'];assert c.sha(diag['path'])==diag['sha256'] and diag['sameEngineSourceAsOrdinary'] and diag['configuration']=='default1; no adapter helper configuration'
    ordinary={}
    for mode in [4,1,3]:
        d=raw/f'short{mode}';r=c.read(d/'independent-reconciliation.json');lane=c.read(d/'lane-outcome.json')
        assert r['verified'] and r['nativeImageSha256']==c.IMAGE_SHA and r['requestedThreads']==mode
        assert lane['complete'] and lane['failure'] is None and lane['deadlineSatisfied'] and lane['allOwnedGroupsTerminal'] and lane['housekeepingRestored']
        assert r['nativeLifetimes']==21 and r['fullyGatedSearchLifetimes']==10 and r['noSearchSynchronousLifetimes']==11 and r['nativeExpectedExit1']==8
        assert r['games'] is None and r['originalCombinedFocusedReport'] is None and not r['completeFocusedReplay']
        for n in r['nativeReceipts']:assert not Path('/proc/'+str(n['nativePid'])).exists() and not Path('/proc/'+str(n['supervisorPid'])).exists()
        ordinary['short'+str(mode)]={k:v for k,v in r.items() if k!='nativeReceipts'}
    d=raw/'regular12';r=c.read(d/'independent-reconciliation.json');lane=c.read(d/'lane-outcome.json')
    assert r['verified'] and r['nativeImageSha256']==c.IMAGE_SHA and r['requestedThreads']==4 and r['nativeLifetimes']==12
    assert lane['complete'] and lane['failure'] is None and lane['deadlineSatisfied'] and lane['allOwnedGroupsTerminal'] and lane['housekeepingRestored']
    assert len(r['games'])==12 and r['searches']==632 and r['posts']==5801
    for n in r['nativeReceipts']:assert not Path('/proc/'+str(n['nativePid'])).exists() and not Path('/proc/'+str(n['supervisorPid'])).exists()
    combined=c.read(d/'combine/report.json');assert combined['completeFocusedReplay'] and not combined['completeGameplayQualification']
    ordinary['regular12']={k:v for k,v in r.items() if k!='nativeReceipts'}
    # Inner released/composed auditors consumed raw bytes. Bind their entire completed
    # saved stage trees so subsequent terminal closure detects drift without a rerun.
    for folder in ['mandatory','short4','short1','short3','regular12']:
        for path in (raw/folder).rglob('*'):
            if path.is_file() and not any(part in ['source','diagnostic-target','development-target'] for part in path.relative_to(raw/folder).parts):bindings[str(path)]=c.sha(path)
    return dict(schema='rook2-paired-influence-behavior-saved-audit-v1',complete=True,terminalPipelineVerified=not during,
        sourceReady=c.bind(c.READY),image=c.bind(c.IMAGE),finalReview=c.bind(c.REVIEW),default1Mandatory=m,ordinary=ordinary,
        priorComponentEvidence=components,ordinaryNativeLifetimes=75,mandatoryNativeLifetimes=prep['mandatoryNativeLifetimes'],
        housekeeping=house,rawSha256=bindings,diagnosticDefault1IsNotMode4Mandatory=True,sourceUnchanged=True,ordinaryImageUnchanged=True,
        noOrdinaryBuild=True,noTraining=True,noNativeRetry=True,performanceMeasurement=False,qualification=False,adoption=False,
        startedMonotonicNs=state['startedMonotonicNs'],deadlineMonotonicNs=state['deadlineMonotonicNs'],limits='Finite local exact-image behavior only; default1 diagnostic distinct from mode4 regular12, modes1/3 short only. Original full external game gate and production acceptance remain separate.')
def main():
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,lambda *a,**k:(_ for _ in ()).throw(AssertionError('saved auditor cannot launch')))
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--during',action='store_true');args=p.parse_args()
    assert not args.output.exists();start=time.monotonic_ns();result=audit(args.raw.resolve(),args.during);result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns())
    assert result['auditEndedMonotonicNs']<result['deadlineMonotonicNs'];c.write(args.output,result)
if __name__=='__main__':main()
