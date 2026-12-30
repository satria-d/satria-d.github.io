import argparse
import json
import os
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

from radar import alerts, employers, freehire, indonesia, jooble
from radar.collect import BOARDS, MANUAL, collect_feed, collect_source, health
from radar.core import (
    excluded_employer,
    grouping_key,
    merge,
    now,
    today,
    url_of,
    valid_job,
)
from radar.feeds import LEVER, REMOTE, collect_remote
from radar.freshness import needs_review
from radar.http_client import Client, FetchError


def legacy_jooble_pause(prior, start, retry):
    """Repair only the old exponential delay for completed, usable batches.

    Earlier collectors saved zero 'checked' and 'found' while waiting, but retained
    the last attempt counters. A server delay, denial or failed query always wins.
    """
    if (
        prior.get("source") != jooble.NAME
        or prior.get("status") != "parse_error"
        or prior.get("partial")
        or any(
            prior.get(k) for k in ("retryAfter", "wait", "http", "stage", "hostPause")
        )
    ):
        return False
    fields = [
        "completedQueries",
        "apiRequests",
        "uniqueJobs",
        "invalidRows",
        "failures",
    ]
    if any(type(prior.get(k)) is not int or prior[k] <= 0 for k in fields):
        return False
    if not (prior["completedQueries"] == len(jooble.FAMILIES) == prior["apiRequests"]):
        return False
    failures = prior["failures"]
    if failures < 2 or failures > 10000:
        return False
    try:
        at = datetime.fromisoformat(prior["at"])
        expected = at + timedelta(hours=min(72, 6 * 2 ** min(failures - 1, 4)))
        quota_ready = at + timedelta(hours=6) <= start < retry
        return quota_ready and expected <= retry <= expected + timedelta(minutes=8)
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def collect_one(
    task, old, offset, prior, at, client=None, jooble_key=None, alert_credentials=None
):
    name, feed = task
    start = datetime.fromisoformat(at)
    repaired = False
    if name not in MANUAL and prior.get("retryAt"):
        try:
            retry = datetime.fromisoformat(prior["retryAt"])
            if retry > start:
                repaired = name == jooble.NAME and legacy_jooble_pause(
                    prior, start, retry
                )
                if not repaired:
                    return [], {**prior, "cooldown": True, "found": 0, "checked": 0}
                prior = {**prior, "failures": 0}
        except (ValueError, TypeError):
            if name == jooble.NAME:
                return [], {
                    **prior,
                    "status": "configuration",
                    "cooldown": True,
                    "found": 0,
                    "checked": 0,
                }
    try:
        if name == alerts.NAME:
            jobs, info = alerts.search(alert_credentials)
        elif name == jooble.NAME:
            last = prior.get("rotation")
            rotation = (last + 1) % 4 if type(last) is int and 0 <= last < 4 else 0
            jobs, info = jooble.search(jooble_key, rotation)
        elif name in REMOTE:
            if name in employers.WORKABLE:
                jobs, info = collect_remote(name, old, client=client)
            elif name in indonesia.ENDPOINTS:
                last = prior.get("rotation")
                index = (last + 1) % 4 if type(last) is int else 0
                jobs, info = collect_remote(name, old, index)
            else:
                jobs, info = collect_remote(name, old)
        elif feed:
            jobs, info = collect_feed(*feed, client=client)
        else:
            jobs, info = collect_source(name, old, offset)
        info = dict(info)
        accepted = {
            url_of(row): row
            for row in jobs
            if valid_job(row) and not excluded_employer(row.get("company"))
        }
        if any(not valid_job(row) for row in jobs) and info["status"] == "ok":
            info["status"] = "parse_error"
    except FetchError as err:
        accepted, info = {}, health(0, err)
    except Exception:  # noqa: BLE001 - isolate source failures and suppress sensitive exception text
        # No source-provided exception, response body or URL should reach CI.
        accepted, info = {}, health(0, FetchError("parse_error"))
    withdrawn = {url for url, j in accepted.items() if j.get("publisherClosed")}
    if withdrawn:
        # Never count a withdrawal as a live discovery or add an unknown URL.
        known = {
            url_of(j) for j in old if isinstance(j, dict) and j.get("source") == name
        }
        for url in withdrawn - known:
            del accepted[url]
        info["withdrawn"] = len(withdrawn & known)
    if repaired:
        info["recoveredLocalDelay"] = 1
    status = info["status"]
    wait = info.pop("wait", 0)
    info.update(source=name, found=len(accepted.keys() - withdrawn), at=at)
    if wait:
        info["retryAfter"] = int(wait) + 1
    if status == "ok":
        info.update(lastSuccess=at, failures=0)
    elif (
        status == "parse_error"
        and (accepted or (name == jooble.NAME and info.get("usableRows", 0) > 0))
        and not wait
        and not info.get("http")
        and (
            name == jooble.NAME
            and info.get("completedQueries") == len(jooble.FAMILIES)
            or name == freehire.NAME
            and info.get("completedQueries") == len(freehire.QUERIES)
            or name in indonesia.ENDPOINTS
            and info.get("completedQueries") == len(indonesia.QUERIES)
        )
    ):
        # A rejected row is not an outage. Preserve the warning and last full
        # success. Never shorten a server delay or retry within this window.
        info.update(
            partial=True,
            failures=0,
            lastSuccess=prior.get("lastSuccess"),
            retryAt=(start + timedelta(hours=6)).isoformat(),
        )
    elif status != "manual":
        failures = prior.get("failures", 0)
        failures = 1 + (
            failures if type(failures) == int and 0 <= failures < 10000 else 0
        )
        base = 24 if status in ("blocked", "policy") else 6
        delay = max(
            min(72, base * 2 ** min(failures - 1, 4)) * 3600, info.get("retryAfter", 0)
        )
        info.update(
            failures=failures,
            lastSuccess=prior.get("lastSuccess"),
            retryAt=(datetime.now(UTC) + timedelta(seconds=delay)).isoformat(
                timespec="seconds"
            ),
        )
    if name == "Jobs Every Hour" and status == "ok":
        info["retryAt"] = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    if name == jooble.NAME and status == "ok":
        # Eight requests per six-hour window, at most two attempts each.
        info["retryAt"] = (start + timedelta(hours=6)).isoformat()
    return list(accepted.values()), info


def review_audit(previous, updates):
    """Rebuild last sync's review groups in memory. Expose aggregate counts only."""
    from radar.core import sourced_date

    prior = previous.get("jobs") or []
    last = previous.get("lastSync")
    day = sourced_date(last)
    if not day:
        return {}
    as_of = datetime.fromisoformat(day).date()
    group = grouping_key(prior)
    active = set()
    reasons = {}
    for row in prior:
        if (
            not valid_job(row)
            or row.get("lastSeen") != last
            or row.get("closed")
            or row.get("statusChecked")
            or row.get("actuarialCredential")
            or excluded_employer(row.get("company"))
        ):
            continue
        uid = group(row)
        if not needs_review(row, day=as_of):
            active.add(uid)
            continue
        reason = next(
            (
                k
                for k in (
                    "talentPool",
                    "publisherClosed",
                    "applicationUnconfirmed",
                    "staleListing",
                )
                if row.get(k)
            ),
            "ageOrMissingDate",
        )
        reasons.setdefault(uid, reason)
    pending = reasons.keys() - active
    reported = (
        (previous.get("coverage") or {}).get("pendingReview")
        if isinstance(previous.get("coverage"), dict)
        else None
    )
    observed = {group(row) for row in updates if valid_job(row)}
    recovered = {
        group(row)
        for row in updates
        if valid_job(row)
        and not (
            row.get("closed")
            or row.get("statusChecked")
            or row.get("actuarialCredential")
            or needs_review(row)
            or excluded_employer(row.get("company"))
            or (row.get("deadline") and row["deadline"] < today().isoformat())
        )
    }
    return dict(
        Counter(reasons[k] for k in pending),
        reported=reported,
        reconstructed=len(pending),
        reobserved=len(pending & observed),
        nowEligible=len(pending & recovered),
    )


def coverage(updates, statuses, old):
    automatic = [
        s
        for s in statuses
        if s["status"] != "manual" and s.get("source") != "Himalayas"
    ]
    attempted = [s for s in automatic if not s.get("cooldown")]
    key = grouping_key(old, updates)
    known = {url_of(j) for j in old}
    historical = {key(j) for j in old if valid_job(j)}
    day = today().isoformat()
    closed = {url_of(j) for j in old if url_of(j) and j.get("closed")}
    candidates = [
        j
        for j in updates
        if not j.get("closed")
        and not excluded_employer(j.get("company"))
        and not j.get("actuarialCredential")
        and not j.get("statusChecked")
        and not (j.get("verification") == "snippet" and url_of(j) in closed)
        and (not j.get("deadline") or j["deadline"] >= day)
    ]

    active = [j for j in candidates if not needs_review(j)]
    pending = {key(j) for j in candidates if needs_review(j)} - {key(j) for j in active}

    def categories(rows):
        return dict(Counter(j.get("category") or "Lainnya" for j in rows.values()))

    def signals(rows):
        return dict(
            Counter(
                "snippet"
                if j.get("verification") == "snippet"
                else j.get("experienceSignal") or "unknown"
                for j in rows.values()
            )
        )

    unique = {}
    representatives = {}
    source_groups = {}
    for j in sorted(
        active,
        key=lambda j: (
            j.get("verification") == "snippet",
            j.get("experienceEvidence") != "explicit",
            {"two_years": 0, "one_year": 1, "graduate": 2}.get(
                j.get("experienceSignal"), 3
            ),
            not j.get("postedAt"),
        ),
    ):
        unique.setdefault(url_of(j), j)
        group = key(unique[url_of(j)])
        representatives.setdefault(group, j)
        source_groups.setdefault(j.get("source"), {}).setdefault(group, j)
    historical.update(key(job) for url, job in unique.items() if url in known)
    groups = {}
    for job in active:
        groups.setdefault(key(unique[url_of(job)]), set()).add(job.get("source"))
    by_source = {}
    for row in active:
        by_source.setdefault(row.get("source"), set()).add(url_of(row))
    for info in attempted:
        urls = by_source.get(info.get("source"), set())
        local = source_groups.get(info.get("source"), {})
        info.update(
            estimatedUnique=len(local),
            newGroups=len(local.keys() - historical),
            categories=categories(local),
            experience=signals(local),
            activeUrls=len(urls),
            newUrls=len(urls - known),
            exclusive=sum(owners == {info.get("source")} for owners in groups.values()),
        )
    graduates = {
        uid: row
        for uid, row in representatives.items()
        if row.get("experienceSignal") == "graduate"
        and row.get("verification") == "verified"
    }
    new_graduates = {
        uid: row for uid, row in graduates.items() if uid not in historical
    }
    return {
        "attempted": len(attempted),
        "configured": len(automatic),
        "successful": sum(s["status"] == "ok" for s in attempted),
        "activeUrls": len(unique),
        "newUrls": len(unique.keys() - known),
        "estimatedUnique": len(groups),
        "pendingReview": len(pending),
        "newGroups": len(groups.keys() - historical),
        "categories": categories(representatives),
        "newByCategory": categories(
            {k: row for k, row in representatives.items() if k not in historical}
        ),
        "explicitGraduates": categories(graduates),
        "newGraduateGroups": len(new_graduates),
        "newGraduates": categories(new_graduates),
        "mathGraduates": categories(
            {
                key(row): row
                for row in active
                if row.get("experienceSignal") == "graduate"
                and row.get("verification") == "verified"
                and row.get("degreeSignal") is True
                and row.get("source") == "Lokr"
            }
        ),
        "uniqueExperience": signals(representatives),
        "categoryExperience": {
            name: signals(
                {k: j for k, j in representatives.items() if j.get("category") == name}
            )
            for name in categories(representatives)
        },
        "uniqueDated": sum(bool(j.get("postedAt")) for j in representatives.values()),
        "uniqueRecent": sum(
            (today() - timedelta(days=6)).isoformat()
            <= (j.get("postedAt") or "")
            <= day
            and not j.get("postedApprox")
            for j in representatives.values()
        ),
        "overlap": len(unique) - len(groups),
        "knownDates": sum(bool(j.get("postedAt")) for j in unique.values()),
        "graduateSignals": sum(
            j.get("experienceSignal") == "graduate"
            and not j.get("actuarialCredential")
            and j.get("verification") != "snippet"
            for j in unique.values()
        ),
        "explicit": sum(
            j.get("experienceEvidence") == "explicit" for j in unique.values()
        ),
    }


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


def gather(
    old, count, prior, feeds_only, at=None, jooble_key=None, alert_credentials=None
):
    at = at or now()
    lever = [(company + " · Karier", (slug, company)) for slug, company in LEVER]
    # Start the long queues early. Every queue has its own host and rate limit.
    workable = [(name, None) for name in employers.WORKABLE]
    tasks = [
        (name, None) for name in reversed(REMOTE) if name not in employers.WORKABLE
    ]
    if alert_credentials:
        tasks.append((alerts.NAME, None))
    if jooble_key:
        tasks.append((jooble.NAME, None))
    if not feeds_only:
        tasks.extend((name, None) for name in BOARDS)

    def collect(task, client=None):
        return collect_one(
            task,
            old,
            count * 6,
            prior.get(task[0], {}),
            at,
            client,
            jooble_key,
            alert_credentials,
        )

    def same_host(tenants, interval):
        # Each group of tenants shares a host. Serialize them and carry host-wide
        # denials across both remaining tenants and subsequent runs.
        client = Client(interval)
        results = []
        block = None
        for name, _ in tenants:
            previous_status = prior.get(name, {})
            if not previous_status.get("hostPause"):
                continue
            try:
                if datetime.fromisoformat(
                    previous_status["retryAt"]
                ) > datetime.fromisoformat(at):
                    block = previous_status
                    break
            except (KeyError, ValueError, TypeError):
                continue
        for task in tenants:
            name = task[0]
            if block:
                results.append(
                    (
                        [],
                        {
                            "source": name,
                            "status": block.get("status", "unavailable"),
                            "http": block.get("http"),
                            "at": prior.get(name, {}).get("at"),
                            "checked": 0,
                            "found": 0,
                            "hostPause": True,
                            "cooldown": True,
                            "retryAt": block["retryAt"],
                            "lastSuccess": prior.get(name, {}).get("lastSuccess"),
                            "failures": prior.get(name, {}).get("failures", 0),
                        },
                    )
                )
                continue
            jobs, status = collect(task, client)
            results.append((jobs, status))
            if not status.get("cooldown") and (
                client.policy_failed
                or status["status"] in {"blocked", "rate_limited"}
                or status.get("retryAfter")
            ):
                status["hostPause"] = True
                block = status
        return results

    with ThreadPoolExecutor(max_workers=6) as pool:
        shared = pool.submit(same_host, lever, 1)
        widget = pool.submit(same_host, workable, 4)
        other = list(pool.map(collect, tasks))
        results = shared.result() + widget.result() + other
    return results


def run(path, feeds_only=False, jooble_key=None, alert_credentials=None):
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
    results = gather(old, count, prior, feeds_only, at, jooble_key, alert_credentials)
    updates = [job for jobs, _ in results for job in jobs]
    statuses = [status for _, status in results]
    success = any(
        not s.get("cooldown")
        and (s["status"] == "ok" or s["found"])
        and s["source"] != "Himalayas"
        for s in statuses
    )
    report = coverage(updates, statuses, old)
    report["previousReview"] = review_audit(previous, updates)
    if feeds_only:
        statuses.extend(
            {**v, "cooldown": True, "checked": 0, "found": 0}
            for k, v in prior.items()
            if k in BOARDS
        )
    snapshot = {
        **previous,
        "jobs": merge(old, updates, at) if success else old,
        "lastAttempt": at,
        "lastSync": at if success else previous.get("lastSync"),
        "sources": statuses,
        "runCount": count + 1,
        "engine": "python-public-sources-v6",
        "coverage": report,
    }
    save(path, snapshot)
    return snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=Path("data/jobs.json"))
    parser.add_argument("--feeds-only", action="store_true")
    args = parser.parse_args()
    try:
        credentials = (
            os.environ.pop("RADAR_ALERT_USER", ""),
            os.environ.pop("RADAR_ALERT_CLIENT_ID", ""),
            os.environ.pop("RADAR_ALERT_CLIENT_SECRET", ""),
            os.environ.pop("RADAR_ALERT_REFRESH_TOKEN", ""),
        )
        run(
            args.path,
            args.feeds_only,
            os.environ.pop("JOOBLE_ID_KEY", None),
            credentials if any(credentials) else None,
        )
    except Exception:  # noqa: BLE001 - isolate source failures and suppress sensitive exception text
        raise SystemExit(
            "Sync failed. Check history format and file permissions."
        ) from None
