"""Confirm selected older listings against a dated public statement by Lokr."""

import json
import re
from datetime import timedelta

from bs4 import BeautifulSoup

from radar.boards import closing_date, date_id
from radar.collect import CLOSED, nodes
from radar.core import clean, match, sourced_date, today

PUBLIC = re.compile(r"https://lokr\.id/job-opening/[a-z0-9-]{1,230}-([0-9a-f]{12})")
MATH = re.compile(r"\b(?:mathematics|matematika)\b", re.IGNORECASE)
FOCUS = ("Aktuaria", "Graduate Programs")


def eligible(row):
    day = today()
    posted = sourced_date(row.get("postedAt"))
    return bool(
        row.get("source") == "Lokr"
        and row.get("category") in FOCUS
        and row.get("experienceSignal") == "graduate"
        and row.get("verification") == "verified"
        and row.get("degreeSignal") is True
        and not any(
            row.get(k)
            for k in (
                "actuarialCredential",
                "applicationUnconfirmed",
                "staleListing",
                "talentPool",
                "publisherClosed",
                "closed",
                "postedApprox",
                "deadline",
            )
        )
        and posted
        and (day - timedelta(days=90)).isoformat()
        <= posted
        < (day - timedelta(days=30)).isoformat()
        and PUBLIC.fullmatch(row.get("url") or "")
    )


def confirmation(row, response):
    """Fail closed on ambiguity. The index expiry is NOT a company deadline."""
    if not eligible(row) or response.url != row["url"]:
        return None
    soup = BeautifulSoup(response.text, "html.parser")
    (canonical,) = soup.select('link[rel="canonical"]')
    if canonical["href"] != row["url"]:
        return None
    (post,) = [
        obj
        for tag in soup.select('script[type="application/ld+json"]')
        for obj in nodes(json.loads(tag.string))
    ]
    ref = post["identifier"]
    desc = clean(
        BeautifulSoup(post["description"], "html.parser").get_text(" ", strip=True)
    )
    # The API and structured employer excerpt must agree on eligibility.
    fit = match(row["title"], desc, row["location"])
    end = closing_date(desc)
    if (
        not fit
        or fit["experienceSignal"] != "graduate"
        or fit.get("actuarialCredential")
        or (end and end < today().isoformat())
        or post["url"] != row["url"]
        or ref["value"] != PUBLIC.fullmatch(row["url"])[1]
        or ref["name"] != row["company"]
        or post["hiringOrganization"]["name"] != row["company"]
        or post["title"] != row["title"]
        or post["jobLocation"]["address"]["addressLocality"] != row["location"]
        or sourced_date(post["datePosted"]) != row["postedAt"]
        or (sourced_date(post.get("validThrough")) or "") < today().isoformat()
        or not MATH.search(desc)
        or not re.search(
            r"\b(?:fresh graduates?|recent graduates?|lulusan baru)\b",
            desc,
            re.IGNORECASE,
        )
        or CLOSED.search(desc)
        or re.search(
            r"lowongan (?:ini )?(?:sudah |telah )?ditutup|tidak lagi menerima lamaran|applications (?:are )?closed",
            soup.get_text(" ", strip=True),
            re.IGNORECASE,
        )
    ):
        return None
    prefix = "Terverifikasi masih aktif di situs karier resmi "
    (label,) = [
        clean(s.get_text(" ", strip=True))
        for s in soup.select("span")
        if clean(s.get_text(" ", strip=True)).startswith(prefix)
    ]
    if not label.startswith(prefix + row["company"] + " pada "):
        return None
    stamp = date_id(label.removeprefix(prefix + row["company"] + " pada "))
    day = today()
    if (
        stamp
        and max(row["postedAt"], (day - timedelta(days=6)).isoformat())
        <= stamp
        <= day.isoformat()
    ):
        return stamp
    return None
