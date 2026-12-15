"""Temporary aggregate diagnostics. No access to production files or credentials."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
import re
from bs4 import BeautifulSoup
from radar.collect import BOARDS, DETAIL
from radar.http_client import Client,FetchError,origin
from radar.core import canonical

def check(name):
    url=BOARDS[name][0]
    client=Client()
    phase="policy"
    try:
        client.check_policy(url)
        phase="list"
        page=client.get(url)
        soup=BeautifulSoup(page.text,"html.parser")
        links={}
        for el in soup.select("a[href]"):
            try:
                link=canonical(urljoin(page.url,el["href"]))
                if origin(link)==origin(url) and (DETAIL.search(link) or "/xendit/jobs/" in link):
                    links[link]=el
            except (ValueError,FetchError):pass
        count=len(links)
        signal=[len(soup.select(k)) for k in ('a[href]','h1','script[type="application/ld+json"]','iframe[src*="captcha"]','input[type="password"]')]
        print("SAMPLE",name,"HTML",len(page.text),"links",count,"signals",signal,"jobs",page.text.count("JobPosting"),"target",sum(bool(re.search("data analyst|trainee|risk|aktuar|actuar|credit analyst|business intelligence|officer development|analis",a.get_text(" "),re.I)) for a in links.values()))
        if count and not any(signal[3:]):
            phase="detail"
            item=client.get(next(iter(links)))
            s=BeautifulSoup(item.text,"html.parser")
            print("SAMPLE",name,"detail",len(item.text),"posting",item.text.count("JobPosting"),"headings",len(s.select("h1")),"sections",[len(s.select(k)) for k in ('[itemprop="description"]','.jobdescription','.job-description','.job__description','.content-intro','.job-title','.jobTitle','[data-automation="jobAdDetails"]','.description')])
    except FetchError as err:
        print("SAMPLE",name,phase,err.state,err.code,round(err.wait))
    except Exception:
        print("SAMPLE",name,phase,"invalid")
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(check,list(BOARDS)[:9]))
