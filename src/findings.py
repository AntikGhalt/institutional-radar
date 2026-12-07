"""Independent, bounded research handoff; no PR edit, merge or blanket approval."""
from copy import deepcopy
from src.audit import blob_sha
from src.common import digest
from src.digest import key
from src.validation import validate_review

def integrate(raw,review,record,collection_path):
    required={"schema","run_date","collection_blob_sha","status","summary","limitations","coverage","events","changes"}
    if not isinstance(record,dict) or set(record)!=required or type(record["schema"]) is not int or record["schema"]!=1 or raw["mode"]!="live" or record["run_date"]!=raw["run_date"] or record["collection_blob_sha"]!=blob_sha(collection_path): raise ValueError("Invalid findings identity")
    if record["status"] not in ("complete","partial"): raise ValueError("Invalid findings status")
    if any(not isinstance(record[k],str) or not record[k].strip() or len(record[k])>8000 for k in ("summary","limitations")): raise ValueError("Missing findings evidence/limits")
    if not isinstance(record["coverage"],list) or not isinstance(record["events"],list) or not isinstance(record["changes"],list): raise ValueError("Invalid findings lists")
    names={s["institution"] for s in raw["sources"]}
    supplied=[c["institution"] for c in record["coverage"]]
    if len(set(supplied))!=len(supplied) or not set(supplied)<=names: raise ValueError("Invalid findings coverage")
    if not record["coverage"]: raise ValueError("No independent source work documented")
    own={"schema":1,"mode":"live","run_date":raw["run_date"],"collection_sha256":digest(raw),"coverage":record["coverage"]+[{"institution":n,"status":"partial","note":"Non verificata in questa ricerca indipendente."} for n in sorted(names-set(supplied))],"events":record["events"],"changes":record["changes"]}
    validate_review(raw,own)
    if any(e["institution"] not in supplied for e in own["events"]) or any(c["institution"] not in supplied for c in own["changes"]): raise ValueError("Findings require source coverage")
    result=deepcopy(review if review is not None else {**own,"events":[],"changes":[]})
    base={key(e):e for e in result["events"]}
    independent={key(e):e for e in own["events"]}
    corroborated=set()
    merged=deepcopy(base)
    for k,e in independent.items():
        if k not in base: merged[k]=deepcopy(e); continue
        old=base[k]
        both=old["certainty"]==e["certainty"]=="confirmed"
        # Disagreement never silently upgrades relevance or certainty.
        chosen=deepcopy(e)
        chosen["certainty"]="confirmed" if both else "tentative"
        ranks={"calendar_only":0,"medium":1,"high":2}
        chosen["relevance"]=min((old["relevance"],e["relevance"]),key=ranks.get)
        if both: corroborated.add(k)
        chosen["evidence"]=("Claude: "+old["evidence"]+" | ChatGPT: "+e["evidence"])[:3000]
        merged[k]=chosen
    conflicts=set()
    for k in base:
        for j in independent:
            if k!=j and (k[0],k[2])==(j[0],j[2]) and k not in independent and j not in base:
                conflicts.update((k,j))
    # Only matching explicit changes from both agents are treated as verified changes.
    def ck(c): return (key({"institution":c["institution"],"date":c["previous_date"],"title":c["title"]}),c["kind"],c["new_date"])
    left={ck(c):c for c in result.get("changes",[])}
    right={ck(c):c for c in own["changes"]}
    agreed=[deepcopy(right[k]) for k in sorted(left.keys()&right.keys())]
    blocked={k[0] for k in left.keys()|right.keys()}
    agreed_old={ck(c)[0] for c in agreed}
    for c in agreed:
        old=ck(c)[0]; merged.pop(old,None); corroborated.discard(old)
    for k in (blocked-agreed_old)|conflicts:
        if k in merged: merged[k]["certainty"]="tentative"
        corroborated.discard(k)
    coverage={c["institution"]:deepcopy(c) for c in result["coverage"]}
    for c in record["coverage"]:
        n=c["institution"]
        previous=coverage[n]
        if review is None: coverage[n]=deepcopy(c)
        else:
            state="checked" if "checked" in (previous["status"],c["status"]) else "partial" if "partial" in (previous["status"],c["status"]) else "unavailable"
            coverage[n]={"institution":n,"status":state,"note":("Claude: "+previous["note"]+" | ChatGPT: "+c["note"])[:3000]}
    result.update(events=[merged[k] for k in sorted(merged)],coverage=list(coverage.values()),changes=agreed)
    validate_review(raw,result)
    meta={"status":record["status"],"summary":record["summary"],"limitations":record["limitations"],"verified_keys":[list(k) for k in sorted(corroborated)],"blocked_keys":[list(k) for k in sorted(blocked|conflicts)],"agreed_changes":bool(agreed),"independent_events":len(independent)}
    return result,meta
