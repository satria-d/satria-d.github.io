"""Opt-in, aggregates-only public collector check. Never reads the encrypted archive."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from radar import consulting, employers, freehire
from radar.collect import BOARDS
from radar.feeds import LEVER, REMOTE
from sync_jobs import coverage, gather

PAUSED = frozenset({"LinkedIn", "JobStreet", "Kalibrr", "YubHub", "Glints", "Jobs Every Hour"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip", action="append", default=[], choices=sorted(set(BOARDS) | set(REMOTE)))
    parser.add_argument("--include-paused", action="append", default=[], choices=sorted(PAUSED),
                        help="Only after confirming authorization and the retry window has elapsed.")
    parser.add_argument("--employer-check", action="store_true",
        help="Only the standalone insurer and Workable accounts. Optional Kalibrr listing check.")
    parser.add_argument("--graduate-check", action="store_true",
        help="Only WTW, Marsh and Freehire. No credentials or archive.")
    args = parser.parse_args()
    # The sample has no production history. Default to the known paused sources,
    # and require an explicit opt-in before attempting a previously paused host.
    skipped = (PAUSED - set(args.include_paused)) | set(args.skip)
    if args.employer_check or args.graduate_check:
        available = set(BOARDS) | set(REMOTE) | {company + " · Karier" for _,company in LEVER}
        allowed = {employers.ALLIANZ,*employers.WORKABLE}
        if "Kalibrr" in args.include_paused:
            allowed.add("Kalibrr")
        if args.graduate_check:
            allowed = {consulting.WTW, consulting.MARSH, freehire.NAME}
        skipped |= available - allowed
    prior = {
        name: {
            "source": name,
            "status": "policy",
            "retryAt": "2099-01-01T00:00:00+00:00",
        }
        for name in skipped
    }
    results = gather([], 0, prior, False)
    rows = [row for jobs, _ in results for row in jobs]
    statuses = [status for _, status in results]
    report = coverage(rows, statuses, [])
    # Explicit allowlist; never emit titles, job descriptions, URL, exceptions or credentials.
    metrics = [
        "source", "status", "http", "reason", "stage", "cooldown", "found",
        "discovered", "checked", "viaPublisher", "indexGraduate", "indexRecentDegree", "completedQueries", "invalidRows", "estimatedUnique", "categories", "exclusive", "experience",
    ]
    print("DIAGNOSTIC", json.dumps({
        "history": "empty (no production data)",
        "coverage": report,
        "sources": [{k: s[k] for k in metrics if k in s} for s in statuses if not (args.employer_check or args.graduate_check) or not s.get("cooldown")],
    }, ensure_ascii=False, sort_keys=True))
    if report["successful"] == 0:
        raise SystemExit("No successful detailed source in this sample.")


if __name__ == "__main__":
    main()
