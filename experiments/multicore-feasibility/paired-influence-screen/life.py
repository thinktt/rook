"""Frozen search body; existing idle handshake with only cold colors emission omitted."""
import hashlib,os,selectors,subprocess,time
from pathlib import Path
import common as c
SEARCH=c.module('paired_screen_frozen_search_life',c.FEAS/'lazy-color-influence-screen/life.py',c.sys.modules[c.__name__])
run=SEARCH.run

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
            release=time.monotonic_ns();sent=b'cm_parm\n'
            c.write(directory/'native.json.input-gate.json',dict(schema='rook2-placement-input-gate-v1',implementation='python-idle',gate_sha256=c.sha(Path(__file__)),
                ready_path=str(ready_path),ready_sha256=c.sha(ready_path),native_pid=ready['native_pid'],supervisor_pid=child.pid,
                release_monotonic_ns=str(release),first_write_bytes=len(sent),first_write_sha256=hashlib.sha256(sent).hexdigest()))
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
    hz=os.sysconf('SC_CLK_TCK');assert not (directory/'colors.json').exists()
    row=dict(variant=name,directory=str(directory),nativePid=pid,supervisorPid=child.pid,idleNs=end-begin,idleCpuTicks=after-before,tickHz=hz,idleCpuSeconds=(after-before)/hz,
        startupReplyNs=startup,startupCpuTicks=before,shutdownStartCpuTicks=after,idleStartMonotonicNs=begin,idleEndMonotonicNs=end,shutdownSupervisorNs=shutdown,
        wholeCpuSeconds=native['total_cpu_s'],wholeWallNs=native['wall_ns'],rssKiB=native['maxrss_linux_kib'],placement=c.audit_placement(directory,native,hashes),
        controllerStartMonotonicNs=started,controllerEndMonotonicNs=time.monotonic_ns(),
        boundaries='startup through cm_parm reply; all-thread process ticks for250ms; quit through joined supervisor exit; tick resolution',
        sha256={name:c.sha(directory/name) for name in ['launch.json','native.json','stdin.raw','stdout.raw','stderr']})
    row['environmentGuard']=dict(applicable=False,reason='deliberate-idle',accepted=None)
    c.write(directory/'probe.json',row);return row
