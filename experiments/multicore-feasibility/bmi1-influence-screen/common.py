"""Exact BMI1 generic screen; frozen72-life capture/ownership bodies reused."""
import importlib.util,math,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
ADMISSION=FEAS/'bmi1-influence-direct-admission'
ADMITTED=RAW/'bmi1-influence-direct-admission-20261102-01'
CLOSURE=ADMISSION/'closure.json'
CLOSURE_SHA='47bef89c696bb2030d8626eef5ba9089faff24edd66aa44379fea92a15dd7310'
TERMINAL=ADMITTED/'terminal-audit.json'
TERMINAL_SHA='02f5785012dc83e19abc1bd0f196f029fa8c2160bb2c0ec6ee6423688f43fa17'
IMAGE=ADMITTED/'rook2-generic'
IMAGE_SHA='94b7b8265b8356daf95600a4f9b401f8c1c32ea54bb0a80f850c6096fa2f3f2f'
PREFLIGHT=RAW/'bmi1-influence-exclusive-preflight-20261102-01.json'
PREFLIGHT_SHA='39151b97f0dc4aa2ca657cdb1c5ef27856a5d5564821bd6617d7ee1797a19d0f'
LIMITS=dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90)
NAMES=['old1','old4','generic1','generic4','bmi1','bmi4']
CASES=['profile-35','profile-08','profile-43']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
ENV_KEY='ROOK2_INFLUENCE_ISA'
MIN_CPU_WALL=0.80
SCREEN_SELECTION=IMAGE_SHA

def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(value);return value
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
admit=module('bmi_screen_frozen_admission',ADMISSION/'common.py')
measure=admit.measure
sha,read,write,bind=admit.sha,admit.read,admit.write,admit.bind
SOURCE_ROOT,READY,READY_SHA=admit.SOURCE_ROOT,admit.READY,admit.READY_SHA
OLD,OLD_SHA=admit.OLD_IMAGE,admit.OLD_SHA
H,SPEC,METRICS=measure.H,measure.SPEC,measure.METRICS
ACCOUNT=measure.ACCOUNT
GATE=TAP=HERE/'env_gate.mjs'
epoch,roles=measure.epoch,measure.roles
housekeeping,ownership,SingleLifeOwner=measure.housekeeping,measure.ownership,measure.SingleLifeOwner
environment,supervisor,name_of=measure.environment,measure.supervisor,measure.name_of
source=admit.source
# Clone only lookup globals; never mutate saved module namespaces or baselines.
placement_globals=dict(measure.audit_placement.__globals__,GATE=GATE)
_base_placement=types.FunctionType(measure.audit_placement.__code__,placement_globals,measure.audit_placement.__name__,measure.audit_placement.__defaults__,measure.audit_placement.__closure__)
def audit_placement(directory,native,hashes):
    result=_base_placement(directory,native,hashes)
    gate=read(directory/'native.json.input-gate.json');config=read(directory/'tap-config.json');launch=read(directory/'launch.json')
    cfg=variants()[launch['step']['variant']];expected=cfg['nativeEnvironment']
    assert config['nativeEnvironmentExpected']==expected and set(expected)=={ENV_KEY}
    witness=gate['native_environment'];assert set(witness)=={'key','value','native_pid','start_ticks','image','observed_monotonic_ns','source'}
    assert witness['key']==ENV_KEY and witness['value']==expected[ENV_KEY] and witness['native_pid']==native['native_pid']
    assert witness['image']==native['engine'] and witness['source']=='actual-native-proc-environ-before-first-input'
    assert type(witness['start_ticks']) is str and witness['start_ticks'].isdigit() and int(witness['start_ticks'])>0
    ready=read(directory/'native.json.ready');tap=read(directory/'wire/receipt.json')
    assert witness['start_ticks']==tap['native']['startTicks']
    assert int(ready['ready_monotonic_ns'])<=int(witness['observed_monotonic_ns'])<=int(gate['release_monotonic_ns'])
    return dict(result,nativeEnvironment=witness)
native_globals=dict(measure.native_receipt.__globals__,audit_placement=audit_placement)
native_receipt=types.FunctionType(measure.native_receipt.__code__,native_globals,measure.native_receipt.__name__,measure.native_receipt.__defaults__,measure.native_receipt.__closure__)
lifetime_globals=dict(measure.audit.lifetime.__globals__,TAP=TAP,native_receipt=native_receipt)
audit=types.SimpleNamespace(lifetime=types.FunctionType(measure.audit.lifetime.__code__,lifetime_globals,measure.audit.lifetime.__name__,measure.audit.lifetime.__defaults__,measure.audit.lifetime.__closure__))
UTIL=module('bmi_screen_h8_saved_utilities',measure.SAVED/'audit.py',sys.modules[__name__])
def variants():
    return {name:dict(path=str(OLD if name.startswith('old') else IMAGE),sha256=OLD_SHA if name.startswith('old') else IMAGE_SHA,
        budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS],coldColorsReport=False,
        nativeEnvironment={ENV_KEY:'bmi1' if name.startswith('bmi') else 'generic'}) for name in NAMES}
def schedule():
    rows=[]
    for repeat in range(4):
        for index,case in enumerate(CASES):
            offset=index if repeat==0 else (index+2*(repeat-1))%6
            for slot in range(6):rows.append(dict(ordinal=len(rows),case=case,variant=NAMES[(slot+offset)%6],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(rows)==72 and sum(r['warmup'] for r in rows)==18
    for case in CASES:
        for name in NAMES:
            values=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in values]==[1,2,3] and len({r['slot'] for r in values})==3
        for matched in [['old1','generic1','bmi1'],['old4','generic4','bmi4']]:
            hist=[[sum(r['case']==case and r['variant']==name and not r['warmup'] and r['slot']==slot for r in rows) for slot in range(6)] for name in matched]
            assert hist[0]==hist[1]==hist[2]
    return rows

def guard_record(label,row):
    assert variants()[label['variant']]['budget']==1
    cpu,wall=row['wholeCpuSeconds'],row['wholeWallNs'];assert type(cpu) in [int,float] and math.isfinite(cpu) and cpu>=0 and type(wall) is int and wall>0
    ratio=cpu/(wall/1e9);assert math.isfinite(ratio)
    return dict(ordinal=label['ordinal'],case=label['case'],variant=label['variant'],repeat=label['repeat'],warmup=label['warmup'],wholeCpuSeconds=cpu,wholeWallNs=wall,cpuToWholeWallRatio=ratio,minimum=MIN_CPU_WALL,accepted=ratio>=MIN_CPU_WALL)
def reparse_guards(state,rows):
    expected=[guard_record(label,row) for label,row in zip(schedule(),rows) if variants()[label['variant']]['budget']==1]
    assert len(rows)==72 and len(expected)==36 and state['environmentGuards']==expected and all(g['accepted'] for g in expected)
    return expected

def admission():
    assert sha(CLOSURE)==CLOSURE_SHA and sha(TERMINAL)==TERMINAL_SHA
    close,t=read(CLOSURE),read(TERMINAL)
    assert close['complete'] and close['numericAdmissionComplete'] and close['compilerAdmissionComplete'] and close['originalPipelineComplete'] and close['originalLoweringComplete']
    assert not close['v1ClarificationAllowanceUsed']
    assert t['complete'] and t['terminalPipelineVerified'] and t['totalPassedExecutions']==21 and t['actualDefaultBmi1EntryWitnesses']
    assert all(t['compilerGate']['checks'].values()) and t['compilerGate']['dispatchShape']=='direct-cold-selected-unsafe-function-pointer'
    assert t['image']==bind(IMAGE) and sha(IMAGE)==IMAGE_SHA and sha(OLD)==OLD_SHA
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    original_prep=read(close['preparation']['path']);assert len(original_prep['inputSha256'])==321
    for path,digest in original_prep['inputSha256'].items():assert sha(path)==digest,path
    assert admit.preparation(close['preparation']['path'])==original_prep
    receipt,options=admit.admit_build(ADMITTED/'candidate-build');assert receipt['binary_output']['sha256']==IMAGE_SHA
    ready=source()
    for name in ['src/colors_worker.rs','src/cache_peer_worker.rs']:assert ready['sourceAfter'][name]==ready['sourceBefore'][name]
    return dict(closure=bind(CLOSURE),terminalAudit=bind(TERMINAL),directPipelineComplete=True,directLoweringComplete=True,
        sourceReady=bind(READY),sourceProof=bind(admit.REVIEW),image=bind(IMAGE),retainedImage=bind(OLD),buildReceipt=bind(ADMITTED/'candidate-build/receipt.json'),
        originalPreparation=close['preparation'],directFrozenPins=321,actualEffectiveOptions=options,retainedEffectiveOptions=admit.retained()['effectiveOptions'],
        codegenIdentityFields=sorted(admit.IDENTITY_FIELDS),testsReused=21,actualDefaultBmi1EntryWitnesses=t['actualDefaultBmi1EntryWitnesses'],
        v1Provenance=close['frozenV1'],directDelta=close['directDelta'],
        scope='Exact direct generic artifact and native/compiler admission only; historical v1 provenance has no thunk/failure waiver requirement. No per-life instruction trace follows.')
def cpu_metadata():
    # Future prepare only: record static advertised metadata, never full proc env.
    blocks=Path('/proc/cpuinfo').read_text().strip().split('\n\n');rows={}
    for block in blocks:
        fields=dict(line.split(':',1) for line in block.splitlines() if ':' in line);fields={k.strip():v.strip() for k,v in fields.items()}
        if fields.get('processor','').isdigit() and int(fields['processor']) in [2,4,6,14]:
            number=int(fields['processor']);flags=fields.get('flags','').split();assert 'bmi1' in flags
            rows[str(number)]={k:fields.get(k) for k in ['vendor_id','cpu family','model','stepping','model name']};rows[str(number)]['bmi1Advertised']=True
    assert set(rows)=={'2','4','6','14'}
    return dict(source='/proc/cpuinfo',cpus=rows,scope='Static advertised BMI1 metadata plus actual admission unit witness; not a per-life instruction trace or exclusivity proof')
def preflight():
    assert len(PREFLIGHT_SHA)==64,'Parent future exclusive preflight/resource release not bound'
    assert sha(PREFLIGHT)==PREFLIGHT_SHA
    x=read(PREFLIGHT);assert x['complete'] and x['reservedCpus']==[2,4,6,14] and not x['busyUserThreadsObservedOnReservedCpus'] and all(x['priorPidsAbsent'].values())
    return bind(PREFLIGHT)
def code_paths():return sorted(set(admit.code_paths()+[HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','env_gate.mjs','plan.md']]+[FEAS/'lazy-color-influence-screen/life.py',FEAS/'lazy-color-influence-screen/audit.py',FEAS/'lazy-color-influence-screen-repeat/common.py',FEAS/'lazy-color-influence-screen-repeat/pipeline.py']))
def prospective():
    assert SCREEN_SELECTION==IMAGE_SHA,'Exact parent-selected direct image required'
    a=admission();ready=source();paths=code_paths()+[CLOSURE,TERMINAL,READY,IMAGE,OLD,PREFLIGHT]
    close=read(CLOSURE);paths+=list(map(Path,close['evidence']))
    original=read(a['originalPreparation']['path']);paths+=list(map(Path,original['inputSha256']))+[Path(a['originalPreparation']['path'])]
    return dict(schema='rook2-bmi1-influence-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        exclusivePreflight=preflight(),cpuMetadata=cpu_metadata(),names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),searchLives=72,warmups=18,measuredLives=54,idleLives=0,
        rotationPolicy='warmup offset=caseIndex; measured offset=(caseIndex+2*(round-1))%6; same-thread measured slots matched',
        environmentProof=dict(key=ENV_KEY,source='actual engine proc environ before first input',onlySelectedKeyRecorded=True,notPerLifeInstructionTrace=True),
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=MIN_CPU_WALL,observations=36,includesWarmups=True,noFilteringOrRetry=True),
        newTests=0,newBuilds=0,newTraining=0,newPgo=0,existingReadinessSamplerUnchanged=True,colorsColdSerialization=False,newRowCensus=False,
        workScope='Original strict streams/post-work projection plus reused typed source/unit proofs; no independent cold final N/R ledger or per-life opcode trace.',
        inputSha256={str(path):sha(path) for path in sorted(set(paths))})
def preparation(path):
    x=read(path);assert x==prospective();return x
