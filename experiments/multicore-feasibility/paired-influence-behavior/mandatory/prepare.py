"""Future-call-only source setup for the same-source default1 companion lane."""
import shutil
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from common import HERE, c, HELPERS, read, put, sha, verify


def prepare(out, pins):
    """Called by the released outer pipeline, never at module import/freeze review."""
    out=Path(out).resolve()
    assert out.is_relative_to(c.RAW) and not out.exists()
    pins=dict(pins)
    for path,digest in pins.items(): assert sha(path)==digest,path
    assert pins[str(c.READY)]==c.READY_SHA and pins[str(c.IMAGE)]==c.IMAGE_SHA
    source=read(c.READY)['sourceAfter']; diagnostic=c.diagnostic(); reused=c.focused(); selected=c.inventory()
    assert len(source)==76 and len(diagnostic)==43
    for name,digest in source.items(): assert pins[str(c.SOURCE_ROOT/name)]==digest
    for name,digest in diagnostic.items(): assert pins[str(c.ROOT/name)]==digest
    skip=[name for row in reused if row['kind']=='library' for name in row['tests']]
    assert len(skip)==len(set(skip))==6 and sum(len(row['tests']) for row in reused)==6
    assert sorted(len(row['tests']) for row in reused if row['features'])==[]
    log=c.LIB_LOG.read_text()
    compile_lines=[line for line in log.splitlines() if 'Running `' in line and '--crate-name rook2 ' in line and ' --test ' in line]
    assert len(compile_lines)==1 and '--cfg ' not in compile_lines[0]
    assert f'Compiling rook2 v0.1.0 ({c.SOURCE_ROOT})' in log and str(c.LIB) in log
    assert pins[str(c.LIB)]==sha(c.LIB) and pins[str(c.LIB_LOG)]==sha(c.LIB_LOG)
    out.mkdir(); worktree=out/'source'; worktree.mkdir()
    for root,mapping in [(c.SOURCE_ROOT,source),(c.ROOT,diagnostic)]:
        for name,digest in mapping.items():
            destination=worktree/name; destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(root/name,destination); assert sha(destination)==digest
    put(out/'selection.json',selected)
    pins[str(out/'selection.json')]=sha(out/'selection.json')
    image=out/'diagnostic-target/x86_64-unknown-linux-gnu/release/rook2-diag'
    launcher=['/usr/bin/python3',str(HERE/'native_launch.py'),str(image),'--']
    target=['--target','x86_64-unknown-linux-gnu','--jobs','4','--message-format=json']
    test_tail=['--','--test-threads=4']; cargo=['/usr/bin/cargo']
    fixture=['/usr/bin/node','--import',str(c.ROOT/'experiments/first-main-cutoff-correction/capture.mjs'),str(c.SPEC/'run.mjs')]
    for row in selected['files']: fixture+=['--fixtures',row['path']]
    fixture+=['--',*launcher]
    stages=dict(
        library_list=dict(argv=[str(c.LIB),'--list','--format','terse'],maximumSeconds=30),
        library_complement=dict(argv=[str(c.LIB),'--test-threads=4',*sum((['--skip',name] for name in skip),[])],maximumSeconds=300),
        diagnostic_build=dict(argv=cargo+['build','--offline','--locked','--release',*target,'--manifest-path',str(worktree/'diagnostic/Cargo.toml'),'--target-dir',str(out/'diagnostic-target'),'--bin','rook2-diag'],maximumSeconds=300),
        diagnostic_tests=dict(argv=cargo+['test','--offline','--locked',*target,'--manifest-path',str(worktree/'diagnostic/Cargo.toml'),'--target-dir',str(out/'diagnostic-target'),'--bin','rook2-diag',*test_tail],maximumSeconds=300),
        development_tests=dict(argv=cargo+['test','--offline','--locked',*target,'--manifest-path',str(worktree/'Cargo.toml'),'--target-dir',str(out/'development-target'),'--bin','rook2-dev',*test_tail],maximumSeconds=300),
        fixtures=dict(argv=fixture,maximumSeconds=1200),
        independent=dict(argv=['/usr/bin/node',str(HERE/'reconcile.mjs'),str(out)],maximumSeconds=120))
    for stage in stages.values(): stage.update(cwd=str(worktree),expectedExit=0)
    env=dict(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',RUSTC='/usr/bin/rustc',RUSTC_WRAPPER='',RUSTC_WORKSPACE_WRAPPER='',RUSTFLAGS='-C target-cpu=x86-64',CARGO_ENCODED_RUSTFLAGS='-C\x1ftarget-cpu=x86-64',CARGO_NET_OFFLINE='true',CARGO_BUILD_JOBS='4',CARGO_INCREMENTAL='0')
    plan=dict(schema='rook2-configured-full-mandatory-v1',sourceCommit='source-ready:'+c.READY_SHA,
        sourceReady=dict(path=str(c.READY),sha256=c.READY_SHA),repo=str(c.SOURCE_ROOT),diagnosticRepo=str(c.ROOT),
        worktree=str(worktree),engineArchive=str(c.SOURCE_ROOT),engineSource=source,diagnosticSource=diagnostic,
        ordinaryImage=str(c.IMAGE),ordinarySha256=c.IMAGE_SHA,diagnosticImage=str(image),
        diagnosticMode='default requested1/configured1; no adapter helper configuration; distinct companion artifact',
        launcherCommand=launcher,helperCpus=HELPERS,diagnosticCpu=14,quietSiblings=[3,5,7,15],
        environment=env,pins=pins,stages=stages,reusedFocused=reused,skippedLibraryTests=skip,
        libraryExecutable=dict(path=str(c.LIB),sha256=sha(c.LIB),provenance='Retained paired default test ELF; exact source76 manifest, pinned Cargo --test/no-feature compile log and focused receipts; no ordinary rebuild'),
        priorComponentEvidence=c.component_evidence(),
        libraryEffectiveSource=dict(sourceRoot=str(c.SOURCE_ROOT),sourceReadySha256=c.READY_SHA,sourceFiles=76,defaultFeatures=[],compileLog=str(c.LIB_LOG),compileLogSha256=sha(c.LIB_LOG)),
        allowedIgnoredLibraryTests=c.IGNORED,selection=str(out/'selection.json'),aggregateSeconds=1800,
        limits=dict(stageOutputBytes=512*1024**2,addressSpaceBytes=8*1024**3),
        scope='One current mandatory default1 pass; same source76 distinct diagnostic43 companion, default library complement skipping only6 paired default controls; prior38 are separate component evidence. No ordinary rebuild, training, retry or mode4 mandatory claim.')
    verify(plan);put(out/'plan.json',plan)
    for name in stages: (out/name).mkdir()
    (out/'fixtures/native').mkdir();(out/'fixtures/wire').mkdir()
    put(out/'fixtures/tap-config.json',dict(image=str(image),rawRoot=str(out/'fixtures/wire'),expectedCalls=[launcher for _ in range(selected['mandatoryCases'])],maxBytes=1024*1024))
    return plan
