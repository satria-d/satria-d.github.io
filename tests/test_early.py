"""Contract fixtures for public employer and campus listings."""

from datetime import date
from unittest import TestCase
from unittest.mock import Mock, patch

from test_graduate_feeds import hit
from test_pipeline import reply

from radar import early as e
from radar import freehire
from radar.core import match, merge, now
from radar.feeds import REMOTE
from radar.freshness import needs_review
from radar.http_client import Body, Client, FetchError


def client(*entries):
    queue = iter(entries)

    def read(url):
        item = next(queue)
        if isinstance(item, Exception):
            raise item
        return Body(200, {}, url, item)

    obj = Mock()
    obj.for_feed.side_effect = read
    return obj


class Eligibility(TestCase):
    def test_scheduler_does_not_retry_denied_portal(self):
        self.assertNotIn(e.MUF, REMOTE)
        for name in e.SOURCES:
            self.assertIn(name, REMOTE)
        for url, limits in [(e.CAMPUS, (8, 25)), (e.INDOSAT, (5, 12))]:
            with patch("requests.get", return_value=reply()) as get:
                Client().get(url)
                self.assertEqual(get.call_args.kwargs["timeout"], limits)

    def test_campus_request_budget_and_rate_limit(self):
        with (
            patch("radar.early.Client") as cls,
            patch("radar.early.campus", return_value=()),
        ):
            e.search(e.ITS)
            cls.assert_called_once_with(20)
        for code, count in [(429, 1), (503, 2), (403, 1)]:
            with (
                patch("requests.get", return_value=reply(code)) as get,
                patch("radar.http_client.time.sleep"),
            ):
                with self.assertRaises(FetchError):
                    Client(20).get(e.CAMPUS)
                self.assertEqual(get.call_count, count)

    def test_cap_does_not_count_as_minimum(self):
        title = "Management Trainee"
        desc = "Fresh graduate dengan gelar Sarjana. Maksimal memiliki pengalaman kerja selama 1 tahun."
        self.assertEqual(match(title, desc, "Jakarta")["experienceSignal"], "graduate")
        self.assertEqual(
            match(title, desc + " Minimal 1 tahun di bidang kredit.", "Jakarta")[
                "experienceSignal"
            ],
            "one_year",
        )
        self.assertIsNone(
            match(title, desc + " Minimum 4 years of experience.", "Jakarta")
        )

    def test_specialties_need_real_evidence(self):
        for title in [
            "Actuarial Analyst",
            "Pricing Analyst",
            "Reserving Analyst",
            "Valuation Analyst",
            "Modelling Analyst",
            "Modeling Associate",
        ]:
            desc = "Fresh graduates welcome. Build actuarial models for life insurance pricing."
            self.assertEqual(match(title, desc, "Jakarta")["category"], "Aktuaria")
            self.assertIsNone(match(title, desc + " FSA required.", "Jakarta"))
            self.assertIsNone(
                match(title, desc + " Five years actuarial experience.", "Jakarta")
            )
        self.assertIsNone(
            match(
                "Modelling Analyst",
                "Fresh graduates welcome. Modelling real estate.",
                "Jakarta",
            )
        )
        self.assertIsNone(
            match(
                "Management Trainee Operations Maintenance", "Fresh graduate", "Jakarta"
            )
        )
        self.assertIsNone(
            freehire.listing(
                hit(
                    description="Pendidikan program studi Teknologi Informasi, Ilmu Komputer. Fresh graduates welcome to support actuarial pricing."
                )
            )
        )


@patch("radar.early.today", return_value=date(2026, 12, 30))
class Issuer(TestCase):
    home = """<section>Management Trainee Program applications are now open. Apply before 22 January 2027.
      <a href="https://ambiz.com/IOH-iAccelerate2027">Apply Now</a></section>"""
    site = """<title>iAccelerate 2027 · Indosat</title>
      <div id="seek">Fresh graduates or early-career professionals with up to two years of work experience. Must have strong leadership skills.</div>
      <div id="timeline">Application and assessment period · 16 December 2026 – 22 January 2027</div>
      <div id="register"><form>Apply Now</form></div>"""

    def test_partner_id_date_and_form(self, _):
        (row,), status = e.search(e.IOH, client(self.home), client(self.site))
        self.assertEqual(status["status"], "ok")
        self.assertEqual(row["experienceSignal"], "graduate")
        self.assertEqual(row["deadline"], "2027-01-22")
        for bad in [
            self.site.replace("22 January", "23 January"),
            self.site.replace("iAccelerate 2027", "iAccelerate 2028"),
            self.site.replace("form", "aside"),
            self.site.replace("16 December 2026", "17 January 2027"),
        ]:
            self.assertFalse(e.search(e.IOH, client(self.home), client(bad))[0])
        for home in [
            self.home.replace("2027.", "2025."),
            self.home.replace('2027">', '2027?redirect=bad">'),
        ]:
            untouched = client()
            self.assertFalse(e.search(e.IOH, client(home), untouched)[0])
            untouched.for_feed.assert_not_called()

    listing = f"""<form action="{e.CAMPUS}"><input name="keywords"></form>
      <div><h4><a href="{e.CAMPUS}/01234567-ABCD-0123-4567-0123456789AB">Management Trainee – Operations &amp; Maintenance</a></h4>
      <a href="https://careers.its.ac.id/perusahaan/1">Example</a>
      <li>31 Desember 2026</li></div>"""
    detail = """<div class="job-block-seven"><h4>Management Trainee – Operations &amp; Maintenance</h4>
      <li class="time">Fresh Graduate</li><a href="https://careers.its.ac.id/login">Lamar Sekarang</a></div>
      <h5 class="company-name">Example</h5><ul class="job-overview"><li>Tanggal Berakhir: <span>31 Desember 2026</span></li></ul>
      <div class="job-detail">Operations: analisis dan perbaikan. Kualifikasi S1. Memiliki kemampuan untuk melakukan analisis. Jurusan yang dibutuhkan Matematika.</div>"""

    def test_campus_duplicate_and_partial_outage(self, _):
        obj = client(
            self.listing, self.detail, self.listing, FetchError("blocked", 403)
        )
        (row,), status = e.search(e.ITS, obj)
        self.assertEqual(status["http"], 403)
        self.assertEqual(status["checked"], 1)
        self.assertFalse(needs_review(row))
        self.assertTrue(row["campusLogin"])
        self.assertEqual(obj.for_feed.call_count, 4)
        self.assertEqual(len(merge([row], [], now())), 1)

    def test_disappeared_link_is_isolated_but_host_wait_is_respected(self, _):
        page = self.listing + self.listing.replace("01234567-", "FEDCBA98-")
        with patch.object(e, "TERMS", ("Trainee",)):
            rows, info = e.search(
                e.ITS, client(page, FetchError("unavailable", 404), self.detail)
            )
            self.assertEqual((len(rows), info["checked"], info["http"]), (1, 2, 404))
            api = client(page, FetchError("unavailable", 410, 300))
            self.assertEqual(e.search(e.ITS, api)[1]["wait"], 300)
            self.assertEqual(api.for_feed.call_count, 2)

    def test_mismatched_metadata_and_major(self, _):
        with patch.object(e, "TERMS", ("Trainee",)):
            for value in [
                self.detail.replace("Matematika", "Teknik Elektro"),
                self.detail.replace("Example", "Other"),
                self.detail.replace("31 Desember", "30 Desember"),
                self.detail.replace("its.ac.id/login", "invalid.example/login"),
            ]:
                self.assertFalse(e.search(e.ITS, client(self.listing, value))[0])
            self.assertFalse(
                e.search(
                    e.ITS, client(self.listing.replace("31 Desember", "10 Desember"))
                )[0]
            )

    def test_explicit_expiry_beats_active_listing(self, _):
        desc = "Fresh graduates welcome. Support actuarial models and reserving for life insurance. Deadline: 10 Desember 2026"
        self.assertIsNone(e.job(e.MUF, e.OFFICE, "Actuarial Analyst", desc))
        with self.assertRaises(ValueError):
            e.job(e.ITS, e.CAMPUS, "Actuarial Analyst", desc, deadline="2027-01-01")

    def test_application_and_employment_level(self, _):
        title = "AML CFT Monitoring &amp; Reporting Staff"
        listing = f'<a href="{e.OFFICE}/vacancy-detail/aml-job"><h3>{title}</h3><span>Staff</span></a>'
        detail = f"""<div><h1>{title}</h1>Staff</div><div class="prose">Analisis kontrol risiko dan penyusunan laporan rutin untuk PPATK.</div>
        <h2>Kualifikasi Utama</h2><div class="prose">Pengalaman 1 tahun dalam bidang APU PPT. S1 Matematika.</div>
        <a href="{e.OFFICE}/vacancy-apply/aml-job">Lamar Sekarang</a>"""
        (row,), info = e.search(e.MUF, client(listing, detail, listing))
        self.assertEqual(
            (info["checked"], row["category"], row["experienceSignal"]),
            (1, "Risk & Kredit", "one_year"),
        )
        for bad in (
            detail.replace("aml-job", "other"),
            detail.replace("Staff</div>", "Section Head</div>"),
        ):
            self.assertFalse(e.search(e.MUF, client(listing, bad, listing))[0])
