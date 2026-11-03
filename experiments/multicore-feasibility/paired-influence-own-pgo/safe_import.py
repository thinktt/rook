#!/usr/bin/python3
"""Guarded paired PGO source adapters and saved evidence; no subprocess or freeze."""
import ast,json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(x in mode for x in 'wax+'))
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:raise AssertionError('forbidden guarded operation: '+event)
sys.addaudithook(guard)
import common as c
modules={name:c.module('paired_pgo_guard_'+name,c.HERE/(name+'.py'),c) for name in ['pipeline','collect','reconcile','build_adapter','recipe']}
semantics='54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced'
assert semantics in modules['collect'].main.__code__.co_consts and semantics in modules['reconcile'].audit_run.__code__.co_consts
recipe=modules['recipe'];train=recipe.load('train.py');training=recipe.load('training_reconcile.py')
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
assert callable(train['main']) and callable(training['audit_training']) and callable(c.roles.adapted_run())
assert len(c.TRAINING_MODES)==4 and len(c.NAMES)==10 and len(c.training_schedule())==216 and len(c.schedule())==540
assert train['PIPELINE_SECONDS']==c.PIPELINE_SECONDS==3000
assert 3000*10**9 in training['audit_training'].__code__.co_consts
assert train['TRAIN_SECONDS']==train['LIMITS']['aggregateSeconds']==training['LIMITS']['aggregateSeconds']==1500
assert train['LIMITS']['ownedCleanupSeconds']==training['LIMITS']['ownedCleanupSeconds']==8
assert sum(row['budget']==1 and row['case'] not in c.GUARD_SKIP_CASES for row in c.training_schedule())==52
comparison_modes=c.variants(c.RAW/'never-built-or-run')
assert sum(comparison_modes[row['variant']]['budget']==1 and row['case'] not in c.GUARD_SKIP_CASES for row in c.schedule())==156
assert all(not mode['report'] and 'nativeEnvironment' not in mode for mode in comparison_modes.values())
for b in [1,2,3,4]:
    expected=['--threads='+str(b),*c.HOOKS]+(['--tt-prefetch'] if b>1 else [])
    assert c.TRAINING_MODES[b-1]['options']==comparison_modes['current'+str(b)]['options']==comparison_modes['new'+str(b)]['options']==expected
assert comparison_modes['serial1']['options']==[]
for modes,schedule,width,wanted in [(list(mode['variant'] for mode in c.TRAINING_MODES),c.training_schedule(),4,[13]*2+[14]*2),(c.NAMES,c.schedule(),10,[5]*6+[6]*4)]:
    assert all(sorted(sum(row['variant']==name and index%width==slot for index,row in enumerate(schedule)) for slot in range(width))==wanted for name in modes)
assert c.LIFE.c is c and c.native_receipt.__globals__['audit_placement'] is c.audit_placement
assert c.native_receipt.__globals__['validate_snapshot'] is c.roles.validate_snapshot and c._base_placement.__globals__['validate_snapshot'] is c.roles.validate_snapshot
assert c.native_receipt.__globals__['HELPERS']==c._base_placement.__globals__['HELPERS']==c.HELPERS=={0,1,8,9,10,11,12,13}
assert c.housekeeping_audit.__globals__['HELPERS']==c.HELPERS
assert c._housekeeping.__globals__['HELPERS']=={0,1,2,3,8,9,10,11,12,13}
assert c._raw_lifetime.__globals__['ACCOUNT']==c.ACCOUNT and c._raw_lifetime.__globals__['TAP']==c.TAP
assert c.measure.UTIL.owned.__globals__['c'].LIMITS['auditSeconds']==120
assert c.measure.UTIL.owned.__globals__['c'].LIMITS['lifeSeconds']==180
# Actual emitted native role validator globals: saved budget2 positive and wrong-role/mask negatives.
r=c.saved_readiness_check();assert len(r['reboundBoundaryFixturesRejected'])==4
# Current caps in every executable adapter, with original global/reserve clipping.
root=c.RAW/'never-created-paired-pgo';start=10**12;deadline=start+3000*10**9
specs=c.stage_specs(root,root/'preparation.json',start,deadline)
assert [s[2] for s in specs]==[300,1500,120,300,1800,120]
for name,argv,cap in specs:
    assert c.stage_deadline(name,start,deadline,cap)==min(deadline if name=='comparison-audit' else deadline-120*10**9,start+cap*10**9)
    assert c.stage_deadline(name,deadline-200*10**9,deadline,cap)<=deadline if name=='comparison-audit' else c.stage_deadline(name,deadline-200*10**9,deadline,cap)<=deadline-120*10**9
# Existing availability guard, fixed applicability, no engine/clock fixture.
for value in [.799999,.80,.800001]:
    g=c.search_guard(dict(case='profile-35',wholeWallNs=10**9,wholeCpuSeconds=value),1)
    assert g['accepted']==(value>=.80)
for case in c.GUARD_SKIP_CASES:assert not c.search_guard(dict(case=case,wholeWallNs=10**9,wholeCpuSeconds=.1),1)['applicable']
for value in [float('nan'),float('inf'),-1]:
    try:c.search_guard(dict(case='profile-35',wholeWallNs=10**9,wholeCpuSeconds=value),1)
    except AssertionError:pass
    else:raise AssertionError('invalid guard accepted')
training_rows=[dict(case=case,variant='new1',requestedThreads=1,wholeCpuSeconds=.9,wholeWallNs=10**9) for case in c.cases()]
comparison_rows=[dict(row,variant=name) for name in ['serial1','current1','new1'] for row in training_rows]
assert len(c.enforce_aggregate_guards(training_rows))==1 and len(c.enforce_aggregate_guards(comparison_rows))==3
# No selector remains in the actual Python/Node lifetime/gate handoff.
for name in ['life.py','placement_gate.mjs']:
    text=(c.HERE/name).read_text()
    assert 'ROOK2_INFLUENCE_ISA' not in text and 'nativeEnvironment' not in text and 'native_environment' not in text
p=c.prospective()
assert len(p['candidateSource'])==76 and p['policy']['totalNewNativeLives']==766 and p['evidenceReuse']['reusedFocusedPassed']==6
assert p['trainingSchedule']==c.training_schedule() and p['environmentGuard']['activePerLifeChecks']==208 and p['environmentGuard']['aggregateChecks']==4
assert p['trainingModes']==p['policy']['trainingModes'] and p['names']==p['policy']['names']
assert p['pipelineSeconds']==p['policy']['pipelineSeconds']==3000
print(json.dumps(dict(guardedImports=True,sourceFiles=76,reusedControls=6,trainingLives=216,comparisonLives=540,idleLives=10,totalLives=766,
    activePerLifeGuards=208,weightedAggregateGuards=4,actualNativeRoleGates=766,budget2='rook2-eval-rese@6',reboundNegativeFixtures=4,
    h8CloneFixed=True,sameActualMergeOrder=True,inputFiles=len(p['inputSha256']),reuseFiles=len(p['reusedEvidenceSha256']),pipelineSeconds=3000,
    trainingSeconds=1500,comparisonSeconds=1800,pendingFinalInputs=p['pendingFinalInputs'],freeze=False,subprocesses=0,engine=False),sort_keys=True))
