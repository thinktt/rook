#!/usr/bin/env python3
"""One1800-second generic Search screen. Preserve failures; never retry."""
import argparse
import ast
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from common import (HERE, ROOT, HELPERS, PIPELINE_SECONDS, admission, baseline,
    clean_environment, housekeeping, preparation, read, sha, stage_specs, write)

# Exact reviewed failure-only identity/group cleanup, not another runner. The
# collector hierarchy remains stage -> Node -> wait4 supervisor -> native.
cleanup_source = HERE.parent/'owner-phases/pipeline.py'
nodes = [node for node in ast.parse(cleanup_source.read_text()).body
         if isinstance(node, ast.FunctionDef) and node.name in ['identity','cleanup_stage']]
assert len(nodes) == 2
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(cleanup_source),'exec'),globals())


def supervise(command, directory, cap_ns, name, mask=None):
    child = None
    attempt = dict(argv=[str(part) for part in command],cwd=str(ROOT),pid=None,
        startedMonotonicNs=time.monotonic_ns(),deadlineMonotonicNs=cap_ns)
    write(directory/'attempt.json',attempt)
    try:
        with (directory/'stdout').open('xb') as stdout, (directory/'stderr').open('xb') as stderr:
            child = subprocess.Popen(attempt['argv'],cwd=ROOT,env=clean_environment(),stdin=subprocess.DEVNULL,
                stdout=stdout,stderr=stderr,start_new_session=True,
                preexec_fn=(lambda: os.sched_setaffinity(0,set(mask))) if mask else None)
            attempt['pid'] = child.pid
            attempt['identity'] = identity(child.pid)
            write(directory/'attempt.json',attempt)
            while True:
                assert time.monotonic_ns() < cap_ns, name+' deadline'
                assert all((directory/file).stat().st_size <= 64*1024*1024 for file in ['stdout','stderr']), name+' output cap'
                try:
                    code = child.wait(timeout=min(.1,max(.001,(cap_ns-time.monotonic_ns())/1e9)))
                    break
                except subprocess.TimeoutExpired:
                    pass
        attempt.update(exit=code,joined=True)
    except BaseException as error:
        attempt['failure'] = repr(error)
        if child is not None and child.returncode is None:
            attempt['cleanup'] = cleanup_stage(child,'observe' if name=='collect' else name)
        raise
    finally:
        attempt.update(endedMonotonicNs=time.monotonic_ns(),
            stdoutSha256=sha(directory/'stdout') if (directory/'stdout').exists() else None,
            stderrSha256=sha(directory/'stderr') if (directory/'stderr').exists() else None)
        write(directory/'attempt.json',attempt)
    assert attempt['endedMonotonicNs'] < cap_ns
    return attempt


def cold(root, prepared_path):
    prepared,state = preparation(prepared_path),read(root/'pipeline.json')
    assert state['active']=='cold' and state['failure'] is None
    assert state['sourcePreparation']==prepared and state['preparationSha256']==sha(prepared_path)
    image = root/'rook2-candidate'
    admission(root/'candidate-build',image,prepared)
    directory = root/'cold'
    directory.mkdir()
    rows = []
    for index,check in enumerate(prepared['coldChecks']):
        out = directory/f'{index:02d}-{check["name"]}'
        out.mkdir()
        deadline = min(state['pipelineDeadlineMonotonicNs'],time.monotonic_ns()+check['limitSeconds']*10**9)
        row = supervise([str(image),*check['options']],out,deadline,'cold-native',check['mask'])
        row.update(name=check['name'],requestedMask=check['mask'])
        assert row['exit']==check['expectedExit']
        assert (out/'stdout').read_bytes()==check['expectedStdout'].encode()
        assert (out/'stderr').read_bytes()==check['expectedStderr'].encode()
        write(out/'attempt.json',row)
        rows.append(row)
    write(directory/'result.json',dict(complete=True,image=str(image),imageSha256=sha(image),checks=rows,
        scope='Finite startup/CLI controls; pre-exec mask only, not continuous placement or Search timing.'))


def main():
    def interrupted(signum,_frame):
        raise InterruptedError('external signal '+str(signum))
    for signum in [signal.SIGINT,signal.SIGTERM]:
        signal.signal(signum,interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cold-only',action='store_true')
    args = parser.parse_args()
    prepared_path,root = args.preparation.resolve(),args.output.resolve()
    assert root.is_relative_to(Path('/home/legolas/rook2-experiments'))
    if args.cold_only:
        cold(root,prepared_path)
        return
    prepared = preparation(prepared_path)
    # H is the runner mask. Child placement can expand within the cgroup; never
    # require14/6/4 to occur in this inherited housekeeping-only mask.
    assert set(os.sched_getaffinity(0))==HELPERS
    began = time.monotonic_ns()
    root.mkdir()
    state = dict(schema='rook2-tt-prefetch-pipeline-v1',complete=False,failure=None,active=None,stages=[],
        runner=identity(os.getpid()),preparation=str(prepared_path),preparationSha256=sha(prepared_path),
        sourcePreparation=prepared,protectedArtifacts=baseline(),pipelineStartMonotonicNs=began,
        pipelineDeadlineMonotonicNs=began+PIPELINE_SECONDS*10**9)
    write(root/'pipeline.json',state)
    placement = housekeeping.Placement()
    house = dict(applies=[],restored=None,failure=None,helperCpus=sorted(HELPERS))
    try:
        for name,command,cap,focused in stage_specs(root,prepared_path,prepared):
            assert preparation(prepared_path)==prepared and sha(prepared_path)==state['preparationSha256']
            assert baseline()==state['protectedArtifacts']
            house['applies'].append(placement.apply(HELPERS))
            house['originals'] = [dict(pid=pid,tid=tid,starttime=start,affinity=mask)
                for (pid,tid,start),mask in placement.original.items()]
            house['leaders'] = [dict(pid=pid,starttime=start,affinity=mask)
                for (pid,start),mask in placement.leaders.items()]
            write(root/'housekeeping-pipeline.json',house)
            start = time.monotonic_ns()
            deadline = min(state['pipelineDeadlineMonotonicNs'],start+cap*10**9)
            state.update(active=name,activeCommand=command)
            write(root/'pipeline.json',state)
            directory = root/('stage-'+name)
            directory.mkdir()
            # The declared stage deadline starts here, before spawn, not after.
            row = supervise(command,directory,deadline,name)
            row.update(stage=name,capStartMonotonicNs=start)
            state['stages'].append(row)
            state.pop('activeCommand')
            write(root/'pipeline.json',state)
            assert row['exit']==0,(name,row['exit'])
            if focused:
                text = (directory/'stdout').read_text()
                passed = re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
                assert sorted(passed)==focused['expectedTests']
                assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('7','0','0')]
                row['passedTests']=passed
                write(root/'pipeline.json',state)
            if name=='candidate-build':
                receipt = read(root/'candidate-build/receipt.json')
                shutil.copy2(receipt['binary_output']['path'],root/'rook2-candidate')
                admission(root/'candidate-build',root/'rook2-candidate',prepared)
            assert preparation(prepared_path)==prepared
            print(name+' exit0',flush=True)
        assert read(root/'audit-before-restore.json')['complete']
        state.update(complete=True,active=None)
    except BaseException as error:
        state['failure']=repr(error)
        raise
    finally:
        try:
            house['restored']=placement.restore()
            house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:
            house['failure']=repr(error)
            state.update(complete=False,failure=repr(error))
            raise
        finally:
            write(root/'housekeeping-pipeline.json',house)
            state['endedMonotonicNs']=time.monotonic_ns()
            if state['endedMonotonicNs']>=state['pipelineDeadlineMonotonicNs']:
                state.update(complete=False,failure='original1800s deadline')
            write(root/'pipeline.json',state)
    assert state['complete'] and state['failure'] is None
    from reconcile import audit_run
    write(root/'reconciled.json',audit_run(root))
    print('complete fixed TT-prefetch screen',flush=True)


if __name__=='__main__':
    main()
