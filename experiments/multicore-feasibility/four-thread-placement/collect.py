#!/usr/bin/env python3
"""One reviewed3/4-thread replay life; fresh exclusive owner, no retries."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
from account_threads import HOUSEKEEPING
from ownership import SingleLifeOwner
import audit
import map_report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine',type=Path,required=True)
    parser.add_argument('--expected-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--case',required=True)
    parser.add_argument('--thread-budget',type=int,choices=[3,4],required=True)
    parser.add_argument('--limit-seconds',type=int,default=180)
    parser.add_argument('--actual-child-map-report',action='store_true',help='prototype3/4 cold quit report; never retained d71')
    parser.add_argument('--expect-n',type=int)
    parser.add_argument('--expect-r',type=int)
    parser.add_argument('engine_args',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    started=time.monotonic_ns()
    assert 10<=args.limit_seconds<=180
    deadline=started+args.limit_seconds*10**9
    work_deadline=deadline-8*10**9
    engine,out=args.engine.resolve(),args.output.resolve()
    assert out.is_relative_to(Path('/home/legolas/rook2-experiments'))
    assert sorted(os.sched_getaffinity(0))==sorted(HOUSEKEEPING)
    assert audit.sha(engine)==args.expected_sha256
    assert args.case in [row['id'] for row in audit.read(audit.SPEC/'workloads.json')['cases']]
    engine_args=args.engine_args[1:] if args.engine_args[:1]==['--'] else args.engine_args
    assert (args.expect_n is None)==(args.expect_r is None)
    expected_work=None if args.expect_n is None else dict(N=map_report.uint(args.expect_n),R=map_report.uint(args.expect_r))
    assert args.actual_child_map_report or expected_work is None
    out.mkdir()
    report_path=out/'actual-child-map.json'
    report_env={map_report.ENV:str(report_path)} if args.actual_child_map_report else {}
    declaration=dict(requested=args.actual_child_map_report,path=str(report_path),environment=report_env,expectedNativeWork=expected_work)
    if args.actual_child_map_report:
        assert audit.sha(map_report.SOURCE_READY)==map_report.SOURCE_READY_SHA
        declaration.update(expectedEnabled=args.thread_budget==4,sourceReady=dict(path=str(map_report.SOURCE_READY),sha256=map_report.SOURCE_READY_SHA))
    assert not report_path.exists() and not report_path.is_symlink()
    audit.write(out/'environment.json',dict(schema='rook2-four-thread-cold-environment-v1',
        colorsReport={'ROOK2_COLORS_REPORT':str(out/'colors.json')},actualChildMapReport=report_env))
    step=dict(case=args.case,variant='control3' if args.thread_budget==3 else 'candidate4',warmup=False,repeat=1)
    mode=audit.read(audit.SPEC/'replay-oracle.json')['mode']
    supervisor=['/usr/bin/python3',str(audit.ACCOUNT),'--engine',str(engine),'--record',str(out/'native.json'),
        '--known-single-process','--thread-budget',str(args.thread_budget),*engine_args]
    command=['/usr/bin/node','--import',str(audit.TAP),str(audit.SPEC/'replay-check.mjs'),'--case',args.case,'--',*supervisor]
    inputs=audit.code_paths()+[engine,Path('/usr/bin/python3'),Path('/usr/bin/node')]
    inputs += [out/'environment.json']
    if args.actual_child_map_report:inputs.append(map_report.SOURCE_READY)
    hashes={str(path):audit.sha(path) for path in inputs}
    plan=dict(schema='rook2-four-thread-single-life-v1',image=str(engine),imageSha256=args.expected_sha256,
        threadBudget=args.thread_budget,evaluatorBudget=3,engineArgs=engine_args,step=step,limitSeconds=args.limit_seconds,
        startedMonotonicNs=started,deadlineMonotonicNs=deadline,workDeadlineMonotonicNs=work_deadline,
        housekeepingCpus=sorted(HOUSEKEEPING),inputSha256=hashes,actualChildMapReport=declaration,
        scope='One known-single-process replay; normal native wait4 unchanged; failure cleanup waits kept separate')
    audit.write(out/'plan.json',plan)
    audit.write(out/'tap-config.json',dict(version=1,expectedArgv=[*supervisor,*mode],directory=str(out/'wire'),
        nativeExecutable=str(engine),maxRawBytes=8*1024*1024,tickHz=os.sysconf('SC_CLK_TCK')))
    audit.write(out/'launch.json',dict(argv=command,step=step,profileEnvironment={}))
    environment={key:value for key,value in os.environ.items() if not key.startswith(('ROOK2_','OWNER_SAMPLER_'))
        and key not in ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','NODE_OPTIONS']}
    environment.update(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',ROOK2_COLORS_REPORT=str(out/'colors.json'),
        ROOK2_WIRE_TAP_CONFIG=str(out/'tap-config.json'))
    environment.update(report_env)
    owner=None;stopping=False;received=[]
    status=dict(schema='rook2-four-thread-single-life-outcome-v1',complete=False,failure=None,startedMonotonicNs=started,
        deadlineMonotonicNs=deadline,receivedSignals=received)
    def interrupted(number,_frame):
        received.append(dict(signal=number,monotonicNs=time.monotonic_ns()))
        if not stopping:raise InterruptedError('external signal '+str(number))
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,interrupted)
    try:
        owner=SingleLifeOwner()
        with (out/'stdout').open('xb') as stdout,(out/'stderr').open('xb') as stderr:
            child=owner.launch(command,stdout,stderr,environment)
            audit.write(out/'owner-start.json',dict(pid=os.getpid(),nodeIdentity=owner.identities[child.pid],
                ownership='fresh child-subreaper,empty initial children,one Node tree',argv=command))
            while not owner.exited(child.pid):
                assert time.monotonic_ns()<work_deadline,'life deadline with8s cleanup reserve'
                assert (out/'stdout').stat().st_size<=8*1024*1024 and (out/'stderr').stat().st_size<=1024*1024
                assert not (out/'wire/failure.json').exists(),'raw tap failure'
                time.sleep(.02)
            node=owner.finish_normal()
        assert node['exit']==0 and not received
        audit.write(out/'ownership.json',dict(complete=True,normal=True,signals=owner.events,waits=owner.waits,remaining=[]))
        native=audit.native_receipt(out/'native.json',engine,args.thread_budget,[*engine_args,*mode],hashes)
        tap=audit.read(out/'wire/receipt.json')
        row=dict(**step,directory=str(out),nativePid=native['native_pid'],replayRunnerPid=node['pid'],replayRunnerExit=node['exit'],
            requestedThreads=args.thread_budget,configuredThreads=len(native['native_post_exec']['task_affinities']),nativeOptions=engine_args,
            searchWallNs=tap['searches'][0]['wallNs'],wholeCpuSeconds=native['total_cpu_s'],wholeWallNs=native['wall_ns'],
            nonSearchWallNs=native['wall_ns']-tap['searches'][0]['wallNs'],rssKiB=native['maxrss_linux_kib'],
            taskAffinities=native['native_post_exec']['task_affinities'],controllerStartMonotonicNs=started,
            sha256={name:audit.sha(out/name) for name in ['native.json','stdout','stderr','wire/receipt.json','tap-config.json','launch.json']},
            placement=audit.audit_placement(out,native,hashes),colors=dict(path=str(out/'colors.json'),sha256=audit.sha(out/'colors.json'),
                report=audit.base.colors_report(out/'colors.json',3)))
        row['actualChildMapReport']=None
        if args.actual_child_map_report:
            assert report_path.is_file() and not report_path.is_symlink() and 0<report_path.stat().st_size<=1024*1024
            payload=audit.read(report_path)
            map_report.validate(payload,native,args.thread_budget,expected_work)
            row['actualChildMapReport']=dict(path=str(report_path),sha256=audit.sha(report_path),report=payload)
        else:
            assert not report_path.exists() and not report_path.is_symlink()
        _,posts=audit.base.audit.lifetime(out,row,step,engine,args.thread_budget,engine_args,hashes)
        row.update(orderedPosts=posts,controllerEndMonotonicNs=time.monotonic_ns())
        audit.write(out/'row.json',row)
        checked=audit.audit_life(out,in_collector=True)
        assert time.monotonic_ns()<deadline
        audit.write(out/'audit.json',checked)
        status['complete']=True
    except BaseException as error:
        stopping=True
        status['failure']=repr(error)
        if owner is not None:
            try:
                cleanup=owner.stop(deadline)
                status['cleanup']=cleanup
            except BaseException as cleanup_error:
                cleanup=dict(complete=False,failure=repr(cleanup_error))
                status['cleanupFailure']=repr(cleanup_error)
            # Native CPU/RSS is never fabricated after a forced supervisor kill.
            audit.write(out/'cleanup.json',cleanup)
        raise
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as error:
                status.update(complete=False,ownershipCloseFailure=repr(error))
        status['endedMonotonicNs']=time.monotonic_ns()
        if status['endedMonotonicNs']>=deadline:status.update(complete=False,deadlineSatisfied=False)
        else:status['deadlineSatisfied']=True
        audit.write(out/'outcome.json',status)
    assert status['complete'] and status['failure'] is None and status['deadlineSatisfied']
    print('one life: named H8 placement,raw replay,original native wait4 and ownership terminal',flush=True)


if __name__=='__main__':main()
