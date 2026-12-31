"""Conservative discovery counts. Uncertainty is not a closure signal."""

from datetime import timedelta

from radar.core import sourced_date, today

INDEXES = frozenset(
    {
        "Info Loker Banten",
        "Lamar Langsung",
        "Jooble Indonesia",
        "Freehire",
        "YubHub",
        "Lokr",
        "Fungsi.id",
        "Jobs Every Hour",
    }
)


def needs_review(job):
    if (
        job.get("requirementsUnconfirmed")
        or job.get("applicationUnconfirmed")
        or job.get("staleListing")
        or job.get("talentPool")
        or job.get("publisherClosed")
    ):
        return True
    source = job.get("source")
    if source not in INDEXES:
        return False
    day = today()

    def recent(raw, limit):
        parsed = sourced_date(raw)
        return bool(
            parsed
            and (day - timedelta(days=limit)).isoformat() <= parsed <= day.isoformat()
        )

    if (
        source == "Lokr"
        and job.get("verification") == "verified"
        and recent(job.get("employerCheckedOn"), 7)
    ):
        return False
    if source in {"Info Loker Banten", "Lamar Langsung"}:
        return not recent(job.get("postedAt"), 14)
    if source == "Jooble Indonesia":
        return not recent(job.get("updatedOn"), 14)
    if source == "Freehire" and not recent(job.get("publisherSeen"), 7):
        return True
    if source == "YubHub":
        return True
    return not recent(job.get("postedAt"), 30) and not (
        job.get("verification") == "verified"
        and (sourced_date(job.get("deadline")) or "") >= day.isoformat()
    )
