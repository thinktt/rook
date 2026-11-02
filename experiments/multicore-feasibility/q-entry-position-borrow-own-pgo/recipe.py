"""Narrow source adapters for the preserved training/remerge implementation.

Only the fixed six-mode assertion, source/life counts and descriptive lane
strings change. All raw replay/profile/tool/merge checks remain the saved code.
Both original recipe files and this adapter are frozen inputs before launch.
"""
import ast
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import common


def load(name):
    assert name in ['train.py','training_reconcile.py']
    path=common.RECIPE/name
    tree=ast.parse(path.read_text(),filename=str(path))

    class FixedCampaign(ast.NodeTransformer):
        modes=0
        counts={69:0,216:0}

        def visit_Assert(self,node):
            if isinstance(node.test,ast.Compare) and isinstance(node.test.left,ast.Name) and node.test.left.id=='TRAINING_MODES':
                assert len(node.test.comparators)==1 and isinstance(node.test.comparators[0],ast.List)
                assert len(node.test.comparators[0].elts)==4
                node.test.comparators=[ast.parse(repr(common.TRAINING_MODES),mode='eval').body]
                self.modes+=1
            return self.generic_visit(node)

        def visit_Constant(self,node):
            if type(node.value) is int and node.value in [69,216]:
                self.counts[node.value]+=1
                return ast.copy_location(ast.Constant({69:71,216:324}[node.value]),node)
            if type(node.value) is str:
                value=node.value.replace('single-owner-own-pgo','q-entry-position-borrow-own-pgo').replace('source69','source71').replace('216','324')
                value=value.replace('four single-owner modes','six Q-entry-borrow/prefetch modes')
                if value.startswith('One unchanged single-owner source71 instrumented image;'):
                    value=('One unchanged Q-entry-borrow source71 instrumented image; original54 once each in '
                        'off1/on1/off2/on2/off3/on3 mode-major order; both inventory hooks in every mode; '
                        'actual externally gated14/6/4 placement; equal raw-profile merge weights; '
                        'one joint canonical profile; no retry, alternate weighting or tuning')
                return ast.copy_location(ast.Constant(value),node)
            return node

    adapter=FixedCampaign()
    tree=adapter.visit(tree)
    assert adapter.modes==1 and all(count>0 for count in adapter.counts.values()), 'saved recipe shape changed'
    namespace=dict(__name__='tt_pgo_adapted_'+name.replace('.','_'),__file__=str(common.HERE/name))
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace)
    return namespace


def audit_saved_training(base,deadline):
    """Reparse324 lives and verify the already completed remerge; run no tool."""
    namespace=load('training_reconcile.py')
    before=common.sha(base/'reconciled.json')
    proof=common.read(base/'reconciled.json')

    def saved_remerge(directory,profiles,limit_ns,received_signals):
        assert directory==base and not received_signals
        record=common.read(base/'independent-remerge/receipt.json')
        output=base/'independent-remerge/merged.profdata'
        assert record['argv']==['/usr/bin/llvm-profdata-19','merge','-o',str(output),*sorted(profiles)]
        assert record['cwd']==str(common.ROOT) and record['exit']==0 and record['signal'] is None
        assert type(record['pid']) is int and record['pid']>0 and not Path(f'/proc/{record["pid"]}').exists()
        assert record['failure'] is record['cleanupFailure'] is None
        assert record['cleanupSignals']==record['receivedSignals']==[]
        assert record['startedMonotonicNs']<record['endedMonotonicNs']<=record['deadlineMonotonicNs']<=limit_ns
        assert record['profile']==str(output) and record['profileSha256']==common.sha(output)
        assert record['profileBytes']==output.stat().st_size
        for stream in ['stdout','stderr']:
            path=base/'independent-remerge'/stream
            assert common.sha(path)==record[stream+'Sha256'] and path.stat().st_size==record[stream+'Bytes']
        assert (base/'independent-remerge/stderr').read_bytes()==b''
        assert common.sha(base/'independent-remerge/receipt.json')==proof['remerge']['receiptSha256']
        return record

    namespace['independent_remerge']=saved_remerge
    result=namespace['audit_training'](base,deadline,[])
    for field in ['nativeProcesses','rowBindingsVerified','strictReplayLifetimes','orderedPosts','modes',
                  'profileSha256','rawProfiles','canonicalMergeCount','independentAuditMergeCount','rawSha256']:
        assert result[field]==proof[field],field
    assert proof['nativeProcesses']==proof['rawProfiles']==324
    assert proof['canonicalMergeCount']==proof['independentAuditMergeCount']==1
    assert proof['remerge']['byteIdentical'] and result['remerge']['byteIdentical']
    assert common.sha(base/'reconciled.json')==before
    return result
