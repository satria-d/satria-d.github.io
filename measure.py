"""Single aggregate-only health probe of three owner-approved boards."""
from collections import Counter
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from radar.collect import BOARDS
from radar.http_client import Client,origin
from radar.core import now
from sync_jobs import collect_one,coverage
read=Client._read
totals=Counter()
def inspect(self,url,payload=None):
    r=read(self,url,payload)
    if urlsplit(url).path=="/robots.txt":
        totals["rules HTTP "+str(r.status_code)]+=1
    elif r.status_code!=200:
        totals["list HTTP "+str(r.status_code)]+=1
        totals["challenge header"]+=int(bool(r.headers.get("cf-mitigated")))
        totals["retry header"]+=int(bool(r.headers.get("Retry-After")))
    elif origin(url)=="www.kalibrr.id":
        soup=BeautifulSoup(r.text,"html.parser")
        totals['list pages']+=1
        for selector in ["h2 a[href*='/jobs/']","a[href*='/jobs/']","a[href$='/jobs']","h2","article","time[datetime]"]:
            totals[selector]+=len(soup.select(selector))
        for hint in ["open to fresh","entry level","entry-level","apply before","junior","actuar","underwrit","management trainee","credit analyst","indonesia"]:
            totals[hint]+=soup.get_text(" ",strip=True).lower().count(hint)
    return r
Client._read=inspect
for name in ("LinkedIn","JobStreet","Kalibrr"):
    totals.clear()
    jobs,status=collect_one((name,None),[],0,{},now())
    summary=coverage(jobs,[status],[])
    print("SAMPLE",name,status["status"],status.get("reason"),status.get('http'),status.get("stage"),status.get("checked"),status.get("discovered"),status.get("unrecognized"),summary["estimatedUnique"],summary["categories"],dict(totals))
