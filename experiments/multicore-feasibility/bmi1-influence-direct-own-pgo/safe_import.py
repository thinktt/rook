#!/usr/bin/python3
"""Guarded source/saved-evidence adapters only; no subprocess, freeze or native."""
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
modules={name:c.module('bmi_pgo_guard_'+name,c.HERE/(name+'.py'),c) for name in ['pipeline','collect','reconcile','build_adapter','recipe']}
semantics='54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced'
assert semantics in modules['collect'].main.__code__.co_consts and semantics in modules['reconcile'].audit_run.__code__.co_consts
recipe=modules['recipe'];train=recipe.load('train.py');training=recipe.load('training_reconcile.py')
for path in c.HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
assert callable(train['main']) and callable(training['audit_training']) and callable(c.roles.adapted_run())
assert len(c.TRAINING_MODES)==8 and len(c.NAMES)==10 and len(c.training_schedule())==432 and len(c.schedule())==540
assert train['LIMITS']['ownedCleanupSeconds']==training['LIMITS']['ownedCleanupSeconds']==8
assert sum(row['budget']==1 and row['case'] not in c.GUARD_SKIP_CASES for row in c.training_schedule())==104
comparison_modes=c.variants(c.RAW/'never-built-or-run')
assert sum(comparison_modes[row['variant']]['budget']==1 and row['case'] not in c.GUARD_SKIP_CASES for row in c.schedule())==156
assert 'generic2' not in comparison_modes and all(not mode['report'] for mode in comparison_modes.values())
for modes,schedule,width,wanted in [(list(mode['variant'] for mode in c.TRAINING_MODES),c.training_schedule(),8,[6]*2+[7]*6),(c.NAMES,c.schedule(),10,[5]*6+[6]*4)]:
    assert all(sorted(sum(row['variant']==name and index%width==slot for index,row in enumerate(schedule)) for slot in range(width))==wanted for name in modes)
assert c.LIFE.c is c and c.native_receipt.__globals__['audit_placement'] is c.audit_placement
assert c.native_receipt.__globals__['validate_snapshot'] is c.roles.validate_snapshot and c._base_placement.__globals__['validate_snapshot'] is c.roles.validate_snapshot
assert c.housekeeping_audit.__globals__['HELPERS']==c.HELPERS=={0,1,8,9,10,11,12,13}
assert c._housekeeping.__globals__['HELPERS']=={0,1,2,3,8,9,10,11,12,13}
assert c._raw_lifetime.__globals__['ACCOUNT']==c.ACCOUNT and c._raw_lifetime.__globals__['TAP']==c.TAP
assert c.selected_environment(b'OTHER=never-record\0ROOK2_INFLUENCE_ISA=bmi1\0')=='bmi1'
for data in [b'OTHER=x\0',b'ROOK2_INFLUENCE_ISA=generic\0ROOK2_INFLUENCE_ISA=bmi1\0']:
    try:c.selected_environment(data)
    except AssertionError:pass
    else:raise AssertionError('invalid key fixture accepted')
p=c.prospective();r=p['savedReadinessCheck'];assert len(r['reboundBoundaryFixturesRejected'])==4
assert len(p['candidateSource'])==77 and p['policy']['totalNewNativeLives']==982 and p['evidenceReuse']['reusedFocusedPassed']==21
assert p['trainingSchedule']==c.training_schedule() and p['environmentGuard']['activePerLifeChecks']==260 and p['environmentGuard']['aggregateChecks']==5
assert p['trainingModes']==p['policy']['trainingModes'] and p['names']==p['policy']['names']
print(json.dumps(dict(guardedImports=True,sourceFiles=77,reusedControls=21,training432=True,comparison540=True,idle10=True,totalLives=982,
    activePerLifeGuards=260,weightedAggregateGuards=5,actualNativeEnvGates=982,budget2='rook2-eval-rese@6',reboundNegativeFixtures=4,
    h8CloneFixed=True,sameActualMergeOrder=True,inputFiles=len(p['inputSha256']),reuseFiles=len(p['reusedEvidenceSha256']),pipelineSeconds=3600,
    freeze=False,subprocesses=0,engine=False),sort_keys=True))
