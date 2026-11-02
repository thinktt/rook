#!/usr/bin/python3
"""Prepare or run two count-only replays; never builds/tests/retries."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
import collector_common as c
import collector_life

def main():
    start=time.monotonic_ns()
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('prepare')
    for name in ['candidate','candidate-build','build-adapter','source-ready','focused-receipt','output']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--candidate-sha256',required=True)
    p.add_argument('--source-ready-sha256',required=True);p.add_argument('--build-adapter-sha256',required=True)
    p=sub.add_parser('run');p.add_argument('--preparation',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();assert sorted(os.sched_getaffinity(0))==c.H
    if args.action=='prepare':
        c.prepare(args);print('Source/image/schedule preparation only; native starts0');return
    signals=[]
    def stopped(number,_frame):signals.append(dict(signal=number,monotonicNs=time.monotonic_ns()))
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,stopped)
    deadline=start+c.LIMITS['pipelineSeconds']*10**9
    prep=c.preparation(args.preparation);out=args.output.resolve()
    assert out.parent==c.RAW and out.name.startswith('depth3-packet-census-counts-') and not out.exists()
    out.mkdir();(out/'lives').mkdir()
    state=dict(schema='rook2-depth3-packet-collector-v1',complete=False,collectionComplete=False,accepted=False,failure=None,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,preparation=str(args.preparation.resolve()),
        preparationSha256=c.sha(args.preparation),inputSha256=prep['inputSha256'],schedule=prep['schedule'],options=prep['options'],image=prep['image'],imageSha256=prep['imageSha256'],
        signals=signals,runs=[],finalAudit=None)
    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)
    placement=c.housekeeping.Placement();house=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
    def save_house():
        house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in placement.original.items()]
        house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in placement.leaders.items()]
        c.write(out/'housekeeping.json',house)
    try:
        for label in prep['schedule']:
            assert not signals and time.monotonic_ns()<deadline-c.LIMITS['cleanupSeconds']*10**9
            house['applies'].append(placement.apply(set(c.H)));save_house()
            directory=out/'lives'/c.name_of(label)
            row=collector_life.run(directory,label,dict(path=prep['image'],sha256=prep['imageSha256']),
                deadline-c.LIMITS['auditSeconds']*10**9,prep['inputSha256'],signals)
            state['runs'].append(dict(label,directory=str(directory),rowSha256=c.sha(directory/'row.json'),
                ownershipSha256=c.sha(directory/'ownership.json')))
            c.write(out/'result.json',state)
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
        except BaseException as error:house['failure']=repr(error);state['collectionComplete']=False
        save_house();state['collectionEndedMonotonicNs']=time.monotonic_ns();c.write(out/'result.json',state)
    try:
        assert state['collectionComplete'] and state['failure'] is None and not signals and house['failure'] is None
        assert c.preparation(args.preparation)==prep
        command=['/usr/bin/python3','-B',str(c.HERE/'collector_audit.py'),str(out),'--output',str(out/'audit.json'),'--collection-stage']
        began=time.monotonic_ns();audit_deadline=min(deadline,began+c.LIMITS['auditSeconds']*10**9)
        owner=c.SingleLifeOwner();terminal=dict(argv=command,startedMonotonicNs=began,deadlineMonotonicNs=audit_deadline,
            complete=False,failure=None)
        try:
            with (out/'audit.stdout').open('xb') as stdout,(out/'audit.stderr').open('xb') as stderr:
                if signals or time.monotonic_ns()>=audit_deadline-c.LIMITS['cleanupSeconds']*10**9:
                    raise InterruptedError('final audit prelaunch stop/deadline')
                child=owner.launch(command,stdout,stderr,os.environ.copy());terminal['pid']=child.pid
                while not owner.exited(child.pid):
                    if signals or time.monotonic_ns()>=audit_deadline-c.LIMITS['cleanupSeconds']*10**9:
                        raise InterruptedError('final audit stop/deadline')
                    time.sleep(.05)
                terminal['wait']=owner.finish_normal();assert terminal['wait']['exit']==terminal['wait']['waitStatus']==0
            terminal['complete']=True
        except BaseException as error:
            terminal['failure']=repr(error)
            try:terminal['cleanup']=owner.stop(audit_deadline)
            except BaseException as cleanup_error:terminal['cleanupFailure']=repr(cleanup_error)
            raise
        finally:
            try:owner.close()
            except BaseException as error:terminal.update(complete=False,closeFailure=repr(error))
            terminal['endedMonotonicNs']=time.monotonic_ns()
            terminal['stdoutSha256']=c.sha(out/'audit.stdout');terminal['stderrSha256']=c.sha(out/'audit.stderr')
            terminal['complete'] &= terminal['endedMonotonicNs']<audit_deadline and not signals
            c.write(out/'audit-terminal.json',terminal);state['finalAudit']=terminal
        assert terminal['complete'] and c.read(out/'audit.json')['complete']
        state['complete']=True;state['accepted']=True
    except BaseException as error:state['failure']=state['failure'] or repr(error)
    finally:
        state['endedMonotonicNs']=time.monotonic_ns();state['deadlineSatisfied']=state['endedMonotonicNs']<deadline
        try:state['inputBytesUnchanged']=c.preparation(args.preparation)==prep
        except BaseException as error:
            state['inputBytesUnchanged']=False;state['failure']=state['failure'] or repr(error)
        state['complete'] &= state['deadlineSatisfied'] and state['inputBytesUnchanged'] and not signals and state['failure'] is None
        state['accepted']=state['complete'];c.write(out/'result.json',state)
    print('counts complete' if state['complete'] else 'counts failed: '+str(state['failure']),flush=True)
    if not state['complete']:raise SystemExit(1)

if __name__=='__main__':main()
