import json
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from test_pipeline import reply

from radar import alerts, indonesia, jooble
from radar.cards import cards
from radar.collect import feed_job, parse_detail
from radar.core import key, match, now
from radar.http_client import FetchError
from sync_jobs import collect_one, coverage


class Discovery(unittest.TestCase):
    def test_distinct_programmes(self):
        for title in [
            "Global Graduate Programme",
            "Risk Graduate Program",
            "Graduate Trainee Program",
            "Graduate Banking Program",
            "Actuarial Graduate Program",
            "Graduate Analyst",
            "Corporate Graduate Development Program",
            "Management Associate Program",
            "Consulting Graduate Programme",
            "Finance Graduate Program",
            "Insurance Graduate Program",
        ]:
            self.assertEqual(
                match(title, "", "Bandung")["category"], "Graduate Programs", title
            )
        for title in [
            "Officer Development Program",
            "MDP",
            "Management Trainee",
            "Bankers Trainee",
            "ODP",
        ]:
            self.assertEqual(match(title, "", "Bandung")["category"], "MT / ODP", title)
        self.assertEqual(
            match("Junior Consultant", "fresh graduate", "Jakarta")["category"],
            "Consulting & Advisory",
        )
        self.assertEqual(
            match("Finance Analyst", "fresh graduate", "Jakarta")["category"],
            "Perbankan",
        )
        self.assertIsNone(match("Fleet Management Associate", "", "Jakarta"))
        self.assertIsNone(
            match(
                "Business Intelligence Intern",
                "At least undergraduate student on their last semester.",
                "Bandung",
            )
        )
        self.assertIsNone(match("Managerial Trainee", "fresh graduate", "Jakarta"))
        self.assertIsNone(match("Graduate Analyst", "Fellow required", "Jakarta"))
        self.assertGreater(
            match(
                "Credit Analyst",
                "Fresh graduates welcome. Excel and merchant reconciliation",
                "Bandung",
            )["match"],
            match("Credit Analyst", "Fresh graduates welcome", "Surabaya")["match"],
        )

    def test_detail_cap_and_graduate_alternatives(self):
        for evidence in [
            "Final year student (no active classes) or recent graduate",
            "Fresh graduate minimum Bachelor degree. Maximum working experience 2 years",
            "Usia maksimal untuk lulusan baru 23 tahun",
        ]:
            self.assertEqual(
                match("Actuarial Analyst", evidence, "Jakarta")["experienceSignal"],
                "graduate",
            )
        self.assertIsNone(
            match("Graduate Trainee", "Minimum 4 years experience", "Bandung")
        )

    def test_linked_public_card(self):
        def parse(**override):
            row = dict(
                id=12,
                visibility="public",
                companyName="Example",
                company={"code": "example"},
                name="Data Analyst",
                description="<p>Excel</p>",
                isOpenToFreshGrads=True,
                applicationEndDate="2040-01-01T03:00:00+00:00",
            )
            data = json.dumps({"props": {"pageProps": {"jobs": [{**row, **override}]}}})
            page = (
                '<article><h2><a href="/c/example/jobs/12/job">Data Analyst</a></h2><a href="/c/example">Example</a><p>Jakarta, Indonesia</p>View Post</article><script type="application/json" id="__NEXT_DATA__">'
                + data
                + "</script>"
            )
            return list(
                cards(
                    BeautifulSoup(page, "html.parser"),
                    "https://www.kalibrr.id/job-board",
                ).values()
            )

        job = parse()[0]
        self.assertEqual(
            (job["evidence"], job["verification"], job["listingGraduate"]),
            ("Excel", "snippet", True),
        )
        self.assertNotIn("postedAt", job)
        for invalid in (
            {"visibility": "private"},
            {"companyName": "Other"},
            {"applicationEndDate": "2020-01-01T00:00:00Z"},
            {"description": "Requires 4 years experience"},
        ):
            self.assertEqual(parse(**invalid), [{}])

    def test_successfactors_and_greenhouse(self):
        for name in ("EY", "Deloitte", "Zurich"):
            body = '<main><h1>Junior Risk Analyst</h1><a class="apply" href="/apply/14">Apply</a><div itemprop="description">Fresh graduates welcome</div><meta itemprop="streetAddress" content="Jakarta, ID"><div data-careersite-propertyid="date">Dec 15, 2025</div></main>'
            url = "https://example.org/job/Jakarta-Risk/14"
            job = parse_detail(url, body, board=name)
            self.assertEqual(
                (job["company"], job["postedAt"], job["location"]),
                (name, "2025-12-15", "Jakarta, ID"),
            )
            self.assertIsNone(
                parse_detail(url, body.replace("Jakarta, ID", "Singapore"), board=name)
            )
        post = dict(
            title="Banking Operations Intern",
            location={"name": "Jakarta"},
            content="Fresh graduate",
            absolute_url="https://job-boards.eu.greenhouse.io/straitsx/jobs/123",
        )
        self.assertEqual(
            feed_job(post, "straitsx", "StraitsX", True)["category"], "Perbankan"
        )
        with self.assertRaises(ValueError):
            feed_job(post, "other", "Other", True)

    def test_new_groups_and_exclusion(self):
        job = dict(
            company="Bank",
            title="Bankers Trainee",
            source="Employer",
            location="Location: Kota Jakarta Selatan",
            url="https://example.org/1",
        )
        portal = {
            **job,
            "title": "Bankers Trainee (Kota Jakarta Selatan)",
            "location": "Jakarta",
            "url": "https://example.com/abc",
            "source": "Lokr",
        }
        self.assertEqual(key(job), key(portal))
        self.assertEqual(coverage([portal], [], [job])["newGroups"], 0)
        self.assertEqual(coverage([portal, job], [], [])["estimatedUnique"], 1)
        with patch(
            "sync_jobs.collect_remote",
            return_value=(
                [job, dict(portal, company="PT Bank BNP Paribas Indonesia")],
                {"status": "ok"},
            ),
        ):
            rows, info = collect_one(("Lokr", None), [], 0, {}, now())
            self.assertEqual(rows, [job])
        self.assertEqual(info["status"], "ok")

    def test_search_alternates_without_seeding_and_no_alert_redirect(self):
        with patch.object(indonesia, "Published") as api:
            api.return_value.read.return_value = {"lowongan": []}
            rows, info = indonesia.search("Lokr", 2)
            calls = api.return_value.read.call_args_list
            self.assertFalse(rows)
            self.assertEqual(info["completedQueries"], 24)
            self.assertTrue(any(c.kwargs.get("kota") == "Bandung" for c in calls))
            self.assertTrue(all(c.args[0] == "cari_lowongan" for c in calls))
        with patch(
            "requests.get", return_value=reply(302, Location="https://foreign.example")
        ) as send:
            with self.assertRaises(FetchError):
                alerts.request_json(alerts.GMAIL + "messages", token="fixture")
            self.assertFalse(send.call_args.kwargs["allow_redirects"])
        for bad in ("", "scope"):
            with self.assertRaises(FetchError):
                alerts.search(("address", bad))

    def test_jooble_never_promotes_a_publisher_domain_to_a_job_url(self):
        job = jooble.listing(
            dict(
                title="Graduate Analyst",
                company="Example",
                snippet="Fresh graduate",
                location="Bandung",
                link="https://id.jooble.org/desc/-21",
                source="https://other.example/redirect",
            )
        )
        self.assertIsNone(job["publisher"])
        self.assertEqual(job["verification"], "snippet")

    def test_employer_board_filters_and_cross_source_identity(self):
        from radar import talentics

        row = dict(
            title="Officer Development Program",
            location="Indonesia",
            description="Banking programme",
            requirements="Fresh graduates welcome",
            slug="officer-development",
            published=1,
            closed=0,
            is_force_close=0,
            published_at="2025-05-01 12:00:00",
            due_date="2040-01-01 00:00:00",
        )
        data = {
            "data": [
                row,
                {**row, "published": 0},
                {**row, "closed": 1},
                {**row, "is_force_close": 1},
                {**row, "slug": "../other"},
            ]
        }
        html = f'<link rel="canonical" href="{talentics.BOARD}"><script>\n jobs: {json.dumps(data)},\n x: 1</script>'
        with patch("radar.talentics.Client.for_feed", return_value=reply(200, html)):
            rows, status = talentics.search()
        self.assertEqual((len(rows), status["status"]), (1, "parse_error"))
        self.assertEqual(rows[0]["url"], talentics.BOARD + "/officer-development")
        self.assertEqual(rows[0]["deadline"], "2040-01-01")
        portal = dict(
            rows[0],
            company="PT Bank Mandiri (Persero) Tbk",
            location="Indonesia (kota tidak disebut)",
        )
        self.assertEqual(key(portal), key(rows[0]))
        with self.assertRaises(ValueError):
            talentics.public_rows(html.replace(talentics.BOARD, "https://example.com"))
        self.assertIsNone(talentics.vacancy({**row, "due_date": "2025-05-02 00:00:00"}))
