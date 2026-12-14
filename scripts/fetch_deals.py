import json, time, urllib.request, urllib.parse, urllib.robotparser
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
ROOT = Path(__file__).resolve().parents[1]
AGENT = "SahareDealsBot/1.0 (+https://advisor4u.in)"
def read(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read(8_000_000))
def collect(s):
    url = s["feed"]
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != s["host"]:
        raise ValueError("Invalid feed host")
    robot = urllib.robotparser.RobotFileParser("https://" + s["host"] + "/robots.txt")
    robot.read()
    if not robot.can_fetch(AGENT, url):
        raise ValueError("Robots policy denies feed")
    if s["format"] != "shopify":
        raise ValueError("Unsupported feed format")
    products = []
    for p in read(url).get("products", []):
        for v in p.get("variants", []):
            price = Decimal(str(v.get("price", "0")))
            if not price.is_finite() or price <= 0 or v.get("available") is not True:
                continue
            products.append({"id":s["host"]+":"+str(v["id"]), "store":s["host"], "name":str(p["title"])+" / "+str(v.get("title","")), "price":float(price), "brand":str(p.get("vendor","")), "url":"https://"+s["host"]+"/products/"+urllib.parse.quote(str(p["handle"]),safe="")+"?variant="+str(int(v["id"])), "available":True})
    return products
def main():
    path = ROOT / "data/deals.json"
    old = json.loads(path.read_text())
    products, status = [], []
    now = datetime.now(timezone.utc).isoformat()
    for s in json.loads((ROOT/"sources.json").read_text()):
        if not s["enabled"] or s["permission"] != "approved":
            status.append({"store":s["host"],"status":"pending approval"})
            continue
        try:
            batch = collect(s)
            products.extend(dict(p, observed_at=now) for p in batch)
            status.append({"store":s["host"],"status":"ok","count":len(batch)})
        except Exception as e:
            products.extend(dict(p, stale=True) for p in old["products"] if p["store"] == s["host"])
            status.append({"store":s["host"],"status":"error","error":type(e).__name__})
        time.sleep(2)
    result = {"updated":now,"products":sorted({p["id"]:p for p in products}.values(),key=lambda p:p["price"]), "sources":status}
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
if __name__ == "__main__":
    main()
