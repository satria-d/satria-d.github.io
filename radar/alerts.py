"""Optional dedicated Gmail label. Extract only vacancy fields. Never follow links."""

import imaplib
import re
import ssl
from datetime import UTC, datetime, timedelta
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from radar.collect import health
from radar.core import clean, eligible_location, match
from radar.http_client import FetchError, origin

NAME = "Notifikasi lowongan"
MAX_BYTES = 384_000
DOMAINS = {
    "linkedin.com": "LinkedIn",
    "jobstreet.com": "JobStreet",
    "seek.com.au": "JobStreet",
}
LINKS = {
    "LinkedIn": (
        {"www.linkedin.com", "id.linkedin.com", "linkedin.com"},
        r"/(?:comm/)?jobs/view/(?:[\w-]+-)?(\d{5,16})/?",
        "https://www.linkedin.com/jobs/view/",
    ),
    "JobStreet": (
        {"id.jobstreet.com"},
        r"/(?:id/)?job/(\d{5,16})/?",
        "https://id.jobstreet.com/job/",
    ),
}


def sender(message):
    author = message.get("From")
    if not author or len(author.addresses) != 1:
        return
    domain = author.addresses[0].domain.lower()
    result = clean(message.get("Authentication-Results")).lower()
    if not result.startswith("mx.google.com;") or not re.search(
        r"\bdmarc=pass\b[^;]*\bheader\.from=" + re.escape(domain) + r"(?:[;\s]|$)",
        result,
    ):
        return
    return next(
        (
            name
            for suffix, name in DOMAINS.items()
            if domain == suffix or domain.endswith("." + suffix)
        ),
        None,
    )


def direct(name, href):
    hosts, pattern, base = LINKS[name]
    try:
        if origin(href) in hosts:
            found = re.fullmatch(pattern, urlsplit(href).path)
            if found:
                return base + found[1]
    except (ValueError, FetchError):
        return


def safe_field(value):
    return 2 <= len(value) <= 140 and not re.search(
        r"@|https?:|www\.|\d{7}|[<>]|unsubscribe|berhenti berlangganan|view job|apply now|lihat lowongan|[\r\n]",
        value,
        re.I,
    )


def parse(raw):
    message = BytesParser(policy=policy.default).parsebytes(raw)
    via = sender(message)
    part = message.get_body(preferencelist=("html",))
    if not via or not part:
        return [], False
    soup = BeautifulSoup(part.get_content(), "html.parser")
    rows = {}
    recognized = False
    for a in soup.select("a[href]")[:250]:
        url = direct(via, a["href"])
        title = clean(a.get_text(" ", strip=True))
        if not url or not safe_field(title):
            continue
        for card in a.find_parents(["td", "tr", "li", "div", "article"], limit=6):
            if len(card.select("a[href]")) > 6:
                break
            ids = {direct(via, l["href"]) for l in card.select("a[href]")} - {None}
            if ids != {url}:
                break
            tail = card.get_text("\n", strip=True).partition(title)[2]
            lines = [clean(x) for x in re.split(r"[\n·•|]", tail) if clean(x)]
            if len(lines) < 2:
                continue
            company, place = lines[:2]
            if (
                not safe_field(company)
                or not safe_field(place)
                or not eligible_location(place)
            ):
                continue
            recognized = True
            fit = match(title, " ".join(lines[2:6]), place)
            if fit:
                rows[url] = dict(
                    company=company,
                    title=title,
                    location=place,
                    url=url,
                    source=NAME,
                    via=via,
                    verification="snippet",
                    closed=False,
                    **fit,
                )
            break
    return list(rows.values()), recognized


def search(credentials):
    user, password = credentials
    if (
        not user
        or not re.fullmatch(r"[\w.+-]+@gmail\.com", user, re.I)
        or not password
        or not re.fullmatch("[a-zA-Z]{16}", password)
    ):
        raise FetchError("configuration")
    rows = []
    checked = 0
    problem = None
    try:
        with imaplib.IMAP4_SSL(
            "imap.gmail.com", 993, ssl_context=ssl.create_default_context(), timeout=8
        ) as mailbox:
            mailbox.login(user, password)
            if mailbox.select("RadarKarier", readonly=True)[0] != "OK":
                raise FetchError("configuration")
            since = (datetime.now(UTC) - timedelta(days=2)).strftime("%d-%b-%Y")
            status, ids = mailbox.uid(
                "SEARCH", None, "SINCE", since, "SMALLER", str(MAX_BYTES)
            )
            if status != "OK":
                raise FetchError("unavailable")
            for uid in ids[0].split()[-12:]:
                status, parts = mailbox.uid(
                    "FETCH", uid, f"(BODY.PEEK[]<0.{MAX_BYTES}>)"
                )
                if status != "OK" or not parts or not isinstance(parts[0], tuple):
                    problem = FetchError("unavailable")
                    break
                checked += 1
                try:
                    jobs, recognized = parse(parts[0][1])
                    if not recognized:
                        problem = FetchError("parse_error")
                    rows.extend(jobs)
                except (
                    ValueError,
                    LookupError,
                    AttributeError,
                    TypeError,
                    RecursionError,
                ):
                    problem = FetchError("parse_error")
    except (imaplib.IMAP4.error, OSError):
        problem = FetchError("unavailable")
    return rows, health(checked, problem)
