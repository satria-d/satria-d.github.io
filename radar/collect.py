"""Public-source collectors. Errors are recorded and never treated as job closure."""

import json
import re
from html import unescape
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from radar.core import canonical, clean, match, source, sourced_date, url_of, valid_job
from radar.http_client import Client, FetchError, origin

BOARDS = {
    "LinkedIn": [
        "https://www.linkedin.com/jobs/search/?keywords=data%20analyst%20fresh%20graduate&location=Indonesia&f_E=1%2C2&start=0",
        "https://www.linkedin.com/jobs/search/?keywords=graduate%20banking&location=Indonesia&f_E=1%2C2&start=0",
    ],
    "JobStreet": [
        "https://id.jobstreet.com/data-analyst-fresh-graduate-jobs/in-Jakarta",
        "https://id.jobstreet.com/data-analyst-jobs/in-Bandung-West-Java",
    ],
    "Glints": [
        "https://glints.com/id/explore/data-analyst/in-bandung",
        "https://glints.com/id/explore/data-analyst-fresh-graduate/in-jakarta",
    ],
    "Kalibrr": [
        "https://www.kalibrr.id/job-board/te/data-analyst",
        "https://www.kalibrr.id/c/bfifinance/jobs",
    ],
    "Dealls": [
        "https://dealls.com/loker/posisi/loker-data-analyst",
        "https://dealls.com/loker/posisi/loker-business-analyst",
    ],
    "Danamon": ["https://careers.danamon.co.id/search/"],
    "BCA": ["https://karir.bca.co.id/candidate/id/career?experience=Fresh+Graduate"],
    "BNP Paribas": ["https://group.bnpparibas/en/careers/all-job-offers/indonesia"],
}
BOARDS.update(
    {
        "Xendit · Karier": ["https://job-boards.greenhouse.io/xendit"],
        "Karirhub": ["https://karirhub.kemnaker.go.id/"],
        "ITB Career Center": ["https://karir.itb.ac.id/vacancy"],
        "Cermati": ["https://jobs.smartrecruiters.com/Cermaticom"],
    }
)
DETAIL = re.compile(
    r"/jobs/view/|/job/\d+|/opportunities/(?:jobs|s)/|/jobs/\d+/|/loker/[^/?]+~|/careers/job-offer/|/candidate/id/career/[^/?]+|careers\.danamon\.co\.id/job/"
)
CLOSED = re.compile(
    r"no longer accepting applications|tidak lagi menerima lamaran|lowongan ini (?:telah|sudah) ditutup|this job (?:was|is|has been) closed|job (?:has expired|is no longer available)",
    re.IGNORECASE,
)

# HTML visibility and a permissive robots file alone are insufficient.
# Only add an exception here after documenting authority in docs/coverage.md.
MANUAL = frozenset(BOARDS)


def nodes(value):
    if isinstance(value, list):
        for v in value:
            yield from nodes(v)
    elif isinstance(value, dict):
        if value.get("@type") == "JobPosting" or "JobPosting" in (
            value.get("@type") or []
        ):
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


def parse_detail(url, html, existing=None, *, include_filtered=False):
    soup = BeautifulSoup(html, "html.parser")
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
            if existing and title.casefold() != clean(existing.get("title")).casefold():
                continue
            if p.get("url"):
                try:
                    if canonical(p["url"]) != canonical(url):
                        continue
                except (ValueError, TypeError):
                    continue
            company = org.get("name") if isinstance(org, dict) else org
            if not isinstance(company, str):
                continue
            company = clean(company)
            desc = clean(
                BeautifulSoup(p.get("description", ""), "html.parser").get_text(" ")
            )
            loc = location_text(p.get("jobLocation"))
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
            from radar.core import today

            if posted and posted > today().isoformat():
                posted = None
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
                "evidence": desc[:1800],
                "closed": False,
                "source": source(url),
                "verification": "verified",
                **(fit or {}),
            }
    # Existing listings need an actual job heading and an application control to be reverified.
    if existing:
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
                "evidence": body[:1800],
                "closed": False,
            }
    return None


def collect_source(name, old, offset, limit=12):
    if name in MANUAL:
        return [], {
            "status": "manual",
            "checked": 0,
            "manualUrls": BOARDS[name],
            "reason": "restricted"
            if name in {"JobStreet", "LinkedIn", "Glints"}
            else "unconfirmed",
        }
    client = Client()
    boards = BOARDS[name]
    host = origin(boards[0])
    client.check_policy(boards[0])
    candidates = {}
    missing_listing = False
    for board in boards:
        soup = BeautifulSoup(client.get(board).text, "html.parser")
        if soup.select_one('iframe[src*="captcha"]') or (
            soup.select_one("input[type=password]") and not soup.select_one("main")
        ):
            raise FetchError("blocked")
        empty = bool(
            re.search(
                r"\b(no jobs found|tidak ada lowongan ditemukan)\b",
                soup.get_text(" ", strip=True),
                re.IGNORECASE,
            )
        )
        recognized = empty
        for a in soup.find_all("a", href=True):
            try:
                u = canonical(urljoin(board, a["href"]))
                if origin(u) == host and DETAIL.search(u):
                    recognized = True
                    candidates[u] = None
            except (ValueError, FetchError):
                continue
        missing_listing |= not recognized
    lookup = {}
    for row in old:
        url = url_of(row)
        if (
            url
            and urlsplit(url).hostname == host
            and DETAIL.search(url)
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
        pos = offset % len(new)
        new = new[pos:] + new[:pos]
    reserved = limit // 2 if active else limit
    urls = list(
        dict.fromkeys(new[:reserved] + active + new[reserved:] + list(candidates))
    )[:limit]
    problem = FetchError("parse_error") if missing_listing else None
    found = []
    checked = 0
    for url in urls:
        checked += 1
        try:
            response = client.get(url)
            if response.url and canonical(response.url) != url:
                raise FetchError("parse_error")
            job = parse_detail(
                url, response.text, lookup.get(url), include_filtered=True
            )
            if job and valid_job(job):
                if url in lookup or "match" in job:
                    found.append(job)
            else:
                problem = problem or FetchError("parse_error")
        except FetchError as err:
            problem = err
            if err.code not in (404, 410) or err.wait:
                break
        except (ValueError, TypeError, AttributeError, KeyError):
            problem = problem or FetchError("parse_error")
    return found, health(checked, problem)


def health(checked, problem=None):
    if not problem:
        return {"status": "ok", "checked": checked}
    return {
        "status": problem.state,
        "checked": checked,
        "http": problem.code,
        "wait": problem.wait,
    }


def feed_job(post, slug, company, greenhouse):
    if greenhouse:
        title = post["title"]
        loc = post["location"]["name"]
        desc = BeautifulSoup(unescape(post["content"]), "html.parser").get_text(" ")
        url = post["absolute_url"]
        if not re.fullmatch(
            r"https://(?:job-)?boards\.greenhouse\.io/" + slug + r"/jobs/\d+(?:\?.*)?",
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
