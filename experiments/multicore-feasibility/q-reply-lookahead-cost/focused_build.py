#!/usr/bin/python3
"""Narrow adapter of the saved generic census build; admit() is read-only."""
import hashlib,importlib.util,json,os,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'beyond-two-census/build.py'
READY=Path('/home/legolas/rook2-experiments/workspaces/q-reply-lookahead-cost-20261102-01/source-ready.json')
READY_SHA='fed3dd0f2f81cfee1d20efcd25e52729649c99b383b05eac9a2efa37cc5eb7a6'
FEATURE='q-reply-lookahead-cost'
H={0,1,2,3,8,9,10,11,12,13}
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):return json.loads(Path(path).read_text())
def snapshot(root):return {str(p.relative_to(root)):sha(p) for p in [root/'Cargo.toml',root/'Cargo.lock',*sorted((root/'src').rglob('*.rs'))]}
def source():
    assert sha(READY)==READY_SHA;r=read(READY)
    assert r['schema']=='rook2-q-reply-lookahead-cost-source-ready-v1' and r['feature']==FEATURE
    assert len(r['sourceBefore'])==71 and len(r['sourceAfter'])==73
    assert snapshot(Path(r['baselineRoot']))==r['sourceBefore'] and snapshot(Path(r['sourceRoot']))==r['sourceAfter']
    for binding in bindings(r):assert sha(binding['path'])==binding['sha256']
    checker=read(r['baselineSourceReady']['path'])
    assert checker['sourceRoot']==r['baselineRoot'] and checker['sourceAfter']==r['sourceBefore']
    assert r['caps']==dict(reservations=1,targetIndices=1,stateBytes=4096,reportBytes=16384,epochsPerReport=1,eventCatalogs=0,speculativePositions=0)
    assert r['sampling']['stride']==32 and r['sampling']['first31Unsampled'] is True
    assert r['sampling']['jointShape']==[3,8,8] and r['sampling']['nsUpperExclusiveFirst7']==[64,128,256,512,1024,4096,16384]
    assert r['planned']['options']==['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
    assert r['focused']['expectedCount']==len(r['focused']['expectedTests'])==5
    assert r['ttFocused']['expectedCount']==len(r['ttFocused']['expectedTests'])==7
    assert r['checkerContext']['entryCopyOrBorrowStacked'] is False
    return r
def bindings(value):
    """The manifest's explicit immutable file references, including provenance."""
    if isinstance(value,dict):
        if set(value)=={'path','sha256'}:yield value
        else:
            for child in value.values():yield from bindings(child)
    elif isinstance(value,list):
        for child in value:yield from bindings(child)
def adapter():return dict(path=str(Path(__file__).resolve()),sha256=sha(__file__),original=str(OLD),originalSha256=sha(OLD),
    sourceReady=str(READY),sourceReadySha256=READY_SHA,feature=FEATURE,housekeeping=sorted(H),
    overrides=['FEATURE','HELPERS','DEFAULT_CRATE','baseline:checker71/cost73/patch/proof/plan identities'])
def baseline():
    r=source();return dict(sourceBefore=r['sourceBefore'],sourceAfter=r['sourceAfter'],sourceReadySha256=READY_SHA,
        sourcePatch=r['sourcePatch'],baselineSourceReady=r['baselineSourceReady'],proof=r['proofDocument'],plan=r['plan'])
def loader():
    spec=importlib.util.spec_from_file_location('q_reply_original_feature_build',OLD);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.FEATURE=FEATURE;m.HELPERS=set(H);m.DEFAULT_CRATE=Path(source()['sourceRoot']);m.baseline=baseline;return m
def admit(directory):
    """Validate saved source/archive/toolchain/image; no subprocess or mutation."""
    directory=Path(directory);m=loader();r=m.admit(directory)
    assert r['feature_adapter']==adapter() and r['sourceBefore']==source()['sourceAfter']
    assert r['features']==[FEATURE] and r['pgo']=='none'
    commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in (directory/'stderr').read_text().splitlines()
        if 'Running `' in line and '--crate-name rook2 ' in line]
    for name in ['src/lib.rs','src/bin/rook2.rs']:
        matches=[c for c in commands if name in c];assert len(matches)==1;cmd=matches[0]
        cfg=[cmd[i+1] for i,x in enumerate(cmd) if x=='--cfg' and cmd[i+1].startswith('feature=')]
        assert cfg==['feature="'+FEATURE+'"'],(name,cfg)
    assert r['rustMinStack'] is None and r['buildAffinity']==sorted(H)
    return r
def main():
    assert 'RUST_MIN_STACK' not in os.environ
    m=loader();out=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    try:m.main()
    finally:
        path=out/'receipt.json'
        if path.exists():
            r=read(path);r.update(feature_adapter=adapter(),rustMinStack=None,buildAffinity=sorted(os.sched_getaffinity(0)));m.write(path,r)
    admit(out)
if __name__=='__main__':main()
