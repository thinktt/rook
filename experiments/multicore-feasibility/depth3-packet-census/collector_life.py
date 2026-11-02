"""One original replay/wait4 life with the existing exclusive subreaper owner."""
import os
from pathlib import Path
import time
import collector_common as c

def run(directory,label,variant,deadline_ns,hashes,signals):
    directory.mkdir();started=time.monotonic_ns()
    life_deadline=min(deadline_ns,started+c.LIMITS['lifeSeconds']*10**9)
    work_deadline=life_deadline-c.LIMITS['cleanupSeconds']*10**9
    assert started<work_deadline and not signals
    image=Path(variant['path']);budget=3;options=c.OPTIONS
    report=directory/c.REPORT;assert not report.exists() and not report.is_symlink()
    census_env=c.census_environment(directory);c.write(directory/'census-env.json',census_env)
    assert c.sha(image)==variant['sha256']
    step={key:label[key] for key in ['case','variant','warmup','repeat']}
    native=c.epoch.supervisor(image,budget,directory,options)
    mode=c.read(c.SPEC/'replay-oracle.json')['mode']
    c.write(directory/'tap-config.json',dict(version=1,expectedArgv=native+mode,directory=str(directory/'wire'),
        nativeExecutable=str(image),maxRawBytes=8*1024**2,tickHz=os.sysconf('SC_CLK_TCK')))
    env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','OWNER_SAMPLER_')) and k not in
        ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','NODE_OPTIONS','RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',ROOK2_COLORS_REPORT=str(directory/'colors.json'),
        ROOK2_WIRE_TAP_CONFIG=str(directory/'tap-config.json'))
    env.update(census_env)
    command=['/usr/bin/node','--import',str(c.TAP),str(c.SPEC/'replay-check.mjs'),'--case',step['case'],'--',*native]
    c.write(directory/'launch.json',dict(argv=command,step=step,profileEnvironment={}))
    owner=c.SingleLifeOwner();ownership=dict(complete=False,failure=None,startedMonotonicNs=started,
        deadlineMonotonicNs=life_deadline,argv=command)
    try:
        with (directory/'stdout').open('xb') as stdout,(directory/'stderr').open('xb') as stderr:
            if signals or time.monotonic_ns()>=work_deadline:raise InterruptedError('prelaunch stop/deadline')
            child=owner.launch(command,stdout,stderr,env);ownership['pid']=child.pid
            while not owner.exited(child.pid):
                if signals or time.monotonic_ns()>=work_deadline:raise InterruptedError('life stop/deadline')
                assert stdout.tell()<=8*1024**2 and stderr.tell()<=1024**2
                assert not (directory/'wire/failure.json').exists()
                time.sleep(.05)
            ownership['wait']=owner.finish_normal()
            assert ownership['wait']['exit']==ownership['wait']['waitStatus']==0 and not signals
        assert (directory/'stderr').stat().st_size==0
        ownership['complete']=True
    except BaseException as error:
        ownership['failure']=repr(error)
        try:ownership['cleanup']=owner.stop(life_deadline)
        except BaseException as cleanup_error:ownership['cleanupFailure']=repr(cleanup_error)
        raise
    finally:
        try:owner.close()
        except BaseException as error:ownership.update(complete=False,closeFailure=repr(error))
        ownership['endedMonotonicNs']=time.monotonic_ns()
        ownership['complete'] &= ownership['endedMonotonicNs']<life_deadline and not signals
        c.write(directory/'ownership.json',ownership)
    assert ownership['complete']
    receipt=c.native_receipt(directory/'native.json',image,budget,options+mode,hashes)
    tap=c.read(directory/'wire/receipt.json');assert tap['failure'] is None and len(tap['searches'])==1
    row=dict(**step,directory=str(directory),nativePid=receipt['native_pid'],
        replayRunnerPid=ownership['pid'],replayRunnerExit=ownership['wait']['exit'],
        searchWallNs=tap['searches'][0]['wallNs'],wholeCpuSeconds=receipt['total_cpu_s'],wholeWallNs=receipt['wall_ns'],
        nonSearchWallNs=receipt['wall_ns']-tap['searches'][0]['wallNs'],rssKiB=receipt['maxrss_linux_kib'],
        taskAffinities=receipt['native_post_exec']['task_affinities'],
        sha256={n:c.sha(directory/n) for n in ['native.json','stdout','stderr','wire/receipt.json','tap-config.json','launch.json']},
        placement=c.audit_placement(directory,receipt,hashes),controllerStartMonotonicNs=started)
    row['colors']=dict(path=str(directory/'colors.json'),sha256=c.sha(directory/'colors.json'),
        report=c.epoch.colors_report(directory/'colors.json',budget))
    _,row['orderedPosts']=c.audit.lifetime(directory,row,step,image,budget,options,hashes)
    row['censusReport']=c.report_audit(report,receipt['native_pid'],step['case'])
    row['censusEnvironmentSha256']=c.sha(directory/'census-env.json')
    row['controllerEndMonotonicNs']=time.monotonic_ns();assert row['controllerEndMonotonicNs']<life_deadline
    c.write(directory/'row.json',row)
    return row
