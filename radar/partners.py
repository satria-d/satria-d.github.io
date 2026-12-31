"""Public RSS discovery. Validate application details separately from publisher links."""

import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from defusedxml import ElementTree as XML
from defusedxml.common import DefusedXmlException

from radar.boards import date_id
from radar.collect import CLOSED, health
from radar.core import WIB, clean, excluded_employer, key, match, today
from radar.direct import text
from radar.early import read
from radar.employers import INVALID, required
from radar.http_client import Client, FetchError
from radar.syndication import CONTENT, LINK

MTF = "Mandiri Tunas Finance"
LAMAR = "Lamar Langsung"
URBAN = "https://www.urbanloker.com/"
RSS = "https://lamarlangsung.com/"
CAREER = "https://careers.mtf.co.id/jobs/"
TERMS = (
    "data analyst",
    "management trainee",
    "aktuaria",
    "credit analyst",
    "matematika",
)
ERRORS = (*INVALID, XML.ParseError, DefusedXmlException, OverflowError)


def articles(client, root, term):
    url = root + "?" + urlencode({"s": term, "feed": "rss2"})
    response = client.for_feed(url)
    if response.url != url:
        raise ValueError
    channel = XML.fromstring(response.text, forbid_dtd=True).find("channel")
    if (
        channel.findtext("link") not in (root, root.rstrip("/"))
        or channel.find("{http://www.w3.org/2005/Atom}link").get("href") != url
        or len(channel.findall("item")) > 20
    ):
        raise ValueError
    for item in channel.findall("item"):
        article = required(item.findtext("link"))
        if not re.fullmatch(
            re.escape(root)
            + (r"job/" if root == URBAN else "")
            + r"[a-z0-9-]{4,300}/?",
            article,
        ):
            raise ValueError
        posted = parsedate_to_datetime(item.findtext("pubDate"))
        if not posted.tzinfo:
            raise ValueError
        yield article, posted.astimezone(WIB).date(), item


def mtf_detail(client, url, headline):
    page = read(client, url)
    if page.select_one('link[rel="canonical"]')["href"] != url:
        raise ValueError
    (script,) = page.select('script[type="application/ld+json"]')
    data = json.loads(script.string)
    title = required(data["title"])
    employer = data["hiringOrganization"]
    address = data["jobLocation"]["address"]
    location = required(address["addressLocality"])
    expiry = datetime.fromisoformat(data["validThrough"])
    if not expiry.tzinfo:
        raise ValueError
    deadline = expiry.astimezone(WIB).date()
    header = text(page.h1.parent.parent)
    stated = re.search(r"Batas lamaran (\d{1,2} [A-Za-z]+ 20\d\d)", header)
    if (
        data["@type"] != "JobPosting"
        or data["url"] != url
        or data["identifier"]["value"] != url.rsplit("/", 1)[1]
        or employer["name"] != MTF
        or address["addressCountry"] != "ID"
        or text(page.h1) != title
        or location not in header
        or not title.removeprefix("MTF - ").casefold() in headline.casefold()
        or not stated
        or date_id(stated[1]) != deadline.isoformat()
    ):
        raise ValueError
    if (
        deadline < today()
        or expiry <= datetime.now(WIB)
        or "Fresh Graduate" not in header
    ):
        return
    if not any(
        text(b) == "Lamar sekarang"
        for b in page.select('button:not([disabled]):not([aria-disabled="true"])')
    ):
        return
    body = BeautifulSoup(required(data["description"]), "html.parser")
    description = text(body)
    requirements = clean(" ".join(text(li) for li in body.select("li")))
    if (
        CLOSED.search(description)
        or "Kualifikasi" not in text(page)
        or not re.search(r"\b(?:semua jurusan|matematika)\b", requirements, re.I)
        or not re.search(r"\bfresh graduate lulusan S1\b", requirements, re.I)
    ):
        return
    fit = match(title, description, location)
    if fit and fit["experienceSignal"] == "graduate":
        return dict(
            **fit,
            source=MTF,
            company=MTF,
            url=url,
            title=title,
            location=location,
            deadline=deadline.isoformat(),
            expiresAt=expiry.isoformat(),
            degreeSignal=True,
            verification="verified",
            closed=False,
            evidence=requirements[:1100],
        )


def mtf(client=None, employer=None):
    client = client or Client(6)
    employer = employer or Client(6)
    rows = {}
    checked = 0
    issue = None
    try:
        for article, posted, item in articles(client, URBAN, "management trainee"):
            headline = required(item.findtext("title"))
            if (
                MTF.lower() not in headline.lower()
                or not 0 <= (today() - posted).days <= 60
            ):
                continue
            checked += 1
            page = read(client, article)
            if page.select_one('link[rel="canonical"]')["href"] != article:
                raise ValueError
            (url,) = {
                a["href"]
                for a in page.select(".application_details a[href]")
                if re.fullmatch(re.escape(CAREER) + r"[1-9]\d{1,9}", a["href"])
            }
            row = mtf_detail(employer, url, headline)
            if row:
                rows[url] = row
            if checked >= 3:
                break
    except FetchError as err:
        issue = err
    except ERRORS:
        issue = FetchError("parse_error")
    return list(rows.values()), health(checked, issue)


def attributed(article, posted, item):
    body = BeautifulSoup(required(item.findtext(CONTENT)), "html.parser")
    links = {
        a["href"].partition("?")[0].partition("#")[0] for a in body.select("a[href]")
    }
    ids = {m[1] for link in links if (m := LINK.fullmatch(link))}
    if len(ids) != 1:
        return None, None
    uid = ids.pop()
    summary = body.select_one(".ll-ringkasan")
    if not summary or not 0 <= (today() - posted).days <= 30:
        return uid, None
    labels = [text(p) for p in summary.find_all("p", recursive=False) if text(p)]
    if len(labels) != 2:
        return uid, None
    title, company = labels
    fields = {}
    for tr in summary.select("tr"):
        label, value = text(tr.th), text(tr.td)
        if label in fields:
            return uid, None
        fields[label] = value
    location = fields.get("Lokasi", "")
    if (
        any(
            not v or len(v) > 170 or re.search(r"@|https?://|[<>]", v)
            for v in (title, company, location)
        )
        or excluded_employer(company)
        or re.search(r"forex|futures|berjangka|vplus|viction", company, re.I)
    ):
        return uid, None
    due = date_id(fields.get("Batas lamaran", ""))
    if not due or due < today().isoformat() or CLOSED.search(text(body)):
        return uid, None
    section = next(
        (h for h in body.select("h2") if text(h).startswith("Kualifikasi")), None
    )
    req = section.find_next_sibling() if section else None
    if not req or req.name != "ul" or len(text(req)) < 60:
        return uid, None
    desc = text(summary) + " " + text(req)
    if not re.search(r"\b(?:matematika|semua jurusan|segala jurusan)\b", desc, re.I):
        return uid, None
    fit = match(title, desc, location)
    if not fit or fit["experienceSignal"] == "title_only":
        return uid, None
    return uid, dict(
        **fit,
        title=title,
        company=company,
        location=location,
        source=LAMAR,
        url="https://id.jobstreet.com/id/job/" + uid,
        publisher="JobStreet",
        articleUrl=article,
        verification="snippet",
        closed=False,
        degreeSignal=True,
        postedAt=posted.isoformat(),
        postedApprox=True,
        deadline=due,
        applicationUnconfirmed=(today() - posted).days > 14,
    )


def lamar(client=None):
    client = client or Client(6)
    rows = {}
    seen = set()
    ids = set()
    completed = 0
    issue = None
    try:
        for term in TERMS:
            for article, posted, item in articles(client, RSS, term):
                if article in seen:
                    continue
                seen.add(article)
                try:
                    uid, row = attributed(article, posted, item)
                    if uid:
                        ids.add(uid)
                    if row:
                        rows.setdefault(uid, row)
                except ERRORS:
                    issue = FetchError("parse_error")
            completed += 1
    except FetchError as err:
        issue = err
    except ERRORS:
        issue = FetchError("parse_error")
    return list(rows.values()), dict(
        health(len(seen), issue),
        completedQueries=completed,
        publisherIds=len(ids),
        viaPublisher={
            "JobStreet": len(
                {key(r) for r in rows.values() if not r["applicationUnconfirmed"]}
            )
        },
    )
