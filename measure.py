"""Public format checks only. No job contents, credentials, history or writes."""
import re
from radar.http_client import Client, FetchError

def shape(obj, level=0):
    if level < 3 and isinstance(obj, dict):
        return {k:shape(v, level+1) for k,v in obj.items() if re.fullmatch("[a-zA-Z_]{1,32}",k)}
    if level < 3 and isinstance(obj,list) and obj:
        return [len(obj),shape(obj[0],level+1)]
    return type(obj).__name__

def inspect():
    client=Client(4)
    for query in ("actuarial&city=jakarta","bank&country=Indonesia","actuarial&country=ID","treasury&city=jakarta"):
        try:
            data=client.for_feed('https://api.yubhub.co/search?q='+query+'&perPage=50').json()["data"]
            items=data['jobs']
            print("SAMPLE",query,len(items),data['count'],[k for k,v in data['filters'].items() if v],sum(bool(re.search(r'\b(?:indonesia|jakarta|bandung)\b',str(i),re.I)) for i in items))
            if items:
                print("SAMPLE schema",str(shape(items[0]))[:1200])
        except FetchError as err:
            print("SAMPLE Yub",err.state,err.code)
            break
        except Exception:
            print("SAMPLE Yub unknown")
            break
inspect()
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
