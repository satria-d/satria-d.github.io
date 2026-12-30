import json
import unittest
from unittest.mock import patch

from test_pipeline import reply

from radar import jooble
from radar.core import match, merge, now
from sync_jobs import collect_one

ROW = dict(
    company="Example",
    title="Data Analyst",
    snippet="Fresh graduates welcome",
    location="Bandung",
    link="https://id.jooble.org/desc/-246?ckey=test",
    id=-246,
    source="employer.example",
    updated="2025-10-02T13:00:00Z",
)


def batch(*rows):
    return reply(200, json.dumps({"jobs": rows}))


class JoobleQuality(unittest.TestCase):
    def collect(self, response, prior=None):
        with (
            patch("requests.get", return_value=reply()),
            patch("requests.post", return_value=response) as send,
            patch("radar.http_client.time.sleep"),
        ):
            rows, info = collect_one(
                (jooble.NAME, None), [], 0, prior or {}, now(), jooble_key="fixture_key"
            )
        self.assertEqual(send.call_count, info["apiRequests"])
        return rows, info

    def test_partial_missing_employers_and_duplicate_queries(self):
        rows, info = self.collect(batch(ROW, dict(ROW, company=" ")))
        self.assertEqual(
            (info["status"], info["issues"]), ("ok", {"missing_company": 8})
        )
        self.assertEqual(
            (info["checked"], info["matchedRows"], info["repeatedIds"]), (16, 8, 7)
        )
        self.assertEqual((len(rows), info["uniqueJobs"]), (1, 1))
        self.assertEqual(rows[0]["publisher"], ROW["source"])
        self.assertEqual(rows[0]["updatedOn"], "2025-10-02")
        self.assertFalse(rows[0].get("postedAt"))

    def test_empty_results_differ_from_completely_unusable_jobs(self):
        self.assertEqual(self.collect(batch())[1]["status"], "ok")
        for invalid in (
            dict(ROW, company=None),
            dict(ROW, snippet="<br>"),
            dict(ROW, id=246),
        ):
            rows, info = self.collect(batch(invalid))
            self.assertEqual((rows, info["status"]), ([], "parse_error"))

    def test_bad_link_still_reports_partial_failure(self):
        rows, info = self.collect(
            batch(ROW, dict(ROW, link="https://other.example/desc/-246"))
        )
        self.assertEqual((len(rows), info["status"]), (1, "parse_error"))

    def test_away_requires_matching_id_and_no_external_target(self):
        url = "https://id.jooble.org/away/-246"
        for link in (
            url + "?scr=bad.example",
            url + "?cid=x",
            url + "?ckey=a%252F",
            url + "/123",
            url + "#dest",
            url + "?url=https://other.example",
            url + "?next=bad",
            url + "?ckey=%2F%2Fexample",
            url + "?p=1&p=2",
            url.replace(".org", ".org.example"),
            url.replace("https:", "http:"),
            url.replace("id.", "bad@id."),
            url.replace("-246", "%2D246"),
        ):
            with self.assertRaises(jooble.InvalidLink):
                jooble.listing(dict(ROW, link=link))
        for uid in (None, True, 246, "-0246", -246.0):
            with self.assertRaises(jooble.InvalidLink):
                jooble.listing(dict(ROW, link=url, id=uid))
        away = dict(
            ROW,
            link=url + "?ckey=credit+analyst&p=1&pos=2&rgn=-1&cid=10"
            "&jobAge=17&relb=12&brelb=11&scr=0.17&bscr=0.01&aq=-55&elckey=4",
        )
        with patch("requests.get", side_effect=AssertionError):
            item = jooble.listing(away)
        self.assertEqual((item["url"], item["verification"]), (away["link"], "snippet"))
        jobs, info = self.collect(batch(away, ROW))
        self.assertEqual((len(jobs), info["awayRows"], info["invalidRows"]), (1, 8, 0))
        old = merge([], [jooble.listing(ROW)], now())
        self.assertEqual(len(merge(old, jobs, now())), 1)
        protected = [dict(old[0], closed=True)]
        self.assertEqual(merge(protected, jobs, now()), protected)

    def test_diagnostics_are_aggregate_only_and_never_follow_rejected_links(self):
        links = [
            "https://jooble.org/desc/-246",
            "https://id.jooble.org.example/jdp/-246",
            "https://id.jooble.org/redirect?token=private_marker",
            "https://id.jooble.org/unknown",
            "https://[bad",
            "https://id.jooble.org/desc/\n-246",
            "http://id.jooble.org/desc/-246",
            "https://user@id.jooble.org/jdp/-246",
        ]
        rows, info = self.collect(batch(ROW, *(dict(ROW, link=u) for u in links)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            info["linkTypes"],
            {
                "region": 8,
                "external": 8,
                "redirect": 8,
                "path": 8,
                "unsafe": 32,
            },
        )
        self.assertEqual(info["invalidRows"], info["issues"]["link"])
        self.assertEqual(info["invalidRows"], sum(info["linkTypes"].values()))
        self.assertNotRegex(json.dumps(info), r"private_marker|https?://|246")

    def test_tracking_changes_do_not_reopen_closed_or_replace_details(self):
        job = jooble.listing(ROW)
        other = jooble.listing(dict(ROW, link="https://id.jooble.org/jdp/-246?x=2"))
        original = merge([], [job], now())
        self.assertEqual(len(merge(original, [other], now())), 1)
        for protected in (
            dict(job, closed=True),
            dict(job, verification="detail", evidence="Full text"),
        ):
            self.assertEqual(merge([protected], [other], now()), [protected])

    def test_quota_and_partial_rate_limit(self):
        rows, info = self.collect(reply(429, **{"Retry-After": "3600"}))
        self.assertEqual(
            (rows, info["apiRequests"], info["status"]), ([], 1, "rate_limited")
        )
        self.assertGreaterEqual(info["retryAfter"], 3600)
        self.assertEqual(self.collect(reply(503))[1]["apiRequests"], 2)
        with (
            patch("requests.get", return_value=reply()),
            patch("requests.post", side_effect=[batch(ROW), reply(429)]),
            patch("radar.http_client.time.sleep"),
        ):
            rows, info = jooble.search("fixture_key")
        self.assertEqual(
            (len(rows), info["status"], info["apiRequests"]), (1, "rate_limited", 2)
        )

    def test_rotations(self):
        for i in range(4):
            self.assertEqual(len(set(jooble.searches(i))), 8)
            self.assertEqual(
                self.collect(batch(), {"rotation": i})[1]["rotation"], (i + 1) % 4
            )

    def test_student_restrictions_beat_generic_portal_tag(self):
        for text in (
            "Currently enrolled in a bachelor's program",
            "Min University student (6th semester)",
            "Students only",
        ):
            self.assertIsNone(
                match("Data Analyst Intern", "Min Fresh Grad. " + text, "Jakarta")
            )
        self.assertTrue(
            match(
                "Data Analyst Intern",
                "Currently enrolled in university or fresh graduate",
                "Jakarta",
            )
        )
