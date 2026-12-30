"""Source-specific rules for public HTML only. No sessions, forms or internal endpoints."""

import re
from datetime import date, datetime
from urllib.parse import urlsplit

from radar.core import (
    ADVISORY,
    GRADUATE,
    PROGRAM,
    SENIOR,
    clean,
    finance_category,
    function_title,
    match,
    today,
)

# Public search pages only. Each employer has an independent host and budget.
CAREERS = {
    "KPMG": ("https://careersatadvisory.kpmg.co.id/search/", 1),
    "EY": ("https://careers.ey.com/ey/search/", 4),
    "Deloitte": ("https://jobs.sea.deloitte.com/search/", 5),
    "Zurich": ("https://www.careers.zurich.com/search/", 1),
}

# Minimum seconds between requests, maximum details per run.
# Local ceilings. Never replace stricter site directives or Retry-After.
LIMITS = {
    **{name: (4, 9) for name in CAREERS},
    "KPMG": (6, 5),
    "LinkedIn": (4, 6),
    "JobStreet": (4, 6),
    "Glints": (3, 44),
    "Kalibrr": (4, 6),
    "Dealls": (3, 35),
    "Danamon": (3, 10),
    "BCA": (3, 9),
    "Xendit · Karier": (3, 8),
}
PATHS = {
    "KPMG": r"/job/Jakarta-[a-zA-Z0-9-]+/\d+",
    "EY": r"/ey/job/Jakarta-[^/]+/\d+",
    "Deloitte": r"/job/Jakarta-[^/]+/\d+",
    "Zurich": r"/job/Jakarta-[^/]+/\d+",
    "JobStreet": r"/(?:id/)?job/\d+",
    "LinkedIn": r"/jobs/view/[^/]+",
    "Glints": r"/(?:id|sg|vn|my)/(?:en/)?opportunities/(?:jobs|s)/[^/]+/[^/]+",
    "Kalibrr": r"/(?:[a-z]{2}-[A-Z]{2}/)?c/[^/]+/jobs/\d+(?:/[^/]+)?",
    "Dealls": r"/(?:en/)?loker/[^/]+~[^/]+",
    "Danamon": r"/job/[^/]+/\d+",
    "BCA": r"/candidate/id/career/[^/]+",
    "Xendit · Karier": r"/xendit/jobs/\d+",
}


def detail_url(name, url):
    return bool(re.fullmatch(PATHS[name], urlsplit(url).path.rstrip("/"), re.I))


def balanced(candidates, labels):
    """Interleave promising roles before rotation so one search cannot fill the budget."""
    queues = {}
    tail = []
    for url, rank in sorted(candidates.items(), key=lambda pair: pair[1]):
        hint = clean(
            labels.get(url, "") + " " + re.sub(r"[-_/]+", " ", urlsplit(url).path)
        ).lower()
        group = (
            "Graduate Programs"
            if GRADUATE.search(hint)
            else "MT / ODP"
            if PROGRAM.search(hint)
            else finance_category(hint) or "other"
        )
        if rank == 3 or (group == "other" and rank > 1):
            tail.append(url)
        else:
            queues.setdefault(group, []).append(url)
    order = (
        "Aktuaria",
        "Underwriting",
        "Asuransi",
        "Perbankan",
        "Risk & Kredit",
        "Graduate Programs",
        "MT / ODP",
        "other",
    )
    result = []
    for i in range(max(map(len, queues.values()), default=0)):
        for group in order:
            queue = queues.get(group, ())
            if group == "MT / ODP" and i > 0:
                result.extend(queue[2 * i - 1 : 2 * i + 1])
            elif i < len(queue):
                result.append(queue[i])
    return result + tail


def priority(url, label):
    hint = clean(label + " " + urlsplit(url).path.replace("-", " ")).lower()
    if re.search(r"\b(?:senior|director|manager|head|lead|supervisor)\b", hint):
        return 3
    if GRADUATE.search(hint):
        return -1
    if ADVISORY.search(hint):
        return 1
    if re.search(
        r"aktuar|actuar|analis kredit|credit analyst|risk analyst|banking|teller bank|bank teller|underwriting",
        hint,
    ):
        return -1
    if re.search(
        r"trainee|development program|\bodp\b|credit analyst|analis kredit|risk analyst|wealth management",
        hint,
    ):
        return 0
    if re.search(
        r"data (?:analy|operat|management)|business (?:intelligence|analyst)|banking|reporting|analis data|underwrit|credit|risk|fraud|banker|relationship officer",
        hint,
    ):
        return 1
    return 2


MONTHS = "januari februari maret april mei juni juli agustus september oktober november desember".split()


def date_id(value):
    try:
        day, month, year = value.lower().split()
        return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()
    except ValueError:
        return None


def closing_date(text):
    numeric = re.search(
        r"\bposting end date\s*:\s*(\d{1,2}/\d{1,2}/20\d\d)\b", text, re.IGNORECASE
    )
    if numeric:
        # Do not guess when a US and an Indonesian date could mean different days.
        day, month, year = map(int, numeric[1].split("/"))
        if day > 12 or day == month:
            return date(year, month, day).isoformat()
        if month > 12:
            return date(year, day, month).isoformat()
        raise ValueError("Ambiguous posting date")
    found = re.search(
        r"\b(?:application deadline|closing date|deadline|batas akhir (?:pendaftaran|lamaran))\s*[:\-]?\s*(\d{1,2} [a-z]+ \d{4})\b",
        text,
        re.I,
    )
    if found:
        day = found[1]
        if parsed := date_id(day):
            return parsed
        for fmt in ("%d %B %Y", "%d %b %Y"):
            try:
                return datetime.strptime(day, fmt).date().isoformat()
            except ValueError:
                continue
        raise ValueError


def bca(soup):
    title = soup.find("h1")
    if not title:
        return
    body = clean(soup.get_text(" ", strip=True))
    start = body.find(clean(title.get_text(" ", strip=True)))
    if start < 0:
        return
    fresh = "fresh graduate" in body[max(0, start - 80) : start].lower()
    body = body[start:].split("Karir Lainnya")[0]
    sections = re.split(
        r"(Tentang Pekerjaan|Persyaratan|Tahapan Seleksi|Lokasi Tes|Lokasi Penempatan|Informasi Tambahan)",
        body,
        flags=re.I,
    )
    fields = {}
    for k, v in zip(sections[1::2], sections[2::2]):
        fields.setdefault(k.lower(), clean(v))
    if not fields.get("persyaratan") or not fields.get("tentang pekerjaan"):
        return
    location = fields.get("lokasi penempatan", "")
    if not location or location.lower() == "sesuai lokasi tes":
        location = "Indonesia · sesuai penempatan BCA"
    desc = (
        (
            "Terbuka bagi lulusan baru. "
            if fresh or "fresh graduate" in sections[0].lower()
            else ""
        )
        + "Persyaratan: "
        + fields["persyaratan"]
        + " Tentang pekerjaan: "
        + fields["tentang pekerjaan"]
    )
    span = re.search(
        r"(\d{1,2} [a-zA-Z]+ \d{4})\s*[-–—]\s*(\d{1,2} [a-zA-Z]+ \d{4})", sections[0]
    )
    dates = {}
    if span:
        opening, closing = map(date_id, span.groups())
        if (
            not opening
            or not closing
            or closing < opening
            or opening > today().isoformat()
        ):
            return
        dates = {"opensOn": opening, "deadline": closing}
    return ("BCA", location, desc, dates)


def xendit(soup):
    desc = soup.select_one(".job__description")
    location = soup.select_one(
        ".job__location, .job__location div, [data-testid='job-location']"
    )
    if desc and location:
        return (
            "Xendit",
            clean(location.get_text(" ", strip=True)),
            clean(desc.get_text(" ", strip=True)),
            {},
        )


def danamon(soup):
    detail = soup.select_one('[itemprop="description"],.jobdescription')
    if not detail:
        return
    place = soup.select_one(
        '[itemprop="addressLocality"], .jobGeoLocation, .jobLocation, .joblocation, [data-careersite-propertyid="location"]'
    )
    location = clean(place.get_text(" ", strip=True)) if place else ""
    if not location:
        found = re.search(
            r"(?:Location|Lokasi)\s*:\s*(.{2,90}?)(?= Company:| Perusahaan:| Job | PT Bank | $)",
            clean(soup.get_text(" ", strip=True)),
            re.I,
        )
        if found:
            location = found[1]
    if location:
        location = re.sub(r"^(?:Location|Lokasi)\s*:\s*", "", location, flags=re.I)
        return (
            "Bank Danamon",
            location,
            clean(detail.get_text(" ", strip=True)),
            career_date(soup),
        )


def career_priority(label):
    title = clean(re.sub(r"[-–—/&]+", " ", function_title(label))).lower()
    if re.search(r"\btalent pool\b", title):
        return None
    if SENIOR.search(title) or re.search(
        r"\b(?:tax|experienced|medical|doctor|erp|sap|technical consultant)\b", title
    ):
        return None
    if (
        PROGRAM.search(title)
        or finance_category(title)
        or re.search(r"\b(?:reconciliation|rekonsiliasi)\b", title)
    ):
        return -1
    if ADVISORY.search(title) or re.search(
        r"\b(?:data analytics|data analyst|business intelligence|business analyst|analyst|reporting|junior consultant)\b",
        title,
    ):
        return 1


def public_career(name, soup):
    # SuccessFactors renders the job independently from suggested jobs and navigation.
    desc = soup.select_one('[itemprop="description"],.jobdescription')
    city = soup.select_one(
        '[data-careersite-propertyid="city"],[itemprop="addressLocality"],.jobGeoLocation,.jobLocation'
    )
    if not city:
        city = soup.select_one(
            '[itemprop="jobLocation"] [itemprop="streetAddress"],meta[itemprop="streetAddress"]'
        )
    if not desc or not city or not soup.select_one('a.apply[href],a[href*="/apply/"]'):
        return
    dates = career_date(soup)
    if dates.get("postedAt", "") > today().isoformat():
        return
    return (
        name,
        clean(city.get("content") or city.get_text(" ", strip=True)),
        clean(desc.get_text(" ", strip=True)),
        dates,
    )


def career_date(soup):
    dates = {}
    stamp = soup.select_one('[data-careersite-propertyid="date"]')
    if stamp:
        for pattern in ("%b %d, %Y", "%d %b %Y", "%B %d, %Y", "%d %B %Y"):
            try:
                dates["postedAt"] = (
                    datetime.strptime(clean(stamp.get_text()), pattern)
                    .date()
                    .isoformat()
                )
                break
            except ValueError:
                continue
    return dates


def employer_job(name, url, soup):
    parser = {
        "Danamon": danamon,
        "BCA": bca,
        "Xendit · Karier": xendit,
    }.get(name)
    if name in CAREERS:
        result = public_career(name, soup)
    elif parser:
        result = parser(soup)
    else:
        return
    if not result or not soup.h1:
        return
    company, location, description, dates = result
    title = clean(soup.h1.get_text(" ", strip=True))
    if (
        not title
        or not description
        or not location
        or dates.get("postedAt", "") > today().isoformat()
    ):
        return
    # Long employer introductions can push requirements past the display limit.
    evidence = description[:3500]
    if len(description) > 3500:
        sections = list(
            re.finditer(
                r"\b(?:eligibility|requirements|qualifications|what we look for|what you bring)\b",
                description,
                re.IGNORECASE,
            )
        )
        if sections and sections[-1].start() >= 1700:
            start = sections[-1].start()
            evidence = description[:1450] + " […] " + description[start : start + 2045]
    return dict(
        url=url,
        title=title,
        company=company,
        source=name,
        location=location,
        evidence=evidence,
        closed=False,
        verification="verified",
        **dates,
        **(match(title, description, location) or {}),
    )
