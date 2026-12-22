"""Bounded read-only search on two Indonesian public job services."""

import re
import time
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from radar.boards import date_id
from radar.collect import health
from radar.core import (
    ADVISORY,
    DOMESTIC,
    PROGRAM,
    SENIOR,
    canonical,
    clean,
    excluded_employer,
    finance_category,
    match,
    sourced_date,
    today,
)
from radar.http_client import Client, FetchError
from radar.published import Published

LOKR = "Lokr"
FUNGSI = "Fungsi.id"
ENDPOINTS = {LOKR: "https://lokr.id/mcp", FUNGSI: "https://api.fungsi.id/mcp"}
QUERIES = (
    "actuarial",
    "graduate program",
    "credit analyst",
    "management trainee",
    "underwriting",
    "bankers trainee",
    "officer development",
    "risk analyst",
    "business intelligence",
    "data analyst",
    "finance analyst",
    "banking",
    "actuary",
    "aktuaria",
    "insurance analyst",
    "corporate banking",
    "credit risk",
    "treasury",
    "investment banking",
    "banking operations",
    "graduate analyst",
    "management associate",
    "business analyst",
    "consulting",
)
INVALID = (KeyError, TypeError, ValueError, AttributeError, IndexError)


def field(value):
    if not isinstance(value, str) or not clean(value):
        raise ValueError
    return clean(value)


def identity(name, row):
    url = canonical(field(row["url"]))
    if name == LOKR:
        parsed = urlsplit(url)
        if parsed.netloc != "lokr.id" or not re.fullmatch(
            r"/job-opening/[\w-]{1,260}", parsed.path
        ):
            raise ValueError
        return url, field(row["judul"]), field(row["perusahaan"]), field(row["lokasi"])
    slug = field(row["slug"])
    if not re.fullmatch(r"[\w-]{1,260}", slug) or url != "https://fungsi.id/" + slug:
        raise ValueError
    company = row["company"]
    if isinstance(company, dict):
        company = company["name"]
    return (
        url,
        field(row["title"]),
        field(company),
        field(row.get("city") or row.get("province")),
    )


def rank(title, company):
    if excluded_employer(company) or re.search(
        r"\b(?:warehouse|fleet management associate|medical underwriter)\b", title, re.I
    ):
        return None
    title = clean(re.sub(r"[-–—/&]+", " ", title.lower()))
    if SENIOR.search(title) or re.search(
        r"\b(?:sales|marketing|engineer|agent|collector|telesales|developer)\b", title
    ):
        return
    category = finance_category(title, company.lower())
    if category == "Aktuaria" or re.search(
        r"\b(?:reserving|valuasi aktuaria)\b", title
    ):
        return 0
    if PROGRAM.search(title) or category in ("Underwriting", "Asuransi"):
        return 1
    if (
        ADVISORY.search(title)
        or category
        or re.search(
            r"\b(?:banking|teller|credit operations?|loan operations?|financial analyst|finance analyst|business analyst|analyst data|data analyst|business intelligence)\b",
            title,
        )
    ):
        return 2


def detail(name, row, data):
    url, title, company, location = identity(name, row)
    if identity(name, data) != (url, title, company, location):
        raise ValueError
    if name == LOKR:
        if type(data["masih_dibuka"]) is not bool:
            raise ValueError
        if not data["masih_dibuka"]:
            return
        qualifications = data.get("kualifikasi", [])
        if not isinstance(qualifications, list):
            raise ValueError
        desc = " ".join([field(data["deskripsi"]), *map(field, qualifications)])
        if not qualifications and not re.search(
            r"pengalaman|experience|graduate|lulusan|syarat|qualification|requirements",
            desc,
            re.I,
        ):
            return
        raw = data.get("diposting")
    else:
        if data["status"] != "open":
            if data["status"] in ("closed", "expired"):
                return
            raise ValueError
        desc = field(
            BeautifulSoup(field(data["description"]), "html.parser").get_text(" ")
        )
        raw = data.get("published")
    posted = sourced_date(raw) or (date_id(raw) if isinstance(raw, str) else None)
    if (posted and posted > today().isoformat()) or (raw and not posted):
        raise ValueError
    fit = match(title, desc, location)
    if fit:
        return dict(
            url=url,
            source=name,
            title=title,
            company=company,
            location=location,
            verification="verified",
            closed=False,
            postedAt=posted,
            postedApprox=False if posted else None,
            reason=fit["eligibility"] + " Periksa syarat pada " + name + ".",
            **fit,
        )


def search(name, rotation=0):
    problem = None
    candidates = {}
    checked = 0
    completed = 0
    found = []
    try:
        client = Client(4)
        client.end = time.monotonic() + (365 if name == LOKR else 230)
        api = Published(client, ENDPOINTS[name])
        # Interleave details so a slow final search cannot discard every lead.
        limit = 55 if name == LOKR else 24
        pending = {}
        queries = list(QUERIES)
        if name == LOKR and rotation % 4 == 2:
            # Rotate sector and employer searches to reach beyond the first ten
            # national results. These terms discover new listings, never seed IDs.
            queries = [
                "actuarial",
                "credit risk",
                "business intelligence",
                "management trainee",
                "banking",
                "insurance",
                "finance analyst",
                "graduate program",
                "BRI Finance",
                "SeaBank",
                "CIMB Niaga",
                "Mandiri Tunas Finance",
                "WOM Finance",
                "MUFG",
                "BFI Finance",
                "Aon",
                "Shopee",
                "data analyst intern",
                "consulting",
                "risk management",
                "underwriting",
                "business analyst",
                "corporate banking",
                "officer development",
            ]
        elif rotation % 2 and len(queries) == 24:
            queries[8:] = [
                "actuarial pricing",
                "insurance",
                "analis kredit",
                "risk management",
                "graduate trainee",
                "bank operations",
                "global market operations",
                "trade finance",
                "data analyst",
                "business intelligence",
                "ODP",
                "bank trainee",
                "financial analyst",
                "future leaders",
                "teller",
                "advisory",
            ]
        for start in range(0, len(queries), 4):
            for query in queries[start : start + 4]:
                try:
                    if name == LOKR:
                        # A city filter is supported by Lokr but not by every provider.
                        args = {"kata_kunci": query}
                        if query in (
                            "management trainee",
                            "data analyst",
                        ) and rotation % 4 in (1, 2):
                            args["kota"] = "Bandung"
                        rows = api.read("cari_lowongan", **args)["lowongan"]
                    else:
                        rows = api.read("search_jobs", query=query)["jobs"]
                    if not isinstance(rows, list):
                        raise ValueError
                    completed += 1
                except INVALID:
                    problem = FetchError("parse_error")
                    continue
                for index, row in enumerate(rows[:20]):
                    try:
                        url, title, company, location = identity(name, row)
                        priority = rank(title, company)
                        if priority is not None and DOMESTIC.search(location):
                            if url not in candidates:
                                candidates[url] = row
                                pending[url] = (priority, index, row)
                    except INVALID:
                        problem = FetchError("parse_error")
            end = (
                limit
                if start + 4 >= len(queries)
                else (start + 4) * limit // len(queries)
            )
            for url in sorted(pending, key=lambda k: pending[k][:2])[: end - checked]:
                _, _, row = pending.pop(url)
                checked += 1
                try:
                    if name == LOKR:
                        data = api.read("detail_lowongan", lowongan=row["url"])
                    else:
                        data = api.read("get_job", slug=row["slug"])
                    job = detail(name, row, data)
                    if job:
                        found.append(job)
                except INVALID:
                    problem = FetchError("parse_error")
                except FetchError as err:
                    if err.state != "parse_error" and (
                        err.code not in (404, 410) or err.wait
                    ):
                        raise
                    problem = err
    except FetchError as err:
        problem = err
    except INVALID:
        problem = FetchError("parse_error")
    return found, {
        **health(checked, problem),
        "discovered": len(candidates),
        "completedQueries": completed,
        "rotation": rotation % 4,
    }
