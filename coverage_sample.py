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


def evaluate_country_feed():
    """Measure an expiring feed in memory only, with no private inputs."""
    from radar.http_client import Client,FetchError
    from radar.core import match
    from bs4 import BeautifulSoup
    from datetime import datetime,UTC
    from urllib.parse import urlencode
    client=Client()
    seen=set()
    found=[]
    try:
        for q in ("analyst","actuarial","trainee"):
            params=urlencode(dict(q=q,country="ID",seniority="Entry-level",sort="recent"))
            data=client.for_feed("https://himalayas.app/jobs/api/search?"+params).json()
            for j in data["jobs"]:
                if j["guid"] in seen:continue
                seen.add(j["guid"])
                if j.get("expiryDate",0)<=datetime.now(UTC).timestamp():continue
                fit=match(j["title"],"Entry-level. "+BeautifulSoup(j["description"],"html.parser").get_text(" "),"Remote Indonesia")
                if fit:found.append(fit["category"])
        print("COVERAGE ephemeral country feed",len(seen),len(found),dict(Counter(found)))
    except FetchError as err:
        print("COVERAGE ephemeral country feed",err.state,err.code)
    except Exception:
        print("COVERAGE ephemeral country feed invalid")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--country-check", action="store_true")
    args = parser.parse_args()
    if args.country_check:
        evaluate_country_feed()
    else:
        report(gather([], 0, {}, True))
