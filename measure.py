"""Inspect the published Jobs Every Hour read tools and Jobiba feed format only."""
from radar.http_client import Client,FetchError
import json,re

def inspect():
    c=Client(4)
    url="https://jobseveryhour.com/mcp"
    c.check_policy(url)
    for i,(method,params) in enumerate([
        ("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="RadarKarier",version="1.0"))),
        ("notifications/initialized",{}),("tools/list",{})]):
        message=dict(jsonrpc="2.0",method=method,params=params)
        if i!=1:message["id"]=i
        try:
            body=c.get(url,payload=message)
        except FetchError as e:
            if i==1 and e.code in (202,204):continue
            raise
        if i==1:continue
        response=json.loads(body.text.strip().split("data: ")[-1])
        if "error" in response:
            print("SAMPLE protocol",response["error"].get("code"))
            break
        print("SAMPLE handshake",i,bool(body.headers.get("Mcp-Session-Id")))
        if body.headers.get("Mcp-Session-Id"):break
        for tool in response["result"].get("tools",[]):
            if tool.get("name") in ("search_jobs","get_job"):
                print("SAMPLE tool",tool["name"],[k for k in tool['inputSchema']['properties'] if re.fullmatch("[a-zA-Z_]{1,24}",k)])
def jobiba():
    c=Client(4)
    for q in ("actuarial","actuary","pricing","underwriting","credit-analyst","treasury","graduate-program"):
        data=c.for_feed("https://jobiba.com/feeds/search/country-id/q-"+q+"/feed.json").json()
        rows=data["jobs"]
        print("SAMPLE jobiba",q,len(rows),[k for k in rows[0] if re.fullmatch("[a-zA-Z_]{1,24}",k)] if rows else [])
for func in [inspect,jobiba]:
    try:func()
    except FetchError as e:print("SAMPLE",func.__name__,e.state,e.code)
    except Exception as e:print("SAMPLE",func.__name__,type(e).__name__)
