#!/usr/bin/env python3
"""Pure cold-report and campaign N/R controls; no engine,proc or file writes."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import map_report as reports


class ReportControls(unittest.TestCase):
    def native(self,pid=100,budget=4):
        value=dict(native_pid=pid,native_post_exec=dict(task_names={str(pid):'rook2',str(pid+1):'rook2-eval-whit',
            str(pid+2):'rook2-eval-blac',str(pid+3):'rook2-map-child'},task_affinities={str(pid):[14],
            str(pid+1):[6],str(pid+2):[4],str(pid+3):[2]}))
        if budget==3:
            value['native_post_exec']['task_names'].pop(str(pid+3))
            value['native_post_exec']['task_affinities'].pop(str(pid+3))
        return value
    def report(self,budget,pid=100):
        value=dict(schema=reports.SCHEMA,enabled=budget==4,owner_pid=pid,native_work=dict(N=10,R=20))
        if budget==4:
            value.update(valid=True,closed=True,errors=0,requested_threads=4,configured_threads=4,helper_name='rook2-map-child',
                helper_tid=pid+3,helper_cpu=2,helper_affinity_count=1,position_bytes=160,map_bytes=128,
                eligible=10,submitted=4,busy=6,demand_ready=1,demand_late=1,no_map=1,supplied=1,completed=4,
                used=1,discarded=3,worker_started=4,worker_completed=4,epochs=1,max_outstanding=1,outstanding=0)
        return value
    def life(self,budget):
        native=self.native(100*budget,budget)
        payload=self.report(budget,native['native_pid'])
        return dict(schema='rook2-four-thread-single-life-audit-v1',complete=True,case='profile-35',directory='/fixture/'+str(budget),prototypeReportRequested=True,
            actualThreads=budget,nativeWork=payload['native_work'],nativePid=native['native_pid'],taskNames=native['native_post_exec']['task_names'],
            taskAffinities=native['native_post_exec']['task_affinities'],imageSha256='same-image',
            actualChildMapReport=dict(path='/fixture/report',sha256='report-sha',report=payload))

    def test_disabled3_has_only_owner_and_typed_native_work(self):
        value=self.report(3)
        self.assertIs(reports.validate(value,self.native(),3),value)
        for replacement in [True,-1,'10']:
            changed=deepcopy(value);changed['native_work']['N']=replacement
            with self.assertRaises(AssertionError):reports.validate(changed,self.native(),3)

    def test_enabled4_retirement_counts_identity_and_exact_reference(self):
        value=self.report(4)
        self.assertIs(reports.validate(value,self.native(),4,dict(N=10,R=20)),value)
        with self.assertRaises(AssertionError):reports.validate(value,self.native(),4,dict(N=10,R=21))

    def test_bad_retirement_counts_helper_or_owner_are_rejected(self):
        for key,bad in [('valid',False),('closed',False),('errors',1),('outstanding',1),('submitted',5),
            ('used',0),('helper_tid',102),('helper_cpu',4),('helper_affinity_count',2),('owner_pid',101),('position_bytes',159)]:
            changed=self.report(4);changed[key]=bad
            with self.subTest(key=key),self.assertRaises(AssertionError):reports.validate(changed,self.native(),4)

    def test_retained_no_report_path_does_not_become_disabled_prototype(self):
        directory=Path('/fixture')
        declaration=dict(requested=False,path='/fixture/actual-child-map.json',environment={},expectedNativeWork=None)
        plan=dict(actualChildMapReport=declaration,threadBudget=3)
        env=dict(schema='rook2-four-thread-cold-environment-v1',colorsReport={'ROOK2_COLORS_REPORT':'/fixture/colors.json'},actualChildMapReport={})
        with patch.object(Path,'exists',return_value=False),patch.object(Path,'is_symlink',return_value=False):
            self.assertIsNone(reports.check_file(directory,plan,dict(actualChildMapReport=None),self.native(),lambda path:env,lambda path:'sha'))
        with patch.object(Path,'exists',return_value=True):
            with self.assertRaises(AssertionError):reports.check_file(directory,plan,dict(actualChildMapReport=None),self.native(),lambda path:env,lambda path:'sha')

    def test_requested_report_binds_environment_path_hash_and_schema(self):
        directory=Path('/fixture');path=directory/'actual-child-map.json';payload=self.report(4)
        declaration=dict(requested=True,path=str(path),environment={reports.ENV:str(path)},expectedNativeWork=None,
            expectedEnabled=True,sourceReady=dict(path=str(reports.SOURCE_READY),sha256=reports.SOURCE_READY_SHA))
        plan=dict(actualChildMapReport=declaration,threadBudget=4)
        row=dict(actualChildMapReport=dict(path=str(path),sha256='report-sha',report=payload))
        env=dict(schema='rook2-four-thread-cold-environment-v1',colorsReport={'ROOK2_COLORS_REPORT':'/fixture/colors.json'},
            actualChildMapReport={reports.ENV:str(path)})
        reader=lambda target:env if target.name=='environment.json' else payload
        digest=lambda target:reports.SOURCE_READY_SHA if target==reports.SOURCE_READY else 'report-sha'
        with patch.object(Path,'is_file',return_value=True),patch.object(Path,'is_symlink',return_value=False), \
                patch.object(Path,'stat',return_value=SimpleNamespace(st_size=100)):
            self.assertIs(reports.check_file(directory,plan,row,self.native(),reader,digest),payload)
            env['actualChildMapReport']={}
            with self.assertRaises(AssertionError):reports.check_file(directory,plan,row,self.native(),reader,digest)

    def test_campaign_accepts_4_before_3_with_exact_same_case_work(self):
        result=reports.validate_campaign_work([self.life(4),self.life(3)],['profile-35'])
        self.assertTrue(result['campaignNativeWorkParityVerified'])
        self.assertEqual(result['cases'][0]['N'],10)

    def test_campaign_rejects_mismatch_missing_peer_or_mixed_image(self):
        for changed in ['work','missing','image']:
            lives=[self.life(4),self.life(3)]
            if changed=='work':lives[0]['actualChildMapReport']['report']['native_work']['R']=21
            elif changed=='missing':lives.pop()
            else:lives[0]['imageSha256']='other-image'
            with self.subTest(changed=changed),self.assertRaises(AssertionError):reports.validate_campaign_work(lives,['profile-35'])


if __name__=='__main__':unittest.main()
