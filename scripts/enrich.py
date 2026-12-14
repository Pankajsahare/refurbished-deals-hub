import re
def enrich(p):
    name=p["name"]
    ram=re.search(r"(\d+)\s*GB\s*RAM",name,re.I)
    ssd=re.search(r"(\d+)\s*(GB|TB)\s*SSD",name,re.I)
    p["ram_gb"]=int(ram.group(1)) if ram else None
    p["ssd_gb"]=int(ssd.group(1))*(1024 if ssd.group(2).upper()=="TB" else 1) if ssd else None
    p["deal_score"]=None
    return p
