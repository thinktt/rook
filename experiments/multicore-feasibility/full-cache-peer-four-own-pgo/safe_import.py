#!/usr/bin/python3
"""Guarded PGO adapter imports/saved admission only; no freeze or native tool."""
import json,os,sys
sys.dont_write_bytecode=True
def guard(event,args):
    if event=='open':
        _,mode,flags=args
        assert not (isinstance(mode,str) and any(x in mode for x in 'wax+')),'write during guarded imports'
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND),'write during guarded imports'
    if event.startswith(('subprocess.','socket.')) or event in {'os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.kill','os.killpg','os.sched_setaffinity','os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.chmod','os.chown','os.truncate'}:
        raise AssertionError('forbidden guarded-import operation: '+event)
sys.addaudithook(guard)
import common as c
import recipe,pipeline,collect,reconcile,build_adapter
train=recipe.load('train.py');training_audit=recipe.load('training_reconcile.py')
assert callable(train['main']) and callable(training_audit['audit_training']) and callable(c.roles.adapted_run())
assert len(c.TRAINING_MODES)==len(c.NAMES)==8 and len(c.schedule())==432
assert len(c.LIFE.run.__code__.co_varnames)>0 and c.LIFE.c is c
assert c.native_receipt.__globals__['validate_snapshot'] is c.roles.validate_snapshot
e=c.generic_evidence();r=c.saved_readiness_check();p=c.prospective()
assert r['savedBudget2Receipts']==54 and len(r['reboundBoundaryFixturesRejected'])==4
assert p['candidateSource']==c.snapshot(c.DEFAULT_CRATE) and len(p['candidateSource'])==75
assert p['policy']['totalNewNativeLives']==872 and e['reusedFocusedPassed']==38
print(json.dumps(dict(guardedImports=True,sourceFiles=75,reusedFocusedControls=38,trainingLives=432,comparisonLives=432,idleLives=8,
    totalLives=872,budget2SavedReceipts=54,reboundBoundaryNegativeFixtures=4,inputFiles=len(p['inputSha256']),reusedEvidenceFiles=len(p['reusedEvidenceSha256']),
    pipelineSeconds=3600,freeze=False,build=False,engine=False,subprocesses=0),sort_keys=True))
