"""Render the most recent delivered real edition without SMTP or production writes."""
from html.parser import HTMLParser
import datetime as dt
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from openpyxl import load_workbook
from src import radar
from src.common import ROOT,TZ,load,defer_delivery

class Links(HTMLParser):
    def __init__(self): super().__init__(); self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a" and dict(attrs).get("href"): self.hrefs.append(dict(attrs)["href"])

def main():
    dates=[]
    for p in (ROOT/"data").glob("????-??-??"):
        try:
            if load(p/"delivery.json").get("status")=="sent" and load(p/"collection.json").get("mode")=="live":
                dates.append(dt.date.fromisoformat(p.name))
        except (OSError,ValueError,TypeError): continue
    if not dates: print("No delivered live edition for preview"); return
    date=max(dates)
    receipt=ROOT/"data"/str(date)/"delivery.json"
    before=receipt.read_bytes()
    raw,review,health,audited=radar.prepare(date,persist=False)
    if review is None: raise ValueError("Live review not available for preview")
    ready=radar.handoffs_ready(health,audited)
    hypothetical=dt.datetime.combine(date,dt.time(22,34),tzinfo=TZ)
    deferred=defer_delivery(hypothetical,date,ready,prefer_audit=True)
    findings=health.get("findings",{})
    if findings.get("status") in ("partial","complete") and health["stages"]["claude"]["status"]=="ok":
        assert ready and not deferred
        assert health["stages"]["chatgpt"]["missed_weeks"]==0
        if all(v["missed_weeks"]==0 for v in health["stages"].values()): assert not health["critical"]
    print(f"REPLAY {date} 22:34: Claude={health['stages']['claude']['status']}; ChatGPT={health['stages']['chatgpt']['status']}; early_ready={ready}; deferred={deferred}; critical={health['critical']}; missed_ChatGPT={health['stages']['chatgpt']['missed_weeks']}")
    out,title=radar.render(raw,review,health,audited,publish_links=False)
    links=Links();links.feed((out/"report.html").read_text())
    google=[u for u in links.hrefs if urlsplit(u).hostname=="calendar.google.com"]
    outlook=[u for u in links.hrefs if urlsplit(u).hostname=="outlook.office.com"]
    for u in google:
        p=parse_qs(urlsplit(u).query); a,b=p["dates"][0].split("/")
        assert (dt.datetime.strptime(b,"%Y%m%d")-dt.datetime.strptime(a,"%Y%m%d")).days==1
    assert len(google)==len(outlook)
    manifest=load(out/"digest-events.json")
    if manifest["events"] and not google: raise ValueError("Selected events but no calendar links")
    msg=radar.build_message(out,"[PREVIEW — NON INVIATO] "+title,{"SMTP_USER":"preview@example.invalid","NOTIFY_TO":"preview@example.invalid"})
    (out/"email-preview.eml").write_bytes(msg.as_bytes())
    attachments=[p.get_filename() for p in msg.iter_attachments()]
    w=load_workbook(out/"full-calendar.xlsx")
    assert w["Calendario"].freeze_panes=="C2"
    assert w["Calendario"].max_row>=len(manifest["events"])+1
    assert "calendario-completo.xlsx" in attachments
    rows=w["Calendario"].max_row-1
    w.close()
    assert receipt.read_bytes()==before
    print(f"PREVIEW {date}: {len(manifest['events'])} selected; {len(google)} Google Calendar links; {len(outlook)} Outlook links; {rows} Excel rows; freeze C2; {attachments}; receipt unchanged; no SMTP")
if __name__=="__main__": main()
