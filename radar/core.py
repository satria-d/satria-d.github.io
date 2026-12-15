import re
from datetime import UTC, date, datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

WIB = timezone(timedelta(hours=7))
PROVIDERS = {
    "linkedin.com": "LinkedIn",
    "jobstreet.com": "JobStreet",
    "glints.com": "Glints",
    "kalibrr.id": "Kalibrr",
    "kalibrr.com": "Kalibrr",
    "dealls.com": "Dealls",
}


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def today():
    return datetime.now(WIB).date()


def clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def canonical(url):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.username is not None
        or u.password is not None
        or not u.hostname
        or u.port not in (None, 443)
        or "\\" in url
        or any(c.isspace() for c in url)
    ):
        raise ValueError("HTTPS required")
    ignored = {
        "trk",
        "trackingid",
        "refid",
        "ref",
        "source",
        "origin",
        "type",
        "traceinfo",
        "trid",
    }
    q = [
        (k, v)
        for k, v in parse_qsl(u.query)
        if not k.lower().startswith("utm_") and k.lower() not in ignored
    ]
    return urlunsplit(
        (u.scheme, u.netloc.lower(), u.path.rstrip("/") or "/", urlencode(q), "")
    )


def source(url):
    host = urlsplit(url).hostname or ""
    return next(
        (
            name
            for domain, name in PROVIDERS.items()
            if host == domain or host.endswith("." + domain)
        ),
        "Karier perusahaan",
    )


def sourced_date(value):
    if not value or not isinstance(value, str):
        return None
    try:
        if len(value) == 10:
            return date.fromisoformat(value).isoformat()
        if len(value) < 16 or value[10] not in ("T", " "):
            return None
        moment = datetime.fromisoformat(value)
        if moment.tzinfo:
            moment = moment.astimezone(WIB)
        return moment.date().isoformat()
    except (ValueError, OverflowError):
        return None


def match(title, description, location):
    title, description, location = (
        clean(x).lower() for x in (title, description, location)
    )
    if re.search(
        r"\b(senior|sr\.?|principal|head|director|vp|chief|manager|supervisor|lead)\b",
        title,
    ) and not re.search(r"junior|trainee|management development", title):
        return None
    required = re.findall(
        r"(?:minimum|minimal|min\.?|at least|minimum of)\s*(\d+)\s*(?:[-–]\s*\d+)?\s*\+?\s*(?:years?|tahun)",
        description,
    )
    ranges = re.findall(
        r"\b(\d+)\s*[-–]\s*(\d+)\s*(?:years?|tahun)(?:\s+of)?\s*(?:relevant |working |work )?(?:experience|pengalaman)",
        description,
    )
    # Avoid counting the upper bound of a range as an independent minimum.
    single = re.sub(r"\b(\d+)\s*[-–]\s*\d+(?=\s*(?:years?|tahun))", r"\1", description)
    direct = re.findall(
        r"\b(\d+)\+?\s*(?:years?|tahun)(?:\s+of)?\s*(?:relevant |working |work |professional )?(?:experience|pengalaman)",
        single,
    )
    if (
        any(int(n) > 2 for n in required)
        or any(int(a) > 2 for a, b in ranges)
        or any(int(n) > 2 for n in direct)
    ):
        return None
    early = (
        bool(
            re.search(
                r"fresh\s*grad|lulusan baru|recent graduate|no (?:prior )?(?:professional )?experience|entry.level|pengalaman kurang dari",
                description + " " + title,
            )
        )
        or any(int(n) <= 2 for n in required)
        or any(int(a) <= 2 for a, b in ranges)
    )
    if not early:
        return None
    if not re.search(
        r"indonesia|jakarta|bandung|tangerang|bogor|bekasi|surabaya|depok|semarang|yogyakarta|bali|medan|makassar|remote",
        location,
    ):
        return None
    if re.search(
        r"odp|bflp|management trainee|bankers trainee|graduate program|graduate programme|officer development|management development|wealth management program",
        title,
    ):
        category = "MT / ODP"
    elif re.search(r"actuar|aktuar|underwrit|insurance pricing", title):
        category = "Aktuaria"
    elif re.search(
        r"risk|risiko|credit analyst|credit reviewer|analis kredit|credit scoring",
        title,
    ):
        category = "Risk & Kredit"
    elif re.search(
        r"data analyst|data analytics|data scientist|business intelligence|business analyst|reporting analyst|analis data|data reporting",
        title,
    ):
        category = "Data & BI"
    elif re.search(
        r"banking|credit operation|loan operation|market operations|settlement|teller|frontliner|staf perbankan",
        title,
    ):
        category = "Perbankan"
    else:
        return None
    score = (
        75
        + (
            10
            if re.search(
                r"mathematics|matematika|statistics|statistika|any major|semua jurusan",
                description,
            )
            else 0
        )
        + (5 if re.search("bandung|jakarta|remote", location) else 0)
    )
    return {
        "category": category,
        "match": score,
        "eligibility": "Fresh graduate / minimum pengalaman ≤2 tahun; cek persyaratan lengkap sumber.",
    }


def url_of(job):
    try:
        return (
            canonical(job["url"])
            if isinstance(job, dict) and isinstance(job.get("url"), str)
            else None
        )
    except (ValueError, TypeError, UnicodeError):
        return None


def valid_job(job):
    return bool(
        url_of(job)
        and all(
            isinstance(job.get(k), str) and job[k].strip() for k in ("title", "company")
        )
        and isinstance(job.get("closed", False), bool)
        and all(
            job.get(k) is None or sourced_date(job[k]) == job[k]
            for k in ("postedAt", "deadline")
        )
        and (
            job.get("match") is None
            or type(job["match"]) in (int, float)
            and 0 <= job["match"] <= 100
        )
    )


def merge(previous, updates, timestamp):
    # Never silently drop a legacy row, even on canonical URL collisions.
    rows = [dict(j) if isinstance(j, dict) else j for j in previous]
    by_url = {url_of(j): j for j in rows if url_of(j)}
    for incoming in updates:
        if not valid_job(incoming):
            continue
        url = url_of(incoming)
        old = by_url.get(url, {})
        row = {**old, **{k: v for k, v in incoming.items() if v is not None}}
        # Missing dates are never replaced by discovery dates; exact dates beat approximate ones.
        if (
            old.get("postedAt")
            and not old.get("postedApprox")
            and incoming.get("postedApprox")
        ):
            row["postedAt"] = old["postedAt"]
            row["postedApprox"] = False
        row.update(
            url=url,
            firstSeen=old.get("firstSeen") or timestamp,
            lastSeen=timestamp,
            lastVerified=timestamp,
        )
        if old:
            old.update(row)
        else:
            rows.append(row)
            by_url[url] = row
    # Expiry is based on the source's date, never on fetch failure or absence from a feed.
    for row in rows:
        if not isinstance(row, dict):
            continue
        deadline = sourced_date(row.get("deadline"))
        if deadline and deadline == row["deadline"] and deadline < today().isoformat():
            row["closed"] = True
    return rows


def key(job):
    company = re.sub(
        r"\b(pt|tbk|persero|ltd|limited)\b", "", job.get("company", "").lower()
    )
    title = re.sub(
        r"\s*\((data analytics|banking operations|management trainee)\)\s*",
        "",
        job.get("title", "").lower(),
    )
    city = job.get("location", "").lower()
    if "jakarta" in city:
        city = "jakarta"
    return re.sub(r"[^a-z0-9]", "", company + ":" + title + ":" + city)


def deduplicate(jobs):
    groups = {}
    for j in sorted(
        jobs, key=lambda x: (bool(x.get("closed")), x.get("source") == "LinkedIn")
    ):
        k = key(j)
        if k not in groups:
            groups[k] = dict(j)
        else:
            existing = groups[k]
            for field in ("salary", "deadline", "postedAt", "employment"):
                if not existing.get(field) and j.get(field):
                    existing[field] = j[field]
    return list(groups.values())
