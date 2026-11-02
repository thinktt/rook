#!/usr/bin/env python3
"""Pure mocked ownership negatives; no fork,prctl,affinity or real child."""
import signal
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import ownership


class Model:
    def __init__(self,ignore_node=False,ignore_supervisor=False):
        self.rows={100:dict(pid=100,startTicks='10',parent=999,pgid=100,state='R'),
            200:dict(pid=200,startTicks='20',parent=100,pgid=200,state='R'),
            201:dict(pid=201,startTicks='21',parent=200,pgid=200,state='R')}
        self.status={};self.clock=0;self.signals=[]
        self.ignore_node=ignore_node;self.ignore_supervisor=ignore_supervisor
    def die(self,pid,number):
        self.rows[pid]['state']='Z';self.status[pid]=number
        for row in self.rows.values():
            if row['parent']==pid:row['parent']=999
    def kill(self,pid,number):
        assert self.rows[pid]['parent']==999
        self.signals.append((pid,number))
        if number==signal.SIGKILL:self.die(pid,number)
        elif pid==100:
            if not self.ignore_node:self.die(pid,number)
        elif pid==200:
            if not self.ignore_supervisor:
                # Normal supervisor forwards and reaps its native before exit.
                self.rows.pop(201,None);self.die(pid,number)
        else:
            # Native deliberately ignores TERM; bounded KILL must retire it.
            pass
    def waitid(self,kind,pid,flags):
        assert self.rows[pid]['parent']==999
        return SimpleNamespace(si_pid=pid) if self.rows[pid]['state']=='Z' else None
    def wait4(self,pid,flags):
        assert self.rows[pid]['parent']==999 and self.rows[pid]['state']=='Z'
        self.rows.pop(pid)
        return pid,self.status.get(pid,0),SimpleNamespace(ru_utime=.01,ru_stime=.002,ru_maxrss=123)
    def sleep(self,_):self.clock+=100_000_000
    def owner(self):
        value=ownership.SingleLifeOwner.__new__(ownership.SingleLifeOwner)
        value.pid=999;value.child=SimpleNamespace(pid=100,returncode=None)
        value.identities={100:dict(self.rows[100])};value.events=[];value.waits=[]
        return value
    def patches(self):
        return [patch.object(ownership,'identity',side_effect=lambda pid:dict(self.rows[pid]) if pid in self.rows else None),
            patch.object(ownership,'direct_children',side_effect=lambda:[pid for pid,row in self.rows.items() if row['parent']==999]),
            patch.object(ownership.os,'waitid',side_effect=self.waitid),patch.object(ownership.os,'wait4',side_effect=self.wait4),
            patch.object(ownership.os,'kill',side_effect=self.kill),patch.object(ownership.os,'killpg',side_effect=AssertionError('stale/broad group kill forbidden')),
            patch.object(ownership.time,'monotonic_ns',side_effect=lambda:self.clock),patch.object(ownership.time,'sleep',side_effect=self.sleep)]


class OwnershipControls(unittest.TestCase):
    def run_model(self,model):
        owner=model.owner();patches=model.patches()
        for item in patches:item.start()
        try:return owner,owner.stop(10_000_000_000)
        finally:
            for item in reversed(patches):item.stop()

    def test_node_sigkill_after_spawn_before_ready_adopts_detached_supervisor(self):
        model=Model();model.die(100,signal.SIGKILL)
        owner,result=self.run_model(model)
        self.assertTrue(result['complete']);self.assertFalse(model.rows)
        self.assertEqual({row['pid'] for row in result['waits']},{100,200})
        self.assertEqual(owner.child.returncode,-signal.SIGKILL)
        self.assertEqual(model.signals,[(200,signal.SIGTERM)])

    def test_node_sigkill_with_already_reaped_supervisor_reaps_native(self):
        model=Model();model.rows.pop(200);model.rows[201]['parent']=999;model.die(100,signal.SIGKILL)
        _,result=self.run_model(model)
        self.assertTrue(result['complete']);self.assertFalse(model.rows)
        self.assertEqual({row['pid'] for row in result['waits']},{100,201})
        self.assertIn((201,signal.SIGKILL),model.signals)

    def test_ignored_term_kills_node_then_adopted_supervisor_and_native(self):
        model=Model(ignore_node=True,ignore_supervisor=True)
        _,result=self.run_model(model)
        self.assertTrue(result['complete']);self.assertFalse(model.rows)
        self.assertEqual({row['pid'] for row in result['waits']},{100,200,201})
        for pid in [100,200,201]:self.assertIn((pid,signal.SIGKILL),model.signals)
        self.assertLess(result['endedMonotonicNs'],8_000_000_000)

    def test_recycled_or_nonchild_identity_is_never_signaled(self):
        model=Model();owner=model.owner()
        with patch.object(ownership,'identity',return_value=dict(model.rows[100],startTicks='changed')),patch.object(ownership.os,'kill') as kill:
            with self.assertRaises(RuntimeError):owner.signal_owned(100,signal.SIGTERM)
            kill.assert_not_called()
        with patch.object(ownership,'identity',return_value=dict(model.rows[100],parent=777)),patch.object(ownership.os,'kill') as kill:
            with self.assertRaises(RuntimeError):owner.signal_owned(100,signal.SIGKILL)
            kill.assert_not_called()

    def test_normal_completion_retains_real_wait_and_never_signals(self):
        model=Model();model.rows={100:dict(model.rows[100],state='Z')};model.status[100]=0
        owner=model.owner();patches=model.patches()
        for item in patches:item.start()
        try:
            row=owner.finish_normal()
            self.assertEqual(row['exit'],0);self.assertEqual(row['maxrssKiB'],123)
            self.assertFalse(model.signals);self.assertFalse(model.rows)
        finally:
            for item in reversed(patches):item.stop()

    def test_preexisting_child_rejects_before_subreaper_or_spawn(self):
        with patch.object(ownership,'direct_children',return_value=[777]),patch.object(ownership.ctypes,'CDLL') as libc:
            with self.assertRaises(RuntimeError):ownership.SingleLifeOwner()
            libc.assert_not_called()


if __name__=='__main__':unittest.main()
