from datetime import timedelta
from unittest import TestCase
from unittest.mock import Mock, patch

from test_graduate_feeds import hit, response
from test_jooble_quality import ROW

from radar import freehire as f
from radar import jooble
from radar.core import match, merge, now, today
from radar.freshness import needs_review
from radar.http_client import FetchError
from sync_jobs import coverage


class Freshness(TestCase):
    def test_graduate_cap_and_seen_boundary(self):
        text = "Fresh graduates or candidates with a maximum of 2 years of work experience. Bachelor's degree in Actuarial Science. Insurance data analytics."
        self.assertEqual(
            match("Management Trainee", text, "Jakarta")["experienceSignal"], "graduate"
        )
        self.assertIsNone(
            match(
                "Management Trainee",
                text + " Minimum 3 years of experience.",
                "Jakarta",
            )
        )
        last = (today() - timedelta(days=9)).isoformat()
        row = f.listing(
            hit(
                title="Management Trainee",
                description=text,
                posted_at=last,
                last_seen_at=last,
            )
        )
        self.assertTrue(needs_review(row))
        self.assertFalse(row["closed"])

    def test_stale_does_not_close_or_displace_direct(self):
        old = f.listing(hit(reality={"class": "stale", "fake_freshness": False}))
        direct = {
            **old,
            "url": "https://example.org/ok",
            "source": "Company",
            "verification": "verified",
            "staleListing": False,
        }
        for group in ([old, direct], [direct, old]):
            stats = coverage(group, [], [])
            self.assertEqual((stats["pendingReview"], stats["estimatedUnique"]), (0, 1))
        stats = coverage([old], [], [])
        self.assertEqual((stats["pendingReview"], stats["activeUrls"]), (1, 0))
        self.assertFalse(merge([old], [], now())[0]["closed"])

    def test_jooble_date_not_overwritten_by_discovery(self):
        for n, review in ((0, False), (14, False), (15, True), (-1, True)):
            row = jooble.listing(
                dict(ROW, updated=(today() - timedelta(days=n)).isoformat())
            )
            self.assertEqual(needs_review(row), review)
            self.assertFalse(row.get("postedAt"))
        self.assertIsNone(
            jooble.listing(
                dict(ROW, snippet="Fresh graduates welcome. This job has expired.")
            )
        )
        self.assertIsNone(
            jooble.listing(
                dict(ROW, snippet="Fresh graduates welcome. Deadline: 10 January 2020")
            )
        )

    def test_date_windows_and_deadlines(self):
        for age in (30, 31):
            row = {
                "source": "Lokr",
                "verification": "verified",
                "postedAt": (today() - timedelta(days=age)).isoformat(),
            }
            self.assertEqual(needs_review(row), age > 30)
            self.assertFalse(needs_review(dict(row, deadline=today().isoformat())))
        self.assertTrue(needs_review({"source": "YubHub"}))

    def test_missing_index_entry_is_not_a_closure(self):
        row = f.listing(hit())
        client = Mock()
        client.for_feed.side_effect = FetchError("unavailable", 404)
        self.assertEqual(
            f.recheck(client, [row, {**row, "url": f.BASE + "jobs/../bad"}], {}),
            (0, []),
        )
        client.for_feed.assert_called_once_with(
            f.BASE + "api/v1/jobs/pricing-intern-123"
        )
        client.for_feed.side_effect = FetchError("blocked", 403)
        with self.assertRaises(FetchError):
            f.recheck(client, [row], {})
        self.assertFalse(row["closed"])

    def test_explicit_index_withdrawal_keeps_history(self):
        row = {**f.listing(hit()), "firstSeen": "original"}
        client = Mock()
        client.for_feed.return_value.json.return_value = {
            "data": hit(closed_at=today().isoformat())
        }
        checked, updates = f.recheck(client, [row], {})
        self.assertEqual(checked, 1)
        (saved,) = merge([row], updates, now())
        self.assertTrue(needs_review(saved))
        self.assertFalse(saved["closed"])
        self.assertEqual(saved["firstSeen"], "original")
        self.assertEqual(saved["publisherSeen"], row["publisherSeen"])
        client.for_feed.return_value.json.return_value = {
            "data": hit(public_slug="different")
        }
        with self.assertRaises(ValueError):
            f.recheck(client, [row], {})

    def test_publisher_mismatch_is_never_credited(self):
        client = Mock()
        client.for_feed.return_value = response([hit()])
        with patch.object(f, "QUERIES", (("", "jobstreet"),)):
            rows, info = f.search(client)
        self.assertFalse(rows)
        self.assertEqual(info["viaPublisher"]["JobStreet"], 0)
        self.assertEqual(info["status"], "parse_error")
