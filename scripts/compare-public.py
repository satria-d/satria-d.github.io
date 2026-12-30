"""Compare two checkouts using one in-memory set of live public responses.

Run only as a deliberate network diagnostic. Pass the trusted baseline checkout
as the argument. A previous collector cannot query the network during replay.
No passwords, historical data, provider keys, or raw job output are necessary.
"""

import json
import logging
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

logging.disable(logging.CRITICAL)
ROOT = Path(__file__).resolve().parents[1]
replay = len(sys.argv) == 2 and sys.argv[1] == "--offline"
sys.path.insert(0, str(Path.cwd() if replay else ROOT))

from radar import feeds, freehire
from radar.core import merge, now, valid_job
from radar.http_client import Body, Client, FetchError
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
            "uniqueRecent",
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
        data = json.load(sys.stdin)
        sample = Sample(data["entries"])
        rss, rss_status = feeds.syndication.search(Sample(data["rss"]))
        assert rss_status["status"] == "ok"

        def compare():
            rows, info = freehire.search(sample)
            assert info["status"] == "ok"
            return report(rows + rss, info)

        original = compare()
        freehire.QUERIES = tuple(map(tuple, data["queries"]))
        expanded = compare()
        print(json.dumps([original, expanded]))
        return
    if len(sys.argv) != 2:
        raise ValueError
    sample = Sample(interval=4)

    rss_sample = Sample()

    def collect(name):
        if name == feeds.syndication.NAME:
            return feeds.syndication.search(rss_sample)
        if name == feeds.early.IOH:
            return feeds.early.search(name, Sample(), Sample())
        return feeds.collect_remote(
            name, [], client=Sample(interval=20 if name == feeds.early.ITS else 6)
        )

    with ThreadPoolExecutor(4) as pool:
        others = {
            name: pool.submit(collect, name)
            for name in (*feeds.early.SOURCES, feeds.syndication.NAME)
        }
        rows, info = freehire.search(sample)
    old = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--offline"],
        cwd=Path(sys.argv[1]).resolve(),
        input=json.dumps(
            {
                "entries": sample.entries,
                "rss": rss_sample.entries,
                "queries": freehire.QUERIES,
            }
        ),
        capture_output=True,
        text=True,
        check=True,
    )
    original, baseline = json.loads(old.stdout)
    print("ORIGINAL", json.dumps(original))
    assert original["queries"] == len(freehire.BASE_QUERIES)
    assert baseline["queries"] == info["completedQueries"] == len(freehire.QUERIES)
    assert baseline["checked"] == info["checked"]
    print("BASELINE", json.dumps(baseline))
    rss_rows, _ = others[feeds.syndication.NAME].result()
    print("MATCHER", json.dumps(report(rows + rss_rows, info)))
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
                            "viaPublisher",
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
    except Exception:  # noqa: BLE001 - suppress third-party errors containing raw data
        raise SystemExit(
            "Comparison incomplete. Check the baseline revision and source availability."
        ) from None
