#!/usr/bin/env python3
"""One fixed bounded actual-child-map comparison; never builds or retries."""
import argparse
import os
from pathlib import Path
import signal
import sys
import time
sys.dont_write_bytecode=True
import campaign_common as c

def main():
    start=time.monotonic_ns()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare',type=Path);p.add_argument('--preparation',type=Path);p.add_argument('--output',type=Path)
    args=p.parse_args()
    assert sorted(os.sched_getaffinity(0))==c.H8
    if args.prepare:
        assert args.preparation is None and args.output is None;c.prepare(args.prepare);print('prospective inputs pinned; no native work');return
    assert args.preparation and args.output
    prep=c.preparation(args.preparation)
    out=args.output.resolve();assert out.parent==c.RAW and not out.exists();out.mkdir();(out/'stages').mkdir();(out/'lives').mkdir()
    deadline=start+c.LIMITS['pipelineSeconds']*10**9
    signals=[]
    smoke=c.load('actual_map_campaign_supervision',c.HERE/'smoke.py');smoke.OUT=out/'stages';smoke.SIGNALS=signals
    for number in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(number,smoke.on_signal)
    housekeeping=c.load('actual_map_campaign_housekeeping',c.HERE.parent/'coarse-pure-salvage/housekeeping.py')
    placement=housekeeping.Placement()
    state=dict(schema='rook2-actual-child-map-campaign-v1',complete=False,campaignAccepted=False,collectionComplete=False,failure=None,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,preparation=str(args.preparation.resolve()),preparationSha256=c.sha(args.preparation),
        inputSha256=prep['inputSha256'],schedule=c.schedule(),configs=c.configs(),signals=signals,stages=[],runs=[],idle=[])
    c.write(out/'plan.json',dict(state));c.write(out/'result.json',state)
    def stage(name,command,seconds):
        stop=min(deadline-30*10**9,time.monotonic_ns()+seconds*10**9)
        row=smoke.stage(name,command,stop);state['stages'].append(row);c.write(out/'result.json',state);return row
    restored=None
    try:
        for name in c.NAMES:
            placement.apply(c.H8)
            directory=out/('idle-'+name)
            stage('idle-'+name,c.idle_command(name,directory),c.LIMITS['idleStageSeconds'])
            state['idle'].append(dict(config=name,directory=str(directory),resultSha256=c.sha(directory/'result.json')))
            c.write(out/'result.json',state)
        for label in c.schedule():
            assert not signals
            placement.apply(c.H8)
            name=c.life_name(label);directory=out/'lives'/name
            stage(name,c.collector_command(label,directory),c.LIMITS['searchStageSeconds'])
            audit_path=out/(name+'.audit.json')
            stage(name+'-audit',['/usr/bin/python3','-B',str(c.PLACEMENT/'audit.py'),str(directory),'--output',str(audit_path)],40)
            state['runs'].append(dict(label,directory=str(directory),auditPath=str(audit_path),auditSha256=c.sha(audit_path)))
            c.write(out/'result.json',state)
        state['collectionComplete']=True
    except BaseException as error:state['failure']=repr(error)
    finally:
        try:restored=placement.restore()
        except BaseException as error:state.update(restoreFailure=repr(error),collectionComplete=False)
        hk=dict(schema='rook2-actual-child-map-campaign-housekeeping-v1',helperCpus=c.H8,applies=placement.events,
            originals=[dict(pid=pid,tid=tid,starttime=tick,affinity=mask) for (pid,tid,tick),mask in placement.original.items()],
            leaders=[dict(pid=pid,starttime=tick,affinity=mask) for (pid,tick),mask in placement.leaders.items()],
            restored=restored,postRestoreSelfAffinity=sorted(os.sched_getaffinity(0)))
        c.write(out/'housekeeping.json',hk)
        state['inputBytesUnchanged']=all(c.sha(p)==digest for p,digest in prep['inputSha256'].items()) and c.sha(args.preparation)==state['preparationSha256']
        state['collectionEndedMonotonicNs']=time.monotonic_ns();c.write(out/'result.json',state)
    try:
        assert state['collectionComplete'] and state['failure'] is None and state['inputBytesUnchanged'] and not signals
        final_deadline=min(deadline,time.monotonic_ns()+c.LIMITS['finalAuditSeconds']*10**9)
        row=smoke.stage('campaign-audit',['/usr/bin/python3','-B',str(c.HERE/'campaign_audit.py'),str(out),
            '--output',str(out/'audit.json'),'--collection-stage'],final_deadline)
        state['stages'].append(row)
        assert c.read(out/'audit.json')['campaignNativeWorkParityVerified']
        state['complete']=True;state['campaignAccepted']=True
    except BaseException as error:
        state['failure']=state['failure'] or repr(error)
    finally:
        state['endedMonotonicNs']=time.monotonic_ns();state['deadlineSatisfied']=state['endedMonotonicNs']<deadline
        state['inputBytesUnchanged']=all(c.sha(p)==digest for p,digest in prep['inputSha256'].items()) and c.sha(args.preparation)==state['preparationSha256']
        state['complete'] &= state['deadlineSatisfied'] and state['inputBytesUnchanged'] and not signals
        state['campaignAccepted']=state['complete']
        c.write(out/'result.json',state)
    print('campaign complete' if state['complete'] else 'campaign failed: '+str(state['failure']),flush=True)
    if not state['complete']:raise SystemExit(1)

if __name__=='__main__':main()
