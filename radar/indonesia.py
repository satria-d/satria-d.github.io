"""Bounded read-only search on two Indonesian public job services."""

import re
import time
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from radar.confirmation import FOCUS, MATH, confirmation, eligible
from radar.boards import closing_date, date_id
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
    function_title,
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
    title = clean(re.sub(r"[-–—/&,]+", " ", function_title(title)))
    if SENIOR.search(title) or re.search(
        r"\b(?:sales|marketing|engineer|agent|collector|telesales|developer)\b", title
    ):
        return
    if re.search(
        r"\b(?:agcn|operations? strategist analyst|market operations?|data intern|reconciliation|rekonsiliasi)\b",
        title,
    ):
        return 1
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
    expiry = closing_date(desc)
    if expiry and posted and expiry < posted:
        raise ValueError
    if expiry and expiry < today().isoformat():
        return None
    fit = match(title, desc, location)
    if fit:
        flags = {}
        if name == LOKR and fit["category"] in FOCUS:
            flags["degreeSignal"] = bool(MATH.search(desc))
            flags["applicationUnconfirmed"] = fit[
                "experienceSignal"
            ] == "title_only" or (
                not flags["degreeSignal"]
                and bool(
                    re.search(
                        r"degree in engineering \(all disciplines|(?:s1|s2) teknik, semua disiplin",
                        desc,
                        re.IGNORECASE,
                    )
                )
            )
            # An unsuccessful recheck must not inherit an earlier positive flag.
            flags["datedConfirmation"] = False
        return dict(
            **flags,
            url=url,
            source=name,
            title=title,
            company=company,
            location=location,
            verification="verified",
            publisherClosed=False,
            closed=False,
            postedAt=posted,
            deadline=expiry,
            postedApprox=False if posted else None,
            reason=fit["eligibility"] + " Periksa syarat pada " + name + ".",
            **fit,
        )


def search(name, rotation=0, old=()):
    known = {
        (j.get("url"), j.get("title"), j.get("company"))
        for j in old
        if isinstance(j, dict)
        and j.get("source") == name
        and not j.get("closed")
        and all(isinstance(j.get(k), str) for k in ("url", "title", "company"))
    }
    problem = None
    candidates = {}
    checked = 0
    completed = 0
    found = []
    proofs = confirmed = 0
    try:
        client = Client(4)
        client.end = time.monotonic() + (365 if name == LOKR else 230)
        api = Published(client, ENDPOINTS[name])
        # Interleave details so a slow final search cannot discard every lead.
        limit = 55 if name == LOKR else 24
        reserve = 36 if name == LOKR else 16
        pending = {}
        queries = list(QUERIES)
        if name == LOKR and rotation % 4 == 2:
            # Rotate sector and employer searches to reach beyond the first ten
            # national results. These terms discover new listings, never seed IDs.
            queries = [
                "credit analyst",
                "complete banker",
                "global market operations",
                "data analyst",
                "future leaders",
                "management trainee",
                "AGCN",
                "operation strategist",
                "actuarial",
                "insurance",
                "business intelligence",
                "credit risk",
                "analis kredit",
                "data analyst intern",
                "banking",
                "consulting",
                "actuarial pricing",
                "graduate program",
                "officer development",
                "underwriting",
                "finance analyst",
                "treasury",
                "graduate analyst",
                "risk management",
            ]
        elif name == LOKR and rotation % 4 == 3:
            # A separate employer pass prevents a nationwide query from
            # exhausting the detail budget before local listings are reached.
            queries = [
                "BRI Finance",
                "SeaBank",
                "CIMB Niaga",
                "NoLimit",
                "Aon",
                "MUFG",
                "Mandiri Tunas Finance",
                "Seven Retail",
                "WOM Finance",
                "Shopee",
                "Cermati",
                "BFI Finance",
                "actuarial",
                "insurance analyst",
                "aktuaria",
                "underwriting",
                "consulting",
                "credit risk",
                "graduate analyst",
                "data analyst",
                "management trainee",
                "officer development",
                "business analyst",
                "treasury",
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
        if name == LOKR and len(queries) == 24:
            # Public national results are truncated. Vary the narrower searches
            # without increasing the request count or replacing Bandung windows.
            variants = (
                {
                    "graduate analyst": "actuarial analyst",
                    "actuary": "actuarial pricing",
                    "insurance analyst": "reinsurance",
                    "banking": "valuation",
                },
                {
                    "teller": "reserving",
                    "insurance": "asuransi jiwa",
                    "advisory": "graduate development",
                },
                {
                    "operation strategist": "modelling",
                    "finance analyst": "management associate",
                    "insurance": "reinsurance",
                },
                {
                    "insurance analyst": "actuarial valuation",
                    "Seven Retail": "actuarial analyst",
                    "Shopee": "actuarial pricing",
                    "Cermati": "graduate program",
                    "business analyst": "graduate development",
                },
            )[rotation % 4]
            queries = [variants.get(query, query) for query in queries]
            # Protect narrow searches from truncation and a slow final batch.
            focus = ["actuarial", "actuarial pricing", "graduate program"]
            queries = focus + [q for q in queries if q not in focus]
        # Reserve time for late queries, then use spare capacity up to the
        # existing per-source cap. Stop before a likely client budget overrun.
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
                else (start + 4) * reserve // len(queries)
            )
            for url in sorted(pending, key=lambda k: pending[k][:2])[: end - checked]:
                if checked >= reserve and client.end - time.monotonic() < 10:
                    break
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
                        if (
                            proofs < 3
                            and eligible(job)
                            and client.end - time.monotonic() > 12
                        ):
                            proofs += 1
                            stamp = confirmation(job, client.for_feed(job["url"]))
                            if stamp:
                                confirmed += 1
                                job.update(
                                    publisherConfirmedOn=stamp, datedConfirmation=True
                                )
                    elif (name == LOKR and data.get("masih_dibuka") is False) or (
                        name == FUNGSI and data.get("status") in ("closed", "expired")
                    ):
                        # detail() validated the canonical identity against the listing.
                        _, title, company, _ = identity(name, row)
                        if (url, title, company) in known:
                            found.append(
                                dict(
                                    url=url,
                                    source=name,
                                    title=title,
                                    company=company,
                                    publisherClosed=True,
                                    closed=False,
                                )
                            )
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
        "proofChecks": proofs,
        "confirmed": confirmed,
        "discovered": len(candidates),
        "completedQueries": completed,
        "pendingDetails": len(pending) if completed else 0,
        "rotation": rotation % 4,
    }
