"""Cold exact-source companion bindings; imports start no native process."""
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SPEC=Path('/home/legolas/king-spec/conformance')
HELPERS=[0,1,2,3,8,9,10,11,12,13]
HOUSEKEEPING=HERE.parent/'coarse-pure-salvage/housekeeping.py'
RAW=Path('/home/legolas/rook2-experiments/tt-prefetch-own-pgo-20261101-01')
CRATE=Path('/home/legolas/rook2-experiments/workspaces/tt-prefetch-20261101-01')
IMAGE=RAW/'rook2-pgo'
IMAGE_SHA='2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9'
PROFILE_SHA='cd2261a85f6abfb78c6718968e411ce5b0305e8088da424e0d0235a8fed4493b'
OLD=HERE.parent/'configured-full-qualification/mandatory'
ADAPTER_PLAN=Path('/home/legolas/rook2-experiments/configured-full-qualification-20261024-01/mandatory/plan.json')
ADAPTER_PLAN_SHA='436458a3f5b81cc8fb7ba2425527b4b5dde81e41a804f7e52c2f85ef2a614a32'
CAPTURE=ROOT/'experiments/first-main-cutoff-correction/capture.mjs'
OPTIONAL={'output.analysisCandidateReport','search.analysisRootSequence'}

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):return json.loads(Path(path).read_text())
def put(path,value):
    with Path(path).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def inventory():
    files,excluded,ids,operations=[],[],set(),set()
    for path in sorted((SPEC/'fixtures').glob('*.json')):
        data=read(path);assert data['version']==1 and data['cases']
        ops=sorted({case['request']['operation'] for case in data['cases']})
        row=dict(path=str(path),sha256=sha(path),cases=len(data['cases']),operations=ops)
        if set(ops)&OPTIONAL:
            assert set(ops)<=OPTIONAL
            excluded.append(row)
        else:
            files.append(row);operations.update(ops)
            for case in data['cases']:
                assert case['id'] not in ids;ids.add(case['id'])
    assert len(files)==115 and len(ids)==7673 and len(operations)==117
    assert {op for row in excluded for op in row['operations']}==OPTIONAL
    return dict(files=files,excludedOptionalFiles=excluded,mandatoryCases=len(ids),
        mandatoryOperations=sorted(operations),optionalOperations=sorted(OPTIONAL),
        inventoryBasis='Current released fixtures, excluding only the two optional analysis operations')

def adapter_source():
    assert sha(ADAPTER_PLAN)==ADAPTER_PLAN_SHA
    source=read(ADAPTER_PLAN)['diagnosticSource']
    actual=[ROOT/'diagnostic/Cargo.toml',ROOT/'diagnostic/Cargo.lock']
    actual += sorted(p for p in (ROOT/'diagnostic/src').rglob('*') if p.is_file())
    assert len(source)==43 and set(source)=={str(p.relative_to(ROOT)) for p in actual}
    for name,digest in source.items():assert sha(ROOT/name)==digest,name
    for path in actual:
        if path.suffix=='.rs':
            text=path.read_text()
            for setter in ['set_threads(','set_threads_with_affinity(','set_tt_prefetch(',
                'set_owner_local_inventory(','set_q_owner_local_inventory(']:assert setter not in text,path
    return source

def reused_evidence(source):
    """Reuse completed source70 controls and ordinary evidence, never old mandatory results."""
    tt=HERE.parent/'tt-prefetch'
    initial=Path('/home/legolas/rook2-experiments/tt-prefetch-20261101-01')
    prepared=read(tt/'preparation.json');state=read(initial/'pipeline.json')
    assert prepared['candidateSource']==source
    assert state['complete'] is False and state['failure']=="AssertionError(('lowering', 1))"
    rows=[]
    for index,name in enumerate(['tt-prefetch','transaction-fallback']):
        record=state['stages'][index];cfg=prepared['focused'][index]
        assert record['stage']==f'tests-{index:02d}-{name}' and record['exit']==0 and record['joined']
        assert record['passedTests']==cfg['expectedTests'] and len(record['passedTests'])==7
        directory=initial/f'stage-{record["stage"]}'
        assert sha(directory/'stdout')==record['stdoutSha256'] and sha(directory/'stderr')==record['stderrSha256']
        assert re.findall(r'^test (\S+) \.\.\. ok$',(directory/'stdout').read_text(),re.M)==cfg['expectedTests']
        rows.append(dict(name=record['stage'],executions=7,features=cfg['features'],
            stdout=str(directory/'stdout'),stdoutSha256=sha(directory/'stdout'),
            stderr=str(directory/'stderr'),stderrSha256=sha(directory/'stderr')))
    behavior=HERE.parent/'tt-prefetch-behavior/closure.json';closed=read(behavior)
    assert closed['complete'] and closed['exactImageSha256']==IMAGE_SHA
    assert closed['completeFocusedReplay'] and not closed['completeGameplayQualification']
    assert closed['mode']==['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
    for path,digest in closed['bindings'].items():assert sha(path)==digest,path
    repeat=HERE.parent/'tt-prefetch-repeat/closure.json';repeated=read(repeat)
    assert repeated['complete'] and repeated['selectedConfiguration']['imageSha256']==IMAGE_SHA
    for path,digest in repeated['bindings'].items():assert sha(path)==digest,path
    return dict(ttControls=dict(path=str(initial/'pipeline.json'),sha256=sha(initial/'pipeline.json'),
            preparation=str(tt/'preparation.json'),preparationSha256=sha(tt/'preparation.json'),
            executions=14,rows=rows,originalLoweringFailurePreserved=True),
        ordinaryBehavior=dict(path=str(behavior),sha256=sha(behavior),sameExactImage=True),
        originalReplayEvidence=dict(path=str(repeat),sha256=sha(repeat)),
        scope='Source70 TT controls and exact PGO replay/regular12 remain separately scoped; no component request enables the ordinary runtime options')

def verify(plan):
    assert plan['schema']=='rook2-tt-prefetch-mandatory-v1'
    assert plan['ordinaryImage']==str(IMAGE) and sha(IMAGE)==plan['ordinarySha256']==IMAGE_SHA
    assert sha(RAW/'training/merged.profdata')==plan['ordinaryProfileSha256']==PROFILE_SHA
    assert plan['helperCpus']==HELPERS and plan['selection']==str(Path(plan['rawRoot'])/'selection.json')
    assert read(plan['selection'])==inventory()
    for path,digest in plan['pins'].items():assert sha(path)==digest,path
    for name,digest in plan['engineSource'].items():
        for root in ['worktree','engineArchive','repo']:assert sha(Path(plan[root])/name)==digest,(root,name)
    for name,digest in plan['diagnosticSource'].items():
        assert sha(Path(plan['worktree'])/name)==sha(Path(plan['adapterRoot'])/name)==digest,name
    artifacts=Path(plan['rawRoot'])/'artifacts.json'
    if artifacts.exists():
        actual=read(artifacts)['diagnostic'];assert actual['path']==plan['diagnosticImage']
        assert sha(actual['path'])==actual['sha256']
