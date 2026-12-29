"""Kalibrr discovery from public result cards, without requests to detail pages."""

import json
import re
from datetime import UTC, datetime
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from radar.boards import detail_url
from radar.core import canonical, clean, eligible_location, match, sourced_date
from radar.http_client import FetchError, origin


def embedded_jobs(soup):
    """Public metadata embedded in the same listing HTML. Never request a private endpoint."""
    tag = soup.select_one('script#__NEXT_DATA__[type="application/json"]')
    if not tag:
        return {}
    try:
        jobs = json.loads(tag.string)["props"]["pageProps"]["jobs"]
        if not isinstance(jobs, list):
            return {}
        return {
            str(row["id"]): row
            for row in jobs[:100]
            if isinstance(row, dict) and type(row.get("id")) is int
        }
    except (KeyError, TypeError, ValueError, RecursionError):
        return {}


def enrich(row, url, title, company):
    # Do not trust job order, unrelated recommendations, or private postings.
    fields = urlsplit(url).path.split("/c/")[-1].split("/")
    if (
        row.get("visibility") != "public"
        or clean(row.get("name")).casefold() != title.casefold()
        or clean(row.get("companyName")).casefold() != company.casefold()
        or not isinstance(row.get("company"), dict)
        or row["company"].get("code") != fields[0]
        or str(row.get("id")) != fields[2]
    ):
        return None
    geo = row.get("googleLocation") or {}
    components = geo.get("addressComponents") if isinstance(geo, dict) else None
    if components is not None and (
        not isinstance(components, dict)
        or components.get("country") not in ("Indonesia", "ID")
    ):
        return None
    end = row.get("applicationEndDate")
    if end:
        if not sourced_date(end):
            return None
        expires = datetime.fromisoformat(end)
        if not expires.tzinfo or expires <= datetime.now(UTC):
            return None
    extra = {}
    if end:
        extra["expiresAt"] = end
    desc = row.get("description")
    if isinstance(desc, str):
        evidence = clean(BeautifulSoup(desc, "html.parser").get_text(" "))
        if evidence:
            extra["evidence"] = evidence[:1800]
    extra["listingGraduate"] = row.get("isOpenToFreshGrads") is True
    # activationDate may represent a renewal. It is not a posting date.
    return extra


def parse_card(heading, url, metadata=None):
    title = clean(heading.get_text(" ", strip=True))
    company_path = urlsplit(url).path.split("/jobs/")[0]
    for container in heading.parents:
        if (
            container.name in ("main", "body", "html")
            or len(container.select("h2")) != 1
        ):
            break
        company = next(
            (
                clean(a.get_text(" ", strip=True))
                for a in container.select("a[href]")
                if urlsplit(urljoin(url, a["href"])).path.rstrip("/")
                in (company_path, company_path + "/jobs")
                and a.get_text(strip=True)
            ),
            None,
        )
        if not company or not title:
            continue
        lines = list(container.stripped_strings)
        place = next(
            (
                x
                for x in lines
                if x not in {title, company} and len(x) < 100 and eligible_location(x)
            ),
            None,
        )
        if not place:
            continue
        body = clean(" ".join(lines))
        if re.search(r"\b(?:closed|expired|ditutup|berakhir)\b", body, re.I):
            return {}
        if not re.search(
            r"apply before|lamar sebelum|entry.level|fresh grad|view post|junior|apprentice|internship|lihat lowongan",
            body,
            re.I,
        ):
            continue
        if re.search(
            r"\b(?:supervisor|managerial|director|mid[ -]senior)\b", body, re.I
        ):
            return {}
        extra = {}
        if metadata is not None:
            extra = enrich(metadata, url, title, company)
            if extra is None:
                return {}
        extra["listingEntry"] = bool(
            re.search(r"entry[ -]level|junior, apprentice", body, re.I)
        )
        hint = " Fresh graduates welcome" if extra.get("listingGraduate") else ""
        fit = match(title, body + " " + extra.get("evidence", "") + hint, place)
        if not fit:
            return {}
        return dict(
            url=url,
            title=title,
            company=company,
            location=place,
            verification="snippet",
            source="Kalibrr",
            closed=False,
            **extra,
            **fit,
        )


def cards(soup, board):
    rows = {}
    embedded = embedded_jobs(soup)
    for heading in soup.select("h2"):
        a = heading.select_one("a[href]") or heading.find_parent("a", href=True)
        if not a:
            continue
        try:
            url = canonical(urljoin(board, a["href"]))
            if origin(url) != origin(board) or not detail_url("Kalibrr", url):
                continue
            job_id = urlsplit(url).path.split("/jobs/")[-1].split("/")[0]
            job = parse_card(heading, url, embedded.get(job_id))
            if job is not None:
                rows[url] = job
        except (TypeError, ValueError, FetchError):
            continue
    return rows
