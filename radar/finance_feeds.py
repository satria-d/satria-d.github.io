"""Licensed search results and employer feeds. Never follow a supplied application URL."""

from urllib.parse import urlencode

from radar.collect import health
from radar.core import DOMESTIC, canonical, clean, match
from radar.http_client import Client, FetchError

YUB = "YubHub"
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


def listing(source, row):
    posted = None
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


def search():
    urls = [
        "https://api.yubhub.co/search?"
        + urlencode(dict(q=q, city="jakarta", perPage=30))
        for q in QUERIES
    ]
    client = Client(4)
    results = {}
    checked = 0
    problem = None
    issues = []
    for index, url in enumerate(urls):
        try:
            data = client.for_feed(url).json()
            payload = data["data"]
            if not payload.get("filters", {}).get("city"):
                raise ValueError
            posts = payload["jobs"]
            if not isinstance(posts, list):
                raise ValueError
            for row in posts:
                checked += 1
                try:
                    job = listing(YUB, row)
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
