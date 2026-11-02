#!/usr/bin/env python3
"""Real synthetic gate/failure controls, never Rook or placement evidence.

Invalid ready documents deliberately declare fictional helper identities/masks.
All actual dummy processes inherit H8; gate validation is exercised against the
frozen implementation. Native stdin and actual wait statuses are separate proof.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
from ownership import SingleLifeOwner,identity,direct_children
from account_threads import HOUSEKEEPING
HERE=Path(__file__).resolve().parent
CASES=['malformed_ready','missing_ready','missing_role','duplicate_role','wrong_role','wrong_mask',
       'gate_chronology','node_nonzero','supervisor_abnormal','native_abnormal']

def put(path,value):
    path=Path(path);pending=path.with_suffix(path.suffix+'.pending')
    with pending.open('x') as out:json.dump(value,out,indent=2);out.write('\n')
    pending.rename(path)

def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def info():return dict(pid=os.getpid(),ppid=os.getppid(),pgid=os.getpgrp(),affinity=sorted(os.sched_getaffinity(0)))

def native(directory,case):
    received=bytearray()
    def finish(number=None):
        put(directory/'native-input.json',dict(**info(),bytes=len(received),sha256=hashlib.sha256(received).hexdigest(),signal=number))
        if number:
            signal.signal(number,signal.SIG_DFL);os.kill(os.getpid(),number)
    def term(number,_frame):finish(number)
    signal.signal(signal.SIGTERM,term)
    put(directory/'native-start.json',info())
    if case=='native_abnormal':finish();os._exit(37)
    while True:
        data=os.read(0,4096)
        if not data:finish();return
        received.extend(data)
        if len(received)>65536:raise RuntimeError('synthetic stdin cap')

def supervisor(directory,case):
    stopped=[]
    signal.signal(signal.SIGTERM,lambda number,_frame:stopped.append(number))
    child=os.fork()
    if child==0:
        os.execve('/usr/bin/python3',['/usr/bin/python3',str(Path(__file__).resolve()),'--fixture-native',str(directory),case],dict(os.environ))
    stop=time.monotonic()+2
    while not (directory/'native-start.json').exists():
        assert time.monotonic()<stop
        time.sleep(.005)
    put(directory/'supervisor-start.json',dict(**info(),nativePid=child))
    if case=='supervisor_abnormal':os._exit(31)
    if case not in ['missing_ready','node_nonzero','native_abnormal']:
        keys=[str(child+i) for i in range(4)]
        names=dict(zip(keys,['synthetic-owner','rook2-eval-whit','rook2-eval-blac','rook2-map-child']))
        masks=dict(zip(keys,[[14],[6],[4],[2]]))
        value=dict(schema='rook2-external-placement-ready-v1',native_pid=child,supervisor_pid=os.getpid(),expected_threads=4,
            engine='/usr/bin/python3',ready_monotonic_ns=str(time.monotonic_ns()),fixture_only=True,
            native_pre_exec=dict(pid=child,pgid=os.getpid(),affinity=[2,4,6,14]),
            native_post_exec=dict(path='/usr/bin/python3',pgid=os.getpid(),affinity=[14],tasks=keys,task_names=names,task_affinities=masks))
        if case=='missing_role':names.pop(keys[-1])
        if case=='duplicate_role':names[keys[-1]]='rook2-eval-whit'
        if case=='wrong_role':names[keys[-1]]='synthetic-wrong'
        if case=='wrong_mask':masks[keys[1]]=[4]
        if case=='gate_chronology':value['ready_monotonic_ns']=str(time.monotonic_ns()+10**20)
        if case=='malformed_ready':(directory/'native.json.ready').write_text('{broken json\n')
        else:put(directory/'native.json.ready',value)
    sent=False
    while True:
        event=os.waitid(os.P_PID,child,os.WEXITED|os.WNOHANG|os.WNOWAIT)
        if event is not None:break
        if stopped and not sent:
            os.kill(child,signal.SIGTERM);sent=True
        time.sleep(.005)
    before=identity(child)
    pid,status,usage=os.wait4(child,0)
    put(directory/'supervisor-wait.json',dict(**info(),nativePid=pid,nativeIdentity=before,waitStatus=status,
        exit=os.waitstatus_to_exitcode(status),userCpuSeconds=usage.ru_utime,systemCpuSeconds=usage.ru_stime,
        maxrssKiB=usage.ru_maxrss,receivedSignals=stopped))
    os._exit(os.waitstatus_to_exitcode(status) if os.WIFEXITED(status) else 128+os.WTERMSIG(status))

NODE=r"""import cp from 'node:child_process';import fs from 'node:fs';
const cfg=JSON.parse(fs.readFileSync(process.env.ROOK2_WIRE_TAP_CONFIG));
const [command,...args]=cfg.expectedArgv;
const sup=cp.spawn(command,args,{detached:true,stdio:['pipe','inherit','inherit']});
sup.on('error',e=>{fs.writeFileSync(cfg.fixtureDirectory+'/node-spawn-error',String(e));process.exit(91)});
sup.on('exit',(code,signal)=>{fs.writeFileSync(cfg.fixtureDirectory+'/supervisor-exit.json',JSON.stringify({pid:sup.pid,code,signal}));
 if(['supervisor_abnormal','native_abnormal'].includes(cfg.fixtureCase))process.exit(code??92);});
fs.writeFileSync(cfg.fixtureDirectory+'/node-start.json',JSON.stringify({pid:process.pid,supervisorPid:sup.pid}));
if(cfg.fixtureCase==='node_nonzero'){
 const timer=setInterval(()=>{if(fs.existsSync(cfg.fixtureDirectory+'/supervisor-start.json')){clearInterval(timer);process.exit(23)}},5);
}else if(!['supervisor_abnormal','native_abnormal'].includes(cfg.fixtureCase)){
 fs.writeFileSync(cfg.fixtureDirectory+'/first-write-attempt.json',JSON.stringify({bytes:32}));
 sup.stdin.write('SYNTHETIC INPUT MUST BE BLOCKED\n');
}else setInterval(()=>{},1000);
"""

def one(directory,case,outer_deadline):
    directory.mkdir();began=time.monotonic_ns();deadline=min(outer_deadline,began+23*10**9)
    script=Path(__file__).resolve();record=directory/'native.json'
    expected=['/usr/bin/python3',str(script),'--fixture-supervisor',str(directory),case,'--record',str(record),'--thread-budget','4']
    config=dict(expectedArgv=expected,nativeExecutable='/usr/bin/python3',fixtureDirectory=str(directory),fixtureCase=case)
    put(directory/'tap-config.json',config)
    command=['/usr/bin/node','--import',str(HERE/'placement_gate.mjs'),'--input-type=module','-e',NODE]
    result=dict(case=case,complete=False,failure=None,startedMonotonicNs=began,deadlineMonotonicNs=deadline,
        command=command,scope='Synthetic invalid declarations; H8 dummy processes; not actual native placement or timing evidence')
    owner=None;cleanup=None;stopping=False
    try:
        owner=SingleLifeOwner()
        with (directory/'stdout').open('xb') as stdout,(directory/'stderr').open('xb') as stderr:
            child=owner.launch(command,stdout,stderr,dict(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',ROOK2_WIRE_TAP_CONFIG=str(directory/'tap-config.json')))
            while not owner.exited(child.pid):
                assert time.monotonic_ns()<deadline-8*10**9,'synthetic startup/execution cap'
                assert (directory/'stdout').stat().st_size<=65536 and (directory/'stderr').stat().st_size<=65536
                time.sleep(.01)
            stopping=True;cleanup=owner.stop(deadline)
        assert cleanup['complete'] and not cleanup['remaining'] and not direct_children()
        assert not (directory/'native.json.input-gate.json').exists(),'gate incorrectly released input'
        observed=read(directory/'native-input.json');assert observed['bytes']==0
        native_start=read(directory/'native-start.json');sup=read(directory/'supervisor-start.json')
        assert observed['pid']==native_start['pid']==sup['nativePid']
        assert native_start['affinity']==observed['affinity']==sup['affinity']==sorted(HOUSEKEEPING)
        node_wait=[row for row in cleanup['waits'] if row['pid']==child.pid];assert len(node_wait)==1
        expected_node=23 if case=='node_nonzero' else 31 if case=='supervisor_abnormal' else 37 if case=='native_abnormal' else 1
        assert node_wait[0]['exit']==expected_node,(case,node_wait[0]['exit'])
        if case=='supervisor_abnormal':
            event=read(directory/'supervisor-exit.json');assert event['code']==31 and event['signal'] is None
            assert not (directory/'supervisor-wait.json').exists(),'aborted supervisor fabricated a native receipt'
            assert any(row['pid']==native_start['pid'] for row in cleanup['waits']),'native not reaped after supervisor failure'
        elif case=='native_abnormal':
            receipt=read(directory/'supervisor-wait.json');assert receipt['nativePid']==native_start['pid'] and receipt['exit']==37 and receipt['waitStatus']==37<<8
        if case not in ['node_nonzero','supervisor_abnormal','native_abnormal']:
            error=(directory/'stderr').read_text()
            expected_error={'malformed_ready':'SyntaxError','missing_ready':'external placement ready deadline','missing_role':'invalid role-based external placement identity',
                'duplicate_role':'missing/duplicate/unexpected/wrongly pinned named helper','wrong_role':'missing/duplicate/unexpected/wrongly pinned named helper',
                'wrong_mask':'missing/duplicate/unexpected/wrongly pinned named helper','gate_chronology':'placement chronology'}[case]
            assert expected_error in error,(case,error)
        result.update(complete=True,noGateRelease=True,nativeReceivedBytes=observed['bytes'],nodeExit=node_wait[0]['exit'],cleanup=cleanup,
            nativeWaitReceipt='supervisor-wait.json' if (directory/'supervisor-wait.json').exists() else None)
    except BaseException as error:
        stopping=True;result['failure']=repr(error)
        if owner is not None and cleanup is None:cleanup=owner.stop(deadline)
        result['cleanup']=cleanup
        raise
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as error:result.update(complete=False,ownershipCloseFailure=repr(error))
        result['endedMonotonicNs']=time.monotonic_ns()
        result['deadlineSatisfied']=result['endedMonotonicNs']<deadline
        put(directory/'result.json',result)
    assert result['complete'] and result['deadlineSatisfied']
    return result

def main():
    if sys.argv[1:2]==['--fixture-native']:native(Path(sys.argv[2]),sys.argv[3]);return
    if sys.argv[1:2]==['--fixture-supervisor']:supervisor(Path(sys.argv[2]),sys.argv[3]);return
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert sorted(os.sched_getaffinity(0))==sorted(HOUSEKEEPING)
    out=args.output.resolve();assert out.is_relative_to(Path('/home/legolas/rook2-experiments'));out.mkdir()
    began=time.monotonic_ns();deadline=began+120*10**9
    paths=[Path(__file__).resolve(),HERE/'ownership.py',HERE/'placement_gate.mjs',HERE/'account_threads.py',Path('/usr/bin/python3'),Path('/usr/bin/node')]
    before={str(path):sha(path) for path in paths}
    summary=dict(complete=False,failure=None,startedMonotonicNs=began,deadlineMonotonicNs=deadline,sourceBefore=before,
        cases=[],affinity=sorted(HOUSEKEEPING),scope='Real synthetic negatives only; no Rook/build/profile/placement/timing claim')
    try:
        for case in CASES:
            summary['cases'].append(one(out/case,case,deadline));print(case+' terminal: blocked input,clean tree',flush=True)
        summary['sourceAfter']={str(path):sha(path) for path in paths};assert summary['sourceAfter']==before
        summary['complete']=True
    except BaseException as error:summary['failure']=repr(error);raise
    finally:
        summary['endedMonotonicNs']=time.monotonic_ns();summary['deadlineSatisfied']=summary['endedMonotonicNs']<deadline
        summary['remainingDirectChildren']=direct_children();put(out/'result.json',summary)
    assert summary['complete'] and summary['deadlineSatisfied'] and not summary['remainingDirectChildren']

if __name__=='__main__':main()
