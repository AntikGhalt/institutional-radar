"""Check a watchdog recovery marker against the exact current live edition."""
import datetime as dt
import sys
from src.common import ROOT,TZ,load,scheduled_run_date
from src.validation import validate_collection

def validate_request(directory,date,now):
    if scheduled_run_date("finalize",now.date())!=date or now<dt.datetime.combine(date,dt.time(23,30),tzinfo=TZ):
        raise ValueError("Recovery is only for the current edition after the deadline")
    record=load(directory/"recovery-request.json")
    if not isinstance(record,dict) or set(record)!={"schema","run_date","reason"} or type(record["schema"]) is not int or record["schema"]!=1 or record["run_date"]!=str(date) or not isinstance(record["reason"],str) or not record["reason"].strip() or len(record["reason"])>500:
        raise ValueError("Invalid recovery request")
    raw=validate_collection(load(directory/"collection.json"),date)
    if raw["mode"]!="live": raise ValueError("Recovery requires a live collection")
    # A receipt may have appeared since the watchdog's check. The finalizer retains
    # the normal reservation guard, and must never retry an ambiguous attempt.
    if (directory/"delivery.json").exists() and load(directory/"delivery.json").get("status")!="sent":
        raise ValueError("Existing ambiguous or active receipt; inspect manually")

if __name__=="__main__":
    d=dt.date.fromisoformat(sys.argv[1])
    validate_request(ROOT/"data"/str(d),d,dt.datetime.now(TZ))
