"""Fixed matched PGO repeat; imports create no native process."""
import importlib.util
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PGO=HERE.parent/'tt-prefetch-own-pgo'
RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01')
PRIOR=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-saved-audit-20261101-02')
PRIOR_SHA='80859994d751d33a3160c1ff6989ca15d7e7db405e72c29bece6f601733d4f98'
CANDIDATE_SHA='2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9'
RETAINED_SHA='c242f0e498ceeddb9aa2532cbace46730ffebcb6a0e756274179b3297c1b40da'
NAMES=['retained3','off3','on3']
SECONDS,LIFE_SECONDS=1800,180


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


pgo=module('tt_repeat_saved_pgo_common',PGO/'common.py')
sha,read,write=pgo.sha,pgo.read,pgo.write
ROOT,HELPERS,SPEC=pgo.ROOT,pgo.HELPERS,pgo.SPEC
ACCOUNT,GATE,TAP=pgo.ACCOUNT,pgo.GATE,pgo.TAP
housekeeping=pgo.housekeeping
run_lifetime=pgo.run_lifetime
audit,audit_placement=pgo.audit,pgo.audit_placement
readiness,readiness_summary=pgo.readiness,pgo.readiness_summary
housekeeping_audit=pgo.housekeeping_audit
image_layout=pgo.image_layout
METRICS=pgo.METRICS


def cases():
    return pgo.cases()


def variants():
    all_modes=pgo.variants(RAW/'rook2-pgo')
    return {name:all_modes[name] for name in NAMES}


def schedule():
    first=[]
    for index,case in enumerate(cases()):
        offset=index%3
        first += [dict(case=case,variant=name,warmup=False,repeat=1)
            for name in NAMES[offset:]+NAMES[:offset]]
    second=[dict(step,repeat=2) for step in reversed(first)]
    result=first+second
    assert len(first)==162 and len(result)==324
    return result


def code_paths():
    own=[HERE/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]
    reused=[path for path in pgo.code_paths() if path.is_relative_to(ROOT) or path.is_relative_to(SPEC)]
    return sorted(set(own+reused+[PGO/'repair_saved_audit.py',PGO/'repair_saved_audit_v2.py',pgo.TT/'pipeline.py']))


def prior_evidence():
    assert sha(PRIOR/'result.json')==PRIOR_SHA
    result,receipt=read(PRIOR/'result.json'),read(PRIOR/'receipt.json')
    assert result['complete'] and receipt['complete'] and receipt['failure'] is None
    assert receipt['resultSha256']==PRIOR_SHA
    assert result['originalPipelineComplete'] is False and result['originalAuditExit']==1
    assert result['originalAuditFailure']=="KeyError('dispatches')"
    state=read(RAW/'pipeline.json')
    assert state['complete'] is False and state['failure']=="AssertionError(('comparison-audit', 1))"
    assert [row['exit'] for row in state['stages']]==[0,0,0,0,0,1]
    assert result['trainingLives']==324 and result['replayLives']==540
    assert result['savedAuditFinishedMonotonicNs']<receipt['endedMonotonicNs']<state['pipelineDeadlineMonotonicNs']
    for path,digest in result['rawSha256'].items():
        assert sha(path)==digest,path
    for path,digest in receipt['inputSha256'].items():
        assert sha(path)==digest,path
    assert sha(RAW/'rook2-pgo')==CANDIDATE_SHA==result['images']['on3']['sha256']
    assert sha(pgo.RETAINED_IMAGE)==RETAINED_SHA==result['images']['retained3']['sha256']
    assert sha(RAW/'training/merged.profdata')==result['profileSha256']
    use=read(RAW/'use-build/receipt.json')
    assert use['binary_output']['sha256']==CANDIDATE_SHA and use['source_sha256_before']==use['source_sha256_after']==result['source']
    assert use['pgo']['mode']=='profile-use' and use['pgo']['inputs_unchanged']
    assert use['pgo']['profile']==str(RAW/'training/merged.profdata')
    assert use['pgo']['input_sha256_before']==use['pgo']['input_sha256_after']
    assert use['pgo']['input_sha256_before'][str(RAW/'training/merged.profdata')]==result['profileSha256']
    return dict(originalPipeline=dict(path=str(RAW/'pipeline.json'),sha256=sha(RAW/'pipeline.json'),
            complete=False,failure=state['failure'],originalAuditExit=1,originalAuditFailure=result['originalAuditFailure']),
        savedAudit=dict(path=str(PRIOR/'result.json'),sha256=PRIOR_SHA,complete=True),
        savedAuditReceipt=dict(path=str(PRIOR/'receipt.json'),sha256=sha(PRIOR/'receipt.json')),
        priorRepair=result['priorRepair'],profile=dict(path=str(RAW/'training/merged.profdata'),sha256=result['profileSha256']),
        useBuild=dict(path=str(RAW/'use-build/receipt.json'),sha256=sha(RAW/'use-build/receipt.json')),
        sourceFiles=len(result['source']),sourceChanges=[],scope='Preserved exact images; prior864-life audit reused, no native/profile rerun')


def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-tt-prefetch-matched-repeat-preparation-v1' and value['reviewedSource'] is True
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
    paths += [Path(evidence[key]['path']) for key in ['originalPipeline','savedAudit','savedAuditReceipt','profile','useBuild']]
    return {str(item):sha(item) for item in sorted(set(paths))}
