import unittest
from email.message import EmailMessage
from unittest.mock import patch

from protego import Protego
from test_automation import ld
from test_pipeline import reply

from radar import alerts, published
from radar import finance_feeds as feeds
from radar.boards import balanced, job_sitemap
from radar.collect import collect_source, parse_detail
from radar.core import key, match, merge, now
from radar.http_client import Client, FetchError
from sync_jobs import collect_one, coverage


class Finance(unittest.TestCase):
    def test_role_aliases(self):
        self.assertEqual(
            match(
                "Pricing Strategy Specialist",
                "At least two years of relevant experience in actuarial pricing.",
                "Jakarta",
            )["category"],
            "Aktuaria",
        )
        for expected, titles in {
            "MT / ODP": ["Graduate Banking Programme", "MT Finance", "ODP"],
            "Perbankan": [
                "Treasury Operations",
                "ALM",
                "Asset & Liability Management",
                "Banking Ops",
                "Operasional Bank",
            ],
            "Risk & Kredit": [
                "Credit Underwriter",
                "Analis Kredit",
                "Credit Risk Analyst",
                "Risk Management",
            ],
            "Underwriting": ["Underwriting Officer", "Life Underwriter"],
            "Aktuaria": [
                "Aktuaris",
                "Actuarial Associate",
                "Insurance Pricing",
                "Actuarial Valuation",
                "Pricing & Reserving - Reinsurance",
            ],
        }.items():
            for title in titles:
                with self.subTest(title=title):
                    self.assertEqual(
                        match(title, "Min. 1-3 years experience", "Bandung")[
                            "category"
                        ],
                        expected,
                    )

    def test_specific_duties(self):
        for title, description in [
            ("Pricing Analyst", "IFRS17"),
            ("Analyst", "perform actuarial valuation"),
            ("Staf", "perhitungan cadangan teknis"),
        ]:
            self.assertEqual(
                match(title, description + " fresh graduate", "Jakarta")["category"],
                "Aktuaria",
            )
        for title, desc in [
            ("Pricing Analyst", "retail, health insurance benefit"),
            ("Analyst", "actuarial science degree"),
            ("Valuation Staff", "property"),
            ("Senior Actuary", ""),
            ("Sales Banking", ""),
            ("Junior Treasury", "minimum 3 years"),
            ("ALM", "3+ years experience"),
        ]:
            self.assertIsNone(match(title, desc + " fresh graduate", "Bandung"))

    def test_balancing(self):
        urls = {f"/data-analyst-{i}": 1 for i in range(50)}
        urls.update(
            {
                "/insurance-pricing": 2,
                "/banking-ops": 1,
                "/risk-analyst": 1,
                "/mt-finance": 2,
            }
        )
        first = balanced(urls, {})[:5]
        for u in [
            "/insurance-pricing",
            "/banking-ops",
            "/risk-analyst",
            "/mt-finance",
            "/data-analyst-0",
        ]:
            self.assertIn(u, first)

    def test_summary_never_reopens_or_downgrades(self):
        job = parse_detail("https://example.org/job", ld())
        summary = {**job, "verification": "snippet", "evidence": "snippet"}
        for closed in [False, True]:
            old = {**job, "closed": closed}
            self.assertEqual(merge([old], [summary], now()), [old])
        self.assertFalse(
            coverage([summary], [], [{**job, "closed": True}])["activeUrls"]
        )

    def test_grouping_metrics(self):
        j = parse_detail("https://example.org/job", ld(), board="Dealls")
        a = {**j, "location": "Jakarta Selatan", "company": "PT. Company (Persero) Tbk"}
        b = {
            **a,
            "location": "DKI Jakarta, Indonesia",
            "company": "Company",
            "source": "Glints",
            "url": a["url"] + "2",
        }
        self.assertEqual(key(a), key(b))
        for changes in [
            dict(location="Jakarta / Bandung"),
            dict(title="Data Analyst (Banking Operations)"),
        ]:
            self.assertNotEqual(key(a), key({**a, **changes}))
        statuses = [dict(source=source, status="ok") for source in ("Glints", "Dealls")]
        c = coverage([a, b], statuses, [])
        self.assertEqual((c["overlap"], c["categories"]), (1, {"Data & BI": 1}))
        self.assertTrue(
            all(s["estimatedUnique"] == 1 and not s["exclusive"] for s in statuses)
        )
        self.assertEqual(
            coverage([a, {**a, "title": "Data Analyst I"}], [], [])["overlap"], 0
        )

    def test_visible_experience_and_closed(self):
        url = "https://dealls.com/loker/example~a"
        html = "<h1>Data Analyst</h1>Min. Freshgrad" + ld(description="Reporting")
        self.assertEqual(
            parse_detail(url, html, board="Dealls")["category"], "Data & BI"
        )
        self.assertIsNone(
            parse_detail(
                url,
                "<h1>Data Analyst</h1>Min. 3-5 Years Experience" + ld(),
                board="Dealls",
            )
        )
        self.assertEqual(
            parse_detail(url, "<button>Ditutup</button>" + html, board="Dealls"),
            {"skip": "inactive"},
        )

    def test_bnp_domestic(self):
        intro = "<h1>Graduate Programme</h1>Reference123 Graduate "
        for loc, ok in [("SG-Singapore", False), ("ID-Indonesia", True)]:
            html = intro + loc + " Apply for this job Recruitment 0-2 years experience"
            self.assertEqual(
                bool(
                    parse_detail(
                        "https://www.bnpparibas.co.id/en/jobs/graduate",
                        html,
                        board="BNP Paribas",
                    )
                ),
                ok,
            )

    def test_bnp_sitemap_scoped(self):
        base = "https://www.bnpparibas.co.id/en/jobs/"
        client = Client()
        client.robots = Protego.parse("Sitemap: https://www.bnpparibas.co.id/index.xml")
        index = "<sitemapindex><sitemap><loc>https://other.example/job.xml</loc></sitemap><sitemap><loc>https://www.bnpparibas.co.id/job.xml</loc></sitemap></sitemapindex>"
        jobs = (
            "<urlset><url><loc>"
            + base
            + "analyst/</loc></url><url><loc>https://other.example/en/jobs/a</loc></url></urlset>"
        )
        with patch.object(
            client, "get", side_effect=[reply(200, index), reply(200, jobs)]
        ) as call:
            self.assertEqual(job_sitemap(client, base), [base + "analyst"])
            self.assertTrue(
                all("other.example" not in str(c) for c in call.call_args_list)
            )

    def test_kalibrr_no_detail_and_partial_block(self):
        page = '<article><h2><a href="/c/a/jobs/123/act">Junior Actuary</a></h2><a href="/c/a/jobs">Contoh</a><p>Jakarta, Indonesia</p>View Post</article>'
        with patch.object(
            Client,
            "get",
            side_effect=[reply(), reply(200, page), FetchError("blocked", 403)],
        ) as get:
            jobs, status = collect_source("Kalibrr", [], 0)
        self.assertEqual(
            (len(jobs), jobs[0]["verification"], status["http"]), (1, "snippet", 403)
        )
        self.assertNotIn("jobs/123", str(get.call_args_list))


class Alternatives(unittest.TestCase):
    def test_city_filter_is_not_enough(self):
        row = dict(
            title="Actuarial Analyst",
            company="Company",
            location="Jakarta",
            experience_level="Entry",
            source_url="https://example.org/job",
        )
        self.assertEqual(feeds.listing(feeds.YUB, row)["category"], "Aktuaria")
        for changes in [dict(location="Singapore"), dict(experience_level="mid-level")]:
            self.assertIsNone(feeds.listing(feeds.YUB, {**row, **changes}))
        with self.assertRaises(ValueError):
            feeds.listing(feeds.YUB, {**row, "source_url": "http://example.org/job"})

    def test_hourly_pause(self):
        row = dict(
            slug="abc",
            title="Junior Credit Analyst",
            company="Company",
            location="Bandung",
            url="https://jobseveryhour.com/job/abc/",
            posted="2026-01-01",
        )
        data = dict(row, open=True, closed_on=None, text="Entry level")

        def mock(tool, **kwargs):
            return {"jobs": [row]} if tool == "search_jobs" else data

        with patch.object(published, "Published") as fetch:
            fetch.return_value.read.side_effect = mock
            jobs, status = collect_one((published.NAME, None), [], 0, {}, now())
            self.assertEqual(len(jobs), 1)
            self.assertTrue(
                collect_one((published.NAME, None), [], 0, status, now())[1]["cooldown"]
            )
            self.assertEqual(
                fetch.return_value.read.call_count, len(published.QUERIES) + 1
            )
        with self.assertRaises(ValueError):
            published.detail(row, {**data, "url": "https://other.example/job/abc"})
        self.assertIsNone(published.detail(row, {**data, "open": False}))
        self.assertIsNone(
            published.detail(row, {**data, "text": "at least four years of experience"})
        )

    def alert(
        self,
        domain="linkedin.com",
        url="https://www.linkedin.com/comm/jobs/view/1234567",
        auth="pass",
    ):
        email = EmailMessage()
        email["From"] = "job@" + domain
        email["Authentication-Results"] = (
            "mx.google.com; dmarc=" + auth + " header.from=" + domain
        )
        email.set_content(
            f'<div><a href="{url}?tracking=hidden">Junior Actuary</a><p>Bank Example · Jakarta</p>ignored@example.org</div>',
            subtype="html",
        )
        return email.as_bytes()

    def test_direct_public_links_only(self):
        for raw, name in [
            (self.alert(), "LinkedIn"),
            (
                self.alert("jobstreet.com", "https://id.jobstreet.com/id/job/123456"),
                "JobStreet",
            ),
        ]:
            rows, ok = alerts.parse(raw)
            self.assertTrue(ok)
            self.assertEqual(rows[0]["via"], name)
            self.assertNotRegex(str(rows), "hidden|@|tracking|/comm/")
        for options in [
            dict(auth="fail"),
            dict(domain="linkedin.com.test"),
            dict(url="https://linkedin.com.example/jobs/view/123456"),
            dict(url="https://www.linkedin.com/redirect/123456"),
        ]:
            self.assertFalse(alerts.parse(self.alert(**options))[0])

    def test_read_only(self):
        with patch("imaplib.IMAP4_SSL") as connect:
            mail = connect.return_value.__enter__.return_value
            mail.select.return_value = ("OK", [])
            mail.uid.side_effect = [("OK", [b"1"]), ("OK", [(b"", self.alert())])]
            rows, s = alerts.search(("test@gmail.com", "a" * 16))
            self.assertEqual((len(rows), s["status"]), (1, "ok"))
            mail.select.assert_called_once_with("RadarKarier", readonly=True)
            self.assertIn("BODY.PEEK", str(mail.uid.call_args))


class Safety(unittest.TestCase):
    def test_graduate_acceptance_signal(self):
        cases = [
            ("Fresh graduates are welcome to apply.", "graduate"),
            ("Terbuka bagi fresh graduate maupun kandidat dengan pengalaman kerja maksimal 2 tahun.", "graduate"),
            ("Fresh graduate.", "early_career"),
            ("Fresh graduates are welcome; 2 years of experience.", "two_years"),
            ("Fresh graduates are welcome; 1 year of work experience.", "one_year"),
            ("Not open to fresh graduates.", "early_career"),
            ("Fresh graduates are welcome; Fellowship of an actuarial body.", "early_career"),
        ]
        for desc, expected in cases:
            with self.subTest(desc=desc):
                self.assertEqual(match("Actuarial Analyst", desc, "Jakarta")["experienceSignal"], expected)
        base = parse_detail("https://example.org/job", ld())
        urls = [
            {**base, "experienceSignal": signal, "url": base["url"] + str(i), "actuarialCredential": credential}
            for i, (signal, credential) in enumerate([("graduate", False), ("two_years", False), ("graduate", True)])
        ]
        self.assertEqual(coverage(urls, [], [])["graduateSignals"], 1)

    def test_professional_qualification(self):
        base = "At least two years of relevant experience in actuarial pricing."
        fit = match("Pricing Strategy Specialist", base, "Jakarta")
        credential = match(
            "Pricing Strategy Specialist",
            base + " Fellowship of a recognized actuarial professional body.",
            "Jakarta",
        )
        self.assertTrue(credential["actuarialCredential"])
        self.assertLess(credential["match"], fit["match"])

    def test_same_url_changed_summary(self):
        old = parse_detail("https://example.org/job", ld())
        old["closed"] = True
        self.assertEqual(
            merge(
                [old],
                [
                    {
                        **old,
                        "title": "New title",
                        "closed": False,
                        "verification": "snippet",
                    }
                ],
                now(),
            ),
            [old],
        )

    def test_public_protocol_methods_only(self):
        client = Client()
        client.host = "jobseveryhour.com"
        client.robots = Protego.parse("")
        with patch("requests.post") as post:
            for payload in (
                {"method": "bad"},
                {"method": "tools/call", "params": {"name": "other"}},
            ):
                with self.assertRaises(FetchError):
                    client.get(published.URL, payload=payload)
            post.assert_not_called()

    def test_stream_json_and_identity(self):
        for stream in ("", "data: "):
            client = Client()
            client.host = "jobseveryhour.com"
            with patch.object(
                client,
                "get",
                side_effect=[
                    reply(200, stream + '{"id":1,"result":{}}'),
                    FetchError("unavailable", 202),
                    reply(
                        200,
                        stream + '{"id":3,"result":{"structuredContent":{"jobs":[]}}}',
                    ),
                    reply(200, stream + '{"id":55,"result":{}}'),
                ],
            ):
                source = published.Published(client)
                self.assertEqual(
                    source.read("search_jobs", query="actuary"), {"jobs": []}
                )
                with self.assertRaises(FetchError):
                    source.read("get_job", job="unknown")

    def test_redirection_reports_phase_without_target(self):
        with patch(
            "requests.get",
            return_value=reply(301, Location="https://other.example/hidden"),
        ) as request:
            _, status = collect_one(("BNP Paribas", None), [], 0, {}, now())
            request.assert_called_once()
        self.assertEqual(
            (status["stage"], status["reason"], status["http"]),
            ("robots", "redirect_host", 301),
        )
        self.assertNotIn("hidden", str(status))
