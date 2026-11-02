"""One fresh Node tree: behavioral subreaper/TERM3/KILL5, identity-safe waits.

Based on tt-prefetch-behavior/{short,regular12}/run.py. Unlike those stage-group
registries, this owner also reaps the one detached supervisor/native group.
No unrelated children may predate or be launched during this lifetime.
"""
import ctypes
import os
from pathlib import Path
import signal
import subprocess
import time


def identity(pid):
    try:
        raw=Path(f'/proc/{pid}/stat').read_text()
        fields=raw[raw.rfind(')')+2:].split()
        return dict(pid=pid,startTicks=fields[19],parent=int(fields[1]),pgid=int(fields[2]),state=fields[0])
    except (FileNotFoundError,ProcessLookupError):
        return None


def direct_children():
    return [int(item) for item in Path('/proc/self/task/'+str(os.getpid())+'/children').read_text().split()]


class SingleLifeOwner:
    """An exclusive, sequential collector owns exactly one Node launch tree."""
    def __init__(self):
        if direct_children():
            raise RuntimeError('single-life owner has pre-existing children')
        self.pid=os.getpid()
        self.child=None
        self.identities={}
        self.events=[]
        self.waits=[]
        self.libc=ctypes.CDLL(None,use_errno=True)
        previous=ctypes.c_int()
        if self.libc.prctl(37,ctypes.byref(previous),0,0,0)!=0:
            raise OSError(ctypes.get_errno(),'cannot query child subreaper')
        self.previous=previous.value
        if self.libc.prctl(36,1,0,0,0)!=0:
            raise OSError(ctypes.get_errno(),'cannot become owned-tree subreaper')

    def remember(self,pid):
        now=identity(pid)
        if now is None or now['parent']!=self.pid:
            raise RuntimeError('not a direct owned unreaped child')
        old=self.identities.get(pid)
        if old and old['startTicks']!=now['startTicks']:
            raise RuntimeError('owned PID identity changed')
        self.identities.setdefault(pid,now)
        return now

    def refresh(self):
        # Fresh process, empty initial children, one spawn: all adoptees belong
        # to this life, including a supervisor orphaned before any ready file.
        return {pid:self.remember(pid) for pid in direct_children()}

    def launch(self,command,stdout,stderr,environment):
        if self.child is not None:
            raise RuntimeError('single-life owner cannot launch twice')
        self.child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
            env=environment,start_new_session=True)
        self.remember(self.child.pid)
        return self.child

    def exited(self,pid):
        self.remember(pid)
        event=os.waitid(os.P_PID,pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
        return event is not None and event.si_pid==pid

    def signal_owned(self,pid,number):
        now=self.remember(pid)
        # No other wait/reap thread exists. This direct child remains unreaped,
        # so the identity cannot be recycled between this check and kill().
        try:
            os.kill(pid,number)
            self.events.append(dict(pid=pid,startTicks=now['startTicks'],pgid=now['pgid'],signal=number,
                monotonicNs=time.monotonic_ns()))
        except ProcessLookupError:
            pass

    def reap_owned(self,pid):
        now=self.remember(pid)
        waited,status,usage=os.wait4(pid,os.WNOHANG)
        if waited!=pid:
            raise RuntimeError('owned child was not terminal before reap')
        row=dict(**now,waitStatus=status,exit=os.waitstatus_to_exitcode(status),
            userCpuSeconds=usage.ru_utime,systemCpuSeconds=usage.ru_stime,maxrssKiB=usage.ru_maxrss)
        self.waits.append(row)
        if self.child is not None and pid==self.child.pid:
            self.child.returncode=row['exit']
        return row

    def finish_normal(self):
        children=self.refresh()
        if self.child is None or set(children)!={self.child.pid} or not self.exited(self.child.pid):
            raise RuntimeError('normal Node completion has live/adopted descendants')
        row=self.reap_owned(self.child.pid)
        if direct_children():
            raise RuntimeError('owned descendants remain after normal Node reap')
        return row

    def stop(self,absolute_deadline_ns):
        began=time.monotonic_ns()
        term_end=min(absolute_deadline_ns,began+3*10**9)
        kill_end=min(absolute_deadline_ns,term_end+5*10**9)
        sent_term,set_kill=set(),set()
        while True:
            children=self.refresh()
            if not children:
                break
            now=time.monotonic_ns()
            phase=signal.SIGTERM if now<term_end else signal.SIGKILL
            sent=sent_term if phase==signal.SIGTERM else set_kill
            # Node first: its death adopts any detached supervisor/native.
            order=sorted(children,key=lambda pid:pid!=self.child.pid) if self.child else list(children)
            for pid in order:
                if not self.exited(pid) and pid not in sent:
                    self.signal_owned(pid,phase)
                    sent.add(pid)
            children=self.refresh()
            if children and all(self.exited(pid) for pid in children):
                # Reap other adoptees before the Node leader; no signal follows
                # a reaped identity. A dying supervisor's native is adopted here.
                order=sorted(children,key=lambda pid:pid==self.child.pid) if self.child else list(children)
                for pid in order:
                    self.reap_owned(pid)
                if not direct_children():
                    break
            if time.monotonic_ns()>=kill_end:
                break
            time.sleep(.01)
        remaining=list(self.refresh().values())
        return dict(complete=not remaining,startedMonotonicNs=began,endedMonotonicNs=time.monotonic_ns(),
            deadlineMonotonicNs=kill_end,signals=self.events,waits=self.waits,remaining=remaining,
            ownership='exclusive fresh collector subreaper; only direct owned unreaped PID signals; no cached killpg',
            metricLimit='Emergency wait4 rows are cleanup evidence; never substitute them for native.json timing')

    def close(self):
        if direct_children():
            raise RuntimeError('cannot close subreaper with unresolved owned children')
        if self.libc.prctl(36,self.previous,0,0,0)!=0:
            raise OSError(ctypes.get_errno(),'cannot restore process-local subreaper')
