"""One-time read-only validation. Aggregate schema, availability and matches only."""
from collections import Counter
from datetime import date
import json
from bs4 import BeautifulSoup
from radar import collect
from radar.core import key,today,url_of
from sync_jobs import gather

schema=Counter()
original=collect.parse_detail
def validate(url,html,existing,**kw):
    name=kw["board"]
    parsed=original(url,html,existing,**kw)
    if parsed:
        schema[name,"valid"]+=1
    else:
        soup=BeautifulSoup(html,"html.parser")
        schema[name,"no_record"]+=1
        for selector in ["h1",".job__location",".job__description","[class*=location]","script[type='application/ld+json']"]:
            if soup.select_one(selector): schema[name,selector]+=1
        for tag in soup.select('script[type="application/ld+json"]'):
            try:
                for item in collect.nodes(json.loads(tag.string)):
                    for k in ("title","url","description","hiringOrganization","jobLocation","datePosted","validThrough"):
                        if item.get(k):schema[name,k]+=1
            except Exception: pass
    return parsed
collect.parse_detail=validate
prior={name:{"source":name,"status":"blocked","retryAt":"2026-12-18T00:00:00+00:00"} for name in ("JobStreet","Kalibrr","LinkedIn","BNP Paribas")}
jobs=[]
for rows,status in gather([],0,prior,False):
    records=[r for r in rows if not r.get("closed") and (r.get("deadline") or "9999")>=today().isoformat()]
    name=status['source']
    print("SAMPLE",name,status['status'],status.get("http"),"skip",bool(status.get("cooldown")),"links",status.get("discovered"),"checked",status["checked"],"active",len(records),"cities J/B",*[sum(c in r["location"].lower() for r in records) for c in ["jakarta","bandung"]],"dates",sum(bool(r.get("postedAt")) for r in records),"categories",dict(Counter(r["category"] for r in records)),status.get("signals"))
    jobs.extend(records)
for name in collect.BOARDS:
    print("SAMPLE schema",name,{k:n for (s,k),n in schema.items() if s==name})
print("SAMPLE totals",len(jobs),len({url_of(r) for r in jobs}),len({key(r) for r in jobs}),dict(Counter(r["category"] for r in jobs)),dict(Counter(r.get("experienceEvidence") for r in jobs)),sum(bool(r.get("postedAt")) for r in jobs),sum(bool(r.get("postedAt")) and 0<=(today()-date.fromisoformat(r["postedAt"])).days<7 for r in jobs))
