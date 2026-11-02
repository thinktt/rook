#!/usr/bin/python3
"""Read-only terminal bind of configured-full/TT recipe's independent raw audits."""
import argparse,json,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def cli(rows):
    assert len(rows)==29
    cursor=0
    for cpus in [[14],[6,14],[4,6,14],[2,4,6,14]]:
        for value in [None,1,2,3,4,8]:
            row=rows[cursor];cursor+=1;requested=1 if value is None else value;configured=min(requested,len(cpus),4)
            argv=[str(c.IMAGE),*([] if value is None else [f'--threads={value}']),'--inspect-threads']
            stdout=json.dumps(dict(requested_threads=requested,configured_threads=configured),separators=(',',':'))+'\n'
            assert row==dict(argv=argv,permittedCpus=cpus,requestedThreads=requested,configuredThreads=configured,exit=0,stdout=stdout,stderr='')
            assert json.loads(row['stdout'])==dict(requested_threads=requested,configured_threads=configured)
    for value in ['0','-1','','oops','184467440737095516160']:
        row=rows[cursor];cursor+=1
        assert row==dict(argv=[str(c.IMAGE),'--threads='+value,'--inspect-threads'],permittedCpus=[14],exit=1,stdout='',stderr='rook2: --threads requires a positive integer\n')
    assert cursor==29

def audit(raw,during=False):
    state=c.read(raw/'pipeline.json');prep=c.preparation(raw/'preparation.json')
    assert state['schema']=='rook2-full-cache-peer-four-behavior-pipeline-v1' and state['failure'] is None and not state['signals']
    assert state['preparation']==c.bind(raw/'preparation.json') and state['inputSha256']==prep['inputSha256']
    assert state['deadlineMonotonicNs']==state['startedMonotonicNs']+4200*10**9
    assert state['nativeCollectionComplete'] and state['collectionEndedMonotonicNs']<state['deadlineMonotonicNs']
    expected=['configuration','mandatory','short4','regular12','short1','short3','saved-audit'];assert [r['name'] for r in state['stages']]==expected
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
    config=c.read(raw/'configuration/result.json');assert config['complete'] and config['engineSha256']==c.IMAGE_SHA and config['engine']==str(c.IMAGE)
    cli(config['cli'])
    assert c.read(raw/'configuration/cli-progress.json')==config['cli']
    workload=next(row for row in c.read(c.repeat.SPEC/'workloads.json')['cases'] if row['id']=='profile-08')
    oracle=next(row for row in c.read(c.repeat.SPEC/'replay-oracle.json')['cases'] if row['id']=='profile-08')
    assert [r['requestedThreads'] for r in config['oneCpu']]==[1,4]
    for row in config['oneCpu']:
        assert row['configuredThreads']==1 and row['exit']==0 and row['orderedPosts']==10
        assert row['taskObservations']['minimumTasks']==row['taskObservations']['maximumTasks']==1
        d=raw/'configuration'/f"request{row['requestedThreads']}"
        for name,digest in row['sha256'].items():assert c.sha(d/name)==digest
        assert c.read(d/'result.json')==row
        streams={name:(d/(name+'.raw')).read_bytes() for name in ['stdin','stdout','stderr']}
        assert (d/'stdin.full.raw').read_bytes()==b'cm_parm\n'+streams['stdin']+b'quit\n'
        assert (d/'stdout.full.raw').read_bytes()==b'cm_parm\n'+streams['stdout']
        actual=dict(stdout=streams['stdout'].decode(),stderr=streams['stderr'].decode(),exit=dict(code=row['exit'],signal=None))
        assert c.repeat.audit.original_streams(actual,workload,oracle,streams)==row['orderedPosts']==10
        launch=c.read(d/'launch.json')
        assert launch['argv']==[str(c.IMAGE),f"--threads={row['requestedThreads']}",*c.read(c.repeat.SPEC/'replay-oracle.json')['mode']]
        assert launch['nativePid']==row['nativePid'] and launch['engine']==str(c.IMAGE) and launch['engineSha256']==c.IMAGE_SHA
        assert launch['requestedThreads']==row['requestedThreads'] and launch['configuredThreads']==1 and launch['inheritedAllowedCpus']==[14]
    m=c.read(raw/'mandatory/independent-reconciliation.json');selection=c.read(raw/'mandatory/selection.json');lane=c.read(raw/'mandatory/lane-outcome.json')
    assert m['pass'] and lane['complete'] and lane['failure'] is None and lane['deadlineSatisfied'] and lane['allOwnedGroupsTerminal']
    assert m['mandatory']['cases']==selection['mandatoryCases']==prep['mandatoryNativeLifetimes'] and m['mandatory']['files']==len(selection['files'])
    assert m['mandatory']['singleRunAllFixtures'] and m['tests']['failures']==0
    assert m['tests']['reusedLibraryPassed']==26 and m['tests']['freshLibraryPassed']+26+len(m['tests']['ignoredLibrary'])==m['tests']['libraryInventory']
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
    for folder in ['configuration','mandatory','short4','short1','short3','regular12']:
        for path in (raw/folder).rglob('*'):
            if path.is_file() and not any(part in ['source','diagnostic-target','development-target'] for part in path.relative_to(raw/folder).parts):bindings[str(path)]=c.sha(path)
    return dict(schema='rook2-full-cache-peer-four-behavior-saved-audit-v1',complete=True,terminalPipelineVerified=not during,
        sourceReady=c.bind(c.READY),image=c.bind(c.IMAGE),finalReview=c.bind(c.REVIEW),default1Mandatory=m,ordinary=ordinary,
        configuration=dict(cliQueries=29,oneCpuOriginal08=2),ordinaryNativeLifetimes=106,mandatoryNativeLifetimes=prep['mandatoryNativeLifetimes'],
        housekeeping=house,rawSha256=bindings,diagnosticDefault1IsNotMode4Mandatory=True,sourceUnchanged=True,ordinaryImageUnchanged=True,
        noOrdinaryBuild=True,noTraining=True,noNativeRetry=True,performanceMeasurement=False,qualification=False,adoption=False,
        startedMonotonicNs=state['startedMonotonicNs'],deadlineMonotonicNs=state['deadlineMonotonicNs'],limits='Finite local exact-image behavior only; default1 diagnostic distinct from mode4 regular12, modes1/3 short only. Original full external game gate and production acceptance remain separate.')
def main():
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,lambda *a,**k:(_ for _ in ()).throw(AssertionError('saved auditor cannot launch')))
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--during',action='store_true');args=p.parse_args()
    assert not args.output.exists();start=time.monotonic_ns();result=audit(args.raw.resolve(),args.during);result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns())
    assert result['auditEndedMonotonicNs']<result['deadlineMonotonicNs'];c.write(args.output,result)
if __name__=='__main__':main()
