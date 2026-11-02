"""Unchanged72-life repeat after contaminated screen; frozen collectors/auditors reused."""
import importlib.util,math,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.parent/'lazy-color-influence-screen'
spec=importlib.util.spec_from_file_location('lazy_repeat_original_common',ORIGINAL/'common.py')
base=importlib.util.module_from_spec(spec);sys.modules[spec.name]=base;spec.loader.exec_module(base)
for key,value in vars(base).items():
    if not key.startswith('__') and key not in {'HERE','module'}:globals()[key]=value
module=base.module
MIN_CPU_WALL=0.80
PRIOR_CLOSURE=ORIGINAL/'closure.json'
EXCLUSIVE_PREFLIGHT=RAW/'lazy-color-influence-exclusive-preflight-20261102-02.json'
EXCLUSIVE_PREFLIGHT_SHA='8faf5621822f9953c33e43840c827ea7192d622a83c9c7c114d7c0b24f2832ff'
CONTENTION_RECEIPT=RAW/'lazy-color-influence-screen-20261102-01/post-run-contention-receipt.json'
CONTENTION_RECEIPT_SHA='402e6b37eafa22f7395770d364cc7ac9e81a7aaaf0573f02ca27b8470ace60ce'
UTIL=module('lazy_repeat_h8_saved_utilities',measure.SAVED/'audit.py',sys.modules[__name__])
LIFE=module('lazy_repeat_frozen_life',ORIGINAL/'life.py',sys.modules[__name__])
BASE_AUDIT=module('lazy_repeat_frozen_audit',ORIGINAL/'audit.py',sys.modules[__name__])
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
    assert len(rows)==72 and len(expected)==36 and state['environmentGuards']==expected
    assert all(r['accepted'] for r in expected),'one-thread CPU/wall environment guard rejected'
    return expected
def prospective():
    p=base.prospective();prior=read(PRIOR_CLOSURE)
    assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA
    exclusive=read(EXCLUSIVE_PREFLIGHT)
    assert exclusive['complete'] and exclusive['reservedCpus']==[2,4,6,14]
    assert not exclusive['busyUserThreadsObservedOnReservedCpus'] and all(exclusive['priorPidsAbsent'].values())
    assert sha(exclusive['priorPreflight']['path'])==exclusive['priorPreflight']['sha256']
    assert sha(CONTENTION_RECEIPT)==CONTENTION_RECEIPT_SHA and prior['postRunContentionReceipt']==bind(CONTENTION_RECEIPT)
    assert prior['complete'] and prior['performanceDisposition']=='inconclusive_guest_contention'
    assert not prior['performanceConclusive'] and prior['featureDisposition']=='undecided'
    for path,digest in prior['evidence'].items():assert sha(path)==digest,path
    paths=[HERE/n for n in ['common.py','pipeline.py','audit.py','safe_import.py','plan.md']]
    paths += [ORIGINAL/n for n in ['report.md','results.json','closure.json']]
    paths += [EXCLUSIVE_PREFLIGHT,Path(exclusive['priorPreflight']['path'])]+[CONTENTION_RECEIPT]
    p['inputSha256'].update({str(path):sha(path) for path in paths})
    p.update(schema='rook2-lazy-color-influence-screen-repeat-preparation-v1',priorContaminatedClosure=bind(PRIOR_CLOSURE),
        performanceDispositionOfPrior='inconclusive_guest_contention',postRunContentionReceipt=bind(CONTENTION_RECEIPT),newIndependentClock=True,
        environmentGuard=dict(budget=1,minimumCpuToWholeWallRatio=MIN_CPU_WALL,includesWarmups=True,observations=36,
            timing='after each completed life is saved to the native cursor; reject collection and preserve every sample',
            scope='existing whole-native wait4 metrics only; passing does not prove exclusivity or absence of interference'),
        exclusivePreflight='Parent must confirm competing native lane terminal and exclusive CPU14/2/4/6 before release; no native permission is conferred by preparation.')
    return p
def preparation(path):
    p=read(path);assert p==prospective();return p
