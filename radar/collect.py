"""Public-source collectors. Errors are recorded and never treated as job closure."""

import json
import re
import time
from html import unescape
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from radar.boards import (
    CAREERS,
    LIMITS,
    balanced,
    career_priority,
    detail_url,
    employer_job,
    priority,
)
from radar.cards import cards
from radar.core import (
    canonical,
    clean,
    match,
    source,
    sourced_date,
    today,
    url_of,
    valid_job,
)
from radar.http_client import Client, FetchError, origin

KALIBRR_EXTRA = (
    "https://www.kalibrr.id/job-board/te/actuary",
    "https://www.kalibrr.id/job-board/te/banking",
    "https://www.kalibrr.id/job-board/te/business-intelligence",
    "https://www.kalibrr.id/job-board/te/insurance",
)
BOARDS = {
    **{
        name: [
            base + "?q=&locationsearch=Jakarta" + (f"&startrow={25 * i}" if i else "")
            for i in range(pages)
        ]
        for name, (base, pages) in CAREERS.items()
    },
    "LinkedIn": [
        "https://www.linkedin.com/jobs/search/?keywords=data%20analyst%20fresh%20graduate&location=Indonesia&f_E=1%2C2&start=0",
        "https://www.linkedin.com/jobs/search/?keywords=actuarial&location=Indonesia&f_E=1%2C2&start=0",
        "https://www.linkedin.com/jobs/search/?keywords=graduate%20banking&location=Indonesia&f_E=1%2C2&start=0",
    ],
    "JobStreet": [
        "https://id.jobstreet.com/data-analyst-fresh-graduate-jobs/in-Jakarta",
        "https://id.jobstreet.com/data-analyst-jobs/in-Bandung-West-Java",
        "https://id.jobstreet.com/aktuaria-jobs/in-Jakarta",
        "https://id.jobstreet.com/actuarial-jobs/in-Indonesia",
    ],
    "Glints": [
        "https://glints.com/id/explore/data-analyst/in-bandung",
        "https://glints.com/id/explore/data-analyst-fresh-graduate/in-jakarta",
        "https://glints.com/id/find-jobs/loker-management-trainee-program",
        "https://glints.com/id/explore/aktuaria",
        "https://glints.com/id/site/explore/management-trainee-bandung/in-jawa-barat",
        "https://glints.com/id/site/explore/management-trainee-atau-graduate-program/in-jawa-barat",
        "https://glints.com/id/site/explore/aktuaria-asuransi/in-dki-jakarta",
        "https://glints.com/id/find-jobs/loker-actuary",
        "https://glints.com/id/site/explore/underwriting/in-dki-jakarta",
        "https://glints.com/id/explore/actuarial-analyst/in-dki-jakarta",
        "https://glints.com/id/find-jobs/loker-teller-bank-bandung",
        "https://glints.com/id/site/explore/underwriting/full-time",
        "https://glints.com/id/job-category/finance/insurance",
        "https://glints.com/id/explore/credit-analyst/full-time",
        "https://glints.com/id/explore/treasury-operation-bank/in-dki-jakarta",
        "https://glints.com/id/explore/treasury-operations/in-dki-jakarta",
    ],
    "Kalibrr": [
        "https://www.kalibrr.id/job-board/te/data-analyst",
        "https://www.kalibrr.id/job-board/te/actuarial",
        "https://www.kalibrr.id/job-board/te/management-trainee",
        "https://www.kalibrr.id/job-board/te/credit-analyst",
        "https://www.kalibrr.id/job-board/te/officer-development-program",
        "https://www.kalibrr.id/job-board/te/graduate-program",
        "https://www.kalibrr.id/job-board/te/underwriting",
        "https://www.kalibrr.id/job-board/te/risk-analyst",
    ],
    "Dealls": [
        "https://dealls.com/loker/posisi/loker-data-analyst",
        "https://dealls.com/loker/posisi/loker-business-analyst",
        "https://dealls.com/loker/lokasi/loker-bandung",
        "https://dealls.com/loker/industri/loker-bank",
        "https://dealls.com/loker/posisi/loker-bank",
        "https://dealls.com/loker/industri/loker-asuransi",
        "https://dealls.com/karir/ifg-life",
        "https://dealls.com/karir/bni-life-insurance",
        "https://dealls.com/karir/allianz-life-indonesia",
        "https://dealls.com/karir/bank-mega",
        "https://dealls.com/karir/bank-mega-syariah",
        "https://dealls.com/karir/pt-toyota-astra-financial-services",
        "https://dealls.com/karir/pt-asuransi-msig-indonesia",
    ],
    "Danamon": ["https://careers.danamon.co.id/search/"],
    "BCA": ["https://karir.bca.co.id/candidate/id/career?experience=Fresh+Graduate"],
    "Xendit · Karier": ["https://job-boards.greenhouse.io/xendit"],
}
# Reserve one of the five list requests for the early-careers board.
STUDENTS = "https://jobs.sea.deloitte.com/go/Students/4636010/?location=jakarta"
AMPLIFY = CAREERS["Deloitte"][0] + "?q=Amplify&locationsearch=Jakarta"
BOARDS["Deloitte"] = [
    BOARDS["Deloitte"][0],
    STUDENTS,
    AMPLIFY,
    *BOARDS["Deloitte"][1:-1],
]
CLOSED = re.compile(
    r"no longer accepting applications|tidak lagi menerima lamaran|lowongan ini (?:telah|sudah) ditutup|this job (?:was|is|has been) closed|job (?:has expired|is no longer available)",
    re.IGNORECASE,
)

# Any board outside the project owner's public-listing scope stays inactive.
MANUAL = frozenset(BOARDS.keys() - LIMITS.keys())


def nodes(value):
    if isinstance(value, list):
        for v in value:
            yield from nodes(v)
    elif isinstance(value, dict):
        kind = value.get("@type")
        if kind == "JobPosting" or (isinstance(kind, list) and "JobPosting" in kind):
            yield value
        if "@graph" in value:
            yield from nodes(value["@graph"])


def location_text(obj):
    if isinstance(obj, list):
        return " / ".join(filter(None, (location_text(x) for x in obj)))
    if isinstance(obj, str):
        return obj
    if not isinstance(obj, dict):
        return ""
    a = obj.get("address", obj)
    if isinstance(a, str):
        return a
    if not isinstance(a, dict):
        return ""
    country = a.get("addressCountry", "")
    if isinstance(country, dict):
        country = country.get("name", "")
    return ", ".join(
        clean(x)
        for x in [a.get("addressLocality"), a.get("addressRegion"), country]
        if x
    )


def salary_text(obj):
    if isinstance(obj, str):
        return obj
    if not isinstance(obj, dict):
        return None
    v = obj.get("value", {})
    if not isinstance(v, dict):
        return clean(str(obj.get("currency", "")) + " " + str(v))
    amount = (
        str(v["value"])
        if "value" in v
        else " – ".join(
            str(v[k]) for k in ("minValue", "maxValue") if v.get(k) is not None
        )
    )
    if not amount:
        return None
    return clean(
        str(obj.get("currency", ""))
        + " "
        + amount
        + (" / " + str(v["unitText"]) if v.get("unitText") else "")
    )


def parse_detail(url, html, existing=None, *, include_filtered=False, board=None):
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one('iframe[src*="captcha"], form input[type="password"]'):
        raise FetchError("blocked")
    main = soup.find("main") or soup
    # Ignore other vacancies and footer links when interpreting the current job.
    for related in main.select(
        'aside, footer, nav, .similar-jobs, .related-jobs, [data-testid="similar-jobs"]'
    ):
        related.decompose()
    body = clean(main.get_text(" ", strip=True))
    # A page error, sign-in wall, or fetch failure is not a closed-job signal.
    heading = main.find("h1")
    own_heading = (
        heading
        and existing
        and clean(heading.get_text()).lower() == clean(existing.get("title")).lower()
    )
    if (
        own_heading
        and not main.select_one('form input[type=password], iframe[src*="captcha"]')
        and any(
            CLOSED.fullmatch(clean(tag.get_text(" ", strip=True)).rstrip(".!"))
            for tag in main.select(
                '[role="alert"], .job-status, [data-testid="job-status"]'
            )
        )
    ):
        return {
            **existing,
            "closed": True,
            "verification": "closed",
            "evidence": "Penutupan dinyatakan secara eksplisit di halaman detail sumber.",
        }
    if (
        board == "Glints"
        and soup.title
        and re.search(r"\((?:Closed|Ditutup)\)", soup.title.get_text(), re.I)
    ):
        # A stale search link cannot change the state of an existing vacancy.
        return {"skip": "inactive"}
    if board == "Dealls" and re.search(
        r"\b(?:lowongan ini (?:sudah|telah) ditutup|ditutup)\b",
        re.split("deskripsi pekerjaan|job description", body, flags=re.I)[0][:1200],
        re.I,
    ):
        return {"skip": "inactive"}
    if (
        board == "Deloitte"
        and heading
        and re.search(r"\bamplify program", heading.get_text(" "), re.I)
    ):
        ident = url.rstrip("/").split("/")[-1]
        tag = soup.select_one('link[rel="canonical"][href]')
        if not (
            ident.isdigit()
            and tag
            and canonical(tag["href"]) == canonical(url)
            and soup.select_one(f'a.apply[href^="/talentcommunity/apply/{ident}/"]')
        ):
            raise FetchError("parse_error")
    if board == "KPMG":
        # Search listings sometimes advertise a generic talent pool beside real openings.
        canonical_link = soup.select_one('link[rel="canonical"][href]')
        job_id = url.rstrip("/").split("/")[-1]
        if not canonical_link or canonical(canonical_link["href"]) != canonical(url):
            raise FetchError("parse_error")
        if not soup.select_one(f'a[href^="/talentcommunity/apply/{job_id}/"]'):
            raise FetchError("parse_error")
        if not heading:
            raise FetchError("parse_error")
        if re.search(r"\btalent pool\b", heading.get_text(" "), re.I):
            return {"skip": "inactive"}
    parsed = employer_job(board, url, soup)
    if parsed and (include_filtered or "match" in parsed):
        return parsed
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            listings = list(nodes(json.loads(tag.string or tag.get_text())))
        except (ValueError, TypeError):
            continue
        for p in listings:
            if not isinstance(p.get("title"), str):
                continue
            title = clean(p.get("title"))
            org = p.get("hiringOrganization") or {}
            if not p.get("url") and existing and not own_heading:
                continue
            if (
                existing
                and title.casefold() != clean(existing.get("title")).casefold()
                and not p.get("url")
            ):
                continue
            if p.get("url"):
                try:
                    target = urlsplit(canonical(urljoin(url, p["url"])))
                    current = urlsplit(canonical(url))
                    if (target.hostname, target.path) != (
                        current.hostname,
                        current.path,
                    ):
                        continue
                except (ValueError, TypeError):
                    continue
            company = org.get("name") if isinstance(org, dict) else org
            if not isinstance(company, str):
                continue
            company = clean(company)
            if not isinstance(p.get("description"), str):
                continue
            desc = clean(
                BeautifulSoup(unescape(p["description"]), "html.parser").get_text(" ")
            )
            if not desc:
                continue
            extra = []
            for field in (
                "experienceRequirements",
                "qualifications",
                "skills",
                "responsibilities",
            ):
                value = p.get(field)
                if isinstance(value, str):
                    extra.append(
                        clean(BeautifulSoup(value, "html.parser").get_text(" "))
                    )
                elif (
                    isinstance(value, dict)
                    and type(value.get("monthsOfExperience")) is int
                ):
                    months = value["monthsOfExperience"]
                    if months >= 0:
                        extra.append(
                            f"Minimum {(months + 11) // 12} years of experience"
                        )
            if (
                board in {"Glints", "Dealls"}
                and heading
                and clean(heading.get_text(" ", strip=True)).casefold()
                == title.casefold()
            ):
                header = re.split(
                    r"deskripsi pekerjaan|job description|tentang pekerjaan|lowongan serupa|similar jobs",
                    body.partition(title)[2],
                    flags=re.I,
                )[0][:500]
                experience = re.search(
                    r"\b(?:min\.?\s*)?(?:fresh ?grad(?:uate)?s?|less than a year|kurang dari (?:setahun|1 tahun)|\d{1,2}\+?(?:\s*[-–]\s*\d+)?\s*(?:years?|tahun)(?: of)? (?:experience|pengalaman)|\d\s*[-–]\s*\d+\s*(?:years?|tahun)|(?:min\.?|pengalaman(?: kerja)?|experience)\s*:?\s*\d\+?\s*(?:years?|tahun))\b",
                    header,
                    re.I,
                )
                if experience:
                    extra.append("Work experience: " + experience[0])
            desc = clean(" ".join(extra + [desc]))
            loc = location_text(p.get("jobLocation"))
            if board == "Danamon" and not loc:
                place = soup.select_one('[itemprop="jobLocation"],.jobGeoLocation')
                if place:
                    loc = clean(place.get_text(" ", strip=True))
            if p.get("jobLocationType") == "TELECOMMUTE":
                loc = clean(loc + " Remote")
            if not loc and existing:
                loc = existing.get("location", "")
            fit = match(title, desc, loc)
            if not fit and not existing and not include_filtered:
                continue
            if not title or not company:
                continue
            posted = sourced_date(p.get("datePosted"))
            deadline = sourced_date(p.get("validThrough"))

            if (p.get("validThrough") and not deadline) or (
                p.get("datePosted") and not posted
            ):
                continue
            if not loc or (posted and deadline and deadline < posted):
                continue
            if posted and posted > today().isoformat():
                continue
            return {
                "url": canonical(url),
                "title": title,
                "company": company,
                "location": loc,
                "employment": clean(p.get("employmentType")) or None,
                "salary": salary_text(p.get("baseSalary")),
                "postedAt": posted,
                "postedApprox": False if posted else None,
                "deadline": deadline,
                "evidence": desc[:3500],
                "closed": False,
                "source": board or source(url),
                "verification": "verified",
                **(fit or {}),
            }
    # Existing listings need an actual job heading and an application control to be reverified.
    if existing and not soup.select_one('script[type="application/ld+json"]'):
        h = main.find("h1")
        has_apply = any(
            re.search(
                r"^(apply now|apply|lamar|lamar cepat|quick apply|lamaran cepat)",
                clean(x.get_text(" ", strip=True)),
                re.IGNORECASE,
            )
            for x in main.find_all(["a", "button"])
        )
        if (
            h
            and clean(h.get_text()).lower() == clean(existing.get("title")).lower()
            and has_apply
        ):
            return {
                **existing,
                "verification": "verified",
                "evidence": existing.get("evidence") or body[:1800],
                "closed": False,
            }
    return None


def collect_source(name, old, offset, limit=None):
    if name in MANUAL:
        return [], {
            "status": "manual",
            "checked": 0,
            "manualUrls": BOARDS[name],
            "reason": "restricted"
            if name in {"JobStreet", "LinkedIn", "Glints"}
            else "unconfirmed",
        }
    interval, cap = LIMITS[name]
    limit = min(cap, limit) if limit is not None else cap
    client = Client(min_interval=interval)
    boards = list(BOARDS[name])
    labels = {}
    summaries = {}
    if name == "Kalibrr":
        # Keep a slow or empty first query from starving other categories.
        boards.extend(KALIBRR_EXTRA)
        index = offset // 6 % len(boards)
        boards = (boards[index:] + boards[:index])[: len(BOARDS[name])]
    if name in CAREERS or name in {"Glints", "Dealls"}:
        client.end = time.monotonic() + 235
    host = origin(boards[0])
    client.check_policy(boards[0])
    candidates = {}
    unrecognized = []
    problem = None
    for board_index, board in enumerate(boards):
        try:
            response = client.get(board)
        except FetchError as err:
            if err.code in (404, 410) and not err.wait:
                problem = err
                continue
            if (
                summaries
                or candidates
                and err.state not in {"policy", "blocked", "rate_limited"}
                and not err.wait
            ):
                problem = err
                break
            raise
        soup = BeautifulSoup(response.text, "html.parser")
        if soup.select_one('iframe[src*="captcha"]') or (
            soup.select_one("input[type=password]") and not soup.select_one("main")
        ):
            if summaries:
                problem = FetchError("blocked")
                break
            raise FetchError("blocked")
        empty = bool(
            re.search(
                r"\b(no jobs found|0 results|no results found|tidak ada lowongan ditemukan|no open positions|no matching jobs|belum ada lowongan|tidak ada lowongan|belum ada pekerjaan|tidak ada pekerjaan|no job openings|no vacancies|0 job offers)\b",
                soup.get_text(" ", strip=True),
                re.I,
            )
        )
        if name in CAREERS and board_index == 0:
            # Only visit advertised pages from the fixed search template.
            links = {
                urljoin(board, a["href"]) for a in soup.select("a[href*=startrow]")
            }
            boards[1:] = [
                page
                for page in boards[1:]
                if page in links or page in (STUDENTS, AMPLIFY)
            ]
        if name == "Kalibrr":
            summaries.update(cards(soup, board))
        recognized = empty
        for a in soup.select("a[href]"):
            try:
                u = canonical(urljoin(response.url or board, a["href"]))
                if origin(u) == host and detail_url(name, u):
                    recognized = True
                    label = a.get_text(" ", strip=True)
                    if len(label) > len(labels.get(u, "")):
                        labels[u] = label
                    rank = (
                        career_priority(label)
                        if name in CAREERS
                        else priority(u, label)
                    )
                    if rank is None:
                        continue
                    candidates[u] = min(candidates.get(u, 3), rank)
            except (ValueError, FetchError):
                continue
        if not recognized:
            unrecognized.append(board_index)
            problem = problem or FetchError("parse_error")
    if name == "Kalibrr":
        if candidates and not summaries:
            problem = problem or FetchError("parse_error")
        jobs = [job for job in summaries.values() if job]
        return jobs, {
            **health(len(summaries), problem),
            "discovered": len(candidates),
            "listingOnly": True,
            "enriched": sum(bool(j.get("evidence")) for j in jobs),
            "listingGraduate": sum(bool(j.get("listingGraduate")) for j in jobs),
            "unrecognized": unrecognized,
        }
    candidates = (
        balanced(candidates, labels)
        if name in {"Glints", "Dealls"} or name in CAREERS
        else sorted(candidates, key=candidates.get)
    )
    lookup = {}
    for row in old:
        url = url_of(row)
        if (
            url
            and urlsplit(url).hostname == host
            and detail_url(name, url)
            and valid_job(row)
        ):
            lookup[url] = row
    active = [u for u, j in lookup.items() if not j.get("closed")]
    if active:
        pos = offset % len(active)
        active = active[pos:] + active[:pos]
    # Newly discovered URLs do not compete with the same top search results every run.
    new = [url for url in candidates if url not in lookup]
    if new:
        # Reserve half of each discovery slice for high-priority openings.
        # Rotate the rest to avoid starvation behind the same search results.
        keep = max(1, limit // 4 if active else limit // 2)
        rotating = new[keep:]
        if rotating:
            pos = offset % len(rotating)
            new = new[:keep] + rotating[pos:] + rotating[:pos]
    reserved = limit // 2 if active else limit
    urls = list(
        dict.fromkeys(new[:reserved] + active + new[reserved:] + list(candidates))
    )[:limit]
    found = []
    checked = 0
    for url in urls:
        checked += 1
        try:
            response = client.get(url)
            if (
                response.url
                and canonical(response.url) != url
                and not (
                    name in CAREERS
                    and detail_url(name, response.url)
                    and urlsplit(response.url).path.rstrip("/").split("/")[-1]
                    == urlsplit(url).path.split("/")[-1]
                )
            ):
                raise FetchError("parse_error")
            job = parse_detail(
                url, response.text, lookup.get(url), include_filtered=True, board=name
            )
            if job and job.get("skip") == "inactive":
                continue
            if job and valid_job(job):
                same = url in lookup and all(
                    clean(job.get(k)).casefold() == clean(lookup[url].get(k)).casefold()
                    for k in ("title", "company")
                )
                if same or "match" in job:
                    job["source"] = name
                    if "match" not in job and not job.get("closed"):
                        job["statusChecked"] = True
                    found.append(job)
            else:
                problem = problem or FetchError("parse_error")
        except FetchError as err:
            problem = err
            if err.code not in (404, 410) or err.wait:
                break
        except (ValueError, TypeError, AttributeError, KeyError):
            problem = problem or FetchError("parse_error")
    return found, {
        **health(checked, problem),
        "discovered": len(candidates),
        "unrecognized": unrecognized,
    }


def health(checked, problem=None):
    if not problem:
        return {"status": "ok", "checked": checked}
    return {
        "status": problem.state,
        "checked": checked,
        "http": problem.code,
        "wait": problem.wait,
        **({"reason": problem.reason} if problem.reason else {}),
        **({"stage": problem.stage} if problem.stage else {}),
    }


def feed_job(post, slug, company, greenhouse):
    if greenhouse:
        title = post["title"]
        loc = post["location"]["name"]
        desc = BeautifulSoup(unescape(post["content"]), "html.parser").get_text(" ")
        url = post["absolute_url"]
        if not re.fullmatch(
            r"https://(?:job-)?boards(?:\.eu)?\.greenhouse\.io/"
            + re.escape(slug)
            + r"/jobs/\d+(?:\?.*)?",
            url,
        ):
            raise ValueError
        employment = None
    else:
        title = post["text"]
        cat = post.get("categories") or {}
        loc = " / ".join(cat.get("allLocations") or []) or cat.get("location", "")
        desc = " ".join(
            [post.get("descriptionPlain") or "", post.get("additionalPlain") or ""]
            + [
                BeautifulSoup(item["content"], "html.parser").get_text(" ")
                for item in post.get("lists", [])
            ]
        )
        url = post["hostedUrl"]
        if not url.startswith("https://jobs.lever.co/" + slug + "/"):
            raise ValueError
        if (
            str(post.get("country", "")).upper() == "ID"
            and "indonesia" not in loc.lower()
        ):
            loc = clean(loc + " Indonesia")
        employment = cat.get("commitment")
    if not isinstance(title, str) or not title.strip() or not isinstance(loc, str):
        raise ValueError
    fit = match(title, desc, loc)
    if fit:
        return {
            "url": canonical(url),
            "title": clean(title),
            "company": company,
            "location": loc,
            "employment": clean(employment) or None,
            "evidence": clean(desc)[:1800],
            "closed": False,
            "verification": "verified",
            "source": company + " · Karier",
            **fit,
        }


def collect_feed(slug, company, greenhouse=False, *, client=None):
    url = (
        "https://boards-api.greenhouse.io/v1/boards/" + slug + "/jobs?content=true"
        if greenhouse
        else "https://api.lever.co/v0/postings/" + slug + "?mode=json"
    )
    payload = (client or Client()).for_feed(url).json()
    posts = payload.get("jobs") if greenhouse else payload
    if not isinstance(posts, list):
        raise FetchError("parse_error")
    found = []
    problem = None
    for post in posts:
        try:
            job = feed_job(post, slug, company, greenhouse)
            if job:
                found.append(job)
        except (TypeError, ValueError, KeyError, AttributeError):
            problem = FetchError("parse_error")
    return found, health(len(posts), problem)
