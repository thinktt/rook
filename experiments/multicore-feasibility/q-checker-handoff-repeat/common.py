"""Fixed matched PGO repeat; imports create no native process."""
import importlib.util
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PGO=HERE.parent/'q-checker-handoff-own-pgo'
RAW=Path('/home/legolas/rook2-experiments/q-checker-handoff-own-pgo-20261102-01')
PRIOR_SHA='f331b3f5d4360002777e8c9c93b915397e0b44bfb068d2d45a199fd6f2ae4066'
CANDIDATE_SHA='9287c579635cc224c84449fc59a74f632db0d2859110cb561935cd88bca5348b'
PREVIOUS_SHA='2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9'
NAMES=['previous3','new3']
SECONDS,LIFE_SECONDS=1800,180


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


pgo=module('checker_repeat_saved_pgo_common',PGO/'common.py')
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
    result={'previous3':all_modes['previous3'],'new3':all_modes['on3']}
    assert list(result)==NAMES
    for value in result.values():
        assert value['budget']==3 and value['report'] is True
        assert value['options']==['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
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
    original=HERE.parent/'tt-prefetch-repeat'
    return sorted(set(own+reused+[original/name for name in ['common.py','pipeline.py','reconcile.py','freeze_source.py']]+[pgo.TT/'pipeline.py']))


def prior_evidence():
    assert sha(RAW/'reconciled.json')==PRIOR_SHA
    result,state=read(RAW/'reconciled.json'),read(RAW/'pipeline.json')
    assert result['complete'] and result['duringPipeline'] is False
    assert state['complete'] and state['failure'] is state['active'] is None
    assert result['trainingLives']==324 and result['replayLives']==540 and result['nativeProcesses']==864
    assert result['stageExits']=={row['stage']:row['exit'] for row in state['stages']}
    assert len(state['stages'])==6 and all(row['exit']==0 and row['joined'] for row in state['stages'])
    assert result['pipelineStartMonotonicNs']==state['pipelineStartMonotonicNs']
    assert result['pipelineDeadlineMonotonicNs']==state['pipelineDeadlineMonotonicNs']==state['pipelineStartMonotonicNs']+3600*10**9
    assert state['endedMonotonicNs']<result['terminalAuditMonotonicNs']<state['pipelineDeadlineMonotonicNs']
    prepared=pgo.preparation(PGO/'preparation.json')
    assert sha(PGO/'preparation.json')=='a8cf19c1c1340e7d84440bd7aa305a180631b17a581732a9fffbebeef8244d27'
    record,use,_=pgo.prepared_run(RAW/'prepared-run.json',PGO/'preparation.json',prepared)
    assert result['source']==prepared['candidateSource']==record['source'] and len(result['source'])==71
    assert use['pgo']['mode']=='profile-use' and use['pgo']['inputs_unchanged']
    for path,digest in result['rawSha256'].items(): assert sha(path)==digest,path
    modes=variants()
    assert sha(modes['new3']['path'])==CANDIDATE_SHA==result['images']['on3']['sha256']
    assert sha(modes['previous3']['path'])==PREVIOUS_SHA==result['images']['previous3']['sha256']
    assert result['variants']['on3']==modes['new3'] and result['variants']['previous3']==modes['previous3']
    closeout={'report.md':'3bc842a459150f760850d039eb7362a07151d4c8d4abc89ce6eba66c0be52fb0',
        'results.json':'a344a4d6d26fe4e00bd4fb7f40a0196faab27adffe56d0321dd82c12f0613341',
        'closure.json':'457ec89c75872e7f2a0c41dfb6e773a9d38299c680de25eeb70acf5de9ecebae'}
    for name,digest in closeout.items(): assert sha(PGO/name)==digest
    previous_use=read(pgo.PREVIOUS_BUILD/'receipt.json')
    assert previous_use['binary_output']['sha256']==PREVIOUS_SHA
    previous_profile=Path(previous_use['pgo']['profile'])
    assert sha(previous_profile)==previous_use['pgo']['input_sha256_before'][str(previous_profile)]
    refs={'priorPipeline':RAW/'pipeline.json','savedAudit':RAW/'reconciled.json',
        'closeout':PGO/'closure.json','results':PGO/'results.json','report':PGO/'report.md',
        'preparation':PGO/'preparation.json','preparedRun':RAW/'prepared-run.json',
        'candidateProfile':RAW/'training/merged.profdata','previousProfile':previous_profile,
        'useBuild':RAW/'use-build/receipt.json','previousUseBuild':pgo.PREVIOUS_BUILD/'receipt.json',
        'sourceReady':PGO.parent/'q-checker-handoff/source-ready-v2.json'}
    return dict(bindings={key:dict(path=str(path),sha256=sha(path)) for key,path in refs.items()},
        originalPipelineComplete=True,priorNativeLives=864,sourceFiles=71,sourceChanges=[],
        images={'previous3':PREVIOUS_SHA,'new3':CANDIDATE_SHA},
        candidateProfileSha256=result['profileSha256'],previousProfileSha256=sha(previous_profile),
        scope='Exact preserved images/profiles/source; closed864-life evidence reused; no new build/training/profile/merge.')


def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-q-checker-handoff-matched-repeat-preparation-v1' and value['reviewedSource'] is True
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
