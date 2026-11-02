#!/usr/bin/python3
"""Freeze the exact-c242 local regular12 pre-gate; starts no engine."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
SMOKE=HERE.parent/'c242-behavior-smoke'
PRIOR=Path('/home/legolas/rook2-experiments/c242-behavior-smoke-20261101-01')
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
IDENTITY='c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
BASE=['--threads=3','--owner-local-inventory','--q-owner-local-inventory']
HELPERS=[0,1,2,3,8,9,10,11,12,13]
def load(path):return json.loads(Path(path).read_text())
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def put(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    out=parser.parse_args().output.resolve()
    assert out.parent==Path('/home/legolas/rook2-experiments')
    assert out.name.startswith('c242-regular12-') and not out.exists()
    old=load(PRIOR/'plan.json');closure=load(SMOKE/'closure.json')
    assert closure['complete'] and closure['exactImageSha256']==IDENTITY and closure['mode']==BASE
    assert old['imageSha256']==IDENTITY and old['threads']==3 and old['baseOptions']==BASE
    assert load(PRIOR/'lane-outcome.json')['complete'] and load(PRIOR/'independent-reconciliation.json')['verified']
    pins={**old['pins'],**closure['bindings']}
    for path,digest in pins.items():assert sha(path)==digest,path
    extra=[p for p in HERE.iterdir() if p.is_file()]
    extra += [SMOKE/'closure.json',KIT/'run.mjs',KIT/'continuous.mjs',KIT/'combine.mjs',
        KIT/'accepted-games-v1.json',KIT/'continuous-switching-v1.json',KIT/'README.md']
    extra += [p for p in (PRIOR/'continuous').rglob('*') if p.is_file()]
    pins.update({str(p):sha(p) for p in extra})
    for path,digest in pins.items():assert sha(path)==digest,path
    fixture=load(KIT/'accepted-games-v1.json')
    assert len(fixture['games'])==12 and sum(len(g['plies']) for g in fixture['games'])==632
    continuity=PRIOR/'continuous/report.json';report=load(continuity)
    launcher=old['launcherCommand']
    assert launcher==['/usr/bin/python3',str(SMOKE/'native_launch.py'),old['image'],*BASE,'--']
    assert report['pass'] and report['command']==launcher
    assert report['fixtureSha256']==sha(KIT/'accepted-games-v1.json')
    assert report['comparatorSha256']==sha(KIT/'run.mjs')
    out.mkdir()
    for name in ['games','combine','independent']:(out/name).mkdir()
    for name in ['native','wire']:(out/'games'/name).mkdir()
    config=out/'games/tap-config.json'
    put(config,dict(rawRoot=str(out/'games/wire'),image=old['image'],imageSha256=IDENTITY,
        supervisorSha256=pins[old['placementSupervisor']],
        expectedCalls=[launcher+['--diagnostic-seed-command'] for _ in range(12)],
        maxBytes=40*1024**2,threadBudget=3))
    pins[str(config)]=sha(config)
    stages=dict(games=['/usr/bin/node','--import',str(SMOKE/'capture.mjs'),str(KIT/'run.mjs'),
        '--report',str(out/'games/report.json'),'--',*launcher],
        combine=['/usr/bin/node',str(KIT/'combine.mjs'),'--report',str(out/'combine/report.json'),
            '--continuous',str(continuity),str(out/'games/report.json')],
        independent=['/usr/bin/python3',str(HERE/'reconcile.py'),str(out)])
    plan=dict(schema='rook2-c242-regular12-v1',rawRoot=str(out),kit=str(KIT),
        image=old['image'],imageSha256=IDENTITY,profileSha256=old['profileSha256'],
        sourceCommit=old['sourceCommit'],repo=old['repo'],buildReceipt=old['buildReceipt'],
        threads=3,baseOptions=BASE,launcherCommand=launcher,capture=str(SMOKE/'capture.mjs'),
        placementSupervisor=old['placementSupervisor'],helperCpus=HELPERS,
        continuityReport=str(continuity),continuitySha256=sha(continuity),
        smokeClosure=str(SMOKE/'closure.json'),smokeRaw=str(PRIOR),
        pins=pins,stages=stages,nativeStageOrder=['games'],selectedNativeLifetimes=12,
        selectedSearches=632,aggregateSeconds=1800,lifeSeconds=300,
        stageSeconds={'games':1620,'combine':20,'independent':120},
        memoryPerProcessBytes=8*1024**3,perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        performanceMeasurement=False,retries=0,
        scope='Local released regular12/632 pre-gate plus literal combine with saved same-image continuity8; no external full gate, build, PGO, benchmark or gameplay qualification.')
    put(out/'plan.json',plan)
    print(json.dumps(dict(prepared=str(out/'plan.json'),nativeProcessesStarted=0),indent=2))

if __name__=='__main__':main()
