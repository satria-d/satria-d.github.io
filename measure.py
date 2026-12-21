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
        print("SAMPLE text",len(text),len(text.splitlines()),len(re.findall("https://lokr.id/job-opening/",text)),[w for w in ("judul","posisi","perusahaan","lokasi","tanggal","diposting","link","syarat","persyaratan","deskripsi","https://","jakarta","fresh graduate") if w in text.lower()])
        return re.findall("https://lokr.id/job-opening/([a-zA-Z0-9-]+)",text)
try:
    client=Published(Client(4),"https://lokr.id/mcp")
    tools={t["name"]:t["inputSchema"]["properties"] for t in client.request("tools/list",{})["tools"] if t["name"] in ("cari_lowongan","detail_lowongan")}
    print("SAMPLE params",{k:list(v.keys()) for k,v in tools.items()})
    key=next(k for k in tools["cari_lowongan"] if k in ("q","query","posisi","kata_kunci","pencarian","keyword"))
    results=read("cari_lowongan",**{key:"actuarial"})
    print("SAMPLE search",str(shape(results))[:1000])
    if isinstance(results,dict):results=next((v for v in results.values() if isinstance(v,list)),[])
    if results:
        slug=results[0] if isinstance(results[0],str) else next((v.split("/job-opening/")[-1] for k,v in results[0].items() if isinstance(v,str) and (k=="slug" or v.startswith("https://lokr.id/job-opening/"))),"")
        arg=next(k for k in tools["detail_lowongan"] if k in ("slug","url","link","lowongan","slug_or_url","slug_atau_url"))
        from urllib.parse import urlsplit
        u=urlsplit(results[0]["url"])
        print("SAMPLE url",u.hostname=="lokr.id",[len(v) for v in u.path.split("/")],u.path.startswith("/job-opening/"),"?" in results[0]["url"],[w for w in ("lalu","hari","jam","menit","2026","kemarin","minggu","bulan") if w in results[0]["diposting"]])
        if u.hostname=="lokr.id":
            detail=read("detail_lowongan",**{arg:results[0]["url"]})
            print("SAMPLE detail",str(shape(detail))[:1000])
except FetchError as err:print("SAMPLE",err.state,err.reason,err.code)
except Exception as err:print("SAMPLE",type(err).__name__)
