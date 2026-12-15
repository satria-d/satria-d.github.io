"""Licensed search results and employer feeds. Never follow a supplied application URL."""

import re
from urllib.parse import urlencode, urlsplit

from radar.collect import health
from radar.core import DOMESTIC, canonical, clean, match, sourced_date, today
from radar.http_client import Client, FetchError

YUB = "YubHub"
HOURLY = "Jobs Every Hour"
QUERIES = (
    "actuarial",
    "risk",
    "credit",
    "bank",
    "analyst",
    "trainee",
    "underwriting",
    "pricing",
    "treasury",
    "insurance",
)
CHANNELS = (
    "locations/indonesia",
    "companies/manulife",
    "companies/aia",
    "companies/prudential",
    "companies/sun-life",
    "companies/wtw",
    "companies/mufg",
    "companies/moladin",
    "companies/kredivo",
)


def listing(source, row):
    if not isinstance(row, dict) or not isinstance(row.get("location"), str):
        raise ValueError
    location = clean(row["location"])
    if not DOMESTIC.search(location):
        return
    if not all(
        isinstance(row.get(k), str) and clean(row[k]) for k in ("company", "title")
    ):
        raise ValueError
    title, company = clean(row["title"]), clean(row["company"])
    if source == YUB:
        level = clean(row.get("experience_level")).lower()
        if level in {"senior", "executive", "mid", "mid-level", "director"}:
            return
        desc = (
            "Entry-level"
            if level
            in {
                "entry",
                "entry-level",
                "entry level",
                "junior",
                "intern",
                "internship",
                "graduate",
            }
            else ""
        )
        url = canonical(row["source_url"])
        posted = None
    else:
        url = canonical(row["url"])
        if urlsplit(url).hostname != "jobseveryhour.com" or not re.fullmatch(
            r"/job/[\w-]+", urlsplit(url).path
        ):
            raise ValueError
        posted = sourced_date(row.get("posted"))
        if row.get("posted") and (not posted or posted > today().isoformat()):
            raise ValueError
        desc = ""
    fit = match(title, desc, location)
    if fit:
        return dict(
            source=source,
            title=title,
            company=company,
            location=location,
            url=url,
            postedAt=posted,
            closed=False,
            verification="snippet",
            **fit,
        )


def search(name):
    if name == YUB:
        urls = [
            "https://api.yubhub.co/search?"
            + urlencode(dict(q=q, city="jakarta", perPage=30))
            for q in QUERIES
        ]
    else:
        urls = [
            "https://jobseveryhour.com/api/v1/" + path + ".json" for path in CHANNELS
        ]
    client = Client(4)
    results = {}
    checked = 0
    problem = None
    issues = []
    for index, url in enumerate(urls):
        try:
            data = client.for_feed(url).json()
            payload = data["data"] if name == YUB else data
            if name == YUB and not payload.get("filters", {}).get("city"):
                raise ValueError
            posts = payload["jobs"]
            if not isinstance(posts, list):
                raise ValueError
            for row in posts:
                checked += 1
                try:
                    job = listing(name, row)
                    if job:
                        results[job["url"]] = job
                except (TypeError, KeyError, ValueError, AttributeError):
                    problem = problem or FetchError("parse_error")
        except FetchError as err:
            issues.append(index)
            problem = err
            if client.policy_failed or err.code not in (404, 410) or err.wait:
                break
        except (KeyError, TypeError, ValueError, AttributeError):
            issues.append(index)
            problem = problem or FetchError("parse_error")
    return list(results.values()), {**health(checked, problem), "unrecognized": issues}
