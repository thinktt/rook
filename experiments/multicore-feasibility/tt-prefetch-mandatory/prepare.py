#!/usr/bin/python3
"""Prepare a fresh external source70 diagnostic companion lane; no native startup."""
import argparse
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode=True
from common import (HERE,ROOT,SPEC,HELPERS,HOUSEKEEPING,RAW,CRATE,IMAGE,IMAGE_SHA,PROFILE_SHA,
    OLD,ADAPTER_PLAN,CAPTURE,sha,read,put,inventory,adapter_source,reused_evidence,verify)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    out=parser.parse_args().output.resolve()
    assert out.parent==Path('/home/legolas/rook2-experiments')
    assert out.name.startswith('tt-prefetch-mandatory-') and not out.exists() and not out.is_symlink()
    build_path=RAW/'use-build/receipt.json';build=read(build_path);source=build['source_sha256_before']
    assert source==build['source_sha256_after'] and len(source)==70 and build['source_identity_unchanged']
    assert build['pgo']['mode']=='profile-use' and build['binary_output']['sha256']==sha(IMAGE)==IMAGE_SHA
    assert sha(RAW/'training/merged.profdata')==PROFILE_SHA
    for tool in ['rustc','cargo']:
        assert sha(Path('/usr/bin')/tool)==build['toolchain'][tool+'_executable_sha256']
    archive=build_path.parent/'source-before'
    for name,digest in source.items():assert sha(archive/name)==sha(CRATE/name)==digest,name
    diagnostic=adapter_source();reused=reused_evidence(source);selected=inventory()
    out.mkdir();worktree=out/'source';worktree.mkdir()
    for root,mapping in [(archive,source),(ROOT,diagnostic)]:
        for name in mapping:
            target=worktree/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/name,target)
    put(out/'selection.json',selected)
    image=out/'diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag'
    launcher=['/usr/bin/python3',str(HERE/'native_launch.py'),str(image),'--']
    command=['/usr/bin/node','--import',str(CAPTURE),str(SPEC/'run.mjs')]
    for row in selected['files']:command += ['--fixtures',row['path']]
    command += ['--',*launcher]
    stages=dict(diagnostic_build=dict(argv=['/usr/bin/cargo','build','--offline','--locked','--release',
        '--target','x86_64-unknown-linux-gnu','--jobs','4','--message-format=json',
        '--manifest-path',str(worktree/'diagnostic/Cargo.toml'),'--target-dir',str(out/'diagnostic-target'),
        '--bin','rook2-diag'],maximumSeconds=300),
        fixtures=dict(argv=command,maximumSeconds=1200),
        independent=dict(argv=['/usr/bin/node',str(HERE/'reconcile.mjs'),str(out)],maximumSeconds=120))
    for stage in stages.values():stage.update(cwd=str(worktree),expectedExit=0)
    for name in stages:(out/name).mkdir()
    (out/'fixtures/native').mkdir();(out/'fixtures/wire').mkdir()
    config=out/'fixtures/tap-config.json'
    put(config,dict(image=str(image),rawRoot=str(out/'fixtures/wire'),
        expectedCalls=[launcher for _ in range(selected['mandatoryCases'])],maxBytes=1024*1024))
    environment=dict(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',RUSTC='/usr/bin/rustc',
        RUSTC_WRAPPER='',RUSTC_WORKSPACE_WRAPPER='',RUSTFLAGS='-C target-cpu=x86-64',
        CARGO_ENCODED_RUSTFLAGS='-C\x1ftarget-cpu=x86-64',CARGO_NET_OFFLINE='true',CARGO_BUILD_JOBS='4',CARGO_INCREMENTAL='0')
    pins=[p for p in HERE.iterdir() if p.is_file()]
    pins += [OLD/'prepare.py',OLD/'run_lane.py',OLD/'reconcile.mjs',ADAPTER_PLAN,CAPTURE,
        ROOT/'experiments/first-main-cutoff-correction/native_launch.py',HOUSEKEEPING,
        SPEC/'run.mjs',SPEC/'README.md',SPEC.parent/'spec/README.md',
        build_path,IMAGE,RAW/'training/merged.profdata',HERE.parent/'tt-prefetch/source.patch',
        out/'selection.json',config,Path('/usr/bin/cargo'),Path('/usr/bin/rustc'),Path('/usr/bin/python3'),Path('/usr/bin/node')]
    pins += [archive/n for n in source]+[CRATE/n for n in source]+[ROOT/n for n in diagnostic]
    pins += [Path(row['path']) for row in selected['files']+selected['excludedOptionalFiles']]
    pins += [Path(reused['ttControls']['path']),Path(reused['ttControls']['preparation'])]
    for row in reused['ttControls']['rows']:pins += [Path(row['stdout']),Path(row['stderr'])]
    pins += [Path(reused[k]['path']) for k in ['ordinaryBehavior','originalReplayEvidence']]
    plan=dict(schema='rook2-tt-prefetch-mandatory-v1',rawRoot=str(out),sourceCommit='19a1c1b83f6875064afc0b1677cb0c3e6d5bf303',
        repo=str(CRATE),worktree=str(worktree),engineArchive=str(archive),engineSource=source,
        adapterRoot=str(ROOT),diagnosticSource=diagnostic,ordinaryImage=str(IMAGE),ordinarySha256=IMAGE_SHA,
        ordinaryProfileSha256=PROFILE_SHA,ordinaryBuildReceipt=str(build_path),diagnosticImage=str(image),
        diagnosticMode='default requested1/configured1; inventory and TT-prefetch options remain off; no adapter helper configuration',
        launcherCommand=launcher,helperCpus=HELPERS,diagnosticCpu=14,quietSiblings=[5,7,15],
        environment=environment,pins={str(p):sha(p) for p in sorted(set(pins))},stages=stages,
        selection=str(out/'selection.json'),reusedEvidence=reused,aggregateSeconds=1800,
        limits=dict(stageOutputBytes=512*1024**2,addressSpaceBytes=8*1024**3),
        ordinaryImageRebuilt=False,freshUnitTestsSelected=False,optionalOperationsSelected=False,
        productionReviewCompleted=False,externalGateSelected=False,performanceMeasurement=False,retries=0,
        scope='One generic source70 companion build and one115-file/7673-case mandatory default1 pass. No ordinary rebuild or option-on/mode3 component claim; no production review, external gate, promotion or qualification.')
    verify(plan);put(out/'plan.json',plan)
    print(f'Prepared source only:115 mandatory files/7673 cases/117 operations; native starts0; ordinary rebuilds0')

if __name__=='__main__':main()
