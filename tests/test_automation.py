"""All connectors run on local fixtures only, with no credentials or network."""

import json
import unittest
from unittest.mock import patch
from urllib.parse import urljoin

import requests
from test_pipeline import reply

from radar import jooble
from radar.boards import LIMITS, detail_url, priority
from radar.collect import BOARDS, MANUAL, collect_feed, collect_source, parse_detail
from radar.core import match, merge, now, valid_job
from radar.feeds import LEVER, collect_remote
from radar.http_client import Client, FetchError
from sync_jobs import collect_one, coverage

PATHS = {
    "KPMG": "/job/Jakarta-Business-Transformation-Intern/123",
    "EY": "/ey/job/Jakarta-Risk-Analyst/100",
    "Deloitte": "/job/Jakarta-Risk-Analyst/101",
    "Zurich": "/job/Jakarta-Risk-Analyst/102",
    "JobStreet": "/job/12",
    "LinkedIn": "/jobs/view/data-analyst-123",
    "Glints": "/id/opportunities/jobs/data-analyst/abc",
    "Dealls": "/loker/data-analyst~perusahaan",
    "Kalibrr": "/c/test/jobs/123/data-analyst",
    "Danamon": "/job/Jakarta-Danamon-Bankers-Trainee/123/",
    "BCA": "/candidate/id/career/credit-analyst-program",
    "Xendit · Karier": "/xendit/jobs/123",
}


def ld(**values):
    base = {
        "@type": "JobPosting",
        "title": "Data Analyst",
        "hiringOrganization": {"name": "Contoh"},
        "description": "<p>Fresh graduate</p>",
        "jobLocation": {"address": {"addressLocality": "Bandung"}},
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps({"@graph": [{**base, **values}]})
        + "</script>"
    )


BCA = """<h1>Credit Analyst Program</h1> Fresh Graduate 1 Mei 2021 - 31 Desember 2040
<h2>Tentang Pekerjaan</h2>Analisis pinjaman<h2>Persyaratan</h2>S1
<h2>Lokasi Tes</h2>Bogor<h2>Lokasi Penempatan</h2>Bandung Jakarta<h2>Informasi Tambahan</h2>
Karir Lainnya Uups, maaf job saat ini tidak tersedia"""
XENDIT = '<h1>Junior Data Operations</h1><div class="job__location">Jakarta</div><div class="job__description">Junior</div>'
DANAMON = '<h1>Danamon Bankers Trainee</h1><span class="jobGeoLocation">Jakarta Selatan</span><div itemprop="description">Lulusan baru</div>'


class Boards(unittest.TestCase):
    def test_every_public_board(self):
        self.assertEqual(set(PATHS), set(BOARDS))
        self.assertEqual(set(LIMITS), set(BOARDS))
        self.assertFalse(MANUAL)
        for name, path in PATHS.items():
            with self.subTest(name=name):
                html = {"BCA": BCA, "Danamon": DANAMON, "Xendit · Karier": XENDIT}.get(
                    name, ld()
                )
                if name == "KPMG":
                    html = (
                        f'<link rel="canonical" href="{urljoin(BOARDS[name][0], path)}/">'
                        '<h1>Business Transformation - Intern</h1>'
                        '<span class="jobLocation">Jakarta, ID</span>'
                        '<div class="jobdescription">Fresh graduates are welcome to apply</div>'
                        '<a href="/talentcommunity/apply/123/">Apply now</a>'
                    )
                page = f'<a href="{path}">Analyst</a><a href="https://other.example{path}">foreign</a>'
                if name in {"EY", "Deloitte", "Zurich"}:
                    page += "".join(f'<a href="{u}">More</a>' for u in BOARDS[name][1:])
                if name == "Kalibrr":
                    page = f'<article><h2><a href="{path}">Data Analyst</a></h2><a href="/c/test/jobs">Contoh</a><p>Bandung, Indonesia</p>Open to fresh grads</article>'
                with patch.object(
                    Client,
                    "get",
                    side_effect=[reply()]
                    + [reply(200, page) for _ in BOARDS[name]]
                    + [reply(200, html)],
                ) as get:
                    jobs, status = collect_source(name, [], 0)
                self.assertEqual(
                    (len(jobs), status["status"], status["discovered"]), (1, "ok", 1)
                )
                self.assertEqual(
                    get.call_count, (1 if name == "Kalibrr" else 2) + len(BOARDS[name])
                )
                self.assertEqual(jobs[0]["source"], name)
                self.assertTrue(valid_job(jobs[0]))
                self.assertTrue(detail_url(name, jobs[0]["url"]))
                if name == "BCA":
                    self.assertEqual(jobs[0]["deadline"], "2040-12-31")
                    self.assertNotIn("Bogor", jobs[0]["location"])
                    self.assertNotIn("postedAt", jobs[0])

    def test_partial_after_unrecognized_listing(self):
        board = '<a href="/loker/data-analyst~contoh">Data Analyst</a>'
        pages = [
            reply(),
            reply(200, board),
            reply(200, "<div>unknown</div>"),
            *[reply(200, board) for _ in BOARDS["Dealls"][2:]],
            reply(200, ld()),
        ]
        with patch.object(Client, "get", side_effect=pages) as get:
            jobs, info = collect_source("Dealls", [], 0)
        self.assertEqual(
            (len(jobs), info["status"], info["unrecognized"], get.call_count),
            (1, "parse_error", [1], len(BOARDS["Dealls"]) + 2),
        )

    def test_invalid_deadline_is_not_a_closed_job(self):
        url = "https://id.jobstreet.com/job/42"
        previous = parse_detail(url, ld())
        self.assertIsNone(
            parse_detail(url, ld(url=url, validThrough="2026-02-30"), previous)
        )
        self.assertFalse(previous["closed"])

    def test_empty_location_does_not_crash_coverage(self):
        job = parse_detail("https://example.org/1", ld())
        self.assertEqual(
            coverage([{**job, "location": None}], [], [])["estimatedUnique"], 1
        )

    def test_incomplete_source_does_not_prevent_valid_updates(self):
        first = '<a href="/candidate/id/career/1">test</a><a href="/candidate/id/career/2">test</a>'
        with patch.object(
            Client,
            "get",
            side_effect=[
                reply(),
                reply(200, first),
                reply(200, ld(description=None)),
                reply(200, BCA),
            ],
        ):
            jobs, status = collect_source("BCA", [], 0)
        self.assertEqual(status["status"], "parse_error")
        self.assertEqual(len(jobs), 1)

    def test_every_lever_tenant(self):
        for slug, company in LEVER:
            post = {
                "text": "Junior Credit Analyst",
                "categories": {"location": "Indonesia"},
                "hostedUrl": f"https://jobs.lever.co/{slug}/123",
                "descriptionPlain": "Credit",
            }
            with patch.object(
                Client, "for_feed", return_value=reply(200, json.dumps([post]))
            ):
                jobs, status = collect_feed(slug, company)
                self.assertEqual(
                    (jobs[0]["company"], status["status"]), (company, "ok")
                )

    def test_remotive(self):
        xml = "<rss><channel><item><title>Junior Actuary</title><company>Example</company><location>Worldwide</location><link>https://remotive.com/remote-jobs/data/123</link><description>Pricing</description></item></channel></rss>"
        with patch.object(Client, "for_feed", return_value=reply(200, xml)):
            jobs, status = collect_remote("Remotive", [])
        self.assertEqual((status["status"], jobs[0]["category"]), ("ok", "Aktuaria"))

    def test_restrict_host_and_scope(self):
        self.assertFalse(
            detail_url(
                "Xendit · Karier", "https://job-boards.greenhouse.io/other/jobs/42"
            )
        )
        self.assertFalse(
            detail_url("JobStreet", "https://id.jobstreet.com/foo?x=/job/123")
        )
        self.assertLess(priority("/data-analyst", ""), priority("/director", ""))
        client = Client()
        client.host = "example.org"
        with patch("requests.get") as get, self.assertRaises(FetchError):
            client.get("https://other.org/")
        get.assert_not_called()

    def test_danamon_location_and_no_false_closure(self):
        url = urljoin(BOARDS["Danamon"][0], PATHS["Danamon"])
        alt = DANAMON.replace('class="jobGeoLocation"', "").replace(
            "Jakarta Selatan", "Location: Jakarta Selatan Company: Bank"
        )
        self.assertEqual(
            parse_detail(url, alt, board="Danamon")["category"], "MT / ODP"
        )
        self.assertIsNone(
            parse_detail(
                url, DANAMON.replace("Jakarta Selatan", "Singapore"), board="Danamon"
            )
        )
        self.assertIsNone(
            parse_detail(url, BCA.replace("31 Desember", "31 Februari"), board="BCA")
        )

    def test_closed_search_and_captcha(self):
        url = urljoin(BOARDS["Glints"][0], PATHS["Glints"])
        self.assertFalse(
            valid_job(
                parse_detail(
                    url, "<title>Example (Closed)</title>" + ld(), board="Glints"
                )
            )
        )
        with self.assertRaises(FetchError):
            parse_detail(url, '<iframe src="captcha"></iframe>')

    def test_bad_structured_fields(self):
        url = "https://id.jobstreet.com/job/42"
        for data in [
            dict(url="/job/43"),
            dict(description=None),
            dict(jobLocation=""),
            dict(datePosted="2022-01-01", validThrough="2021-01-01"),
            dict(experienceRequirements=dict(monthsOfExperience=25)),
        ]:
            self.assertIsNone(parse_detail(url, ld(**data)))
        self.assertTrue(
            parse_detail(
                url,
                ld(url="/job/42", experienceRequirements=dict(monthsOfExperience=24)),
            )
        )

    def test_never_replace_history_with_blanks(self):
        job = parse_detail("https://example.org/1", ld())
        for change in (
            {"location": "", "evidence": ""},
            {"evidence": {}},
            {"closed": True, "evidence": "status"},
        ):
            retained = merge([job], [{**job, **change}], now())[0]
            self.assertEqual(
                (retained["location"], retained["evidence"]),
                (job["location"], job["evidence"]),
            )

    def test_coverage_per_source(self):
        job = parse_detail("https://example.org/1", ld(), board="Glints")
        statuses = [dict(source=n, status="ok") for n in ("Dealls", "Glints")]
        summary = coverage(
            [job, {**job, "source": "Dealls", "url": "https://example.org/2"}],
            statuses,
            [],
        )
        self.assertEqual((summary["activeUrls"], summary["estimatedUnique"]), (2, 1))
        self.assertTrue(all(s["exclusive"] == 0 for s in statuses))

    def test_experience_and_role_boundaries(self):
        for title, category in [
            ("MDP", "MT / ODP"),
            ("Aktuaris", "Aktuaria"),
            ("Data Operations", "Data & BI"),
            ("Reporting Officer", "Data & BI"),
            ("Risk Management", "Risk & Kredit"),
            ("Relationship Officer Program", "Perbankan"),
        ]:
            self.assertEqual(
                match(title, "Berpengalaman 2 thn", "Cimahi")["category"], category
            )
        for desc in (
            "pengalaman minimal 3 tahun",
            "minimum three years of experience",
            "berpengalaman 5 thn",
        ):
            self.assertIsNone(match("Junior Credit Analyst", desc, "Jakarta"))
        self.assertIsNone(match("Data Analyst", "fresh graduate", "Singapore"))

    @patch("radar.http_client.time.sleep")
    def test_distinct_transport_failures(self, sleep):
        for error, state in [
            (requests.Timeout(), "timeout"),
            (requests.ConnectionError(), "network"),
        ]:
            with (
                patch("requests.get", side_effect=error) as send,
                self.assertRaises(FetchError) as caught,
            ):
                Client().get("https://example.org")
            self.assertEqual((caught.exception.state, send.call_count), (state, 3))


class Jooble(unittest.TestCase):
    sample = {
        "title": "Data Analyst",
        "company": "Example",
        "snippet": "Fresh graduate",
        "location": "Bandung",
        "link": "https://id.jooble.org/jdp/123",
    }

    def test_valid_and_cooldown(self):
        body = json.dumps({"jobs": [self.sample]})
        with (
            patch("requests.get", return_value=reply()),
            patch("requests.post", return_value=reply(200, body)) as post,
            patch("radar.http_client.time.sleep"),
        ):
            rows, info = collect_one(
                (jooble.NAME, None), [], 0, {}, now(), jooble_key="fixture_key"
            )
            self.assertEqual((len(rows), info["status"], post.call_count), (1, "ok", 8))
            self.assertFalse(post.call_args.kwargs["allow_redirects"])
            self.assertNotIn("fixture_key", str(rows) + str(info))
            self.assertTrue(
                collect_one(
                    (jooble.NAME, None), [], 0, info, now(), jooble_key="fixture_key"
                )[1]["cooldown"]
            )
            self.assertEqual(post.call_count, 8)

    def test_no_redirect_or_echo(self):
        for response in [
            reply(302, Location="https://id.jooble.org/api/other"),
            reply(403),
            reply(
                200, json.dumps({"jobs": [{**self.sample, "company": "fixture_key"}]})
            ),
        ]:
            with (
                patch("requests.get", return_value=reply()),
                patch("requests.post", return_value=response) as send,
                patch("radar.http_client.time.sleep"),
            ):
                rows, info = jooble.search("fixture_key")
            self.assertFalse(rows)
            self.assertEqual(send.call_count, 1)
            self.assertNotIn("fixture_key", str(info))

    def test_policy_and_missing_credentials(self):
        with (
            patch("requests.post") as post,
            patch(
                "requests.get",
                return_value=reply(200, "User-agent: *\nDisallow: /api/"),
            ),
        ):
            self.assertEqual(jooble.search("fixture_key")[1]["status"], "policy")
            with self.assertRaises(FetchError):
                jooble.search("")
            post.assert_not_called()
        with self.assertRaises(ValueError):
            jooble.listing({**self.sample, "link": "https://other.org/job"})
