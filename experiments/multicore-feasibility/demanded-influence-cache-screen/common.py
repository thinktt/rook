"""Fixed demanded-cache generic screen; existing H8 native/raw evidence machinery."""
import math,os,sys,time,types
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
# The paired admission loader is pure; it starts no compiler/binutils/native process.
import importlib.util
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
ADMISSION=FEAS/'demanded-influence-cache-admission'
admit=module('demanded_cache_screen_admitted_generic',ADMISSION/'common.py')
measure=admit.measure
sha,read,write,bind=admit.sha,admit.read,admit.write,admit.bind
ADMITTED=RAW/'demanded-influence-cache-admission-20261103-01'
TERMINAL=ADMITTED/'terminal-audit.json'
TERMINAL_SHA='2d1acf48014ec294d04d51b92ab5caa2d4d2cc64e36472e4a2312cba9fa8a300'
IMAGE=ADMITTED/'rook2-generic'
IMAGE_SHA='5bc89e4666dbb43f8894cf5689311cd3d30d1c3c6ed830358ec7e6df0096642f'
OLD,OLD_SHA=admit.OLD_IMAGE,admit.OLD_SHA
READY,READY_SHA,SOURCE_ROOT=admit.READY,admit.READY_SHA,admit.SOURCE_ROOT
CLOSURE=ADMISSION/'closure.json'
CLOSURE_SHA='68a9856a177f464dc6ce1c30ae2bd043a9f27d9e2eacaa8314e1376f890f5f08'
COMPILER_REVIEW=ADMISSION/'parent-compiler-review.md'
COMPILER_REVIEW_SHA='a208e762ed63a190e0ee675dfac1f20c1eace58ba2470c3711f25ebe0cefa565'
SCOPE=Path('/home/legolas/agent-memos/imp2-demanded-influence-cache-generic-screen-scope-20261103.md')
EXCLUSIVE_PREFLIGHT=Path('/home/legolas/rook2-experiments/demanded-influence-cache-screen-preflight-20261103-01.json')
EXCLUSIVE_PREFLIGHT_SHA='966e144995c645b55cef2f81c66a86a94a464f3dd3a794886dab769f6cf77570'
PREFLIGHT_SCRIPT=HERE.parents[2]/'tools/exclusive_guest_preflight.py'
PREFLIGHT_SCRIPT_SHA='55c6b0e9f2e7d74e3ca79013271a490edb3ac7627255621b28b8af9331a29c43'
H,SPEC,METRICS=measure.H,measure.SPEC,measure.METRICS
ACCOUNT=measure.ACCOUNT
GATE=TAP=HERE/'env_gate.mjs'
roles=measure.roles
housekeeping,ownership,SingleLifeOwner=measure.housekeeping,measure.ownership,measure.SingleLifeOwner
environment,supervisor=measure.environment,measure.supervisor
epoch=types.SimpleNamespace(supervisor=supervisor)
LIMITS=dict(pipelineSeconds=900,collectionSeconds=650,lifeSeconds=180,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)
NAMES=['old1','off1','on1','old4','off4','on4']
CASES=['profile-35','profile-08','profile-43']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory']
ENV_KEY='ROOK2_DEMANDED_INFLUENCE_CACHE'
MIN_CPU_WALL=.80

def environment_for(name):return {ENV_KEY:'1' if name.startswith('on') else '0'}
def selected_environment(data):
    prefix=(ENV_KEY+'=').encode();values=[part[len(prefix):].decode('ascii') for part in data.split(b'\0') if part.startswith(prefix)]
    assert len(values)==1 and values[0] in ['0','1'],'selected native env missing/duplicate/invalid'
    return values[0]
def capture_native_environment(pid,supervisor_pid,expected,expected_argv):
    def identity():
        fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
        assert int(fields[1])==supervisor_pid
        image=os.readlink(f'/proc/{pid}/exe');ticks=fields[19];assert ticks.isdigit() and int(ticks)>0
        command=Path(f'/proc/{pid}/cmdline').read_bytes();assert command.endswith(b'\0')
        argv=command[:-1].decode('utf8').split('\0');assert argv==expected_argv
        return image,ticks,argv
    before=identity();value=selected_environment(Path(f'/proc/{pid}/environ').read_bytes());after=identity()
    assert before==after and value==expected[ENV_KEY]
    return dict(key=ENV_KEY,value=value,native_pid=pid,start_ticks=after[1],image=after[0],argv=after[2],observed_monotonic_ns=str(time.monotonic_ns()),source='actual-native-proc-environ-before-first-input')
# Rebind only copied function globals; preserve every reused namespace/baseline.
placement_globals=dict(measure.audit_placement.__globals__,GATE=GATE,IDLE_GATE=HERE/'life.py')
_base_placement=types.FunctionType(measure.audit_placement.__code__,placement_globals,measure.audit_placement.__name__,measure.audit_placement.__defaults__,measure.audit_placement.__closure__)
def audit_placement(directory,native,hashes):
    result=_base_placement(directory,native,hashes);gate=read(directory/'native.json.input-gate.json');launch=read(directory/'launch.json')
    name=launch['step']['variant'] if 'step' in launch else launch['variant'];expected=environment_for(name)
    witness=gate['native_environment'];assert set(witness)=={'key','value','native_pid','start_ticks','image','argv','observed_monotonic_ns','source'}
    assert witness['key']==ENV_KEY and witness['value']==expected[ENV_KEY] and witness['native_pid']==native['native_pid'] and witness['image']==native['engine'] and witness['argv']==native['argv']
    assert witness['source']=='actual-native-proc-environ-before-first-input' and witness['start_ticks'].isdigit() and int(witness['start_ticks'])>0
    ready=read(directory/'native.json.ready');assert int(ready['ready_monotonic_ns'])<=int(witness['observed_monotonic_ns'])<=int(gate['release_monotonic_ns'])
    if gate['implementation']=='node-sync':
        config=read(directory/'tap-config.json');assert config['nativeEnvironmentExpected']==expected
        assert config['nativeArgvExpected']==native['argv']
        assert read(directory/'wire/receipt.json')['native']['startTicks']==witness['start_ticks']
    return dict(result,nativeEnvironment=witness)
native_globals=dict(measure.native_receipt.__globals__,audit_placement=audit_placement)
native_receipt=types.FunctionType(measure.native_receipt.__code__,native_globals,measure.native_receipt.__name__,measure.native_receipt.__defaults__,measure.native_receipt.__closure__)
lifetime_globals=dict(measure.audit.lifetime.__globals__,TAP=TAP,native_receipt=native_receipt)
audit=types.SimpleNamespace(lifetime=types.FunctionType(measure.audit.lifetime.__code__,lifetime_globals,measure.audit.lifetime.__name__,measure.audit.lifetime.__defaults__,measure.audit.lifetime.__closure__))
UTIL=module('demanded_cache_screen_h8_saved_utilities',measure.SAVED/'audit.py',sys.modules[__name__])
def context_checks():
    assert native_receipt.__globals__['HELPERS']==_base_placement.__globals__['HELPERS']==set(H)
    assert native_receipt.__globals__['ACCOUNT']==_base_placement.__globals__['ACCOUNT']==ACCOUNT
    assert _base_placement.__globals__['GATE']==GATE and _base_placement.__globals__['IDLE_GATE']==HERE/'life.py'
    assert measure.audit_placement.__globals__['GATE']!=GATE and measure.audit_placement.__globals__['IDLE_GATE']!=HERE/'life.py'
    assert native_receipt.__globals__['audit_placement'] is audit_placement
    assert audit.lifetime.__globals__['native_receipt'] is native_receipt and audit.lifetime.__globals__['TAP']==TAP
    assert UTIL.housekeeping.__globals__['c'] is UTIL.owned.__globals__['c'] is sys.modules[__name__]
    assert UTIL.owned.__globals__['c'].LIMITS==LIMITS
def variants():
    return {name:dict(path=str(OLD if name.startswith('old') else IMAGE),sha256=OLD_SHA if name.startswith('old') else IMAGE_SHA,
        budget=int(name[-1]),options=['--threads='+name[-1],*FLAGS]+(['--tt-prefetch'] if name.endswith('4') else []),
        coldColorsReport=False,nativeEnvironment=environment_for(name)) for name in NAMES}
def schedule():
    rows=[]
    for repeat in range(7):
        for index,case in enumerate(CASES):
            offset=index if repeat==0 else (index+repeat-1)%6
            for slot in range(6):rows.append(dict(ordinal=len(rows),case=case,variant=NAMES[(slot+offset)%6],warmup=repeat==0,repeat=repeat,slot=slot))
    assert len(rows)==126 and sum(r['warmup'] for r in rows)==18
    assert len({(r['case'],r['variant'],r['repeat']) for r in rows})==126
    for case in CASES:
        for name in NAMES:
            selected=[r for r in rows if r['case']==case and r['variant']==name and not r['warmup']]
            assert [r['repeat'] for r in selected]==[1,2,3,4,5,6] and sorted(r['slot'] for r in selected)==list(range(6))
    return rows
def name_of(row):return measure.name_of(row)
def guard_record(label,row):
    assert variants()[label['variant']]['budget']==1
    cpu,wall=row['wholeCpuSeconds'],row['wholeWallNs']
    assert type(cpu) in [int,float] and math.isfinite(cpu) and cpu>=0
    assert type(wall) is int and wall>0
    ratio=cpu/(wall/1e9);assert math.isfinite(ratio)
    return dict(ordinal=label['ordinal'],case=label['case'],variant=label['variant'],repeat=label['repeat'],warmup=label['warmup'],
        wholeCpuSeconds=cpu,wholeWallNs=wall,cpuToWholeWallRatio=ratio,minimum=MIN_CPU_WALL,accepted=ratio>=MIN_CPU_WALL)
def reparse_guards(state,rows):
    expected=[guard_record(label,row) for label,row in zip(schedule(),rows) if variants()[label['variant']]['budget']==1]
    assert len(rows)==126 and len(expected)==63 and state['environmentGuards']==expected
    assert all(r['accepted'] for r in expected),'one-thread CPU/wall environment guard rejected'
    return expected
def admission(require_final=True):
    context_checks();assert sha(TERMINAL)==TERMINAL_SHA and sha(IMAGE)==IMAGE_SHA and sha(OLD)==OLD_SHA
    assert sha(COMPILER_REVIEW)==COMPILER_REVIEW_SHA and sha(CLOSURE)==CLOSURE_SHA
    t,close=read(TERMINAL),read(CLOSURE);ready=admit.source()
    assert close['completeAdmission'] and close['completeRawEvidence'] and close['selectedNumericControlsPass'] and close['independentTerminalComplete']
    assert close['parentAccepted'] is True and close['rawCollectorAccepted'] is False
    assert close['backendReview']['parentAccepted'] is True and close['backendReview']['rawCollectorAccepted'] is False
    assert close['backendReview']['summary']['parentReview']==bind(COMPILER_REVIEW)
    assert close['sourceReady']==bind(READY) and close['candidateImage']==bind(IMAGE) and close['retainedGeneric']==bind(OLD)
    assert t['complete'] and t['terminalPipelineVerified'] and t['sourceFiles']==78 and t['expectedExecutions']==t['totalPassedExecutions']==12
    assert t['sourceReady']==bind(READY) and t['image']==bind(IMAGE) and t['retained']['image']==bind(OLD)
    assert sorted(test for row in t['tests'].values() for test in row['passed'])==sorted(test for g in admit.groups() for test in g['expectedTests'])
    assert all(not row['ignored'] for row in t['tests'].values())
    assert len(ready['sourceBefore'])==76 and len(ready['sourceAfter'])==78
    for name in ['src/colors_worker.rs','src/cache_peer_worker.rs','src/influence/coherent.rs','src/pawn_structure.rs','src/remembered.rs']:assert ready['sourceAfter'][name]==ready['sourceBefore'][name]
    receipt,options=admit.admit_build(ADMITTED/'candidate-build');assert receipt['binary_output']['sha256']==IMAGE_SHA and options==t['actualEffectiveOptions']
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for path,digest in close['protectedCheckedArtifacts'].items():assert sha(path)==digest,path
    for item in close['externalEvidence'].values():assert sha(item['path'])==item['sha256']
    owner=read(close['externalEvidence']['actualTerminalWaitReceipt']['path']);assert owner['complete'] and owner['failure'] is None
    assert owner['wait']['exit']==owner['wait']['waitStatus']==0 and close['ownership']['joinedControllerWait']['exitCode']==0
    return dict(terminalAudit=bind(TERMINAL),sourceReady=bind(READY),sourceProof=bind(admit.REVIEW),parentSourceReview=bind(admit.PARENT_REVIEW),
        image=bind(IMAGE),retainedImage=bind(OLD),buildReceipt=bind(ADMITTED/'candidate-build/receipt.json'),lowering=close['externalEvidence']['lowering'],
        actualEffectiveOptions=options,retainedEffectiveOptions=t['retained']['effectiveOptions'],codegenIdentityFields=sorted(admit.IDENTITY_FIELDS),
        focusedControlsReused=12,pairedNumericReused=6,sourceFiles=78,baselineSourceFiles=76,closure=bind(CLOSURE),parentCompilerDecision=bind(COMPILER_REVIEW),
        actualTerminalWait=close['ownership']['actualTerminalWait'],protectedCheckedArtifacts=close['protectedCheckedArtifacts'],rawCollectorAcceptedFalsePreserved=True,
        scope='Exact generic images/source, passed12 and reused paired6; parent actual compiler admission. Native environment confirms selected label, not dynamic hit count.')
def ordered_posts():
    oracle=read(SPEC/'replay-oracle.json');counts={row['id']:len(row['posts']) for row in oracle['cases'] if row['id'] in CASES}
    assert set(counts)==set(CASES)
    result=sum(counts[row['case']] for row in schedule());assert result==1470
    return result
def code_paths():
    return sorted(set(admit.code_paths()+[HERE/n for n in ['common.py','pipeline.py','life.py','audit.py','safe_import.py','env_gate.mjs','plan.md']]+[FEAS/'lazy-color-influence-screen/life.py',FEAS/'bmi1-influence-screen/life.py',FEAS/'paired-influence-screen/life.py',measure.SAVED/'life.py',SPEC/'workloads.json',SPEC/'replay-oracle.json',SPEC/'replay-check.mjs',admit.ROOT/'tools/tap_wire.mjs']))
def prospective(require_final=True):
    a=admission(require_final);ready=admit.source();paths=code_paths()+[READY,TERMINAL,IMAGE,OLD,COMPILER_REVIEW,SCOPE,Path(a['buildReceipt']['path']),Path(a['lowering']['path'])]
    paths += list(map(Path,read(TERMINAL)['rawSha256']))
    paths += [SOURCE_ROOT/n for n in ready['sourceAfter']]+[Path(ready['baselineRoot'])/n for n in ready['sourceBefore']]
    preflight=None
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA
        v=read(EXCLUSIVE_PREFLIGHT);assert v['complete'] and v['reservedCpus']==[2,4,6,14]
        assert not v['busyUserThreadsObservedOnReservedCpus'] and all(v['priorPidsAbsent'].values())
        assert v['failure'] is None and v['selfAffinity']==v['housekeepingCpus']==H
        assert v['sampleEndedMonotonicNs']-v['sampleStartedMonotonicNs']>=10**9
        assert sha(PREFLIGHT_SCRIPT)==PREFLIGHT_SCRIPT_SHA and v['sourceScript']==bind(PREFLIGHT_SCRIPT)
        assert v['placementCommon']==bind(ADMISSION/'common.py')
        preflight=bind(EXCLUSIVE_PREFLIGHT);paths += [EXCLUSIVE_PREFLIGHT,PREFLIGHT_SCRIPT]
    elif require_final:raise AssertionError('fresh parent exclusive preflight is not pinned')
    if a['closure'] is not None:
        paths += [CLOSURE]+list(map(Path,read(CLOSURE)['evidence']))+list(map(Path,read(CLOSURE)['protectedCheckedArtifacts']))
    return dict(schema='rook2-demanded-influence-cache-screen-preparation-v1',admission=a,limits=LIMITS,helperCpus=H,reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],
        names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),rotationPolicy='warmup offset=caseIndex; measured rounds1..6 offset=(caseIndex+round-1)%6; every config occupies every measured slot once per case',
        searchLives=126,warmups=18,measuredLives=108,idleLives=6,nativeLives=132,orderedPosts=ordered_posts(),
        newTests=0,newBuilds=0,newTraining=0,newPgo=0,newMerges=0,colorsColdSerialization=False,existingReadinessSamplerUnchanged=True,newObserver=False,newRowCensus=False,
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=MIN_CPU_WALL,includesWarmups=True,observations=63,timing='after saved row/cursor; rejection stops collection and preserves every sample',idleApplicable=False),
        exclusivePreflight=preflight,pendingFinalInputs=[name for name,ready in [('admissionCloseout',a['closure'] is not None),('exclusivePreflight',preflight is not None)] if not ready],
        environmentProof=dict(key=ENV_KEY,source='actual native PID/exe/argv/environment before first input',onlySelectedKeyRecorded=True,labelWitnessNotHitCount=True),workScope='Original strict streams/post-work projection; cache ON/OFF, OFF/old drift and complete ON/old priced separately without causal subtraction. Environment label is not hit count; no cold final N/R ledger or all-work qualification.',
        inputSha256={str(path):sha(path) for path in sorted(set(paths))})
def preparation(path):
    p=read(path);assert not p['pendingFinalInputs'] and p==prospective();return p
