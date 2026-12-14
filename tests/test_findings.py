import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import radar
from src.audit import blob_sha
from src.findings import integrate
from src.digest import key
from openpyxl import load_workbook

class FindingsTests(unittest.TestCase):
    def setUp(self):
        self.raw={"schema":1,"mode":"live","run_date":"2026-12-13","sources":[{"institution":"ISTAT","status":"candidates_only"}],"events":[]}
        self.e={"institution":"ISTAT","title":"Employment","date":"2026-12-15","url":"https://www.istat.it/","relevance":"high","certainty":"confirmed","why":"Labour market","evidence":"Official calendar"}
        self.c={"institution":"ISTAT","status":"checked","note":"Official calendar consulted"}
        self.review={"schema":1,"mode":"live","run_date":self.raw["run_date"],"collection_sha256":radar.digest(self.raw),"coverage":[self.c],"events":[self.e]}
    def record(self,p,events):
        return {"schema":1,"run_date":self.raw["run_date"],"collection_blob_sha":blob_sha(p),"status":"partial","summary":"Checked dates","limitations":"Other sources pending","coverage":[self.c],"events":events,"changes":[]}
    def test_partial_integrated_and_corroborated(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"collection.json";radar.write(p,self.raw)
            new={**self.e,"title":"Wages"}
            merged,meta=integrate(self.raw,self.review,self.record(p,[self.e,new]),p)
            self.assertEqual(len(merged["events"]),2)
            self.assertEqual(meta["verified_keys"],[list(key(self.e))])
            self.assertEqual(len(self.review["events"]),1)
    def test_partial_handoff_releases_delivery_before_deadline(self):
        import datetime as dt
        from src.common import TZ,defer_delivery
        with tempfile.TemporaryDirectory() as d,patch.object(radar,"ROOT",Path(d)):
            date=dt.date.fromisoformat(self.raw["run_date"])
            folder=Path(d)/"data"/str(date)
            p=folder/"collection.json";radar.write(p,self.raw)
            radar.write(folder/"audit-findings.json",self.record(p,[self.e]))
            with patch("src.handoff.find_review",return_value=(self.review,"ok","Validated Claude data",self.review,"exact")):
                raw,review,health,audited=radar.prepare(date,persist=False)
            self.assertFalse(audited)
            self.assertEqual(health["stages"]["chatgpt"]["status"],"partial")
            self.assertTrue(radar.handoffs_ready(health,audited))
            now=dt.datetime.combine(date,dt.time(22,34),tzinfo=TZ)
            self.assertFalse(defer_delivery(now,date,radar.handoffs_ready(health,audited),prefer_audit=True))
            self.assertFalse(health["critical"])
            self.assertTrue(health["degraded"])
            out,title=radar.render(raw,review,health,audited,publish_links=False)
            self.assertTrue(title.startswith("[PARZIALE]"))
            self.assertFalse((folder/"delivery.json").exists())
            for stage in ("claude","python","chatgpt"):
                bad={**health,"stages":{**health["stages"],stage:{"status":"invalid"}}}
                self.assertFalse(radar.handoffs_ready(bad))
                self.assertTrue(defer_delivery(now,date,radar.handoffs_ready(bad),prefer_audit=True))
            self.assertFalse(radar.handoffs_ready({**health,"findings":{}}))
            self.assertTrue(radar.handoffs_ready(None,True))
    def test_invalid_findings_do_not_release_early_delivery(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d,patch.object(radar,"ROOT",Path(d)):
            date=dt.date.fromisoformat(self.raw["run_date"])
            folder=Path(d)/"data"/str(date)
            p=folder/"collection.json";radar.write(p,self.raw)
            bad=self.record(p,[self.e]);bad["collection_blob_sha"]="wrong"
            radar.write(folder/"audit-findings.json",bad)
            with patch("src.handoff.find_review",return_value=(self.review,"ok","Validated Claude data",self.review,"exact")):
                _,_,health,audited=radar.prepare(date,persist=False)
            self.assertEqual(health["stages"]["chatgpt"]["status"],"invalid")
            self.assertFalse(radar.handoffs_ready(health,audited))
    def test_conflicting_dates_not_importable(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"collection.json";radar.write(p,self.raw)
            new={**self.e,"date":"2026-12-16"}
            merged,meta=integrate(self.raw,self.review,self.record(p,[new]),p)
            self.assertEqual(len(meta["blocked_keys"]),2)
            self.assertTrue(all(e["certainty"]=="tentative" for e in merged["events"]))
    def test_invalid_binding(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"collection.json";radar.write(p,self.raw)
            r=self.record(p,[self.e]);r["collection_blob_sha"]="wrong"
            with self.assertRaises(ValueError):integrate(self.raw,self.review,r,p)
    def test_single_review_email_ics_and_excel(self):
        with tempfile.TemporaryDirectory() as d,patch.object(radar,"ROOT",Path(d)):
            out,title=radar.render(self.raw,self.review,audited=False,publish_links=True)
            page=(out/"report.html").read_text()
            self.assertIn(">Google Calendar</a>",page);self.assertIn(">Outlook</a>",page)
            self.assertIn("Aggiungi (da verificare)",page);self.assertIn(">.ics</a>",page)
            self.assertIn("[Da verificare]",(out/"calendar.ics").read_text())
            msg=radar.build_message(out,title,{"SMTP_USER":"test@example.invalid","NOTIFY_TO":"test@example.invalid"})
            self.assertIn("appuntamenti-selezionati-da-verificare.ics",[p.get_filename() for p in msg.iter_attachments()])
            w=load_workbook(out/"full-calendar.xlsx");self.assertEqual(w["Calendario"].freeze_panes,"C2");w.close()
    def test_conflict_blocks_links(self):
        with tempfile.TemporaryDirectory() as d,patch.object(radar,"ROOT",Path(d)):
            p=Path(d)/"collection.json";radar.write(p,self.raw)
            merged,meta=integrate(self.raw,self.review,self.record(p,[{**self.e,"date":"2026-12-16"}]),p)
            health={"critical":False,"degraded":True,"stages":{},"findings":meta}
            out,_=radar.render(self.raw,merged,health=health)
            self.assertNotIn(">Google Calendar</a>",(out/"report.html").read_text())
            self.assertNotIn("BEGIN:VEVENT",(out/"calendar.ics").read_text())
