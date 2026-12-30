"""Bounded, stateless HTTPS reads. Never persist exception text, URLs or cookies."""

import json
import random
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

import requests
from protego import Protego

AGENT = "RadarKarier"
PUBLIC_SEARCH = {
    "jobseveryhour.com": {"search_jobs", "get_job"},
    "api.fungsi.id": {"search_jobs", "get_job"},
    "lokr.id": {"cari_lowongan", "detail_lowongan"},
}
MAX_BYTES = 6_000_000


class FetchError(Exception):
    def __init__(self, state, code=None, wait=0, *, reason=None):
        self.reason = reason
        self.stage = None
        super().__init__(state)
        self.state, self.code, self.wait = state, code, wait


def retry_after(value):
    try:
        if not value:
            return 0
        if value.strip().isdigit():
            return min(int(value), 10**10)
        return min(
            10**10, max(0, parsedate_to_datetime(value).timestamp() - time.time())
        )
    except (ValueError, OverflowError, TypeError, OSError, IndexError):
        return 0


def origin(url):
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443)
        or "\\" in url
    ):
        raise FetchError("blocked")
    return parts.hostname


@dataclass
class Body:
    status_code: int
    headers: dict
    url: str
    text: str

    def json(self):
        return json.loads(self.text)


class Client:
    def __init__(self, min_interval=1):
        self.min_interval = max(1, min_interval)
        self.end = time.monotonic() + 120
        self.robots = None
        self.policy_failed = False
        self.host = None
        self.next_read = 0
        self.api_requests = 0

    def for_feed(self, url):
        if self.host is None:
            self.policy_failed = True
            self.check_policy(url)
            self.policy_failed = False
        if self.host != origin(url) or self.robots is None:
            raise FetchError("policy")
        return self.get(url)

    def _read(self, url, payload=None):
        remaining = self.end - time.monotonic()
        if remaining < 1:
            raise FetchError("unavailable")
        method = requests.get if payload is None else requests.post
        with method(
            url,
            **({"json": payload} if payload is not None else {}),
            timeout=(
                min(
                    8 if origin(url) in {"careers.its.ac.id", "skha.co.id"} else 5,
                    remaining,
                ),
                min(
                    25 if origin(url) in {"careers.its.ac.id", "skha.co.id"} else 12,
                    remaining,
                ),
            ),
            headers={
                "User-Agent": AGENT
                + "/1.0 (personal career tracker; public pages only)",
                "Accept": "application/json, text/event-stream"
                if url in {f"https://{name}/mcp" for name in PUBLIC_SEARCH}
                else "application/xml,text/xml"
                if urlsplit(url).path.endswith(".xml")
                else "application/json,text/html,text/plain",
            },
            allow_redirects=False,
            stream=True,
        ) as r:
            if r.status_code != 200:
                return r
            body = bytearray()
            for chunk in r.iter_content(65536):
                if time.monotonic() > self.end or len(body) + len(chunk) > MAX_BYTES:
                    raise FetchError("unavailable")
                body.extend(chunk)
            # Build a buffered response without relying on private requests attributes.
            return Body(
                r.status_code,
                r.headers,
                r.url,
                bytes(body).decode(
                    r.encoding
                    if r.encoding and r.encoding.lower() != "iso-8859-1"
                    else "utf-8",
                    errors="replace",
                ),
            )

    def get(self, url, *, payload=None):
        host = origin(url)
        if payload is not None and (
            not (
                self.host == "id.jooble.org"
                and url.startswith("https://id.jooble.org/api/")
                or self.host in PUBLIC_SEARCH
                and url == f"https://{self.host}/mcp"
                and isinstance(payload, dict)
                and (
                    payload.get("method")
                    in {"initialize", "notifications/initialized", "tools/list"}
                    or payload.get("method") == "tools/call"
                    and isinstance(payload.get("params"), dict)
                    and payload["params"].get("name") in PUBLIC_SEARCH[self.host]
                )
            )
            or self.robots is None
        ):
            raise FetchError("policy")
        if self.host and host != self.host:
            raise FetchError("policy")
        redirects = 0
        retries = 0
        while True:
            if self.robots is not None and not self.robots.can_fetch(url, AGENT):
                raise FetchError("policy", reason="robots_path")
            delay = max(0, self.next_read - time.monotonic())
            if delay > self.end - time.monotonic():
                raise FetchError("unavailable", wait=delay)
            if delay:
                time.sleep(delay)
            if self.robots is not None:
                rate = self.robots.request_rate(AGENT)
                if rate and (not rate.requests or rate.start_time or rate.end_time):
                    raise FetchError("policy")
                self.next_read = time.monotonic() + max(
                    self.min_interval,
                    self.robots.crawl_delay(AGENT) or 0,
                    rate.seconds / max(rate.requests, 1) if rate else 0,
                )
            failure = "unavailable"
            try:
                if host == "id.jooble.org" and payload is not None:
                    self.api_requests += 1
                r = self._read(url, payload)
                code = r.status_code
                wait = retry_after(r.headers.get("Retry-After"))
                if code == 200:
                    return r
                if code in (401, 403, 407, 451):
                    raise FetchError("blocked", code, wait)
                if code in (301, 302, 303, 307, 308):
                    if payload is not None:
                        raise FetchError("blocked", code, wait)
                    dest = urljoin(url, r.headers.get("Location", ""))
                    if dest == url:
                        raise FetchError("blocked", code, wait, reason="redirect_loop")
                    if redirects >= 2:
                        raise FetchError("blocked", code, wait, reason="redirect_limit")
                    if origin(dest) != host:
                        raise FetchError("blocked", code, wait, reason="redirect_host")
                    if wait:
                        raise FetchError("blocked", code, wait, reason="redirect_wait")
                    redirects += 1
                    url = dest
                    continue
                if code not in (408, 429) and not 500 <= code < 600:
                    raise FetchError("unavailable", code, wait)
            except requests.exceptions.SSLError:
                raise FetchError("unavailable") from None
            except requests.Timeout:
                failure, code, wait = "timeout", None, 0
            except (requests.ConnectionError, requests.exceptions.ChunkedEncodingError):
                failure, code, wait = "network", None, 0
            except requests.RequestException:
                raise FetchError("unavailable") from None
            delay = max(wait, 2**retries + random.uniform(0, 0.5))
            if (
                host == "jobseveryhour.com"
                or (host == "id.jooble.org" and (retries >= 1 or code == 429))
                or (
                    host in {"careers.its.ac.id", "skha.co.id"}
                    and (retries >= 1 or code == 429)
                )
                or retries >= 2
                or delay > min(8, self.end - time.monotonic())
            ):
                raise FetchError("rate_limited" if code == 429 else failure, code, wait)
            retries += 1
            time.sleep(delay)

    def check_policy(self, board):
        try:
            result = self.get(urljoin(board, "/robots.txt"))
        except FetchError as err:
            if err.code != 404 or err.wait:
                err.stage = "robots"
                raise
            rules = ""
        else:
            if result.text.lstrip().startswith("<"):
                raise FetchError("policy", reason="robots_html")
            rules = result.text
        self.robots = Protego.parse(rules)
        self.host = origin(board)
        self.next_read = time.monotonic() + max(
            self.min_interval, self.robots.crawl_delay(AGENT) or 0
        )
