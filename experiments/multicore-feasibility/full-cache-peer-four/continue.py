#!/usr/bin/python3
"""One cfg-child fixture repair; retain19 passes and original900s deadline."""
import copy,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
PRIOR=c.RAW/'full-cache-peer-four-20261102-01'
PRIOR_PREP=c.RAW/'full-cache-peer-four-preparation-20261102-01.json'
ORIGINAL_START=88550509433134
ORIGINAL_DEADLINE=89450509433134
NEW_ROOT=c.RAW/'workspaces/full-cache-peer-four-20261102-02'
NEW_READY=NEW_ROOT/'source-ready.json'
NEW_SHA='54a33e6ee4dca49c0a7b6742ac55e85b822d7b73466cdd85885544c8e627e1d9'
OLD_SOURCE=types.FunctionType(c.source.__code__,dict(c.__dict__))
OLD_PATHS=c.code_paths
OLD_ROOT=c.SOURCE_ROOT
PRIOR_RESULT_SHA=c.sha(PRIOR/'result.json')
def prior():
    assert c.sha(PRIOR/'result.json')==PRIOR_RESULT_SHA
    r=c.read(PRIOR/'result.json');p=c.read(PRIOR_PREP)
    assert c.sha(PRIOR_PREP)=='42d774382c090788af6927ff704c4bdabfca2464e8d9bbb21d943a04153a2ece'
    assert r['failure']=='AssertionError()' and not r['complete'] and not r['collectionComplete']
    assert r['runs']==r['idle']==[] and len(r['stages'])==4
    assert r['startedMonotonicNs']==ORIGINAL_START and r['deadlineMonotonicNs']==ORIGINAL_DEADLINE
    assert r['remainingDirectChildren']==[] and r['restoredAffinity']==c.H and r['inputsUnchanged'] and not r['signals']
    for stage in r['stages'][:3]:assert stage['complete'] and stage['exit']==0 and stage['failure'] is None
    failed=r['stages'][3];assert failed['name']=='child-preparation-compatibility' and failed['exit']==101 and not failed['complete']
    assert 'error[E0599]' in (PRIOR/'child-preparation-compatibility.stderr').read_text()
    assert (PRIOR/'child-preparation-compatibility.stdout').stat().st_size==0
    assert c.build.snapshot(PRIOR/'source-before')==p['source']==OLD_SOURCE()['sourceAfter']
    for i,(name,digest) in enumerate(p['inputSha256'].items()):
        path=Path(name)
        if path.suffix in ['.py','.mjs','.md','.json','.patch']:assert c.sha(PRIOR/'setup'/('%03d-'%i+path.name))==digest
        assert c.sha(path)==digest # original nine tools/source and freeze stay immutable
    for stage in r['stages']:
        for stream in ['stdout','stderr']:assert c.sha(PRIOR/(stage['name']+'.'+stream))==stage[stream+'Sha256']
    return r,p
def source():
    old=OLD_SOURCE();assert c.sha(NEW_READY)==NEW_SHA and c.sha(c.HERE/'source-ready-v2.json')==NEW_SHA
    r=c.read(NEW_READY);assert r['schema']=='rook2-full-cache-peer-four-source-ready-v2' and Path(r['sourceRoot'])==NEW_ROOT
    assert c.build.snapshot(NEW_ROOT)==r['sourceAfter'] and r['sourceBefore']==old['sourceBefore']
    assert r['focusedGroups']==old['focusedGroups'] and r['focusedExecutionCount']==38
    changed=[n for n in old['sourceAfter'] if old['sourceAfter'][n]!=r['sourceAfter'][n]]
    name='src/evaluator/child_preparation_tests.rs';assert changed==[name] and set(old['sourceAfter'])==set(r['sourceAfter'])
    before=(OLD_ROOT/name).read_text();after=(NEW_ROOT/name).read_text();repair=r['repair']
    assert before.count(repair['oldLine'])==1 and after==before.replace(repair['oldLine'],repair['newLine'])
    assert repair['oldLine']=='let mut ha=SearchHistory::new(&position);let mut hb=ha.clone();'
    assert repair['newLine']=='let mut ha=SearchHistory::new(&position);let mut hb=SearchHistory::new(&position);'
    assert '#[cfg(all(test, feature = "child-preparation"))]\n#[path = "evaluator/child_preparation_tests.rs"]\nmod child_preparation_tests;' in (NEW_ROOT/'src/evaluator.rs').read_text()
    assert repair['productionFilesChanged']==[] and repair['groupsUnchanged'] and repair['applicability']['priorAcceptedDefaultAndBranchControls']==19
    for b in c.bindings(r):assert c.sha(b['path'])==b['sha256']
    return r
def paths():
    r,p=prior()
    return sorted(set(OLD_PATHS()+[c.HERE/'continue.py',c.HERE/'continue_audit.py',c.HERE/'source-ready-v2.json',PRIOR_PREP,
        PRIOR/'result.json',PRIOR/'plan.json',PRIOR/'housekeeping.json',*map(Path,p['inputSha256'])]+
        [PRIOR/(s['name']+'.'+stream) for s in r['stages'] for stream in ['stdout','stderr']]))
c.source=source;c.SOURCE_ROOT=NEW_ROOT;c.READY=NEW_READY;c.READY_SHA=NEW_SHA;c.code_paths=paths
def continuation_record():
    r,_=prior();return dict(prior=str(PRIOR),priorResultSha256=PRIOR_RESULT_SHA,priorPreparation=str(PRIOR_PREP),
        originalStartedMonotonicNs=ORIGINAL_START,originalDeadlineMonotonicNs=ORIGINAL_DEADLINE,reusedStages=3,reusedPassedControls=19,
        priorFailure=r['failure'],repair='Only cfg(child-preparation) untouched-history fixture initialization; production identical.')
def reused_stages(out):
    r,_=prior();rows=copy.deepcopy(r['stages'][:3])
    import shutil
    for row in rows:
        row['reusedFromRaw']=str(PRIOR)
        for stream in ['stdout','stderr']:shutil.copy2(PRIOR/(row['name']+'.'+stream),out/(row['name']+'.'+stream))
    return rows
def main():
    source();prior()
    text=(c.HERE/'pipeline.py').read_text()
    replacements=[('start=time.monotonic_ns();p=','start=ORIGINAL_START;p='),
        ("c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)","state.update(continuation=continuation_record());state['stages']=reused_stages(out)\n    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)"),
        ("for group in prep['focusedGroups']:","for group in prep['focusedGroups'][3:]:"),
        ("str(c.HERE/'audit.py')","str(c.HERE/'continue_audit.py')")]
    for a,b in replacements:assert text.count(a)==1,a;text=text.replace(a,b)
    scope=dict(__name__='cache_peer_original_pipeline_continuation',__file__=str(c.HERE/'pipeline.py'),
        ORIGINAL_START=ORIGINAL_START,continuation_record=continuation_record,reused_stages=reused_stages)
    exec(compile(text,str(c.HERE/'pipeline.py'),'exec'),scope);scope['main']()
if __name__=='__main__':main()
