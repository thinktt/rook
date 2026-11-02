#!/usr/bin/python3
"""Freeze a fresh exact-c242 short lane; preparation starts no native process."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
RAW=Path('/home/legolas/rook2-experiments/single-owner-own-pgo-20261028-01')
CRATE=Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
IMAGE=RAW/'rook2-pgo'
IDENTITY='c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
PROFILE='1a81bdacaeee3ac4b949cb495f8a99f0d68c96579cca4e7b807f83a501169910'
BASE=['--threads=3','--owner-local-inventory','--q-owner-local-inventory']
HELPERS=[0,1,2,3,8,9,10,11,12,13]
ACCOUNT=HERE.parent/'colors-three/account_threads.py'
OLD=HERE.parent/'configured-full-qualification/ordinary'

def load(path): return json.loads(Path(path).read_text())
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def put(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();out=args.output.resolve()
    assert out.parent==Path('/home/legolas/rook2-experiments')
    assert out.name.startswith('c242-behavior-smoke-') and not out.exists() and not out.is_symlink()
    build=load(RAW/'use-build/receipt.json')
    prep=load(HERE.parent/'single-owner-own-pgo/preparation.json')
    source=prep['candidateSource']
    assert len(source)==69 and source==build['source_sha256_before']==build['source_sha256_after']
    for name,digest in source.items():
        assert sha(CRATE/name)==sha(RAW/'use-build/source-before'/name)==digest,name
    assert sha(IMAGE)==build['binary_output']['sha256']==IDENTITY
    assert sha(RAW/'training/merged.profdata')==PROFILE
    closure=load(HERE.parent/'single-owner-own-pgo/closure.json')
    evidence=closure['fullTerminalAudit']
    assert closure['complete'] and sha(evidence['path'])==evidence['sha256']
    pins=[p for p in HERE.iterdir() if p.is_file()]
    pins += [KIT/n for n in ['run.mjs','continuous.mjs','seed-command-controls.mjs',
        'seed-persistence-controls.mjs','accepted-games-v1.json','continuous-switching-v1.json','README.md']]
    pins += [ROOT/'tools/check_live.py',ACCOUNT,HERE.parent/'coarse-pure-salvage/housekeeping.py',
        Path('/home/legolas/king-spec/conformance/fixtures/interrupted-sessions-v1.json'),
        RAW/'use-build/receipt.json',RAW/'training/merged.profdata',IMAGE,
        HERE.parent/'single-owner-own-pgo/preparation.json',HERE.parent/'single-owner-own-pgo/closure.json',
        Path(evidence['path']),Path('/usr/bin/python3'),Path('/usr/bin/node')]
    pins += [OLD/n for n in ['capture.mjs','native_launch.py','run_wire.py','wire_engine.py','run.py','reconcile.py']]
    pins += [CRATE/n for n in source]+[RAW/'use-build/source-before'/n for n in source]
    hashes={str(p):sha(p) for p in sorted(set(pins))}
    out.mkdir()
    launcher=['/usr/bin/python3',str(HERE/'native_launch.py'),str(IMAGE),*BASE,'--']
    counts={'continuous':1,'seed-command-controls':11,'seed-persistence-controls':1}
    stages={}
    for name,script in [('continuous','continuous.mjs'),('seed-command-controls','seed-command-controls.mjs'),
        ('seed-persistence-controls','seed-persistence-controls.mjs')]:
        d=out/name;d.mkdir();(d/'native').mkdir();(d/'wire').mkdir()
        command=['/usr/bin/node','--import',str(HERE/'capture.mjs'),str(KIT/script)]
        if name=='continuous':command += ['--report',str(d/'report.json')]
        stages[name]=[*command,'--',*launcher]
        calls=[launcher+([] if name=='seed-command-controls' and index==10
            else ['--diagnostic-seed-command']) for index in range(counts[name])]
        config=d/'tap-config.json'
        put(config,dict(rawRoot=str(d/'wire'),image=str(IMAGE),imageSha256=IDENTITY,
            supervisorSha256=hashes[str(ACCOUNT)],expectedCalls=calls,maxBytes=9*1024**2,threadBudget=3))
        hashes[str(config)]=sha(config)
    for name in ['wire','independent']:(out/name).mkdir()
    (out/'wire/native').mkdir()
    stages['wire']=['/usr/bin/python3',str(HERE/'run_wire.py'),str(out)]
    stages['independent']=['/usr/bin/python3',str(HERE/'reconcile.py'),str(out)]
    plan=dict(schema='rook2-c242-behavior-smoke-v1',repo=str(CRATE),kit=str(KIT),rawRoot=str(out),
        sourceCommit=prep['sourceCheckpoint'],engineSource=source,buildReceipt=str(RAW/'use-build/receipt.json'),
        image=str(IMAGE),imageSha256=IDENTITY,profileSha256=PROFILE,threads=3,baseOptions=BASE,
        launcherCommand=launcher,placementSupervisor=str(ACCOUNT),wireChecker=str(ROOT/'tools/check_live.py'),
        wireLauncher=str(HERE/'wire_engine.py'),wireFixture='/home/legolas/king-spec/conformance/fixtures/interrupted-sessions-v1.json',
        reusedEvidence=evidence,pins=hashes,tapCounts=counts,nativeStageOrder=[*counts,'wire'],stages=stages,
        selectedNativeLifetimes=21,gatedSearchLifetimes=10,noSearchSynchronousLifetimes=11,
        aggregateSeconds=900,stageSeconds={'continuous':300,'seed-command-controls':75,
            'seed-persistence-controls':120,'wire':300,'independent':90},
        helperCpus=HELPERS,startupPermittedCpus=[4,6,14],actualSearchCoordinatorCpus=[14],
        actualSearchHelperCpus=[6,4],quietSiblings=[15,7,5],memoryPerProcessBytes=8*1024**3,
        perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        originalLimitsPreserved=True,performanceMeasurement=False,retries=0,
        scope='Exact c242 mode3/both hooks: continuity8, seed11, persistence3, wire8/24 only; no games/combine, mandatory, build, timing or qualification claim.',
        adapterLimits='Search input gated after actual owner14/helper6,4 placement. Synchronous no-search seed input stays eager; actual/null snapshots do not prove pre-input placement or worker execution.')
    put(out/'plan.json',plan)
    print(json.dumps(dict(prepared=str(out/'plan.json'),nativeProcessesStarted=0,selectedNativeLifetimes=21),indent=2))

if __name__=='__main__':main()
