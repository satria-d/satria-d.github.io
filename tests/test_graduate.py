from unittest import TestCase
from unittest.mock import patch

from protego import Protego
from test_pipeline import reply

from radar import indonesia as jobs
from radar.collect import BOARDS, collect_source
from radar.core import key, match, merge, now
from radar.http_client import Client, FetchError
from radar.published import Published
from sync_jobs import coverage

L = dict(
    judul="Actuarial Pricing Apprentice",
    perusahaan="Example",
    lokasi="Jakarta",
    url="https://lokr.id/job-opening/actuarial-example?utm_source=test",
    masih_dibuka=True,
    diposting="12 November 2025",
    deskripsi="Pricing support",
    kualifikasi=["Final year student or Fresh Graduate from Mathematics"],
)
F = dict(
    title="Insurance Analyst",
    company="Example",
    city="Bandung",
    url="https://fungsi.id/insurance-analyst",
    slug="insurance-analyst",
    status="open",
    published="2025-01-01T19:45:00Z",
    description="<p>Fresh graduates welcome</p>",
)


class Search(TestCase):
    def test_both_services_validate_details_and_retain_only_metadata(self):
        for name, row, expected, day in [
            (jobs.LOKR, L, "Aktuaria", "2025-11-12"),
            (jobs.FUNGSI, F, "Asuransi", "2025-01-02"),
        ]:
            with (
                self.subTest(name=name),
                patch.object(jobs, "Published") as api,
                patch.object(jobs, "QUERIES", ["test", "test"]),
            ):
                results = {"lowongan": [row, row], "jobs": [row, row]}
                detail = (
                    row if name == jobs.LOKR else {**F, "company": {"name": "Example"}}
                )
                read = api.return_value.read
                read.side_effect = [results, results, detail]
                rows, status = jobs.search(name)
                self.assertEqual(status["status"], "ok")
                self.assertEqual(read.call_count, 3)
                self.assertEqual(len(rows), 1)
                self.assertNotIn("evidence", rows[0])
                self.assertNotIn("utm", rows[0]["url"])
                self.assertEqual(
                    (
                        rows[0]["category"],
                        rows[0]["postedAt"],
                        rows[0]["experienceSignal"],
                    ),
                    (expected, day, "graduate"),
                )

    def test_lokr_malformed_and_closed(self):
        for fields in [
            dict(judul="Another role"),
            dict(diposting="2025-02-30"),
            dict(diposting="2099-10-01"),
            dict(masih_dibuka="true"),
            dict(kualifikasi="text"),
            dict(url="https://elsewhere.org/job-opening/example"),
        ]:
            with self.assertRaises(ValueError):
                jobs.detail(jobs.LOKR, L, {**L, **fields})
        self.assertIsNone(jobs.detail(jobs.LOKR, L, {**L, "masih_dibuka": False}))
        self.assertIsNone(jobs.detail(jobs.FUNGSI, F, {**F, "status": "expired"}))
        self.assertIsNone(
            jobs.detail(jobs.LOKR, L, {**L, "kualifikasi": ["FSA required"]})
        )

    def test_partial_results_stop_on_denial(self):
        with (
            patch.object(jobs, "Published") as api,
            patch.object(jobs, "QUERIES", ["test"]),
        ):
            read = api.return_value.read
            read.side_effect = [
                {
                    "lowongan": [
                        L,
                        {**L, "url": "https://lokr.id/job-opening/b"},
                        {**L, "url": "https://lokr.id/job-opening/c"},
                    ]
                },
                L,
                FetchError("blocked", 403),
            ]
            rows, status = jobs.search(jobs.LOKR)
            self.assertEqual((len(rows), read.call_count, status["http"]), (1, 3, 403))

    def test_closed_tool_allowlist(self):
        for name, host, invalid in [
            (jobs.LOKR, "lokr.id", "get_job"),
            (jobs.FUNGSI, "api.fungsi.id", "detail_lowongan"),
        ]:
            client = Client()
            client.host = host
            client.robots = Protego.parse("User-Agent: *\nAllow: /")
            for tool in ["apply", invalid]:
                with self.assertRaises(FetchError) as error:
                    client.get(
                        jobs.ENDPOINTS[name],
                        payload={"method": "tools/call", "params": {"name": tool}},
                    )
                self.assertEqual(error.exception.state, "policy")

    def test_text_is_only_machine_readable_json(self):
        with patch.object(
            Published, "request", return_value={"content": [{"text": '{"jobs":[]}'}]}
        ):
            client = Client()
            client.host = "jobseveryhour.com"
            self.assertEqual(Published(client).read("search_jobs"), {"jobs": []})

    def test_challenge_preserves_previous_cards(self):
        card = '<article><h2><a href="/c/a/jobs/123/act">Junior Actuary</a></h2><a href="/c/a/jobs">Example</a><p>Jakarta, Indonesia</p>View Post</article>'
        with patch.object(
            Client,
            "get",
            side_effect=[
                reply(),
                reply(200, card),
                reply(200, '<iframe src="/captcha"></iframe>'),
            ],
        ) as get:
            rows, status = collect_source("Kalibrr", [], 0)
        self.assertTrue(all("/job-board/" in u for u in BOARDS["Kalibrr"]))
        self.assertEqual(
            (len(rows), status["status"], get.call_count), (1, "blocked", 3)
        )


class Quality(TestCase):
    def test_indonesia_roles(self):
        for role, category in [
            ("BFLP", "MT / ODP"),
            ("Graduate Banking Programme", "MT / ODP"),
            ("Management Development Program", "MT / ODP"),
            ("Investment Banking Analyst", "Perbankan"),
            ("Corporate Banking Analyst", "Perbankan"),
            ("Operasional Perbankan", "Perbankan"),
            ("Analis Asuransi", "Asuransi"),
            ("Analis Risiko", "Risk & Kredit"),
            ("Risk & Broking Graduate Analyst", "MT / ODP"),
            ("Staf Cadangan Teknis Asuransi", "Aktuaria"),
        ]:
            with self.subTest(role=role):
                self.assertEqual(
                    match(role, "Terbuka bagi lulusan baru", "Medan")["category"],
                    category,
                )

    def test_false_positives(self):
        for title, description in [
            ("Actuarial Analyst", "Fellow required"),
            ("Senior Actuary", ""),
            ("Actuarial Analyst", "3 years' actuarial experience"),
            ("Insurance Analyst", "three to five years of experience"),
            ("ODP", "pengalaman kerja minimal 3 tahun"),
            ("MT Sales", ""),
            ("Pricing Analyst", "free health insurance"),
            ("Actuarial Associate", "Minimum 3 years in banking"),
            ("Actuarial Pricing", "requires FSA"),
            ("Junior Underwriter", "students only"),
        ]:
            with self.subTest(title=title, description=description):
                self.assertIsNone(match(title, description + " entry level", "Bandung"))

    def test_experience_bands(self):
        for description, expected in [
            ("0–2 years of experience", "graduate"),
            ("Pengalaman kerja 1 sampai 2 tahun", "one_year"),
            ("Two years of banking experience", "two_years"),
            ("Pengalaman maksimal dua tahun", "early_career"),
        ]:
            with self.subTest(description=description):
                self.assertEqual(
                    match("Treasury Analyst", description, "Bandung")[
                        "experienceSignal"
                    ],
                    expected,
                )

    def test_exact_date_not_renewed_and_eligibility_can_recover(self):
        old = {**jobs.detail(jobs.FUNGSI, F, F), "statusChecked": True}
        new = {k: v for k, v in old.items() if k != "statusChecked"}
        new["postedAt"] = "2025-02-01"
        rows = merge([old], [new], now())
        self.assertEqual(rows[0]["postedAt"], "2025-01-02")
        self.assertNotIn("statusChecked", rows[0])
        self.assertTrue(old["statusChecked"])

    def test_groups_do_not_inflate_graduate_counts(self):
        job = jobs.detail(jobs.FUNGSI, F, F)
        alt = {
            **job,
            "source": "Lokr",
            "url": "https://lokr.id/job-opening/example",
            "location": "Bandung, West Java",
        }
        self.assertEqual(key(job), key(alt))
        for signal in ("one_year", "two_years", "graduate"):
            report = coverage([job, {**alt, "experienceSignal": signal}], [], [])
            self.assertEqual(report["categoryExperience"], {"Asuransi": {signal: 1}})
        self.assertEqual(
            coverage([{**alt, "verification": "snippet"}], [], [])["uniqueExperience"],
            {"snippet": 1},
        )
