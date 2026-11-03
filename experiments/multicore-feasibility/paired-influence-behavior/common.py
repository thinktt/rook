"""Exact paired4c6 local behavior; retained helpers, no startup native process."""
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
REVIEW=Path('/home/legolas/agent-memos/imp2-paired-influence-local-behavior-scope-20261103.md')
REVIEW_SHA='edd60bd6ea1a973282718cffea02b99d1518eeb770298909e5e9cc0763493e62'
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
repeat=module('paired_behavior_repeat_helpers',FEAS/'full-cache-peer-four-repeat/common.py')
sha,read,write,bind=repeat.sha,repeat.read,repeat.write,repeat.bind
SOURCE_ROOT=RAW/'workspaces/paired-influence-20261102-01'
READY=FEAS/'paired-influence/source-ready.json'
READY_SHA='58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6'
PGO=RAW/'paired-influence-own-pgo-20261103-01'
IMAGE=PGO/'rook2-pgo'
IMAGE_SHA='4c6bea277a53f46c7f1e9ef6fa152c989932a6df7f6ee51951fe763aa7865dd0'
PROFILE_SHA='d5eb63bb0fd5ca562469b25661ce54888934d3be60aa582925012bd0c07851db'
PGO_TERMINAL=PGO/'terminal-audit.json'
PGO_PINS={'terminal-audit.json':'9ddfa1fdf8e42a22c965e2e270df5219c4d7d653af2725db914d48029287875c',
    'terminal-audit-attempt.json':'0f1a5681f4e75b0ca52cbcfc9cb6a5fdf6d6b81ab2755e58b96c23a85b4015ff',
    'pipeline.json':'a8a3f10a2274295ae90e1ae7a6fce8434569c5ee27f5f31f876e1257e490f3f9',
    'reconciled.json':'3029c2d6862a27f2568d0afd0fa72fea27825f848b0849fffe73005c23f0d287',
    'use-build/receipt.json':'716bb401bda27d8608aefa6af1c81e02e3af7b635f73791f6f6841955b3edc1c'}
ACCOUNT=repeat.ACCOUNT
CAPTURE=HERE/'capture.mjs'
SINGLE=repeat.SingleLifeOwner
ownership,housekeeping=repeat.ownership,repeat.housekeeping
mandatory=module('paired_behavior_inventory',FEAS/'configured-full-qualification/mandatory/common.py')
inventory=mandatory.inventory
FLAGS=['--owner-local-inventory','--q-owner-local-inventory']
OPTIONAL={'output.analysisCandidateReport','search.analysisRootSequence'}
FOCUSED=RAW/'paired-influence-admission-20261103-01'
NUMERIC=FEAS/'paired-influence-admission/results.json'
NUMERIC_SHA='aed565179cd7aac6b71a68751c987c7c4979e3c2cf904ccc79460a810fbcd09f'
LIB=FOCUSED/'test-target/x86_64-unknown-linux-gnu/debug/deps/rook2-666b332b9be20cbf'
LIB_SHA='d80310700b6b5035b2f25d76b3462aeefb487f6c7be6e02be9a755a7727418b3'
LIB_LOG=FOCUSED/'paired-numeric.stderr'
OLD=RAW/'full-cache-peer-four-behavior-20261102-01'
OLD_CLOSURE=FEAS/'full-cache-peer-four-behavior/closure.json'
OLD_CLOSURE_SHA='28e61d53f72921cb0bbc3c73d4718940c1c07cbe7bdf95ce6e6d71b9bb0ebe06'
IGNORED=['evaluator_worker::lifecycle_tests::helper_delay_beyond_ten_seconds_preserves_result_and_lifecycle']

def options(mode):
    assert mode in [1,3,4];return [f'--threads={mode}',*FLAGS,*(['--tt-prefetch'] if mode>1 else [])]
def mask(mode):return {1:[14],3:[4,6,14],4:[2,4,6,14]}[mode]
def diagnostic():
    paths=[ROOT/'diagnostic/Cargo.toml',ROOT/'diagnostic/Cargo.lock']+sorted(p for p in (ROOT/'diagnostic/src').rglob('*') if p.is_file())
    assert len(paths)==43
    assert all('set_threads(' not in p.read_text() and 'set_threads_with_affinity(' not in p.read_text() for p in paths if p.suffix=='.rs')
    return {str(p.relative_to(ROOT)):sha(p) for p in paths}
def focused():
    assert sha(NUMERIC)==NUMERIC_SHA and sha(LIB)==LIB_SHA
    saved=read(NUMERIC);assert saved['complete'] and saved['numericAdmissionComplete'] and saved['parentAccepted']
    assert saved['sourceReady']==bind(READY)
    rows=[]
    for name,group in sorted(saved['numericTests'].items()):
        stdout,stderr=FOCUSED/(name+'.stdout'),FOCUSED/(name+'.stderr')
        names=re.findall(r'^test (\S+) \.\.\. ok$',stdout.read_text(),re.M)
        assert sorted(names)==sorted(group['passed'])==sorted(group['inventory']) and group['ignored']==[]
        cmds=re.findall(r'Running `([^`]+)`',stderr.read_text());assert cmds
        executable=Path(cmds[-1].split(' ',1)[0]);assert executable==LIB
        rows.append(dict(name=name,kind='library',features=[],tests=names,stdout=str(stdout),stderr=str(stderr),
            originalExecutable=str(LIB),originalExecutableSha256=LIB_SHA,defaultComplementExecutable=str(LIB)))
    assert len(rows)==5 and sum(len(r['tests']) for r in rows)==6
    log=LIB_LOG.read_text();compile_lines=[line for line in log.splitlines() if 'Running `' in line and '--crate-name rook2 ' in line and ' --test ' in line]
    assert len(compile_lines)==1 and '--cfg ' not in compile_lines[0]
    assert f'Compiling rook2 v0.1.0 ({SOURCE_ROOT})' in log and str(LIB) in log
    return rows

def component_evidence():
    # Retained source75 evidence only; never counts toward this ELF's fresh lives/default skip set.
    assert sha(OLD_CLOSURE)==OLD_CLOSURE_SHA
    old=read(OLD_CLOSURE);assert old['completeLocalBehaviorEvidence']
    for path,digest in old['evidence'].items():assert sha(path)==digest,path
    plan=read(OLD/'mandatory/plan.json');rows=plan['reusedFocused']
    before=plan['engineSource'];after=read(READY)['sourceAfter']
    assert len(before)==75 and len(after)==76
    assert set(after)-set(before)=={'src/influence/paired_tests.rs'} and not set(before)-set(after)
    assert {name for name in before if before[name]!=after[name]}=={'src/influence/coherent.rs'}
    assert sum(len(r['tests']) for r in rows)==38
    assert sum(len(r['tests']) for r in rows if r['kind']=='library')==26
    assert sorted(len(r['tests']) for r in rows if r['features'])==[2,10]
    for row in rows:
        assert sha(row['originalExecutable'])==row['originalExecutableSha256']
        names=re.findall(r'^test (\S+) \.\.\. ok$',Path(row['stdout']).read_text(),re.M)
        assert sorted(names)==sorted(row['tests'])
    assert old['counts']['cliQueries']==29 and old['counts']['oneCpuOriginal08']==2
    assert repeat.native_receipt.__globals__['HELPERS']==set(H) and repeat.audit_placement.__globals__['HELPERS']==set(H)
    assert repeat.UTIL.housekeeping.__globals__['c'] is repeat.measure and repeat.UTIL.c.H==H
    return dict(closure=bind(OLD_CLOSURE),mandatoryPlan=bind(OLD/'mandatory/plan.json'),configuration=bind(OLD/'configuration/result.json'),
        sourceReady=old['sourceReady'],image=old['image'],exactNewImageEvidence=False,focusedCount=38,
        defaultControls=26,branchControls=2,childControls=10,cliQueries=29,oneCpuOriginal08=2,
        focused=rows,scope='Retained source75 component evidence; feature ELFs stay separate; none skipped from source76 default complement except independently selected paired6.')

def pgo_evidence():
    assert sha(READY)==READY_SHA and sha(IMAGE)==IMAGE_SHA
    for name,digest in PGO_PINS.items():assert sha(PGO/name)==digest,name
    terminal=read(PGO_TERMINAL);pipe=read(PGO/'pipeline.json');waiter=read(PGO/'terminal-audit-attempt.json');receipt=read(PGO/'use-build/receipt.json')
    source=read(READY)['sourceAfter'];profile=Path(receipt['pgo']['profile'])
    assert terminal['complete'] and terminal['totalNewNativeLives']==terminal['terminalNativeReceipts']==766
    assert terminal['source']==source and terminal['images']['new1']['path']==str(IMAGE) and terminal['images']['new1']['sha256']==IMAGE_SHA
    assert terminal['profileSha256']==sha(profile)==PROFILE_SHA
    assert pipe['complete'] and pipe['failure'] is None and all(r['joined'] and r['exit']==0 for r in pipe['stages'])
    assert waiter['complete'] and waiter['failure'] is None and waiter['remainingDirectChildren']==[] and waiter['restoredAffinity']==H
    assert waiter['terminalAudit']==bind(PGO_TERMINAL) and waiter['joinedControllerWait']['exitCode']==0
    assert waiter['joinedControllerWait']['pid']==pipe['runner']['pid'] and waiter['joinedControllerWait']['startTicks']==pipe['runner']['startTicks']
    wait,identity=waiter['wait'],waiter['identity'];assert wait['pid']==identity['pid'] and wait['startTicks']==identity['startTicks'] and wait['parent']==identity['parent']==waiter['ownerIdentity']['pid']
    assert wait['exit']==wait['waitStatus']==0
    assert receipt['source_sha256_before']==receipt['source_sha256_after']==source and receipt['source_identity_unchanged']
    assert receipt['cargo_exit_code']==0 and receipt['binary_output']['sha256']==IMAGE_SHA and receipt['pgo']['mode']=='profile-use' and receipt['pgo']['inputs_unchanged']
    assert receipt['target_cpu']=='x86-64' and receipt['mode']=='generic' and receipt['engine_runs']==0
    assert receipt['pgo']['input_sha256_before']==receipt['pgo']['input_sha256_after'] and receipt['pgo']['input_sha256_before'][str(profile)]==PROFILE_SHA
    return dict(setupCommit='ee4727259bb122918bae12afce439b79fbaefd51',terminalAudit=bind(PGO_TERMINAL),terminalAuditOwner=bind(PGO/'terminal-audit-attempt.json'),
        actualAuditorWait=wait,actualControllerWait=waiter['joinedControllerWait'],pipeline=bind(PGO/'pipeline.json'),reconciled=bind(PGO/'reconciled.json'),
        buildReceipt=bind(PGO/'use-build/receipt.json'),profile=bind(profile),image=bind(IMAGE),sourceReady=bind(READY))

def code_paths():
    own=[p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts and (p.suffix in ['.py','.mjs'] or p.name=='plan.md')]
    old=[p for d in ['tt-prefetch-behavior/short','tt-prefetch-behavior/regular12','configured-full-qualification/mandatory'] for p in (FEAS/d).iterdir() if p.is_file()]
    return sorted(set(repeat.code_paths()+own+old+[FEAS/'c242-behavior-smoke/capture.mjs',FEAS/'configured-full/verify.py',
        ROOT/'tools/check_live.py',FEAS/'coarse-pure-salvage/housekeeping.py',FEAS/'configured-full-qualification/ordinary/prepare.py',
        ROOT/'experiments/first-main-cutoff-correction/native_launch.py',ROOT/'experiments/first-main-cutoff-correction/capture.mjs']))
def prospective():
    assert sha(REVIEW)==REVIEW_SHA
    pgo=pgo_evidence();components=component_evidence();selection=inventory();f=focused();diag=diagnostic();source=read(READY)['sourceAfter']
    assert len(source)==76
    assert (len(selection['files']),selection['mandatoryCases'],len(selection['mandatoryOperations']))==(115,7673,117)
    assert set(selection['optionalOperations'])==OPTIONAL and len(selection['excludedOptionalFiles'])==2
    assert (HERE/'short/wire_engine.py').stat().st_mode & 0o777==0o755
    paths=code_paths()+[REVIEW,READY,IMAGE,LIB,LIB_LOG,NUMERIC,OLD_CLOSURE,OLD/'mandatory/plan.json']
    paths += [PGO/name for name in PGO_PINS]+[Path(pgo['profile']['path'])]
    paths += [SOURCE_ROOT/n for n in source]+[ROOT/n for n in diag]
    paths += [Path(row[key]) for row in f+components['focused'] for key in ['stdout','stderr','originalExecutable']]
    paths += [Path(p) for p in read(OLD_CLOSURE)['evidence']]
    paths += [Path(row['path']) for row in selection['files']+selection['excludedOptionalFiles']]
    paths += [KIT/n for n in ['run.mjs','continuous.mjs','combine.mjs','seed-command-controls.mjs','seed-persistence-controls.mjs','accepted-games-v1.json','continuous-switching-v1.json','README.md']]
    paths += [SPEC/'run.mjs',SPEC/'README.md',SPEC/'fixtures/interrupted-sessions-v1.json',Path('/usr/bin/python3'),Path('/usr/bin/node'),Path('/usr/bin/rustc'),Path('/usr/bin/cargo')]
    return dict(schema='rook2-paired-influence-behavior-preparation-v1',priorPgoEvidence=pgo,priorComponentEvidence=components,finalSourceReview=bind(REVIEW),
        image=bind(IMAGE),sourceReady=bind(READY),engineSource=source,diagnosticSource=diag,mandatorySelection=selection,reusedFocused=f,
        defaultLibraryElf=bind(LIB),skippedDefaultTests=[n for row in f for n in row['tests']],
        helperCpus=H,aggregateSeconds=SECONDS,ordinaryLifetimes=75,mainMode=4,shortModes=[4,1,3],mandatoryNativeLifetimes=selection['mandatoryCases'],
        mandatoryMode='default1, distinct same-source diagnostic artifact; no mode4 mandatory claim',newOrdinaryBuilds=0,newTraining=0,newMerges=0,
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
