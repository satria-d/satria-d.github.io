"""Read the public career index and corresponding details. Never follow the application link."""

import re

from bs4 import BeautifulSoup

from radar.boards import closing_date
from radar.collect import CLOSED, health
from radar.core import clean, match, today
from radar.employers import INVALID
from radar.http_client import Client, FetchError

NAME = "FLIN"
BOARD = "https://flin.co.id/karir/"
CARD = re.compile(r"/karir/\?flinjob=([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})")
FOCUS = re.compile(
    r"\b(?:credit|underwrit\w*|risk|data analyst|business intelligence|business analyst|management trainee|graduate program)\b",
    re.I,
)


def field(node, selector):
    value = clean(node.select_one(selector).get_text(" ", strip=True))
    if not value:
        raise ValueError
    return value


def listing(html, uid, title, city):
    page = BeautifulSoup(html, "html.parser").select_one(".flin-careers")
    if (
        field(page, "h1.flc-detail__title") != title
        or field(page, ".flc-badge") != city
        or page.select_one("a.flc-btn[href]")["href"]
        != "https://flin.co.id/detail-career/?job=" + uid
    ):
        raise ValueError
    desc = field(page, ".flc-detail__body")
    if len(desc) < 100:
        raise ValueError
    deadline = closing_date(desc)
    if CLOSED.search(desc) or (deadline and deadline < today().isoformat()):
        return None
    location = city.removeprefix("📍").strip()
    result = match(title, desc, location)
    if result:
        return dict(
            company=NAME,
            source=NAME,
            title=title,
            location=location,
            url=BOARD + "?flinjob=" + uid,
            verification="verified",
            closed=False,
            deadline=deadline,
            **result,
        )


def search(client=None):
    client = client or Client(6)
    checked = 0
    rows = []
    seen = set()
    issue = None
    try:
        page = BeautifulSoup(client.for_feed(BOARD).text, "html.parser")
        cards = page.select(".flin-careers a.flc-card[href]")
        if not cards:
            raise ValueError
        for card in cards:
            try:
                title = field(card, ".flc-card__title")
                if not FOCUS.search(title):
                    continue
                uid = CARD.fullmatch(card["href"])[1]
                city = field(card, ".flc-badge")
                if uid in seen:
                    continue
                if checked >= 5:
                    break
                seen.add(uid)
                checked += 1
                url = BOARD + "?flinjob=" + uid
                detail = client.for_feed(url)
                if detail.url != url:
                    raise ValueError
                row = listing(detail.text, uid, title, city)
                if row:
                    rows.append(row)
            except INVALID:
                issue = FetchError("parse_error")
    except FetchError as exc:
        issue = exc
    except INVALID:
        issue = FetchError("parse_error")
    return rows, health(checked, issue)
