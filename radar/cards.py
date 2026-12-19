"""Kalibrr discovery from public result cards, without requests to detail pages."""

import re
from urllib.parse import urljoin, urlsplit

from radar.boards import detail_url
from radar.core import canonical, clean, eligible_location, match
from radar.http_client import FetchError, origin


def parse_card(heading, url):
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
        fit = match(title, body, place)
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
            **fit,
        )


def cards(soup, board):
    rows = {}
    for heading in soup.select("h2"):
        a = heading.select_one("a[href]") or heading.find_parent("a", href=True)
        if not a:
            continue
        try:
            url = canonical(urljoin(board, a["href"]))
            if origin(url) != origin(board) or not detail_url("Kalibrr", url):
                continue
            job = parse_card(heading, url)
            if job is not None:
                rows[url] = job
        except (TypeError, ValueError, FetchError):
            continue
    return rows
