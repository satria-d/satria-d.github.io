"""Compare two checkouts using one in-memory set of live public responses.

Run only as a deliberate network diagnostic. Pass the trusted baseline checkout
as the argument. A previous collector cannot query the network during replay.
No passwords, historical data, provider keys, or raw job output are necessary.
"""

import json
import logging
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

logging.disable(logging.CRITICAL)
ROOT = Path(__file__).resolve().parents[1]
replay = len(sys.argv) == 2 and sys.argv[1] == "--offline"
sys.path.insert(0, str(Path.cwd() if replay else ROOT))

from radar import freehire, feeds
from radar.http_client import Body, Client, FetchError
from radar.core import merge, now, valid_job
from sync_jobs import coverage


class Sample:
    def __init__(self, responses=None, interval=6):
        self.entries = responses if responses is not None else {}
        self.online = responses is None
        self.client = Client(interval)
        self.client.end += 160

    def for_feed(self, url):
        if url not in self.entries:
            if not self.online:
                raise FetchError("unavailable")
            r = self.client.for_feed(url)
            if r.url != url:
                raise FetchError("blocked")
            self.entries[url] = r.text
        return Body(200, {}, url, self.entries[url])


def measure(rows):
    assert all(valid_job(j) for j in rows)
    merged = merge([], rows, now())
    assert len(merge(merged, rows, now())) == len(merged)
    result = coverage(rows, [], [])
    return {
        k: result[k]
        for k in (
            "estimatedUnique",
            "activeUrls",
            "overlap",
            "categories",
            "uniqueExperience",
            "pendingReview",
        )
    }


def report(rows, info):
    return {
        **measure(rows),
        "linkedin": info["viaPublisher"]["LinkedIn"],
        "queries": info["completedQueries"],
        "checked": info["checked"],
    }


def main():
    if replay:
        sample = Sample(json.load(sys.stdin))
        print(json.dumps(report(*freehire.search(sample))))
        return
    if len(sys.argv) != 2:
        raise ValueError
    sample = Sample(interval=4)
    with ThreadPoolExecutor(4) as pool:
        others = {
            name: pool.submit(feeds.collect_remote, name, [], client=Sample())
            for name in (*feeds.direct.SCHEDULED, feeds.syndication.NAME)
        }
        rows, info = freehire.search(sample)
    old = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--offline"],
        cwd=Path(sys.argv[1]).resolve(),
        input=json.dumps(sample.entries),
        capture_output=True,
        text=True,
        check=True,
    )
    baseline = json.loads(old.stdout)
    assert baseline["queries"] == info["completedQueries"] == len(freehire.QUERIES)
    assert baseline["checked"] == info["checked"]
    print("BASELINE", json.dumps(baseline))
    print("MATCHER", json.dumps(report(rows, info)))
    full = rows.copy()
    healthy = info["status"] == "ok"
    for name, future in others.items():
        extra, status = future.result()
        full.extend(extra)
        healthy &= status["status"] == "ok"
        print(
            name,
            json.dumps(
                {
                    **measure(extra),
                    **{
                        k: status[k]
                        for k in (
                            "checked",
                            "publisherIds",
                            "completedQueries",
                            "http",
                            "status",
                        )
                        if k in status
                    },
                }
            ),
        )
    print("WITH_PORTALS", json.dumps(measure(full)))
    if not healthy:
        raise SystemExit("Partial sample. Check per-source counters.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(
            "Comparison incomplete. Check the baseline revision and source availability."
        ) from None
