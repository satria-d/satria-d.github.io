"""One-shot comparison with PR's original matcher on the exact same public responses."""
from radar import feeds, collect
from radar.core import eligible_location, key, valid_job, today
from radar.http_client import Client,FetchError
import old_matcher
from collections import Counter
from defusedxml import ElementTree

baseline=[]
current=[]
client=Client()
for idx,(slug,company) in enumerate(feeds.LEVER):
    try:
        payload=client.for_feed("https://api.lever.co/v0/postings/"+slug+"?mode=json").json()
        if not isinstance(payload,list):raise ValueError
        relevant=[]
        legacy=[]
        bad=0
        local=0
        for post in payload:
            try:
                cat=post.get("categories") or {}
                loc=" / ".join(cat.get("allLocations") or []) or cat.get("location","")
                local+=int(eligible_location(loc) or post.get("country")=="ID")
                job=collect.feed_job(post,slug,company,False)
                if valid_job(job):relevant.append(job)
                if idx<2:
                    compare=dict(post,country=None)
                    normal=collect.match
                    try:
                        collect.match=old_matcher.match
                        prior=collect.feed_job(compare,slug,company,False)
                    finally:collect.match=normal
                    if valid_job(prior):legacy.append(prior)
            except Exception:bad+=1
        baseline+=legacy
        current+=relevant
        print("SAMPLE",slug,len(payload),local,len(relevant),len(legacy),bad)
    except FetchError as err:
        print("SAMPLE",slug,err.state,err.code)
        if err.state in ('rate_limited','blocked','policy') or err.wait or client.robots is None:break
    except Exception:
        print("SAMPLE",slug,"invalid")
orig=Client.for_feed
def with_schema(self,url):
    result=orig(self,url)
    if url in feeds.RSS.values():
        records=ElementTree.fromstring(result.text,forbid_dtd=True).findall('./channel/item')
        fields=['title','region','location','candidate_required_location','company','company_name','companyName','creator','pubDate']
        print("SAMPLE rss",len(records),{k:sum(any(n.tag.split('}')[-1]==k for n in item) for item in records) for k in fields},sum(': ' in str(item.findtext('title')) for item in records))
    return result
Client.for_feed=with_schema
for name in feeds.REMOTE:
    try:
        jobs,status=feeds.collect_remote(name,[])
        print("SAMPLE",name,status["status"],status.get("http"),status['checked'],len(jobs))
        current+=jobs
    except Exception:
        print("SAMPLE",name,"invalid")
for name,jobs in [('prior',baseline),('next',current)]:
    print("SAMPLE",name,len(jobs),len({j['url'] for j in jobs}),len({key(j) for j in jobs}),sum(bool(j.get('postedAt')) for j in jobs),sum("jakarta" in j["location"].lower() for j in jobs),sum("bandung" in j["location"].lower() for j in jobs),Counter(j["category"] for j in jobs),Counter(j.get('experienceEvidence') for j in jobs))
