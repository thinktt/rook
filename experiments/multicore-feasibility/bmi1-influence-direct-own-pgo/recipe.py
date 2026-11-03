"""Finite eight-mode/count/placement adapter of the preserved PGO recipe."""
import ast
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import common
def load(name):
    assert name in ['train.py','training_reconcile.py'];path=common.RECIPE/name
    text=path.read_text()
    schedule="schedule = [dict(case=case, variant=mode['variant'], budget=mode['budget'],\n                     options=list(mode['options']))\n                for mode in TRAINING_MODES for case in cases]"
    assert text.count(schedule)==1;text=text.replace(schedule,'schedule = training_schedule()')
    if name=='train.py':
        assert text.count('report=True')==1;text=text.replace('report=True','report=False')
        needle="                write(out/'progress.json', progress)"
        assert text.count(needle)==1;text=text.replace(needle,needle+"\n                enforce_search_guard(row)")
        needle="            assert len(rows) == len(raw_hashes) == len({row['nativePid'] for row in rows}) == 216"
        assert text.count(needle)==1;text=text.replace(needle,needle+"\n            enforce_aggregate_guards(rows)")
        text=text.replace('training.update(complete=True, streamEndMonotonicNs=', 'training.update(environmentGuardSummary=enforce_aggregate_guards(rows),complete=True, streamEndMonotonicNs=')
    else:
        needle="        assert row['colors'] == dict(path=str(directory/'colors.json'), sha256=sha(directory/'colors.json'),\n            report=readiness(directory, row['colors'], step['budget'], True))"
        assert text.count(needle)==1;text=text.replace(needle,"        assert row['colors'] is None and readiness(directory,None,step['budget'],False) is None\n        enforce_search_guard(row)")
        needle="    assert len(profiles) == len(pids) == 216"
        assert text.count(needle)==1;text=text.replace(needle,needle+"\n    assert training['environmentGuardSummary']==enforce_aggregate_guards(training['runs'])")
    text=text.replace("ownedCleanupSeconds=10","ownedCleanupSeconds=8").replace("[(signal.SIGTERM, 5), (signal.SIGKILL, 5)]","[(signal.SIGTERM, 4), (signal.SIGKILL, 4)]")
    tree=ast.parse(text,filename=str(path))
    class FixedCampaign(ast.NodeTransformer):
        modes=0
        counts={69:0,216:0}
        def visit_Assert(self,node):
            if isinstance(node.test,ast.Compare) and isinstance(node.test.left,ast.Name) and node.test.left.id=='TRAINING_MODES':
                assert len(node.test.comparators)==1 and isinstance(node.test.comparators[0],ast.List) and len(node.test.comparators[0].elts)==4
                node.test.comparators=[ast.parse(repr(common.TRAINING_MODES),mode='eval').body];self.modes+=1
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if type(node.value) is int and node.value in self.counts:
                self.counts[node.value]+=1;return ast.copy_location(ast.Constant({69:77,216:432}[node.value]),node)
            if type(node.value) is str:
                value=node.value.replace('single-owner-own-pgo','bmi1-influence-direct-own-pgo').replace('source69','source77').replace('216','432')
                value=value.replace('19a1c1b83f6875064afc0b1677cb0c3e6d5bf303',common.SOURCE_CHECKPOINT)
                if value.startswith('One unchanged single-owner source77 instrumented image;'):
                    value='One unchanged direct-BMI1 source77 instrumented image; original54 case-major rotated8generic/BMI modes, TTprefetchOFF1/ON2-4, both hooks throughout; actual named14/6/4/2+selected-env gate; one unweighted canonical joint profile, same frozen merge input order; no retry or retune'
                return ast.copy_location(ast.Constant(value),node)
            return node
        def visit_List(self,node):
            values=[x.value for x in node.elts] if all(isinstance(x,ast.Constant) for x in node.elts) else None
            if values==[6,4]:return ast.copy_location(ast.parse('[6,4,2]',mode='eval').body,node)
            if values==[5,7,15]:return ast.copy_location(ast.parse('[3,5,7,15]',mode='eval').body,node)
            return self.generic_visit(node)
        def visit_Dict(self,node):
            keys=[x.value for x in node.keys] if all(isinstance(x,ast.Constant) for x in node.keys) else None
            if keys==['1','2','3'] and all(isinstance(x,ast.List) for x in node.values):
                return ast.copy_location(ast.parse("{'1':[14],'2':[6,14],'3':[4,6,14],'4':[2,4,6,14]}",mode='eval').body,node)
            return self.generic_visit(node)
        def visit_Call(self,node):
            node=self.generic_visit(node)
            if isinstance(node.func,ast.Name) and node.func.id=='min' and len(node.args)==2:
                last=ast.unparse(node.args[1]);first=ast.unparse(node.args[0])
                if last in ['args.pipeline_deadline_ns','pipeline_deadline_ns'] and ('TRAIN_SECONDS' in first or '2400' in first):
                    node.args[1]=ast.parse(last+'-120*10**9',mode='eval').body
            return node
    adapter=FixedCampaign();tree=adapter.visit(tree)
    assert adapter.modes==1 and all(n>0 for n in adapter.counts.values()),'saved recipe shape changed'
    namespace=dict(training_schedule=common.training_schedule,enforce_search_guard=common.enforce_search_guard,enforce_aggregate_guards=common.enforce_aggregate_guards,__name__='cache_peer_pgo_adapted_'+name.replace('.','_'),__file__=str(common.HERE/name))
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace);return namespace

def audit_saved_training(base,deadline):
    """Original saved remerge audit; substitute its existing record, never rerun it."""
    namespace=load('training_reconcile.py');before=common.sha(base/'reconciled.json');proof=common.read(base/'reconciled.json')
    def saved_remerge(directory,profiles,limit_ns,received_signals):
        assert directory==base and not received_signals
        r=common.read(base/'independent-remerge/receipt.json');output=base/'independent-remerge/merged.profdata'
        assert r['argv']==['/usr/bin/llvm-profdata-19','merge','-o',str(output),*sorted(profiles)]
        assert r['cwd']==str(common.ROOT) and r['exit']==0 and r['signal'] is None and r['failure'] is r['cleanupFailure'] is None
        assert r['cleanupSignals']==r['receivedSignals']==[] and not Path('/proc/'+str(r['pid'])).exists()
        assert r['startedMonotonicNs']<r['endedMonotonicNs']<=r['deadlineMonotonicNs']<=limit_ns
        assert r['profile']==str(output) and r['profileSha256']==common.sha(output) and r['profileBytes']==output.stat().st_size
        for stream in ['stdout','stderr']:
            p=base/'independent-remerge'/stream;assert common.sha(p)==r[stream+'Sha256'] and p.stat().st_size==r[stream+'Bytes']
        assert (base/'independent-remerge/stderr').read_bytes()==b''
        assert common.sha(base/'independent-remerge/receipt.json')==proof['remerge']['receiptSha256'];return r
    namespace['independent_remerge']=saved_remerge;result=namespace['audit_training'](base,deadline,[])
    for field in ['nativeProcesses','rowBindingsVerified','strictReplayLifetimes','orderedPosts','modes','profileSha256','rawProfiles','canonicalMergeCount','independentAuditMergeCount','rawSha256']:assert result[field]==proof[field]
    assert proof['nativeProcesses']==proof['rawProfiles']==432 and proof['canonicalMergeCount']==proof['independentAuditMergeCount']==1
    assert proof['remerge']['byteIdentical'] and result['remerge']['byteIdentical'] and common.sha(base/'reconciled.json')==before
    return result
