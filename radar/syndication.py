"""Read publisher metadata from public search RSS. Never request outbound targets."""

import re
from datetime import timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from defusedxml import ElementTree as XML
from defusedxml.common import DefusedXmlException

from radar.boards import closing_date, date_id
from radar.collect import CLOSED, health
from radar.core import clean, excluded_employer, key, match, sourced_date, today
from radar.employers import INVALID
from radar.http_client import Client, FetchError

NAME = "Info Loker Banten"
ROOT = "https://infolokerbanten.com/"
TERMS = (
    "data analyst",
    "management trainee",
    "actuarial",
    "graduate program",
    "credit analyst",
    "aktuaria",
    "business intelligence",
)
LINK = re.compile(r"https://id\.jobstreet\.com/(?:id/)?job/([1-9][0-9]{5,11})/?")
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"


def parse_item(item):
    article = (item.findtext("link") or "").partition("?")[0]
    if not re.fullmatch(r"https://infolokerbanten\.com/[a-z0-9-]{4,300}/?", article):
        raise ValueError
    html = item.findtext(CONTENT)
    if not html or len(html) > 150000:
        raise ValueError
    body = BeautifulSoup(html, "html.parser")
    related = next(
        (h for h in body.select("h2,h3") if "lowongan terkait" in h.get_text().lower()),
        None,
    )
    if related:
        for sibling in list(related.next_siblings):
            sibling.extract()
    links = {a["href"] for a in body.select("a[href]") if LINK.fullmatch(a["href"])}
    if len(links) != 1:
        return None, None
    url = links.pop()
    uid = LINK.fullmatch(url)[1]
    fields = {}
    for li in body.select("li"):
        label, _, value = clean(li.get_text(" ")).partition(":")
        if label.casefold() in (
            "posisi",
            "perusahaan",
            "penempatan",
            "tanggal posting",
        ):
            if (
                label.casefold() in fields
                or not value.strip()
                or len(value) > 170
                or re.search(r"@|https?://|[<>]", value)
            ):
                return uid, None
            fields[label.casefold()] = value.strip()
    if len(fields) != 4:
        return uid, None
    title, company, city, raw = (
        fields[k] for k in ("posisi", "perusahaan", "penempatan", "tanggal posting")
    )
    posted = sourced_date(raw) or date_id(raw)
    if (
        not posted
        or not (today() - timedelta(days=14)).isoformat()
        <= posted
        <= today().isoformat()
    ):
        return uid, None
    if excluded_employer(company) or re.search(
        r"\b(?:vplus|vifx?|viction|forex|berjangka|futures)\b", company, re.IGNORECASE
    ):
        return uid, None
    desc = clean(body.get_text(" "))
    # A prompt to apply before the closing date is not a notice of closure.
    state = re.sub(
        r"\bsebelum (?:lowongan|lamaran) (?:ini )?ditutup\b",
        "",
        desc,
        flags=re.IGNORECASE,
    )
    if CLOSED.search(state) or re.search(
        r"lowongan (?:ini )?(?:sudah |telah )?ditutup|lamaran ditutup|expired|tidak diproses lagi",
        state,
        re.IGNORECASE,
    ):
        return uid, None
    deadline = closing_date(desc)
    if deadline and deadline < today().isoformat():
        return uid, None
    qualifications = next(
        (h for h in body.select("h2,h3") if "kualifikasi" in h.get_text().lower()), None
    )
    if not qualifications:
        return uid, None
    requirements = qualifications.find_next_sibling("ul")
    if not requirements or len(clean(requirements.get_text(" "))) < 65:
        return uid, None
    relevant = clean(
        " ".join(
            t.get_text(" ", strip=True) for t in body.select("li") if not t.find("a")
        )
    )
    fit = match(title, relevant, city, allow_review=True)
    if not fit:
        return uid, None
    return uid, dict(
        url=url,
        source=NAME,
        publisher="JobStreet",
        articleUrl=article,
        title=title,
        company=company,
        location=city,
        postedAt=posted,
        postedApprox=True,
        closed=False,
        deadline=deadline,
        verification="snippet",
        applicationUnconfirmed=fit["experienceSignal"] == "title_only",
        **fit,
    )


SECOND = "ButuhKerja.ID"
SECOND_HOME = "https://www.butuhkerja.id/"
SECOND_TERMS = (
    "management trainee",
    "graduate program",
    "actuarial",
    "aktuar",
    "credit analyst",
)
LINKEDIN = re.compile(
    r"https://www\.linkedin\.com/jobs/view/(?:[a-z0-9-]{3,200}-)?([1-9][0-9]{7,13})/?"
)


def referral(item):
    """Preserve an unverified lead, never request the external destination."""
    article = item.findtext("link") or ""
    if not re.fullmatch(r"https://www\.butuhkerja\.id/jobs/[1-9][0-9]{1,10}/", article):
        return None, None
    html = item.findtext(CONTENT) or ""
    if not html or len(html) > 150000:
        raise ValueError
    body = BeautifulSoup(html, "html.parser")
    targets = {
        a["href"]
        for a in body.select("a[href]")
        if LINK.fullmatch(a["href"]) or LINKEDIN.fullmatch(a["href"])
    }
    if len(targets) != 1:
        return None, None
    url = targets.pop()
    board, code = (
        ("JobStreet", LINK.fullmatch(url))
        if LINK.fullmatch(url)
        else ("LinkedIn", LINKEDIN.fullmatch(url))
    )
    uid = board + "-" + code[1]
    stamp = parsedate_to_datetime(item.findtext("pubDate") or "")
    if not stamp.tzinfo:
        raise ValueError
    posted = sourced_date(stamp.isoformat())
    if (
        not posted
        or not (today() - timedelta(days=30)).isoformat()
        <= posted
        <= today().isoformat()
    ):
        return uid, None
    company = clean(item.findtext("title"))
    if len(body.select("h3")) != 1 or len(body.select("h2")) != 1:
        return uid, None
    if clean(body.h2.get_text(" ")) != "Lowongan Kerja " + company:
        return uid, None
    title = clean(body.h3.get_text(" "))
    if any(
        not s or len(s) > 155 or re.search(r"[<>@]|https?://", s)
        for s in [title, company]
    ) or excluded_employer(company):
        return uid, None
    desc = clean(
        " ".join(
            x.get_text(" ", strip=True) for x in body.select("li") if not x.find("a")
        )
    )
    if (
        len(desc) < 100
        or CLOSED.search(body.get_text(" "))
        or re.search(
            r"ditutup|expired|berjangka|futures|forex", body.get_text(" "), re.I
        )
    ):
        return uid, None
    place = re.search(
        r"\b(?:South Tangerang|Tangerang Selatan|Bandung|Jakarta|seluruh wilayah Indonesia)\b",
        desc,
        re.I,
    )
    if not place:
        return uid, None
    city = place[0]
    fit = match(title, desc, city)
    deadline = closing_date(clean(body.get_text(" ")))
    if not fit or (deadline and deadline < today().isoformat()):
        return uid, None
    return uid, dict(
        source=SECOND,
        url=url,
        articleUrl=article,
        publisher=board,
        company=company,
        title=title,
        verification="snippet",
        applicationUnconfirmed=True,
        deadline=deadline,
        articlePublished=posted,
        location=city,
        closed=False,
        **fit,
    )


def search(client=None, *, secondary=False):
    root, terms, parser = (
        (SECOND_HOME, SECOND_TERMS, referral)
        if secondary
        else (ROOT, TERMS, parse_item)
    )
    client = client or Client(6)
    rows = {}
    seen = set()
    checked = completed = invalid = 0
    issue = None
    try:
        for term in terms:
            url = root + "?" + urlencode({"s": term, "feed": "rss2"})
            response = client.for_feed(url)
            if response.url != url:
                raise ValueError
            channel = XML.fromstring(response.text, forbid_dtd=True).find("channel")
            if (
                channel is None
                or channel.findtext("link") != root
                or channel.find("{http://www.w3.org/2005/Atom}link").get("href") != url
            ):
                raise ValueError
            entries = channel.findall("item")
            if len(entries) > 20:
                raise ValueError
            completed += 1
            for item in entries:
                checked += 1
                try:
                    uid, row = parser(item)
                    if uid:
                        seen.add(uid)
                    if row:
                        rows.setdefault(uid, row)
                except INVALID:
                    invalid += 1
                    issue = FetchError("parse_error")
    except FetchError as e:
        issue = e
    except (*INVALID, XML.ParseError, DefusedXmlException):
        issue = FetchError("parse_error")
    return list(rows.values()), dict(
        health(checked, issue),
        completedQueries=completed,
        invalidRows=invalid,
        publisherIds=len(seen),
        reviewLinkedIn=sum(
            j.get("publisher") == "LinkedIn" and j.get("applicationUnconfirmed")
            for j in rows.values()
        ),
        reviewJobStreet=sum(
            j.get("publisher") == "JobStreet" and j.get("applicationUnconfirmed")
            for j in rows.values()
        ),
        viaPublisher={
            "JobStreet": len(
                {key(j) for j in rows.values() if not j["applicationUnconfirmed"]}
            )
        },
    )
