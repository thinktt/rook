#!/usr/bin/python3
"""Audit saved regular12 bytes, placement/native exits and literal combine; no runs."""
import hashlib,json,sys
from pathlib import Path
load=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,d):
 with Path(p).open('x') as f:json.dump(d,f,indent=2);f.write('\n')
def locate(p):return Path(p)
import re
B=Path(sys.argv[1]).resolve();plan=load(B/'plan.json');image=plan['image'];identity=plan['imageSha256']
K=Path(plan['kit']);fixture=load(K/'accepted-games-v1.json')
assert plan['schema']=='rook2-full-cache-peer-four-behavior-regular12-v1' and plan['threads']==4
assert plan['selectedNativeLifetimes']==12 and plan['selectedSearches']==632
assert plan['baseOptions']==[f"--threads={plan['threads']}",'--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
for path,digest in plan['pins'].items():assert sha(path)==digest,path
assert sha(image)==identity=='450e0bc5097c55a685b5e6dc37bee66a075877279c35a1b165798a0ce36c4d87'
start=load(B/'lane-start.json');assert start['planSha256']==sha(B/'plan.json')
assert start['aggregateLimitSeconds']==1800
prior=Path(plan['smokeRaw']);short=load(prior/'plan.json')
assert short['schema']=='rook2-full-cache-peer-four-behavior-short-v1'
assert short['image']==image and short['imageSha256']==identity and short['baseOptions']==plan['baseOptions']
assert short['launcherCommand']==plan['launcherCommand'] and short['profileSha256']==plan['profileSha256']
outcome=load(prior/'lane-outcome.json');audit=load(prior/'independent-reconciliation.json')
assert outcome['complete'] and outcome['failure'] is None and outcome['deadlineSatisfied']
assert outcome['allOwnedGroupsTerminal'] and outcome['housekeepingRestored']
assert audit['verified'] and audit['nativeImageSha256']==identity and audit['nativeLifetimes']==21
assert audit['nativeExit0']==13 and audit['nativeExpectedExit1']==8 and audit['fullyGatedSearchLifetimes']==10
assert [r['name'] for r in outcome['stages']]==[*short['nativeStageOrder'],'independent']
for row in outcome['stages']:
 assert row['returncode']==0 and row['cleanup'] is None and row==dict(name=row['name'],**load(prior/row['name']/'terminal.json'))
assert sha(prior/'lane-outcome.json')==plan['smokeOutcomeSha256']
assert sha(prior/'independent-reconciliation.json')==plan['smokeAuditSha256']
assert sha(plan['continuityReport'])==plan['continuitySha256']
continuity=load(plan['continuityReport'])
assert continuity['pass'] and continuity['command']==plan['launcherCommand']
assert continuity['fixtureSha256']==sha(K/'accepted-games-v1.json')
assert continuity['comparatorSha256']==sha(K/'run.mjs')
assert continuity['executableSha256']==sha('/usr/bin/python3')
pids=set();nativeRecords=[]
def raw(receipt):
    streams={}; total=0
    for n in ['stdin','stdout','stderr']:
        row=receipt['raw'][n]; data=locate(row['path']).read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256']
        assert len(data)==row['bytes']==row.get('observedBytes',row['bytes'])
        assert row.get('discardedObservedBytes',0)==0
        streams[n]=data.decode('ascii'); total+=len(data)
    return streams,total

def game_wire(streams,games):
    out=streams['stdout'].splitlines(keepends=True)
    assert all(line.endswith('\n') and '\r' not in line for line in out)
    out=[x[:-1] for x in out]; cursor=0; searches=posts=0; inputs=[]; traces=[]
    def take(s):
        nonlocal cursor
        assert cursor<len(out) and out[cursor]==s, (cursor,s,out[cursor:cursor+1]); cursor+=1
    for game in games:
        inputs.extend(['xboard','new','force','post','easy','level 0 5 0',*game['initialMoves'],'cm_parm default'])
        take('cm_parm default')
        for row in game['plies']:
            commands=game['personalityCommands'][row['personality']]
            inputs.extend(['force',*commands,f"king_seed {row['seed']}",f"time {row['clockCentiseconds']}",f"otim {row['clockCentiseconds']}",'go'])
            for command in commands: take(command)
            take(f"king_seed {row['seed']}")
            for expected in row['expected']['posts']:
                assert cursor<len(out)
                match=re.fullmatch(r'\s*(\d+)\s+([+-]?\d+)\s+([+-]?\d+)\s+(\d+)\s+(.+)',out[cursor]); assert match
                depth,evaluation,cs,search_id=map(int,match.groups()[:4])
                actual={'depthToken':depth,'evaluation':evaluation,'engineCentiseconds':cs,'searchId':search_id,'pv':match[5].strip().replace('0','O')}
                assert depth>=1000 and actual==expected, (cursor,actual,expected)
                cursor+=1; posts+=1
            take('move '+row['expected']['move'])
            if row['expected']['result'] is not None: take(row['expected']['result'])
            traces.append(f"KING_SEARCH_SEED seed={row['seed']}"); searches+=1
    inputs.append('quit')
    assert streams['stdin']=='\n'.join(inputs)+'\n'
    assert streams['stderr']=='\n'.join(traces)+'\n'
    assert cursor==len(out)
    return {'searches':searches,'posts':posts,'stdoutRecords':cursor,'stderrRecords':len(traces)}

def native(stage,pid,expected_args,stdin):
 d=B/stage;path=d/'native'/f'{pid}.json';n=load(path);terminal=load(d/'terminal.json')
 assert pid==n['supervisor_pid'] and n['native_pid'] not in pids;pids.add(n['native_pid'])
 assert n['supervisor_affinity']==plan['helperCpus']
 assert n['argv']==[image,*plan['baseOptions'],*expected_args]
 assert n['failure'] is None and n['exec_error'] is None
 assert n['schema']=='rook2-native-wait4-v1' and n['known_single_process']
 assert n['supervisor_signals']==[] and n['placement_error'] is None
 assert n['engine']==image and n['engine_sha256_before']==n['engine_sha256_after']==identity
 assert n['launcher_sha256']==plan['pins'][plan['placementSupervisor']]
 assert n['expected_threads']==plan['threads'] and n['native_exit_code']==n['native_wait_status']==0
 assert n['native_pre_exec']==dict(pid=n['native_pid'],pgid=terminal['pid'],affinity=plan['startupPermittedCpus'])
 observed=n['native_post_exec'];masks=observed['task_affinities']
 assert observed['path']==image and observed['pgid']==terminal['pid'] and observed['affinity']==[14]
 assert sorted(observed['tasks'])==sorted(masks) and len(masks)==plan['threads']
 assert masks[str(n['native_pid'])]==[14]
 helpers=sorted((tid for tid in masks if tid!=str(n['native_pid'])),key=int)
 assert [masks[tid] for tid in helpers]=={1:[],3:[[6],[4]],4:[[6],[4],[2]]}[plan['threads']]
 assert [observed['task_names'][tid] for tid in helpers]=={1:[],3:['rook2-eval-whit','rook2-eval-blac'],4:['rook2-eval-whit','rook2-eval-blac','rook2-eval-pawn']}[plan['threads']]
 ready_path=Path(str(path)+'.ready');gate_path=Path(str(path)+'.input-gate.json')
 ready=load(ready_path);gate=load(gate_path)
 assert n['ready_path']==str(ready_path) and n['ready_sha256']==sha(ready_path)
 assert ready['schema']=='rook2-external-placement-ready-v1'
 for key in ['native_pid','supervisor_pid','expected_threads','native_pre_exec','native_post_exec']:
  assert ready[key]==n[key]
 assert ready['engine']==image and ready['engine_sha256']==identity and ready['launcher_sha256']==n['launcher_sha256']
 before=ready['task_affinities_before_pinning']
 assert set(before)==set(masks) and all(mask and set(mask)<=set(plan['startupPermittedCpus']) for mask in before.values())
 assert gate['schema']=='rook2-placement-input-gate-v1' and gate['ready_path']==str(ready_path)
 assert gate['ready_sha256']==sha(ready_path) and gate['native_pid']==n['native_pid'] and gate['supervisor_pid']==pid
 implementation='node-focused'
 producer=Path(plan['capture'])
 assert gate['implementation']==implementation and gate['gate_sha256']==sha(producer)
 size=gate['first_write_bytes'];assert type(size) is int and 0<size<=len(stdin)
 assert hashlib.sha256(stdin[:size]).hexdigest()==gate['first_write_sha256']
 assert n['start_monotonic_ns']<=int(ready['ready_monotonic_ns'])<=int(gate['release_monotonic_ns'])<n['reaped_monotonic_ns']
 assert 0<n['wall_ns']==n['reaped_monotonic_ns']-n['start_monotonic_ns']<=plan['lifeSeconds']*10**9
 assert n['total_cpu_s']==n['user_cpu_s']+n['system_cpu_s']>0 and n['maxrss_linux_kib']>0
 coverage=dict(kind='search-pre-input-verified',taskAffinities=masks,readySha256=sha(ready_path),inputGateSha256=sha(gate_path))
 assert not Path(f'/proc/{pid}').exists() and not Path(f"/proc/{n['native_pid']}").exists()
 nativeRecords.append(dict(stage=stage,supervisorPid=pid,nativePid=n['native_pid'],exit=n['native_exit_code'],
                           receiptSha256=sha(path),coverage=coverage))
 return n

d=B/'games';terminal=load(d/'terminal.json')
assert terminal['returncode']==0 and terminal['cleanup'] is None and not (d/'comparator.stderr').read_bytes()
assert load(d/'wire/launch-count.json')=={'expected':12,'observed':12}
assert len(list((d/'native').glob('[0-9]*.json')))==24
assert sorted(p.name for p in (d/'wire').iterdir() if p.is_dir())==[f'{i:02d}' for i in range(12)]
report=load(d/'report.json')
assert report['pass'] and report['version']==2 and report['mode']=='independent-games'
assert report['fixtureSha256']==sha(K/'accepted-games-v1.json') and report['runnerSha256']==sha(K/'run.mjs')
assert report['command']==plan['launcherCommand'] and report['executableSha256']==sha('/usr/bin/python3')
assert report['completeIndependentGames'] and not report['completeGameplayQualification'] and not report['completeFocusedReplay']
assert report['selectedGameIds']==[g['id'] for g in fixture['games']]
inventory={'games':12,'searches':632,'families':{'main':4,'openings':4,'switching':4}}
assert report['inventory']==report['fixtureInventory']==inventory
assert len(report['games'])==len(report['processes'])==12
all_games=[];totals=dict(searches=0,posts=0,rawBytes=0)
for index,(game,row,process) in enumerate(zip(fixture['games'],report['games'],report['processes'],strict=True)):
 receipt=load(d/'wire'/f'{index:02d}'/'receipt.json');streams,total=raw(receipt)
 n=native('games',receipt['pid'],['--diagnostic-seed-command'],streams['stdin'].encode())
 assert receipt['error'] is None and receipt['signal'] is None and receipt['status']==n['native_exit_code']==0
 assert receipt['imageBefore']==receipt['imageAfter']==identity
 assert receipt['configSha256']==sha(d/'tap-config.json')
 assert receipt['argv']==plan['launcherCommand']+['--diagnostic-seed-command']==load(d/'tap-config.json')['expectedCalls'][index]
 counts=game_wire(streams,[game]);assert counts['searches']==len(game['plies'])
 assert row=={'id':game['id'],'family':game['family'],'searches':len(game['plies']),'pass':True}
 assert process['gameIds']==[game['id']] and process['family']==game['family']
 assert process['code']==0 and process['signal'] is None and not process['forced']
 for key in ['stdoutRecords','stderrRecords']:assert process[key]==counts[key]
 assert process['outputBytes']==len(streams['stdout'].encode())+len(streams['stderr'].encode())
 for key in ['searches','posts']:totals[key]+=counts[key]
 totals['rawBytes']+=total;all_games.append({'id':game['id'],**counts})
assert totals['searches']==632 and totals['posts']==5801 and len(pids)==12
watch=load(B/'life-watch.json')
assert watch['limitSeconds']==300 and watch['pollSeconds']==.05
assert [r['index'] for r in watch['lives']]==list(range(12))
summary=load(d/'comparator.stdout')
assert summary['pass'] and summary['games']==12 and summary['searches']==632
assert summary['processes']==report['processes'] and summary['reportPath']==str(d/'report.json')
assert summary.get('error') is None
combined=load(B/'combine/report.json')
assert combined['pass'] and combined['completeIndependentGames'] and combined['completeFocusedReplay']
assert combined['completeGameplayQualification'] is False and combined['reportCount']==1
assert combined['inventory']==inventory and combined['command']==plan['launcherCommand']
for key in ['fixtureSha256','executableSha256','runnerSha256']:assert combined[key]==report[key]
assert combined['reports']==[dict(path=str(d/'report.json'),sha256=sha(d/'report.json'))]
assert combined['continuity']==dict(segments=4,searches=8,processes=1,hostTimeoutMs=60000,
 runnerSha256=continuity['runnerSha256'],report=dict(path=plan['continuityReport'],sha256=plan['continuitySha256']))
assert load(B/'combine/comparator.stdout')==combined and not (B/'combine/comparator.stderr').read_bytes()
for name in ['games','combine']:
 t=load(B/name/'terminal.json')
 assert t['argv']==plan['stages'][name] and t['returncode']==0 and t['cleanup'] is None
 assert t['startedMonotonicNs']<t['endedMonotonicNs']<=t['deadlineMonotonicNs']<=start['deadlineMonotonicNs']
 assert t['deadlineMonotonicNs']==min(start['deadlineMonotonicNs'],t['startedMonotonicNs']+plan['stageSeconds'][name]*10**9)
house=load(B/'housekeeping.json')
assert house['failure'] is None and house['restored'] is not None and len(house['applies'])==1
assert house['postRestoreSelfAffinity']==plan['helperCpus']
originals={(r['pid'],r['tid'],r['starttime']):r['affinity'] for r in house['originals']}
leaders={(r['pid'],r['starttime']):r['affinity'] for r in house['leaders']}
seen=set()
for event in house['applies']:
 assert event['cpus']==event['selfAffinity']==plan['helperCpus']
 for row in event['selectedTasks']:
  key=row['pid'],row['tid'],row['starttime']
  assert row['after']==plan['helperCpus']
  assert row['before']==(plan['helperCpus'] if key in seen else originals[key])
  seen.add(key)
assert seen==set(originals)
for row in house['restored']:
 key=row['pid'],row['tid'],row['starttime']
 if key in originals:assert not row['inheritedNewThread'] and row['restored']==originals[key]
 else:
  masks=[mask for (pid,_),mask in leaders.items() if pid==row['pid']]
  assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]
build=load(plan['buildReceipt'])
assert build['source_sha256_before']==build['source_sha256_after']
for name,digest in build['source_sha256_before'].items():assert sha(Path(plan['repo'])/name)==digest,name

for path,digest in plan['pins'].items():assert sha(path)==digest,path
assert totals['rawBytes']<plan['retainedStreamBytes']
result=dict(schema='rook2-full-cache-peer-four-behavior-regular12-audit-v1',verified=True,nativeImageSha256=identity,
 requestedThreads=plan['threads'],baseOptions=plan['baseOptions'],nativeLifetimes=12,nativeExit0=12,
 fullyGatedSearchLifetimes=12,searches=632,posts=5801,rawBytes=totals['rawBytes'],games=all_games,
 completeIndependentGames=True,completeFocusedReplay=True,completeGameplayQualification=False,
 continuity=dict(path=plan['continuityReport'],sha256=plan['continuitySha256'],searches=8,reused=True),
 combine=dict(path=str(B/'combine/report.json'),sha256=sha(B/'combine/report.json'),originalComparatorUnchanged=True),
 smokeOutcomeSha256=sha(prior/'lane-outcome.json'),smokeAuditSha256=sha(prior/'independent-reconciliation.json'),nativeReceipts=nativeRecords,
 allNativeSupervisorPidsAbsent=True,completeRawInputCleanupAndOutputConsumed=True,
 sourceAndArtifactsUnchanged=True,housekeepingSha256=sha(B/'housekeeping.json'),
 engineRunsByIndependentChecker=0,performanceMeasurement=False,noNativeRetry=True,scope=plan['scope'])
put(B/'independent-reconciliation.json',result)
print(json.dumps({k:v for k,v in result.items() if k not in ['nativeReceipts','games']}))
