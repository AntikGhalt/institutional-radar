"""Recovery gate: discover current-edition PRs, then run the same trusted validator."""
import datetime as dt
import os
from src.common import TZ, scheduled_run_date
from src.accept_review import api, check_pr, main

def run():
    repo=os.environ["GITHUB_REPOSITORY"]
    owner=os.environ["GITHUB_REPOSITORY_OWNER"]
    try:
        date=scheduled_run_date("finalize",dt.datetime.now(TZ).date())
    except ValueError:
        print("No current weekend edition to validate"); return
    matches=[]
    for pr in api(f"repos/{repo}/pulls?state=open&base=main&per_page=100"):
        if pr.get("draft") or pr.get("user",{}).get("login")!=owner: continue
        head=pr.get("head",{})
        if (head.get("repo") or {}).get("full_name")!=repo or not head.get("ref","").startswith("claude/"): continue
        number=int(pr["number"])
        endpoint=f"repos/{repo}/pulls/{number}"
        detail=api(endpoint)
        files=api(endpoint+"/files?per_page=2")
        if not any(f.get("filename")==f"data/{date}/review.json" for f in files): continue
        check_pr(detail,repo,owner,files)
        matches.append(number)
    if not matches:
        print("No pending data-only review for",date); return
    if len(matches)!=1:
        raise ValueError("Multiple pending reviews; resolve ambiguity before validation")
    os.environ["PR_NUMBER"]=str(matches[0])
    main()

if __name__=="__main__": run()
