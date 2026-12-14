import tempfile,unittest
from pathlib import Path
from src.digest import weekly_health,full_rows,cell
from src import radar
class DigestTests(unittest.TestCase):
    def test_two_weeks_critical_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            one=weekly_health(p,"2026-11-29",{"claude":("missing","none"),"chatgpt":("ok","done")})
            self.assertTrue(one["degraded"]); self.assertFalse(one["critical"])
            radar.write(p/"2026-11-29"/"health.json",one)
            two=weekly_health(p,"2026-12-06",{"claude":("unknown","none"),"chatgpt":("ok","done")})
            self.assertTrue(two["critical"]); self.assertEqual(two["stages"]["claude"]["missed_weeks"],2)
            radar.write(p/"2026-12-06"/"health.json",two)
            three=weekly_health(p,"2026-12-13",{"claude":("ok","done"),"chatgpt":("ok","done")})
            self.assertFalse(three["degraded"])
    def test_partial_is_received_not_a_missed_week(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            radar.write(p/"2026-12-06"/"health.json",{"stages":{"chatgpt":{"status":"missing","missed_weeks":1}}})
            partial=weekly_health(p,"2026-12-13",{"chatgpt":("partial","Findings saved")})
            self.assertEqual(partial["stages"]["chatgpt"]["missed_weeks"],0)
            self.assertFalse(partial["critical"]);self.assertTrue(partial["degraded"])
            # Replay a historical record carrying the old false critical streak.
            radar.write(p/"2026-12-13"/"health.json",{"stages":{"chatgpt":{"status":"partial","missed_weeks":2}}})
            another=weekly_health(p,"2026-12-20",{"chatgpt":("partial","Findings saved")})
            self.assertEqual(another["stages"]["chatgpt"]["missed_weeks"],0)
            self.assertFalse(another["critical"])
            missing=weekly_health(p,"2026-12-20",{"chatgpt":("missing","No handoff")})
            self.assertEqual(missing["stages"]["chatgpt"]["missed_weeks"],1)
            self.assertFalse(missing["critical"])
            radar.write(p/"2026-12-20"/"health.json",missing)
            missing2=weekly_health(p,"2026-12-27",{"chatgpt":("missing","No handoff")})
            self.assertTrue(missing2["critical"])
    def test_raw_and_review_labels(self):
        e={"institution":"ISTAT","date":"2026-12-01","title":"GDP","url":"https://istat.it/","evidence":"calendar","certainty":"confirmed"}
        rows=full_rows({"events":[e]},None,False,lambda u,n:True)
        self.assertEqual(rows[0]["selected"],"No"); self.assertIn("non verificato",rows[0]["status"])
        rows=full_rows({"events":[e]},{"events":[e]},False,lambda u,n:True)
        self.assertEqual(len(rows),1); self.assertIn("audit indipendente assente",rows[0]["status"])
    def test_csv_safe(self):
        self.assertEqual(cell("=1+1"),"'=1+1")
    def test_calendar_only_retained(self):
        e={"institution":"ISTAT","date":"2026-12-01","title":"Business survey","url":"https://istat.it/","evidence":"calendar","certainty":"confirmed","relevance":"calendar_only"}
        rows=full_rows({"mode":"live","events":[]},{"events":[e]},True,lambda u,n:True)
        self.assertEqual(rows[0]["selected"],"No")
        self.assertIn("outlook.office.com",rows[0]["outlook"])
        self.assertIn("calendar.google.com",rows[0]["google"])
    def test_candidate_link_warns(self):
        e={"institution":"ISTAT","date":"2026-12-01","title":"Business survey","url":"https://istat.it/"}
        row=full_rows({"mode":"live","events":[e]},None,False,lambda u,n:True)[0]
        self.assertIn("Da%20verificare",row["outlook"])
