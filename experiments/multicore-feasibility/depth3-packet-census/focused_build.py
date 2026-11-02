#!/usr/bin/env python3
"""Narrow feature-build adapter; admit(directory) reads saved evidence only."""
import hashlib,importlib.util,json,os,re,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'beyond-two-census/build.py'
READY=Path('/home/legolas/rook2-experiments/workspaces/depth3-packet-census-20261102-02/source-ready.json')
READY_SHA='3037fadb3c0eafa3eca4c5e2df4b7f502f126685d66a8af9aff64b842ae96c1e'
FEATURE='depth3-packet-census'
H={0,1,2,3,8,9,10,11,12,13}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def snapshot(root):return {str(p.relative_to(root)):sha(p) for p in [root/'Cargo.toml',root/'Cargo.lock',*sorted((root/'src').rglob('*.rs'))]}
def source():
    assert sha(READY)==READY_SHA;r=read(READY)
    assert len(r['sourceBefore'])==70 and len(r['sourceAfter'])==72
    assert snapshot(Path(r['baselineRoot']))==r['sourceBefore'] and snapshot(Path(r['sourceRoot']))==r['sourceAfter']
    root=Path(r['sourceRoot']);assert sha(root/'source.patch')==r['sourcePatchSha256'] and sha(root/r['proofDocument'])==r['proofDocumentSha256']
    for name in ['baselinePreparation','scopeRepair']:assert sha(r[name]['path'])==r[name]['sha256']
    prior=r['priorSourceReady'];assert sha(prior['path'])==prior['sha256'] and sha(prior['sourcePatch'])==prior['sourcePatchSha256']
    old=read(prior['path']);assert snapshot(Path(old['sourceRoot']))==old['sourceAfter'];return r

def adapter():return dict(path=str(Path(__file__).resolve()),sha256=sha(__file__),original=str(OLD),originalSha256=sha(OLD),
    sourceReady=str(READY),sourceReadySha256=READY_SHA,feature=FEATURE,housekeeping=sorted(H),
    overrides=['FEATURE','HELPERS','DEFAULT_CRATE','baseline:source70/source72/proof/v1 identities'])
def baseline():
    r=source();return dict(sourceBefore=r['sourceBefore'],sourceAfter=r['sourceAfter'],sourceReadySha256=READY_SHA,
        sourcePatchSha256=r['sourcePatchSha256'],prior=r['priorSourceReady'],scopeRepair=r['scopeRepair'])
def loader():
    spec=importlib.util.spec_from_file_location('depth3_original_feature_builder',OLD);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.FEATURE=FEATURE;m.HELPERS=set(H);m.DEFAULT_CRATE=Path(source()['sourceRoot']);m.baseline=baseline;return m

def admit(directory):
    """No compiler/tool subprocess, mutations or live-engine probe."""
    directory=Path(directory);m=loader();r=m.admit(directory)
    assert r['feature_adapter']==adapter()
    assert r['sourceBefore']==source()['sourceAfter'] and r['features']==[FEATURE] and r['pgo']=='none'
    for name in ['src/lib.rs','src/bin/rook2.rs']:
        commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in (directory/'stderr').read_text().splitlines()
            if 'Running `' in line and '--crate-name rook2 ' in line]
        cmd=next(c for c in commands if name in c)
        cfg=[cmd[i+1] for i,x in enumerate(cmd) if x=='--cfg' and cmd[i+1].startswith('feature=')]
        assert cfg==['feature="'+FEATURE+'"'],(name,cfg)
    assert r['rustMinStack'] is None and r['buildAffinity']==sorted(H)
    return r

def main():
    assert 'RUST_MIN_STACK' not in os.environ
    m=loader();out=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    # The original recipe archives inputs, records actual verbose Cargo/rustc
    # flags/toolchain/config, hashes output, and never invokes an engine/Git.
    try:m.main()
    finally:
        path=out/'receipt.json'
        if path.exists():
            r=read(path);r.update(feature_adapter=adapter(),rustMinStack=None,buildAffinity=sorted(os.sched_getaffinity(0)))
            m.write(path,r)
    admit(out)
if __name__=='__main__':main()
