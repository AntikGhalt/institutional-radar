import datetime as dt
import unittest
from src.common import TZ,scheduled_run_date,defer_delivery

class ScheduleTests(unittest.TestCase):
    def test_saturday_targets_next_sunday(self):
        self.assertEqual(scheduled_run_date("collect",dt.date(2026,12,5)),dt.date(2026,12,6))
    def test_sunday_and_monday_same_edition(self):
        for command in ("collect","finalize"):
            for day in (6,7):
                self.assertEqual(scheduled_run_date(command,dt.date(2026,12,day)),dt.date(2026,12,6))
    def test_no_stale_schedule_on_weekday(self):
        for command,day in (("finalize",5),("finalize",8),("collect",8)):
            with self.assertRaises(ValueError): scheduled_run_date(command,dt.date(2026,12,day))
    def test_approval_and_recovery_window(self):
        day=dt.date(2026,12,6)
        sunday=dt.datetime(2026,12,6,23,30,tzinfo=TZ)
        monday=dt.datetime(2026,12,7,7,15,tzinfo=TZ)
        self.assertFalse(defer_delivery(sunday,day,True,require_audit=True))
        self.assertTrue(defer_delivery(monday,day,False,require_audit=True))
        before=dt.datetime(2026,12,6,23,29,tzinfo=TZ)
        self.assertTrue(defer_delivery(before,day,False,prefer_audit=True))
        self.assertFalse(defer_delivery(sunday,day,False,prefer_audit=True))
        self.assertFalse(defer_delivery(monday,day,False,prefer_audit=True))
        self.assertFalse(defer_delivery(sunday,day,False))
