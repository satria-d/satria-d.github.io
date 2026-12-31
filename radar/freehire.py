"""Personal, non-commercial search. Keep attributed leads, never copy ad bodies."""

import re
import time
from datetime import date
from urllib.parse import urlencode

from radar.boards import closing_date
from radar.collect import health
from radar.core import clean, excluded_employer, key, match, sourced_date, today
from radar.employers import INVALID, required
from radar.freshness import needs_review
from radar.http_client import Client, FetchError

NAME = "Freehire"
BASE = "https://freehire.me/"
WIDE = (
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
# Extra title windows keep general searches from crowding out junior jobs.
EXTRA = (
    ("trainee", "linkedin"),
    ("intern", "linkedin"),
    ("management", "linkedin"),
    ("analyst", "linkedin"),
    ("risk", "linkedin"),
    ("treasury", ""),
    ("associate", ""),
    ("business intelligence", ""),
    ("modelling", ""),
    ("risk advisory", ""),
    ("", "jobstreet"),
    ("mathematics", "fulltext"),
    ("actuarial", "fulltext"),
    ("management trainee", "fulltext"),
    ("insurance intern", "fulltext"),
    ("credit", ""),
    ("underwriting", "fulltext"),
    ("reconciliation", "linkedin"),
    ("data", "linkedin"),
    ("financial", ""),
)
BASE_QUERIES = tuple((term, None) for term in WIDE) + EXTRA
# Keep original windows intact. The publisher filter alone misses listings
# whose titles are indexed under the graduate programme rather than the function.
PREVIOUS_QUERIES = BASE_QUERIES + (
    ("actuarial valuation", "fulltext"),
    ("reserving", "fulltext"),
    ("actuarial modelling", "fulltext"),
    ("graduate development", "linkedin"),
    ("pricing", "linkedin"),
)
QUERIES = PREVIOUS_QUERIES + (("matematika", "fulltext"),)
BOARDS = {"linkedin": "LinkedIn", "jobstreet": "JobStreet", "kalibrr": "Kalibrr"}
FOCUS = re.compile(
    r"\b(?:financial services|bank\w*|risk|analytics|credit|insurance|asuransi|consulting|finance|financing|fintech|multifinance|data analysis|perbankan|kredit|pembiayaan)\b",
    re.IGNORECASE,
)


def listing(post, *, retain_for_review=False):
    if post.get("closed_at") or post["countries"] != ["id"] or not post.get("location"):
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
    if re.search(
        r"\b(?:quality systems|security operations|kyc video call|facilitator|fasilitator|it governance|cloud security)\b",
        title,
        re.IGNORECASE,
    ):
        return None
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
    if (today() - date.fromisoformat(seen)).days > 14 or (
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
    if re.search(
        r"\b(?:program studi|jurusan) (?:teknologi informasi|sistem informasi|teknik informatika|ilmu komputer)\b",
        desc,
        re.IGNORECASE,
    ) and not re.search(r"matematika|mathematics|semua jurusan|any major", desc, re.IGNORECASE):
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
    if re.search(
        r"\b(?:talent pool|future opportunities|bank kandidat)\b", title, re.IGNORECASE
    ):
        return None
    if (today() - date.fromisoformat(seen)).days > 7 and (
        fit["experienceSignal"] != "graduate"
        or (
            fit["category"] not in {"MT / ODP", "Graduate Programs"}
            and not (
                retain_for_review
                and fit["category"] == "Aktuaria"
                and re.search(r"\b(?:mathematics|matematika)\b", desc, re.I)
            )
        )
    ):
        return None
    if publisher == "workday" and company.lower() == "dbs":
        company = "DBS"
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
        publisherSeen=seen,
        publisherClosed=False,
        staleListing=reality["class"] == "stale"
        or (today() - date.fromisoformat(seen)).days > 7,
        verification="snippet",
        closed=False,
        **fit,
    )


def parameters(term, publisher):
    params = {
        "q": term,
        "q_fields": "title",
        "countries": "ID",
        "countries_only": "true",
        "limit": 40,
        "description_format": "text",
    }
    if publisher is not None:
        params.update(
            limit=80,
            reality="fresh",
            seniority="intern,junior",
            seniority_include_unspecified="true",
            sort="posted_at",
            order="desc",
        )
        if publisher == "fulltext":
            del params["q_fields"]
        elif publisher:
            params["source"] = publisher
        if not term:
            del params["q"]
    return params


def recheck(client, old, rows):
    """Revisit a bounded set absent from search. Never send stored URLs to the network."""
    prefix = BASE + "jobs/"
    missing = {}
    for item in old:
        if (
            not isinstance(item, dict)
            or item.get("source") != NAME
            or item.get("closed")
            or item.get("publisherClosed")
        ):
            continue
        url = item.get("url")
        if not isinstance(url, str) or url in rows or not url.startswith(prefix):
            continue
        slug = url[len(prefix) :]
        if re.fullmatch("[a-z0-9][a-z0-9-]{3,240}", slug):
            missing[slug] = item
    checked = 0
    withdrawn = []
    # Rotate by day even when previous lookups found no usable data.
    slugs = sorted(missing)
    start = (today().toordinal() * 5) % max(len(slugs), 1)
    for slug in (slugs[start:] + slugs[:start])[:5]:
        item = missing[slug]
        try:
            data = client.for_feed(BASE + "api/v1/jobs/" + slug).json()["data"]
        except FetchError as err:
            if err.code == 404 and not err.wait:
                continue
            raise
        if data["public_slug"] != slug or clean(data["title"]) != item.get("title"):
            raise ValueError
        checked += 1
        if data.get("closed_at"):
            closed = sourced_date(data["closed_at"])
            if not closed or closed > today().isoformat():
                raise ValueError
            # Only mark the index listing. Do not close the employer's vacancy.
            withdrawn.append(
                {k: item[k] for k in ("url", "company", "title", "source")}
                | {"verification": "snippet", "publisherClosed": True, "closed": False}
            )
        elif row := listing(data, retain_for_review=True):
            if key(row) == key(item):
                rows[row["url"]] = row
    return checked, withdrawn


def search(client=None, old=()):
    if client is None:
        client = Client(4)
        client.end = time.monotonic() + 240
    checked = 0
    withdrawn = []
    rows = {}
    seen = set()
    issue = None
    invalid = completed = 0
    try:
        for term, publisher in QUERIES:
            params = parameters(term, publisher)
            query = urlencode(params)
            response = client.for_feed(
                BASE + "api/v1/agent/jobs/search?" + query
            ).json()
            meta = response["meta"]
            posts = response["data"]
            if (
                not isinstance(posts, list)
                or len(posts) > params["limit"]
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
                    if publisher in BOARDS and post.get("source") != publisher:
                        raise ValueError
                    slug = required(post["public_slug"])
                    if slug in seen:
                        continue
                    seen.add(slug)
                    row = listing(post, retain_for_review=True)
                    if (
                        row
                        and publisher is not None
                        and row["experienceSignal"] in {"one_year", "two_years"}
                        and not (
                            row["degreeSignal"]
                            or row["category"]
                            in {
                                "Aktuaria",
                                "Perbankan",
                                "Underwriting",
                                "Risk & Kredit",
                            }
                        )
                    ):
                        continue
                    if row:
                        rows[row["url"]] = row
                except INVALID:
                    invalid += 1
                    issue = FetchError("parse_error")
        checked, withdrawn = recheck(client, old, rows)
    except FetchError as err:
        issue = err
    except INVALID:
        issue = FetchError("parse_error")
    # Count groups rather than copies. Require a single listing to support both
    # signals so a newer repost never inherits a different ad's requirements.
    active = [row for row in rows.values() if not needs_review(row)]
    graduate = {key(row) for row in active if row["experienceSignal"] == "graduate"}
    aligned = {
        key(row)
        for row in active
        if row["experienceSignal"] == "graduate" and row["degreeSignal"]
    }
    via = {
        name: len({key(row) for row in active if row["publisher"] == name})
        for name in BOARDS.values()
    }
    return list(rows.values()) + withdrawn, dict(
        health(len(seen), issue),
        rechecked=checked,
        withdrawn=len(withdrawn),
        viaPublisher=via,
        indexGraduate=len(graduate),
        indexRecentDegree=len(aligned),
        completedQueries=completed,
        invalidRows=invalid,
    )
