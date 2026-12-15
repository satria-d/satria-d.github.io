"""Aggregates only, no production inputs, no authentication, no retained vacancy content."""
from datetime import date
from collections import Counter
from radar.core import key, today, url_of
from sync_jobs import gather,coverage
prior={n:dict(source=n,status="policy" if n=="LinkedIn" else "blocked",retryAt="2099-01-01T00:00:00+00:00") for n in ("LinkedIn","BNP Paribas","JobStreet","Kalibrr","YubHub")}
import re
from radar.core import clean
from radar import collect
discovery=Counter()
ranker=collect.balanced
def instrument(candidates,labels):
    for url in candidates:
        text=labels.get(url,"")+" "+url
        for word in ("actuar","aktuar","underwrit","pricing","reserving","valuasi","valuation","/alm","treasury"):
            if word in text.lower():
                discovery[word]+=1
    return ranker(candidates,labels)
collect.balanced=instrument
from radar import published
from radar.core import sourced_date, finance_category
diagnostics=Counter()
evaluate=published.detail
def examine(row,data):
    diagnostics["detail"]+=1
    diagnostics["available"]+=int(bool(data.get("open")))
    diagnostics["iso"]+=int(bool(sourced_date(data.get("posted"))))
    group=finance_category(str(row.get("title")).lower(),str(data.get("text")).lower())
    if group:
        diagnostics[group]+=1
        if group=="Aktuaria":
            diagnostics["insurance open"]+=int(bool(data.get("open")))
    try:
        return evaluate(row,data)
    except Exception as e:
        diagnostics[type(e).__name__]+=1
        raise
published.detail=examine
results=gather([],0,prior,False)
print("SAMPLE diagnostics",dict(diagnostics))
print("SAMPLE hints",dict(discovery))
rows=[j for jobs,s in results for j in jobs if not j.get("closed") and (j.get("deadline") or "9999")>=today().isoformat()]
summary=coverage(rows,[s for jobs,s in results],[])
print("SAMPLE totals",summary)
for jobs,s in results:
    if s.get("cooldown"):continue
    current=[j for j in rows if j.get("source")==s["source"]]
    print("SAMPLE",s["source"],s['status'],s.get('http'),"discovered",s.get("discovered"),"unrecognized",s.get("unrecognized"),"checked",s.get("checked"),"eligible",len(current),"exclusive",s.get('exclusive'),"dates",sum(bool(j.get("postedAt")) for j in current),"categories",dict(Counter(j["category"] for j in current)),s.get("signals"))
for label,items in [("links",rows),("groups",list({key(j):j for j in rows}.values()))]:
    print("SAMPLE",label,dict(Counter(j["category"] for j in items)),dict(Counter(j["experienceEvidence"] for j in items)), "known",sum(bool(j.get("postedAt")) for j in items),"last7",sum(bool(j.get("postedAt")) and 0<=(today()-date.fromisoformat(j["postedAt"])).days<7 for j in items))
    print("SAMPLE",label,{c:sum(c in j["location"].lower() for j in items) for c in ("jakarta","bandung","semarang","surabaya","medan","tangerang","bekasi","bogor","remote")})

def legacy(job):
    company=re.sub(r"\b(pt|tbk|persero|ltd|limited)\b","",job["company"].lower())
    title=re.sub(r"\s*\((data analytics|banking operations|management trainee)\)\s*","",job["title"].lower())
    city=clean(job["location"]).lower()
    return "|".join(re.sub(r"[^a-z0-9]","",part) for part in (company,title,"jakarta" if "jakarta" in city else city))
print("SAMPLE previous group metric",len({legacy(j) for j in rows}))
print("SAMPLE by source",[(s['source'],s.get('estimatedUnique')) for jobs,s in results if not s.get('cooldown')])
print("SAMPLE bank employers",sum(bool(re.search(r'\bbank\b|\bBCA\b|Danamon|BNP Paribas',j['company'],re.I)) for j in items))
print("SAMPLE experience",dict(Counter((j['category'],j['experienceEvidence']) for j in items)))
