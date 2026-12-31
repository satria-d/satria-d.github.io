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
from unittest.mock import patch

logging.disable(logging.CRITICAL)
ROOT = Path(__file__).resolve().parents[1]
replay = len(sys.argv) == 2 and sys.argv[1] == "--offline"
sys.path.insert(0, str(Path.cwd() if replay else ROOT))

from radar import feeds, freehire, indonesia
from radar.core import merge, now, valid_job, grouping_key
from radar.freshness import needs_review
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
    key = grouping_key([], rows)
    result["graduateMath"] = len(
        {
            key(j)
            for j in rows
            if j.get("degreeSignal")
            and j.get("experienceSignal") == "graduate"
            and not needs_review(j)
            and j.get("verification") == "verified"
            and not j.get("closed")
        }
    )
    return {
        k: result[k]
        for k in (
            "estimatedUnique",
            "activeUrls",
            "graduateMath",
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

        calls = iter(data["calls"])

        def replay_call(tool, **params):
            expected, arguments, response = next(calls)
            assert (tool, params) == (expected, arguments)
            if response is None:
                raise FetchError("parse_error")
            return response

        with patch.object(indonesia, "Published") as api:
            api.return_value.read.side_effect = replay_call
            lokr, status = indonesia.search(indonesia.LOKR)
            assert next(calls, None) is None
            assert [
                status[k] for k in ("checked", "completedQueries", "status")
            ] == data["control"]

        def compare():
            rows, info = freehire.search(sample)
            assert info["status"] == "ok"
            return report(rows + rss + lokr, info)

        original = compare()
        freehire.QUERIES = tuple(map(tuple, data["queries"]))
        expanded = compare()
        print(json.dumps([original, expanded]))
        return
    if len(sys.argv) != 2:
        raise ValueError
    sample = Sample(interval=4)

    rss_sample = Sample()

    calls = []
    rejects = {}
    detail = indonesia.detail

    def trace(*args):
        try:
            return detail(*args)
        except indonesia.INVALID as err:
            tb = err.__traceback__
            while tb.tb_next:
                tb = tb.tb_next
            line = tb.tb_lineno
            rejects[line] = rejects.get(line, 0) + 1
            raise

    class Capture(indonesia.Published):
        def read(self, tool, **arguments):
            try:
                result = super().read(tool, **arguments)
            except FetchError as err:
                calls.append((tool, arguments, None))
                raise
            calls.append((tool, arguments, result))
            return result

    with ThreadPoolExecutor(5) as pool, patch.object(
        indonesia, "Published", Capture
    ), patch.object(indonesia, "detail", trace):
        others = {
            feeds.syndication.NAME: pool.submit(feeds.syndication.search, rss_sample),
            feeds.partners.MTF: pool.submit(feeds.partners.mtf),
            feeds.partners.LAMAR: pool.submit(feeds.partners.lamar),
            indonesia.LOKR: pool.submit(indonesia.search, indonesia.LOKR),
        }
        rows, info = freehire.search(sample)
    lokr, status = others[indonesia.LOKR].result()
    print(
        "LOKR_CHECK",
        json.dumps(
            {
                k: status.get(k)
                for k in (
                    "checked",
                    "completedQueries",
                    "confirmed",
                    "invalidRows",
                    "invalidDetails",
                    "rechecked",
                    "status",
                    "http",
                )
            }
        ),
    )
    print("REJECTED_DETAIL_LINES", json.dumps(rejects))
    if status["status"] not in ("ok", "parse_error") or status[
        "completedQueries"
    ] != len(indonesia.QUERIES):
        raise SystemExit("Incomplete Lokr sample.")
    old = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--offline"],
        cwd=Path(sys.argv[1]).resolve(),
        input=json.dumps(
            {
                "entries": sample.entries,
                "rss": rss_sample.entries,
                "calls": calls,
                "control": [
                    status[k] for k in ("checked", "completedQueries", "status")
                ],
                "queries": freehire.QUERIES,
            }
        ),
        capture_output=True,
        text=True,
        check=True,
    )
    original, baseline = json.loads(old.stdout)
    print("ORIGINAL", json.dumps(original))
    assert original["queries"] == len(freehire.PREVIOUS_QUERIES)
    assert baseline["queries"] == info["completedQueries"] == len(freehire.QUERIES)
    assert baseline["checked"] == info["checked"]
    print("BASELINE", json.dumps(baseline))
    rss_rows, _ = others[feeds.syndication.NAME].result()
    print("MATCHER", json.dumps(report(rows + rss_rows + lokr, info)))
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
    print(
        "WITHOUT_LOKR",
        json.dumps(measure([j for j in full if j["source"] != indonesia.LOKR])),
    )
    if not healthy:
        raise SystemExit("Partial sample. Check per-source counters.")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - suppress third-party errors containing raw data
        raise SystemExit(
            "Comparison incomplete. Check the baseline revision and source availability."
        ) from None
