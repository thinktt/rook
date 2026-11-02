"""One complete selected game through released runner/capture and exclusive owner."""
import math,os,time
from pathlib import Path
import common as c

def run(directory,step,cfg,deadline,pins,signals):
    directory.mkdir();d=directory/'game';d.mkdir();(d/'native').mkdir();(d/'wire').mkdir()
    start=time.monotonic_ns();stop=min(deadline,start+c.LIMITS['lifeSeconds']*10**9);assert start<stop-8*10**9 and not signals
    config=dict(rawRoot=str(d/'wire'),image=cfg['path'],imageSha256=cfg['sha256'],supervisorSha256=pins[str(c.ACCOUNT)],
        expectedCalls=[c.launcher(cfg)+['--diagnostic-seed-command']],maxBytes=40*1024**2,threadBudget=cfg['budget'])
    c.write(d/'tap-config.json',config)
    command=['/usr/bin/node','--import',str(c.CAPTURE),str(c.KIT/'run.mjs'),'--fixture',str(c.FIXTURE),'--game',step['game'],
        '--timeout-ms','300000','--report',str(d/'report.json'),'--',*c.launcher(cfg)]
    c.write(directory/'launch.json',dict(argv=command,step=step))
    env=c.environment();env.update(ROOK2_FOCUSED_NATIVE_DIR=str(d/'native'),ROOK2_FOCUSED_TAP_CONFIG=str(d/'tap-config.json'),ROOK2_QUALIFICATION_THREADS=str(cfg['budget']))
    owner=c.SingleLifeOwner();own=dict(complete=False,failure=None,startedMonotonicNs=start,deadlineMonotonicNs=stop,argv=command)
    terminal=dict(pid=None,returncode=None,cleanup=None,argv=command,startedMonotonicNs=start,deadlineMonotonicNs=stop)
    try:
        with (d/'comparator.stdout').open('xb') as out,(d/'comparator.stderr').open('xb') as err:
            child=owner.launch(command,out,err,env);own['pid']=child.pid;terminal['pid']=child.pid
            while not owner.exited(child.pid):
                assert not signals and time.monotonic_ns()<stop-c.LIMITS['cleanupSeconds']*10**9,'game stop/deadline'
                assert out.tell()+err.tell()<=8*1024**2;time.sleep(.05)
            own['wait']=owner.finish_normal();terminal['returncode']=own['wait']['exit'];assert own['wait']['exit']==own['wait']['waitStatus']==0
        assert (d/'comparator.stderr').stat().st_size==0;own['complete']=True
    except BaseException as error:
        own['failure']=repr(error);own['cleanup']=owner.stop(stop);terminal['cleanup']=own['cleanup'];raise
    finally:
        try:owner.close()
        except BaseException as error:own.update(complete=False,closeFailure=repr(error))
        own['endedMonotonicNs']=time.monotonic_ns();own['complete'] &= own['endedMonotonicNs']<stop and not signals
        terminal['endedMonotonicNs']=own['endedMonotonicNs'];c.write(directory/'ownership.json',own);c.write(d/'terminal.json',terminal)
    assert own['complete'] and c.sha(cfg['path'])==cfg['sha256']
    native,counts,total=c.audit_game(directory,step,cfg,pins)
    metrics=dict(wholeWallNs=native['wall_ns'],wholeCpuSeconds=native['total_cpu_s'],rssKiB=native['maxrss_linux_kib'])
    assert all(type(v) in [int,float] and math.isfinite(v) and v>0 for v in metrics.values())
    row=dict(step,**metrics,nativePid=native['native_pid'],nativeSupervisorPid=native['supervisor_pid'],replayRunnerPid=own['pid'],replayRunnerExit=own['wait']['exit'],
        nativeUserCpuSeconds=native['user_cpu_s'],nativeSystemCpuSeconds=native['system_cpu_s'],searches=counts['searches'],posts=counts['posts'],rawBytes=total,
        controllerStartMonotonicNs=start,controllerEndMonotonicNs=time.monotonic_ns(),nativeReceipt=c.bind(d/'native'/f"{native['supervisor_pid']}.json"))
    assert row['controllerEndMonotonicNs']<stop
    row['filesSha256']={str(p.relative_to(directory)):c.sha(p) for p in directory.rglob('*') if p.is_file()};c.write(directory/'row.json',row);return row
