import contextlib
import io
import json
import runpy
import unittest
from unittest.mock import Mock, patch

from test_graduate import L
from test_jooble_quality import ROW, batch
from test_pipeline import reply

from radar import employers, indonesia, jooble
from radar.cards import enrich
from radar.core import key, match, merge, now
from radar.http_client import FetchError
from sync_jobs import gather


class PublicEmployers(unittest.TestCase):
    def setUp(self):
        self.item = dict(
            country="Indonesia",
            title="Data Intern",
            city="Jakarta",
            shortcode="ABCD123400",
            url="https://apply.workable.com/j/ABCD123400",
            published_on="2024-10-01",
            experience="Internship",
            description="<p>Currently pursuing or recently completed a degree in Mathematics. SQL, data analytics.</p>",
        )
        self.client = Mock()
        self.name = next(iter(employers.WORKABLE))

    def test_all_workable_tenants_and_location_duplicates(self):
        for name, (slug, company) in employers.WORKABLE.items():
            with self.subTest(name=name):
                self.client.for_feed.return_value.json.return_value = dict(
                    name=company,
                    jobs=[
                        self.item,
                        dict(self.item, city="Central Jakarta"),
                        dict(self.item, country="Malaysia"),
                        dict(self.item, experience="Mid-Senior level"),
                    ],
                )
                rows, status = employers.workable(name, self.client)
                self.client.for_feed.assert_called_with(
                    employers.WIDGET + slug + "?details=true"
                )
                self.assertEqual((len(rows), status["status"]), (1, "ok"))
                self.assertEqual(
                    (rows[0]["experienceSignal"], rows[0]["category"]),
                    ("graduate", "Data & BI"),
                )
                self.assertEqual(rows[0]["source"], name)

    def test_format_change_partial_and_account_mismatch(self):
        result = self.client.for_feed.return_value
        result.json.return_value = dict(name="wrong", jobs=[])
        with self.assertRaises(ValueError):
            employers.workable(self.name, self.client)
        result.json.return_value = dict(name="Igloo", jobs=[])
        self.assertEqual(employers.workable(self.name, self.client)[1]["status"], "ok")
        result.json.return_value["jobs"] = [
            None,
            dict(self.item, url="https://elsewhere.example/j/ABCD123400"),
            dict(self.item, published_on="2099-08-12"),
            self.item,
        ]
        rows, status = employers.workable(self.name, self.client)
        self.assertEqual((status["status"], len(rows)), ("parse_error", 1))
        old = merge([], rows, now())
        self.assertEqual(merge(old, [], now()), old)

    def test_deadline_in_description_and_enrollment(self):
        for ending in [
            "Application deadline : 18 December 2024",
            "Batas akhir pendaftaran 17 Desember 2024",
        ]:
            self.assertIsNone(
                employers.workable_row(
                    self.name, dict(self.item, description="SQL. " + ending)
                )
            )
        with self.assertRaises(ValueError):
            employers.closing_date("Closing Date: 30 February 2025")
        self.assertIsNone(
            match(
                "Actuarial Intern",
                "Currently studying in a program in Mathematics",
                "Bandung",
            )
        )
        self.assertIsNone(
            match("Actuarial Intern", "Sedang menempuh studi Aktuaria", "Bandung")
        )
        self.assertIsNone(
            match("Claim Support Intern", "Hardware service claims", "Bandung")
        )
        self.assertEqual(
            match(
                "Claim Support Intern",
                "Insurance. Student or recent graduate",
                "Bandung",
            )["category"],
            "Asuransi",
        )
        self.assertEqual(
            match(
                "Management Development Program",
                "Fresh graduates or individuals with less than 1 year of experience",
                "Bandung",
            )["experienceSignal"],
            "graduate",
        )

    def test_allianz_public_markup(self):
        ad = dict(
            country="Indonesia",
            city="Jakarta",
            visibilityType="External",
            jobVisibility=["external"],
            unit="Allianz Indonesia",
            jobLevel="Entry Level",
            title="Junior Operations Performance Management",
            jobId="1234",
            postedDate="2025-01-02",
        )
        url = employers.allianz_url(ad)
        self.assertIsNone(
            employers.allianz_url(dict(ad, title="Actuary Pricing Manager"))
        )
        self.assertIsNone(employers.allianz_url(dict(ad, visibilityType="Internal")))
        self.assertIsNone(employers.allianz_url(dict(ad, city="Singapore")))

        def page(**changes):
            data = {
                "@type": "JobPosting",
                "title": ad["title"],
                "identifier": {"value": "1234"},
                "jobLocation": {
                    "address": {
                        "addressCountry": "Indonesia",
                        "addressLocality": "Jakarta",
                    }
                },
                "datePosted": "2025-01-02",
                "description": "Dashboard analysis",
                **changes,
            }
            return f'<link href="{url}" rel="canonical"><script type="application/ld+json">{json.dumps(data)}</script>'

        for invalid in (
            page(identifier={"value": "2345"}),
            page(title="Different"),
            page().replace(url, "https://other.example"),
        ):
            with self.assertRaises(ValueError):
                employers.allianz_detail(invalid, ad, url)
        self.assertIsNone(
            employers.allianz_detail(page(validThrough="2025-01-31"), ad, url)
        )
        with self.assertRaises(ValueError):
            employers.allianz_list("<body>No matching layout</body>")
        payload = {
            "eagerLoadRefineSearch": {
                "status": 200,
                "hits": 1,
                "totalHits": 1,
                "data": {"jobs": [ad]},
            }
        }
        with patch("radar.employers.Client") as c:
            c.return_value.for_feed.return_value.text = json.dumps(payload)
            c.return_value.get.return_value.text = page()
            rows, status = employers.allianz()
            self.assertEqual(status["status"], "ok")
            self.assertEqual(rows[0]["category"], "Data & BI")
            self.assertNotEqual(rows[0]["experienceSignal"], "graduate")

    def test_workable_host_pause_and_other_hosts(self):
        def fetch(name, *args, **kwargs):
            if name in employers.WORKABLE:
                raise FetchError("rate_limited", 429, 600)
            return [], dict(status="ok", checked=0)

        with (
            patch("sync_jobs.collect_feed", return_value=([], dict(status="ok"))),
            patch("sync_jobs.collect_remote", side_effect=fetch) as run,
        ):
            prior = {s["source"]: s for _, s in gather([], 0, {}, True)}
            self.assertEqual(
                sum(call.args[0] in employers.WORKABLE for call in run.call_args_list),
                1,
            )
            self.assertTrue(all(prior[n]["hostPause"] for n in employers.WORKABLE))
            self.assertEqual(prior[employers.ALLIANZ]["status"], "ok")
            run.reset_mock()
            gather([], 1, prior, True)
            self.assertFalse(
                any(c.args[0] in employers.WORKABLE for c in run.call_args_list)
            )

    def test_publisher_attribution_is_not_a_direct_job(self):
        batch_data = batch(
            dict(ROW, source="id.jobstreet.com"),
            dict(
                ROW,
                source="linkedin.com.example.org",
                id=-13,
                link="https://id.jooble.org/desc/-13",
            ),
        )
        with (
            patch("requests.get", return_value=reply()),
            patch("requests.post", return_value=batch_data),
            patch("radar.http_client.time.sleep"),
        ):
            rows, status = jooble.search("fixture_key")
        self.assertEqual(status["viaPublisher"], {"JobStreet": 1})
        self.assertTrue(
            all(
                x["source"] == jooble.NAME and x["verification"] == "snippet"
                for x in rows
            )
        )

    def test_aggregator_expiry_and_internship_punctuation(self):
        row = dict(
            L, diposting="2024-01-01", deskripsi="Application Deadline : 1 January 2025"
        )
        self.assertIsNone(indonesia.detail(indonesia.LOKR, row, row))
        self.assertEqual(
            match("Intern, AGCN", "Insurance broking", "Jakarta")["category"],
            "Asuransi",
        )
        self.assertIsNone(match("Intern, AGCN", "Developer relations", "Jakarta"))
        self.assertEqual(
            match(
                "Operation Strategist Analyst",
                "Fresh graduates welcome. Lending and collection",
                "Jakarta",
            )["category"],
            "Perbankan",
        )

    def test_kalibrr_country_mismatch(self):
        item = dict(
            visibility="public",
            name="Graduate Analyst",
            companyName="Example",
            company={"code": "example"},
            id=12,
            googleLocation={"addressComponents": {"country": "Philippines"}},
        )
        args = (
            "https://www.kalibrr.id/c/example/jobs/12/graduate",
            "Graduate Analyst",
            "Example",
        )
        self.assertIsNone(enrich(item, *args))
        item["googleLocation"]["addressComponents"]["country"] = "Indonesia"
        self.assertIsNotNone(enrich(item, *args))

    def test_spare_budget_checks_additional_listings(self):
        with patch.object(indonesia, "Published") as api:

            def serve(tool, **args):
                def listed(n):
                    return dict(
                        judul="Credit Analyst",
                        perusahaan="Contoh",
                        lokasi="Jakarta",
                        url=f"https://lokr.id/job-opening/job-{n}",
                    )

                if tool == "cari_lowongan":
                    return {"lowongan": [listed(n) for n in range(20)]}
                return dict(
                    listed(args["lowongan"].split("-")[-1]),
                    masih_dibuka=True,
                    deskripsi="Fresh graduates welcome",
                    kualifikasi=[],
                )

            api.return_value.read.side_effect = serve
            rows, info = indonesia.search(indonesia.LOKR, 2)
            self.assertEqual((len(rows), info["pendingDetails"]), (20, 0))
            self.assertEqual(info["completedQueries"], 24)

    def test_alternate_queries_and_company_alias(self):
        with patch.object(indonesia, "Published") as pub:
            pub.return_value.read.return_value = {"lowongan": []}
            indonesia.search(indonesia.LOKR, 3)
            queries = [
                c.kwargs["kata_kunci"] for c in pub.return_value.read.call_args_list
            ]
            self.assertIn("NoLimit", queries)
            self.assertEqual(len(set(queries)), 24)
        self.assertEqual(
            key(dict(company="Funding Societies | Modalku Group")),
            key(dict(company="Funding Societies")),
        )

    def test_selected_diagnostic_does_not_contact_other_boards(self):
        with (
            patch(
                "sync_jobs.gather",
                return_value=[([], dict(source="Igloo · Karier", status="ok"))],
            ) as call,
            patch("sys.argv", ["measure-coverage.py", "--employer-check"]),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            runpy.run_path("scripts/measure-coverage.py", run_name="__main__")
        skipped = call.call_args.args[2]
        self.assertTrue(
            {"LinkedIn", "Kalibrr", "JobStreet", "Lokr", "Amar Bank · Karier"}
            <= skipped.keys()
        )
        self.assertNotIn("Igloo · Karier", skipped)
