"""Reproducible coverage check without any production history or credentials."""

import argparse
from collections import Counter

from radar.core import key, url_of
from radar.feeds import collect_remote
from sync_jobs import gather


def report(results):
    records = []
    for jobs, s in results:
        if s["status"] == "manual":
            continue
        print(
            "COVERAGE", s["source"], s["status"], s.get("http"), s["checked"], len(jobs)
        )
        records.extend(j for j in jobs if not j.get("closed"))
    print(
        "COVERAGE active, URLs, estimated unique, known dates",
        len(records),
        len({url_of(j) for j in records}),
        len({key(j) for j in records}),
        sum(bool(j.get("postedAt")) for j in records),
    )
    print("COVERAGE breakdown", dict(Counter(j["category"] for j in records)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--remotive-only", action="store_true")
    args = parser.parse_args()
    if args.remotive_only:
        jobs, s = collect_remote("Remotive", [])
        report([(jobs, {**s, "source": "Remotive"})])
    else:
        report(gather([], 0, {}, True))
