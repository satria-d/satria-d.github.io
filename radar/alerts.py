"""Optional dedicated Gmail label. Extract only vacancy fields. Never follow links."""

import base64
import json
import re
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

from radar.collect import health
from radar.core import clean, eligible_location, match
from radar.http_client import FetchError, origin, retry_after

NAME = "Notifikasi lowongan"
MAX_BYTES = 384_000
DOMAINS = {
    "linkedin.com": "LinkedIn",
    "jobstreet.com": "JobStreet",
    "seek.com.au": "JobStreet",
}
LINKS = {
    "LinkedIn": (
        {"www.linkedin.com", "id.linkedin.com", "linkedin.com"},
        r"/(?:comm/)?jobs/view/(?:[\w-]+-)?(\d{5,16})/?",
        "https://www.linkedin.com/jobs/view/",
    ),
    "JobStreet": (
        {"id.jobstreet.com"},
        r"/(?:id/)?job/(\d{5,16})/?",
        "https://id.jobstreet.com/job/",
    ),
}


def sender(message):
    author = message.get("From")
    if not author or len(author.addresses) != 1:
        return
    domain = author.addresses[0].domain.lower()
    result = clean(message.get("Authentication-Results")).lower()
    if not result.startswith("mx.google.com;") or not re.search(
        r"\bdmarc=pass\b[^;]*\bheader\.from=" + re.escape(domain) + r"(?:[;\s]|$)",
        result,
    ):
        return
    return next(
        (
            name
            for suffix, name in DOMAINS.items()
            if domain == suffix or domain.endswith("." + suffix)
        ),
        None,
    )


def direct(name, href):
    hosts, pattern, base = LINKS[name]
    try:
        if origin(href) in hosts:
            found = re.fullmatch(pattern, urlsplit(href).path)
            if found:
                return base + found[1]
    except (ValueError, FetchError):
        return


def safe_field(value):
    return 2 <= len(value) <= 140 and not re.search(
        r"@|https?:|www\.|\d{7}|[<>]|unsubscribe|berhenti berlangganan|view job|apply now|lihat lowongan|[\r\n]",
        value,
        re.I,
    )


def plain_cards(via, body):
    """Strict labelled blocks only. Never infer a company from an email greeting."""
    jobs = {}
    recognized = False
    for block in re.split(r"\n[ \t]*\n", body.replace("\r", ""))[:100]:
        lines = [clean(line) for line in block.splitlines() if clean(line)]
        if len(lines) not in (4, 5):
            continue
        fields = []
        for pattern, line in zip(
            ("title|position|posisi|jabatan", "company|perusahaan", "location|lokasi"),
            lines,
        ):
            label, sep, value = line.partition(":")
            if (
                not sep
                or not re.fullmatch(pattern, label, re.I)
                or not safe_field(clean(value))
            ):
                break
            fields.append(clean(value))
        if len(fields) != 3:
            continue
        title, company, place = fields
        if not eligible_location(place):
            continue
        experience = ""
        if len(lines) == 5:
            evidence = re.fullmatch(
                r"(?:experience|pengalaman): (.{1,140})", lines[3], re.I
            )
            if not evidence or not safe_field(evidence[1]):
                continue
            experience = evidence[1]
        link = re.fullmatch(
            r"(?:(?:url|link|tautan|view job|lihat lowongan): )?(https://[^\s<>]+)",
            lines[-1],
            re.I,
        )
        url = direct(via, link[1]) if link else None
        if not url:
            continue
        recognized = True
        fit = match(title, experience, place)
        if fit:
            jobs[url] = dict(
                company=company,
                title=title,
                location=place,
                url=url,
                source=NAME,
                via=via,
                verification="snippet",
                closed=False,
                **fit,
            )
    return list(jobs.values()), recognized


def parse(raw):
    message = BytesParser(policy=policy.default).parsebytes(raw)
    via = sender(message)
    part = message.get_body(preferencelist=("html", "plain"))
    if not via or not part:
        return [], False
    if part.get_content_type() == "text/plain":
        return plain_cards(via, part.get_content())
    soup = BeautifulSoup(part.get_content(), "html.parser")
    rows = {}
    recognized = False
    for a in soup.select("a[href]")[:250]:
        url = direct(via, a["href"])
        title = clean(a.get_text(" ", strip=True))
        if not url or not safe_field(title):
            continue
        for card in a.find_parents(["td", "tr", "li", "div", "article"], limit=6):
            if len(card.select("a[href]")) > 6:
                break
            ids = {direct(via, l["href"]) for l in card.select("a[href]")} - {None}
            if ids != {url}:
                break
            text = card.get_text("\n", strip=True)
            _, sep, tail = text.partition(title)
            if not sep:
                # Multipart link titles can be spread across multiple spans.
                text = card.get_text(" ", strip=True)
                _, sep, tail = text.partition(title)
                if not sep:
                    continue
            lines = [clean(x) for x in re.split(r"[\n·•|]", tail) if clean(x)]
            if lines and re.fullmatch(r"(?:verified|terverifikasi)", lines[0], re.I):
                lines.pop(0)
            if len(lines) < 2:
                continue
            company, place = lines[:2]
            if (
                not safe_field(company)
                or not safe_field(place)
                or not eligible_location(place)
            ):
                continue
            recognized = True
            fit = match(title, " ".join(lines[2:6]), place)
            if fit:
                rows[url] = dict(
                    company=company,
                    title=title,
                    location=place,
                    url=url,
                    source=NAME,
                    via=via,
                    verification="snippet",
                    closed=False,
                    **fit,
                )
            break
    return list(rows.values()), recognized


READ_ONLY = "https://www.googleapis.com/auth/gmail.readonly"
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/"
TOKEN = "https://oauth2.googleapis.com/token"


def request_json(url, *, form=None, token=None, params=None):
    """Only fixed Google endpoints. Never echo a response, request or exception."""
    try:
        request = requests.post if form else requests.get
        with request(
            url,
            data=form,
            params=params,
            headers={"Authorization": "Bearer " + token} if token else {},
            allow_redirects=False,
            timeout=(4, 8),
            stream=True,
        ) as response:
            code = response.status_code
            if code != 200:
                status = {
                    400: "configuration",
                    401: "configuration",
                    403: "blocked",
                    429: "rate_limited",
                }
                raise FetchError(
                    status.get(code, "unavailable"),
                    code,
                    retry_after(response.headers.get("Retry-After")),
                )
            buf = bytearray()
            for chunk in response.iter_content(16384):
                if len(buf) + len(chunk) > MAX_BYTES * 2:
                    raise FetchError("parse_error")
                buf.extend(chunk)
            data = json.loads(buf)
            if not isinstance(data, dict):
                raise FetchError("parse_error")
            return data
    except requests.Timeout:
        raise FetchError("timeout") from None
    except requests.RequestException:
        raise FetchError("network") from None
    except (TypeError, ValueError, RecursionError):
        raise FetchError("parse_error") from None


def search(credentials):
    if len(credentials) != 4 or not all(
        isinstance(x, str) and x.strip() for x in credentials
    ):
        raise FetchError("configuration")
    user, client, secret, refresh = credentials
    if not re.fullmatch(r"[\w.+-]+@gmail\.com", user, re.I):
        raise FetchError("configuration")
    grant = request_json(
        TOKEN,
        form={
            "grant_type": "refresh_token",
            "client_id": client,
            "client_secret": secret,
            "refresh_token": refresh,
        },
    )
    token = grant.get("access_token")
    if (
        grant.get("scope") != READ_ONLY
        or not isinstance(token, str)
        or not token
        or grant.get("token_type") != "Bearer"
    ):
        raise FetchError("configuration")
    if request_json(GMAIL + "profile", token=token).get("emailAddress") != user:
        raise FetchError("configuration")
    labels = request_json(GMAIL + "labels", token=token).get("labels")
    allowed = (
        [
            x.get("id")
            for x in labels
            if isinstance(x, dict) and x.get("name") == "RadarKarier"
        ]
        if isinstance(labels, list)
        else []
    )
    if len(allowed) != 1 or not isinstance(allowed[0], str) or not allowed[0]:
        raise FetchError("configuration")
    data = request_json(
        GMAIL + "messages",
        token=token,
        params={
            "labelIds": allowed[0],
            "maxResults": 12,
            "q": f"newer_than:2d smaller:{MAX_BYTES} {{from:linkedin.com from:jobstreet.com from:seek.com.au}}",
        },
    )
    messages = data.get("messages", [] if data.get("resultSizeEstimate") == 0 else None)
    if not isinstance(messages, list):
        raise FetchError("parse_error")
    rows = {}
    checked = 0
    problem = None
    for item in messages[:12]:
        try:
            ident = item["id"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", ident):
                raise ValueError
            message = request_json(
                GMAIL + "messages/" + ident, token=token, params={"format": "raw"}
            )
            if (
                message["id"] != ident
                or not isinstance(message["labelIds"], list)
                or allowed[0] not in message["labelIds"]
            ):
                raise ValueError
            raw = message["raw"]
            payload = base64.b64decode(
                raw + "=" * (-len(raw) % 4), altchars=b"-_", validate=True
            )
            if len(payload) > MAX_BYTES:
                raise ValueError
            checked += 1
            jobs, recognized = parse(payload)
            if not recognized:
                problem = FetchError("parse_error")
            rows.update({j["url"]: j for j in jobs})
        except FetchError as issue:
            problem = issue
            break
        except (
            ValueError,
            KeyError,
            LookupError,
            AttributeError,
            TypeError,
            RecursionError,
        ):
            problem = FetchError("parse_error")
    counts = {name: sum(j["via"] == name for j in rows.values()) for name in LINKS}
    return list(rows.values()), {**health(checked, problem), "alertLinks": counts}
