import json
import tempfile
import unittest
from email.utils import formatdate
from pathlib import Path
from unittest.mock import patch

import requests

from radar.collect import collect_feed, collect_source, parse_detail
from radar.core import match, merge, now
from radar.http_client import Client, FetchError, retry_after
from sync_jobs import collect_one, run

URL = "https://id.jobstreet.com/job/123"
JOB = {
    "url": URL,
    "company": "Example",
    "title": "Analyst",
    "closed": False,
    "firstSeen": "2020-01-01",
}


def reply(code=200, body="", **headers):
    r = requests.Response()
    r.status_code = code
    r.headers.update(headers)
    r._content = body.encode()
    r._content_consumed = True
    return r


class HTTP(unittest.TestCase):
    def test_manual_and_jobstreet_403(self):
        with patch("requests.get", return_value=reply(403)) as get:
            with patch("radar.collect.MANUAL", {"JobStreet", "LinkedIn", "Glints"}):
                for name in ("JobStreet", "LinkedIn", "Glints"):
                    self.assertEqual(
                        collect_source(name, [JOB], 0)[1]["status"], "manual"
                    )
            get.assert_not_called()
            # Simulate a permitted adapter encountering 403. No real traffic.
            with (
                patch("radar.collect.MANUAL", set()),
                patch("radar.collect.Client.check_policy"),
            ):
                jobs, status = collect_one(("JobStreet", None), [JOB], 0, {}, now())
            self.assertEqual(
                (jobs, status["status"], status["http"]), ([], "blocked", 403)
            )
            get.assert_called_once()

    @patch("radar.http_client.time.sleep")
    def test_transient_and_jitter(self, sleep):
        with patch(
            "requests.get", side_effect=[requests.Timeout(), reply(503), reply()]
        ) as get:
            self.assertEqual(Client().get(URL).status_code, 200)
            self.assertEqual(get.call_count, 3)
            for call, base in zip(sleep.call_args_list, (1, 2), strict=True):
                self.assertTrue(base <= call.args[0] <= base + 0.5)

    @patch("radar.http_client.time.sleep")
    def test_retry_after(self, sleep):
        with patch(
            "requests.get", side_effect=[reply(429, **{"Retry-After": "4"}), reply()]
        ):
            Client().get(URL)
            sleep.assert_called_once_with(4)
        with patch(
            "requests.get", return_value=reply(429, **{"Retry-After": "96000"})
        ) as get:
            _, status = collect_one(("test", ("test", "test")), [], 0, {}, now())
            self.assertEqual(status["status"], "rate_limited")
            self.assertTrue(
                collect_one(("test", ("test", "test")), [], 0, status, now())[1][
                    "cooldown"
                ]
            )
            get.assert_called_once()
        with patch("time.time", return_value=0):
            self.assertEqual(retry_after(formatdate(80, usegmt=True)), 80)
            self.assertEqual(retry_after("broken"), 0)

    @patch("radar.http_client.time.sleep")
    def test_unavailable(self, sleep):
        with patch("requests.get", return_value=reply(500)) as get:
            with self.assertRaisesRegex(FetchError, "unavailable"):
                Client().get(URL)
            self.assertEqual(get.call_count, 3)
        with patch("requests.get", return_value=reply(404)) as get:
            with self.assertRaises(FetchError):
                Client().get(URL)
            get.assert_called_once()

    def test_redirects(self):
        for dest in (
            "http://id.jobstreet.com/",
            "https://other.test/",
            "https://id.jobstreet.com:445/",
            "https://u@id.jobstreet.com/",
        ):
            with patch("requests.get", return_value=reply(302, Location=dest)) as get:
                with self.assertRaises(FetchError):
                    Client().get(URL)
                get.assert_called_once()
        with patch(
            "requests.get", side_effect=[reply(302, Location="/moved"), reply()]
        ):
            self.assertEqual(Client().get(URL).status_code, 200)

    @patch("sync_jobs.MANUAL", set())
    @patch("radar.collect.MANUAL", set())
    def test_robots(self):
        with patch(
            "requests.get", return_value=reply(200, "User-agent: *\nDisallow: /")
        ) as get:
            with self.assertRaisesRegex(FetchError, "policy"):
                collect_source("BCA", [], 0)
            get.assert_called_once()

    @patch("sync_jobs.MANUAL", set())
    @patch("radar.collect.MANUAL", set())
    def test_parse_or_empty(self):
        for body, status in [("no jobs found", "ok"), ("<div></div>", "parse_error")]:
            with patch.object(Client, "get", side_effect=[reply(), reply(200, body)]):
                self.assertEqual(collect_source("BCA", [], 0)[1]["status"], status)

    def test_greenhouse_and_partial_feed(self):
        item = {
            "absolute_url": "https://job-boards.greenhouse.io/xendit/jobs/42",
            "title": "Data Analyst",
            "location": {"name": "Jakarta"},
            "content": "&lt;p&gt;Fresh graduate&lt;/p&gt;",
        }
        with patch.object(
            Client, "get", return_value=reply(200, json.dumps({"jobs": [None, item]}))
        ):
            jobs, status = collect_feed("xendit", "Xendit", True)
            self.assertEqual((len(jobs), status["status"]), (1, "parse_error"))
        with patch.object(Client, "get", return_value=reply(200, "[]")):
            self.assertEqual(
                collect_feed("test", "Test"), ([], {"status": "ok", "checked": 0})
            )


@patch(
    "sync_jobs.collect_remote",
    new=lambda *args, **kwargs: ([], {"status": "unavailable", "checked": 0}),
)
class History(unittest.TestCase):
    def test_expiry_and_ambiguous_page(self):
        for html in (
            "Other job has expired",
            '<h1>Analyst</h1><aside role="alert">Job has expired</aside>',
            '<h1>Other</h1><div role="alert">Job has expired</div>',
            "<h1>Analyst</h1>Job has expired",
        ):
            self.assertIsNone(parse_detail(URL, html, JOB))
        self.assertTrue(
            parse_detail(
                URL, '<h1>Analyst</h1><div role="alert">Job has expired</div>', JOB
            )["closed"]
        )
        self.assertTrue(
            merge([{**JOB, "deadline": "2001-01-01"}], [], now())[0]["closed"]
        )

    def test_merge(self):
        incoming = {
            **JOB,
            "url": URL + "?utm_medium=x",
            "postedAt": "2020-01-02",
            "postedApprox": True,
        }
        unchanged = {**JOB, "postedAt": "2020-01-01"}
        rows = merge(
            [None, unchanged],
            [None, {}, incoming, incoming, {**JOB, "url": "http://x"}],
            now(),
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["firstSeen"], JOB["firstSeen"])
        self.assertEqual(rows[1]["postedAt"], "2020-01-01")
        self.assertEqual(merge([JOB, JOB], [], now()), [JOB, JOB])

    def test_experience(self):
        self.assertTrue(match("Data analyst", "1–3 years of experience", "Bandung"))
        self.assertFalse(
            match("Data analyst", "Fresh graduate, minimum 3 years", "Jakarta")
        )

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "jobs.json"
        self.history = {
            "jobs": [JOB, None, {"url": "invalid"}],
            "lastSync": "2020-01-02",
        }
        self.path.write_text(json.dumps(self.history))

    @patch("sync_jobs.collect_source", side_effect=RuntimeError("do not log"))
    @patch("sync_jobs.collect_feed", side_effect=FetchError("unavailable"))
    def test_total_outage(self, feed, web):
        result = run(self.path)
        for key, value in self.history.items():
            self.assertEqual(result[key], value)
        self.assertNotIn("do not log", self.path.read_text())
        self.assertTrue(all(s["status"] != "ok" for s in result["sources"]))
        run(self.path)
        from radar.feeds import LEVER

        self.assertEqual(feed.call_count, len(LEVER))

    @patch("sync_jobs.collect_source", side_effect=FetchError("blocked", 403))
    @patch("sync_jobs.collect_feed")
    def test_isolation(self, feed, web):
        feed.return_value = (
            [None, {**JOB, "url": "https://example.org/1"}],
            {"status": "ok"},
        )
        result = run(self.path)
        self.assertEqual(len(result["jobs"]), 4)
        self.assertEqual(result["jobs"][0], JOB)
        self.assertNotEqual(result["lastSync"], self.history["lastSync"])
        self.assertTrue(
            any(
                s["source"] == "JobStreet" and s["http"] == 403
                for s in result["sources"]
            )
        )

    @patch("sync_jobs.collect_feed", return_value=([], {"status": "ok"}))
    def test_interrupted_write(self, feed):
        with (
            patch("sync_jobs.os.replace", side_effect=OSError()),
            self.assertRaises(OSError),
        ):
            run(self.path, True)
        self.assertEqual(json.loads(self.path.read_text()), self.history)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


class SourceRegression(unittest.TestCase):
    def test_valid_dates_in_wib(self):
        from radar.core import sourced_date

        self.assertEqual(sourced_date("2026-11-30T22:00:00Z"), "2026-12-01")
        self.assertIsNone(sourced_date("2020-01-01invalid"))
        self.assertIsNone(sourced_date("2026-02-29"))

    @patch("sync_jobs.MANUAL", set())
    @patch("radar.collect.MANUAL", set())
    def test_verified_detail_and_blocked_next(self):
        board = '<main><a href="/candidate/id/career/1">1</a><a href="/candidate/id/career/2">2</a><a href="/candidate/id/career/3">3</a></main>'
        detail = (
            '<script type="application/ld+json">'
            + json.dumps(
                {
                    "@type": "JobPosting",
                    "title": "Data analyst",
                    "hiringOrganization": {"name": "Example"},
                    "description": "Fresh graduate",
                    "jobLocation": "Bandung",
                }
            )
            + "</script>"
        )
        with patch.object(
            Client,
            "get",
            side_effect=[
                reply(),
                reply(200, board),
                reply(200, detail),
                FetchError("blocked", 403),
            ],
        ) as get:
            jobs, status = collect_one(("BCA", None), [], 0, {}, now())
            self.assertEqual(
                (len(jobs), status["found"], status["status"]), (1, 1, "blocked")
            )
            self.assertEqual(get.call_count, 4)
            self.assertTrue(
                collect_one(("BCA", None), [], 0, status, now())[1]["cooldown"]
            )
            self.assertEqual(get.call_count, 4)

    @patch(
        "sync_jobs.collect_remote",
        new=lambda *args, **kwargs: ([], {"status": "ok", "checked": 0}),
    )
    def test_single_failed_source_with_healthy_feed(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "jobs.json"
            path.write_text(json.dumps({"jobs": [JOB]}))

            def collect(name, *args):
                if name == "JobStreet":
                    raise FetchError("blocked", 403)
                return [], {"status": "ok"}

            with (
                patch("sync_jobs.collect_source", side_effect=collect),
                patch(
                    "sync_jobs.collect_feed",
                    return_value=(
                        [{**JOB, "url": "https://example.org/2"}],
                        {"status": "ok"},
                    ),
                ),
            ):
                snapshot = run(path)
            self.assertEqual(
                [r["source"] for r in snapshot["sources"] if r["status"] != "ok"],
                ["JobStreet"],
            )
            self.assertEqual(len(snapshot["jobs"]), 2)
            self.assertEqual(snapshot["jobs"][0], JOB)
