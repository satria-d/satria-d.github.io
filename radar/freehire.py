"""Personal, non-commercial search. Keep attributed leads, never copy ad bodies."""

import re
from datetime import date
from urllib.parse import urlencode

from radar.boards import closing_date
from radar.collect import health
from radar.core import clean, excluded_employer, key, match, sourced_date, today
from radar.employers import INVALID, required
from radar.http_client import Client, FetchError

NAME = "Freehire"
BASE = "https://freehire.me/"
QUERIES = (
    "actuarial",
    "actuary",
    "pricing",
    "reserving",
    "valuation",
    "underwriting",
    "graduate program",
    "management trainee",
    "officer development",
    "credit analyst",
    "risk analyst",
    "banking",
    "consulting analyst",
)
BOARDS = {"linkedin": "LinkedIn", "jobstreet": "JobStreet", "kalibrr": "Kalibrr"}
FOCUS = re.compile(
    r"\b(?:financial services|bank\w*|risk|analytics|credit|insurance|asuransi|consulting|finance|financing|fintech|multifinance|data analysis|perbankan|kredit|pembiayaan)\b",
    re.IGNORECASE,
)


def listing(post):
    if post.get("closed_at") or post["countries"] != ["id"]:
        return None
    publisher = required(post["source"]).lower()
    if publisher == "adzuna" or not re.fullmatch(r"[a-z0-9.-]{2,60}", publisher):
        return None
    if post.get("experience_level") in {
        "senior",
        "lead",
        "manager",
        "director",
        "staff",
        "executive",
    }:
        return None
    company = required(post["company"])
    title = required(post["title"])
    location = required(post["location"])
    if any(
        len(value) > 240 or re.search(r"@|https?://|[<>]", value)
        for value in (company, title, location)
    ):
        raise ValueError
    if excluded_employer(company) or re.search(
        r"\b(?:vifx?|viction|vplus|victory international|forex|futures|berjangka)\b|\.(?:com|net|org)$",
        company,
        re.IGNORECASE,
    ):
        return None
    if re.search(
        r"mandarin|tele.?collection|it support|insurance consultant|insurance advisor|sales|frontliner|teller",
        title,
        re.IGNORECASE,
    ):
        return None
    reality = post["reality"]
    if (
        reality["class"] not in {"fresh", "stale"}
        or reality["fake_freshness"] is not False
    ):
        return None
    posted = sourced_date(post.get("posted_at"))
    seen = sourced_date(post.get("last_seen_at"))
    if not posted or not seen or not posted <= seen <= today().isoformat():
        return None
    if (today() - date.fromisoformat(seen)).days > 7 or (
        today() - date.fromisoformat(posted)
    ).days > 60:
        return None
    desc = clean(re.sub(r"[*_]+", " ", required(post["description"])))
    if len(desc) < 100 or re.search(
        r"\b(?:commission only|komisi tanpa gaji|agen asuransi|insurance agent|door.to.door|marketing officer)\b",
        desc,
        re.IGNORECASE,
    ):
        return None
    if re.search(
        r"\b(?:degree in (?:law|accounting or finance)\b|sebagai teller|jurusan (?:hukum|keperawatan)\b)",
        desc,
        re.IGNORECASE,
    ) and not re.search(
        r"mathematics|matematika|semua jurusan|any major", desc, re.IGNORECASE
    ):
        return None
    deadline = closing_date(desc)
    if deadline and deadline < today().isoformat():
        return None
    fit = match(title, desc, location)
    if not fit:
        return None
    if fit["category"] in {"Graduate Programs", "MT / ODP"} and (
        not FOCUS.search(company + " " + title + " " + desc)
        or fit["experienceSignal"] == "title_only"
    ):
        return None
    if fit["experienceSignal"] == "title_only" and fit["category"] != "Aktuaria":
        return None
    if publisher == "workday" and company.lower() in {
        "pwc",
        "pricewaterhousecoopers (pwc)",
    }:
        company = "PwC"
    if company.lower() == "mufgub" and "Mitsubishi UFJ Financial Group" in desc:
        company = "MUFG"
    if publisher == "successfactors":
        location = re.sub(r", ID, \d{5}$", "", location)
    if publisher == "workday" and company.lower() == "prudential":
        if location == "Jakarta (Prudential Syariah)":
            company, location = "Prudential Syariah", "Jakarta"
        else:
            company = "Prudential"
    slug = required(post["public_slug"])
    if not re.fullmatch("[a-z0-9][a-z0-9-]{3,240}", slug):
        raise ValueError
    return dict(
        source=NAME,
        url=BASE + "jobs/" + slug,
        company=company,
        title=title,
        location=location,
        postedAt=posted,
        postedApprox=True,
        degreeSignal=bool(
            re.search(
                r"\b(?:mathematics|matematika|any major|all majors|semua jurusan)\b",
                desc,
                re.IGNORECASE,
            )
        ),
        deadline=deadline,
        publisher=BOARDS.get(publisher, publisher),
        staleListing=reality["class"] == "stale",
        verification="snippet",
        closed=False,
        **fit,
    )


def search(client=None):
    client = client or Client(4)
    rows = {}
    seen = set()
    issue = None
    invalid = completed = 0
    try:
        for term in QUERIES:
            query = urlencode(
                {
                    "q": term,
                    "q_fields": "title",
                    "countries": "ID",
                    "countries_only": "true",
                    "limit": 40,
                    "description_format": "text",
                }
            )
            response = client.for_feed(
                BASE + "api/v1/agent/jobs/search?" + query
            ).json()
            meta = response["meta"]
            posts = response["data"]
            if (
                not isinstance(posts, list)
                or len(posts) > 40
                or type(meta["total"]) is not int
                or meta["total"] < len(posts)
                or (not posts and meta["total"])
                or meta.get("ignored_params")
                or meta.get("ignored_values")
            ):
                raise ValueError
            completed += 1
            for post in posts:
                try:
                    slug = required(post["public_slug"])
                    if slug in seen:
                        continue
                    seen.add(slug)
                    row = listing(post)
                    if row:
                        rows[row["url"]] = row
                except INVALID:
                    invalid += 1
                    issue = FetchError("parse_error")
    except FetchError as err:
        issue = err
    except INVALID:
        issue = FetchError("parse_error")
    # Count groups rather than copies. Require a single listing to support both
    # signals so a newer repost never inherits a different ad's requirements.
    graduate = {
        key(row) for row in rows.values() if row["experienceSignal"] == "graduate"
    }
    aligned = {
        key(row)
        for row in rows.values()
        if row["experienceSignal"] == "graduate"
        and row["degreeSignal"]
        and not row["staleListing"]
    }
    via = {
        name: len({key(row) for row in rows.values() if row["publisher"] == name})
        for name in BOARDS.values()
    }
    return list(rows.values()), dict(
        health(len(seen), issue),
        viaPublisher=via,
        indexGraduate=len(graduate),
        indexRecentDegree=len(aligned),
        completedQueries=completed,
        invalidRows=invalid,
    )
