"""Fixed actual-child-map campaign inputs; no search/build at import."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PLACEMENT=HERE.parent/'four-thread-placement'
sys.path.insert(0,str(PLACEMENT))
import audit
import map_report
RAW=Path('/home/legolas/rook2-experiments')
H8=[0,1,8,9,10,11,12,13]
CASES=['profile-35','profile-08','profile-43']
NAMES=['retained3','candidate3','candidate4']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory']
CANDIDATE=RAW/'actual-child-map-generic-20261102-01/rook2-candidate'
CANDIDATE_SHA='3177eafd18df237cd40f2edf24ad52d3e19a5e350d3d9698ce3d1623f73b3065'
RETAINED=RAW/'single-owner-20261028-01/rook2-candidate'
RETAINED_SHA='d71c4f9fa662af73c81d891f16c2b56ded2d2ccfbe982ed5ae81829a14fd573d'
SMOKE=RAW/'actual-child-map-smoke-20261102-01'
SYNTHETIC=RAW/'four-thread-synthetic-negatives-20261102-02'
FAILED_SYNTHETIC=RAW/'four-thread-synthetic-negatives-20261102-01'
LIMITS=dict(pipelineSeconds=1800,collectorSeconds=180,searchStageSeconds=198,idleSeconds=30,idleStageSeconds=48,finalAuditSeconds=60)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);pending=path.with_suffix(path.suffix+'.pending')
    with pending.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n')
    pending.replace(path)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def configs():
    return {name:dict(image=str(RETAINED if name=='retained3' else CANDIDATE),
        imageSha256=RETAINED_SHA if name=='retained3' else CANDIDATE_SHA,
        budget=4 if name=='candidate4' else 3,report=name!='retained3',
        options=['--threads='+('4' if name=='candidate4' else '3')]+(['--experimental-actual-child-map'] if name=='candidate4' else [])+FLAGS)
        for name in NAMES}

def schedule():
    rows=[]
    for round_no in range(4):
        cases=CASES if round_no==0 else CASES[(round_no-1)%3:]+CASES[:(round_no-1)%3]
        for case in cases:
            ci=CASES.index(case);rotation=ci+(round_no-1 if round_no else 0)
            for slot in range(3):
                rows.append(dict(ordinal=len(rows),warmup=round_no==0,round=round_no,case=case,
                    config=NAMES[(slot+rotation)%3],slot=slot))
    assert len(rows)==36
    return rows

def life_name(row):return 'life-%02d-%s-%s'%(row['ordinal'],row['config'],row['case'])
def source_inputs():
    ready=read(map_report.SOURCE_READY)
    assert sha(map_report.SOURCE_READY)==map_report.SOURCE_READY_SHA
    root=Path(ready['sourceRoot']);baseline=Path(ready['baselineRoot'])
    paths=[map_report.SOURCE_READY,root/ready['proofDocument'],root/ready['syncRepair'],Path(ready['parentSourceReady']['path'])]
    for key,tree in [('sourceAfter',root),('sourceBefore',baseline)]:
        actual={str(p.relative_to(tree)):sha(p) for p in [tree/'Cargo.toml',tree/'Cargo.lock',*sorted((tree/'src').rglob('*.rs'))]}
        assert actual==ready[key]
        paths += [tree/name for name in actual]
    for field in ['referencesSha256','priorFailureSha256']:
        for path,digest in ready[field].items():assert sha(path)==digest;paths.append(Path(path))
    return paths

def admission_paths():
    smoke=read(SMOKE/'result.json')
    assert smoke['complete'] and smoke['failure'] is None and smoke['deadlineSatisfied'] and not smoke['signals']
    assert smoke['nativeWorkParity']['campaignNativeWorkParityVerified'] and smoke['housekeepingRestored'] is not None
    assert [s['name'] for s in smoke['stages']]==['candidate3','audit3','candidate4','audit4']
    assert all(s['exit']==0 and 'failure' not in s for s in smoke['stages'])
    synthetic=read(SYNTHETIC/'result.json');assert synthetic['complete'] and synthetic['deadlineSatisfied'] and synthetic['failure'] is None
    assert synthetic['sourceBefore']==synthetic['sourceAfter'] and not synthetic['remainingDirectChildren']
    assert len(synthetic['cases'])==10 and all(r['complete'] and r['noGateRelease'] and r['nativeReceivedBytes']==0 and r['cleanup']['complete'] for r in synthetic['cases'])
    failed=read(FAILED_SYNTHETIC/'result.json');assert failed['complete'] is False and failed['failure'] and not failed['remainingDirectChildren']
    assert sha(FAILED_SYNTHETIC/'attempted_source.py')==failed['sourceBefore'][str(PLACEMENT/'synthetic_gate_controls.py')]
    build=read(CANDIDATE.parent/'result.json');assert build['complete'] and build['exit']==0 and build['imageSha256']==CANDIDATE_SHA
    paths=[SMOKE/'result.json',CANDIDATE.parent/'result.json',CANDIDATE.parent/'build/receipt.json',
        RETAINED.parent/'candidate-build/receipt.json',SYNTHETIC/'result.json',FAILED_SYNTHETIC/'result.json',FAILED_SYNTHETIC/'attempted_source.py']
    for state in [smoke,build]:
        for path,digest in state['inputSha256'].items():assert sha(path)==digest;paths.append(Path(path))
    for path,digest in synthetic['sourceBefore'].items():assert sha(path)==digest;paths.append(Path(path))
    paths += [p for p in SMOKE.rglob('*') if p.is_file()]
    paths += [p for p in SYNTHETIC.rglob('*') if p.is_file()]
    paths += [p for p in FAILED_SYNTHETIC.rglob('*') if p.is_file()]
    return paths

def code_paths():
    return audit.code_paths()+[HERE/name for name in ['campaign_common.py','campaign.py','campaign_audit.py','campaign-plan.md','smoke.py','idle.py']]+[
        HERE.parent/'coarse-pure-salvage/housekeeping.py',Path('/usr/bin/python3'),Path('/usr/bin/node')]

def prepare(path):
    path=Path(path).resolve();assert path.is_relative_to(RAW) and not path.exists()
    assert sha(CANDIDATE)==CANDIDATE_SHA and sha(RETAINED)==RETAINED_SHA
    paths=code_paths()+source_inputs()+admission_paths()+[CANDIDATE,RETAINED]
    pins={str(p):sha(p) for p in sorted(set(paths))}
    value=dict(schema='rook2-actual-child-map-campaign-preparation-v1',configs=configs(),schedule=schedule(),cases=CASES,
        limits=LIMITS,housekeepingCpus=H8,idleConfigs=NAMES,inputSha256=pins,
        scope='Fixed9 warmups+27 measured Search lives+3 startup/idle/quit lives; no build/training/retry/tuning/qualification')
    path.parent.mkdir(parents=True,exist_ok=True);write(path,value)
    return value

def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-actual-child-map-campaign-preparation-v1'
    assert value['configs']==configs() and value['schedule']==schedule() and value['cases']==CASES
    assert value['limits']==LIMITS and value['housekeepingCpus']==H8 and value['idleConfigs']==NAMES
    assert set(map(str,code_paths()))<=set(value['inputSha256'])
    assert all(sha(p)==digest for p,digest in value['inputSha256'].items())
    return value

def collector_command(row,out):
    c=configs()[row['config']]
    command=['/usr/bin/python3','-B',str(PLACEMENT/'collect.py'),'--engine',c['image'],'--expected-sha256',c['imageSha256'],
        '--output',str(out),'--case',row['case'],'--thread-budget',str(c['budget']),'--limit-seconds','180']
    if c['report']:command+=['--actual-child-map-report']
    return command+['--',*c['options']]

def idle_command(name,out):
    c=configs()[name]
    command=['/usr/bin/python3','-B',str(HERE/'idle.py'),'--engine',c['image'],'--expected-sha256',c['imageSha256'],
        '--output',str(out),'--thread-budget',str(c['budget'])]
    if c['report']:command+=['--actual-child-map-report']
    return command+['--',*c['options']]
