"""One original replay/wait4 life with the existing exclusive subreaper owner."""
import os
from pathlib import Path
import time
import common as c
import hashlib,selectors,subprocess

def run(directory,label,variant,deadline_ns,hashes,signals,profile_pattern=None):
    directory.mkdir();started=time.monotonic_ns()
    life_deadline=min(deadline_ns,started+c.LIMITS['lifeSeconds']*10**9)
    work_deadline=life_deadline-c.LIMITS['cleanupSeconds']*10**9
    assert started<work_deadline and not signals
    image=Path(variant['path']);budget=variant['budget'];options=variant['options']
    assert c.sha(image)==variant['sha256']
    step=dict(label)
    native=c.epoch.supervisor(image,budget,directory,options)
    mode=c.read(c.SPEC/'replay-oracle.json')['mode']
    c.write(directory/'tap-config.json',dict(version=1,expectedArgv=native+mode,directory=str(directory/'wire'),
        nativeExecutable=str(image),nativeEnvironmentExpected=variant['nativeEnvironment'],maxRawBytes=8*1024**2,tickHz=os.sysconf('SC_CLK_TCK')))
    env=c.environment()
    env.update(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',ROOK2_WIRE_TAP_CONFIG=str(directory/'tap-config.json'))
    assert not variant['report']
    env.update(variant['nativeEnvironment'])
    if profile_pattern is not None:env['LLVM_PROFILE_FILE']=str(profile_pattern)
    command=['/usr/bin/node','--import',str(c.TAP),str(c.SPEC/'replay-check.mjs'),'--case',step['case'],'--',*native]
    c.write(directory/'launch.json',dict(argv=command,step=step,profileEnvironment={'LLVM_PROFILE_FILE':str(profile_pattern)} if profile_pattern else {}))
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
    row=dict(**step,directory=str(directory),nativePid=receipt['native_pid'],ownershipSha256=c.sha(directory/'ownership.json'),
        replayRunnerPid=ownership['pid'],replayRunnerExit=ownership['wait']['exit'],
        requestedThreads=budget,configuredThreads=len(receipt['native_post_exec']['task_affinities']),nativeOptions=list(options),searchWallNs=tap['searches'][0]['wallNs'],wholeCpuSeconds=receipt['total_cpu_s'],wholeWallNs=receipt['wall_ns'],
        nonSearchWallNs=receipt['wall_ns']-tap['searches'][0]['wallNs'],rssKiB=receipt['maxrss_linux_kib'],
        taskAffinities=receipt['native_post_exec']['task_affinities'],
        sha256={n:c.sha(directory/n) for n in ['native.json','stdout','stderr','wire/receipt.json','tap-config.json','launch.json']},
        placement=c.audit_placement(directory,receipt,hashes),controllerStartMonotonicNs=started)
    row['environmentGuard']=c.search_guard(row,budget)
    row['colors']=dict(path=str(directory/'colors.json'),sha256=c.sha(directory/'colors.json'),report=c.colors_report(directory/'colors.json',budget)) if variant['report'] else None
    _,row['orderedPosts']=c.audit.lifetime(directory,row,step,image,budget,options,hashes,profile_pattern)
    row['controllerEndMonotonicNs']=time.monotonic_ns();assert row['controllerEndMonotonicNs']<life_deadline
    c.write(directory/'row.json',row)
    return row

class IdleOwner(c.SingleLifeOwner):
    # Same exclusive owner, only the idle handshake requires a writable stdin.
    def launch(self,command,stdout,stderr,environment):
        if self.child is not None:raise RuntimeError('single-life owner cannot launch twice')
        self.child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,env=environment,start_new_session=True)
        self.remember(self.child.pid);return self.child
def proc_ticks(pid):
    fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split();return int(fields[11])+int(fields[12])
def idle(directory,name,variant,deadline_ns,hashes,signals):
    """Retained cm_parm/250ms all-thread process ticks/quit idle boundary."""
    directory.mkdir();started=time.monotonic_ns();end_limit=min(deadline_ns,started+c.LIMITS['lifeSeconds']*10**9)
    work_limit=end_limit-c.LIMITS['cleanupSeconds']*10**9;budget=variant['budget'];image=Path(variant['path'])
    assert c.sha(image)==variant['sha256'] and started<work_limit and not signals
    command=c.supervisor(image,budget,directory,variant['options'])
    c.write(directory/'launch.json',dict(argv=command,variant=name,kind='startup-idle-shutdown'))
    env=c.environment()
    assert not variant['report']
    env.update(variant['nativeEnvironment'])
    owner=IdleOwner();own=dict(complete=False,failure=None,startedMonotonicNs=started,deadlineMonotonicNs=end_limit,argv=command)
    child=None;selector=selectors.DefaultSelector()
    try:
        with (directory/'stderr').open('xb') as stderr:
            child=owner.launch(command,subprocess.PIPE,stderr,env);own['pid']=child.pid
            ready_path=directory/'native.json.ready';ready_limit=min(work_limit,time.monotonic_ns()+12*10**9)
            while not ready_path.exists():
                assert not signals and time.monotonic_ns()<ready_limit,'idle placement deadline';time.sleep(.001)
            ready=c.read(ready_path);assert ready['supervisor_pid']==child.pid and ready['engine']==str(image)
            assert ready['engine_sha256']==c.sha(image) and ready['launcher_sha256']==c.sha(c.ACCOUNT) and ready['expected_threads']==budget
            observed=ready['native_post_exec'];c.roles.validate_snapshot(ready['native_pid'],observed['tasks'],observed['task_names'],observed['task_affinities'],budget)
            native_environment=c.capture_native_environment(ready['native_pid'],child.pid,variant['nativeEnvironment']);assert native_environment['image']==str(image)
            release=time.monotonic_ns();sent=b'cm_parm\n'
            c.write(directory/'native.json.input-gate.json',dict(schema='rook2-placement-input-gate-v1',implementation='python-idle',gate_sha256=c.sha(Path(__file__)),
                ready_path=str(ready_path),ready_sha256=c.sha(ready_path),native_pid=ready['native_pid'],supervisor_pid=child.pid,
                release_monotonic_ns=str(release),native_environment=native_environment,first_write_bytes=len(sent),first_write_sha256=hashlib.sha256(sent).hexdigest()))
            (directory/'stdin.raw').write_bytes(sent);child.stdin.write(sent);child.stdin.flush();selector.register(child.stdout,selectors.EVENT_READ)
            reply=b'';reply_limit=min(work_limit,time.monotonic_ns()+10*10**9)
            while not reply.endswith(b'\n'):
                remaining=(reply_limit-time.monotonic_ns())/1e9
                assert not signals and remaining>0,'idle startup deadline'
                if not selector.select(min(remaining,1)):continue
                chunk=os.read(child.stdout.fileno(),64);assert chunk;reply+=chunk;(directory/'stdout.raw').write_bytes(reply);assert len(reply)<=64
            assert reply==sent;startup=time.monotonic_ns()-started;pid=ready['native_pid']
            assert Path(f'/proc/{child.pid}/task/{child.pid}/children').read_text().split()==[str(pid)]
            before=proc_ticks(pid);begin=time.monotonic_ns();assert begin+c.LIMITS['idleNs']<work_limit and not signals
            time.sleep(c.LIMITS['idleNs']/1e9);after=proc_ticks(pid);end=time.monotonic_ns();assert not signals
            with (directory/'stdin.raw').open('ab') as f:f.write(b'quit\n')
            child.stdin.write(b'quit\n');child.stdin.close();shutdown=time.monotonic_ns()
            while not owner.exited(child.pid):assert not signals and time.monotonic_ns()<work_limit,'idle shutdown deadline';time.sleep(.01)
            own['wait']=owner.finish_normal();shutdown=time.monotonic_ns()-shutdown
            assert own['wait']['exit']==own['wait']['waitStatus']==0 and child.stdout.read()==b'' and (directory/'stderr').stat().st_size==0
        own['complete']=True
    except BaseException as error:
        own['failure']=repr(error)
        try:own['cleanup']=owner.stop(end_limit)
        except BaseException as error:own['cleanupFailure']=repr(error)
        raise
    finally:
        selector.close()
        if child is not None:
            if child.stdin is not None and not child.stdin.closed:child.stdin.close()
            if child.stdout is not None:child.stdout.close()
        try:owner.close()
        except BaseException as error:own.update(complete=False,closeFailure=repr(error))
        own['endedMonotonicNs']=time.monotonic_ns();own['complete'] &= own['endedMonotonicNs']<end_limit and not signals;c.write(directory/'ownership.json',own)
    assert own['complete'];native=c.native_receipt(directory/'native.json',image,budget,variant['options'],hashes)
    hz=os.sysconf('SC_CLK_TCK');report=dict(path=str(directory/'colors.json'),sha256=c.sha(directory/'colors.json'),report=c.colors_report(directory/'colors.json',budget,True)) if variant['report'] else None
    row=dict(variant=name,directory=str(directory),nativePid=pid,supervisorPid=child.pid,idleNs=end-begin,idleCpuTicks=after-before,tickHz=hz,idleCpuSeconds=(after-before)/hz,
        startupReplyNs=startup,startupCpuTicks=before,shutdownStartCpuTicks=after,idleStartMonotonicNs=begin,idleEndMonotonicNs=end,shutdownSupervisorNs=shutdown,
        wholeCpuSeconds=native['total_cpu_s'],wholeWallNs=native['wall_ns'],rssKiB=native['maxrss_linux_kib'],placement=c.audit_placement(directory,native,hashes),colors=report,
        controllerStartMonotonicNs=started,controllerEndMonotonicNs=time.monotonic_ns(),
        boundaries='startup through cm_parm reply; all-thread process ticks for250ms; quit through joined supervisor exit; tick resolution',
        sha256={name:c.sha(directory/name) for name in ['launch.json','native.json','stdin.raw','stdout.raw','stderr']})
    row['environmentGuard']=dict(applicable=False,reason='deliberate-idle',accepted=None)
    c.write(directory/'probe.json',row);return row
