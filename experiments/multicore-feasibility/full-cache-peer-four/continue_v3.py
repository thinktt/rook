#!/usr/bin/python3
"""Second cfg-child-only fixture repair; original19 passes and deadline retained."""
import importlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
lane=importlib.import_module('continue')
c=lane.c
SECOND=c.RAW/'full-cache-peer-four-20261102-02'
SECOND_PREP=c.RAW/'full-cache-peer-four-preparation-20261102-02.json'
THIRD_ROOT=c.RAW/'workspaces/full-cache-peer-four-20261102-03'
THIRD_READY=THIRD_ROOT/'source-ready.json'
THIRD_SHA='73bb3a6b942b871d83ac7ae634f667e3e0c6e13b705294b4185d2dc1598fa41f'
SECOND_SHA=c.sha(SECOND/'result.json')
first_record=lane.continuation_record
first_paths=lane.paths
def second():
    assert c.sha(SECOND/'result.json')==SECOND_SHA and c.sha(SECOND_PREP)=='08263c99fd1458c14b5ca4c71cb0f2c3c17503b23b62b7d21996f706edce41a0'
    r=c.read(SECOND/'result.json');assert not r['complete'] and r['failure']=='AssertionError()' and r['runs']==r['idle']==[]
    assert r['startedMonotonicNs']==lane.ORIGINAL_START and r['deadlineMonotonicNs']==lane.ORIGINAL_DEADLINE
    assert r['remainingDirectChildren']==[] and r['restoredAffinity']==c.H and r['inputsUnchanged'] and not r['signals']
    assert len(r['stages'])==4 and r['stages'][3]['exit']==101 and r['stages'][3]['name']=='child-preparation-compatibility'
    text=(SECOND/'child-preparation-compatibility.stderr').read_text();assert 'E0369' in text and 'E0277' in text
    assert (SECOND/'child-preparation-compatibility.stdout').stat().st_size==0
    for stage in r['stages']:
        for stream in ['stdout','stderr']:assert c.sha(SECOND/(stage['name']+'.'+stream))==stage[stream+'Sha256']
    return r
def source():
    old=lane.OLD_SOURCE();assert c.sha(THIRD_READY)==THIRD_SHA and c.sha(c.HERE/'source-ready-v3.json')==THIRD_SHA
    r=c.read(THIRD_READY);assert r['schema']=='rook2-full-cache-peer-four-source-ready-v3' and Path(r['sourceRoot'])==THIRD_ROOT
    assert c.build.snapshot(THIRD_ROOT)==r['sourceAfter'] and r['sourceBefore']==old['sourceBefore'] and r['focusedGroups']==old['focusedGroups']
    assert set(r['sourceAfter'])==set(old['sourceAfter'])
    assert sorted(n for n in old['sourceAfter'] if old['sourceAfter'][n]!=r['sourceAfter'][n])==['src/evaluator/child_preparation_tests.rs','src/history.rs']
    assert r['focusedExecutionCount']==38
    # Both changed paths are excluded from all production/default/branch bodies.
    history=(THIRD_ROOT/'src/history.rs').read_text();assert '#[cfg(all(test, feature = "child-preparation"))]' in history
    assert '#[cfg(all(test, feature = "child-preparation"))]\n#[path = "evaluator/child_preparation_tests.rs"]\nmod child_preparation_tests;' in (THIRD_ROOT/'src/evaluator.rs').read_text()
    for b in c.bindings(r):assert c.sha(b['path'])==b['sha256']
    return r
def paths():
    r=second()
    return sorted(set(first_paths()+[c.HERE/'continue_v3.py',c.HERE/'continue_audit_v3.py',c.HERE/'source-ready-v3.json',SECOND_PREP,
        SECOND/'result.json',SECOND/'plan.json',SECOND/'housekeeping.json']+
        [SECOND/(s['name']+'.'+stream) for s in r['stages'] for stream in ['stdout','stderr']]))
def record():
    r=first_record();r.update(secondFailedRaw=str(SECOND),secondResultSha256=SECOND_SHA,priorCompileFailures=2,
        repair='Two cfg-child-only paths: independent history construction and exact private-history snapshot equality; no production/default/branch body changed.')
    return r
lane.NEW_ROOT=THIRD_ROOT;lane.NEW_READY=THIRD_READY;lane.NEW_SHA=THIRD_SHA
lane.source=source;lane.continuation_record=record
c.source=source;c.SOURCE_ROOT=THIRD_ROOT;c.READY=THIRD_READY;c.READY_SHA=THIRD_SHA;c.code_paths=paths
def main():
    source();lane.prior();second()
    text=(c.HERE/'pipeline.py').read_text()
    replacements=[('start=time.monotonic_ns();p=','start=ORIGINAL_START;p='),
        ("c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)","state.update(continuation=continuation_record());state['stages']=reused_stages(out)\n    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)"),
        ("for group in prep['focusedGroups']:","for group in prep['focusedGroups'][3:]:"),
        ("str(c.HERE/'audit.py')","str(c.HERE/'continue_audit_v3.py')")]
    for a,b in replacements:assert text.count(a)==1,a;text=text.replace(a,b)
    scope=dict(__name__='cache_peer_original_pipeline_continuation_v3',__file__=str(c.HERE/'pipeline.py'),
        ORIGINAL_START=lane.ORIGINAL_START,continuation_record=record,reused_stages=lane.reused_stages)
    exec(compile(text,str(c.HERE/'pipeline.py'),'exec'),scope);scope['main']()
if __name__=='__main__':main()
