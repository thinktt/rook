#!/usr/bin/python3
"""Fixed four controls, one generic build and ONE counts-only original35 life."""
import argparse,ast,os,re,shutil,signal,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
from common import (HERE,ROOT,CRATE,OPTIONS,REPORT,STEP,HELPERS,BUILD_ADAPTER,TESTS,
 preparation,paths,baseline,sha,read,write,housekeeping,admit_build,run_lifetime,
 audit,audit_placement,report_audit)
reuse=HERE.parent/'owner-phases/pipeline.py';tree=ast.parse(reuse.read_text())
helpers=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['identity','cleanup_stage']]
assert len(helpers)==2
exec(compile(ast.Module(body=helpers,type_ignores=[]),str(reuse),'exec'),globals())
saved_house=HERE.parent/'owner-early-order/reconcile.py'
nodes=[n for n in ast.parse(saved_house.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='housekeeping_audit']
assert len(nodes)==1
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(saved_house),'exec'),globals())
def observe(root,prepared_path):
 p=preparation(prepared_path);state=read(root/'pipeline.json');image=root/'rook2-candidate'
 receipt,_=admit_build(root/'candidate-build',image,CRATE,p['candidateSource'])
 inputs=paths()+[prepared_path,image,root/'candidate-build/receipt.json',root/'candidate-build/build.stderr']
 inputs += [Path(path) for path in p['protectedArtifacts']]
 inputs += [root/'candidate-build/source-before'/name for name in (receipt['source_sha256_before']|receipt['tool_sha256_before'])]
 inputs += [Path(receipt['binary_output']['path'])]
 pins={str(path):sha(path) for path in sorted(set(inputs))}
 write(root/'observation-plan.json',dict(step=STEP,options=OPTIONS,image=str(image),imageSha256=sha(image),inputSha256=pins,
  pipelineStartMonotonicNs=state['pipelineStartMonotonicNs'],pipelineDeadlineMonotonicNs=state['pipelineDeadlineMonotonicNs']))
 assert time.monotonic_ns()<state['pipelineDeadlineMonotonicNs']
 row=run_lifetime(root/'counts',STEP,image,dict(budget=3,options=OPTIONS,report=False),state['pipelineDeadlineMonotonicNs']/1e9,pins)
 assert row['orderedPosts']==13 and row['replayRunnerExit']==0 and row['colors'] is None
 count_path=root/'counts'/REPORT;assert count_path.is_file() and not count_path.is_symlink() and count_path.stat().st_size<=16384
 row['counterReport']=dict(path=str(count_path),sha256=sha(count_path),summary=report_audit(read(count_path),row['nativePid']))
 for path,digest in pins.items():assert sha(path)==digest,path
 write(root/'counts/result.json',row)

def audit_saved(root):
 state=read(root/'pipeline.json');p=preparation(Path(state['preparation']))
 assert state['complete'] and state['failure'] is None
 assert state['pipelineDeadlineMonotonicNs']==state['pipelineStartMonotonicNs']+600*10**9
 assert state['endedMonotonicNs']<state['pipelineDeadlineMonotonicNs']
 assert [x['stage'] for x in state['stages']]==['unit-tests','candidate-build','observe']
 expected=[('unit-tests',['/usr/bin/cargo','test','--offline','--locked','--lib','--target','x86_64-unknown-linux-gnu','--jobs','4','--target-dir',str(root/'test-target'),'--manifest-path',str(CRATE/'Cargo.toml'),'q_early_safety_count','--','--test-threads=1'],120),
  ('candidate-build',['/usr/bin/python3',str(BUILD_ADAPTER),'--crate',str(CRATE),'--mode','generic','--bin','rook2','--jobs','4','--output',str(root/'candidate-build')],180),
  ('observe',['/usr/bin/python3',str(HERE/'pipeline.py'),'--preparation',state['preparation'],'--output',str(root),'--observe-only'],210)]
 previous=state['pipelineStartMonotonicNs']
 for x,(name,argv,cap) in zip(state['stages'],expected,strict=True):
  assert x['stage']==name and x['argv']==argv and x['cwd']==str(ROOT)
  assert x['deadlineMonotonicNs']==min(state['pipelineDeadlineMonotonicNs'],x['startedMonotonicNs']+cap*10**9)
  assert previous<=x['startedMonotonicNs'] and not Path('/proc/'+str(x['pid'])).exists();previous=x['endedMonotonicNs']
  assert x['exit']==0 and x['startedMonotonicNs']<x['endedMonotonicNs']<x['deadlineMonotonicNs']<=state['pipelineDeadlineMonotonicNs']
  for stream in ['stdout','stderr']:assert sha(root/(x['stage']+'.'+stream))==x[stream+'Sha256']
 text=(root/'unit-tests.stdout').read_text()
 assert sorted(re.findall(r'^test (\S+) \.\.\. ok$',text,re.M))==TESTS
 plan=read(root/'observation-plan.json');row=read(root/'counts/result.json');image=root/'rook2-candidate'
 assert plan['step']==STEP and plan['options']==OPTIONS and sha(image)==plan['imageSha256']
 for path,digest in plan['inputSha256'].items():assert sha(path)==digest,path
 native,n=audit.lifetime(root/'counts',row,STEP,image,3,OPTIONS,plan['inputSha256'])
 assert row['placement']==audit_placement(root/'counts',native,plan['inputSha256']) and n==13
 assert native['native_exit_code']==0 and native['failure'] is None and native['colors_report_path'] is None
 assert row['replayRunnerExit']==0 and not Path('/proc/'+str(row['replayRunnerPid'])).exists()
 assert read(root/'counts/observer-env.json')=={'ROOK2_Q_EARLY_SAFETY_COUNT':'on','ROOK2_Q_EARLY_SAFETY_REPORT':str(root/'counts'/REPORT)}
 report=row['counterReport'];assert sha(report['path'])==report['sha256']
 assert report['summary']==report_audit(read(report['path']),native['native_pid'])
 housekeeping_audit(root/'housekeeping.json',3)
 return dict(schema='rook2-q-early-safety-count-audit-v1',complete=True,focusedPassed=4,replayLives=1,orderedPosts=13,
  imageSha256=sha(image),nativePid=native['native_pid'],nativeExit0=True,placement=row['placement'],counterReport=report,
  protectedArtifactsUnchanged=baseline()==p['protectedArtifacts'],performanceClaim=False,
  rawSha256={str(path):sha(path) for path in [root/'pipeline.json',root/'observation-plan.json',root/'counts/result.json',root/'housekeeping.json']},
  scope='One generic counts-only original35 observation; no changed policy, new clocks/actor, timing comparison or retry.')

def main():
 def interrupted(n,_):raise InterruptedError('external signal '+str(n))
 for n in [signal.SIGINT,signal.SIGTERM]:signal.signal(n,interrupted)
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--preparation',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--observe-only',action='store_true');a=parser.parse_args()
 root=a.output.resolve();prepared_path=a.preparation.resolve()
 assert root.parent==Path('/home/legolas/rook2-experiments') and root.name.startswith('q-early-safety-count-')
 if a.observe_only:observe(root,prepared_path);return
 p=preparation(prepared_path);assert set(os.sched_getaffinity(0))==HELPERS
 root.mkdir();start=time.monotonic_ns();state=dict(schema='rook2-q-early-safety-count-pipeline-v1',complete=False,failure=None,active=None,stages=[],
  preparation=str(prepared_path),preparationSha256=sha(prepared_path),sourcePreparation=p,protectedArtifacts=baseline(),
  pipelineStartMonotonicNs=start,pipelineDeadlineMonotonicNs=start+600*10**9)
 placement=housekeeping.Placement();house=dict(applies=[],originals=[],leaders=[],restored=None,failure=None,helperCpus=sorted(HELPERS))
 env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','CARGO_PROFILE_','OWNER_SAMPLER_')) and k not in
  ['LD_PRELOAD','LD_AUDIT','LLVM_PROFILE_FILE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','RUST_MIN_STACK']}
 env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0')
 def check():
  assert preparation(prepared_path)==p and sha(prepared_path)==state['preparationSha256']
  assert baseline()==state['protectedArtifacts'] and time.monotonic_ns()<state['pipelineDeadlineMonotonicNs']
 parent_main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
 stage_node=next(n for n in parent_main.body if isinstance(n,ast.FunctionDef) and n.name=='stage')
 ns=dict(globals(),root=root,prepared=p,state=state,placement=placement,house=house,env=env,check=check)
 exec(compile(ast.Module(body=[stage_node],type_ignores=[]),str(reuse),'exec'),ns);stage=ns['stage']
 try:
  stage('unit-tests',['/usr/bin/cargo','test','--offline','--locked','--lib','--target','x86_64-unknown-linux-gnu','--jobs','4',
   '--target-dir',root/'test-target','--manifest-path',CRATE/'Cargo.toml','q_early_safety_count','--','--test-threads=1'],120)
  stage('candidate-build',['/usr/bin/python3',BUILD_ADAPTER,'--crate',CRATE,'--mode','generic','--bin','rook2','--jobs','4','--output',root/'candidate-build'],180)
  receipt=read(root/'candidate-build/receipt.json');shutil.copy2(receipt['binary_output']['path'],root/'rook2-candidate')
  admit_build(root/'candidate-build',root/'rook2-candidate',CRATE,p['candidateSource'])
  stage('observe',['/usr/bin/python3',HERE/'pipeline.py','--preparation',prepared_path,'--output',root,'--observe-only'],210)
  state.update(complete=True,active=None)
 except BaseException as e:state['failure']=repr(e);raise
 finally:
  try:house['restored']=placement.restore();house['postRestoreSelfAffinity']=sorted(os.sched_getaffinity(0))
  except BaseException as e:house['failure']=repr(e);state.update(complete=False,failure=repr(e));raise
  finally:
   house['originals']=[dict(pid=p,tid=t,starttime=s,affinity=m) for (p,t,s),m in sorted(placement.original.items())]
   house['leaders']=[dict(pid=p,starttime=s,affinity=m) for (p,s),m in sorted(placement.leaders.items())]
   write(root/'housekeeping.json',house);state['endedMonotonicNs']=time.monotonic_ns()
   if state['endedMonotonicNs']>=state['pipelineDeadlineMonotonicNs']:state.update(complete=False,failure='original600s deadline')
   write(root/'pipeline.json',state)
 try:
  result=audit_saved(root);assert time.monotonic_ns()<state['pipelineDeadlineMonotonicNs'];write(root/'reconciled.json',result)
 except BaseException as e:
  state.update(complete=False,failure='saved-audit: '+repr(e));write(root/'pipeline.json',state)
  write(root/'audit-failure.json',dict(complete=False,failure=repr(e)));raise
 print('one original35 counts-only Search life complete; no timing claim',flush=True)
if __name__=='__main__':main()
