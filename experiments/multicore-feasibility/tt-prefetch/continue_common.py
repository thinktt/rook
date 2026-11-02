"""Transparent no-rebuild continuation of the archived lowering-only failure."""
import re
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import common as original

HERE,ROOT = original.HERE,original.ROOT
FAILED = Path('/home/legolas/rook2-experiments/tt-prefetch-20261101-01')
FRESH = Path('/home/legolas/rook2-experiments/tt-prefetch-continuation-20261101-01')
ORIGINAL_PREPARATION_SHA = 'febe2f9b006841daec7c49073b9a5746a7f50b1e684977f89e32247a5250da39'
IMAGE_SHA = 'a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e'
START,DEADLINE = 40319351517455,42119351517455
sha,read,write = original.sha,original.read,original.write


def new_paths():
    return [HERE/name for name in ['continue_common.py','continue_freeze.py','continue_pipeline.py',
        'continue_lowering.py','continue_reconcile.py','continuation-plan.md']]+[Path('/usr/bin/readelf')]


def failed_paths():
    paths = [FAILED/'pipeline.json',FAILED/'housekeeping-pipeline.json',FAILED/'rook2-candidate']
    state = read(FAILED/'pipeline.json')
    for row in state['stages']:
        paths += [FAILED/('stage-'+row['stage'])/name for name in ['attempt.json','stdout','stderr']]
    paths += [path for path in (FAILED/'lowering').iterdir() if path.is_file()]
    receipt = read(FAILED/'candidate-build/receipt.json')
    paths += [FAILED/'candidate-build'/name for name in ['receipt.json','build.stderr']]
    paths += [FAILED/'candidate-build/source-before'/name
        for name in (receipt['source_sha256_before'] | receipt['tool_sha256_before'])]
    paths += [Path(receipt['binary_output']['path'])]
    return sorted(set(paths))


def audit_failed(prepared):
    binding = prepared['continuation']
    assert binding['schema']=='rook2-tt-prefetch-lowering-continuation-v1'
    assert binding['failedRoot']==str(FAILED) and binding['freshRoot']==str(FRESH)
    assert binding['originalPreparationSha256']==ORIGINAL_PREPARATION_SHA==sha(HERE/'preparation.json')
    old = original.preparation(HERE/'preparation.json')
    assert {key:prepared[key] for key in old if key!='inputSha256'}=={key:old[key] for key in old if key!='inputSha256'}
    assert all(prepared['inputSha256'][path]==digest for path,digest in old['inputSha256'].items())
    pins = binding['failedSha256']
    assert set(pins)==set(str(path) for path in failed_paths())
    for path,digest in pins.items():
        assert sha(path)==digest,path
    state = read(FAILED/'pipeline.json')
    assert state['schema']=='rook2-tt-prefetch-pipeline-v1' and state['complete'] is False
    assert state['failure']=="AssertionError(('lowering', 1))" and state['active']=='lowering'
    assert state['preparationSha256']==ORIGINAL_PREPARATION_SHA and state['sourcePreparation']==old
    assert state['pipelineStartMonotonicNs']==binding['originalStartMonotonicNs']==START
    assert state['pipelineDeadlineMonotonicNs']==binding['originalDeadlineMonotonicNs']==DEADLINE==START+1800*10**9
    assert state['endedMonotonicNs']<DEADLINE and state['protectedArtifacts']==original.baseline()
    specs = original.stage_specs(FAILED,HERE/'preparation.json',old)[:4]
    assert [row['stage'] for row in state['stages']]==[spec[0] for spec in specs]
    previous = START
    for row,(name,command,cap,focused) in zip(state['stages'],specs):
        directory = FAILED/('stage-'+name)
        raw = read(directory/'attempt.json')
        assert all(row[key]==value for key,value in raw.items())
        assert row['argv']==command and row['cwd']==str(ROOT) and row['joined']
        assert row['exit']==(1 if name=='lowering' else 0)
        assert previous<=row['capStartMonotonicNs']<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==min(DEADLINE,row['capStartMonotonicNs']+cap*10**9)
        assert row['identity']['pid']==row['pid'] and row['identity']['pgid']==row['pid']
        assert not Path(f'/proc/{row["pid"]}').exists(), 'archived stage PID live: inspect reuse before continuation'
        for stream in ['stdout','stderr']:
            assert sha(directory/stream)==row[stream+'Sha256']
        if focused:
            text = (directory/'stdout').read_text()
            passed = re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
            assert passed==row['passedTests'] and sorted(passed)==focused['expectedTests']
            assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('7','0','0')]
        previous = row['endedMonotonicNs']
    assert not Path(f'/proc/{state["runner"]["pid"]}').exists(), 'archived runner PID live: inspect reuse'
    failure = read(FAILED/'lowering/result.json')
    assert failure['complete'] is False and failure['failure']=="AssertionError('no optimized read-prefetch lowering')"
    assert failure['imageSha256']==IMAGE_SHA==sha(FAILED/'rook2-candidate')
    assert failure['commands']==[['/usr/bin/objdump','-d','-C',str(FAILED/'rook2-candidate')],
        ['/usr/bin/nm','-S','-C','--defined-only',str(FAILED/'rook2-candidate')]]
    for path,digest in failure['toolSha256'].items():
        assert sha(path)==digest
    for name in ['disassembly.txt.stderr','symbols.txt.stderr']:
        assert (FAILED/'lowering'/name).read_bytes()==b''
    assert all(not (FAILED/name).exists() for name in ['cold','comparison','audit-before-restore.json','reconciled.json'])
    original.admission(FAILED/'candidate-build',FAILED/'rook2-candidate',old)
    saved_audit = original.module('tt_cont_saved_house_audit',HERE/'reconcile.py')
    saved_audit.housekeeping_audit(FAILED/'housekeeping-pipeline.json',4)
    return state


def preparation(path):
    value = original.preparation(path)
    for required in new_paths():
        assert value['inputSha256'][str(required)]==sha(required)
    audit_failed(value)
    return value


def stage_specs(root,prepared_path,prepared):
    return [
        ('outlined-lowering',['/usr/bin/python3',str(HERE/'continue_lowering.py'),'--preparation',str(prepared_path),
            '--image',str(root/'rook2-candidate'),'--output',str(root/'lowering')],60,None),
        ('cold',['/usr/bin/python3',str(HERE/'continue_pipeline.py'),'--preparation',str(prepared_path),
            '--output',str(root),'--cold-only'],45,None),
        ('collect',['/usr/bin/python3',str(HERE/'collect.py'),'--preparation',str(prepared_path),
            '--output',str(root)],1800,None),
        ('audit',['/usr/bin/python3',str(HERE/'continue_reconcile.py'),str(root),'--during-pipeline'],60,None),
    ]
