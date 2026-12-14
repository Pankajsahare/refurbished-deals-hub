import json, time, urllib.request, urllib.robotparser, sys
from pathlib import Path
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from sources.adapters import parse_catalog
from scripts.enrich import enrich
AGENT="SahareDealsBot/1.0 (+https://advisor4u.in)"
def read(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":AGENT})
    with urllib.request.urlopen(req,timeout=20) as r:
        if r.geturl()!=url:
            raise ValueError("Unexpected redirect")
        data=r.read(limit+1)
        if len(data)>limit:
            raise ValueError("Response too large")
        return data.decode("utf-8",errors="replace")
def collect(s):
    url=s["feed"]
    from urllib.parse import urlsplit
    if urlsplit(url).hostname!=s["host"] or urlsplit(url).scheme!="https":
        raise ValueError("Invalid source")
    robot=urllib.robotparser.RobotFileParser()
    robot.parse(read("https://"+s["host"]+"/robots.txt",500000).splitlines())
    if not robot.can_fetch(AGENT,url):
        raise ValueError("Robots policy denies source")
    time.sleep(max(2,robot.crawl_delay(AGENT) or 0))
    return parse_catalog(read(url,8000000),s["host"],url)
def main():
    path=ROOT/"data/deals.json"
    old=json.loads(path.read_text())
    now=datetime.now(timezone.utc).isoformat()
    products,status=[],[]
    for s in json.loads((ROOT/"sources.json").read_text()):
        if not s["enabled"] or s["permission"]!="approved":
            status.append({"store":s["host"],"status":"pending approval"})
            continue
        try:
            rows=collect(s)
            products.extend(enrich(dict(p,observed_at=now)) for p in rows)
            status.append({"store":s["host"],"status":"ok","count":len(rows)})
        except Exception as e:
            products.extend(dict(p,stale=True) for p in old["products"] if p["store"]==s["host"])
            status.append({"store":s["host"],"status":"error","error":type(e).__name__})
        time.sleep(2)
    products=sorted({p["id"]:p for p in products}.values(),key=lambda p:(p.get("stale",False),p["price"]))
    path.write_text(json.dumps({"updated":now,"products":products,"sources":status},ensure_ascii=False,indent=2)+"\n")
    hp=ROOT/"data/history.json"
    history=json.loads(hp.read_text()) if hp.exists() else {}
    cutoff=(datetime.now(timezone.utc)-timedelta(days=90)).isoformat()
    for p in products:
        if not p.get("stale"):
            entries=history.setdefault(p["id"],[])
            if not entries or entries[-1]["price"]!=p["price"]:
                entries.append({"at":now,"price":p["price"]})
    history={k:[v for v in values if v["at"]>=cutoff] for k,values in history.items()}
    hp.write_text(json.dumps({k:v for k,v in history.items() if v},indent=2)+"\n")
if __name__=="__main__":
    main()
