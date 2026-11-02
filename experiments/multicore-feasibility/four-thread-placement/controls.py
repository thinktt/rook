#!/usr/bin/env python3
"""Proposed pure placement controls; not executed during source preparation."""
import unittest
from unittest.mock import patch
import account_threads as adapter


class PlacementControls(unittest.TestCase):
    def test_control3_uses_names_when_helper_tid_order_is_reversed(self):
        names={'90':'rook2-control','100':'rook2-eval-blac','120':'rook2-eval-whit'}
        self.assertEqual(adapter.role_cpus(90,['120','90','100'],names,3),{'90':14,'100':4,'120':6})

    def test_candidate4_uses_names_with_map_tid_between_color_tids(self):
        names={'90':'rook2-candidate','100':'rook2-eval-blac','110':'rook2-map-child','120':'rook2-eval-whit'}
        self.assertEqual(adapter.role_cpus(90,list(names),names,4),{'90':14,'100':4,'110':2,'120':6})

    def test_missing_duplicate_unexpected_or_reserved_names_fail(self):
        cases=[(3,{'90':'rook2','100':'rook2-eval-whit'}),
            (3,{'90':'rook2','100':'rook2-eval-whit','120':'rook2-eval-whit'}),
            (3,{'90':'rook2','100':'rook2-eval-black','120':'rook2-eval-whit'}),
            (4,{'90':'rook2','100':'rook2-eval-blac','110':'unknown','120':'rook2-eval-whit'}),
            (3,{'90':'rook2-map-child','100':'rook2-eval-blac','120':'rook2-eval-whit'})]
        for budget,names in cases:
            with self.subTest(names=names),self.assertRaises(adapter.NamedRolesNotReady):
                adapter.role_cpus(90,list(names),names,budget)

    def test_owner_and_task_name_keys_are_exact(self):
        names={'90':'rook2','100':'rook2-eval-blac','120':'rook2-eval-whit'}
        for tasks,values in [(['91','100','120'],names),(['90','100','120'],dict(names,extra='unknown')),
            (['90','100','100'],names),(['090','100','120'],{'090':'rook2','100':'rook2-eval-blac','120':'rook2-eval-whit'})]:
            with self.subTest(tasks=tasks),self.assertRaises(adapter.NamedRolesNotReady):
                adapter.role_cpus(90,tasks,values,3)

    def test_role_specific_wrong_affinity_fails(self):
        names={'90':'rook2','100':'rook2-eval-blac','120':'rook2-eval-whit'}
        with self.assertRaises(RuntimeError):
            adapter.validate_snapshot(90,list(names),names,{'90':[14],'100':[6],'120':[4]},3)
        self.assertEqual(adapter.validate_snapshot(90,list(names),names,{'90':[14],'100':[4],'120':[6]},3),
            {'90':14,'100':4,'120':6})

    def test_cpu2_and_sibling3_are_out_of_housekeeping(self):
        self.assertEqual(adapter.HOUSEKEEPING,{0,1,8,9,10,11,12,13})
        self.assertEqual(adapter.native_mask_for(3),[4,6,14])
        self.assertEqual(adapter.native_mask_for(4),[2,4,6,14])
        with self.assertRaises(ValueError):
            adapter.native_mask_for(2)

    def test_clipped_preexec_mask_fails_before_exec(self):
        adapter.validate_preexec({4,6,14},3)
        adapter.validate_preexec({2,4,6,14},4)
        for budget,mask in [(3,{6,14}),(4,{4,6,14}),(4,{2,3,4,6,14})]:
            with self.subTest(budget=budget,mask=mask),self.assertRaises(RuntimeError):
                adapter.validate_preexec(mask,budget)

    def test_unadmitted_name_set_changes_no_affinity(self):
        names={'90':'rook2','100':'rook2-eval-blac','120':'not-white'}
        with patch.object(adapter,'snapshot_names',return_value=(list(names),names)), \
                patch.object(adapter.os,'sched_getaffinity') as getmask, \
                patch.object(adapter.os,'sched_setaffinity') as setmask:
            with self.assertRaises(adapter.NamedRolesNotReady):
                adapter.pin_named_tasks(90,PathPlaceholder(),3,{4,6,14})
            getmask.assert_not_called()
            setmask.assert_not_called()

    def test_name_change_during_pinning_fails(self):
        before={'90':'rook2','100':'rook2-eval-blac','120':'rook2-eval-whit'}
        after=dict(before);after['120']='changed-name'
        with patch.object(adapter,'snapshot_names',side_effect=[(list(before),before),(list(after),after)]), \
                patch.object(adapter.os,'sched_getaffinity',return_value={4,6,14}), \
                patch.object(adapter.os,'sched_setaffinity') as setmask:
            with self.assertRaises(RuntimeError):
                adapter.pin_named_tasks(90,PathPlaceholder(),3,{4,6,14})
            self.assertEqual(setmask.call_count,3)

    def test_frozen_body_adapts_without_invoking_it(self):
        self.assertTrue(callable(adapter.adapted_run()))


class PathPlaceholder:
    pass


if __name__=='__main__':
    unittest.main()
