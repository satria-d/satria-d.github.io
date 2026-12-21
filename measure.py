"""Check the documented read-only local jobs API using public queries only."""
from radar.published import Published
from radar.http_client import Client, FetchError
import re,json

def shape(obj,depth=0):
    if depth<3 and isinstance(obj,dict):
        return {k:shape(v,depth+1) for k,v in obj.items() if re.fullmatch("[a-zA-Z_]{1,32}",k) and k not in ("similar","related")}
    if depth<3 and isinstance(obj,list) and obj:
        return [len(obj),shape(obj[0],depth+1)]
    return type(obj).__name__
def read(tool,**arguments):
    result=client.request("tools/call",dict(name=tool,arguments=arguments))
    if result.get("structuredContent"):
        return result["structuredContent"]
    text=result["content"][0]["text"]
    try:return json.loads(text)
    except ValueError:
        print('SAMPLE text shape', len(text),len(re.findall('https://fungsi.id/',text)),len(text.splitlines()))
        return {}
try:
    client=Published(Client(3),"https://api.fungsi.id/mcp")
    seen=False
    for q in ("actuarial","aktuaris","actuary","underwriting","insurance","management trainee","officer development","credit analyst","treasury","banking"):
        result=read("search_jobs",query=q)
        rows=next((v for v in result.values() if isinstance(v,list)),[]) if isinstance(result,dict) else result
        print("SAMPLE",q,len(rows),str(shape(result))[:530] if not seen else "")
        if not seen and rows and re.fullmatch(r"[\w-]{1,220}",rows[0].get("slug","")):
            detail=read("get_job",slug=rows[0]["slug"])
            print("SAMPLE detail",str(shape(detail))[:1000])
            seen=True
except FetchError as err:print("SAMPLE",err.state,err.reason,err.code)
except Exception as err:print("SAMPLE",type(err).__name__)
