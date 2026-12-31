"""Only published postings, documented public APIs and authorized RSS feeds."""

from collections import Counter
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from defusedxml import ElementTree

from radar import (
    consulting,
    direct,
    early,
    employers,
    finance_feeds,
    flin,
    freehire,
    indonesia,
    partners,
    published,
    syndication,
    talentics,
)
from radar.collect import collect_feed, health
from radar.core import clean, eligible_location, match, sourced_date, today, url_of
from radar.http_client import Client, FetchError, origin

LEVER = (
    ("GoToGroup", "GoTo Group"),
    ("amarbank", "Amar Bank"),
    ("atibusinessgroup", "ATI Business Group"),
    ("ninjavan", "Ninja Van"),
    ("lalamove", "Lalamove"),
    ("nium", "Nium"),
    ("payjoy", "PayJoy"),
)
RSS = {
    "Remotive": "https://remotive.com/remote-jobs/feed/data",
    "We Work Remotely": "https://weworkremotely.com/categories/remote-management-and-finance-jobs.rss",
}
JOBICY = "https://jobicy.com/api/jobs"
REMOTE = (
    employers.ALLIANZ,
    *employers.WORKABLE,
    *talentics.TENANTS,
    "StraitsX · Karier",
    *RSS,
    "Jobicy",
    "Himalayas",
    finance_feeds.YUB,
    published.NAME,
    consulting.WTW,
    consulting.MARSH,
    freehire.NAME,
    flin.NAME,
    *direct.SCHEDULED,
    *early.SOURCES,
    partners.MTF,
    partners.LAMAR,
    syndication.NAME,
    *indonesia.ENDPOINTS,
)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return clean(value)


def remote_job(name, url, company, title, location, description, posted, **extras):
    host = origin(text(url))
    if (
        host
        not in {
            "Remotive": {"remotive.com", "www.remotive.com"},
            "We Work Remotely": {"weworkremotely.com", "www.weworkremotely.com"},
            "Jobicy": {"jobicy.com"},
        }[name]
    ):
        raise ValueError
    title, company = text(title), text(company)
    if not eligible_location(location):
        return None
    location = clean(location)
    description = clean(BeautifulSoup(text(description), "html.parser").get_text(" "))
    fit = match(title, description, location)
    if not fit:
        return None
    date = sourced_date(posted)
    return dict(
        url=url,
        title=title,
        company=company,
        source=name,
        location="Remote · " + location,
        postedAt=date if date and date <= today().isoformat() else None,
        evidence=description[:1800],
        closed=False,
        verification="verified",
        **fit,
        **extras,
    )


def jobicy_row(post):
    listing = post["id"]
    if type(listing) is not int or listing <= 0:
        raise ValueError
    levels = set(post.get("jobLevelSlugs") or [])
    if levels.intersection({"senior", "director", "midweight"}):
        return None
    title = text(post["jobTitle"])
    desc = text(post["jobDescription"])
    if levels.intersection({"entry-level", "junior"}):
        desc = "Level Jobicy: entry-level / junior. " + desc
    expiry = post.get("expiryDate")
    if expiry:
        moment = datetime.fromisoformat(expiry)
        if moment.tzinfo is None:
            raise ValueError
        if moment <= datetime.now(UTC):
            return None
    return remote_job(
        "Jobicy",
        post["url"],
        post["companyName"],
        title,
        post["jobGeo"],
        desc,
        post["pubDate"],
        listingId=listing,
        deadline=sourced_date(expiry),
        expiresAt=expiry,
    )


def status_updates(client, old, seen):
    # Omission from the seven-day search feed is never evidence of closure.
    by_id = {
        j["listingId"]: j
        for j in old
        if isinstance(j, dict)
        and j.get("source") == "Jobicy"
        and type(j.get("listingId")) is int
        and j["listingId"] > 0
        and not j.get("closed")
        and j["listingId"] not in seen
        and url_of(j)
    }
    ids = sorted(by_id, key=lambda i: str(by_id[i].get("statusChecked", "")))[:100]
    if not ids:
        return []
    payload = client.for_feed(JOBICY + "/status?ids=" + ",".join(map(str, ids))).json()
    if payload.get("success") is not True or not isinstance(payload.get("jobs"), list):
        raise ValueError
    output = []
    for item in payload["jobs"]:
        i = item.get("id")
        if (
            type(i) is not int
            or i not in ids
            or item.get("status") not in ("active", "closed")
        ):
            continue
        closed = item["status"] == "closed"
        output.append(
            {
                **by_id[i],
                "closed": closed,
                "verification": "closed" if closed else "verified",
                "statusChecked": datetime.now(UTC).isoformat(),
            }
        )
    return output


def rss_row(name, item):
    def field(*keys):
        for node in item:
            if node.tag.split("}")[-1] in keys and node.text:
                return clean(node.text)
        return ""

    title = field("title")
    company = field("company", "company_name", "companyName", "creator")
    region = field("region", "location", "candidate_required_location")
    if ": " in title and (not company or title.startswith(company + ": ")):
        company, title = title.split(": ", 1)
    if not region:
        raise ValueError
    published = field("pubDate")
    date = parsedate_to_datetime(published).isoformat() if published else None
    return remote_job(
        name,
        field("link"),
        company,
        title,
        region,
        field("description", "encoded"),
        date,
    )


def collect_remote(name, old, rotation=0, *, client=None):
    if name == partners.MTF:
        return partners.mtf(client)
    if name == partners.LAMAR:
        return partners.lamar(client)
    if name in early.SOURCES:
        return early.search(name, client)
    if name == syndication.NAME:
        return syndication.search(client)
    if name in direct.PAGES:
        return direct.search(name, client)
    if name == flin.NAME:
        return flin.search(client)
    if name == freehire.NAME:
        return freehire.search(client,old)
    if name in (consulting.WTW, consulting.MARSH):
        return consulting.search(name, client)
    if name == employers.ALLIANZ:
        return employers.allianz()
    if name in employers.WORKABLE:
        return employers.workable(name, client or Client(4))
    if name in talentics.TENANTS:
        return talentics.search(name, client)
    if name == "StraitsX · Karier":
        return collect_feed("straitsx", "StraitsX", True)
    if name in indonesia.ENDPOINTS:
        return indonesia.search(name, rotation, old)
    if name == published.NAME:
        return published.search(old)
    if name == finance_feeds.YUB:
        return finance_feeds.search()
    client = Client()
    if name == "Himalayas":
        return scan_himalayas(client)
    checked = 0
    jobs = []
    seen = set()
    issue = None
    try:
        if name in RSS:
            raw = client.for_feed(RSS[name]).text
            root = ElementTree.fromstring(raw, forbid_dtd=True)
            if root.find("channel") is None:
                raise ValueError
            items = root.findall("./channel/item")
            for item in items:
                checked += 1
                try:
                    job = rss_row(name, item)
                    if job:
                        jobs.append(job)
                except (
                    TypeError,
                    ValueError,
                    KeyError,
                    AttributeError,
                    OverflowError,
                    FetchError,
                ):
                    issue = FetchError("parse_error")
        else:
            params = {
                "count": 100,
                "level": "entry-level,junior",
                "tag": "analyst,actuary,actuarial,risk,credit,banking,trainee,business intelligence",
            }
            for _ in range(3):
                data = client.for_feed(JOBICY + "?" + urlencode(params)).json()
                if (
                    not isinstance(data.get("jobs"), list)
                    or data.get("success") is False
                ):
                    raise ValueError
                for row in data["jobs"]:
                    checked += 1
                    try:
                        job = jobicy_row(row)
                        if job and job["listingId"] not in seen:
                            jobs.append(job)
                            seen.add(job["listingId"])
                    except (
                        TypeError,
                        ValueError,
                        KeyError,
                        AttributeError,
                        OverflowError,
                        FetchError,
                    ):
                        issue = FetchError("parse_error")
                cursor = data.get("nextCursor")
                if not cursor or cursor == params.get("cursor"):
                    break
                params["cursor"] = text(cursor)
            jobs.extend(status_updates(client, old, seen))
    except FetchError as err:
        issue = err
    except (ValueError, KeyError, TypeError, AttributeError, ElementTree.ParseError):
        issue = FetchError("parse_error")
    return jobs, health(checked, issue)


def scan_himalayas(client):
    """Retain counts only. Permanent Git snapshots cannot evict expired ads."""
    seen = set()
    categories = Counter()
    issue = None
    try:
        for q in ("analyst", "actuarial", "trainee"):
            params = urlencode(
                dict(q=q, country="ID", seniority="Entry-level", sort="recent")
            )
            payload = client.for_feed(
                "https://himalayas.app/jobs/api/search?" + params
            ).json()
            if not isinstance(payload.get("jobs"), list):
                raise ValueError
            for row in payload["jobs"]:
                try:
                    guid = text(row["guid"])
                    expiry = row["expiryDate"]
                    if type(expiry) not in (int, float):
                        raise ValueError
                    if guid in seen:
                        continue
                    seen.add(guid)
                    if not expiry > datetime.now(UTC).timestamp():
                        continue
                    desc = BeautifulSoup(
                        text(row["description"]), "html.parser"
                    ).get_text(" ")
                    fit = match(
                        text(row["title"]), "Entry-level. " + desc, "Remote Indonesia"
                    )
                    if fit:
                        categories[fit["category"]] += 1
                except (ValueError, KeyError, TypeError, AttributeError):
                    issue = FetchError("parse_error")
    except FetchError as err:
        issue = err
    except (ValueError, KeyError, TypeError, AttributeError):
        issue = FetchError("parse_error")
    return [], {**health(len(seen), issue), "signals": dict(categories)}
