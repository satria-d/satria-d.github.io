"""Read public postings embedded on each employer’s own Talentics page."""

import json
import re

from bs4 import BeautifulSoup

from radar.collect import health
from radar.core import clean, match, sourced_date, today
from radar.http_client import Client, FetchError

NAME = "Bank Mandiri · Karier"
BOARD = "https://jobs.talentics.id/pt-bank-mandiri-persero-tbk"


TENANTS = {
    NAME: ("Bank Mandiri", BOARD),
    "BRI · Karier": (
        "Bank Rakyat Indonesia",
        "https://jobs.talentics.id/bank-rakyat-indonesia-4273",
    ),
    "BSI · Karier": (
        "Bank Syariah Indonesia",
        "https://jobs.talentics.id/pt-bank-syariah-indonesia-tbk",
    ),
    "BPJS Kesehatan · Karier": (
        "BPJS Kesehatan",
        "https://jobs.talentics.id/bpjs-kesehatan-9757",
    ),
    "BRI Finance · Karier": ("BRI Finance", "https://jobs.talentics.id/bri-finance"),
    "BFI Finance Jabar · Karier": (
        "BFI Finance",
        "https://jobs.talentics.id/bfi-finance-region-jawa-barat",
    ),
}


def public_rows(html, board=BOARD):
    soup = BeautifulSoup(html, "html.parser")
    canonical = soup.select_one('link[rel="canonical"]')
    if not canonical or canonical.get("href", "").rstrip("/") != board:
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


def vacancy(row, name=NAME):
    company, board = TENANTS[name]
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
        degree = bool(
            re.search(
                r"\b(?:matematika|mathematics|semua jurusan|segala jurusan|all majors|any major)\b",
                desc,
                re.I,
            )
        )
        # Keep specialist streams with missing eligibility in the review queue.
        extra = {}
        if name != NAME:
            if fit["category"] not in {
                "Aktuaria",
                "Graduate Programs",
                "MT / ODP",
                "Risk & Kredit",
                "Perbankan",
                "Asuransi",
                "Underwriting",
                "Data & BI",
            }:
                return None
            if (
                len(loc) > 400
                or not posted
                or not due
                or re.search(
                    r"\b(?:sales|penagihan|marketing|collection agent|relationship manager)\b",
                    title,
                    re.I,
                )
            ):
                return None
            extra = dict(
                requirementsUnconfirmed=not degree
                or fit["experienceSignal"] == "title_only"
            )
        return dict(
            url=board + "/" + row["slug"],
            company=company,
            source=name,
            degreeSignal=degree,
            **extra,
            title=title,
            location=loc,
            postedAt=posted,
            deadline=due,
            verification="verified",
            evidence=desc[:3500],
            closed=False,
            **fit,
        )


def search(name=NAME, client=None):
    client = client or Client(4)
    _, board = TENANTS[name]
    entries = public_rows(client.for_feed(board).text, board)
    jobs = []
    issue = None
    for entry in entries:
        try:
            job = vacancy(entry, name)
            if job:
                jobs.append(job)
        except (KeyError, TypeError, ValueError, AttributeError):
            issue = FetchError("parse_error")
    return jobs, health(len(entries), issue)
