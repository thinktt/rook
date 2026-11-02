#!/usr/bin/env python3
"""One explicitly invoked kernel ownership negative; no Rook/build/profile.

UNRUN SOURCE CONTROL: real Node SIGKILL after detached supervisor/native spawn,
before any ready/input gate. Must be authorized outside a native quiet window.
"""
import json
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
from ownership import SingleLifeOwner
from account_threads import HOUSEKEEPING


def put(path,value):
    pending=path.with_suffix(path.suffix+'.pending')
    assert not path.exists()
    with pending.open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
    pending.rename(path)


def fixture_supervisor(directory):
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    native=os.fork()
    if native==0:
        while True:signal.pause()
    put(directory/'fixture-native.json',dict(supervisorPid=os.getpid(),pgid=os.getpgrp(),nativePid=native))
    while True:signal.pause()


def main():
    if sys.argv[1:2]==['--fixture-supervisor']:
        fixture_supervisor(Path(sys.argv[2]));return
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert sorted(os.sched_getaffinity(0))==sorted(HOUSEKEEPING)
    out=args.output.resolve();assert out.is_relative_to(Path('/home/legolas/rook2-experiments'))
    out.mkdir();started=time.monotonic_ns();deadline=started+12*10**9
    code="""const cp=require('node:child_process'),fs=require('node:fs');
const sup=cp.spawn('/usr/bin/python3',[process.argv[1],'--fixture-supervisor',process.argv[2]],{detached:true,stdio:'ignore'});
sup.on('spawn',()=>fs.writeFileSync(process.argv[2]+'/fixture-node.json',JSON.stringify({nodePid:process.pid,supervisorPid:sup.pid}),{flag:'wx'}));
setInterval(()=>{},1000);"""
    owner=None;cleanup=None;stopping=False;received=[]
    def interrupted(number,_frame):
        received.append(number)
        if not stopping:raise InterruptedError('external signal '+str(number))
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,interrupted)
    result=dict(complete=False,failure=None,scope='Synthetic Node/supervisor/native ownership only;no engine or performance evidence',
        startedMonotonicNs=started,deadlineMonotonicNs=deadline)
    try:
        owner=SingleLifeOwner()
        with (out/'stdout').open('xb') as stdout,(out/'stderr').open('xb') as stderr:
            child=owner.launch(['/usr/bin/node','-e',code,str(Path(__file__).resolve()),str(out)],stdout,stderr,
                dict(PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1'))
            while not (out/'fixture-native.json').exists() or not (out/'fixture-node.json').exists():
                assert time.monotonic_ns()<deadline-8*10**9,'fixture startup cap'
                assert not owner.exited(child.pid),'fixture Node exited before injection'
                time.sleep(.01)
            node=json.loads((out/'fixture-node.json').read_text());native=json.loads((out/'fixture-native.json').read_text())
            assert node['nodePid']==child.pid and node['supervisorPid']==native['supervisorPid']==native['pgid']
            assert not list(out.glob('*.ready')) and not list(out.glob('*.input-gate.json'))
            owner.signal_owned(child.pid,signal.SIGKILL)
            stopping=True
            cleanup=owner.stop(deadline)
            assert cleanup['complete'] and not cleanup['remaining']
            assert {row['pid'] for row in cleanup['waits']}=={child.pid,native['supervisorPid'],native['nativePid']}
            assert child.returncode==-signal.SIGKILL and not received
            result.update(complete=True,injection='Node SIGKILL after detached spawn,before any ready',fixture=node,
                detached=native,cleanup=cleanup)
    except BaseException as error:
        stopping=True
        result['failure']=repr(error)
        if owner is not None and cleanup is None:result['cleanup']=owner.stop(deadline)
        raise
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as error:result.update(complete=False,ownershipCloseFailure=repr(error))
        result['receivedSignals']=received
        result['endedMonotonicNs']=time.monotonic_ns()
        if result['endedMonotonicNs']>=deadline:result.update(complete=False,deadlineSatisfied=False)
        else:result['deadlineSatisfied']=True
        put(out/'result.json',result)
    assert result['complete'] and result['deadlineSatisfied']


if __name__=='__main__':main()
