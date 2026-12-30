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
    # Different Jooble routes may refer to the same ad. Keep the original
    # validated URL in the record, use the numeric ID only for identity.
    if u.hostname == "id.jooble.org":
        found = re.fullmatch(r"/(?:jdp|desc|away)/(-?[0-9]{1,24})/?", u.path)
        if found:
            return "https://id.jooble.org/desc/" + found[1]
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
    r"\b(?:indonesia|jakarta|bandung|tangerang|bogor|bekasi|surabaya|depok|semarang|yogyakarta|bali|medan|makassar|jabodetabek|jawa (?:barat|timur|tengah)|west java|south jakarta|batam|malang|bsd city|cimahi|cikarang|karawang|purwakarta|surakarta|pontianak|samarinda|denpasar|pekanbaru|balikpapan|palembang|padang|lampung|solo|jatinangor|cirebon|banten|sleman|banjarmasin|mataram|manado|serang|purwokerto|kediri|kupang|jayapura|banda aceh|jambi|banyuwangi|tasikmalaya|sukabumi|palangkaraya)\b",
    re.IGNORECASE,
)
GLOBAL = re.compile(
    r"^(?:(?:remote|work from home)[ ,/()–-]*)?(?:worldwide|global|anywhere(?: in the world)?|worldwide remote)[ )]*$",
    re.IGNORECASE,
)


def excluded_employer(company):
    return bool(re.search(r"\bbnp[\s.-]*paribas\b", clean(company), re.I))


def eligible_location(location):
    return bool(DOMESTIC.search(clean(location)) or GLOBAL.fullmatch(clean(location)))


NUMBERS = {
    word: str(i)
    for lang in (
        "one two three four five six seven eight nine ten",
        "satu dua tiga empat lima enam tujuh delapan sembilan sepuluh",
    )
    for i, word in enumerate(lang.split(), 1)
}
DURATION = re.compile(
    r"\b(" + "|".join(NUMBERS) + r")(?=\s*\+?\s*(?:years?|yrs?|tahun)\b)"
)
GRADUATE = re.compile(
    r"\b(?:young maybanker program|amplify program(?:me)?|gdp|graduate (?:trainees?|training|analysts?|associates?|scheme|banker|talent|rotational|accelerated|development|program(?:me)?s?|(?:banking|bank|finance|risk|insurance|consulting|actuarial|management|leadership) (?:development )?(?:program(?:me)?s?|analysts?|trainees?))|(?:banking|global) graduate|management associate program(?:me)?s?|future talent|the complete banker)\b"
)
ADVISORY = re.compile(
    r"\b(?:m a transaction diligence|consulting project officer|business transformation (?:intern|analyst|associate)|(?:business|management|financial|finance|risk|strategy|data|deals?|valuation|banking|insurance|analytics) (?:consulting|consultant|advisory)|(?:consulting|advisory|strategy) (?:intern|analyst|associate|consultant)|(?:junior|associate) consultant|konsultan (?:bisnis|keuangan|manajemen))\b"
)
PROGRAM = re.compile(
    GRADUATE.pattern
    + r"|\b(?:odp|bflp|mdp|mt(?! haryono\b)|gdp|management development program(?:me)?|management trainees?|officer development program(?:me)?|graduate (?:management|training|scheme|associate|banker|talent|rotational)|banking graduate|young bankers? program(?:me)?|bank(?:ing)? officer trainee|graduate accelerated|management trainee|management associate|management training|banking trainee|graduate development|officer trainee|future leaders?(?: program(?:me)?| batch)|graduate analyst|banker[s']? trainee|graduate (?:banking |bank |development )?(?:program(?:me)?|trainee)|officer development|management development|wealth management program)\b"
)
INSURANCE = re.compile(
    r"\b(?:insurance|reinsurance|asuransi|reasuransi|aktuar\w*|actuar\w*|mortality|policyholders?|premiums?|premi|ifrs ?17|psak ?117)\b"
)
TECHNICAL = re.compile(
    r"\b(?:pricing|reserving|valuation|valuasi|penetapan premi|cadangan (?:teknis|klaim)|loss reserv\w*|premium calculation|perhitungan premi)\b"
)


def finance_category(title, description=""):
    """Specific job functions first. A degree or employment benefit is insufficient."""
    if re.search(
        r"\b(?:sales|marketer|telesales|telemarketing|agen asuransi|insurance agent|relationship manager)\b",
        title,
    ):
        return None
    if re.search(r"\baml cft monitoring (?:and )?reporting\b", title) and re.search(
        r"\b(?:apu|ppt|anti money laundering|ppatk)\b", description
    ):
        return "Risk & Kredit"
    if re.search(r"\b(?:aktuar|actuar)", title) and not re.search(
        r"\b(?:lecturer|tutor|teacher|recruiter|dosen)\b", title
    ):
        return "Aktuaria"
    if re.search(r"\b(?:kredit|credit|loan|lending)\b", title) and re.search(
        r"underwrit|risk|risiko|analis|analyst|review|assess|scoring|strategy", title
    ):
        return "Risk & Kredit"
    if re.search(r"\bunderwrit|seleksi risiko asuransi", title):
        return "Underwriting"
    if re.search(r"\b(?:reconciliation|rekonsiliasi)\b", title) and re.search(
        r"\b(?:payments?|pembayaran|loans?|pinjaman|bank|banking|merchant|settlement|lending|repayments?|installments?|angsuran)\b",
        title + " " + description,
    ):
        return "Perbankan"
    if re.search(r"\b(?:model(?:l)?ing|pemodelan)\b", title) and re.search(
        r"\b(?:actuarial models?|model aktuaria|actuarial modelling|actuarial modeling|prophet actuarial|actuarial projections?)\b",
        description,
    ):
        return "Aktuaria"
    if TECHNICAL.search(title) and (
        INSURANCE.search(title)
        or re.search(
            r"\b(?:actuar\w*|aktuar\w*|life insurance pricing|pricing (?:of |for )?(?:life|general) insurance|asuransi jiwa|reinsurance|reasuransi|insurance products?|produk asuransi|mortality|premiums?|premi|ifrs ?17|psak ?117)\b",
            description,
        )
    ):
        return "Aktuaria"
    if re.search(
        r"\b(?:insurance (?:analyst|operations?|placement|technical|claims?|broking)|analis asuransi|(?:treaty|facultative) reinsurer|claims? analyst|reasuransi|reinsurance|broking analyst|broker asuransi|general insurance|claim analyst|analis klaim|staf klaim)\b",
        title,
    ):
        return "Asuransi"
    if re.search(
        r"\b(?:analyst|analis|associate|intern|staff|staf|specialist|officer|consultant|konsultan)\b",
        title,
    ):
        if re.search(
            r"\b(?:actuarial (?:pricing|valuation|reserving|modelling|modeling|calculations?|analysis)|valuasi aktuaria|perhitungan (?:premi|cadangan teknis)|loss reserving|cadangan klaim)\b",
            description,
        ):
            return "Aktuaria"
        if re.search(
            r"\b(?:perform|conduct|melakukan) (?:credit (?:assessment|analysis)|analisis kredit)\b",
            description,
        ):
            return "Risk & Kredit"
    if re.search(
        r"\b(?:corporate banking|investment banking|transaction banking|institutional banking|global banking|consumer banking|banking operations?|analis perbankan|operasional kredit|trade operations?|treasury|alm|asset (?:and )?liabilit(?:y|ies) management|tresuri|trade finance|bank(?:ing)? (?:ops|operations?)|operasi(?:onal)? (?:per)?bank(?:an)?|operational banking|layanan perbankan|kliring|clearing officer|back office bank|card operations?|funding operations?)\b",
        title,
    ):
        return "Perbankan"
    if re.search(
        r"\b(?:risk|risiko|resiko|fraud analyst|credit analysis|credit officer)\b",
        title,
    ):
        return "Risk & Kredit"
    return None


SENIOR = re.compile(
    r"\b(?:senior|sr|snr|managerial|supervising|leadership team|group leader|principal|head|director|avp|vp|svp|chief|manager|supervisor|lead|staff engineer|vice president|team leader|leader(?!s? program)|kepala|manajer|spv|fellow|fsai|fsa|fia|fcas)\b"
)
FELLOW = re.compile(
    r"\b(?:fellow(?:ship)?|fsai|fsa|fia|fcas|(?:fully|nearly) qualified actuar\w*|aktuaris bersertifikat)\b"
)
NEGATIVE = re.compile(
    r"\b(?:not open to|not accepting|no|tidak menerima|tidak terbuka (?:untuk|bagi)) (?:fresh[ -]*grad\w*|recent graduates?|new graduates?|lulusan baru)\b|\b(?:fresh[ -]*grad\w*|lulusan baru) (?:are )?(?:not eligible|not welcome|need not apply|tidak diperkenankan)\b"
)


def function_title(title):
    # Deloitte division abbreviation, not the seniority abbreviation "Sr".
    return re.sub(r"^sr\s*&\s*t\b", "srt", clean(title).lower())


def match(title, description, location, *, allow_review=False):
    title = function_title(title)
    description = clean(description).replace("\u200b", " ")
    title, description, location = (
        clean(x).lower() for x in (title, description, location)
    )
    if re.search(
        r"\b(?:warehouse|fleet management associate|project management associate|product management associate|account management associate|wealth management associate)\b",
        title,
    ):
        return None
    if re.search(
        r"\b(?:closed|ditutup|expired|senior manager|sous chef|restaurant crew|barista)\b",
        title,
    ):
        return None
    if not eligible_location(location) or SENIOR.search(title):
        return None
    if re.search(
        r"\b(?:fellow|fsai|fsa|fia|fcas) (?:qualification |certification )?(?:is )?(?:required|mandatory)|\b(?:must be (?:an? )?|wajib )(?:fellow|fsai|fsa|fia|fcas)\b",
        description,
    ):
        return None
    if (
        "actuar" in title + description
        or "aktuar" in title + description
        or TECHNICAL.search(title)
        or INSURANCE.search(title)
    ) and FELLOW.search(description):
        return None
    # Portal tags like "Min. Fresh Grad" can precede a student-only requirement.
    if re.search(
        r"\b(?:currently enrolled in|currently studying (?:in |towards? |for )|sedang menempuh (?:pendidikan|studi)|must (?:be (?:an? )?)?(?:currently enrolled|active student)|min(?:imum)?\.? university student|wajib (?:berstatus )?mahasiswa aktif|mahasiswa aktif saja|students only)\b",
        description,
    ) and not re.search(
        r"\b(?:or|atau|and|dan|maupun) (?:an? )?(?:fresh[ -]*grad|recent graduate|lulusan baru|recently completed)"
        r"|\b(?:fresh[ -]*grad\w*|recent graduates?|lulusan baru) (?:or|atau|are welcome|welcome|dipersilakan)\b",
        description,
    ):
        return None
    if re.search(
        r"\b(?:us|uk|eu|canada|australia|india)[ -]only\b|must (?:reside|be (?:based|located)) in (?:the )?(?:us|united states|uk|canada|india|europe|australia)\b",
        description,
    ):
        return None
    title = clean(re.sub(r"[-–—/&,]+", " ", title))
    if re.search(
        r"\b(?:sales|telesales|telemarketing|banking advisor|insurance agent|agen asuransi)\b",
        title,
    ):
        return None
    if re.search(
        r"\b(?:software|developer|engineer|recruiter|human resources|salesforce|telecollector|collection agent|account executive|marketing|field collector|security guard|bancassurance specialist|safety officer|real estate|clinic|barista|tax consultant|kitchen|chef|restaurant|store leader|shift leader|store operations|outlet|food beverage|retail store|store trainee)\b",
        title,
    ):
        return None
    combined_track = (
        re.fullmatch(r"management trainee operations maintenance", title)
        and re.search(r"\b(?:matematika|mathematics)\b", description)
        and re.search(r"\boperations\s*:", description)
    )
    if not combined_track and re.search(
        r"\b(?:modern trade|merchandiser|quality assurance|mechanic|maintenance|surveyor|cashier|promotor|account payable|front end|back end|full stack|it audit|legal counsel|talent acquisition|audit manager|relationship officer sales)\b",
        title,
    ):
        return None
    # Normalize only spelled-out durations, never ages or numbered degrees.
    description = re.sub(
        DURATION,
        lambda m: NUMBERS[m[0]],
        description,
    )
    description = re.sub(
        r"\b(?:satu|one|dua|two|tiga|three|four|empat|five|lima)(?=\s*(?:-|–|to|sampai)\s*\d+\s*(?:years?|tahun))",
        lambda m: NUMBERS[m[0]],
        description,
    )
    # "Less than one year" is a cap, not a request for one full year.
    description = re.sub(
        r"\b(?:less than 1 year|kurang dari 1 tahun)(?= (?:of )?(?:work |working )?(?:experience|pengalaman))",
        "up to 1 year",
        description,
    )
    # A graduate scheme can accept applicants below three years. Remove only
    # that ceiling so a separate mandatory minimum still wins.
    description = re.sub(
        r"(?<!no )(?<!not )\b(?:less than|under|fewer than) ([23]) years? (?:of )?(?:full[- ]time )?(?:work |working |professional )?experience\b",
        lambda m: f"up to {int(m[1]) - 1} years of experience",
        description,
    )
    description = re.sub(
        r"\b(?:a )?maximum of (?=\d+ (?:years?|yrs?)\b)", "up to ", description
    )
    # In Indonesian the maximum may precede the whole experience clause.
    description = re.sub(
        r"\b(?:maksimal|maksimum|maks\.?) (?:memiliki )?pengalaman(?: kerja)?(?: selama)? ([012]) tahun\b",
        r"pengalaman kerja maksimal \1 tahun",
        description,
    )
    # Keep upper bounds separate from mandatory minimum experience.
    cap = bool(
        re.search(
            r"\b(?:up to|max(?:imum|imal)?\.?|maks(?:imal)?\.?|paling lama|at most)\s*[012]\s*(?:years?|tahun|yrs?|thn)\b",
            description,
        )
    )
    # A cap after "experience" still limits the maximum, even if a modifier
    # such as "working" comes between "maximum" and "experience".
    description = re.sub(
        r"\b(?:maximum|maximal|maksimal) (?:working |work )?experience (?:of )?([012]) years?\b",
        r"up to \1 years of experience",
        description,
    )
    duration = description
    description = re.sub(
        r"\b(?:up to|max(?:imum|imal)?\.?|maks(?:imal)?\.?|paling lama|at most)\s*\d+\s*(?:years?|tahun|yrs?|thn)\b",
        "",
        description,
    )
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
        r"\b(?:lebih dari|more than|over) 2 (?:years?|tahun) (?:of )?(?:relevant )?(?:experience|pengalaman)",
        description,
    ):
        return None
    exp += re.findall(
        r"\b(\d{1,2})\s*\+?\s*(?:[-–—]|to|sampai)?\s*(?:\d+\s*)?(?:years?|tahun|yrs?|thn)(?:['’]s?)?\s+(?:of\s+)?(?:prior |professional |relevant |work |working |industry |banking |actuarial |credit |risk |finance |underwriting |insurance |analytical |data |analysis |related ){0,4}(?:experience|pengalaman)\b",
        description,
    )
    exp += re.findall(
        r"\b(?:pengalaman|berpengalaman|experience)\s+(?:(?:kerja|bekerja|minimal|minimalnya|paling sedikit|min\.?|minimum|at least|selama|of)\s+){0,3}(\d{1,2})\s*(?:sampai|s\.?d\.?|to)\s*\d+\s*(?:years?|tahun|thn)\b",
        description,
    )
    exp += re.findall(
        r"\b(\d{1,2})\+?\s*(?:years?|tahun|yrs?)\s+(?:of )?(?:working )?(?:in|di bidang|di industri)\s+(?:banking|insurance|credit|finance|risk|actuarial|perbankan|asuransi|kredit)\b",
        description,
    )
    exp += re.findall(
        r"\b(?:minimum|at least|minimal|min\.?)\s*(\d+)\s*(?:\(\w+\)\s*)?(?:years?|tahun|yrs?|thn)\b",
        description,
    )
    if re.search(
        r"\b(?:pengalaman(?: kerja)? (?:lebih dari|di atas) 2 tahun|(?:more than|over) 2 years? (?:of )?(?:work |banking |professional |prior )?experience)\b",
        description,
    ):
        return None
    # Ignore age and duration of a programme. Only explicit work requirements count.
    for amount in re.findall(
        r"\b(?:work experience|pengalaman(?: kerja)?|experience)\s*(?:min(?:imum|imal)?\.?|at least)?\s*:?\s*(\d{1,3})\s*(?:months?|bulan)\b|\b(\d{1,3})\s*(?:months?|bulan) (?:of )?(?:work |working |prior )?(?:experience|pengalaman)\b",
        description,
    ):
        exp.append(str((int(amount[0] or amount[1]) + 11) // 12))
    if re.search(
        r"\bat least (?:an? )?(?:undergraduate )?student (?:on|in) (?:their |the )?(?:last|final) semester\b",
        description,
    ) and not re.search(r"(?:or|atau) (?:a )?(?:recent|fresh) grad", description):
        return None
    if re.search(
        r"\b(?:must be|looking for|seeking) (?:an? )?(?:active |current )?(?:undergraduate |university )?student\b",
        description,
    ) and not re.search(r"(?:or|atau) (?:a )?(?:recent|fresh) grad", description):
        return None
    if any(int(n) > 2 for n in exp):
        return None
    if NEGATIVE.search(description) and not any(int(n) > 0 for n in exp):
        return None
    description = duration
    graduating = bool(
        re.search(r"\bopen to applicants graduating from universities\b", description)
    )
    entry = (
        graduating
        or cap
        or bool(
            re.search(
                r"\b(?:less than a year|kurang dari (?:1|satu|se) tahun|kurang dari setahun|fresh[ -]*grad\w*|lulusan baru|baru lulus|recent graduates?|new grad(?:uates?)?|tanpa pengalaman kerja|no (?:prior |previous )?(?:professional )?experience|entry[ -]level|tanpa pengalaman|pengalaman kurang dari [12] tahun)\b",
                description + " " + title,
            )
        )
    )
    program = PROGRAM.search(title)
    junior = re.search(
        r"\b(?:credit analyst program|relationship officer program|junior|jr|intern(?:ship)?|apprentice(?:ship)?|pemagangan|magang|trainee|fresh graduate)\b",
        title,
    )
    # A role with unspecified tenure may only be retained in the review queue.
    relevant_unknown = (
        allow_review
        and title == "data analyst"
        and re.search(r"\b(?:matematika|mathematics)\b", description)
        and "sql" in description
        and "excel" in description
    )
    if not (entry or program or junior or exp or relevant_unknown):
        return None
    finance = finance_category(title, description)
    if (
        re.search(r"\bprogram magang bersama pt a j central asia raya\b", title)
        and "aktuaria" in description
    ):
        category = "Asuransi"
    elif GRADUATE.search(title):
        category = "Graduate Programs"
    elif program and finance != "Aktuaria":
        category = "MT / ODP"
    elif finance:
        category = finance
    elif re.search(
        r"\b(?:agcn|broking) intern\b|\bintern (?:agcn|broking)\b", title
    ) and INSURANCE.search(description):
        category = "Asuransi"
    elif re.search(
        r"\b(?:operations? strategist analyst|market operations?)\b", title
    ) and re.search(
        r"credit|collection|lending|banking|treasury|derivative", description
    ):
        category = "Perbankan"
    elif re.search(
        r"\bclaims? support (?:intern|analyst|officer)\b", title
    ) and INSURANCE.search(description):
        category = "Asuransi"
    elif re.search(
        r"\b(?:operations? performance management|data intern|data visualization|data officer)\b",
        title,
    ) and re.search(
        r"dashboard|data analy|data science|sql|visualisation|visualization",
        description,
    ):
        category = "Data & BI"
    elif (
        re.fullmatch(r"(?:market |quantitative )?research intern", title)
        and "market research" in description
        and "data cleaning" in description
        and re.search(r"tabulation|quantitative|data analys", description)
    ):
        category = "Data & BI"
    elif (
        title == "research analyst"
        and "management consulting" in description
        and "data analysis" in description
    ):
        category = "Consulting & Advisory"
    elif ADVISORY.search(title) or (
        re.search(r"\bproject analyst\b", title)
        and re.search(r"\b(?:consulting|consultancy|our consultants)\b", description)
    ):
        category = "Consulting & Advisory"
    elif re.search(
        r"data analyst|data analytics|data scientist|business intelligence|business analyst|reporting analyst|data operations?|operations? analyst|analyst data|analyst business|business insights|data quality|data management analyst|mis analyst|reporting (?:officer|staff|specialist)|management information system|data (?:processing|support)|analisa data|analitik data|analis data|data reporting|bi analyst|analis bisnis|analytics analyst|insights analyst|business intelligence|business analytics",
        title,
    ):
        category = "Data & BI"
    elif re.search(
        r"banking|finance analyst|analis keuangan|relationship officer program|underwrit|credit operation|financial services|bank operations?|loan processing|credit administration|branch operations?|operasional bank|bank (?:staff|officer)|fund administration|investment analyst|financial planning analyst|loan operation|market operations|settlement|payment operations|reconciliation analyst|loan analyst|treasury analyst|financial analyst|teller|frontliner|staf perbankan",
        title,
    ):
        category = "Perbankan"
    else:
        return None
    score = (
        75
        + (
            5
            if category
            in {
                "Aktuaria",
                "Asuransi",
                "Perbankan",
                "Underwriting",
                "Risk & Kredit",
                "MT / ODP",
                "Graduate Programs",
            }
            else 0
        )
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
    # Explicit acceptance is narrower than the broad early-career matcher.
    # Positive years or professional qualifications override ambiguous graduate hints.
    graduate = bool(
        graduating
        or re.search(
            r"\bfinal.year student\s*/\s*fresh graduate in (?:mathematics|actuarial)\b"
            r"|\bfresh graduates? (?:or final year students from all majors?|dengan gelar sarjana|or early-career professionals with up to [12] years? of work experience)\b"
            r"|\bindividuals who are completing or have recently completed a bachelor.s degree\b",
            description,
        )
        or re.search(r"\bfresh graduates? \(open to all majors\)", description)
        or re.search(
            r"\bgraduates who have completed an accredited university degree\b"
            r"|\beligibility\s*:\s*recent graduates? (?:from |\(class of )?20\d{2}\s*[-–]\s*20\d{2}\)? with up to [12] years? of experience\b"
            r"|\b(?:requirements?|qualifications?)\s*:?\s*fresh graduates? with (?:a |an )?(?:bachelor.s |master.s )?degree\b"
            r"|\b(?:fresh[ -]*grad(?:uate)?s?|recent graduates?|new graduates?|lulusan baru) "
            r"(?:(?:are|is) )?(?:welcome|encouraged to apply|can apply|may apply|eligible to apply|dapat melamar|dipersilakan|diperbolehkan)\b"
            r"|\b(?:open to|terbuka (?:untuk|bagi)|menerima) (?:fresh[ -]*grad(?:uate)?s?|recent graduates?|new graduates?|lulusan baru)\b"
            r"|\b(?:no (?:prior |previous |professional )?experience (?:is )?(?:required|necessary)|tanpa pengalaman kerja)\b",
            description,
        )
        or re.search(
            r"\b(?:fresh[ -]*grad(?:uate)?s?|lulusan baru) (?:are )?(?:also )?(?:welcome|welcomed|encouraged|dipersilakan|dipersilahkan|dapat mendaftar|boleh melamar)\b|\b0\s*[-–]\s*[12] (?:years?|tahun) (?:of )?(?:work )?experience\b",
            description,
        )
        or re.search(
            r"\b(?:(?:ideal|opportunity) for fresh graduates?|student or recent graduate|currently pursuing or recently completed a degree|fresh graduates? or (?:individuals|candidates|professionals) with (?:less than|up to) [12] years?)\b",
            description,
        )
        or re.search(
            r"\b(?:final.year (?:undergraduate )?students?|final semester|mahasiswa tingkat akhir) (?:\([^)]{1,65}\) )?(?:or|atau) (?:fresh[ -]*grad(?:uate)?s?|recent graduates?|lulusan baru)\b"
            r"|\b(?:fresh graduates? atau memiliki pengalaman kerja (?:max|maksimal) [12] tahun|lulusan baru atau mahasiswa tingkat akhir|fresh graduates? or penultimate.year undergraduate students)\b"
            r"|\b(?:usia maksimal untuk lulusan baru|you are a fresh graduate|fresh graduate minimum bachelor|welcome for fresh graduate|fresh graduates? from any major|newly graduates? to join)\b",
            description,
        )
    ) and not NEGATIVE.search(description)
    years = max(map(int, exp), default=0)
    signal = (
        "two_years"
        if years >= 2
        else "one_year"
        if years == 1
        else "graduate"
        if graduate
        else "early_career"
        if entry or exp
        else "title_only"
    )
    eligibility = {
        "graduate": "Iklan menyatakan menerima lulusan baru atau tanpa pengalaman. Cek syarat lainnya pada sumber.",
        "one_year": "Iklan menyebut pengalaman 1 tahun. Periksa apakah wajib atau diutamakan.",
        "two_years": "Iklan menyebut pengalaman 2 tahun. Periksa apakah wajib atau diutamakan.",
        "early_career": "Indikasi awal karier. Penerimaan lulusan baru belum terkonfirmasi.",
        "title_only": "Kandidat berdasarkan judul. Periksa syarat program dan pengalaman pada sumber.",
    }[signal]
    # General skill signals only. Never send a personal profile to a board.
    skills = sum(
        bool(re.search(pattern, description))
        for pattern in (
            r"\b(?:excel|power query|power bi|dashboard\w*)\b",
            r"\b(?:reconcil\w*|rekonsiliasi|merchant|cash management)\b",
            r"\b(?:financial mathematics|matematika keuangan|a10|ujian pai|actuarial exams?)\b",
        )
    )
    score += min(6, 3 * skills) + (3 if "bandung" in location else 0)
    score += {"graduate": 5, "one_year": -3, "two_years": -6, "title_only": -10}.get(
        signal, 0
    )
    score = min(100, score)
    return {
        "actuarialCredential": False,
        "category": category,
        "match": score,
        "eligibility": eligibility,
        "experienceSignal": signal,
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
    protected = {
        url_of(j)
        for j in rows
        if url_of(j) and (j.get("closed") or j.get("verification") != "snippet")
    }
    for incoming in updates:
        if not valid_job(incoming):
            continue
        uid = identity(incoming)
        old = by_url.get(uid, {})
        if incoming.get("publisherClosed") is True:
            # A distributor withdrawing one copy says nothing about the employer.
            # Never create a new entry or advance its last positive observation.
            if (
                old
                and old.get("source") == incoming.get("source")
                and not old.get("closed")
            ):
                old.update(publisherClosed=True, publisherCheckedAt=timestamp)
            continue
        # A summary cannot re-open a closed job or downgrade a detailed verification.
        if incoming.get("verification") == "snippet" and uid[0] in protected:
            continue
        if (
            old
            and old.get("source") != incoming.get("source")
            and incoming.get("verification") == "snippet"
            and incoming.get("applicationUnconfirmed")
            and not old.get("applicationUnconfirmed")
        ):
            # A weaker cross-post must not replace the original publisher's evidence.
            continue
        if incoming.get("verification") != "snippet" or incoming.get("closed"):
            protected.add(uid[0])
        row = {
            **old,
            **{
                k: v
                for k, v in incoming.items()
                if v is not None and (not isinstance(v, str) or v.strip())
            },
        }
        if (
            incoming.get("match") is not None
            and incoming.get("verification") != "snippet"
            and old.get("statusChecked") is True
            and not incoming.get("statusChecked")
        ):
            row["statusChecked"] = False
        # A refreshed portal timestamp must not make an existing posting look new.
        if (
            sourced_date(old.get("postedAt"))
            and not old.get("postedApprox")
            and sourced_date(incoming.get("postedAt"))
            and incoming["postedAt"] > old["postedAt"]
            and old["postedAt"] <= today().isoformat()
        ):
            row["postedAt"] = old["postedAt"]
            row["postedApprox"] = False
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
    """Conservative estimate only. Keep specialties and distinct city combinations."""

    def normalized(field):
        return clean(
            re.sub(r"[\W_]+", " ", clean(job.get(field)).lower().replace("&amp;", "&"))
        )

    company = normalized("company")
    company = re.sub(r"^pt |(?: (?:persero|tbk|limited|ltd))+$", "", company) or company
    location = normalized("location")
    if location == "indonesia kota tidak disebut":
        location = "indonesia"
    if company == "deloitte southeast asia" and "amplify program" in normalized(
        "title"
    ):
        company = "deloitte"
    if company == "bank central asia":
        company = "bca"
    if company == "funding societies modalku group":
        company = "funding societies"
    if company == "straitsx fazz group":
        company = "straitsx"
    city = re.sub(
        r"^(?:location|lokasi) | (?:indonesia|id)$", "", location
    ).removeprefix("kota ")
    if re.fullmatch(
        r"(?:(?:dki|south|north|central|west|east) )?jakarta(?: (?:pusat|selatan|timur|barat|utara))?(?: dki jakarta| jakarta)?",
        city,
    ):
        city = "jakarta"
    if city in {"bandung jawa barat", "bandung west java", "bandung bandung"}:
        city = "bandung"
    # Some portals append the exact office city to the job title.
    title = normalized("title")
    suffix = re.search(r"\(([^()]+)\)\s*$", clean(job.get("title")))
    if (
        suffix
        and city == "jakarta"
        and re.fullmatch(
            r"(?:kota )?jakarta(?: pusat| selatan| utara| timur| barat)?",
            suffix[1].lower(),
        )
    ):
        title = clean(re.sub(r"[\W_]+", " ", job["title"][: suffix.start()].lower()))
    title = re.sub(r"\bprogramme\b", "program", title)
    if (
        company in {"nityo infotech", "nityo infotech indonesia"}
        and city == "jakarta"
        and title
        in {
            "credit analyst english speaker",
            "credit analyst english proficiency required",
        }
    ):
        company, title = "nityo infotech", "credit analyst english"
    # A single Syariah internship is advertised under two spellings.
    if company == "prudential syariah" and city == "jakarta":
        title = re.sub(
            r"^actuary modelling intern$", "actuarial modelling intern", title
        )
    # Kalibrr lists the Jakarta office for these nationwide BCA cohorts.
    # Keep the original location and every URL in the encrypted history.
    if company == "bca" and job.get("source") in {"BCA", "Kalibrr"}:
        if (
            title
            in {"management development program mdp", "wealth management program wmp"}
            and city in {"indonesia", "jakarta"}
        ) or (
            title == "credit analyst program"
            and city in {"bandung jakarta medan semarang surabaya", "jakarta"}
        ):
            city = "bca program"
    return "|".join((company, title, city))


def grouping_key(*batches):
    """Disambiguate a parent-brand repost only with a matching dated subsidiary ad."""
    subsidiary = "prudential syariah|actuarial modelling intern|jakarta"
    parent = "prudential indonesia|actuarial modelling intern|jakarta"
    dates = {
        sourced_date(row.get("postedAt"))
        for batch in batches
        for row in batch
        if isinstance(row, dict)
        and row.get("source") == "Freehire"
        and row.get("publisher") == "workday"
        and not row.get("closed")
        and key(row) == subsidiary
    }
    dates.discard(None)

    def identify(row):
        base = key(row)
        if (
            base == parent
            and row.get("source") == "Lokr"
            and not row.get("closed")
            and sourced_date(row.get("postedAt")) in dates
        ):
            return subsidiary
        return base

    return identify


def deduplicate(jobs):
    jobs = list(jobs)
    identify = grouping_key(jobs)
    groups = {}
    for j in sorted(
        jobs, key=lambda x: (bool(x.get("closed")), x.get("source") == "LinkedIn")
    ):
        k = identify(j)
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
