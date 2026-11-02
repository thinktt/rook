#!/usr/bin/python3
"""Freeze regular12 only after the same-image short stage passes; no engine runs."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
EXPERIMENT=HERE.parent
SMOKE=EXPERIMENT/'short'
EXP=EXPERIMENT.parent
CAPTURE=EXP/'c242-behavior-smoke/capture.mjs'
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
IDENTITY='2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9'
PROFILE='cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b'
IMAGE='/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01/rook2-pgo'
BASE=['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
HELPERS=[0,1,2,3,8,9,10,11,12,13]
def load(path):return json.loads(Path(path).read_text())
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def put(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--smoke-raw',required=True,type=Path)
    args=parser.parse_args();out=args.output.resolve();prior=args.smoke_raw.resolve()
    assert out.parent==prior.parent==Path('/home/legolas/rook2-experiments')
    assert out.name.startswith('tt-prefetch-behavior-regular12-') and not out.exists() and not out.is_symlink()
    assert prior.name.startswith('tt-prefetch-behavior-short-') and prior.is_dir()
    old=load(prior/'plan.json');outcome=load(prior/'lane-outcome.json')
    audit=load(prior/'independent-reconciliation.json')
    assert old['schema']=='rook2-tt-prefetch-behavior-short-v1' and old['image']==IMAGE
    assert old['imageSha256']==IDENTITY and old['threads']==3 and old['baseOptions']==BASE and old['profileSha256']==PROFILE
    assert outcome['complete'] and outcome['failure'] is None and outcome['deadlineSatisfied']
    assert outcome['allOwnedGroupsTerminal'] and outcome['housekeepingRestored']
    assert audit['verified'] and audit['nativeImageSha256']==IDENTITY and audit['nativeLifetimes']==21
    assert audit['nativeExit0']==13 and audit['nativeExpectedExit1']==8 and audit['fullyGatedSearchLifetimes']==10
    assert [r['name'] for r in outcome['stages']]==[*old['nativeStageOrder'],'independent']
    start=load(prior/'lane-start.json')
    assert start['planSha256']==sha(prior/'plan.json')
    for row in outcome['stages']:
        assert row==dict(name=row['name'],**load(prior/row['name']/'terminal.json'))
        assert row['returncode']==0 and row['cleanup'] is None
        assert row['startedMonotonicNs']<row['endedMonotonicNs']<=row['deadlineMonotonicNs']<=start['deadlineMonotonicNs']
    pins=dict(old['pins'])
    for path,digest in pins.items():assert sha(path)==digest,path
    extra=[p for p in EXPERIMENT.rglob('*') if p.is_file()]
    extra += [KIT/n for n in ['run.mjs','continuous.mjs','combine.mjs',
        'accepted-games-v1.json','continuous-switching-v1.json','README.md']]
    # Full first-stage raw bindings remain external, including failure/exit and
    # auditor terminal receipts. No c242 continuity report is substituted.
    extra += [p for p in prior.rglob('*') if p.is_file()]
    pins.update({str(p):sha(p) for p in extra})
    for path,digest in pins.items():assert sha(path)==digest,path
    fixture=load(KIT/'accepted-games-v1.json')
    assert len(fixture['games'])==12 and sum(len(g['plies']) for g in fixture['games'])==632
    continuity=prior/'continuous/report.json';report=load(continuity)
    launcher=old['launcherCommand']
    assert launcher==['/usr/bin/python3',str(SMOKE/'native_launch.py'),IMAGE,*BASE,'--']
    assert report['pass'] and report['command']==launcher
    assert report['fixtureSha256']==sha(KIT/'accepted-games-v1.json')
    assert report['comparatorSha256']==sha(KIT/'run.mjs') and old['capture']==str(CAPTURE)
    out.mkdir()
    for name in ['games','combine','independent']:(out/name).mkdir()
    for name in ['native','wire']:(out/'games'/name).mkdir()
    config=out/'games/tap-config.json'
    put(config,dict(rawRoot=str(out/'games/wire'),image=IMAGE,imageSha256=IDENTITY,
        supervisorSha256=pins[old['placementSupervisor']],
        expectedCalls=[launcher+['--diagnostic-seed-command'] for _ in range(12)],
        maxBytes=40*1024**2,threadBudget=3))
    pins[str(config)]=sha(config)
    stages=dict(games=['/usr/bin/node','--import',str(CAPTURE),str(KIT/'run.mjs'),
        '--report',str(out/'games/report.json'),'--',*launcher],
        combine=['/usr/bin/node',str(KIT/'combine.mjs'),'--report',str(out/'combine/report.json'),
            '--continuous',str(continuity),str(out/'games/report.json')],
        independent=['/usr/bin/python3',str(HERE/'reconcile.py'),str(out)])
    plan=dict(schema='rook2-tt-prefetch-behavior-regular12-v1',rawRoot=str(out),kit=str(KIT),
        image=IMAGE,imageSha256=IDENTITY,profileSha256=PROFILE,
        sourceCommit=old['sourceCommit'],repo=old['repo'],buildReceipt=old['buildReceipt'],
        threads=3,baseOptions=BASE,launcherCommand=launcher,capture=str(CAPTURE),
        placementSupervisor=old['placementSupervisor'],helperCpus=HELPERS,
        continuityReport=str(continuity),continuitySha256=sha(continuity),smokeRaw=str(prior),
        smokeOutcomeSha256=sha(prior/'lane-outcome.json'),smokeAuditSha256=sha(prior/'independent-reconciliation.json'),
        pins=pins,stages=stages,nativeStageOrder=['games'],selectedNativeLifetimes=12,
        selectedSearches=632,aggregateSeconds=1800,lifeSeconds=300,
        stageSeconds={'games':1620,'combine':20,'independent':120},
        memoryPerProcessBytes=8*1024**3,perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        performanceMeasurement=False,retries=0,mandatoryDiagnosticExecuted=False,
        broaderQualificationExecuted=False,qualification=False,
        scope='Local released regular12/632 plus original combine with this exact-image short-stage continuity8; no external full game gate, mandatory diagnostic, build, PGO, benchmark, promotion or gameplay qualification.')
    put(out/'plan.json',plan)
    print(json.dumps(dict(prepared=str(out/'plan.json'),nativeProcessesStarted=0),indent=2))

if __name__=='__main__':main()
