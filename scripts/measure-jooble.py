"""One-shot read-only check of Jooble. No dashboard, archive or raw response output."""

import argparse
import json
import logging
import os
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from radar import jooble
from radar.core import merge, now, url_of
from sync_jobs import collect_one, coverage


def main():
    logging.disable(logging.CRITICAL)
    warnings.filterwarnings("ignore")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rotation", type=int, choices=range(4), default=0)
    rotation = parser.parse_args().rotation
    secret = os.environ.pop("JOOBLE_ID_KEY", "")
    if not secret:
        raise SystemExit("Jooble credential unavailable.")
    rows, status = collect_one(
        (jooble.NAME, None),
        [],
        0,
        {"rotation": (rotation - 1) % 4},
        now(),
        jooble_key=secret,
    )
    counts = coverage(rows, [status], [])
    merged = merge([], rows, now())
    repeat = merge(merged, rows, now())
    identities = [url_of(row) for row in rows]
    if not (
        len(set(identities)) == len(rows)
        and identities == [url_of(row) for row in merged]
        and identities == [url_of(row) for row in repeat]
    ) or any(
        row.get("source") != jooble.NAME or row.get("verification") != "snippet"
        for row in rows
    ):
        raise SystemExit("Jooble consistency check failed.")
    allowed = (
        "status",
        "http",
        "apiRequests",
        "completedQueries",
        "invalidRows",
        "issues",
        "checked",
        "matchedRows",
        "found",
        "repeatedIds",
        "uniqueJobs",
        "categories",
        "rotation",
    )
    result = {k: status[k] for k in allowed if k in status}
    result.update(
        publisherCount=len({j["publisher"] for j in rows if j.get("publisher")}),
        joobleListingURLs=sum(
            url_of(j).startswith("https://id.jooble.org/desc/") for j in rows
        ),
        datedUpdates=sum(bool(j.get("updatedOn")) for j in rows),
        stableOnReplay=True,
        estimatedUnique=counts["estimatedUnique"],
    )
    line = json.dumps(result, sort_keys=True)
    if secret.lower() in (line + str(rows)).lower():
        raise SystemExit("Unexpected response.")
    print("JOOBLE_METRICS", line)
    if status["status"] != "ok" or status.get("completedQueries") != 8:
        raise SystemExit("Jooble check incomplete.")


if __name__ == "__main__":
    main()
