"""Offline policy, isolation, feed contract and coverage tests."""

import json
import unittest
from unittest.mock import Mock, patch

from test_pipeline import reply

from radar.collect import BOARDS, collect_source, feed_job
from radar.core import deduplicate, match, merge, now
from radar.feeds import LEVER, collect_remote, jobicy_row, status_updates
from radar.http_client import Client, FetchError
from sync_jobs import collect_one, coverage, gather


def sample(**overrides):
    return dict(
        {
            "id": 42,
            "url": "https://jobicy.com/jobs/42",
            "companyName": "Example",
            "jobTitle": "Data Analyst",
            "jobGeo": "Anywhere",
            "jobLevelSlugs": ["junior"],
            "jobDescription": "<b>Business intelligence</b>",
            "pubDate": "2026-01-01T22:30:00Z",
        },
        **overrides,
    )


class Feeds(unittest.TestCase):
    def test_only_authorized(self):
        with patch("requests.get") as get, patch("radar.collect.MANUAL", set(BOARDS)):
            for name in BOARDS:
                jobs, status = collect_source(name, [], 0)
                self.assertEqual(jobs, [])
                self.assertTrue(status["manualUrls"])
            get.assert_not_called()

    def test_robots_wildcard_and_unavailable(self):
        for resp in (
            reply(200, "User-agent: *\nDisallow: /api/*"),
            reply(403),
            reply(200, "<html>denied"),
        ):
            with patch("requests.get", return_value=resp) as get:
                with self.assertRaises(FetchError):
                    Client().for_feed("https://example.org/api/feed")
                self.assertEqual(get.call_count, 1)

    @patch("radar.http_client.time.sleep")
    def test_shared_rules_throttle(self, sleep):
        with patch(
            "requests.get",
            side_effect=[reply(200, "User-agent: *\nCrawl-delay: 2"), reply(), reply()],
        ) as get:
            client = Client()
            client.for_feed("https://example.org/feed1")
            client.for_feed("https://example.org/feed2")
            self.assertEqual(get.call_count, 3)
            self.assertGreaterEqual(sleep.call_args.args[0], 1.5)

    def test_explicit_and_inferred(self):
        for title, desc in [
            ("Data Analyst", "1 year of work experience"),
            ("Actuarial analyst", "Pengalaman minimal 1 tahun"),
            ("Credit Analyst", "2 years of experience"),
            ("Teller", "fresh graduate"),
        ]:
            self.assertEqual(
                match(title, desc, "Bandung")["experienceEvidence"], "explicit"
            )
        self.assertEqual(
            match("ODP", "training", "Jakarta")["experienceEvidence"], "title"
        )
        for bad in ("Remote", "Remote, US", "UK only", "Australia", "APAC"):
            self.assertIsNone(match("Data Analyst", "Entry-level", bad))
        self.assertIsNone(
            match("Risk Analyst", "entry-level, 3+ years of experience", "Jakarta")
        )
        self.assertIsNone(match("Senior Actuary", "fresh graduates", "Jakarta"))
        self.assertIsNone(match("Junior Data Analyst", "US only", "Worldwide"))

    def test_lever(self):
        raw = {
            "text": "Junior Risk Analyst",
            "categories": {"location": "Jakarta"},
            "hostedUrl": "https://jobs.lever.co/tenant/123",
            "createdAt": 1749012345000,
        }
        job = feed_job(raw, "tenant", "Example", False)
        self.assertEqual(job["category"], "Risk & Kredit")
        self.assertNotIn("postedAt", job)
        with self.assertRaises(ValueError):
            feed_job(raw, "other", "Example", False)

    def test_rss_contract(self):
        feed = "<rss><channel><item><title>Example: Junior Data Analyst</title><region>Anywhere in the World</region><link>https://weworkremotely.com/jobs/123</link><description>Analytics</description><pubDate>Thu, 01 Jan 2026 22:30:00 GMT</pubDate></item></channel></rss>"
        with patch.object(Client, "for_feed", return_value=reply(200, feed)):
            jobs, info = collect_remote("We Work Remotely", [])
            self.assertEqual((info["status"], len(jobs)), ("ok", 1))
            self.assertEqual(jobs[0]["postedAt"], "2026-01-02")
        with patch.object(Client, "for_feed", return_value=reply(200, "<html/>")):
            self.assertEqual(collect_remote("Remotive", [])[1]["status"], "parse_error")

    def test_jobicy_contract(self):
        job = jobicy_row(sample())
        self.assertEqual(job["postedAt"], "2026-01-02")
        self.assertIsNone(jobicy_row(sample(jobGeo="Germany")))
        self.assertIsNone(jobicy_row(sample(expiryDate="2001-01-01T00:00:00Z")))
        with self.assertRaises(ValueError):
            jobicy_row(sample(url="https://jobicy.com.other.test/job"))
        client = Mock()
        client.for_feed.return_value.json.return_value = {
            "success": True,
            "jobs": [{"id": 42, "status": "unknown"}, {"id": 23, "status": "closed"}],
        }
        self.assertFalse(status_updates(client, [job], set()))
        client.for_feed.return_value.json.return_value = {
            "success": True,
            "jobs": [{"id": 42, "status": "closed"}],
        }
        self.assertTrue(status_updates(client, [job], set())[0]["closed"])

    def test_pagination_partial(self):
        page = json.dumps({"jobs": [sample(), sample(), None], "nextCursor": "second"})
        with patch.object(
            Client,
            "for_feed",
            side_effect=[reply(200, page), FetchError("rate_limited", 429, 60)],
        ) as get:
            jobs, s = collect_remote("Jobicy", [])
            self.assertEqual((len(jobs), s["http"], s["wait"]), (1, 429, 60))
            self.assertIn("cursor=second", get.call_args.args[0])

    def test_host_cooldown_and_recovery(self):
        with (
            patch(
                "sync_jobs.collect_feed", side_effect=FetchError("blocked", 403)
            ) as lever,
            patch(
                "sync_jobs.collect_remote",
                return_value=([], {"status": "ok", "checked": 0}),
            ),
        ):
            results = gather([], 0, {}, True)
            self.assertEqual(lever.call_count, 1)
            prior = {s["source"]: s for _, s in results}
            self.assertEqual(prior["Jobicy"]["status"], "ok")
            self.assertTrue(prior[LEVER[-1][1] + " · Karier"]["cooldown"])
            gather([], 1, prior, True)
            self.assertEqual(lever.call_count, 1)
            lever.side_effect = None
            lever.return_value = ([], {"status": "ok", "checked": 0})
            for s in prior.values():
                s["retryAt"] = "2020-01-01T00:00:00Z"
            self.assertTrue(
                all(
                    s["status"] == "ok" and s["failures"] == 0
                    for _, s in gather([], 2, prior, True)
                )
            )

    def test_isolated_404(self):
        with (
            patch(
                "sync_jobs.collect_feed",
                side_effect=[FetchError("unavailable", 404)]
                + [([], {"status": "ok"}) for _ in LEVER[1:]],
            ),
            patch("sync_jobs.collect_remote", return_value=([], {"status": "ok"})),
        ):
            results = gather([], 0, {}, True)
            self.assertEqual(sum(s["status"] != "ok" for _, s in results), 1)

    def test_independent_recovery(self):
        prior = {"retryAt": "2019-01-01T00:00:00Z", "failures": 4}
        with patch("sync_jobs.collect_remote", return_value=([], {"status": "ok"})):
            _, s = collect_one(("Jobicy", None), [], 0, prior, now())
        self.assertEqual(s["failures"], 0)
        self.assertNotIn("retryAt", s)

    def test_preserve_identity_and_reused_links(self):
        job = jobicy_row(sample())
        history = [
            {**job, "url": job["url"] + "?utm_source=abc", "firstSeen": "2001-01-01"}
        ]
        updated = merge(history, [job, {**job, "title": "Actuarial Analyst"}], now())
        self.assertEqual(len(updated), 2)
        self.assertEqual(updated[0]["firstSeen"], history[0]["firstSeen"])
        self.assertEqual(updated[0]["url"], history[0]["url"])
        self.assertFalse(
            deduplicate([job, {**job, "closed": True, "deadline": "2001-01-01"}])[
                0
            ].get("deadline")
        )

    def test_coverage_excludes_cooldown_manual_closures(self):
        job = jobicy_row(sample())
        status = [
            {"status": "ok"},
            {"status": "manual"},
            {"status": "blocked", "cooldown": True},
        ]
        c = coverage(
            [job, job, {**job, "closed": True, "url": "https://example.org/4"}],
            status,
            [],
        )
        self.assertEqual(
            [
                c[k]
                for k in (
                    "attempted",
                    "configured",
                    "successful",
                    "activeUrls",
                    "newUrls",
                    "explicit",
                )
            ],
            [1, 2, 1, 1, 1, 1],
        )

    def test_signals_only(self):
        row = dict(
            guid="private-marker",
            title="Data Analyst",
            description="private-marker",
            expiryDate=4102444800,
        )
        page = reply(
            200,
            json.dumps({"jobs": [row, {**row, "guid": "expired", "expiryDate": 1}]}),
        )
        with patch.object(Client, "for_feed", return_value=page) as get:
            jobs, status = collect_remote("Himalayas", [])
            self.assertEqual(get.call_count, 3)
            self.assertEqual(jobs, [])
            self.assertEqual(status["signals"], {"Data & BI": 1})
            self.assertNotIn("private-marker", json.dumps(status))
            self.assertEqual(
                coverage([], [dict(status, source="Himalayas")], [])["configured"], 0
            )
        with patch.object(
            Client, "for_feed", side_effect=FetchError("blocked", 403)
        ) as get:
            self.assertEqual(collect_remote("Himalayas", [])[1]["status"], "blocked")
            self.assertEqual(get.call_count, 1)

    @patch("radar.http_client.time.sleep")
    def test_robots_outage_shared(self, sleep):
        with (
            patch("requests.get", return_value=reply(503)) as get,
            patch("sync_jobs.collect_remote", return_value=([], {"status": "ok"})),
        ):
            results = gather([], 0, {}, True)
            self.assertEqual(get.call_count, 3)
            self.assertTrue(results[1][1]["cooldown"])
            self.assertEqual(results[-1][1]["status"], "ok")

    def test_per_source_yield(self):
        job = jobicy_row(sample())
        old = [{**job, "url": job["url"] + "?utm_campaign=test"}]
        status = [
            {"source": "Jobicy", "status": "ok"},
            {"source": "GoTo Group · Karier", "status": "ok"},
        ]
        counts = coverage(
            [job, job, jobicy_row(sample(id=23, url="https://jobicy.com/jobs/23"))],
            status,
            old,
        )
        self.assertEqual(
            [
                counts["newUrls"],
                status[0]["activeUrls"],
                status[0]["newUrls"],
                status[1]["newUrls"],
            ],
            [1, 2, 1, 0],
        )

    def test_rss_missing_location_is_not_empty_success(self):
        with patch.object(
            Client,
            "for_feed",
            return_value=reply(
                200, "<rss><channel><item><title>Example</title></item></channel></rss>"
            ),
        ):
            self.assertEqual(collect_remote("Remotive", [])[1]["status"], "parse_error")

    def test_alert_only_success_preserves_last_sync(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from sync_jobs import run

        before = {
            "jobs": [{**jobicy_row(sample()), "deadline": "2020-01-01"}],
            "lastSync": "2019-01-01",
        }

        def remote(name, old, **kwargs):
            return [], {"status": "ok" if name == "Himalayas" else "unavailable"}

        with (
            TemporaryDirectory() as directory,
            patch("sync_jobs.collect_remote", side_effect=remote),
            patch("sync_jobs.collect_feed", side_effect=FetchError("blocked", 403)),
        ):
            path = Path(directory) / "fixture.json"
            path.write_text(json.dumps(before))
            after = run(path, feeds_only=True)
            self.assertEqual(before["jobs"], after["jobs"])
            self.assertEqual(before["lastSync"], after["lastSync"])
            self.assertEqual(after["coverage"]["successful"], 0)
