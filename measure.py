"""Inspect the published Jobs Every Hour read tools and Jobiba feed format only."""

from radar.http_client import Client, FetchError
import json, re


def inspect():
    c = Client(4)
    url = "https://jobseveryhour.com/mcp"
    c.check_policy(url)
    for i, (method, params) in enumerate(
        [
            (
                "initialize",
                dict(
                    protocolVersion="2025-06-18",
                    capabilities={},
                    clientInfo=dict(name="RadarKarier", version="1.0"),
                ),
            ),
            ("notifications/initialized", {}),
            ("tools/list", {}),
            *[
                (
                    "tools/call",
                    dict(name="search_jobs", arguments=dict(query=q, limit=20)),
                )
                for q in [
                    "actuarial Jakarta",
                    "pricing Jakarta",
                    "actuarial Indonesia",
                    "treasury Jakarta",
                    "credit analyst Indonesia",
                ]
            ],
            (
                "tools/call",
                dict(
                    name="get_job",
                    arguments=dict(job="pricing-strategy-specialist-manulife"),
                ),
            ),
        ]
    ):
        message = dict(jsonrpc="2.0", method=method, params=params)
        if i != 1:
            message["id"] = i
        try:
            body = c.get(url, payload=message)
        except FetchError as e:
            if i == 1 and e.code in (202, 204):
                continue
            raise
        if i == 1:
            continue
        response = json.loads(body.text.strip().split("data: ")[-1])
        if "error" in response:
            print("SAMPLE protocol", response["error"].get("code"))
            break
        print("SAMPLE handshake", i, bool(body.headers.get("Mcp-Session-Id")))
        if body.headers.get("Mcp-Session-Id"):
            break
        for tool in response["result"].get("tools", []):
            if tool.get("name") in ("search_jobs", "get_job"):
                print(
                    "SAMPLE tool",
                    tool["name"],
                    [
                        k
                        for k in tool["inputSchema"]["properties"]
                        if re.fullmatch("[a-zA-Z_]{1,24}", k)
                    ],
                )
        if i > 2:
            result = response["result"]
            items = result.get("content", [])
            text = items[0].get("text", "") if items else ""

            def schema(obj):
                if isinstance(obj, dict):
                    return [k for k in obj if re.fullmatch("[a-zA-Z_]{1,25}", k)]
                if isinstance(obj, list) and obj:
                    return [len(obj), schema(obj[0])]
                return type(obj).__name__

            try:
                obj = json.loads(text)
            except ValueError:
                obj = {}
            print(
                "SAMPLE public",
                i,
                result.get("isError"),
                schema(result),
                schema(result.get("structuredContent")),
                schema(obj),
                len(items),
                len(text),
                len(re.findall(r"https://jobseveryhour.com/job/[\w-]+", text)),
                len(re.findall("Jakarta|Indonesia", text, re.I)),
                [
                    w
                    for w in [
                        "Title",
                        "Company",
                        "Location",
                        "Posted",
                        "URL",
                        "Link",
                        "Description",
                        "Apply",
                        "Job",
                        "https://",
                        "years of relevant experience",
                    ]
                    if w.lower() in text.lower()
                ],
            )
            for k in ["jobs", "results", "items"]:
                for data in [obj, result.get("structuredContent")]:
                    if isinstance(data, dict) and k in data:
                        print("SAMPLE structure", schema(data[k]))


try:
    inspect()
except FetchError as e:
    print("SAMPLE protocol", e.state, e.code)
except Exception as e:
    print("SAMPLE protocol", type(e).__name__)
