"""Stateless, read-only access to documented public job search tools."""

import json
import re
import time
from collections import defaultdict

from radar.collect import health
from radar.core import DOMESTIC, canonical, clean, match, sourced_date, today
from radar.http_client import Client, FetchError

URL = "https://jobseveryhour.com/mcp"


class Published:
    def __init__(self, client, url=URL):
        self.url = url
        self.client = client
        self.sequence = 0
        if not client.host:
            client.check_policy(self.url)
        self.request(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="RadarKarier", version="1.0"),
            ),
        )
        self.request("notifications/initialized", {})

    def request(self, method, params):
        message = dict(jsonrpc="2.0", method=method, params=params)
        notify = method == "notifications/initialized"
        self.sequence += 1
        if not notify:
            message["id"] = self.sequence
        try:
            response = self.client.get(self.url, payload=message)
        except FetchError as err:
            if notify and err.code in (202, 204) and not err.wait:
                return
            raise
        if notify:
            return
        if response.headers.get("Mcp-Session-Id"):
            raise FetchError("policy")
        payload = response.text.strip()
        if not payload.startswith("{"):
            payload = next(
                (
                    line[5:].strip()
                    for line in payload.splitlines()
                    if line.startswith("data:")
                ),
                "",
            )
        data = json.loads(payload)
        result = data["result"]
        if data.get("id") != self.sequence or result.get("isError"):
            raise FetchError("parse_error")
        return result

    def read(self, tool, **args):
        result = self.request("tools/call", dict(name=tool, arguments=args))
        if "structuredContent" in result:
            return result["structuredContent"]
        content = result.get("content")
        if not isinstance(content, list) or len(content) != 1:
            raise ValueError
        return json.loads(content[0]["text"])


NAME = "Jobs Every Hour"
QUERIES = (
    "actuarial Jakarta",
    "actuary Jakarta",
    "pricing Jakarta",
    "underwriting Jakarta",
    "treasury Jakarta",
    "credit analyst Indonesia",
    "banking Jakarta",
    "graduate bank Indonesia",
    "risk analyst Jakarta",
    "management trainee Indonesia",
    "corporate banking Jakarta",
    "investment banking Indonesia",
)
INSURER = re.compile(
    r"\b(?:insurance|asuransi|manulife|prudential|allianz|aia|axa|zurich|sun life|chubb|sequis|reinsurance)\b",
    re.I,
)


def identity(row):
    fields = ("slug", "title", "location", "company", "url")
    if not all(isinstance(row.get(k), str) and clean(row[k]) for k in fields):
        raise ValueError
    slug = row["slug"]
    if (
        not re.fullmatch(r"[\w-]{1,240}", slug)
        or canonical(row["url"]) != "https://jobseveryhour.com/job/" + slug
    ):
        raise ValueError
    return tuple(clean(row[k]) for k in fields[:-1])


def priority(row):
    slug, title, location, company = identity(row)
    if not DOMESTIC.search(location) or re.search(
        r"\b(?:head|senior|manager|executive director|lead|principal|vice president|vp|director|sr|sales)\b",
        title,
        re.I,
    ):
        return
    if re.search("actuar|aktuar", title, re.I):
        return 0
    if re.search("pricing|valuation|reserving", title, re.I):
        return 0 if INSURER.search(company) else None
    if re.search(
        r"underwrit|\balm\b|trainee|graduate|intern|junior|\bodp\b", title, re.I
    ):
        return 1
    if re.search("treasury|credit|risk|banking|kredit|insurance", title, re.I):
        return 2


def detail(row, data):
    if identity(row) != identity(data) or not isinstance(data.get("open"), bool):
        raise ValueError
    if not data["open"] or data.get("closed_on"):
        return
    if not isinstance(data.get("text"), str) or not clean(data["text"]):
        raise ValueError
    _, title, location, company = identity(data)
    desc = clean(data["text"])
    posted = sourced_date(data.get("posted"))
    if data.get("posted") and (not posted or posted > today().isoformat()):
        raise ValueError
    fit = match(title, desc, location)
    if fit:
        return dict(
            title=title,
            location=location,
            company=company,
            postedAt=posted,
            url=data["url"],
            source=NAME,
            verification="verified",
            publisherClosed=False,
            reason=fit["eligibility"]
            + " Deskripsi lengkap dianalisis melalui Jobs Every Hour. Periksa kualifikasi pada iklan asli.",
            closed=False,
            **fit,
        )


def search(old=()):
    problem = None
    found = []
    checked = 0
    candidates = {}
    queues = defaultdict(list)
    try:
        raw = Client(4)
        raw.end = time.monotonic() + 165
        client = Published(raw)
        for query in QUERIES:
            rows = client.read("search_jobs", query=query, limit=20)["jobs"]
            if not isinstance(rows, list):
                raise ValueError
            for row in rows[:20]:
                try:
                    rank = priority(row)
                    if rank is None or row["slug"] in candidates:
                        continue
                    candidates[row["slug"]] = row
                    queues[rank, query].append(row)
                except (ValueError, KeyError, TypeError, AttributeError):
                    problem = FetchError("parse_error")
        ordered = [
            queues[rank, q][i]
            for rank in range(3)
            for i in range(20)
            for q in QUERIES
            if i < len(queues[rank, q])
        ]
        for row in ordered[:19]:
            checked += 1
            try:
                data = client.read("get_job", job=row["slug"])
                job = detail(row, data)
                if job:
                    found.append(job)
                elif data["open"] is False:
                    _, title, _, company = identity(row)
                    if any(
                        isinstance(j, dict)
                        and j.get("source") == NAME
                        and not j.get("closed")
                        and (j.get("url"), j.get("title"), j.get("company"))
                        == (data["url"], title, company)
                        for j in old
                    ):
                        found.append(
                            dict(
                                url=data["url"],
                                source=NAME,
                                title=title,
                                company=company,
                                publisherClosed=True,
                                closed=False,
                            )
                        )
            except (ValueError, KeyError, TypeError, AttributeError):
                problem = FetchError("parse_error")
    except FetchError as err:
        problem = err
    except (ValueError, KeyError, TypeError, AttributeError):
        problem = FetchError("parse_error")
    return found, {**health(checked, problem), "discovered": len(candidates)}
