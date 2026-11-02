"""One fixed counts-only Search life; imports never launch a process."""
import ast,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CRATE=Path('/home/legolas/rook2-experiments/workspaces/q-early-safety-count-20261101-01')
CONTROL=Path('/home/legolas/rook2-experiments/workspaces/single-owner-20261028-01')
OPTIONS=['--threads=3','--owner-local-inventory','--q-owner-local-inventory']
REPORT='q-early-safety-count.json'
STEP=dict(case='profile-35',variant='counts',warmup=False,repeat=1)
TESTS=sorted(['q_early_safety_count::tests::q_early_safety_count_all_cohorts_and_disabled_route',
 'q_early_safety_count::tests::q_early_safety_count_overflow_and_lifecycle_fail_closed',
 'quiescence::q_early_safety_count_tests::q_early_safety_count_actual_unsafe_reply2_preserves_all_effects',
 'quiescence::q_early_safety_count_tests::q_early_safety_count_diagnostic_and_public_routes_stay_excluded'])
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
saved=module('q_safety_saved_owner_phases',HERE.parent/'owner-phases/common.py')
epoch=saved.epoch
sha,read,write,snapshot=saved.sha,saved.read,saved.write,saved.snapshot
HELPERS,BUILD_ADAPTER=saved.HELPERS,saved.BUILD_ADAPTER
housekeeping,audit,audit_placement=saved.housekeeping,saved.audit,saved.audit_placement
admit_build,baseline=saved.admit_build,saved.baseline
previous=sys.modules.get('common')
try:
 sys.modules['common']=epoch;collector=module('q_safety_saved_collector',HERE.parent/'epoch-colors/collect.py')
finally:
 if previous is None:sys.modules.pop('common',None)
 else:sys.modules['common']=previous
original_environment=collector.environment
def environment(directory,report):
 assert report is False and directory.name=='counts'
 env=original_environment(directory,False)
 for key in list(env):
  if key.startswith(('ROOK2_','OWNER_SAMPLER_')) or key in ['LD_PRELOAD','LD_AUDIT','RUST_MIN_STACK']:env.pop(key)
 variables={'ROOK2_Q_EARLY_SAFETY_COUNT':'on','ROOK2_Q_EARLY_SAFETY_REPORT':str(directory/REPORT)}
 env.update(variables);write(directory/'observer-env.json',variables);return env
collector.environment=environment
collector.LIMITS=dict(collector.LIMITS,perLifeSeconds=180,totalSeconds=600)
source=(HERE.parent/'epoch-colors/collect.py').read_text()
node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='run_lifetime')
body=ast.get_source_segment(source,node)
needle="row = dict(**step, directory=str(directory), nativePid=receipt['native_pid'],"
assert body.count(needle)==1
exec(compile(body.replace(needle,needle+" replayRunnerPid=child.pid,replayRunnerExit=child.returncode,"),str(HERE.parent/'epoch-colors/collect.py'),'exec'),collector.__dict__)
run_lifetime=collector.run_lifetime
def paths():
 return sorted(set([HERE/n for n in ['common.py','pipeline.py','freeze_source.py','plan.md','source.patch']]+saved.code_paths()+[HERE.parent/'owner-phases/pipeline.py',HERE.parent/'owner-early-order/reconcile.py']))
def source():
 before,after=snapshot(CONTROL),snapshot(CRATE)
 assert len(before)==69 and len(after)==71
 assert before==read(HERE.parent/'single-owner-own-pgo/preparation.json')['candidateSource']
 assert sorted(n for n in before if before[n]!=after[n])==['src/bin/rook2.rs','src/lib.rs','src/quiescence.rs','src/timed.rs']
 assert sorted(set(after)-set(before))==['src/q_early_safety_count.rs','src/quiescence/q_early_safety_count_tests.rs']
 return before,after
def preparation(path):
 p=read(path);before,after=source()
 assert p['schema']=='rook2-q-early-safety-count-preparation-v1'
 assert p['sourcePatch']==dict(path=str(HERE/'source.patch'),sha256=sha(HERE/'source.patch'))
 assert p['controlSource']==before and p['candidateSource']==after
 assert p['focused']==dict(selector='q_early_safety_count',expectedTests=TESTS,expectedPassed=4)
 assert p['protectedArtifacts']==baseline()
 assert all(str(path) in p['inputSha256'] for path in paths())
 for name,digest in p['inputSha256'].items():assert sha(name)==digest,name
 return p
def report_audit(r,pid):
 assert r['schema']=='rook2-q-early-safety-count-v1' and r['enabled'] is True
 assert r['initialized'] and r['closed'] and r['valid'] and r['errors']==0 and r['owner_tid']==pid
 cells=r['cells'];assert len(cells)==4 and all(len(row)==2 for row in cells)
 assert all(type(x) is int and x>=0 for row in cells for x in row)
 assert r['eligible']==sum(sum(row) for row in cells)
 assert r['extra_observational_safety_queries']==sum(cells[3])
 o=r['outcome'];assert (o['N'],o['R'],o['completedIterationsMask'])==(3746843,10506351,510)
 assert (o['selectedDepth'],o['selectedSearchId'],o['publications'])==(8,2974350,13)
 return dict(eligible=r['eligible'],cells=cells,repeated=sum(cells[0]),reply0=sum(cells[1]),reply1=sum(cells[2]),reply2=sum(cells[3]),
  unsafe=sum(row[1] for row in cells),unsafeProbed=sum(row[1] for row in cells[1:]),
  extraSafetyQueriesInEarlyPolicy=sum(cells[3]),outcome=o,
  limitation='Occurrence only; no child/probe/safety cost, c242 timing, net saving or policy admission follows.')
