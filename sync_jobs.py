import argparse
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

from radar.collect import BOARDS, FEEDS, MANUAL, collect_feed, collect_source, health
from radar.core import merge, now, url_of, valid_job
from radar.http_client import FetchError


def collect_one(task, old, offset, prior, at):
    name, feed = task
    start = datetime.fromisoformat(at)
    if name not in MANUAL and prior.get("retryAt"):
        try:
            if datetime.fromisoformat(prior["retryAt"]) > start:
                return [], {**prior, "cooldown": True, "found": 0, "checked": 0}
        except (ValueError, TypeError):
            pass
    try:
        jobs, info = collect_feed(*feed) if feed else collect_source(name, old, offset)
        accepted = {url_of(row): row for row in jobs if valid_job(row)}
        if any(not valid_job(row) for row in jobs) and info["status"] == "ok":
            info["status"] = "parse_error"
    except FetchError as err:
        accepted, info = {}, health(0, err)
    except Exception:  # noqa: BLE001 - isolate source failures and suppress sensitive exception text
        # No source-provided exception, response body or URL should reach CI.
        accepted, info = {}, health(0, FetchError("parse_error"))
    status = info["status"]
    wait = info.pop("wait", 0)
    info.update(source=name, found=len(accepted), at=at)
    if status == "ok":
        info.update(lastSuccess=at, failures=0)
    elif status != "manual":
        failures = prior.get("failures", 0)
        failures = 1 + (
            failures if type(failures) == int and 0 <= failures < 10000 else 0
        )
        base = 24 if status in ("blocked", "policy") else 6
        delay = max(min(72, base * 2 ** min(failures - 1, 4)) * 3600, wait)
        info.update(
            failures=failures,
            lastSuccess=prior.get("lastSuccess"),
            retryAt=(datetime.now(UTC) + timedelta(seconds=delay)).isoformat(
                timespec="seconds"
            ),
        )
    return list(accepted.values()), info


def save(path, snapshot):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, delete=False, encoding="utf-8"
        ) as f:
            tmp = Path(f.name)
            json.dump(snapshot, f, ensure_ascii=False, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def run(path, feeds_only=False):
    previous = (
        json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"jobs": []}
    )
    if not isinstance(previous, dict) or not isinstance(previous.get("jobs"), list):
        raise TypeError("Invalid history")
    old = previous["jobs"]
    at = now()
    count = previous.get("runCount", 0)
    if type(count) is not int or count < 0:
        count = 0
    sources = previous.get("sources")
    prior = {
        s["source"]: s
        for s in (sources if isinstance(sources, list) else [])
        if isinstance(s, dict) and isinstance(s.get("source"), str)
    }
    tasks = [(company + " · Karier", (slug, company)) for slug, company in FEEDS]
    tasks.append(("Xendit · Karier", ("xendit", "Xendit", True)))
    if not feeds_only:
        tasks.extend((name, None) for name in BOARDS)
    updates = []
    statuses = []

    def collect(task):
        return collect_one(task, old, count * 6, prior.get(task[0], {}), at)

    with ThreadPoolExecutor(max_workers=4) as pool:
        for jobs, status in pool.map(collect, tasks):
            updates.extend(jobs)
            statuses.append(status)
    success = any(s["status"] == "ok" or s["found"] for s in statuses)
    if feeds_only:
        statuses.extend(v for k, v in prior.items() if k in BOARDS)
    snapshot = {
        **previous,
        "jobs": merge(old, updates, at) if success else old,
        "lastAttempt": at,
        "lastSync": at if success else previous.get("lastSync"),
        "sources": statuses,
        "runCount": count + 1,
        "engine": "python-public-sources-v2",
    }
    save(path, snapshot)
    return snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=Path("data/jobs.json"))
    parser.add_argument("--feeds-only", action="store_true")
    args = parser.parse_args()
    try:
        run(args.path, args.feeds_only)
    except Exception:  # noqa: BLE001 - isolate source failures and suppress sensitive exception text
        raise SystemExit(
            "Sync failed. Check history format and file permissions."
        ) from None
