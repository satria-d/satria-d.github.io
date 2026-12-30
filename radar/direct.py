"""Public employer notices. No forms, application redirects or contact details."""

import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from radar.boards import closing_date
from radar.collect import CLOSED, health
from radar.core import clean, match, today
from radar.employers import INVALID
from radar.http_client import Client, FetchError

LIFE = "PFI Mega Life"
BANK = "Maybank Indonesia"
SIN = "Bank Sinarmas"
RE = "Atlas Reinsurance Broker"
ADVISORY = "RWI Consulting"
INS = "MSIG Indonesia"
CAR = "CAR Life Insurance"
ROOT = "https://www.msig.co.id"
PAGES = {
    SIN: "https://www.banksinarmas.com/id/karir/lowongan",
    LIFE: "https://megalife.co.id/karir/lowongan-pekerjaan",
    BANK: "https://www.maybank.co.id/Career/FreshGraduates",
    RE: "https://atlasre.co.id/en/career",
    ADVISORY: "https://rwi.co.id/career/internship-program/",
    INS: ROOT + "/job-positions",
    CAR: "https://www.car.co.id/karir/internship/",
}
# Maybank's programme directory is readable locally, but the scheduled
# runner received 403. Retain its parser for offline checks only.
SCHEDULED = tuple(name for name in PAGES if name != BANK)
LOCAL = "Indonesia (kota tidak disebut)"


def text(node):
    return clean(node.get_text(" ", strip=True))


def read(client, url, canonical=True):
    page = client.for_feed(url)
    if page.url != url:
        raise ValueError
    soup = BeautifulSoup(page.text, "html.parser")
    if canonical:
        expected = url.replace("https:", "http:") if url == PAGES[CAR] else url
        if soup.select_one('link[rel="canonical"]')["href"] not in (expected, url):
            raise ValueError
    return soup


def posting(
    name, title, desc, *, city=LOCAL, url=None, posted=None, review=False, pool=False
):
    if (
        len(desc) < 100
        or not title
        or len(title) > 180
        or re.search(r"@|https?://", title)
    ):
        raise ValueError
    deadline = closing_date(desc)
    day = today()
    if CLOSED.search(desc) or (deadline and deadline < day.isoformat()):
        return
    if posted and posted > day:
        raise ValueError
    fit = match(title, desc, city)
    if not fit:
        return
    return dict(
        source=name,
        company=name,
        title=title,
        location=city,
        url=url or PAGES[name],
        verification="verified",
        closed=False,
        deadline=deadline,
        applicationUnconfirmed=review,
        talentPool=pool,
        staleListing=bool(
            posted and posted < day - timedelta(days=30) and not deadline
        ),
        postedAt=posted.isoformat() if posted else None,
        **fit,
    )


def life(card):
    title = text(card.select_one(".content h5"))
    city = text(card.select_one(".content > span")).split("|")[0].strip()
    return posting(LIFE, title, text(card.select_one(".data-pop")), city=city)


def bank(card):
    # A programme catalogue can outlast the recruiting window.
    title = text(card.select_one("h2"))
    if not re.search(
        r"^(?:young maybanker program|(?:digital )?management development program)\b",
        title,
        re.IGNORECASE,
    ):
        return
    url = card.select_one("a.apply-now")["href"]
    if not re.fullmatch(
        r"https://myhr2u\.maybank\.co\.id/myhc/rms/vacancies-(?:apply|detail)/[1-9][0-9]{0,8}",
        url,
    ):
        raise ValueError
    return posting(BANK, title, text(card), url=url, review=True)


def sinarmas(client, card):
    url = card["href"]
    if not re.fullmatch(re.escape(PAGES[SIN]) + r"/detail/[1-9]\d{0,8}", url):
        raise ValueError
    title = text(card.select_one(".spanposisi"))
    summary = text(card)
    end = re.search(r"Expired\s*:\s*(\d{4}-\d{2}-\d{2})\b", summary)
    city = re.search(r"Lokasi\s*:\s*(.{2,140})$", summary)
    if not end or not city:
        raise ValueError
    due = datetime.strptime(end[1], "%Y-%m-%d").date()
    if due < today() or not re.search(
        r"\b(?:trainee|graduate|development|mdp|odp|analyst|analis|risk|treasury|data|banking operations)\b",
        title,
        re.I,
    ):
        return
    header = read(client, url).select_one("h1")
    if text(header) != title:
        raise ValueError
    detail = text(header.parent)
    if "lowongan tidak aktif" in detail.casefold():
        return
    period = re.search(
        r"Periode Apply\s*:\s*(\d{2}-\d{2}-\d{4}) s/d (\d{2}-\d{2}-\d{4})", detail
    )
    if not period or datetime.strptime(period[2], "%d-%m-%Y").date() != due:
        raise ValueError
    if datetime.strptime(period[1], "%d-%m-%Y").date() > today():
        return
    row = posting(
        SIN,
        title,
        detail,
        url=url,
        city=city[1],
        review=not any(
            re.search(r"\b(?:apply|lamar)\b", text(a), re.I)
            for a in header.parent.select("a,button")
        ),
    )
    if row:
        row["deadline"] = due.isoformat()
    return row


def atlas(card):
    title = text(card.select_one("h3"))
    if not re.search(r"reinsurance|actuar|underwrit|reserving", title, re.IGNORECASE):
        return
    if text(card.select_one("button")).lower() != "apply now":
        raise ValueError
    city = text(card.select_one("h3").find_next_sibling("div").select_one("span"))
    date = re.search(r"\bPosted\s+([A-Z][a-z]{2} \d{1,2}, \d{4})\b", text(card))
    if not date:
        raise ValueError
    return posting(
        RE,
        title,
        text(card),
        city=city,
        posted=datetime.strptime(date[1], "%b %d, %Y").date(),
    )


def advisory(card):
    title = next(
        (text(h) for h in card.select("h2") if "Consulting Project Officer" in text(h)),
        "",
    )
    desc = text(card)
    if not all(
        x in desc
        for x in ("General Qualifications", "Responsibilities", "Jakarta–Tangerang")
    ):
        raise ValueError
    if not any(
        re.fullmatch(r"apply\s*now", a.get_text(strip=True), re.I)
        for a in card.select("a")
    ):
        raise ValueError
    return posting(ADVISORY, title, desc, city="Jakarta–Tangerang")


def car(card):
    title = next(
        (
            text(h)
            for h in card.select("h2")
            if text(h).startswith("Program Magang Bersama")
        ),
        "",
    )
    desc = " ".join(text(n) for n in card.select("div.p-article"))
    if not re.search(r"\baktuaria\b", desc, re.IGNORECASE):
        return
    if not any(
        re.fullmatch(r"/karir/form-lowongan-karyawan/\?jobId=\d+", a["href"])
        for a in card.select("a[href]")
    ):
        raise ValueError
    # Multiple possible departments. It is not a dedicated actuarial placement.
    row = posting(CAR, title, desc)
    if row:
        row["multiDepartment"] = True
    return row


def insurance(client, card):
    anchor = card.select_one("h5.card-title a")
    title = text(anchor)
    path = anchor["href"]
    if (
        not re.fullmatch(r"/job-positions/[a-z0-9-]{1,140}", path)
        or card.select_one("a.btn")["href"] != path
    ):
        raise ValueError
    url = ROOT + path
    section = read(client, url).select_one("section.apply-form-page-wrapper")
    if text(section.select_one("h1")) != title or not any(
        text(h) == "Requirements" for h in section.select("h3")
    ):
        raise ValueError
    desc = text(section)
    return posting(
        INS, title, desc, url=url, pool="future opportunities" in desc.lower()
    )


def search(name, client=None):
    client = client or Client(6)
    url = PAGES[name]
    rows = {}
    issue = None
    checked = 0
    try:
        if name == INS:
            # Rank before spending the detail budget. Only follow numbered pages linked in the list.
            cards = []
            for page in range(3):
                soup = read(
                    client, url + (f"?page={page}" if page else ""), canonical=False
                )
                nodes = soup.select("h5.card-title a[href^='/job-positions/']")
                if not nodes:
                    raise ValueError
                cards.extend(
                    a.find_parent(class_="card-body")
                    for a in nodes
                    if re.search(
                        r"actuar|reinsurer|data analyst|underwrit|pricing|reserving|graduate|trainee|risk management",
                        text(a),
                        re.IGNORECASE,
                    )
                    and "talent pool" not in text(a).lower()
                )
                if not soup.select_one(f'a[href="?page={page + 1}"]'):
                    break
            cards.sort(
                key=lambda c: (
                    not re.search(
                        "actuar|reinsurer|pricing|reserving",
                        text(c.select_one("h5")),
                        re.IGNORECASE,
                    )
                )
            )
            cards = cards[:7]

            def parse(node):
                return insurance(client, node)
        else:
            soup = read(client, url)
            if name == LIFE and not (
                soup.select_one("a.apply_form")
                and soup.select_one(
                    'form[action="https://megalife.co.id/jobs/apply/submit"]'
                )
            ):
                raise ValueError
            if name == SIN:
                cards = soup.select("a[href]:has(.spanposisi)")
                if not cards and re.search(
                    r"Fresh Graduated 0 Open position", text(soup)
                ):
                    return [], health(0)
                if len(cards) > 16:
                    cards = cards[:16]
                    issue = FetchError("parse_error")

                def parse(node):
                    return sinarmas(client, node)
            elif name == BANK:
                cards = [
                    a.find_parent("div", class_="row")
                    for a in soup.select("a.apply-now")
                ]
                parse = bank
            else:
                selector, parse = {
                    LIFE: (".list_box .list", life),
                    ADVISORY: ("main article", advisory),
                    RE: ("div.bg-white:has(h3)", atlas),
                    CAR: ("body", car),
                }[name]
                cards = soup.select(selector)
                if not cards:
                    raise ValueError
        if not cards and name != INS:
            raise ValueError
        for card in cards[:40]:
            checked += 1
            try:
                row = parse(card)
                if row:
                    # The dashboard identifies a card by URL. Do not fabricate deep links.
                    if row["url"] in rows and rows[row["url"]]["title"] != row["title"]:
                        issue = FetchError("parse_error")
                        continue
                    rows[row["url"]] = row
            except INVALID:
                issue = FetchError("parse_error")
    except FetchError as e:
        issue = e
    except INVALID:
        issue = FetchError("parse_error")
    return list(rows.values()), health(checked, issue)
