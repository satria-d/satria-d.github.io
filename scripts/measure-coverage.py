"""Opt-in, aggregates-only public collector check. Never reads the encrypted archive."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from radar.collect import BOARDS
from radar.feeds import REMOTE
from sync_jobs import coverage, gather


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip", action="append", default=[], choices=sorted(set(BOARDS) | set(REMOTE)))
    args = parser.parse_args()
    # A diagnostic cannot override denied-source cooldowns. Keep blocked hosts
    # excluded from this sample; production retains its own retry policy.
    prior = {
        name: {
            "source": name,
            "status": "policy",
            "retryAt": "2099-01-01T00:00:00+00:00",
        }
        for name in args.skip
    }
    results = gather([], 0, prior, False)
    rows = [row for jobs, _ in results for row in jobs]
    statuses = [status for _, status in results]
    report = coverage(rows, statuses, [])
    # Explicit allowlist; never emit titles, job descriptions, URL, exceptions or credentials.
    metrics = [
        "source", "status", "http", "reason", "stage", "cooldown", "found",
        "discovered", "checked", "estimatedUnique", "categories", "exclusive",
    ]
    print("DIAGNOSTIC", json.dumps({
        "history": "empty (no production data)",
        "coverage": report,
        "sources": [{k: s[k] for k in metrics if k in s} for s in statuses],
    }, ensure_ascii=False, sort_keys=True))
    if report["successful"] == 0:
        raise SystemExit("No successful detailed source in this sample.")


if __name__ == "__main__":
    main()
