"""Aggregates only, no production inputs, no authentication, no retained vacancy content."""
from datetime import date
from collections import Counter
from radar.core import key, today, url_of
from sync_jobs import gather,coverage
prior={n:dict(source=n,status="policy" if n=="LinkedIn" else "blocked",retryAt="2099-01-01T00:00:00+00:00") for n in ("LinkedIn","BNP Paribas","JobStreet","Kalibrr")}
results=gather([],0,prior,False)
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
