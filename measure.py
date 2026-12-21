from collections import Counter
from sync_jobs import gather,coverage
from radar.core import key
from radar import indonesia
from unittest.mock import patch
import re,time,traceback
start=time.monotonic()
prior={name:dict(source=name,status='policy',retryAt='2099-01-01T00:00:00+00:00') for name in ("LinkedIn","JobStreet","Kalibrr","YubHub","Glints","Jobs Every Hour")}
errors=Counter()
def monitor(fn):
    def wrapped(name,row,*args):
        try:
            return fn(name,row,*args)
        except Exception as err:
            errors[name,fn.__name__,traceback.extract_tb(err.__traceback__)[-1].lineno,type(err).__name__]+=1
            raise
    return wrapped
with patch.object(indonesia,"detail",monitor(indonesia.detail)),patch.object(indonesia,"identity",monitor(indonesia.identity)):
    results=gather([],0,prior,False)
rows=[r for jobs,_ in results for r in jobs]
statuses=[s for _,s in results]
report=coverage(rows,statuses,[])
for s in statuses:
    print("SAMPLE source",{k:s[k] for k in ("source","status","http","stage","checked","discovered","unrecognized","found","estimatedUnique","exclusive","categories","experience") if k in s})
for k,v in report.items():print("SAMPLE",k,v)
print("SAMPLE cities",{c:len({key(j) for j in rows if re.search(c,j["location"],re.I)}) for c in ("Jakarta","Bandung","Medan","Surabaya","Tangerang","Semarang","Bekasi","Yogyakarta")})
print("SAMPLE bank employer",Counter(j["category"] for j in {key(j):j for j in rows}.values() if re.search(r"\bbank\b|\b(?:bca|bni|bri|danamon|mandiri|hsbc|cimb niaga|uob|ocbc|maybank|permata bank|bsi|bjb)\b",j["company"],re.I)))
print("SAMPLE errors",errors,"seconds",round(time.monotonic(),1))
