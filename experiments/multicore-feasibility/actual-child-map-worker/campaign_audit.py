#!/usr/bin/env python3
"""Independent saved-data audit for the fixed actual-child-map campaign."""
import argparse
import os
from pathlib import Path
import statistics
import sys
import time
sys.dont_write_bytecode=True
import campaign_common as c

METRICS=['searchWallNs','wholeCpuSeconds','wholeWallNs','nonSearchWallNs','rssKiB']

def dist(values):return dict(samples=values,min=min(values),median=statistics.median(values),max=max(values))
def paired(on,off):return dict(candidate=on,reference=off,ratio=on/off,percent=100*(on/off-1))

def housekeeping(raw,expected):
    record=c.read(raw/'housekeeping.json')
    assert record['schema']=='rook2-actual-child-map-campaign-housekeeping-v1' and record['helperCpus']==c.H8
    assert len(record['applies'])==expected and record['restored'] is not None
    originals={(r['pid'],r['tid'],r['starttime']):r['affinity'] for r in record['originals']}
    leaders={(r['pid'],r['starttime']):r['affinity'] for r in record['leaders']}
    assert len(originals)==len(record['originals']) and len(leaders)==len(record['leaders'])
    observed={}
    for event in record['applies']:
        assert event['cpus']==event['selfAffinity']==c.H8
        for row in event['selectedTasks']:
            key=(row['pid'],row['tid'],row['starttime'])
            assert row['after']==c.H8 and row['before']==(c.H8 if key in observed else originals[key])
            observed[key]=originals[key]
    assert observed==originals
    for row in record['restored']:
        key=(row['pid'],row['tid'],row['starttime'])
        if key in originals:assert not row['inheritedNewThread'] and row['restored']==originals[key]
        else:
            masks=[mask for (pid,_tick),mask in leaders.items() if pid==row['pid']]
            assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]
    assert record['postRestoreSelfAffinity']==c.H8
    return dict(applyCount=expected,originalTasks=len(originals),restoredTasks=len(record['restored']),sha256=c.sha(raw/'housekeeping.json'))

def idle(raw,name):
    directory=raw/('idle-'+name);value=c.read(directory/'result.json');plan=c.read(directory/'plan.json');cfg=c.configs()[name]
    assert value['schema']==plan['schema']=='rook2-four-thread-idle-v1'
    assert value['complete'] and value['failure'] is None and value['deadlineSatisfied'] and not value['signals']
    assert not any(k in value for k in ['cleanup','cleanupFailure','ownershipCloseFailure'])
    assert value['startedMonotonicNs']==plan['startedMonotonicNs']
    assert value['deadlineMonotonicNs']==plan['deadlineMonotonicNs']==value['startedMonotonicNs']+30*10**9
    assert value['endedMonotonicNs']<value['deadlineMonotonicNs']
    command=['/usr/bin/python3',str(c.audit.ACCOUNT),'--engine',cfg['image'],'--record',str(directory/'native.json'),
        '--known-single-process','--thread-budget',str(cfg['budget']),*cfg['options']]
    assert value['argv']==plan['argv']==command and value['imageSha256']==plan['imageSha256']==cfg['imageSha256']
    assert value['threadBudget']==plan['threadBudget']==cfg['budget'] and value['actualChildMapReport'] is cfg['report']
    assert value['inputSha256']==plan['inputSha256']
    for path,digest in value['inputSha256'].items():assert c.sha(path)==digest
    assert set(map(str,c.audit.code_paths()+[c.HERE/'idle.py',Path(cfg['image']),Path('/usr/bin/python3')]))<=set(value['inputSha256'])
    old=c.audit.base.audit_placement;c.audit.base.audit_placement=lambda *_args:None
    try:native=c.audit.native_receipt(directory/'native.json',Path(cfg['image']),cfg['budget'],cfg['options'],value['inputSha256'])
    finally:c.audit.base.audit_placement=old
    ready=c.read(directory/'native.json.ready');gate=c.read(directory/'native.json.input-gate.json')
    assert gate==value['gate'] and gate['schema']=='rook2-placement-input-gate-v1' and gate['implementation']=='python-idle-four-v1'
    assert gate['gate_sha256']==c.sha(c.HERE/'idle.py') and gate['ready_path']==str(directory/'native.json.ready')
    assert gate['ready_sha256']==native['ready_sha256']==c.sha(directory/'native.json.ready')
    assert ready['schema']=='rook2-external-placement-ready-v1'
    for key in ['native_pid','supervisor_pid','expected_threads','native_pre_exec','native_post_exec']:assert native[key]==ready[key]
    assert native['placement_error'] is None
    before=ready['task_affinities_before_pinning'];observed=native['native_post_exec']
    assert set(before)==set(observed['task_affinities'])
    assert all(mask and set(mask)<=set(c.audit.native_mask_for(cfg['budget'])) for mask in before.values())
    assert ready['engine']==cfg['image'] and ready['engine_sha256']==cfg['imageSha256'] and ready['launcher_sha256']==c.sha(c.audit.ACCOUNT)
    assert gate['native_pid']==value['nativePid']==native['native_pid'] and gate['supervisor_pid']==value['supervisorPid']==native['supervisor_pid']
    assert gate['first_write_bytes']==8 and gate['first_write_sha256']==__import__('hashlib').sha256(b'cm_parm\n').hexdigest()
    release=int(gate['release_monotonic_ns']);begin=value['idleStartMonotonicNs'];end=value['idleEndMonotonicNs']
    assert native['start_monotonic_ns']<=int(ready['ready_monotonic_ns'])<=release<=begin<end<=native['reaped_monotonic_ns']<=value['endedMonotonicNs']
    assert end-begin>=250_000_000 and type(value['idleTicks']) is int and value['idleTicks']>=0
    assert type(value['tickHz']) is int and value['tickHz']>0 and value['idleCpuSeconds']==value['idleTicks']/value['tickHz']
    assert (directory/'stdin.raw').read_bytes()==b'cm_parm\nquit\n' and (directory/'stdout.raw').read_bytes()==b'cm_parm\n'
    assert (directory/'stderr').stat().st_size==0
    wait=value['normalWait'];assert wait['pid']==native['supervisor_pid'] and wait['exit']==wait['waitStatus']==0
    assert value['wholeCpuSeconds']==native['total_cpu_s'] and value['wholeWallNs']==native['wall_ns'] and value['rssKiB']==native['maxrss_linux_kib']
    assert value['taskNames']==native['native_post_exec']['task_names'] and value['taskAffinities']==native['native_post_exec']['task_affinities']
    assert value['nativeReceiptSha256']==c.sha(directory/'native.json')
    colors=dict(path=str(directory/'colors.json'),sha256=c.sha(directory/'colors.json'),report=c.read(directory/'colors.json'))
    assert value['colorsSha256']==colors['sha256'];c.audit.observer.readiness(directory,colors,3,True,idle=True)
    report=value['actualChildMapReportValue'];path=directory/'actual-child-map.json'
    if cfg['report']:
        assert path.is_file() and not path.is_symlink() and path.stat().st_size<=1024*1024
        assert report==c.read(path);c.map_report.validate(report,native,cfg['budget'],dict(N=0,R=0))
        if cfg['budget']==4:assert all(report[key]==0 for key in c.map_report.COUNTERS)
    else:assert report is None and not path.exists() and not path.is_symlink()
    return dict(config=name,**value),native

def stages(raw,state,collection_stage):
    expected=[('idle-'+name,c.idle_command(name,raw/('idle-'+name)),48) for name in c.NAMES]
    for row in c.schedule():
        name=c.life_name(row);directory=raw/'lives'/name
        expected += [(name,c.collector_command(row,directory),198),(name+'-audit',[
            '/usr/bin/python3','-B',str(c.PLACEMENT/'audit.py'),str(directory),'--output',str(raw/(name+'.audit.json'))],40)]
    if not collection_stage:expected += [('campaign-audit',['/usr/bin/python3','-B',str(c.HERE/'campaign_audit.py'),str(raw),
        '--output',str(raw/'audit.json'),'--collection-stage'],60)]
    assert len(state['stages'])==len(expected)
    previous=state['startedMonotonicNs']
    for row,(name,command,seconds) in zip(state['stages'],expected):
        assert row==c.read(raw/'stages'/(name+'.stage.json')) and row['name']==name and row['argv']==command
        assert row['exit']==row['wait']['exit']==row['wait']['waitStatus']==0 and row['wait']['pid']==row['pid']
        assert not any(key in row for key in ['failure','cleanup','cleanupFailure','ownershipCloseFailure','terminationRequested'])
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<=state['deadlineMonotonicNs']
        assert row['endedMonotonicNs']-row['startedMonotonicNs']<=seconds*10**9
        for stream in ['stdout','stderr']:assert c.sha(raw/'stages'/(name+'.'+stream))==row[stream+'Sha256']
        previous=row['endedMonotonicNs']
    return previous

def audit_run(raw,collection_stage=False):
    raw=Path(raw).resolve();state=c.read(raw/'result.json');plan=c.read(raw/'plan.json')
    assert state['schema']==plan['schema']=='rook2-actual-child-map-campaign-v1'
    assert state['collectionComplete'] and state['failure'] is None and state['inputBytesUnchanged'] and not state['signals']
    assert state['preparation']==plan['preparation'] and state['preparationSha256']==plan['preparationSha256']==c.sha(state['preparation'])
    prep=c.preparation(state['preparation'])
    assert state['inputSha256']==plan['inputSha256']==prep['inputSha256']
    assert state['schedule']==plan['schedule']==c.schedule() and state['configs']==plan['configs']==c.configs()
    assert state['startedMonotonicNs']==plan['startedMonotonicNs']
    assert state['deadlineMonotonicNs']==plan['deadlineMonotonicNs']==state['startedMonotonicNs']+1800*10**9
    assert state['startedMonotonicNs']<state['collectionEndedMonotonicNs']<state['deadlineMonotonicNs']
    if collection_stage:
        assert state['complete'] is False and state['campaignAccepted'] is False and time.monotonic_ns()<state['deadlineMonotonicNs']
    else:
        assert state['complete'] and state['campaignAccepted'] and state['deadlineSatisfied'] and state['endedMonotonicNs']<state['deadlineMonotonicNs']
    last=stages(raw,state,collection_stage)
    hk=housekeeping(raw,39)
    assert len(state['runs'])==36 and len(state['idle'])==3
    lives=[];rows=[]
    for label,saved in zip(c.schedule(),state['runs']):
        name=c.life_name(label);directory=raw/'lives'/name;audit_path=raw/(name+'.audit.json')
        assert saved==dict(label,directory=str(directory),auditPath=str(audit_path),auditSha256=c.sha(audit_path))
        single=c.audit.audit_life(directory)
        assert single==c.read(audit_path)==c.read(directory/'audit.json')
        cfg=c.configs()[label['config']];assert single['imageSha256']==cfg['imageSha256'] and single['actualThreads']==cfg['budget']
        assert single['prototypeReportRequested'] is cfg['report'] and not single['campaignAccepted']
        native_row=c.read(directory/'row.json');inner=c.read(directory/'plan.json')
        assert inner['engineArgs']==cfg['options'] and inner['step']==dict(case=label['case'],variant='candidate4' if cfg['budget']==4 else 'control3',warmup=False,repeat=1)
        values={key:native_row[key] for key in METRICS}
        rows.append(dict(label,directory=str(directory),**values,nativeWork=single['nativeWork'],
            colors=native_row['colors'],actualChildMapReport=single['actualChildMapReport']))
        lives.append(single)
    parity=c.map_report.validate_campaign_work(lives,c.CASES)
    idle_rows=[]
    for name,saved in zip(c.NAMES,state['idle']):
        directory=raw/('idle-'+name)
        assert saved==dict(config=name,directory=str(directory),resultSha256=c.sha(directory/'result.json'))
        value,_native=idle(raw,name);idle_rows.append(value)
    measured=[row for row in rows if not row['warmup']]
    summaries=[]
    for case in c.CASES:
        for name in c.NAMES:
            group=[row for row in measured if row['case']==case and row['config']==name]
            assert [row['round'] for row in group]==[1,2,3]
            map_reports=[row['actualChildMapReport']['report'] for row in group if row['actualChildMapReport'] is not None]
            map_stats=None
            if name=='candidate4':
                map_stats=dict(enabled=True,counters={key:sum(v[key] for v in map_reports) for key in c.map_report.COUNTERS if key!='max_outstanding'},
                    maxOutstanding=max(v['max_outstanding'] for v in map_reports))
            elif name=='candidate3':map_stats=dict(enabled=False)
            summaries.append(dict(case=case,config=name,metrics={key:dist([row[key] for row in group]) for key in METRICS},
                readiness=c.audit.observer.readiness_summary(group),map=map_stats))
    by={(row['case'],row['config']):row for row in summaries}
    totals={name:{key:sum(by[case,name]['metrics'][key]['median'] for case in c.CASES) for key in METRICS if key!='rssKiB'} for name in c.NAMES}
    per_round=[dict(round=round_no,config=name,searchWallNs=sum(row['searchWallNs'] for row in measured if row['round']==round_no and row['config']==name),
        wholeCpuSeconds=sum(row['wholeCpuSeconds'] for row in measured if row['round']==round_no and row['config']==name),
        wholeWallNs=sum(row['wholeWallNs'] for row in measured if row['round']==round_no and row['config']==name),
        rssKiB=dist([row['rssKiB'] for row in measured if row['round']==round_no and row['config']==name])) for round_no in [1,2,3] for name in c.NAMES]
    comparisons=[dict(candidate='candidate4',reference=reference,
        cases=[dict(case=case,**paired(by[case,'candidate4']['metrics']['searchWallNs']['median'],by[case,reference]['metrics']['searchWallNs']['median'])) for case in c.CASES],
        sumCaseMedians=paired(totals['candidate4']['searchWallNs'],totals[reference]['searchWallNs'])) for reference in ['retained3','candidate3']]
    assert last<state['deadlineMonotonicNs']
    return dict(schema='rook2-actual-child-map-campaign-audit-v1',complete=True,campaignNativeWorkParityVerified=True,
        campaignAccepted=not collection_stage,admission='collection-stage: final pipeline exit pending' if collection_stage else 'complete original terminal pipeline verified',
        searchLives=36,warmups=9,measured=27,idleLives=3,housekeeping=hk,nativeWorkParity=parity,
        perLife=rows,perCase=summaries,sumCaseMedians=totals,perRound=per_round,comparisons=comparisons,idle=idle_rows,
        preparationSha256=state['preparationSha256'],auditedInputCount=len(prep['inputSha256']),
        limits='Three fixed cases,three measured lives/cell; descriptive ranges/medians only. Source/image/code layout,extra CPU and scheduling differ. No cache-cause,qualification,adoption or gain threshold.')

def main():
    import subprocess
    def forbidden(*_args,**_kwargs):raise AssertionError('saved campaign auditor cannot launch processes')
    for key in ['Popen','run','call','check_call','check_output']:setattr(subprocess,key,forbidden)
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('raw',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--collection-stage',action='store_true',help='only final in-pipeline audit; actual terminal exit is checked by default later')
    args=parser.parse_args();assert not args.output.exists();start=time.monotonic_ns()
    result=audit_run(args.raw,args.collection_stage);result['auditStartedMonotonicNs']=start;result['auditEndedMonotonicNs']=time.monotonic_ns()
    if args.collection_stage:assert result['auditEndedMonotonicNs']<c.read(args.raw/'result.json')['deadlineMonotonicNs']
    c.write(args.output,result)

if __name__=='__main__':main()
