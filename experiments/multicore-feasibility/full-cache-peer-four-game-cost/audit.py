#!/usr/bin/python3
"""Saved-only complete-game byte/accounting reparse; no engine/compiler launch."""
import argparse,math,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def owned_stage(raw,row,argv,previous,deadline,parent,cap,audit=False):
    assert row['argv']==argv and row['complete'] and row['failure'] is None and 'cleanup' not in row
    wait,identity=row['wait'],row['identity'];assert row['pid']==wait['pid']==identity['pid'] and wait['startTicks']==identity['startTicks']
    assert wait['parent']==identity['parent']==parent and wait['pgid']==identity['pgid']==row['pid'] and wait['exit']==wait['waitStatus']==0 and wait['state']=='Z'
    assert not Path('/proc/'+str(row['pid'])).exists()
    assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=deadline
    assert row['deadlineMonotonicNs']==min(deadline if audit else deadline-120*10**9,row['startedMonotonicNs']+cap*10**9)
    return row['endedMonotonicNs']

def audit_run(raw,during=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json');prep=c.preparation(state['preparation'])
    assert state['schema']==plan['schema']=='rook2-full-cache-peer-four-game-cost-pipeline-v1'
    assert c.sha(state['preparation'])==state['preparationSha256']==plan['preparationSha256']
    for key in ['preparation','inputSha256','startedMonotonicNs','deadlineMonotonicNs','ownerIdentity','initialAffinity','schedule','variants','priorEvidence','clocksAreSeparate']:assert state[key]==plan[key]
    assert state['inputSha256']==prep['inputSha256'] and state['schedule']==prep['schedule']==c.schedule() and state['variants']==prep['variants']==c.variants()
    assert state['priorEvidence']==prep['admission'] and state['clocksAreSeparate'] and state['initialAffinity']==c.H
    assert state['collectionComplete'] and state['failure'] is None and not state['signals']
    start,deadline=state['startedMonotonicNs'],state['deadlineMonotonicNs'];assert deadline==start+1800*10**9
    assert start<state['collectionEndedMonotonicNs']<deadline
    if during:assert not state['complete'] and not state['accepted'] and time.monotonic_ns()<deadline
    else:
        assert state['complete'] and state['accepted'] and state['deadlineSatisfied'] and state['inputsUnchanged']
        assert state['endedMonotonicNs']<deadline and state['restoredAffinity']==c.H and state['remainingDirectChildren']==[]
        assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists()
    assert len(state['runs'])==24 and len(state['combines'])==2
    rows=[];native_pids=set();runner_pids=set();supervisor_pids=set();previous=start;posts=searches=0
    for step,saved in zip(c.schedule(),state['runs']):
        directory=raw/'lives'/c.name_of(step)
        assert saved==dict(step,directory=str(directory),rowSha256=c.sha(directory/'row.json'),ownershipSha256=c.sha(directory/'ownership.json'))
        row=c.read(directory/'row.json');assert all(row[k]==v for k,v in step.items())
        for path,digest in row['filesSha256'].items():assert c.sha(directory/path)==digest
        native,counts,total=c.audit_game(directory,step,prep['variants'][step['variant']],prep['inputSha256'])
        previous=c.UTIL.owned(directory,row,previous,deadline,state['ownerIdentity']['pid']);assert previous<=state['collectionEndedMonotonicNs']
        assert row['nativePid']==native['native_pid'] and row['nativeSupervisorPid']==native['supervisor_pid'] and row['nativeReceipt']==c.bind(directory/'game/native'/f"{native['supervisor_pid']}.json")
        assert row['wholeWallNs']==native['wall_ns'] and row['wholeCpuSeconds']==native['total_cpu_s'] and row['rssKiB']==native['maxrss_linux_kib']
        assert row['nativeUserCpuSeconds']==native['user_cpu_s'] and row['nativeSystemCpuSeconds']==native['system_cpu_s']
        assert all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>0 for k in c.METRICS)
        assert (row['searches'],row['posts'],row['rawBytes'])==(counts['searches'],counts['posts'],total)
        assert row['nativePid'] not in native_pids and row['replayRunnerPid'] not in runner_pids and row['nativeSupervisorPid'] not in supervisor_pids
        native_pids.add(row['nativePid']);runner_pids.add(row['replayRunnerPid']);supervisor_pids.add(row['nativeSupervisorPid'])
        rows.append(dict(step,**{k:row[k] for k in c.METRICS},searches=row['searches'],posts=row['posts'],rawBytes=total,nativeReceipt=row['nativeReceipt']))
        posts+=counts['posts'];searches+=counts['searches']
    assert posts==11602 and searches==1264 and len(native_pids)==len(runner_pids)==len(supervisor_pids)==24
    housekeeping=c.UTIL.housekeeping(raw,24)
    combinations={}
    for name,row in zip(c.NAMES,state['combines']):
        reports=[raw/'lives'/c.name_of(step)/'game/report.json' for step in c.schedule() if step['variant']==name]
        command=['/usr/bin/node',str(c.KIT/'combine.mjs'),'--report',str(raw/('combined-'+name+'.json')),*map(str,reports)]
        previous=owned_stage(raw,row,command,previous,deadline,state['ownerIdentity']['pid'],20)
        for stream in ['stdout','stderr']:assert c.sha(raw/('combine-'+name+'.'+stream))==row[stream+'Sha256']
        assert (raw/('combine-'+name+'.stderr')).stat().st_size==0
        combined=c.read(raw/('combined-'+name+'.json'));assert c.read(raw/('combine-'+name+'.stdout'))==combined
        assert combined['pass'] and combined['completeIndependentGames'] and not combined['completeFocusedReplay'] and not combined['completeGameplayQualification']
        assert combined['reportCount']==12 and combined['command']==c.launcher(prep['variants'][name]) and combined['inventory']==dict(games=12,searches=632,families=dict(main=4,openings=4,switching=4))
        assert combined['fixtureSha256']==c.sha(c.FIXTURE) and combined['runnerSha256']==c.sha(c.KIT/'run.mjs') and combined['executableSha256']==c.sha('/usr/bin/python3')
        combinations[name]=c.bind(raw/('combined-'+name+'.json'))
    terminal=state['finalAudit'];argv=['/usr/bin/python3','-B',str(c.HERE/'audit.py'),str(raw),'--output',str(raw/'audit.json'),'--collection-stage']
    assert terminal['argv']==argv and terminal['deadlineMonotonicNs']==min(deadline,terminal['startedMonotonicNs']+120*10**9)
    assert previous<=state['collectionEndedMonotonicNs']<=terminal['startedMonotonicNs']<terminal['deadlineMonotonicNs']<=deadline
    if not during:
        owned_stage(raw,terminal,argv,previous,deadline,state['ownerIdentity']['pid'],120,True)
        for stream in ['stdout','stderr']:assert c.sha(raw/('audit.'+stream))==terminal[stream+'Sha256']
        assert (raw/'audit.stderr').stat().st_size==0 and c.read(raw/'audit.json')['complete']
    totals={name:dict(wholeWallNs=sum(r['wholeWallNs'] for r in rows if r['variant']==name),wholeCpuSeconds=sum(r['wholeCpuSeconds'] for r in rows if r['variant']==name)) for name in c.NAMES}
    memory={name:c.UTIL.dist([r['rssKiB'] for r in rows if r['variant']==name]) for name in c.NAMES}
    pairs=[]
    for game in c.GAMES:
        a,b=[next(r for r in rows if r['game']==game['id'] and r['variant']==name) for name in ['new4on','ccc3on']]
        pairs.append(dict(game=game['id'],family=game['family'],wallRatio=a['wholeWallNs']/b['wholeWallNs'],cpuRatio=a['wholeCpuSeconds']/b['wholeCpuSeconds'],wallDeltaNs=a['wholeWallNs']-b['wholeWallNs'],rssDeltaKiB=a['rssKiB']-b['rssKiB']))
    ratios={k:totals['new4on'][k]/totals['ccc3on'][k] for k in ['wholeWallNs','wholeCpuSeconds']}
    families={family:{name:{k:sum(r[k] for r in rows if r['variant']==name and next(g for g in c.GAMES if g['id']==r['game'])['family']==family) for k in ['wholeWallNs','wholeCpuSeconds']} for name in c.NAMES} for family in ['main','openings','switching']}
    return dict(schema='rook2-full-cache-peer-four-game-cost-audit-v1',complete=True,terminalPipelineVerified=not during,
        startedMonotonicNs=start,deadlineMonotonicNs=deadline,seconds=1800,searchLives=24,searches=1264,posts=11602,warmups=0,idleLives=0,retries=0,newTests=0,newBuilds=0,newTraining=0,newMerges=0,
        admission=prep['admission'],rows=rows,totals=totals,new4VsCCC3=ratios,memoryKiB=memory,pairs=pairs,familyTotals=families,
        breadth=dict(faster=sum(p['wallRatio']<1 for p in pairs),slower=sum(p['wallRatio']>1 for p in pairs),ties=sum(p['wallRatio']==1 for p in pairs)),
        combinedReports=combinations,housekeeping=housekeeping,searchEndpointClocks=False,qualificationTimingsPooled=False,
        performanceQualification=False,qualification=False,adoption=False,
        limits='One paired lifetime observation/game/config, alternating order. All-thread native CPU, native process wall and per-life maxRSS only. Different workload from54 profiling cases; prior qualification timings remain separate. No significance, search endpoint, cold final N/R ledger, official performance qualification, full3288 or adoption claim.')
def main():
    def forbidden(*a,**k):raise AssertionError('saved audit cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage);result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns());assert result['auditEndedMonotonicNs']<result['deadlineMonotonicNs'];c.write(args.output,result)
if __name__=='__main__':main()
