"""Fixed generic cache-peer screen; imports start no native work."""
import ast,importlib.util,os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
H=[0,1,8,9,10,11,12,13]
CASES=['profile-35','profile-08','profile-43']
NAMES=['old1','old3','new1','new3','new4']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
LIMITS=dict(pipelineSeconds=900,stageSeconds=180,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,idleNs=250000000)
METRICS=['searchWallNs','wholeCpuSeconds','wholeWallNs','nonSearchWallNs','rssKiB']
SOURCE_ROOT=RAW/'workspaces/full-cache-peer-four-20261102-01'
READY=SOURCE_ROOT/'source-ready.json'
READY_SHA='bb4f9a56cb9563069451678e3002e683f406048de8bbc732323bbb13a9679fa3'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
shared=load('cache_peer_saved_entry_screen',FEAS/'q-entry-position-borrow-screen/screen_common.py')
sha,read,write=shared.sha,shared.read,shared.write
OLD=shared.CANDIDATE
OLD_SHA=shared.CANDIDATE_SHA
OLD_READY=shared.CANDIDATE_READY
OLD_READY_SHA=shared.CANDIDATE_READY_SHA
ACCOUNT=HERE/'collect.py'
GATE=TAP=HERE/'placement_gate.mjs'
SPEC=shared.SPEC
import collect as roles
# Reuse the reviewed role-aware native/raw auditors with this lane's exact roles.
_saved_account=sys.modules.get('account_threads');_saved_path=list(sys.path)
try:
    sys.modules['account_threads']=roles;sys.path.insert(0,str(FEAS/'four-thread-placement'))
    four=load('cache_peer_saved_four_audit',FEAS/'four-thread-placement/audit.py')
finally:
    sys.path[:]=_saved_path
    if _saved_account is None:sys.modules.pop('account_threads',None)
    else:sys.modules['account_threads']=_saved_account
epoch=four.base
epoch.HELPERS=set(H);epoch.ACCOUNT=ACCOUNT;epoch.GATE=GATE
# Keep the original idle-gate attribution check, naming its actual new file.
_placement_text=Path(four.BASE).read_text()
_placement_node=next(n for n in ast.parse(_placement_text).body if isinstance(n,ast.FunctionDef) and n.name=='audit_placement')
_placement_node=four.NamedChecks('ready').visit(_placement_node)
_placement_body=ast.unparse(ast.fix_missing_locations(_placement_node))
assert _placement_body.count("HERE / 'collect.py'")==1
epoch.IDLE_GATE=HERE/'life.py'
exec(compile(_placement_body.replace("HERE / 'collect.py'",'IDLE_GATE'),str(four.BASE),'exec'),epoch.__dict__)
native_receipt,audit_placement=epoch.native_receipt,epoch.audit_placement
audit=epoch.audit
audit.ACCOUNT=ACCOUNT;audit.native_receipt=native_receipt;audit.TAP=TAP
_text=Path(audit.__file__).read_text()
_node=next(n for n in ast.parse(_text).body if isinstance(n,ast.FunctionDef) and n.name=='lifetime')
_body=ast.get_source_segment(_text,_node)
assert _body.count("str(ROOT/'tools/tap_wire.mjs')")==1
exec(compile(_body.replace("str(ROOT/'tools/tap_wire.mjs')",'str(TAP)'),str(audit.__file__),'exec'),audit.__dict__)
housekeeping=shared.housekeeping
ownership=load('cache_peer_saved_ownership',FEAS/'four-thread-placement/ownership.py')
SingleLifeOwner=ownership.SingleLifeOwner
import focused_build as build
def schedule():
    rows=[]
    for repeat in range(4):
        for i,case in enumerate(CASES):
            rotation=(i+repeat)%5
            for slot in range(5):rows.append(dict(ordinal=len(rows),case=case,variant=NAMES[(slot+rotation)%5],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(rows)==60 and sum(r['warmup'] for r in rows)==15
    for case in CASES:
        for name in NAMES:
            selected=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in selected]==[1,2,3] and len({r['slot'] for r in selected})==3
    return rows
def name_of(row):return shared.name_of(row)
def variants(image,digest):
    return {name:dict(path=str(OLD if name.startswith('old') else image),sha256=OLD_SHA if name.startswith('old') else digest,
        budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS],report=True) for name in NAMES}
def bindings(v):
    if isinstance(v,dict):
        if {'path','sha256'}<=set(v):yield v
        for child in v.values():yield from bindings(child)
    elif isinstance(v,list):
        for child in v:yield from bindings(child)
def source():
    assert len(READY_SHA)==64 and sha(READY)==READY_SHA,'source proof/hash not reviewed yet'
    r=read(READY);assert Path(r['sourceRoot'])==SOURCE_ROOT
    assert r['schema']=='rook2-full-cache-peer-four-source-ready-v1' and sha(HERE/'source-ready.json')==READY_SHA
    assert r['sourceFileCounts']=={'before':71,'after':75} and len(r['sourceBefore'])==71 and len(r['sourceAfter'])==75
    assert r['sourceBefore']['src/colors_worker.rs']==r['sourceAfter']['src/colors_worker.rs']
    assert r['sourceBefore']['Cargo.toml']==r['sourceAfter']['Cargo.toml']
    assert r['inventoryReadiness']=='COLOR_PAIR_ONLY' and r['completionAuthority']=='ALL_THREE_DONE_OR_ALL_THREE_REAL_RETIREMENTS'
    assert r['nativeThreadNames']==['rook2-eval-white','rook2-eval-black','rook2-eval-pawn']
    assert build.snapshot(SOURCE_ROOT)==r['sourceAfter']
    assert sha(OLD_READY)==OLD_READY_SHA and sha(OLD)==OLD_SHA
    old=read(OLD_READY);assert r['sourceBefore']==old['sourceAfter']
    assert build.snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    for b in bindings(r):assert sha(b['path'])==b['sha256']
    groups=r['focusedGroups'];assert groups and len({g['name'] for g in groups})==len(groups)
    for g in groups:
        assert set(g)=={'name','selector','features','expectedTests'} and g['expectedTests']
        assert len(g['expectedTests'])==len(set(g['expectedTests']))
        assert g['features'] in [[],['branch-transactions'],['child-preparation']]
    assert sum(len(g['expectedTests']) for g in groups)==r['focusedExecutionCount']==38
    return r
def colors_report(path,budget,idle=False):
    r=epoch.colors_report(path,3 if budget==4 else budget,idle)
    if budget==4:
        extra=r['cachePeerFour']
        assert set(extra)=={'enabled','joined','requestEpoch','doneEpochs','actualReaderCount','cacheRecovered'}
        assert extra['enabled'] is True and extra['joined'] is True and extra['cacheRecovered'] is True
        assert type(extra['actualReaderCount']) is int and extra['actualReaderCount']==3
        n=extra['requestEpoch'];assert type(n) is int and 0<=n<2**64
        assert type(extra['doneEpochs']) is list and len(extra['doneEpochs'])==3
        assert all(type(x) is int and x==n for x in extra['doneEpochs'])
        assert n==0 if idle else n>0
    else:assert 'cachePeerFour' not in r
    return r
def readiness(directory,row,budget,idle=False):
    r=colors_report(directory/'colors.json',budget,idle)
    assert row==dict(path=str(directory/'colors.json'),sha256=sha(directory/'colors.json'),report=r)
    four.observer.readiness(directory,row,3 if budget==4 else budget,True,idle)
    return r
def supervisor(image,budget,directory,options):
    return ['/usr/bin/python3',str(ACCOUNT),'--engine',str(image),'--record',str(directory/'native.json'),'--known-single-process','--thread-budget',str(budget),*options]
epoch.supervisor=supervisor
def code_paths():
    names=['execution-plan.md','common.py','pipeline.py','focused_build.py','collect.py','life.py','audit.py','placement_gate.mjs','safe_import.py']
    return sorted(set(shared.code_paths()+four.code_paths()+[HERE/n for n in names]+[build.OLD,ROOT/'tools/tap_wire.mjs',Path('/usr/bin/cargo'),Path('/usr/bin/rustc')]))
def prospective():
    ready=source();paths=code_paths()+[READY,HERE/'source-ready.json',OLD_READY,OLD]
    old=read(OLD_READY);old_evidence,more=shared.candidate_evidence(old);paths+=more
    receipt,options=shared.old.admit_image(OLD,OLD.parent/'candidate-build',Path(old['sourceRoot']),old['sourceAfter'])
    paths += [OLD.parent/'candidate-build'/name for name in ['receipt.json','build.stdout','build.stderr']]
    paths += [Path(r['path']) for r in bindings(ready)]
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    for parent in [SOURCE_ROOT,*SOURCE_ROOT.parents]:paths += [p for p in [parent/'.cargo/config',parent/'.cargo/config.toml'] if p.is_file()]
    cargo_home=Path(os.environ.get('CARGO_HOME',str(Path.home()/'.cargo')))
    paths += [p for p in [cargo_home/'config',cargo_home/'config.toml'] if p.is_file()]
    return dict(schema='rook2-full-cache-peer-four-preparation-v1',sourceReady=str(READY),sourceReadySha256=READY_SHA,
        source=ready['sourceAfter'],baseline=ready['sourceBefore'],oldImage=dict(path=str(OLD),sha256=OLD_SHA),oldEvidence=old_evidence,
        oldEffectiveOptions=options,oldToolchain=receipt['toolchain'],focusedGroups=ready['focusedGroups'],schedule=schedule(),names=NAMES,cases=CASES,
        options=FLAGS,housekeeping=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],limits=LIMITS,
        workScope='All modes require strict original posts/work projection and focused actual final N/R parity; preserved fa49 has no independent cold final-N/R ledger.',
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    value=read(path);assert value==prospective();return value
def environment(stack=False):
    env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','OWNER_SAMPLER_','CARGO_PROFILE_','CARGO_TARGET_')) and k not in
        ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','NODE_OPTIONS','PYTHONOPTIMIZE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0',PYTHONDONTWRITEBYTECODE='1')
    if stack:env['RUST_MIN_STACK']='16777216'
    return env
def test_command(raw,group):
    return ['/usr/bin/cargo','test','--offline','--locked','--verbose',*(['--features',','.join(group['features'])] if group['features'] else []),
        '--lib','--target','x86_64-unknown-linux-gnu','--jobs','4','--target-dir',str(raw/'test-target'),'--manifest-path',str(SOURCE_ROOT/'Cargo.toml'),
        group['selector'],'--',*(['--exact'] if group['expectedTests']==[group['selector']] else []),'--test-threads=1']
def build_command(raw):
    return ['/usr/bin/python3','-B',str(HERE/'focused_build.py'),'--crate',str(SOURCE_ROOT),'--output',str(raw/'candidate-build')]
def passed_tests(raw,name,expected):
    text=(raw/(name+'.stdout')).read_text();passed=re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
    assert sorted(passed)==sorted(expected) and len(passed)==len(set(passed))
    assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[(str(len(expected)),'0','0')]
    return passed
