"""Read only public postings embedded in the approved employer's career page."""

import json
import re

from bs4 import BeautifulSoup

from radar.collect import health
from radar.core import clean, match, sourced_date, today
from radar.http_client import Client, FetchError

NAME = "Bank Mandiri · Karier"
BOARD = "https://jobs.talentics.id/pt-bank-mandiri-persero-tbk"


def public_rows(html):
    soup = BeautifulSoup(html, "html.parser")
    canonical = soup.select_one('link[rel="canonical"]')
    if not canonical or canonical.get("href", "").rstrip("/") != BOARD:
        raise ValueError
    for tag in soup.select("script:not([src])"):
        marker = re.search(r"(?m)^\s*jobs:\s*(?=\{)", tag.string or "")
        if not marker:
            continue
        # Decode a JSON value, never execute JavaScript or follow pagination URLs.
        data = json.JSONDecoder().raw_decode(tag.string, marker.end())[0]
        if isinstance(data, dict) and isinstance(data.get("data"), list):
            return data["data"][:50]
    raise ValueError


def vacancy(row):
    if (
        row["published"] != 1
        or row["closed"] != 0
        or row["is_force_close"] != 0
        or row.get("closed_at")
    ):
        return None
    if not re.fullmatch(r"[a-z0-9-]{1,180}", row["slug"]):
        raise ValueError
    posted, due = (sourced_date(row.get(k)) for k in ("published_at", "due_date"))
    if (
        (row.get("published_at") and not posted)
        or (row.get("due_date") and not due)
        or (posted and due and posted > due)
    ):
        raise ValueError
    if (posted and posted > today().isoformat()) or (due and due < today().isoformat()):
        return None
    if any(
        not isinstance(row.get(k), str) or not clean(row[k])
        for k in ("title", "description", "location")
    ):
        raise ValueError
    title, loc = clean(row["title"]), clean(row["location"])
    desc = clean(
        BeautifulSoup(
            row["description"] + " " + (row.get("requirements") or ""), "html.parser"
        ).get_text(" ")
    )
    if not desc:
        raise ValueError
    fit = match(title, desc, loc)
    if fit:
        return dict(
            url=BOARD + "/" + row["slug"],
            company="Bank Mandiri",
            source=NAME,
            title=title,
            location=loc,
            postedAt=posted,
            deadline=due,
            verification="verified",
            evidence=desc[:3500],
            closed=False,
            **fit,
        )


def search():
    client = Client(4)
    entries = public_rows(client.for_feed(BOARD).text)
    jobs = []
    issue = None
    for entry in entries:
        try:
            job = vacancy(entry)
            if job:
                jobs.append(job)
        except (KeyError, TypeError, ValueError, AttributeError):
            issue = FetchError("parse_error")
    return jobs, health(len(entries), issue)
