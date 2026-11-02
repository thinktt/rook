#!/usr/bin/python3
"""Reuse the no-Git generic census build recipe with no Cargo features and H8."""
import hashlib,importlib.util,os,shlex,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=HERE.parent/'beyond-two-census/build.py'
H={0,1,8,9,10,11,12,13}
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snapshot(root):
    paths=[root/'Cargo.toml',root/'Cargo.lock',*sorted(p for p in (root/'src').rglob('*') if p.is_file())]
    paths += [root/n for n in ['build.rs','rust-toolchain','rust-toolchain.toml'] if (root/n).is_file()]
    return {str(p.relative_to(root)):sha(p) for p in paths}
def adapter():return dict(path=str(Path(__file__).resolve()),sha256=sha(__file__),original=str(OLD),originalSha256=sha(OLD),
    housekeeping=sorted(H),overrides=['no Cargo features','HELPERS','DEFAULT_CRATE','baseline source/proof identities'])
def loader():
    import common as c
    text=OLD.read_text()
    replacements=[("assert 'feature=\"'+FEATURE+'\"' in command","assert not any(token.startswith('feature=') for token in command)"),
        ("receipt['features'] == [FEATURE]","receipt['features'] == []"),
        ("'--jobs', '4', '--features', FEATURE, '--target'","'--jobs', '4', '--target'"),
        ("complete=False, features=[FEATURE]","complete=False, features=[]")]
    for before,after in replacements:
        assert text.count(before)==1,before;text=text.replace(before,after)
    m=types.ModuleType('cache_peer_generic_build');m.__file__=str(OLD);exec(compile(text,str(OLD),'exec'),m.__dict__)
    m.HELPERS=set(H);m.DEFAULT_CRATE=c.SOURCE_ROOT
    m.baseline=lambda:dict(sourceReadySha256=c.READY_SHA,sourceBefore=c.source()['sourceBefore'],sourceAfter=c.source()['sourceAfter'])
    return m
def admit(directory):
    import common as c
    directory=Path(directory);m=loader();r=m.admit(directory)
    assert r['feature_adapter']==adapter() and r['sourceBefore']==c.source()['sourceAfter']
    assert r['features']==[] and r['pgo']=='none' and r['rustMinStack'] is None and r['buildAffinity']==sorted(H)
    prep=c.prospective();assert r['effectiveOptions']==prep['oldEffectiveOptions']
    for tool in ['rustc','cargo']:
        assert sha('/usr/bin/'+tool)==prep['oldToolchain'][tool+'_executable_sha256']
        assert r['toolchain'][tool]['stdout']==prep['oldToolchain'][tool]['stdout']
        assert r['toolchain'][tool]['stderr']==prep['oldToolchain'][tool]['stderr']
    commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in (directory/'stderr').read_text().splitlines()
        if 'Running `' in line and '--crate-name rook2 ' in line]
    for name in ['src/lib.rs','src/bin/rook2.rs']:
        matches=[cmd for cmd in commands if name in cmd];assert len(matches)==1
        assert not any(token.startswith('feature=') for token in matches[0])
    return r
def main():
    import common as c
    assert 'RUST_MIN_STACK' not in os.environ and sorted(os.sched_getaffinity(0))==sorted(H)
    m=loader();out=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    try:m.main()
    finally:
        path=out/'receipt.json'
        if path.exists():
            r=c.read(path);r.update(feature_adapter=adapter(),rustMinStack=None,buildAffinity=sorted(os.sched_getaffinity(0)));c.write(path,r)
    admit(out)
if __name__=='__main__':main()
