"""Exact450e behavioral lane contracts; no startup native process."""
import importlib.util,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
ROOT=HERE.parents[2]
RAW=Path('/home/legolas/rook2-experiments')
H=[0,1,8,9,10,11,12,13]
SECONDS=4200
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
SPEC=Path('/home/legolas/king-spec/conformance')
REVIEW=Path('/home/legolas/agent-memos/serial-repeat-cache-peer-final-review-20261102.md')
REVIEW_SHA='64c07c9af2f8fe05e3fcab3338cc008954f8d48a9697d38ce2909da402a6ab44'
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
repeat=module('cache_peer_behavior_repeat_evidence',FEAS/'full-cache-peer-four-repeat/common.py')
sha,read,write,bind=repeat.sha,repeat.read,repeat.write,repeat.bind
IMAGE,IMAGE_SHA,SOURCE_ROOT,READY,READY_SHA=repeat.IMAGE,repeat.IMAGE_SHA,repeat.SOURCE_ROOT,repeat.READY,repeat.READY_SHA
ACCOUNT=repeat.ACCOUNT
CAPTURE=HERE/'capture.mjs'
SINGLE=repeat.SingleLifeOwner
ownership,housekeeping=repeat.ownership,repeat.housekeeping
mandatory=module('cache_peer_behavior_inventory',FEAS/'configured-full-qualification/mandatory/common.py')
inventory=mandatory.inventory
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
OPTIONAL={'output.analysisCandidateReport','search.analysisRootSequence'}
LIB=RAW/'full-cache-peer-four-20261102-03/test-target/x86_64-unknown-linux-gnu/debug/deps/rook2-666b332b9be20cbf'
LIB_LOG=RAW/'full-cache-peer-four-20261102-03/native-cache-1.stderr'
FOCUSED=RAW/'full-cache-peer-four-20261102-03'
IGNORED=['evaluator_worker::lifecycle_tests::helper_delay_beyond_ten_seconds_preserves_result_and_lifecycle']

def options(mode):
    assert mode in [1,3,4];return [f'--threads={mode}',*FLAGS]
def mask(mode):return {1:[14],3:[4,6,14],4:[2,4,6,14]}[mode]
def diagnostic():
    paths=[ROOT/'diagnostic/Cargo.toml',ROOT/'diagnostic/Cargo.lock']+sorted(p for p in (ROOT/'diagnostic/src').rglob('*') if p.is_file())
    assert all('set_threads(' not in p.read_text() and 'set_threads_with_affinity(' not in p.read_text() for p in paths if p.suffix=='.rs')
    return {str(p.relative_to(ROOT)):sha(p) for p in paths}
def focused():
    ready=read(READY);rows=[]
    for group in ready['focusedGroups']:
        stdout,stderr=FOCUSED/(group['name']+'.stdout'),FOCUSED/(group['name']+'.stderr')
        names=re.findall(r'^test (\S+) \.\.\. ok$',stdout.read_text(),re.M)
        assert sorted(names)==sorted(group['expectedTests'])
        cmds=re.findall(r'Running `([^`]+)`',stderr.read_text());assert cmds
        executable=Path(cmds[-1].split(' ',1)[0]);assert executable.is_file()
        rows.append(dict(name=group['name'],kind='library' if not group['features'] else 'feature-specific',features=group['features'],
            tests=names,stdout=str(stdout),stderr=str(stderr),originalExecutable=str(executable),originalExecutableSha256=sha(executable),
            **(dict(defaultComplementExecutable=str(LIB)) if not group['features'] else {})))
    assert sum(len(r['tests']) for r in rows)==38
    assert sum(len(r['tests']) for r in rows if r['kind']=='library')==26
    assert str(LIB) in LIB_LOG.read_text() and sha(LIB)
    return rows

def code_paths():
    own=[p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts and (p.suffix in ['.py','.mjs'] or p.name=='plan.md')]
    old=[p for d in ['tt-prefetch-behavior/short','tt-prefetch-behavior/regular12','configured-full-qualification/mandatory'] for p in (FEAS/d).iterdir() if p.is_file()]
    return sorted(set(repeat.code_paths()+own+old+[FEAS/'c242-behavior-smoke/capture.mjs',FEAS/'configured-full/verify.py',
        ROOT/'tools/check_live.py',FEAS/'coarse-pure-salvage/housekeeping.py',FEAS/'configured-full-qualification/ordinary/prepare.py',
        ROOT/'experiments/first-main-cutoff-correction/native_launch.py',ROOT/'experiments/first-main-cutoff-correction/capture.mjs']))
def prospective():
    prior=repeat.admission();assert sha(REVIEW)==REVIEW_SHA
    terminal=RAW/'full-cache-peer-four-repeat-20261102-01/terminal-audit.json';assert sha(terminal)=='84f3d36db4b9905c7d8afd6ef2f621bb69bd539e1a5ae014100e2358d24391e7'
    r=read(terminal);assert r['complete'] and r['terminalPipelineVerified'] and r['searchLives']==324
    selection=inventory();f=focused();diag=diagnostic();source=read(READY)['sourceAfter']
    paths=code_paths()+[REVIEW,terminal,READY,IMAGE,LIB,LIB_LOG,ROOT/'diagnostic/Cargo.toml',ROOT/'diagnostic/Cargo.lock']
    paths += [SOURCE_ROOT/n for n in source]+[ROOT/n for n in diag]
    paths += [Path(row[key]) for row in f for key in ['stdout','stderr','originalExecutable']]
    paths += [Path(row['path']) for row in selection['files']+selection['excludedOptionalFiles']]
    paths += [KIT/n for n in ['run.mjs','continuous.mjs','combine.mjs','seed-command-controls.mjs','seed-persistence-controls.mjs','accepted-games-v1.json','continuous-switching-v1.json','README.md']]
    paths += [SPEC/'run.mjs',SPEC/'README.md',SPEC/'fixtures/interrupted-sessions-v1.json',Path('/usr/bin/python3'),Path('/usr/bin/node'),Path('/usr/bin/rustc'),Path('/usr/bin/cargo')]
    return dict(schema='rook2-full-cache-peer-four-behavior-preparation-v1',priorEvidence=prior,repeatTerminal=bind(terminal),finalSourceReview=bind(REVIEW),
        image=bind(IMAGE),sourceReady=bind(READY),engineSource=source,diagnosticSource=diag,mandatorySelection=selection,reusedFocused=f,
        defaultLibraryElf=bind(LIB),skippedDefaultTests=[n for row in f if row['kind']=='library' for n in row['tests']],
        helperCpus=H,aggregateSeconds=SECONDS,ordinaryLifetimes=106,mainMode=4,shortModes=[4,1,3],mandatoryNativeLifetimes=selection['mandatoryCases'],
        mandatoryMode='default1, distinct same-source diagnostic artifact; no mode4 mandatory claim',newOrdinaryBuilds=0,newTraining=0,newMerges=0,
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
