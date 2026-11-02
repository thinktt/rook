#!/usr/bin/env python3
"""Pure mocked saved-native H8/name audit controls; no process or affinity API."""
from pathlib import Path
import unittest
from unittest.mock import patch
import audit
from account_threads import HOUSEKEEPING,native_mask_for


class NativeAuditControls(unittest.TestCase):
    def fixture(self,budget):
        pid,sup=9000001,9000000
        names={str(pid):'rook2-candidate','9000002':'rook2-eval-blac','9000004':'rook2-eval-whit'}
        masks={str(pid):[14],'9000002':[4],'9000004':[6]}
        if budget==4:names['9000003']='rook2-map-child';masks['9000003']=[2]
        return dict(schema='rook2-native-wait4-v1',known_single_process=True,failure=None,native_exit_code=0,native_wait_status=0,
            exec_error=None,supervisor_signals=[],engine='/fixture/image',engine_sha256_before='sha',engine_sha256_after='sha',
            launcher_sha256='sha',python_executable='/usr/bin/python3',python_executable_sha256='sha',argv=['/fixture/image','--threads=3'],
            expected_threads=budget,inherited_supervisor_affinity=sorted(HOUSEKEEPING),supervisor_affinity=sorted(HOUSEKEEPING),
            native_pid=pid,supervisor_pid=sup,native_pre_exec=dict(pid=pid,pgid=sup,affinity=native_mask_for(budget)),
            native_post_exec=dict(path='/fixture/image',pgid=sup,affinity=[14],tasks=sorted(names,key=int),task_names=names,task_affinities=masks),
            wall_ns=2,start_monotonic_ns=1,reaped_monotonic_ns=3,user_cpu_s=1.,system_cpu_s=.1,total_cpu_s=1.1,
            maxrss_linux_kib=123,colors_report_path=None,colors_report_sha256=None)
    def check(self,native):
        with patch.object(audit.base,'read',return_value=native),patch.object(audit.base,'sha',return_value='sha'), \
                patch.object(audit.base,'audit_placement',return_value={}),patch.object(Path,'exists',return_value=False):
            return audit.native_receipt(Path('/fixture/native.json'),Path('/fixture/image'),native['expected_threads'],['--threads=3'],{str(audit.ACCOUNT):'sha'})

    def test_h8_control3_accepts_reversed_color_tid_order(self):
        row=self.fixture(3);self.assertIs(self.check(row),row)
    def test_h8_candidate4_accepts_map_tid_between_colors(self):
        row=self.fixture(4);self.assertIs(self.check(row),row)
    def test_old_h10_is_rejected(self):
        row=self.fixture(4);row['supervisor_affinity']=[0,1,2,3,8,9,10,11,12,13]
        with self.assertRaises(AssertionError):self.check(row)
    def test_map_wrong_cpu_or_duplicate_name_is_rejected(self):
        row=self.fixture(4);row['native_post_exec']['task_affinities']['9000003']=[4]
        with self.assertRaises(RuntimeError):self.check(row)
        row=self.fixture(4);row['native_post_exec']['task_names']['9000003']='rook2-eval-whit'
        with self.assertRaises(RuntimeError):self.check(row)
    def test_actual_exit_and_real_cpu_fields_are_not_relaxed(self):
        row=self.fixture(4);row['native_exit_code']=1
        with self.assertRaises(AssertionError):self.check(row)
        row=self.fixture(4);row['total_cpu_s']=99
        with self.assertRaises(AssertionError):self.check(row)


if __name__=='__main__':unittest.main()
