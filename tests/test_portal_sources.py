"""Small public markup contracts. Do not store responses or API keys."""

import unittest
from datetime import timedelta
from html import escape
from unittest.mock import Mock

from radar import direct as d, syndication as rss, freehire
from radar.core import today, match, merge, now
from radar.freshness import needs_review
from radar.feeds import collect_remote
from radar.http_client import Body, FetchError
from test_graduate_feeds import hit


def page(url, content):
    return Body(200, {}, url, f'<link rel="canonical" href="{url}"/>' + content)


def collect(name, content):
    api = Mock()
    api.for_feed.return_value = page(d.PAGES[name], content)
    return collect_remote(name, [], client=api)


def item(
    *,
    when=None,
    href="https://id.jobstreet.com/id/job/12345678",
    notice="",
    extra="",
    exp="Minimum 2 tahun",
    title="Business Analyst",
):
    return rss.XML.fromstring(f"""<item xmlns:content="{rss.CONTENT[1:].split("}")[0]}">
      <link>{rss.ROOT}test-job/?utm_source=feed</link>
      <content:encoded><![CDATA[
        <h2>Detail Lowongan</h2><ul><li>Posisi: {title}</li><li>Perusahaan: Example</li>
        <li>Penempatan: Jakarta</li><li>Tanggal Posting: {when or today()}</li></ul>
        <h2>Kualifikasi</h2><ul><li>S1 Matematika atau Statistik. Menguasai SQL dan Excel serta visualisasi data.</li>
        <li>{exp}</li></ul><h2>Cara Melamar</h2><a href="{href}">Apply</a>{extra}
        <p>{notice}</p>]]></content:encoded></item>""")


class IssuerChecks(unittest.TestCase):
    def test_current_bank_list_and_application_window_must_agree(self):
        self.assertNotIn(d.BANK, d.SCHEDULED)
        self.assertIn(d.SIN, d.SCHEDULED)
        url = d.PAGES[d.SIN]
        detail = url + "/detail/100"
        end = today() + timedelta(days=3)
        title = "Management Development Program"
        listing = f"""<a href="{detail}"><span class="spanposisi">{title}</span>
            <span>Expired : {end}</span><span>Lokasi : Jabodetabek</span></a>"""
        info = f"""<div><h1>{title}</h1>Maximum 2 years of experience. Candidate must possess
            a Bachelor's Degree in any field. Interest in banking and financial services.
            Periode Apply : {today():%d-%m-%Y} s/d {end:%d-%m-%Y}<button>Apply</button></div>"""

        def run(body):
            api = Mock()
            api.for_feed.side_effect = [page(url, listing), page(detail, body)]
            result = collect_remote(d.SIN, [], client=api)
            api.for_feed.assert_called_with(detail)
            return result

        (job,), status = run(info)
        self.assertEqual(status["status"], "ok")
        self.assertEqual(job["deadline"], end.isoformat())
        self.assertEqual(job["category"], "MT / ODP")
        self.assertFalse(needs_review(job))
        self.assertTrue(
            needs_review(run(info.replace("Apply</button>", "More</button>"))[0][0])
        )
        self.assertFalse(
            run(info.replace("Apply</button>", "Lowongan Tidak Aktif</button>"))[0]
        )
        self.assertEqual(run(info.replace("s/d", "-"))[1]["status"], "parse_error")
        self.assertEqual(
            collect(d.SIN, listing.replace(str(end), "2020-01-01"))[1]["status"], "ok"
        )
        self.assertFalse(collect(d.SIN, listing.replace(str(end), "2020-01-01"))[0])

    def test_jobstreet_deduplication_and_no_outbound_read(self):
        def fetch(url):
            self.assertTrue(url.startswith(rss.ROOT))
            data = rss.XML.tostring(
                item(notice="Segera daftar sebelum lowongan ditutup."),
                encoding="unicode",
            )
            return Body(
                200,
                {},
                url,
                f"""<rss xmlns:atom="http://www.w3.org/2005/Atom"><channel>
              <link>{rss.ROOT}</link><atom:link href="{escape(url)}"/>{data}</channel></rss>""",
            )

        client = Mock()
        client.for_feed.side_effect = fetch
        (job,), info = rss.search(client)
        self.assertEqual(info["publisherIds"], 1)
        self.assertEqual(info["viaPublisher"]["JobStreet"], 1)
        self.assertEqual(job["articleUrl"], rss.ROOT + "test-job/")
        self.assertEqual(job["verification"], "snippet")
        self.assertEqual(job["experienceSignal"], "two_years")
        self.assertEqual(client.for_feed.call_count, len(rss.TERMS))
        old = [dict(job, closed=True)]
        self.assertEqual(merge(old, [job], now()), old)

    def test_stale_untrusted_ambiguous_closed_and_senior(self):
        for opts in [
            {"when": str(today() - timedelta(days=15))},
            {"when": "2026-02-30"},
            {"when": str(today() + timedelta(days=1))},
            {"notice": "Lowongan ini sudah ditutup."},
            {"notice": "Sebelum lowongan ditutup. Lamaran ditutup."},
            {"exp": "Minimal 4 tahun pengalaman"},
            {"title": "Senior Business Analyst"},
            {"href": "https://id.jobstreet.com.example/job/12345678"},
            {"href": "https://id.jobstreet.com/job/12345678?url=https://example.org"},
            {"extra": '<a href="https://id.jobstreet.com/job/21234567">Other role</a>'},
        ]:
            with self.subTest(opts=opts):
                self.assertIsNone(rss.parse_item(item(**opts))[1])
        j = rss.parse_item(item(title="Data Analyst", exp="Berpengalaman"))[1]
        self.assertTrue(needs_review(j))
        self.assertEqual(j["experienceSignal"], "title_only")

    def test_feed_change_and_denial_are_isolated(self):
        api = Mock()
        api.for_feed.side_effect = lambda url: Body(
            200, {}, url, "<!DOCTYPE rss><rss/>"
        )
        self.assertEqual(rss.search(api)[1]["status"], "parse_error")
        api.for_feed.side_effect = FetchError("blocked", 403)
        self.assertEqual(rss.search(api)[1]["http"], 403)
        self.assertEqual(api.for_feed.call_count, 2)

    def test_two_independent_graduate_categories(self):
        def program(title, n):
            return f"""<div class="row"><h2>{title}</h2>
            Fresh Graduates atau memiliki pengalaman kerja max 2 tahun. S1 Matematika dan kemampuan komunikasi Bahasa Inggris.
            <a class="apply-now" href="https://myhr2u.maybank.co.id/myhc/rms/vacancies-apply/{n}">Apply</a></div>"""

        html = program("Young Maybanker Program", 11) + program(
            "Digital Management Development Program", 12
        )
        jobs, info = collect(d.BANK, html)
        self.assertEqual(info["status"], "ok")
        self.assertEqual(
            [x["category"] for x in jobs], ["Graduate Programs", "MT / ODP"]
        )
        self.assertTrue(
            all(needs_review(j) and j["experienceSignal"] == "graduate" for j in jobs)
        )
        self.assertEqual(
            collect(d.BANK, html.replace("myhr2u.", "outside."))[1]["status"],
            "parse_error",
        )

    def test_life_and_closed_form(self):
        html = """<div class="list_box"><div class="list"><div class="content"><h5>Data Analyst Intern</h5>
        <span>Jakarta | Recent graduate</span></div><div class="data-pop">Final year student or recent graduate in Mathematics. Proficient in Excel and data analysis. Assist with automation and BI dashboards.</div>
        </div></div><a class="apply_form"></a><form action="https://megalife.co.id/jobs/apply/submit"></form>"""
        (job,), _ = collect(d.LIFE, html)
        self.assertEqual(job["experienceSignal"], "graduate")
        self.assertIsNone(job["postedAt"])
        self.assertFalse(collect(d.LIFE, html.replace("apply_form", "disabled"))[0])
        self.assertFalse(
            collect(
                d.LIFE,
                html.replace("Assist", "No longer accepting applications. Assist"),
            )[0]
        )

    def test_rwi_and_multidepartment_internship(self):
        rwi = """<main><article><h2>Consulting Project Officer (CPO) Internship</h2>
        Jakarta–Tangerang. General Qualifications. Open to fresh graduates of any major.
        Responsibilities include management of research projects and risk consulting.<a href="#">Apply Now</a></article></main>"""
        self.assertEqual(
            collect(d.ADVISORY, rwi)[0][0]["category"], "Consulting & Advisory"
        )
        car = """<body><h2>Program Magang Bersama PT A J Central Asia Raya</h2><div class="p-article">Lulusan baru atau mahasiswa tingkat akhir. Dapat membantu tim audit, pengolahan data, akuntansi dan aktuaria.</div>
        <a href="/karir/form-lowongan-karyawan/?jobId=12">Lamar</a></body>"""
        (job,), _ = collect(d.CAR, car)
        self.assertTrue(job["multiDepartment"])
        self.assertEqual(job["category"], "Asuransi")

    def test_atlas_old_is_not_active(self):
        html = """<div class="bg-white"><h3>Junior Placement (Reinsurance)</h3><div><span>Jakarta</span>
        Posted Apr 7, 2020. Fresh graduates are welcome to apply. Support insurance brokers with data preparation and calculations.
        <button>Apply Now</button></div></div>"""
        (job,), _ = collect(d.RE, html)
        self.assertTrue(needs_review(job))

    def test_msig_future_pool_and_canonical_guard(self):
        url = d.PAGES[d.INS]
        path = "/job-positions/actuary-support"
        index = f'<div class="card-body"><h5 class="card-title"><a href="{path}">Actuary Support</a></h5><a class="btn" href="{path}">Apply Now</a></div>'
        detail = """<section class="apply-form-page-wrapper"><h1>Actuary Support</h1><h3>Requirements</h3>
        Minimum 1 year experience in pricing and reserving. Mathematics degree. Submit your resume for future opportunities.</section>"""
        api = Mock()
        api.for_feed.side_effect = [page(url, index), page(d.ROOT + path, detail)]
        (job,), info = d.search(d.INS, api)
        self.assertEqual(
            (job["category"], job["experienceSignal"]), ("Aktuaria", "one_year")
        )
        self.assertTrue(needs_review(job))
        api.for_feed.side_effect = [
            page(url, index),
            page("https://outside.invalid/", detail),
        ]
        self.assertEqual(d.search(d.INS, api)[1]["status"], "parse_error")

    def test_explicit_math_pricing_aged_copy_kept_out_of_active(self):
        date = (today() - timedelta(days=8)).isoformat()
        record = hit(posted_at=date, last_seen_at=date)
        self.assertTrue(needs_review(freehire.listing(record, retain_for_review=True)))
        self.assertIsNone(
            freehire.listing(dict(record, closed_at=date), retain_for_review=True)
        )
        self.assertIsNone(
            freehire.listing(
                dict(
                    record,
                    description="Fresh graduates welcome. Mathematics. Actuarial pricing. FSA required. "
                    + "x" * 60,
                ),
                retain_for_review=True,
            )
        )

    def test_quantitative_research_only(self):
        desc = "Fresh graduates or penultimate-year undergraduate students. Market research, data cleaning and tabulations."
        self.assertEqual(
            match("Research Intern", desc, "Jakarta")["category"], "Data & BI"
        )
        self.assertIsNone(
            match(
                "Research Intern",
                "Fresh graduates welcome. Laboratory research.",
                "Jakarta",
            )
        )
