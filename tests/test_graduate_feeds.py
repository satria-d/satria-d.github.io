"""Public employer and career-index contract tests. No live requests or secrets."""

import json
import unittest
from datetime import timedelta
from unittest.mock import Mock, patch

from radar import consulting as c
from radar import freehire as f
from radar.core import key, match, merge, now, today
from radar.feeds import collect_remote
from radar.http_client import Body, FetchError
from sync_jobs import collect_one, coverage


def hit(**kwargs):
    return {
        "source": "linkedin",
        "countries": ["id"],
        "location": "Jakarta",
        "company": "Insurer",
        "title": "Group Pricing Intern",
        "public_slug": "pricing-intern-123",
        "description": "Final-year student or fresh graduate in Mathematics. Work on actuarial pricing and claim trends for insurance products.",
        "posted_at": today().isoformat(),
        "last_seen_at": today().isoformat(),
        "reality": {"class": "fresh", "fake_freshness": False},
        "apply_url": "https://example.invalid/not-used",
        **kwargs,
    }


def response(rows, **meta):
    return Body(
        200, {}, "", json.dumps({"data": rows, "meta": {"total": len(rows), **meta}})
    )


def detail(url, **extras):
    data = {
        "@type": "JobPosting",
        "title": "Insurance Graduate Program",
        "hiringOrganization": {"name": "WTW"},
        "identifier": {"name": "WTW"},
        "description": "Fresh graduates welcome. Insurance analytics.",
        "datePosted": today().isoformat(),
        "jobLocation": [
            {"address": {"addressLocality": "Jakarta", "addressCountry": "ID"}}
        ],
        **extras,
    }
    return (
        '<link rel="canonical" href="'
        + url
        + '"><script type="application/ld+json">'
        + json.dumps(data)
        + "</script>"
    )


class Index(unittest.TestCase):
    def test_publisher_and_minimization(self):
        client = Mock()
        client.for_feed.side_effect = [response([hit(), hit()])] + [response([])] * (
            len(f.QUERIES) - 1
        )
        rows, info = collect_remote(f.NAME, [], client=client)
        self.assertEqual(info["viaPublisher"]["LinkedIn"], 1)
        self.assertEqual((info["indexGraduate"], info["indexRecentDegree"]), (1, 1))
        self.assertEqual(info["viaPublisher"]["JobStreet"], 0)
        self.assertEqual(client.for_feed.call_count, len(f.QUERIES))
        (row,) = rows
        self.assertEqual(row["url"], f.BASE + "jobs/pricing-intern-123")
        self.assertEqual(row["category"], "Aktuaria")
        self.assertTrue(row["degreeSignal"])
        self.assertEqual(row["verification"], "snippet")
        self.assertEqual(row["experienceSignal"], "graduate")
        self.assertNotIn("claim trends", json.dumps(rows))
        self.assertNotIn("example.invalid", json.dumps(rows))
        self.assertEqual(coverage(rows, [], [])["uniqueExperience"], {"snippet": 1})

    def test_ineligible_and_old(self):
        for values in [
            {"countries": ["id", "us"]},
            {"closed_at": "2025-02-01"},
            {
                "last_seen_at": (today() - timedelta(days=8)).isoformat(),
                "posted_at": (today() - timedelta(days=10)).isoformat(),
            },
            {"posted_at": (today() - timedelta(days=61)).isoformat()},
            {"posted_at": "2026-02-31"},
            {"title": "Senior Actuarial Analyst"},
            {"reality": {"class": "fresh", "fake_freshness": True}},
            {"description": hit()["description"] + " Must be a Fellow."},
            {"description": hit()["description"] + " At least 3 years of experience."},
            {"source": "adzuna"},
        ]:
            with self.subTest(values=values):
                self.assertIsNone(f.listing(hit(**values)))

    def test_abort_ignored_filters_or_false_empty(self):
        for meta in [{"ignored_params": ["countries"]}, {"total": 5}]:
            client = Mock()
            client.for_feed.return_value = response([], **meta)
            self.assertEqual(f.search(client)[1]["status"], "parse_error")
            client.for_feed.assert_called_once()
        client.for_feed.return_value = response([])
        self.assertEqual(f.search(client)[1]["status"], "ok")

    def test_malformed_partial_and_retry(self):
        client = Mock()
        client.for_feed.side_effect = [
            response([hit(public_slug="../redirect"), hit(source="jobstreet")]),
            FetchError("rate_limited", 429, 123),
        ]
        with patch.object(f, "Client", return_value=client):
            rows, info = collect_one((f.NAME, None), [], 0, {}, now())
            self.assertEqual(info["retryAfter"], 124)
            self.assertEqual(info["viaPublisher"]["JobStreet"], 1)
            self.assertEqual(info["invalidRows"], 1)
            self.assertTrue(
                collect_one((f.NAME, None), [], 0, info, now())[1]["cooldown"]
            )
            self.assertEqual(client.for_feed.call_count, 2)
        old = {**rows[0], "closed": True, "firstSeen": "original"}
        saved = merge([old], rows, now())
        self.assertTrue(saved[0]["closed"])
        self.assertEqual(saved[0]["firstSeen"], "original")

    def test_cross_post_location_and_titles(self):
        a = f.listing(
            hit(
                company="prudential",
                location="Jakarta (Prudential Syariah)",
                source="workday",
                title="Actuarial Modelling Intern",
            )
        )
        b = f.listing(
            hit(company="Prudential Syariah", title="Actuary Modelling Intern")
        )
        self.assertEqual(key(a), key(b))
        self.assertNotEqual(key(a), key({**b, "location": "Bandung"}))


class Employers(unittest.TestCase):
    def test_sitemap_and_domestic_identity(self):
        url = "https://careers.wtwco.com/jobs/insurance-graduate-program-indonesia"
        client = Mock()
        client.for_feed.return_value.text = (
            '<urlset xmlns="urn:example">'
            + "".join(
                "<url><loc>" + u + "</loc></url>"
                for u in [url, url, url.replace("wtwco", "other"), url + "-senior"]
            )
            + "</urlset>"
        )
        client.get.return_value.text = detail(url)
        rows, info = c.search(c.WTW, client)
        self.assertEqual(info["status"], "ok")
        client.get.assert_called_once_with(url)
        self.assertEqual(rows[0]["category"], "Graduate Programs")
        client.get.return_value.text = detail(url, validThrough="2020-01-01")
        self.assertEqual(c.search(c.WTW, client)[0], [])
        client.get.return_value.text = detail(url + "/other")
        self.assertEqual(c.search(c.WTW, client)[1]["status"], "parse_error")

    def test_sitemap_rejects_declarations(self):
        client = Mock()
        client.for_feed.return_value.text = "<!DOCTYPE urlset><urlset/>"
        self.assertEqual(c.search(c.WTW, client)[1]["status"], "parse_error")
        client.get.assert_not_called()

    def test_marsh_identifier_eligibility_and_dates(self):
        item = {
            "title": "Project Analyst",
            "jobId": "R_12345",
            "jobSeqNo": "MAMCGLOBALR12345",
            "country": "Indonesia",
            "city": "Jakarta",
            "visibilityType": "External",
            "jobVisibility": ["external"],
        }
        client = Mock()
        client.for_feed.return_value.text = json.dumps(
            {
                "eagerLoadRefineSearch": {
                    "status": 200,
                    "hits": 1,
                    "data": {"jobs": [item]},
                }
            }
        )
        desc = "Our consultants work on strategy. Open to applicants graduating from universities as well as those with up to 4 years of work experience."
        url = c.ROOT + "job/MAMCGLOBALR12345/Project-Analyst"
        client.get.return_value.text = detail(
            url,
            identifier={"name": "Marsh McLennan", "value": item["jobId"]},
            title=item["title"],
            description=desc,
        )
        rows, info = c.search(c.MARSH, client)
        self.assertEqual(info["status"], "ok")
        self.assertEqual(rows[0]["experienceSignal"], "graduate")
        self.assertEqual(rows[0]["category"], "Consulting & Advisory")
        self.assertIsNone(rows[0]["postedAt"])
        client.get.return_value.text = detail(url)
        self.assertEqual(c.search(c.MARSH, client)[1]["status"], "parse_error")
        self.assertIsNone(match("Project Analyst", "Fresh graduate welcome", "Jakarta"))
