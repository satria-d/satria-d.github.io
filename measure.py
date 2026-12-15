"""Public format checks only. No job contents, credentials, history or writes."""
import re
from bs4 import BeautifulSoup
from radar.http_client import Client, FetchError

def shape(obj, level=0):
    if level < 3 and isinstance(obj, dict):
        return {k:shape(v, level+1) for k,v in obj.items() if re.fullmatch("[a-zA-Z_]{1,32}",k)}
    if level < 3 and isinstance(obj,list) and obj:
        return [len(obj),shape(obj[0],level+1)]
    return type(obj).__name__

def inspect(source, url):
    try:
        response = Client(4).for_feed(url)
        if source == 'APAC':
            soup=BeautifulSoup(response.text,'html.parser')
            links=soup.select('a[href*="/en/jobs/"]')
            print("SAMPLE",source,len(links),len(soup.select('a[href*="/page/"]')))
            if links:
                print("SAMPLE containers",[(p.name,len(p.select('a[href*="/en/jobs/"]')),bool(re.search(r'\b[A-Z]{2}-[A-Z]',p.get_text()))) for p in list(links[0].parents)[:6]])
        else:
            print("SAMPLE",source,str(shape(response.json()))[:1200])
    except FetchError as err:
        print("SAMPLE",source,err.state,err.code)
    except Exception:
        print("SAMPLE",source,"unknown format")

inspect("YubHub","https://api.yubhub.co/search?q=actuarial&country=ID&perPage=20")
inspect("APAC","https://apac.bnpparibas/en/work-with-us/apply-now/our-opportunities/")
