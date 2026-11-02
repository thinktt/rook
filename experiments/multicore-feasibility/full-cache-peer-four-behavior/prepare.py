#!/usr/bin/python3
"""Reviewed source-only freeze; ordinary plans reuse finite released recipes."""
import argparse,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def put(path,value):
    assert not Path(path).exists();c.write(Path(path),value)
def launcher(mode):return ['/usr/bin/python3',str(c.HERE/'short/native_launch.py'),str(c.IMAGE),*c.options(mode),'--']
def short(out,mode,pins):
    assert not out.exists();out.mkdir();counts={'continuous':1,'seed-command-controls':11,'seed-persistence-controls':1};stages={};local=dict(pins)
    for name,script in [('continuous','continuous.mjs'),('seed-command-controls','seed-command-controls.mjs'),('seed-persistence-controls','seed-persistence-controls.mjs')]:
        d=out/name;d.mkdir();(d/'native').mkdir();(d/'wire').mkdir()
        command=['/usr/bin/node','--import',str(c.CAPTURE),str(c.KIT/script)]
        if name=='continuous':command += ['--report',str(d/'report.json')]
        stages[name]=[*command,'--',*launcher(mode)]
        calls=[launcher(mode)+([] if name=='seed-command-controls' and i==10 else ['--diagnostic-seed-command']) for i in range(counts[name])]
        config=d/'tap-config.json';put(config,dict(rawRoot=str(d/'wire'),image=str(c.IMAGE),imageSha256=c.IMAGE_SHA,
            supervisorSha256=pins[str(c.ACCOUNT)],expectedCalls=calls,maxBytes=9*1024**2,threadBudget=mode));local[str(config)]=c.sha(config)
    for name in ['wire','independent']:(out/name).mkdir()
    (out/'wire/native').mkdir();stages['wire']=['/usr/bin/python3',str(c.HERE/'short/run_wire.py'),str(out)]
    stages['independent']=['/usr/bin/python3',str(c.HERE/'short/reconcile.py'),str(out)]
    plan=dict(schema='rook2-full-cache-peer-four-behavior-short-v1',repo=str(c.SOURCE_ROOT),kit=str(c.KIT),rawRoot=str(out),
        sourceCommit='source-ready:'+c.READY_SHA,sourceReady=c.bind(c.READY),engineSource=c.read(c.READY)['sourceAfter'],
        buildReceipt=str(c.IMAGE.parent/'use-build/receipt.json'),image=str(c.IMAGE),imageSha256=c.IMAGE_SHA,
        profileSha256='eedd051f3cda8bb01689e3d8da43cc8cd8f492bbb9f754db17ce2567dd464705',threads=mode,baseOptions=c.options(mode),
        launcherCommand=launcher(mode),capture=str(c.CAPTURE),placementSupervisor=str(c.ACCOUNT),wireChecker=str(c.ROOT/'tools/check_live.py'),
        wireLauncher=str(c.HERE/'short/wire_engine.py'),wireFixture=str(c.SPEC/'fixtures/interrupted-sessions-v1.json'),
        reusedEvidence=c.bind(c.RAW/'full-cache-peer-four-repeat-20261102-01/terminal-audit.json'),
        priorSavedAudit=c.bind(c.repeat.AUDIT),originalPgoAuditFailurePreserved=True,pins=local,tapCounts=counts,nativeStageOrder=[*counts,'wire'],stages=stages,
        selectedNativeLifetimes=21,gatedSearchLifetimes=10,noSearchSynchronousLifetimes=11,aggregateSeconds=900,
        stageSeconds={'continuous':300,'seed-command-controls':75,'seed-persistence-controls':120,'wire':300,'independent':90},
        helperCpus=c.H,startupPermittedCpus=c.mask(mode),actualSearchCoordinatorCpus=[14],actualSearchHelperCpus={1:[],3:[6,4],4:[6,4,2]}[mode],
        quietSiblings=[15,7,5,3],memoryPerProcessBytes=8*1024**3,perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        originalLimitsPreserved=True,performanceMeasurement=False,retries=0,mandatoryDiagnosticExecuted=False,broaderQualificationExecuted=False,qualification=False,
        scope=f'Exact450e mode{mode}/bothhooks/prefetchON short continuity8/seed11/persistence3/interrupted wire8-24; no regular12 claim.',
        adapterLimits='Actual named singleton placement gated before first search input. No-search synchronous seeds remain eager; actual/null observations do not prove placement or helper execution.')
    put(out/'plan.json',plan);return plan

def regular(out,smoke,pins):
    old=c.read(smoke/'plan.json');outcome=c.read(smoke/'lane-outcome.json');audit=c.read(smoke/'independent-reconciliation.json')
    assert old['threads']==4 and old['imageSha256']==c.IMAGE_SHA and old['baseOptions']==c.options(4)
    assert outcome['complete'] and outcome['failure'] is None and outcome['deadlineSatisfied'] and outcome['allOwnedGroupsTerminal'] and outcome['housekeepingRestored']
    assert audit['verified'] and audit['nativeLifetimes']==21 and audit['nativeImageSha256']==c.IMAGE_SHA
    for row in outcome['stages']:assert row['returncode']==0 and row['cleanup'] is None and row==dict(name=row['name'],**c.read(smoke/row['name']/'terminal.json'))
    assert not out.exists();out.mkdir()
    for name in ['games','combine','independent']:(out/name).mkdir()
    for name in ['native','wire']:(out/'games'/name).mkdir()
    local={**pins,**old['pins'],**{str(p):c.sha(p) for p in smoke.rglob('*') if p.is_file()}}
    config=out/'games/tap-config.json';put(config,dict(rawRoot=str(out/'games/wire'),image=str(c.IMAGE),imageSha256=c.IMAGE_SHA,
        supervisorSha256=local[str(c.ACCOUNT)],expectedCalls=[launcher(4)+['--diagnostic-seed-command'] for _ in range(12)],maxBytes=40*1024**2,threadBudget=4));local[str(config)]=c.sha(config)
    continuity=smoke/'continuous/report.json';r=c.read(continuity);assert r['pass'] and r['command']==launcher(4)
    stages=dict(games=['/usr/bin/node','--import',str(c.CAPTURE),str(c.KIT/'run.mjs'),'--report',str(out/'games/report.json'),'--',*launcher(4)],
        combine=['/usr/bin/node',str(c.KIT/'combine.mjs'),'--report',str(out/'combine/report.json'),'--continuous',str(continuity),str(out/'games/report.json')],
        independent=['/usr/bin/python3',str(c.HERE/'regular12/reconcile.py'),str(out)])
    plan=dict(schema='rook2-full-cache-peer-four-behavior-regular12-v1',rawRoot=str(out),kit=str(c.KIT),image=str(c.IMAGE),imageSha256=c.IMAGE_SHA,
        profileSha256=old['profileSha256'],sourceCommit=old['sourceCommit'],sourceReady=c.bind(c.READY),repo=str(c.SOURCE_ROOT),buildReceipt=old['buildReceipt'],
        threads=4,baseOptions=c.options(4),launcherCommand=launcher(4),capture=str(c.CAPTURE),placementSupervisor=str(c.ACCOUNT),helperCpus=c.H,startupPermittedCpus=c.mask(4),
        continuityReport=str(continuity),continuitySha256=c.sha(continuity),smokeRaw=str(smoke),smokeOutcomeSha256=c.sha(smoke/'lane-outcome.json'),
        smokeAuditSha256=c.sha(smoke/'independent-reconciliation.json'),pins=local,stages=stages,nativeStageOrder=['games'],selectedNativeLifetimes=12,
        selectedSearches=632,aggregateSeconds=1800,lifeSeconds=300,stageSeconds={'games':1620,'combine':20,'independent':120},
        memoryPerProcessBytes=8*1024**3,perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        performanceMeasurement=False,retries=0,mandatoryDiagnosticExecuted=False,broaderQualificationExecuted=False,qualification=False,
        scope='Exact450e mode4 local regular12/632 plus literal original combine with this same-image/mode continuity8; default1 mandatory is separate. No external full game gate or adoption.')
    put(out/'plan.json',plan);return plan

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();assert out.parent==c.RAW and out.name.startswith('full-cache-peer-four-behavior-') and not out.exists()
    frozen=c.prospective();out.mkdir();put(out/'preparation.json',frozen)
    for mode in [4,1,3]:short(out/f'short{mode}',mode,frozen['inputSha256'])
    mandatory_common=c.module('cache_peer_behavior_mandatory_common',c.HERE/'mandatory/common.py')
    m=c.module('cache_peer_behavior_mandatory_prepare',c.HERE/'mandatory/prepare.py',mandatory_common);m.prepare(out/'mandatory',frozen['inputSha256'])
    put(out/'setup.json',dict(schema='rook2-full-cache-peer-four-behavior-setup-v1',rawRoot=str(out),preparation=c.bind(out/'preparation.json'),
        shortModes=[4,1,3],ordinaryLifetimes=106,mandatoryNativeLifetimes=frozen['mandatoryNativeLifetimes'],aggregateSeconds=4200,
        regular12DeferredSetup='Same frozen recipe runs only after successful short4; all setup time remains within outer4200s.',engineStartsByPreparation=0))
    print('behavior setup frozen; native starts0')
if __name__=='__main__':main()
