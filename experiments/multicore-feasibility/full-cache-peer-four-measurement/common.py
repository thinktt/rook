"""Separate65-life measurement only; frozen correctness/build evidence reused."""
import importlib.util,os,shlex,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
SAVED=FEAS/'full-cache-peer-four'
RAW=Path('/home/legolas/rook2-experiments')
H=[0,1,8,9,10,11,12,13]
LIMITS=dict(pipelineSeconds=600,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,idleNs=250000000)
SOURCE_ROOT=RAW/'workspaces/full-cache-peer-four-20261102-03'
READY=SOURCE_ROOT/'source-ready.json'
READY_SHA='73bb3a6b942b871d83ac7ae634f667e3e0c6e13b705294b4185d2dc1598fa41f'
ADMITTED=RAW/'full-cache-peer-four-20261102-03'
ADMISSION=ADMITTED/'saved-image-admission.json'
ADMISSION_SHA='b64548b386b7047721eac5c343c900759dd31fcc1080095ba8d7ea499da3f654'
FAILED_AUDIT=ADMITTED/'terminal-failure-audit.json'
FAILED_AUDIT_SHA='01903831ce56595c613de9e0bb0aba83716cede2e82185e0c41a2a9d9ceec267'
IMAGE=ADMITTED/'candidate-build/rook2-census'
IMAGE_SHA='42135c06591d00d334034b1f08859718e0668ed08eeb1be574aabdb84a1968f5'
IDENTITY_FIELDS={'metadata','extra-filename'}
def load(name,path,binding=None):
    prior=sys.modules.get('common')
    try:
        if binding is not None:sys.modules['common']=binding
        spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if prior is None:sys.modules.pop('common',None)
            else:sys.modules['common']=prior
_path=list(sys.path)
try:
    sys.path.insert(0,str(SAVED));legacy=load('cache_peer_frozen_measurement_support',SAVED/'common.py')
finally:sys.path[:]=_path
sha,read,write=legacy.sha,legacy.read,legacy.write
CASES,NAMES,FLAGS,METRICS=legacy.CASES,legacy.NAMES,legacy.FLAGS,legacy.METRICS
ACCOUNT,GATE,TAP,SPEC=legacy.ACCOUNT,legacy.GATE,legacy.TAP,legacy.SPEC
epoch,roles=legacy.epoch,legacy.roles
audit,native_receipt,audit_placement=legacy.audit,legacy.native_receipt,legacy.audit_placement
housekeeping,ownership,SingleLifeOwner=legacy.housekeeping,legacy.ownership,legacy.SingleLifeOwner
environment,colors_report,readiness=legacy.environment,legacy.colors_report,legacy.readiness
supervisor,name_of,schedule=legacy.supervisor,legacy.name_of,legacy.schedule
LIFE=load('cache_peer_frozen_search_idle_life',SAVED/'life.py',sys.modules[__name__])
UTIL=load('cache_peer_frozen_saved_audit_utilities',SAVED/'audit.py',sys.modules[__name__])
def variants():return legacy.variants(IMAGE,IMAGE_SHA)
def bind(path):return dict(path=str(path),sha256=sha(path))
def codegen(options):return {name:{k:v for k,v in values.items() if k not in IDENTITY_FIELDS} for name,values in options.items()}
def source():
    assert sha(READY)==sha(SAVED/'source-ready-v3.json')==READY_SHA
    r=read(READY);assert r['schema']=='rook2-full-cache-peer-four-source-ready-v3'
    assert Path(r['sourceRoot'])==SOURCE_ROOT and len(r['sourceBefore'])==71 and len(r['sourceAfter'])==75
    assert legacy.build.snapshot(SOURCE_ROOT)==r['sourceAfter']
    assert legacy.build.snapshot(Path(r['baselineRoot']))==r['sourceBefore']
    for b in legacy.bindings(r):assert sha(b['path'])==b['sha256']
    assert r['focusedExecutionCount']==38 and r['inventoryReadiness']=='COLOR_PAIR_ONLY'
    return r
def admission():
    assert sha(ADMISSION)==ADMISSION_SHA and sha(FAILED_AUDIT)==FAILED_AUDIT_SHA
    a,t=read(ADMISSION),read(FAILED_AUDIT);r=source()
    assert a['complete'] and a['afterOriginalDeadline'] and t['complete'] and not t['benchmarkComplete'] and not t['benchmarkAccepted']
    assert t['auditAfterOriginalDeadline'] and t['acceptedFocusedExecutions']==38 and t['engineSearchLives']==t['idleLives']==0
    assert t['terminalOwnershipVerified'] and t['housekeepingRestored']
    assert a['sourceReady']==dict(path=str(READY),sha256=READY_SHA) and a['image']==dict(path=str(IMAGE),sha256=IMAGE_SHA)
    assert sha(IMAGE)==IMAGE_SHA and sha(a['receipt']['path'])==a['receipt']['sha256']
    build=read(a['receipt']['path']);assert build['complete'] and build['exit']==0 and build['crate']==str(SOURCE_ROOT)
    assert build['sourceBefore']==build['sourceAfter']==r['sourceAfter'] and build['features']==[] and build['pgo']=='none'
    assert build['binarySha256']==IMAGE_SHA==sha(build['binary']) and build['rustMinStack'] is None and build['buildAffinity']==H
    assert build['toolsBefore']==build['toolsAfter'] and build['flags']==['-C','target-cpu=x86-64']
    assert legacy.build.loader().effective_options(ADMITTED/'candidate-build')==build['effectiveOptions']
    assert a['codegenComparisonExcludes']==['metadata','extra-filename']
    assert build['effectiveOptions']==a['actualEffectiveOptions'] and codegen(a['actualEffectiveOptions'])==codegen(a['retainedEffectiveOptions'])
    for name,digest in r['sourceAfter'].items():assert sha(ADMITTED/'candidate-build/source-before'/name)==digest
    for mapping in ['toolsBefore','cargoConfig']:
        for path,digest in build[mapping].items():assert sha(path)==digest
    commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in (ADMITTED/'candidate-build/stderr').read_text().splitlines()
        if 'Running `' in line and '--crate-name rook2 ' in line]
    for name in ['src/lib.rs','src/bin/rook2.rs']:
        rows=[cmd for cmd in commands if name in cmd];assert len(rows)==1 and not any(x.startswith('feature=') for x in rows[0])
    assert sha(legacy.OLD)==legacy.OLD_SHA
    old_ready=read(legacy.OLD_READY);assert sha(legacy.OLD_READY)==legacy.OLD_READY_SHA and old_ready['sourceAfter']==r['sourceBefore']
    old_receipt,old_options=legacy.shared.old.admit_image(legacy.OLD,legacy.OLD.parent/'candidate-build',Path(old_ready['sourceRoot']),old_ready['sourceAfter'])
    assert old_options==a['retainedEffectiveOptions']
    for tool in ['rustc','cargo']:
        assert sha('/usr/bin/'+tool)==old_receipt['toolchain'][tool+'_executable_sha256']
        assert build['toolchain'][tool]['stdout']==old_receipt['toolchain'][tool]['stdout']
    return a,t
def code_paths():
    return sorted(set(legacy.code_paths()+[HERE/n for n in ['common.py','pipeline.py','audit.py','safe_import.py','execution-plan.md']]+
        [SAVED/'admission-report.md',SAVED/'admission-closure.json',SAVED/'source-ready-v3.json']))
def prospective():
    a,t=admission();r=source();paths=code_paths()+[READY,ADMISSION,FAILED_AUDIT,IMAGE,legacy.OLD,legacy.OLD_READY,Path(a['receipt']['path'])]
    paths += [Path(b['path']) for b in legacy.bindings(r)]
    paths += [SOURCE_ROOT/n for n in r['sourceAfter']]+[Path(r['baselineRoot'])/n for n in r['sourceBefore']]
    paths += [ADMITTED/'candidate-build/source-before'/n for n in r['sourceAfter']]
    paths += [ADMITTED/'candidate-build'/n for n in ['stdout','stderr']]
    paths += list(map(Path,read(a['receipt']['path'])['toolsBefore']))
    return dict(schema='rook2-full-cache-peer-four-measurement-preparation-v1',sourceReady=bind(READY),admittedImage=bind(IMAGE),
        savedImageAdmission=bind(ADMISSION),originalFailedAttempt=bind(FAILED_AUDIT),originalAttemptRemainsFailed=True,
        clocksAreSeparate=True,limits=LIMITS,housekeeping=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),focusedControlsReused=38,newTests=0,newBuilds=0,
        actualEffectiveOptions=a['actualEffectiveOptions'],retainedEffectiveOptions=a['retainedEffectiveOptions'],codegenIdentityFields=sorted(IDENTITY_FIELDS),
        workScope='Strict original posts/work projection plus reused actual focused N/R parity; no independent cold final-N/R ledger or all-work qualification.',
        scope='Separate600s measurement-only job:60 never-started search lives+5 idle lives, no tests/builds/retraining/retune or extra retry lives; not completion of original failed900s attempt.',
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
