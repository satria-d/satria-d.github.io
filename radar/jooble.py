"""Opt-in Indonesian REST search. The API key must never enter the dataset or logs."""

import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from radar.collect import health
from radar.core import clean, match
from radar.http_client import Client, FetchError, origin

NAME = "Jooble Indonesia"
SEARCHES = (
    ("data analyst, business intelligence, business analyst", "Bandung"),
    ("management trainee, officer development program, graduate trainee", "Indonesia"),
    ("actuarial, actuary, aktuaria, aktuaris", "Indonesia"),
    ("risk management, risk analyst, credit analyst, analis kredit", "Indonesia"),
    ("data operations, reporting analyst, data analyst", "Jakarta"),
    ("banking, bank operations, teller", "Bandung"),
    ("underwriting, insurance analyst, insurance pricing, reserving, actuarial valuation", "Indonesia"),
    ("treasury, asset liability management, graduate banking, corporate banking, investment banking, ODP", "Indonesia"),
)


def listing(row):
    fields = ("link", "title", "location", "company", "snippet")
    if not isinstance(row, dict) or not all(
        isinstance(row.get(k), str) and row[k].strip() for k in fields
    ):
        raise ValueError
    url = row["link"]
    if origin(url) != "id.jooble.org" or urlsplit(url).path.startswith("/api/"):
        raise ValueError
    desc = clean(BeautifulSoup(row["snippet"], "html.parser").get_text(" "))
    if not desc:
        raise ValueError
    fit = match(row["title"], desc, row["location"])
    if fit:
        return dict(
            url=url,
            source=NAME,
            company=clean(row["company"]),
            title=clean(row["title"]),
            location=clean(row["location"]),
            evidence=desc[:1800],
            verification="snippet",
            closed=False,
            **fit,
        )


def search(key):
    if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{8,160}", key):
        raise FetchError("configuration")
    endpoint = "https://id.jooble.org/api/" + key
    client = Client(min_interval=3)
    checked = 0
    results = []
    problem = None
    try:
        client.check_policy("https://id.jooble.org/")
        for keywords, location in SEARCHES:
            response = client.get(
                endpoint,
                payload={
                    "keywords": keywords,
                    "location": location,
                    "page": 1,
                    "ResultOnPage": 20,
                },
            )
            if key in response.text:
                raise ValueError
            data = response.json()
            if not isinstance(data.get("jobs"), list) or key in str(data):
                raise ValueError
            for row in data["jobs"]:
                checked += 1
                try:
                    job = listing(row)
                    if job and key not in str(job):
                        results.append(job)
                except (ValueError, TypeError, FetchError):
                    problem = FetchError("parse_error")
    except FetchError as err:
        problem = err
    except (ValueError, TypeError, AttributeError, KeyError):
        problem = FetchError("parse_error")
    return results, health(checked, problem)
