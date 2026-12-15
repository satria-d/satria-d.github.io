"""Check new public connectors only. No history, user data, credentials, or stored rows."""
from concurrent.futures import ThreadPoolExecutor
from sync_jobs import collect_one,coverage
from radar.core import now, DOMESTIC
from radar import finance_feeds
from collections import Counter
import re
totals=Counter()
parse=finance_feeds.listing
def sample(source,row):
    if isinstance(row,dict) and DOMESTIC.search(str(row.get("location"))):
        totals[source]+=1
        if re.search("actuar|aktuar", str(row.get("title")),re.I):
            totals[source+" actuarial"]+=1
        if source=="YubHub" and row.get("experience_level") in ("Entry-level","entry","Junior","Entry","entry-level","junior","Entry Level","Internship","intern"):
            totals["entry"]+=1
    return parse(source,row)
finance_feeds.listing=sample
def collect(name):
    return collect_one((name,None),[],0,{},now())
with ThreadPoolExecutor(3) as pool:
    for rows,status in pool.map(collect,["BNP Paribas","Jobs Every Hour","YubHub"]):
        print("SAMPLE",status["source"],status["status"],status.get("http"),status.get("unrecognized"),status.get("discovered"),status.get("checked"),coverage(rows,[status],[]))

print("SAMPLE domestic",dict(totals))
