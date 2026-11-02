#!/usr/bin/python3
"""Freeze the reviewed exact-image short stage; starts no native process."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
EXPERIMENT=HERE.parent
EXP=EXPERIMENT.parent
ROOT=EXP.parents[1]
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01')
CRATE=Path('/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01')
IMAGE=RAW/'rook2-pgo'
IDENTITY='2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9'
PROFILE='cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b'
TERMINAL=Path('/home/legolas/rook2-experiments/tt-prefetch-repeat-20261101-01/terminal-audit.json')
TERMINAL_SHA='d5183dd9a235d68527e832cef8fe9ce6300ee6c47491d0c9643e344aada199fc'
SAVED=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-saved-audit-20261101-02')
SAVED_SHA='80859994d751d33a3160c1ff6989ca15d7e7db405e72c29bece6f601733d4f98'
BASE=['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
HELPERS=[0,1,2,3,8,9,10,11,12,13]
ACCOUNT=EXP/'colors-three/account_threads.py'
SMOKE=EXP/'c242-behavior-smoke'
CAPTURE=SMOKE/'capture.mjs'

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
    assert out.name.startswith('tt-prefetch-behavior-short-') and not out.exists() and not out.is_symlink()
    build=load(RAW/'use-build/receipt.json')
    prep=load(EXP/'tt-prefetch-own-pgo/preparation.json')
    assert sha(SAVED/'result.json')==SAVED_SHA and sha(TERMINAL)==TERMINAL_SHA
    saved=load(SAVED/'result.json');receipt=load(SAVED/'receipt.json');terminal=load(TERMINAL)
    assert saved['complete'] and receipt['complete'] and receipt['failure'] is None
    assert receipt['resultSha256']==SAVED_SHA and terminal['complete'] and not terminal['duringPipeline']
    # Preserve the original PGO audit failure and its passing saved-data repair.
    original=load(RAW/'pipeline.json')
    assert original['complete'] is False and original['failure']=="AssertionError(('comparison-audit', 1))"
    assert saved['originalPipelineComplete'] is False and saved['originalAuditExit']==1
    assert saved['originalAuditFailure']=="KeyError('dispatches')"
    for path,digest in saved['rawSha256'].items():assert sha(path)==digest,path
    for path,digest in receipt['inputSha256'].items():assert sha(path)==digest,path
    source=prep['candidateSource']
    assert len(source)==70 and source==saved['source']==build['source_sha256_before']==build['source_sha256_after']
    for name,digest in source.items():
        assert sha(CRATE/name)==sha(RAW/'use-build/source-before'/name)==digest,name
    assert sha(IMAGE)==build['binary_output']['sha256']==IDENTITY
    assert sha(RAW/'training/merged.profdata')==PROFILE==saved['profileSha256']
    assert build['pgo']['mode']=='profile-use' and build['pgo']['inputs_unchanged']
    assert build['pgo']['input_sha256_before']==build['pgo']['input_sha256_after']
    assert build['pgo']['input_sha256_before'][str(RAW/'training/merged.profdata')]==PROFILE
    pins=[p for p in EXPERIMENT.rglob('*') if p.is_file()]
    pins += [KIT/n for n in ['run.mjs','continuous.mjs','seed-command-controls.mjs',
        'seed-persistence-controls.mjs','accepted-games-v1.json','continuous-switching-v1.json','README.md']]
    pins += [ROOT/'tools/check_live.py',ACCOUNT,CAPTURE,EXP/'coarse-pure-salvage/housekeeping.py',
        Path('/home/legolas/king-spec/conformance/fixtures/interrupted-sessions-v1.json'),
        RAW/'use-build/receipt.json',RAW/'training/merged.profdata',IMAGE,RAW/'pipeline.json',
        EXP/'tt-prefetch-own-pgo/preparation.json',EXP/'tt-prefetch/source.patch',
        SAVED/'result.json',SAVED/'receipt.json',TERMINAL,Path('/usr/bin/python3'),Path('/usr/bin/node')]
    pins += [SMOKE/n for n in ['native_launch.py','run_wire.py','wire_engine.py','run.py','reconcile.py','prepare.py']]
    pins += [CRATE/n for n in source]+[RAW/'use-build/source-before'/n for n in source]
    hashes={str(p):sha(p) for p in sorted(set(pins))}
    out.mkdir()
    launcher=['/usr/bin/python3',str(HERE/'native_launch.py'),str(IMAGE),*BASE,'--']
    counts={'continuous':1,'seed-command-controls':11,'seed-persistence-controls':1}
    stages={}
    for name,script in [('continuous','continuous.mjs'),('seed-command-controls','seed-command-controls.mjs'),
        ('seed-persistence-controls','seed-persistence-controls.mjs')]:
        d=out/name;d.mkdir();(d/'native').mkdir();(d/'wire').mkdir()
        command=['/usr/bin/node','--import',str(CAPTURE),str(KIT/script)]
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
    evidence=dict(path=str(TERMINAL),sha256=TERMINAL_SHA)
    plan=dict(schema='rook2-tt-prefetch-behavior-short-v1',repo=str(CRATE),kit=str(KIT),rawRoot=str(out),
        sourceCommit=prep['sourceCheckpoint'],engineSource=source,buildReceipt=str(RAW/'use-build/receipt.json'),
        image=str(IMAGE),imageSha256=IDENTITY,profileSha256=PROFILE,threads=3,baseOptions=BASE,
        launcherCommand=launcher,capture=str(CAPTURE),placementSupervisor=str(ACCOUNT),wireChecker=str(ROOT/'tools/check_live.py'),
        wireLauncher=str(HERE/'wire_engine.py'),wireFixture='/home/legolas/king-spec/conformance/fixtures/interrupted-sessions-v1.json',
        reusedEvidence=evidence,priorSavedAudit=dict(path=str(SAVED/'result.json'),sha256=SAVED_SHA),
        originalPgoAuditFailurePreserved=True,pins=hashes,tapCounts=counts,nativeStageOrder=[*counts,'wire'],stages=stages,
        selectedNativeLifetimes=21,gatedSearchLifetimes=10,noSearchSynchronousLifetimes=11,
        aggregateSeconds=900,stageSeconds={'continuous':300,'seed-command-controls':75,
            'seed-persistence-controls':120,'wire':300,'independent':90},
        helperCpus=HELPERS,startupPermittedCpus=[4,6,14],actualSearchCoordinatorCpus=[14],
        actualSearchHelperCpus=[6,4],quietSiblings=[15,7,5],memoryPerProcessBytes=8*1024**3,
        perFileBytes=256*1024**2,retainedStreamBytes=512*1024**2,
        originalLimitsPreserved=True,performanceMeasurement=False,retries=0,
        mandatoryDiagnosticExecuted=False,broaderQualificationExecuted=False,qualification=False,
        scope='Exact provisional TT-prefetch image mode3/both inventory hooks/prefetch: continuity8, seed11, persistence3, wire8/24 only; no build, timing, mandatory, promotion or qualification.',
        adapterLimits='Search input gated after actual owner14/helper6,4 placement. Synchronous no-search seed input stays eager; actual/null snapshots do not prove pre-input placement or worker execution.')
    put(out/'plan.json',plan)
    print(json.dumps(dict(prepared=str(out/'plan.json'),nativeProcessesStarted=0,selectedNativeLifetimes=21),indent=2))

if __name__=='__main__':main()
