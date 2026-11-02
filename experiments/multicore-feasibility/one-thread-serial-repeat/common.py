"""Fixed matched PGO repeat; imports create no native process."""
import importlib.util
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PGO=HERE.parent/'q-entry-position-borrow-own-pgo'
RAW=Path('/home/legolas/rook2-experiments/q-entry-position-borrow-own-pgo-20261102-01')
PRIOR_SHA='3dbf7576b9ec6af87e4e1141a005ccd8a6dac120c0080cc9e6c7be8792d1d7ad'
CANDIDATE_SHA='cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf'
SERIAL_SHA='5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a'
NAMES=['serial1','new1']
SECONDS,LIFE_SECONDS=1800,180


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


pgo=module('serial_repeat_saved_pgo_common',PGO/'common.py')
sha,read,write=pgo.sha,pgo.read,pgo.write
ROOT,HELPERS,SPEC=pgo.ROOT,pgo.HELPERS,pgo.SPEC
ACCOUNT,GATE,TAP=pgo.ACCOUNT,pgo.GATE,pgo.TAP
housekeeping=pgo.housekeeping
run_lifetime=pgo.run_lifetime
audit,audit_placement=pgo.audit,pgo.audit_placement
readiness=pgo.readiness
housekeeping_audit=pgo.housekeeping_audit
image_layout=pgo.image_layout
METRICS=pgo.METRICS


def cases():
    return pgo.cases()


def variants():
    all_modes=pgo.variants(RAW/'rook2-pgo')
    result={'serial1':all_modes['serial1'],'new1':all_modes['new1']}
    assert list(result)==NAMES
    assert result['serial1']==dict(path=str(pgo.SERIAL_IMAGE),budget=1,options=[],report=False)
    assert result['new1']==dict(path=str(RAW/'rook2-pgo'),budget=1,
        options=['--threads=1','--owner-local-inventory','--q-owner-local-inventory'],report=True)
    return result


def schedule():
    first=[]
    for index,case in enumerate(cases()):
        offset=index%2
        first += [dict(case=case,variant=name,warmup=False,repeat=1)
            for name in NAMES[offset:]+NAMES[:offset]]
    second=[dict(step,repeat=2) for step in reversed(first)]
    result=first+second
    assert len(first)==108 and len(result)==216
    assert len({(step['repeat'],step['case'],step['variant']) for step in result})==216
    return result


def code_paths():
    own=[HERE/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]
    reused=[path for path in pgo.code_paths() if path.is_relative_to(ROOT) or path.is_relative_to(SPEC)]
    repeat=HERE.parent/'q-entry-position-borrow-repeat'
    original=HERE.parent/'q-checker-handoff-repeat'
    ancestor=HERE.parent/'tt-prefetch-repeat'
    return sorted(set(own+reused+[repeat/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]+[original/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]+[ancestor/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]+[pgo.TT/'pipeline.py']))


def prior_evidence():
    assert sha(RAW/'reconciled.json')==PRIOR_SHA
    result,state=read(RAW/'reconciled.json'),read(RAW/'pipeline.json')
    assert result['complete'] and result['duringPipeline'] is False
    assert state['complete'] and state['failure'] is state['active'] is None
    assert result['trainingLives']==324 and result['replayLives']==378 and result['nativeProcesses']==702
    assert result['stageExits']=={row['stage']:row['exit'] for row in state['stages']}
    assert len(state['stages'])==6 and all(row['exit']==0 and row['joined'] for row in state['stages'])
    assert result['pipelineStartMonotonicNs']==state['pipelineStartMonotonicNs']
    assert result['pipelineDeadlineMonotonicNs']==state['pipelineDeadlineMonotonicNs']==state['pipelineStartMonotonicNs']+3600*10**9
    assert state['endedMonotonicNs']<result['terminalAuditMonotonicNs']<state['pipelineDeadlineMonotonicNs']
    prepared=pgo.preparation(PGO/'preparation.json')
    assert sha(PGO/'preparation.json')=='9e74cc45b4e0d07251b787db0466973851b6368e3032e1a08de55b279ad75c73'
    record,use,_=pgo.prepared_run(RAW/'prepared-run.json',PGO/'preparation.json',prepared)
    assert result['source']==prepared['candidateSource']==record['source'] and len(result['source'])==71
    assert use['pgo']['mode']=='profile-use' and use['pgo']['inputs_unchanged']
    for path,digest in result['rawSha256'].items(): assert sha(path)==digest,path
    modes=variants()
    assert sha(modes['new1']['path'])==CANDIDATE_SHA==result['images']['new1']['sha256']
    assert sha(modes['serial1']['path'])==SERIAL_SHA==result['images']['serial1']['sha256']
    assert result['variants']['new1']==modes['new1'] and result['variants']['serial1']==modes['serial1']
    closeout={'report.md':'d493a454add1f24bde558fd263454bc72e5f85fd858e4eb4740c93b7ce9a8b18',
        'results.json':'20d5f3d4e7984f74f27f50c77bc4d18f03b24101a918b0b172020f3f3f26acfb',
        'closure.json':'9fa1f3bb1429f4dfc9c3d2bf80b57047e75d00226d334027941637daa3cb9c59'}
    for name,digest in closeout.items(): assert sha(PGO/name)==digest
    serial_use=read(pgo.SERIAL_BUILD/'receipt.json')
    assert serial_use['binary_output']['sha256']==SERIAL_SHA
    serial_profile=Path(serial_use['pgo']['profile'])
    assert sha(serial_profile)==serial_use['pgo']['input_sha256_before'][str(serial_profile)]
    refs={'priorPipeline':RAW/'pipeline.json','savedAudit':RAW/'reconciled.json',
        'closeout':PGO/'closure.json','results':PGO/'results.json','report':PGO/'report.md',
        'preparation':PGO/'preparation.json','preparedRun':RAW/'prepared-run.json',
        'candidateProfile':RAW/'training/merged.profdata','serialProfile':serial_profile,
        'useBuild':RAW/'use-build/receipt.json','serialUseBuild':pgo.SERIAL_BUILD/'receipt.json',
        'sourceReady':PGO.parent/'q-entry-position-borrow/source-ready.json'}
    return dict(bindings={key:dict(path=str(path),sha256=sha(path)) for key,path in refs.items()},
        originalPipelineComplete=True,priorNativeLives=702,sourceFiles=71,sourceChanges=[],
        images={'serial1':SERIAL_SHA,'new1':CANDIDATE_SHA},
        candidateProfileSha256=result['profileSha256'],serialProfileSha256=sha(serial_profile),
        scope='Exact preserved images/profiles/source; closed702-life evidence reused; no new build/training/profile/merge.')


def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-one-thread-serial-repeat-preparation-v1' and value['reviewedSource'] is True
    assert value['names']==NAMES and value['cases']==cases() and value['schedule']==schedule()
    assert value['variants']==variants() and value['pipelineSeconds']==1800 and value['perLifeSeconds']==180
    assert value['priorEvidence']==prior_evidence()
    for required in code_paths()+[HERE/'plan.md']:
        assert value['codeSha256'][str(required)]==sha(required),required
    for item,digest in value['codeSha256'].items():
        assert sha(item)==digest,item
    assert value['images']=={name:image_layout(Path(mode['path'])) for name,mode in variants().items()}
    return value


def input_hashes(prepared,path):
    # Runtime raw catalogs live only in the external raw root.
    paths=code_paths()+[path]
    paths += [Path(item) for item in prepared['codeSha256']]
    paths += [Path(mode['path']) for mode in variants().values()]
    evidence=prepared['priorEvidence']
    paths += [Path(value['path']) for value in evidence['bindings'].values()]
    return {str(item):sha(item) for item in sorted(set(paths))}
