"""Source-specific rules for public HTML only. No sessions, forms or internal endpoints."""

import re
from datetime import date
from urllib.parse import urlsplit

from radar.core import PROGRAM, clean, finance_category, match, today

# Minimum seconds between requests, maximum details per run.
# Local ceilings. Never replace stricter site directives or Retry-After.
LIMITS = {
    "LinkedIn": (4, 6),
    "JobStreet": (4, 6),
    "Glints": (3, 30),
    "Kalibrr": (4, 6),
    "Dealls": (3, 25),
    "Danamon": (3, 10),
    "BCA": (3, 9),
    "BNP Paribas": (4, 6),
    "Xendit · Karier": (3, 8),
}
PATHS = {
    "JobStreet": r"/(?:id/)?job/\d+",
    "LinkedIn": r"/jobs/view/[^/]+",
    "Glints": r"/(?:id|sg|vn|my)/(?:en/)?opportunities/(?:jobs|s)/[^/]+/[^/]+",
    "Kalibrr": r"/(?:[a-z]{2}-[A-Z]{2}/)?c/[^/]+/jobs/\d+(?:/[^/]+)?",
    "Dealls": r"/(?:en/)?loker/[^/]+~[^/]+",
    "Danamon": r"/job/[^/]+/\d+",
    "BCA": r"/candidate/id/career/[^/]+",
    "BNP Paribas": r"/en/(?:jobs|careers/job-offer)/[^/]+",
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
        group = finance_category(hint) or (
            "MT / ODP" if PROGRAM.search(hint) else "other"
        )
        if rank == 3 or (group == "other" and rank > 1):
            tail.append(url)
        else:
            queues.setdefault(group, []).append(url)
    order = (
        "Aktuaria",
        "Underwriting",
        "Perbankan",
        "Risk & Kredit",
        "MT / ODP",
        "other",
    )
    result = []
    for i in range(max(map(len, queues.values()), default=0)):
        for group in order:
            if i < len(queues.get(group, ())):
                result.append(queues[group][i])
    return result + tail


def priority(url, label):
    hint = clean(label + " " + urlsplit(url).path.replace("-", " ")).lower()
    if re.search(r"\b(?:senior|director|manager|head|lead|supervisor)\b", hint):
        return 3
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


def bca(soup):
    title = soup.find("h1")
    if not title:
        return
    body = clean(soup.get_text(" ", strip=True))
    start = body.find(clean(title.get_text(" ", strip=True)))
    if start < 0:
        return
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
        ("Fresh graduate. " if "fresh graduate" in sections[0].lower() else "")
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
        return "Bank Danamon", location, clean(detail.get_text(" ", strip=True)), {}


def bnpp(soup):
    if not soup.h1:
        return
    title = clean(soup.h1.get_text(" ", strip=True))
    body = clean(soup.get_text(" ", strip=True)).partition(title)[2]
    header, marker, description = body.partition("Apply for this job")
    place = re.search(r"\b(?:[A-Z]{2}-[\w-]+|Indonesia|Jakarta|Bandung)\b", header)
    if marker and place:
        return (
            "BNP Paribas",
            place[0],
            clean(description.split("Apply for this job")[0]),
            {},
        )


def employer_job(name, url, soup):
    parser = {
        "BNP Paribas": bnpp,
        "Danamon": danamon,
        "BCA": bca,
        "Xendit · Karier": xendit,
    }.get(name)
    if not parser:
        return
    result = parser(soup)
    if not result or not soup.h1:
        return
    company, location, description, dates = result
    title = clean(soup.h1.get_text(" ", strip=True))
    if not title or not description or not location:
        return
    return dict(
        url=url,
        title=title,
        company=company,
        source=name,
        location=location,
        evidence=description[:3500],
        closed=False,
        verification="verified",
        **dates,
        **(match(title, description, location) or {}),
    )


def job_sitemap(client, board):
    """Only read an advertised sitemap and its job index, on the same host."""
    from defusedxml import ElementTree

    from radar.core import canonical
    from radar.http_client import FetchError, origin

    def allowed(url):
        try:
            return origin(url) == origin(board) and not urlsplit(url).query
        except (FetchError, ValueError):
            return False

    def read(url):
        xml = client.get(url).text
        try:
            return ElementTree.fromstring(xml, forbid_dtd=True)
        except (ElementTree.ParseError, ValueError):
            raise FetchError("parse_error") from None

    entry = next(
        (u for u in client.robots.sitemaps if allowed(u) and u.endswith(".xml")), None
    )
    if not entry:
        return []
    root = read(entry)
    if root.tag.endswith("sitemapindex"):
        child = next(
            (
                n.text
                for n in root.findall("./{*}sitemap/{*}loc")
                if n.text
                and allowed(n.text)
                and re.search(r"job[^/]*\.xml$", n.text, re.I)
            ),
            None,
        )
        if not child:
            return []
        root = read(child)
    return [
        canonical(n.text)
        for n in root.findall("./{*}url/{*}loc")
        if n.text and allowed(n.text) and detail_url("BNP Paribas", n.text)
    ]
