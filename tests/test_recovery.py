import datetime as dt
import tempfile,unittest
from pathlib import Path
from src.common import write,TZ
from src.recovery import validate_request

class RecoveryTests(unittest.TestCase):
    def test_only_current_live_after_deadline(self):
        day=dt.date(2026,12,13)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            write(p/"collection.json",{"schema":1,"run_date":str(day),"mode":"live","sources":[{"institution":"ISTAT"}],"events":[]})
            write(p/"recovery-request.json",{"schema":1,"run_date":str(day),"reason":"Missing delivery"})
            with self.assertRaises(ValueError):validate_request(p,day,dt.datetime(2026,12,13,22,0,tzinfo=TZ))
            validate_request(p,day,dt.datetime(2026,12,14,9,0,tzinfo=TZ))
            write(p/"delivery.json",{"status":"reserved"})
            with self.assertRaises(ValueError):validate_request(p,day,dt.datetime(2026,12,14,9,0,tzinfo=TZ))
            write(p/"delivery.json",{"status":"sent"})
            validate_request(p,day,dt.datetime(2026,12,14,9,0,tzinfo=TZ))
            with self.assertRaises(ValueError):validate_request(p,day,dt.datetime(2026,12,21,9,0,tzinfo=TZ))
