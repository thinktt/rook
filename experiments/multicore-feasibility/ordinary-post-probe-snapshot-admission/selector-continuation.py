"""Narrow exact-selector suffix and saved union; original frozen evidence immutable."""
import sys,os,time,json,re,shlex,shutil,argparse
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path('/home/legolas/rook2-multicore/experiments/multicore-feasibility/ordinary-post-probe-snapshot-admission')
sys.path.insert(0,str(HERE))
import common as c
import lowering
D=Path(__file__).resolve().parent;OLD=c.RAW/'ordinary-post-probe-snapshot-admission-20261104-01'
PREP=c.RAW/'ordinary-post-probe-snapshot-admission-preparation-20261104-01.json'
START=234487607167119;DEADLINE=235387607167119
WRONG='branch_transactions::tests::semantic_replay_and_late_rollback_controls'
RIGHT='branch_transactions::focused_tests::semantic_replay_and_late_rollback_controls'
def inputs():
 p=c.preparation(PREP);m=c.read(D/'repair.json')
 assert c.bind(Path(__file__))==m['adapter']
 for path,digest in m['originalBindings'].items():assert c.sha(path)==digest
 r=c.read(OLD/'result.json');assert r['startedMonotonicNs']==START and r['deadlineMonotonicNs']==DEADLINE and not r['complete'] and r['failure']=='AssertionError()'
 assert not Path('/proc/'+str(r['ownerIdentity']['pid'])).exists()
 assert len(r['stages'])==8 and all(x['complete'] and x['exit']==x['wait']['exit']==x['wait']['waitStatus']==0 for x in r['stages'])
 for row,g in zip(r['stages'][:7],p['groups'][:7]):assert row['testResults']==c.tests(OLD,g)
 text=(OLD/'branch-1.stderr').read_text();commands=[shlex.split(x) for x in re.findall(r'Running `([^`]+)`',text)]
 rust=[x for x in commands if '--crate-name' in x and '--test' in x];assert len(rust)==1
 cmd=rust[0];assert 'feature="branch-transactions"' in cmd and 'panic=unwind' in cmd and str(c.SOURCE_ROOT/'Cargo.toml') in r['stages'][7]['argv']
 elf=Path(commands[-1][0]);assert c.bind(elf)==m['branchExecutable'] and commands[-1][1]==WRONG
 assert 'running 0 tests' in (OLD/'branch-1.stdout').read_text()
 assert '#[cfg(test)]\nmod focused_tests {' in (c.SOURCE_ROOT/'src/branch_transactions.rs').read_text()
 return p,r,elf

def stage(state,name,argv,seconds,env,final=False):
 inputs();began=time.monotonic_ns();stop=min(DEADLINE if final else DEADLINE-90*10**9,began+seconds*10**9)
 row=dict(name=name,argv=argv,startedMonotonicNs=began,deadlineMonotonicNs=stop,complete=False,failure=None,rustMinStack=env.get('RUST_MIN_STACK'));state['stages'].append(row);c.write(D/'result.json',state)
 owner=c.SingleLifeOwner()
 try:
  assert began<stop-8*10**9
  with (D/(name+'.stdout')).open('xb') as out,(D/(name+'.stderr')).open('xb') as err:
   child=owner.launch(argv,out,err,env);row.update(pid=child.pid,identity=owner.identities[child.pid]);c.write(D/'result.json',state)
   while not owner.exited(child.pid):
    assert time.monotonic_ns()<stop-8*10**9,'original clipped stage deadline'
    assert out.tell()<=32*1024**2 and err.tell()<=32*1024**2
    time.sleep(.05)
   row['wait']=owner.finish_normal();row['exit']=row['wait']['exit'];assert row['exit']==row['wait']['waitStatus']==0
  row['complete']=True
 except BaseException as e:
  row['failure']=repr(e);row['cleanup']=owner.stop(stop);raise
 finally:
  owner.close();row.update(endedMonotonicNs=time.monotonic_ns(),remainingDirectChildren=c.ownership.direct_children())
  for suffix in ['stdout','stderr']:row[suffix+'Sha256']=c.sha(D/(name+'.'+suffix))
  c.write(D/'result.json',state)
 assert row['complete'] and not row['remainingDirectChildren'] and row['endedMonotonicNs']<stop
 return row

def check(during=False):
 p,old,elf=inputs();r=c.read(D/'result.json');assert r['failure'] is None and r['collectionComplete'] and r['originalDeadlineMonotonicNs']==DEADLINE
 rows=r['stages'][:-1] if during else r['stages'];assert [x['name'] for x in r['stages']]==['branch-corrected','generic-build','lowering','saved-audit']
 for row in rows:
  assert row['complete'] and row['exit']==row['wait']['exit']==row['wait']['waitStatus']==0 and row['failure'] is None
  assert row['identity']['pid']==row['wait']['pid']==row['pid'] and row['identity']['startTicks']==row['wait']['startTicks']
  assert row['wait']['parent']==r['ownerIdentity']['pid'] and row['wait']['state']=='Z'
  assert not row['remainingDirectChildren'] and not Path('/proc/'+str(row['pid'])).exists()
  assert row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=DEADLINE
  for suffix in ['stdout','stderr']:assert c.sha(D/(row['name']+'.'+suffix))==row[suffix+'Sha256']
 branch=rows[0];assert branch['argv']==[str(elf),RIGHT,'--exact','--show-output','--test-threads=1'] and branch['rustMinStack']=='16777216'
 text=(D/'branch-corrected.stdout').read_text();assert re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)==[RIGHT]
 assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[('1','0','0')]
 receipt,options=c.admit_build(D/'candidate-build');assert c.bind(D/'rook2-generic')==r['image']==dict(path=str(D/'rook2-generic'),sha256=receipt['binary_output']['sha256'])
 low=lowering.audit(D);house=c.UTIL.housekeeping(D,3)
 if not during:
  assert r['complete'] and r['remainingDirectChildren']==[] and r['restoredAffinity']==c.H and r['endedMonotonicNs']<DEADLINE
  assert not Path('/proc/'+str(r['ownerIdentity']['pid'])).exists() and c.read(D/'audit.json')['complete']
 return dict(schema='rook2-ordinary-post-probe-snapshot-selector-union-audit-v1',complete=True,terminal=not during,originalPipelineComplete=False,originalControllerActualExit=1,originalResult=c.bind(OLD/'result.json'),repair=c.bind(D/'repair.json'),reusedDefaultExecutions=7,correctedBranchExecutions=1,totalExecutions=8,ignored=0,image=r['image'],buildReceipt=c.bind(D/'candidate-build/receipt.json'),actualEffectiveOptions=options,lowering=c.bind(D/'lowering/result.json'),sourceReady=c.bind(c.READY),originalStartedMonotonicNs=START,originalDeadlineMonotonicNs=DEADLINE,continuationStartedMonotonicNs=r['startedMonotonicNs'],housekeeping=house,compilerReviewRequired=True,parentAccepted=False,newEngineLives=0,newPgo=0,auditEndedMonotonicNs=time.monotonic_ns())

def run():
 p,old,elf=inputs();assert sorted(os.sched_getaffinity(0))==c.H
 r=dict(schema='rook2-ordinary-post-probe-snapshot-selector-suffix-v1',startedMonotonicNs=time.monotonic_ns(),originalStartedMonotonicNs=START,originalDeadlineMonotonicNs=DEADLINE,ownerIdentity=c.ownership.identity(os.getpid()),stages=[],complete=False,collectionComplete=False,failure=None)
 place=c.housekeeping.Placement();h=dict(helperCpus=c.H,applies=[],originals=[],leaders=[],restored=None,failure=None)
 def house():
  h['originals']=[dict(pid=a,tid=b,starttime=s,affinity=m) for (a,b,s),m in place.original.items()];h['leaders']=[dict(pid=a,starttime=s,affinity=m) for (a,s),m in place.leaders.items()];c.write(D/'housekeeping.json',h)
 def apply():h['applies'].append(place.apply(set(c.H)));house()
 try:
  apply();stage(r,'branch-corrected',[str(elf),RIGHT,'--exact','--show-output','--test-threads=1'],60,c.environment(True))
  assert re.findall(r'^test (\S+) \.\.\. ok$',(D/'branch-corrected.stdout').read_text(),re.M)==[RIGHT]
  apply();stage(r,'generic-build',['/usr/bin/python3','-B',str(HERE/'build_adapter.py'),'--crate',str(c.SOURCE_ROOT),'--mode','generic','--jobs','4','--bin','rook2','--output',str(D/'candidate-build')],300,c.environment())
  receipt,options=c.admit_build(D/'candidate-build');shutil.copy2(receipt['binary_output']['path'],D/'rook2-generic');r['image']=c.bind(D/'rook2-generic')
  apply();stage(r,'lowering',['/usr/bin/python3','-B',str(HERE/'lowering.py'),'--raw',str(D)],60,c.environment());r['collectionComplete']=True
 except BaseException as e:r['failure']=repr(e)
 finally:
  h['restored']=place.restore();h['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0));house();r['collectionEndedMonotonicNs']=time.monotonic_ns();c.write(D/'result.json',r)
 try:
  assert r['collectionComplete'] and r['failure'] is None
  stage(r,'saved-audit',['/usr/bin/python3','-B',str(Path(__file__).resolve()),'audit','--during'],90,c.environment(),True);r['complete']=True
 except BaseException as e:r['failure']=r['failure'] or repr(e)
 finally:
  r.update(endedMonotonicNs=time.monotonic_ns(),remainingDirectChildren=c.ownership.direct_children(),restoredAffinity=sorted(os.sched_getaffinity(0)));r['complete'] &= r['endedMonotonicNs']<DEADLINE and not r['remainingDirectChildren'] and r['restoredAffinity']==c.H;c.write(D/'result.json',r)
 print(json.dumps(dict(complete=r['complete'],failure=r['failure'],image=r.get('image'))),flush=True)
 if not r['complete']:raise SystemExit(1)

def terminal():
 inputs();r=dict(startedMonotonicNs=time.monotonic_ns(),supervisorIdentity=c.ownership.identity(os.getpid()),originalDeadlineMonotonicNs=DEADLINE)
 stop=min(DEADLINE,r['startedMonotonicNs']+90*10**9);r['deadlineMonotonicNs']=stop;owner=c.SingleLifeOwner()
 try:
  with (D/'terminal-audit.stdout').open('xb') as out,(D/'terminal-audit.stderr').open('xb') as err:
   argv=['/usr/bin/python3','-B',str(Path(__file__).resolve()),'audit'];child=owner.launch(argv,out,err,c.environment());r.update(argv=argv,identity=owner.identities[child.pid]);c.write(D/'terminal-wait-live.json',r)
   while not owner.exited(child.pid):
    assert time.monotonic_ns()<stop-8*10**9;time.sleep(.05)
   r['wait']=owner.finish_normal();assert r['wait']['exit']==r['wait']['waitStatus']==0
  r['complete']=True;r['terminalAudit']=c.bind(D/'terminal-audit.json')
 except BaseException as e:r.update(complete=False,failure=repr(e),cleanup=owner.stop(stop));raise
 finally:
  owner.close();r.update(endedMonotonicNs=time.monotonic_ns(),remainingDirectChildren=c.ownership.direct_children(),restoredAffinity=sorted(os.sched_getaffinity(0)));c.write(D/'terminal-wait.json',r)
if __name__=='__main__':
 action=sys.argv[1]
 if action=='run':run()
 elif action=='audit':
  import subprocess
  def forbidden(*a,**k):raise AssertionError('saved-only audit cannot launch')
  for n in ['Popen','run','call','check_call','check_output']:setattr(subprocess,n,forbidden)
  during='--during' in sys.argv;v=check(during);assert v['auditEndedMonotonicNs']<DEADLINE;c.write(D/('audit.json' if during else 'terminal-audit.json'),v)
 elif action=='terminal':terminal()
 else:raise AssertionError(action)
