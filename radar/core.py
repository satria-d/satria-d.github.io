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


DOMESTIC = re.compile(
    r"\b(?:indonesia|jakarta|bandung|tangerang|bogor|bekasi|surabaya|depok|semarang|yogyakarta|bali|medan|makassar|jabodetabek|jawa (?:barat|timur|tengah)|west java|south jakarta|batam|malang|bsd city|cimahi|cikarang|karawang|purwakarta|surakarta|pontianak|samarinda|denpasar|pekanbaru|balikpapan|palembang|padang|lampung|solo|jatinangor|cirebon|banten|sleman)\b",
    re.IGNORECASE,
)
GLOBAL = re.compile(
    r"^(?:(?:remote|work from home)[ ,/()–-]*)?(?:worldwide|global|anywhere(?: in the world)?|worldwide remote)[ )]*$",
    re.IGNORECASE,
)


def eligible_location(location):
    return bool(DOMESTIC.search(clean(location)) or GLOBAL.fullmatch(clean(location)))


def match(title, description, location):
    title, description, location = (
        clean(x).lower() for x in (title, description, location)
    )
    if re.search(
        r"\b(?:closed|ditutup|expired|senior manager|sous chef|restaurant crew|barista)\b",
        title,
    ):
        return None
    if not eligible_location(location) or re.search(
        r"\b(senior|sr|principal|head|director|vp|chief|manager|supervisor|lead|staff engineer)\b",
        title,
    ):
        return None
    if re.search(
        r"\b(?:us|uk|eu|canada|australia|india)[ -]only\b|must (?:reside|be (?:based|located)) in (?:the )?(?:us|united states|uk|canada|india|europe|australia)\b",
        description,
    ):
        return None
    # Read the lower end of a range once. Avoid treating a degree duration,
    # company age or a maximum age as a required employment minimum.
    exp = re.findall(
        r"\b(\d{1,3})\s*\+?\s*(?:[-–—]|to|sampai)?\s*(?:\d+\s*)?(?:years?|yrs?|tahun)\b(?:\s+of)?(?:\s+(?:prior|relevant|working|work|professional|related|industry|hands-on)){0,3}\s+(?:experience|pengalaman)\b",
        description,
    )
    exp += re.findall(
        r"(?:minimum(?: of)?|minimal|min\.?|at least|pengalaman(?: kerja)?(?: minimal)?|experience(?: of)?)\s*[:=]?\s*(\d{1,3})\s*(?:[-–—]\s*\d+)?\s*\+?\s*(?:years?|yrs?|tahun)\b",
        description,
    )
    exp += re.findall(
        r"\b(?:berpengalaman|pengalaman(?: bekerja| kerja)?|work experience|experience)\s*(?:selama|minimum|minimal|min\.?|at least|of)?\s*[:=-]?\s*(\d{1,2})\s*(?:[-–—]\s*\d+)?\s*\+?\s*(?:years?|yrs?|tahun|thn)\b",
        description,
    )
    if re.search(
        r"\b(?:min(?:imum)?\.?|at least|lebih dari|more than)\s+(?:three|tiga|four|empat|five|lima)\s+(?:years?|tahun)\b|\b(?:lebih dari|more than|over) 2 (?:years?|tahun) (?:of )?(?:experience|pengalaman)",
        description,
    ):
        return None
    if any(int(n) > 2 for n in exp):
        return None
    entry = bool(
        re.search(
            r"\b(?:fresh[ -]*grad\w*|lulusan baru|baru lulus|recent graduates?|new grad(?:uates?)?|tanpa pengalaman kerja|no (?:prior |previous )?(?:professional )?experience|entry.level|tanpa pengalaman|pengalaman kurang dari [12] tahun)\b",
            description + " " + title,
        )
    )
    program = bool(
        re.search(
            r"\b(?:odp|bflp|mdp|management trainee|management associate|management training|banking trainee|graduate development|officer trainee|future leaders? program|graduate analyst|graduate (?:trainee|programme?)|officer development|management development|credit analyst program|relationship officer program|wealth management program|banker[s']? trainee|junior|intern(?:ship)?|magang)\b",
            title,
        )
    )
    if not (entry or program or exp):
        return None
    if re.search(
        r"\b(?:odp|bflp|mdp|management trainee|management associate|management training|banking trainee|graduate development|officer trainee|future leaders? program|graduate analyst|banker[s\x27]? trainee|graduate programme?|graduate trainee|officer development|management development|wealth management program)\b",
        title,
    ):
        category = "MT / ODP"
    elif re.search(r"actuar|aktuar|insurance pricing|pricing actuary", title):
        category = "Aktuaria"
    elif re.search(
        r"\brisk\b|risiko|resiko|credit analyst|credit reviewer|analis kredit|credit scoring|fraud analyst|credit strategy|credit (?:risk|analysis)|analis risiko|credit assessment|credit underwriting|credit review|credit officer|analis kredit",
        title,
    ):
        category = "Risk & Kredit"
    elif re.search(
        r"data analyst|data analytics|data scientist|business intelligence|business analyst|reporting analyst|data operations?|operations? analyst|analyst data|analyst business|business insights|data quality|data management analyst|mis analyst|reporting (?:officer|staff|specialist)|management information system|data (?:processing|support)|analisa data|analitik data|analis data|data reporting|bi analyst|analis bisnis|analytics analyst|insights analyst|business intelligence|business analytics",
        title,
    ):
        category = "Data & BI"
    elif re.search(
        r"banking|relationship officer program|underwrit|credit operation|financial services|bank operations?|loan processing|credit administration|branch operations?|operasional bank|bank (?:staff|officer)|fund administration|investment analyst|financial planning analyst|loan operation|market operations|settlement|payment operations|reconciliation analyst|loan analyst|treasury analyst|financial analyst|teller|frontliner|staf perbankan",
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
        "eligibility": "Cek syarat program dan pengalaman pada sumber."
        if not entry and not exp
        else "Indikasi fresh graduate atau pengalaman awal. Cek syarat lengkap pada sumber.",
        "experienceEvidence": "explicit" if entry or exp else "title",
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
            job.get(k) is None or isinstance(job[k], str)
            for k in (
                "location",
                "evidence",
                "employment",
                "salary",
                "source",
                "category",
            )
        )
        and not (
            isinstance(job.get("deadline"), str)
            and isinstance(job.get("postedAt"), str)
            and job["deadline"] < job["postedAt"]
        )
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

    # Protect against a recycled link replacing a different historical role.
    def identity(j):
        return (
            url_of(j),
            clean(j.get("company")).casefold(),
            clean(j.get("title")).casefold(),
        )

    by_url = {identity(j): j for j in rows if url_of(j)}
    for incoming in updates:
        if not valid_job(incoming):
            continue
        url = url_of(incoming)
        uid = identity(incoming)
        old = by_url.get(uid, {})
        row = {
            **old,
            **{
                k: v
                for k, v in incoming.items()
                if v is not None and (not isinstance(v, str) or v.strip())
            },
        }
        # Missing dates are never replaced by discovery dates; exact dates beat approximate ones.
        if (
            old.get("postedAt")
            and not old.get("postedApprox")
            and incoming.get("postedApprox")
        ):
            row["postedAt"] = old["postedAt"]
            row["postedApprox"] = False
        if (
            old
            and old.get("evidence")
            and (incoming.get("closed") or not incoming.get("evidence"))
        ):
            row["evidence"] = old["evidence"]
        row.update(
            url=old.get("url") or incoming["url"],
            firstSeen=old.get("firstSeen") or timestamp,
            lastSeen=timestamp,
            lastVerified=timestamp,
        )
        if old:
            old.update(row)
        else:
            rows.append(row)
            by_url[uid] = row
    # Expiry is based on the source's date, never on fetch failure or absence from a feed.
    for row in rows:
        if not url_of(row):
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
    return "|".join(re.sub(r"[^a-z0-9]", "", part) for part in (company, title, city))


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
            # Never import an expired deadline from another posting.
            if bool(existing.get("closed")) != bool(j.get("closed")):
                continue
            for field in ("salary", "employment"):
                if not existing.get(field) and j.get(field):
                    existing[field] = j[field]
    return list(groups.values())
