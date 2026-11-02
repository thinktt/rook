"""Cold prototype actual-child map report; separate from native wait4 receipts."""
from pathlib import Path
SCHEMA='rook2-actual-child-map-v1'
ENV='ROOK2_ACTUAL_CHILD_MAP_REPORT'
SOURCE_READY=Path('/home/legolas/rook2-experiments/workspaces/actual-child-map-20261101-02/source-ready.json')
SOURCE_READY_SHA='8317655839b9c987022a40c08a1ce2716175e5623af162f8771b0c085bfc0bdf'
COUNTERS=['eligible','submitted','busy','demand_ready','demand_late','no_map','supplied','completed','used','discarded',
    'worker_started','worker_completed','epochs','max_outstanding','outstanding']


def uint(value,bits=64):
    assert type(value) is int and 0<=value<2**bits
    return value


def validate(value,native,budget,expected_work=None):
    assert budget in [3,4] and value['schema']==SCHEMA
    assert type(value['owner_pid']) is int and value['owner_pid']==native['native_pid']>0
    work=value['native_work']
    assert set(work)=={'N','R'}
    for count in work.values():uint(count)
    if expected_work is not None:
        assert set(expected_work)=={'N','R'}
        for count in expected_work.values():uint(count)
        assert work==expected_work,'exact owner N/R differs from explicit reference'
    common={'schema','enabled','owner_pid','native_work'}
    if budget==3:
        assert set(value)==common and value['enabled'] is False
        return value
    fields=common|{'valid','closed','errors','requested_threads','configured_threads','helper_name','helper_tid','helper_cpu',
        'helper_affinity_count','position_bytes','map_bytes'}|set(COUNTERS)
    assert set(value)==fields and value['enabled'] is True
    assert value['valid'] is True and value['closed'] is True and uint(value['errors'])==0
    assert uint(value['requested_threads'])==uint(value['configured_threads'])==4
    assert value['helper_name']=='rook2-map-child'
    assert type(value['helper_tid']) is int and value['helper_tid']>0
    assert uint(value['helper_cpu'])==2 and uint(value['helper_affinity_count'])==1
    observed=native['native_post_exec']
    tids=[tid for tid,name in observed['task_names'].items() if name=='rook2-map-child']
    assert len(tids)==1 and int(tids[0])==value['helper_tid'] and value['helper_tid']!=value['owner_pid']
    assert observed['task_affinities'][tids[0]]==[2]
    assert uint(value['position_bytes'])==160 and uint(value['map_bytes'])==128
    for key in COUNTERS:uint(value[key])
    assert value['outstanding']==0 and value['max_outstanding']<=1
    assert value['max_outstanding']==(1 if value['submitted'] else 0)
    assert value['eligible']==value['submitted']+value['busy']
    assert value['submitted']==value['completed']==value['used']+value['discarded']
    assert value['submitted']==value['demand_ready']+value['demand_late']+value['no_map']+value['supplied']
    assert value['worker_started']==value['worker_completed']==value['completed']
    assert value['used']==value['demand_ready']
    return value


def check_file(directory,plan,row,native,read,sha):
    declaration=plan['actualChildMapReport']
    path=Path(declaration['path'])
    assert path==directory/'actual-child-map.json' and path.is_absolute()
    requested=declaration['requested']
    assert type(requested) is bool
    env=read(directory/'environment.json')
    assert set(env)=={'schema','colorsReport','actualChildMapReport'}
    assert env['schema']=='rook2-four-thread-cold-environment-v1'
    assert env['actualChildMapReport']==declaration['environment']
    assert env['colorsReport']=={'ROOK2_COLORS_REPORT':str(directory/'colors.json')}
    if not requested:
        assert declaration['environment']=={} and declaration['expectedNativeWork'] is None
        assert row['actualChildMapReport'] is None and not path.exists() and not path.is_symlink()
        return None
    assert declaration['environment']=={ENV:str(path)}
    assert declaration['expectedEnabled'] is (plan['threadBudget']==4)
    assert declaration['sourceReady']==dict(path=str(SOURCE_READY),sha256=SOURCE_READY_SHA)
    assert sha(SOURCE_READY)==SOURCE_READY_SHA
    assert path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=1024*1024
    payload=read(path)
    assert row['actualChildMapReport']==dict(path=str(path),sha256=sha(path),report=payload)
    return validate(payload,native,plan['threadBudget'],declaration['expectedNativeWork'])


def validate_campaign_work(lives,expected_cases):
    """Mandatory prototype3/4 exact N/R parity; order-independent, no engines."""
    expected=list(expected_cases)
    assert expected and len(expected)==len(set(expected))
    grouped={case:{3:[],4:[]} for case in expected}
    seen=set();images=set();retained=0
    for life in lives:
        assert life['schema']=='rook2-four-thread-single-life-audit-v1'
        assert life['complete'] is True and life['case'] in grouped
        assert life['directory'] not in seen
        seen.add(life['directory'])
        report=life['actualChildMapReport']
        if report is None:
            assert life['actualThreads']==3 and life['prototypeReportRequested'] is False and life['nativeWork'] is None
            retained+=1
            continue
        assert life['prototypeReportRequested'] is True
        budget=life['actualThreads']
        assert budget in [3,4]
        payload=report['report']
        assert life['nativeWork']==payload['native_work']
        validate(payload,dict(native_pid=life['nativePid'],native_post_exec=dict(
            task_names=life['taskNames'],task_affinities=life['taskAffinities'])),budget)
        grouped[life['case']][budget].append(payload['native_work'])
        images.add(life['imageSha256'])
    assert len(images)==1,'prototype3/4 must use the same reviewed image'
    rows=[]
    for case,budgets in grouped.items():
        assert budgets[3] and budgets[4],('missing prototype3/4 exact N/R reference',case)
        values={(work['N'],work['R']) for work in budgets[3]+budgets[4]}
        assert len(values)==1,('prototype3/4 exact owner N/R differ',case)
        n,r=next(iter(values))
        rows.append(dict(case=case,N=n,R=r,candidate3Lives=len(budgets[3]),candidate4Lives=len(budgets[4])))
    return dict(complete=True,campaignNativeWorkParityVerified=True,prototypeImageSha256=next(iter(images)),
        cases=rows,retainedNoReportLives=retained,
        scope='Necessary campaign acceptance gate only; full oracle/placement/lifecycle/image/schedule audit remains required')
