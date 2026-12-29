"""Public employer sitemaps/search pages and identity-checked Indonesian JSON-LD."""

import json
import re

from bs4 import BeautifulSoup
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from radar.collect import health, nodes
from radar.core import SENIOR, sourced_date, today
from radar.employers import INVALID, allianz_list, record, required
from radar.http_client import Client, FetchError

WTW = "WTW · Karier"
MARSH = "Marsh · Karier"
MAP = "https://careers.wtwco.com/sitemap.xml"
ROOT = "https://careers.marsh.com/global/en/"
ROLES = re.compile(
    r"\b(?:actuar\w+|graduate|trainee|pricing|valuation|reserving|risk|insurance|broking|analyst|consultant|consulting|internship|intern|underwriting)\b",
    re.IGNORECASE,
)


def targets(source, html):
    if source == WTW:
        root = ElementTree.fromstring(html, forbid_dtd=True)
        if root.tag.split("}")[-1] != "urlset":
            raise ValueError
        urls = {required(x.text) for x in root.findall("./{*}url/{*}loc")}
        if not urls:
            raise ValueError
        for url in sorted(urls):
            if not re.fullmatch(r"https://careers\.wtwco\.com/jobs/[a-z0-9-]+", url):
                continue
            slug = url.rsplit("/", 1)[-1]
            if (
                re.search(r"\b(?:indonesia|jakarta|bandung)\b", slug)
                and ROLES.search(slug)
                and not SENIOR.search(slug)
            ):
                yield url, url, None
        return
    for item in allianz_list(html):
        title = required(item["title"])
        if (
            item["country"] != "Indonesia"
            or item["city"] != "Jakarta"
            or item["visibilityType"] != "External"
            or "external" not in item["jobVisibility"]
            or SENIOR.search(title.lower())
            or not ROLES.search(title)
        ):
            continue
        code, seq = item["jobId"], item["jobSeqNo"]
        if not re.fullmatch(r"R_[0-9]{4,12}", code) or not re.fullmatch(
            r"[A-Z0-9]{8,80}", seq
        ):
            raise ValueError
        slug = re.sub("[^A-Za-z0-9]+", "-", title).strip("-")
        yield ROOT + "job/" + code + "/" + slug, ROOT + "job/" + seq + "/" + slug, item


def detail(source, html, url, canonical, item):
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one('link[rel="canonical"]')["href"] != canonical:
        raise ValueError
    (post,) = [
        p
        for tag in soup.select('script[type="application/ld+json"]')
        for p in nodes(json.loads(tag.string))
    ]
    identity = post["identifier"]
    company = required(post["hiringOrganization"]["name"])
    title = required(post["title"])
    if source == WTW:
        if company != "WTW" or identity["name"] != "WTW":
            raise ValueError
    elif (
        identity["name"] != "Marsh McLennan"
        or identity["value"] != item["jobId"]
        or title != item["title"]
    ):
        raise ValueError
    where = post["jobLocation"]
    places = where if isinstance(where, list) else [where]
    cities = [
        required(x["address"]["addressLocality"])
        for x in places
        if x["address"]["addressCountry"] in ("ID", "Indonesia")
    ]
    if not cities:
        raise ValueError
    expiry = sourced_date(post.get("validThrough"))
    if post.get("validThrough") and not expiry:
        raise ValueError
    if expiry and expiry < today().isoformat():
        return None
    kind = post.get("employmentType", "")
    row = record(
        source,
        company,
        title,
        url,
        ", ".join(cities),
        post["datePosted"],
        re.sub(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", "", required(post["description"])),
        ", ".join(kind) if isinstance(kind, list) else kind,
        "",
    )
    if row:
        if expiry:
            row["deadline"] = min(expiry, row.get("deadline") or expiry)
        if item and sourced_date(item.get("postedDate")) != row["postedAt"]:
            row["postedAt"] = None
    return row


def search(source, client=None):
    client = client or Client(6)
    rows = {}
    checked = 0
    issue = None
    try:
        page = client.for_feed(
            MAP if source == WTW else ROOT + "search-results?qcity=Jakarta"
        )
        for url, canonical, item in targets(source, page.text):
            if checked >= 8:
                break
            checked += 1
            try:
                row = detail(source, client.get(url).text, url, canonical, item)
                if row:
                    rows[url] = row
            except INVALID:
                issue = FetchError("parse_error")
            except FetchError as err:
                if err.code != 404:
                    raise
                issue = err
    except FetchError as err:
        issue = err
    except INVALID + (ElementTree.ParseError, DefusedXmlException):
        issue = FetchError("parse_error")
    return list(rows.values()), health(checked, issue)
