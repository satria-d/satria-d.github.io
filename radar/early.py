"""Read public listings and details only. Application forms are never submitted."""

import re
from datetime import datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from radar.boards import closing_date, date_id
from radar.collect import CLOSED, health
from radar.core import excluded_employer, match, today
from radar.direct import LOCAL, text
from radar.employers import INVALID
from radar.http_client import Client, FetchError

ITS = "ITS Career Center"
IOH = "Indosat Ooredoo Hutchison"
MUF = "Mandiri Utama Finance"
# MUF is testable with saved public responses but denied access from hosted
# runners. Do not schedule another request while access remains unresolved.
SKHA = "Skha Consulting"
SKHA_HOME = "https://skha.co.id/join-the-team/"
# Skha resets the robots.txt connection on hosted runners. Fixture use only.
SOURCES = (IOH, ITS)
CAMPUS = "https://careers.its.ac.id/lowongan"
OFFICE = "https://future.muf.co.id"
INDOSAT = "https://careers.ioh.co.id/"
TERMS = ("Trainee", "Graduate", "Officer Development", "Actuarial", "Aktuaria")
ROLE = re.compile(
    r"\b(?:management trainee|officer development|bankers? trainee|graduate (?:program\w*|analyst|trainee|development)|actuar\w+|aktuar\w+)\b",
    re.IGNORECASE,
)


def read(client, url):
    result = client.for_feed(url)
    if result.url != url:
        raise ValueError
    return BeautifulSoup(result.text, "html.parser")


def job(name, url, title, desc, *, company=None, deadline=None, review=False):
    company = company or name
    if (
        any(
            not s or len(s) > 180 or re.search(r"@|https?://|[<>]", s)
            for s in (title, company)
        )
        or len(desc) < 90
    ):
        raise ValueError
    stated = closing_date(desc)
    if deadline and stated and deadline != stated:
        raise ValueError
    deadline = deadline or stated
    if (
        excluded_employer(company)
        or CLOSED.search(desc)
        or re.search(
            r"pendaftaran (?:sudah |telah )?ditutup|lowongan tidak aktif|applications (?:are )?(?:now )?closed",
            desc,
            re.IGNORECASE,
        )
        or (deadline and deadline < today().isoformat())
    ):
        return None
    fit = match(title, desc, LOCAL)
    if not fit:
        return None
    return dict(
        company=company,
        title=title,
        url=url,
        location=LOCAL,
        source=name,
        closed=False,
        verification="verified",
        deadline=deadline,
        applicationUnconfirmed=review or fit["experienceSignal"] == "title_only",
        **fit,
    )


def indosat(client, partner):
    portal = read(client, INDOSAT)
    link = portal.select_one('a[href^="https://ambiz.com/IOH-iAccelerate"]')
    if not link:
        if not portal.select_one('a[href*="/search"]'):
            raise ValueError
        return []
    target = link["href"]
    batch = re.fullmatch(r"https://ambiz\.com/IOH-iAccelerate(20\d\d)", target)
    if not batch or text(link).lower() != "apply now":
        raise ValueError
    region = text(link.find_parent("section"))
    end = re.search(r"Apply before (\d{1,2} [A-Za-z]+ 20\d\d)", region)
    if not end or not re.search(r"Management Trainee Program", region, re.IGNORECASE):
        raise ValueError
    due = datetime.strptime(end[1], "%d %B %Y").date()
    if due < today() or "applications are now open" not in region.lower():
        return []
    # Validate both the employer announcement and the linked partner page.
    page = read(partner, target)
    if "iAccelerate " + batch[1] not in text(page.title) or "Indosat" not in text(
        page.title
    ):
        raise ValueError
    req = text(page.select_one("#seek"))
    window = text(page.select_one("#timeline"))
    dates = re.search(
        r"Application and assessment period\s*·\s*(\d{1,2} [A-Za-z]+ 20\d\d) [–-] (\d{1,2} [A-Za-z]+ 20\d\d)",
        window,
    )
    if not dates or datetime.strptime(dates[2], "%d %B %Y").date() != due:
        raise ValueError
    if datetime.strptime(dates[1], "%d %B %Y").date() > today():
        return []
    if not page.select_one("#register form") or "apply now" not in text(page).lower():
        raise ValueError
    row = job(
        IOH,
        target,
        "iAccelerate – Management Trainee Programme " + batch[1],
        req,
        deadline=due.isoformat(),
    )
    if row:
        row["evidence"] = req[:1100]
    return [row] if row else []


def campus_detail(client, url, title, company, due):
    page = read(client, url)
    header = page.select_one(".job-block-seven")
    if (
        text(header.select_one("h4")) != title
        or text(page.select_one("h5.company-name")) != company
    ):
        raise ValueError
    (expiry,) = [
        text(li.select_one("span"))
        for li in page.select(".job-overview li")
        if "Tanggal Berakhir" in text(li)
    ]
    if not due or date_id(expiry) != due:
        raise ValueError
    if not any(
        text(a) == "Lamar Sekarang"
        and a["href"].split("?")[0] == "https://careers.its.ac.id/login"
        for a in header.select("a[href]")
    ):
        raise ValueError
    body = text(page.select_one(".job-detail"))
    _, sep, requirements = body.partition("Kualifikasi")
    if not sep:
        raise ValueError
    majors = requirements.partition("Jurusan yang dibutuhkan")[2]
    if majors and not re.search(
        r"\b(?:Matematika|Mathematics|semua jurusan)\b", majors, re.IGNORECASE
    ):
        return None
    if re.search(
        r"\b(?:dari jurusan engineering|jurusan teknik|hanya untuk mahasiswa ITS)\b",
        requirements,
        re.IGNORECASE,
    ):
        return None
    grade = header.select_one("li.time")
    if grade and text(grade) == "Fresh Graduate":
        body += " Terbuka untuk fresh graduate."
    row = job(
        ITS,
        url,
        title,
        body,
        company=company,
        deadline=due,
        review=len(requirements.strip()) < 55
        or not grade
        or text(grade) != "Fresh Graduate",
    )
    if row:
        row["campusLogin"] = True
        row["evidence"] = requirements[:1450]
    return row


def campus(client):
    seen = set()
    for term in TERMS:
        url = CAMPUS + "?" + urlencode({"keywords": term})
        soup = read(client, url)
        if not soup.select_one('form[action="' + CAMPUS + '"] input[name="keywords"]'):
            raise ValueError
        items = soup.select('h4 a[href*="/lowongan/"]')
        if not items and "Tidak ada lowongan yang sedang buka" not in text(soup):
            raise ValueError
        for link in items:
            title = text(link)
            target = link["href"]
            if not ROLE.search(title) or target in seen or "iAccelerate" in title:
                continue
            if not re.fullmatch(
                re.escape(CAMPUS) + r"/[A-F0-9]{8}(?:-[A-F0-9]{4}){3}-[A-F0-9]{12}",
                target,
            ):
                raise ValueError
            section = link.parent.parent
            company = text(
                section.select_one('a[href^="https://careers.its.ac.id/perusahaan/"]')
            )
            dates = [date_id(text(t)) for t in section.select("li")]
            due = next((d for d in dates if d), None)
            if not due:
                raise ValueError
            if due < today().isoformat() or excluded_employer(company):
                continue
            seen.add(target)
            yield target, title, company, due
            if len(seen) >= 6:
                return


def muf(client):
    for suffix in ("location=head_office", "search=Analyst"):
        soup = read(client, OFFICE + "/lowongan-kerja?" + suffix)
        cards = soup.select('a[href^="' + OFFICE + '/vacancy-detail/"]')
        if not cards and not re.search(
            "tidak (?:ada|ditemukan)", text(soup), re.IGNORECASE
        ):
            raise ValueError
        for a in cards:
            title = text(a.select_one("h3"))
            if not re.search(
                "analyst|management trainee|reporting|officer development|risk",
                title,
                re.IGNORECASE,
            ):
                continue
            if re.search(
                r"\bijp\b|manager|supervisor|section head|department head|group head|division head",
                text(a),
                re.IGNORECASE,
            ):
                continue
            if not re.fullmatch(
                re.escape(OFFICE) + r"/vacancy-detail/[a-z0-9-]{5,170}", a["href"]
            ):
                raise ValueError
            yield a["href"], title


def muf_detail(client, url, title):
    page = read(client, url)
    header = page.select_one("h1")
    if text(header) != title:
        raise ValueError
    if re.search(
        r"\b(?:section head|department head|manager|supervisor|internal only)\b",
        text(header.parent),
        re.IGNORECASE,
    ):
        return None
    apply = url.replace("/vacancy-detail/", "/vacancy-apply/")
    if not any(
        a["href"] == apply and text(a) == "Lamar Sekarang"
        for a in page.select("a[href]")
    ):
        raise ValueError
    if len(page.select("div.prose")) != 2:
        raise ValueError
    desc, req = map(text, page.select("div.prose"))
    if not req or "Kualifikasi Utama" not in text(page):
        raise ValueError
    row = job(MUF, url, title, desc + " " + req)
    if row:
        row["evidence"] = req[:1200]
    return row


def skha_list(client):
    page = read(client, SKHA_HOME)
    links = page.select('main a[href^="https://skha.co.id/job/"]')
    if not links:
        raise ValueError
    for a in links:
        title = text(a)
        if not re.search(
            r"\b(?:graduate|analyst|actuarial|trainee|associate consultant)\b",
            title,
            re.I,
        ):
            continue
        if not re.fullmatch(r"https://skha\.co\.id/job/[a-z0-9-]{2,100}/", a["href"]):
            raise ValueError
        yield a["href"], title


def skha_detail(client, url, title):
    page = read(client, url)
    if (
        page.select_one('link[rel="canonical"]')["href"] != url
        or text(page.select_one("main h1")) != title
    ):
        raise ValueError
    body = text(page.select_one("main"))
    if re.search(
        r"no longer accepting applicants|applications (?:are )?closed", body, re.I
    ):
        return None
    form = page.select_one("main form.forminator-custom-form")
    if (
        not form
        or not form.select_one("input[type=file]")
        or not form.select_one("button.forminator-button-submit")
        or "APPLY NOW" not in body
    ):
        raise ValueError
    qualifications = text(page.select_one("main .job_qualifications"))
    if not re.search(
        r"\b(?:all majors?|mathematics|matematika|any major)\b", qualifications, re.I
    ):
        return None
    desc = text(page.select_one("main .job_description")) + " " + qualifications
    found = job(SKHA, url, title, desc)
    if found:
        if "based in Jakarta" in qualifications and "Jakarta" in text(
            page.select_one("main h1").parent.parent
        ):
            found["location"] = "Jakarta"
        found["evidence"] = qualifications[:950]
        found["degreeSignal"] = True
    return found


def search(name, client=None, partner=None):
    if client is None:
        if name == SKHA:
            return [], health(0, FetchError("policy"))
        client = Client(20 if name == ITS else 6)
        if name == ITS:
            client.end += 160
    rows = []
    seen = set()
    issue = None
    try:
        if name == IOH:
            rows = indosat(client, partner or Client(6))
            return rows, health(1)
        listing, detail = {
            ITS: (campus, campus_detail),
            MUF: (muf, muf_detail),
            SKHA: (skha_list, skha_detail),
        }[name]
        for args in listing(client):
            if args[0] in seen:
                continue
            seen.add(args[0])
            try:
                row = detail(client, *args)
                if row:
                    rows.append(row)
            except FetchError as error:
                if error.code not in (404, 410) or error.wait:
                    raise
                # A vanished link is specific to one listing. It cannot
                # close an archived role or silence the rest of the host.
                issue = error
            except INVALID:
                issue = FetchError("parse_error")
            if len(seen) >= 6:
                break
    except FetchError as err:
        issue = err
    except INVALID:
        issue = FetchError("parse_error")
    return rows, health(len(seen), issue)
