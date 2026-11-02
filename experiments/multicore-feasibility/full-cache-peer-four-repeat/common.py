"""Exact-image mirrored repeat; reuse the measurement-owned H8 native bodies."""
import importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved validators require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
PGO=FEAS/'full-cache-peer-four-own-pgo'
PRIOR=RAW/'full-cache-peer-four-own-pgo-20261102-01'
CLOSURE=PGO/'closure.json'
CLOSURE_SHA='6b41e4c22e3d3034f3e3ee1d09d3ccd670ca1a57e705c2b0a0a59940295113cc'
AUDIT=PRIOR/'reconciled-h8.json'
AUDIT_SHA='49ef126ce10330ef927348e10f00f4215093568fa64393ae75cc1a93603ed5ad'
IMAGE=PRIOR/'rook2-pgo'
IMAGE_SHA='450e0bc5097c55a685b5e6dc37bee66a075877279c35a1b165798a0ce36c4d87'
CCC=RAW/'q-entry-position-borrow-own-pgo-20261102-01/rook2-pgo'
CCC_SHA='cccfd4a0c94ab8a00cb34c6cf3a5caa4e1bc28935fb2f42ee39e61930595c7cf'
NAMES=['ccc3on','new3on','new4on']
LIMITS=dict(pipelineSeconds=1200,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120)
def module(name,path,binding=None):
    prior=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if prior is None:sys.modules.pop('common',None)
            else:sys.modules['common']=prior
measure=module('cache_peer_repeat_h8_measurement',FEAS/'full-cache-peer-four-measurement/common.py')
sha,read,write,bind=measure.sha,measure.read,measure.write,measure.bind
H,SPEC,METRICS,FLAGS=measure.H,measure.SPEC,measure.METRICS,measure.FLAGS
ACCOUNT,GATE,TAP=measure.ACCOUNT,measure.GATE,measure.TAP
SOURCE_ROOT,READY,READY_SHA=measure.SOURCE_ROOT,measure.READY,measure.READY_SHA
CASES=[r['id'] for r in read(SPEC/'workloads.json')['cases']]
assert len(CASES)==len(set(CASES))==54
native_receipt,audit_placement,audit=measure.native_receipt,measure.audit_placement,measure.audit
housekeeping,ownership,SingleLifeOwner=measure.housekeeping,measure.ownership,measure.SingleLifeOwner
roles,epoch=measure.roles,measure.epoch
environment,colors_report,readiness,supervisor=measure.environment,measure.colors_report,measure.readiness,measure.supervisor
# Frozen body, rebound only to this exact clock/config namespace. No legacy PGO imports.
LIFE=module('cache_peer_repeat_frozen_life',measure.SAVED/'life.py',sys.modules[__name__])
UTIL=measure.UTIL

def variants():
    return {name:dict(path=str(CCC if name=='ccc3on' else IMAGE),sha256=CCC_SHA if name=='ccc3on' else IMAGE_SHA,
        budget=4 if name=='new4on' else 3,options=['--threads='+('4' if name=='new4on' else '3'),*FLAGS],report=True) for name in NAMES}
def schedule():
    first=[]
    for index,case in enumerate(CASES):
        offset=index%3
        for slot,name in enumerate(NAMES[offset:]+NAMES[:offset]):first.append(dict(case=case,variant=name,warmup=False,repeat=1,slot=slot))
    second=[dict(row,repeat=2,slot=2-row['slot']) for row in reversed(first)]
    rows=[dict(row,ordinal=i) for i,row in enumerate(first+second)]
    assert len(rows)==324 and len({(r['repeat'],r['case'],r['variant']) for r in rows})==324
    assert [(r['case'],r['variant']) for r in rows[162:]]==[(r['case'],r['variant']) for r in reversed(rows[:162])]
    for repeat in [1,2]:
        for name in NAMES:assert [sum(r['repeat']==repeat and r['variant']==name and r['slot']==slot for r in rows) for slot in range(3)]==[18]*3
    return rows
def name_of(row):return f"{row['ordinal']:03d}-{row['case']}-{row['variant']}-p{row['repeat']}"
def admission():
    assert sha(CLOSURE)==CLOSURE_SHA and sha(AUDIT)==AUDIT_SHA
    close,saved=read(CLOSURE),read(AUDIT)
    assert close['completeRawEvidence'] and not close['originalPipelineComplete'] and not close['allSixStagesExitZero']
    assert close['correctedSavedAudit']==dict(path=str(AUDIT),sha256=AUDIT_SHA)
    assert saved['complete'] and saved['correctedSavedAuditComplete'] and not saved['originalPipelineComplete']
    assert saved['trainingLives']==432 and saved['replayLives']==432 and saved['idleProcesses']==8 and saved['newNativeLives']==saved['newMerges']==0
    assert close['sourceReady']==bind(READY) and sha(READY)==READY_SHA and measure.source()['sourceAfter']==saved['source']
    assert close['image']==bind(IMAGE) and sha(IMAGE)==IMAGE_SHA and sha(CCC)==CCC_SHA
    assert close['canonicalProfile']['sha256']=='eedd051f3cda8bb01689e3d8da43cc8cd8f492bbb9f754db17ce2567dd464705'
    for name,cfg in variants().items():
        assert {k:v for k,v in cfg.items() if k!='sha256'}==saved['variants'][name]
        assert cfg['sha256']==saved['images'][name]['sha256']
    for path,digest in close['protectedArtifacts'].items():assert sha(path)==digest,path
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for item in close['localRecords'].values():assert sha(item['path'])==item['sha256']
    builds={}
    for label,root,image in [('new',PRIOR,IMAGE),('CCC',CCC.parent,CCC)]:
        receipt,options=audit.check_build(root/'use-build','profile-use')
        assert sha(image)==receipt['binary_output']['sha256']
        if label=='new':assert receipt['source_sha256_before']==saved['source']
        builds[label]=dict(receipt=bind(root/'use-build/receipt.json'),effectiveOptions=options,profile=bind(Path(receipt['pgo']['profile'])))
    assert builds['new']['profile']==close['canonicalProfile']
    assert builds['CCC']['profile']['sha256']=='3b1d574bc58e22c91ca50bc9009b45de4a3dbd41022588b89ce0b871e1243b17'
    # Assert actual lookup contexts, not merely exported H8 constants.
    assert native_receipt.__globals__['HELPERS']==set(H) and audit_placement.__globals__['HELPERS']==set(H)
    assert UTIL.housekeeping.__globals__['c'] is measure and UTIL.c.H==H
    assert UTIL.owned.__globals__['c'].LIMITS['auditSeconds']==LIMITS['auditSeconds']
    return dict(closeout=bind(CLOSURE),correctedSavedAudit=bind(AUDIT),completeRawEvidence=True,originalPipelineComplete=False,
        sourceReady=bind(READY),images={name:dict(path=cfg['path'],sha256=cfg['sha256']) for name,cfg in variants().items()},
        builds=builds,protectedArtifacts=close['protectedArtifacts'],sourceProfileLayoutDrift=close['sourceProfileLayoutDrift'],
        scope='Exact admitted images/profiles; original900s failed, separate600s passed, original PGO final audit failed and corrected H8 raw audit passed. No repeated build/training/remerge.')
def code_paths():return sorted(set(measure.code_paths()+[HERE/n for n in ['common.py','pipeline.py','audit.py','safe_import.py','plan.md']]))
def prospective():
    admitted=admission();close=read(CLOSURE);paths=code_paths()+[CLOSURE,AUDIT,IMAGE,CCC,READY]
    paths += list(map(Path,close['evidence']))+[Path(item['path']) for item in close['localRecords'].values()]+list(map(Path,close['protectedArtifacts']))
    paths += [SOURCE_ROOT/n for n in read(READY)['sourceAfter']]
    for data in admitted['builds'].values():paths += [Path(data['receipt']['path']),Path(data['profile']['path'])]
    return dict(schema='rook2-full-cache-peer-four-repeat-preparation-v1',priorEvidence=admitted,limits=LIMITS,housekeeping=H,
        reservedNativeCpus=[2,4,6,14],idleSiblings=[3,5,7,15],names=NAMES,cases=CASES,schedule=schedule(),variants=variants(),
        searchLives=324,idleLives=0,warmups=0,passes=2,orderedPosts=3744,newTests=0,newBuilds=0,newTraining=0,newMerges=0,
        workScope='Strict original posts/work projection and reused38 focused controls; no independent cold final N/R ledger or qualification.',
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
