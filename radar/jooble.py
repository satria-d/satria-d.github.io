"""Regional Jooble REST adapter. Never persist a search URL or credentials."""

import re
from collections import Counter
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from radar.boards import closing_date
from radar.collect import CLOSED, health
from radar.core import clean, excluded_employer, match, sourced_date, today
from radar.core import key as group_key
from radar.http_client import Client, FetchError, origin

NAME = "Jooble Indonesia"
# One concept per query. Rotate complementary terms, keeping a nationwide base.
FAMILIES = (
    ("actuarial", "aktuaris", "actuarial pricing", "aktuaria"),
    ("underwriting", "insurance analyst", "reserving", "asuransi"),
    ("banking", "bank operations", "treasury", "corporate banking"),
    ("management trainee", "officer development program", "graduate program", "ODP"),
    ("risk analyst", "risk management", "credit risk", "market risk"),
    ("credit analyst", "analis kredit", "credit reviewer", "credit analyst"),
    ("data analyst", "business intelligence", "data analyst", "business intelligence"),
    ("actuarial analyst", "actuarial modelling", "actuarial valuation", "data analyst"),
)


def searches(rotation=0):
    index = rotation % 4
    city = ("Bandung", "Jakarta", "Indonesia", "Bandung")[index]
    local_query = 7 if index == 3 else 6
    return [
        (terms[index], city if i == local_query else "Indonesia")
        for i, terms in enumerate(FAMILIES)
    ]


class Incomplete(ValueError):
    """A well-formed listing can omit an employer or a usable summary."""


class InvalidLink(ValueError):
    """Fixed categories only. Never log the URL or follow an unexpected host."""


def listing_id_for(url, api_id=None):
    if re.search(r"[\s\x00-\x1f\x7f]", url):
        raise InvalidLink("unsafe")
    try:
        host = origin(url)
        parts = urlsplit(url)
        path = parts.path
    except (ValueError, FetchError):
        raise InvalidLink("unsafe") from None
    if host != "id.jooble.org":
        regional = host.endswith(".jooble.org") or host == "jooble.org"
        raise InvalidLink("region" if regional else "external")
    # The regional API also returns attributed outbound links. Cross-check
    # the path against the separate ID, never resolve a redirect server-side.
    if path.startswith("/away/"):
        match_id = re.fullmatch(r"/away/(-?[1-9][0-9]{0,18})/?", path)
        if (
            not match_id
            or type(api_id) not in (int, str)
            or str(api_id) != match_id[1]
            or parts.netloc != "id.jooble.org"
            or "#" in url
            or len(url) > 2048
        ):
            raise InvalidLink("redirect")
        if parts.query:
            seen = set()
            for token in parts.query.split("&"):
                name, _, value = token.partition("=")
                # Keep the attribution intact. No URL, free-form destination,
                # escaped delimiters or ambiguous duplicate parameters.
                if name in seen:
                    raise InvalidLink("redirect")
                seen.add(name)
                if name == "ckey":
                    pattern = r"(?:[a-zA-Z0-9_+-]|%20){1,120}"
                elif name in ("scr", "bscr"):
                    pattern = r"-?[0-9]{1,20}(?:\.[0-9]{1,24})?(?:[Ee][+-]?[0-9]{1,3})?"
                elif name in (
                    "p",
                    "pos",
                    "rgn",
                    "cid",
                    "jobAge",
                    "relb",
                    "brelb",
                    "aq",
                    "elckey",
                ):
                    pattern = r"-?[0-9]{1,24}"
                else:
                    raise InvalidLink("redirect")
                if not re.fullmatch(pattern, value):
                    raise InvalidLink("redirect")
        return match_id[1]
    match_id = re.fullmatch(r"/(?:desc|jdp)/(-?[0-9]{1,24})/?", path)
    if not match_id:
        redirect = re.match(r"/(?:redirect|click|out)(?:/|$)", path, re.IGNORECASE)
        raise InvalidLink("redirect" if redirect else "path")
    return match_id[1]


def listing(row, withdrawals=None):
    fields = ("link", "title", "location", "company", "snippet")
    if not isinstance(row, dict):
        raise ValueError("row")
    for name in fields:
        if row.get(name) is None or (
            isinstance(row[name], str) and not row[name].strip()
        ):
            raise Incomplete(name)
        if not isinstance(row[name], str):
            raise ValueError("type")
    url = row["link"]
    listing_id = listing_id_for(url, row.get("id"))
    if row.get("id") is not None and str(row["id"]) != listing_id:
        raise ValueError("id")
    desc = clean(BeautifulSoup(row["snippet"], "html.parser").get_text(" "))
    if not desc:
        raise Incomplete("snippet")
    if excluded_employer(row["company"]):
        return None
    expiry = closing_date(desc)
    if CLOSED.search(desc) or (expiry and expiry < today().isoformat()):
        if withdrawals is not None:
            withdrawals[listing_id] = {
                "url": url,
                "source": NAME,
                "company": clean(row["company"]),
                "title": clean(row["title"]),
                "publisherClosed": True,
                "closed": False,
                "verification": "snippet",
            }
        return None
    fit = match(row["title"], desc, row["location"])
    if fit:
        updated = sourced_date(row.get("updated"))
        publisher = row.get("source")
        # A publisher domain alone cannot identify an original job URL.
        publisher = (
            publisher.lower()
            if isinstance(publisher, str)
            and re.fullmatch(
                r"(?:[a-zA-Z0-9][a-zA-Z0-9-]{0,61}\.)+[a-zA-Z]{2,24}", publisher
            )
            and len(publisher) <= 100
            else None
        )
        return dict(
            url=url,
            source=NAME,
            listingId=listing_id,
            deadline=expiry,
            publisherClosed=False,
            publisher=publisher,
            updatedOn=updated if updated and updated <= today().isoformat() else None,
            company=clean(row["company"]),
            title=clean(row["title"]),
            location=clean(row["location"]),
            evidence=desc[:1800],
            verification="snippet",
            closed=False,
            **fit,
        )


def search(key, rotation=0):
    if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{8,160}", key):
        raise FetchError("configuration")
    endpoint = "https://id.jooble.org/api/" + key
    client = Client(min_interval=3)
    checked = 0
    results = {}
    withdrawals = {}
    problem = None
    counts = Counter()
    issues = Counter()
    link_types = Counter()
    try:
        client.check_policy("https://id.jooble.org/")
        for keywords, location in searches(rotation):
            response = client.get(
                endpoint,
                payload={
                    "keywords": keywords,
                    "location": location,
                    "page": 1,
                    "ResultOnPage": 40,
                },
            )
            if key.lower() in response.text.lower():
                raise ValueError
            data = response.json()
            if (
                not isinstance(data.get("jobs"), list)
                or key.lower() in str(data).lower()
            ):
                raise ValueError
            counts["completed"] += 1
            complete = 0
            for row in data["jobs"]:
                checked += 1
                try:
                    job = listing(row, withdrawals)
                    complete += 1
                    counts["usable"] += 1
                    if urlsplit(row["link"]).path.startswith("/away/"):
                        counts["awayRows"] += 1
                    if job and key.lower() not in str(job).lower():
                        counts["matched"] += 1
                        results.setdefault(job["listingId"], job)
                except Incomplete as error:
                    issues["missing_" + str(error)] += 1
                except InvalidLink as error:
                    issues["link"] += 1
                    link_types[str(error)] += 1
                    problem = FetchError("parse_error")
                except (ValueError, TypeError, FetchError) as error:
                    issues[
                        str(error)
                        if str(error) in ("link", "id", "type", "row")
                        else "other"
                    ] += 1
                    problem = FetchError("parse_error")
            if data["jobs"] and not complete:
                problem = FetchError("parse_error")
    except FetchError as err:
        problem = err
    except (ValueError, TypeError, AttributeError, KeyError):
        problem = FetchError("parse_error")
    jobs = [j for uid, j in results.items() if uid not in withdrawals]
    # A publisher is not a verified original URL. Keep indirect coverage separate.
    domains = {
        "linkedin.com": "LinkedIn",
        "jobstreet.com": "JobStreet",
        "jobstreet.co.id": "JobStreet",
        "kalibrr.id": "Kalibrr",
        "kalibrr.com": "Kalibrr",
    }
    indirect = {}
    for row in jobs:
        publisher = row.get("publisher") or ""
        for domain, name in domains.items():
            if publisher == domain or publisher.endswith("." + domain):
                indirect.setdefault(name, set()).add(group_key(row))
                break
    return jobs + list(withdrawals.values()), {
        **health(checked, problem),
        "viaPublisher": {name: len(groups) for name, groups in indirect.items()},
        "apiRequests": client.api_requests,
        "completedQueries": counts["completed"],
        "invalidRows": sum(issues.values()),
        "usableRows": counts["usable"],
        "awayRows": counts["awayRows"],
        "issues": dict(issues),
        "linkTypes": dict(link_types),
        "matchedRows": counts["matched"],
        "repeatedIds": counts["matched"] - len(results),
        "uniqueJobs": len({group_key(j) for j in jobs}),
        "rotation": rotation % 4,
    }
