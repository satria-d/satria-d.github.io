"""Paired public replay. Run with a trusted PR #8 checkout. No production data."""

import json
import logging
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

logging.disable(logging.CRITICAL)
replay = sys.argv[1:] == ["--offline"]
sys.path.insert(0, str(Path.cwd() if replay else Path(__file__).resolve().parents[1]))
from bs4 import BeautifulSoup

from radar import indonesia as ind
from radar.boards import career_priority
from radar.collect import parse_detail
from radar.core import canonical, excluded_employer, merge, now, valid_job
from radar.http_client import Body, Client
from radar.published import Published
from sync_jobs import coverage


def offices():
    client = Client(6)
    from radar.collect import AMPLIFY

    source = client.for_feed(AMPLIFY)
    assert source.url == AMPLIFY
    links = {
        a["href"]
        for a in BeautifulSoup(source.text, "html.parser").select("a.jobTitle-link")
        if re.fullmatch(r"/job/Jakarta-[^/?#]+/[0-9]+/", a["href"])
        and re.search(r"Amplify Program", a.get_text())
        and career_priority(a.get_text()) is not None
    }
    result = []
    for href in sorted(links)[:4]:
        url = urljoin(AMPLIFY, href)
        body = client.for_feed(url)
        assert body.url == url
        result.append([url, body.text])
    assert result
    return result


def listings():
    client = Client(5)
    client.end += 110
    api = Published(client, ind.ENDPOINTS[ind.LOKR])
    selected = {}
    for term in (
        "actuarial",
        "actuarial pricing",
        "graduate program",
        "graduate analyst",
        "graduate trainee",
        "graduate development",
    ):
        items = api.read("cari_lowongan", kata_kunci=term)["lowongan"]
        for row in items[:20]:
            url, title, company, location = ind.identity(ind.LOKR, row)
            if (
                excluded_employer(company)
                or not ind.DOMESTIC.search(location)
                or ind.rank(title, company) not in (0, 1)
            ):
                continue
            if re.search("actuar|graduate|amplify", title, re.I):
                selected.setdefault(url, row)
    sample = []
    proofs = 0
    for row in list(selected.values())[:18]:
        detail = api.read("detail_lowongan", lowongan=row["url"])
        item = ind.detail(ind.LOKR, row, detail)
        proof = None
        if item and proofs < 3 and ind.eligible(item):
            proofs += 1
            result = client.for_feed(item["url"])
            assert result.url == item["url"]
            proof = result.text
        sample.append([row, detail, proof])
    assert sample
    return sample


def classify(sample):
    found = []
    for row, detail, proof in sample["index"]:
        job = ind.detail(ind.LOKR, row, detail)
        if job:
            if not replay and proof:
                stamp = ind.confirmation(job, Body(200, {}, job["url"], proof))
                if stamp:
                    job.update(publisherConfirmedOn=stamp, datedConfirmation=True)
            found.append(job)
    for url, page in sample["company"]:
        job = parse_detail(canonical(url), page, board="Deloitte")
        if job and job.get("match"):
            found.append(job)
    return found


def report(found):
    assert all(valid_job(j) for j in found)
    initial = merge([], found, now())
    assert len(merge(initial, found, now())) == len(initial)
    stats = coverage(found, [], [])
    return {
        k: stats[k]
        for k in (
            "estimatedUnique",
            "activeUrls",
            "pendingReview",
            "categories",
            "uniqueExperience",
            "uniqueRecent",
            "overlap",
        )
    }


def main():
    if replay:
        print(json.dumps(report(classify(json.load(sys.stdin)))))
        return
    from radar import syndication

    with ThreadPoolExecutor(3) as pool:
        company = pool.submit(offices)
        portal = pool.submit(syndication.search, secondary=True)
        sample = {"index": listings(), "company": company.result()}
    extra, health = portal.result()
    old = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--offline"],
        cwd=Path(sys.argv[1]).resolve(),
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=True,
    )
    new = classify(sample)
    print(
        "CHECKED",
        len(sample["index"]),
        len(sample["company"]),
        health["checked"],
        health["status"],
    )
    print("BEFORE", json.dumps(json.loads(old.stdout)))
    print("AFTER", json.dumps(report(new)))
    print("PORTALS", json.dumps(report(new + extra)))
    print("REFERRALS", health["reviewLinkedIn"], health["reviewJobStreet"])
    print("MATH_PROOFS_BY_ROLE", json.dumps({
        group: sum(bool(j.get("datedConfirmation")) and group in j["title"].lower()
                   for j in new)
        for group in ("pricing", "valuation", "reserving", "modelling", "graduate")
    }))
    print("PROOFS", sum(bool(j.get("datedConfirmation")) for j in new))
    if health["status"] != "ok":
        raise SystemExit("Incomplete RSS collection")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - don't log payloads, URLs or exception text
        raise SystemExit("Incomplete public comparison") from None
