"""Employer-hosted public listings. No login, forms, private search or external redirects."""

import json
import re
from datetime import datetime
from html import unescape

from bs4 import BeautifulSoup

from radar.boards import date_id
from radar.collect import health
from radar.core import SENIOR, clean, match, sourced_date, today
from radar.http_client import Client, FetchError

ALLIANZ = "Allianz Indonesia · Karier"
LIST = "https://careers.allianz.com/global/en/search-results?qcity=Jakarta"
DETAIL = "https://careers.allianz.com/global/en/job/"
# Documented public account jobs feed redirects to Workable's own public widget.
WORKABLE = {
    "Igloo · Karier": ("iglooinsure", "Igloo"),
    "Funding Societies · Karier": (
        "fundingsocieties",
        "Funding Societies | Modalku Group",
    ),
    "Techconnect · Karier": ("techconnect", "Techconnect.id"),
    "Cube · Karier": ("cube-asia", "Cube"),
}
WIDGET = "https://apply.workable.com/api/v1/widget/accounts/"
INVALID = (KeyError, TypeError, ValueError, AttributeError, IndexError, RecursionError)


def required(x):
    if not isinstance(x, str) or not clean(x):
        raise ValueError
    return clean(x)


def closing_date(text):
    found = re.search(
        r"\b(?:application deadline|closing date|deadline|batas akhir (?:pendaftaran|lamaran))\s*[:\-]?\s*(\d{1,2} [a-z]+ \d{4})\b",
        text,
        re.I,
    )
    if found:
        day = found[1]
        if parsed := date_id(day):
            return parsed
        for fmt in ("%d %B %Y", "%d %b %Y"):
            try:
                return datetime.strptime(day, fmt).date().isoformat()
            except ValueError:
                continue
        raise ValueError


def record(source, company, title, url, city, posted, description, employment, level):
    desc = required(
        BeautifulSoup(unescape(required(description)), "html.parser").get_text(" ")
    )
    date = sourced_date(posted)
    if not date or date > today().isoformat():
        raise ValueError
    deadline = closing_date(desc)
    if deadline and deadline < date:
        raise ValueError
    if deadline and deadline < today().isoformat():
        return None
    hint = " Entry level" if level.lower() == "entry level" else ""
    fit = match(title, desc + hint, city)
    if fit:
        return dict(
            source=source,
            company=company,
            title=title,
            location=city,
            url=url,
            postedAt=date,
            deadline=deadline,
            evidence=desc[:2600],
            employment=clean(employment),
            verification="verified",
            closed=False,
            **fit,
        )


def workable_row(source, post):
    if required(post["country"]).casefold() != "indonesia":
        return None
    level = clean(post.get("experience"))
    if re.search(r"mid[- ]senior|manager|director|executive|senior", level, re.I):
        return None
    code = required(post["shortcode"])
    if (
        not re.fullmatch("[A-Z0-9]{6,20}", code)
        or post["url"] != "https://apply.workable.com/j/" + code
    ):
        raise ValueError
    return record(
        source,
        WORKABLE[source][1],
        required(post["title"]),
        post["url"],
        clean(post.get("city")) or "Indonesia",
        post["published_on"],
        post["description"],
        post.get("employment_type"),
        level,
    )


def workable(source, client):
    slug, company = WORKABLE[source]
    result = client.for_feed(WIDGET + slug + "?details=true").json()
    if result["name"] != company or not isinstance(result["jobs"], list):
        raise ValueError
    rows = {}
    issue = None
    for post in result["jobs"]:
        try:
            row = workable_row(source, post)
            if row:
                old = rows.setdefault(row["url"], row)
                if old["title"] != row["title"]:
                    raise ValueError
        except INVALID:
            issue = FetchError("parse_error")
    return list(rows.values()), health(len(result["jobs"]), issue)


def allianz_list(html):
    # Only data delivered inside the public Jakarta search page. Do not execute JS.
    marker = re.search(r'"eagerLoadRefineSearch"\s*:\s*(?=\{)', html)
    if not marker:
        raise ValueError
    search = json.JSONDecoder().raw_decode(html, marker.end())[0]
    rows = search["data"]["jobs"]
    if (
        search["status"] != 200
        or not isinstance(rows, list)
        or search["hits"] != len(rows)
        or (not rows and search["totalHits"] != 0)
    ):
        raise ValueError
    return rows


def allianz_url(item):
    title = required(item["title"])
    if (
        item["country"] != "Indonesia"
        or item["city"] != "Jakarta"
        or item["visibilityType"] != "External"
        or "external" not in item["jobVisibility"]
        or item["unit"] != "Allianz Indonesia"
        or SENIOR.search(title.lower())
        or item["jobLevel"] not in ("Entry Level", "Student", "Graduate", "Internship")
    ):
        return None
    if not re.fullmatch(r"[0-9]{3,12}", item["jobId"]):
        raise ValueError
    slug = re.sub("[^A-Za-z0-9]+", "-", title).strip("-")
    if not slug:
        raise ValueError
    return DETAIL + item["jobId"] + "/" + slug


def allianz_detail(html, item, url):
    soup = BeautifulSoup(html, "html.parser")
    link = soup.select_one('link[rel="canonical"]')
    if not link or link.get("href") != url or url != allianz_url(item):
        raise ValueError
    for tag in soup.select('script[type="application/ld+json"]'):
        data = json.loads(tag.string)
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue
        address = data["jobLocation"]["address"]
        if (
            data["identifier"]["value"] != item["jobId"]
            or data["title"] != item["title"]
            or address["addressCountry"] != "Indonesia"
            or address["addressLocality"] != "Jakarta"
            or sourced_date(data["datePosted"]) != sourced_date(item["postedDate"])
        ):
            raise ValueError
        if data.get("validThrough"):
            expiry = sourced_date(data["validThrough"])
            if not expiry:
                raise ValueError
            if expiry < today().isoformat():
                return None
        row = record(
            ALLIANZ,
            "Allianz Indonesia",
            data["title"],
            url,
            "Jakarta",
            data["datePosted"],
            data["description"],
            data.get("employmentType"),
            item["jobLevel"],
        )
        if row and data.get("validThrough"):
            row["deadline"] = min(row.get("deadline") or expiry, expiry)
        return row
    raise ValueError


def allianz():
    client = Client(4)
    rows = allianz_list(client.for_feed(LIST).text)
    jobs, issue, checked = [], None, 0
    for item in rows:
        try:
            url = allianz_url(item)
            if not url:
                continue
            checked += 1
            job = allianz_detail(client.get(url).text, item, url)
            if job:
                jobs.append(job)
        except FetchError as error:
            issue = error
            if error.code not in (404, 410) or error.wait:
                break
        except INVALID:
            issue = FetchError("parse_error")
        if checked >= 5:
            break
    return jobs, {**health(checked, issue), "discovered": len(rows)}
