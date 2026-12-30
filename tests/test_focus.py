import json
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from test_early import client

from radar import early, indonesia
from radar.boards import closing_date
from radar.collect import parse_detail
from radar.confirmation import confirmation, eligible
from radar.core import key, merge
from radar.freshness import needs_review
from radar.http_client import Body, FetchError
from sync_jobs import coverage, review_audit

DAY = date(2026, 12, 31)
URL = "https://lokr.id/job-opening/analyst-01234abcdef0"
ENTRY = dict(
    judul="Actuarial Pricing",
    perusahaan="Example",
    lokasi="Jakarta",
    url=URL,
    diposting="2026-11-13",
    masih_dibuka=True,
    deskripsi="Final year student/fresh graduate in Mathematics, Statistics or Actuarial. Support life insurance pricing.",
)
ROW = indonesia.detail(indonesia.LOKR, ENTRY, ENTRY)


def page(stamp="26 Desember 2026", **changes):
    post = {
        "@type": "JobPosting",
        "url": URL,
        "identifier": {"name": "Example", "value": "01234abcdef0"},
        "title": ENTRY["judul"],
        "description": ENTRY["deskripsi"],
        "jobLocation": {"address": {"addressLocality": "Jakarta"}},
        "hiringOrganization": {"name": "Example"},
        "datePosted": ENTRY["diposting"],
        "validThrough": "2027-01-20",
        **changes,
    }
    return Body(
        200,
        {},
        URL,
        f"""<link rel="canonical" href="{URL}"><script type="application/ld+json">{json.dumps(post)}</script>
        <span>Terverifikasi masih aktif di situs karier resmi Example pada {stamp}</span>""",
    )


class Proof(TestCase):
    def setUp(self):
        mock = patch("radar.confirmation.today", return_value=DAY)
        mock.start()
        self.addCleanup(mock.stop)

    def test_independent_dates_and_history(self):
        self.assertTrue(needs_review(ROW, day=DAY))
        stamp = confirmation(ROW, page())
        self.assertEqual(stamp, "2026-12-26")
        approved = dict(ROW, publisherConfirmedOn=stamp, datedConfirmation=True)
        self.assertFalse(needs_review(approved, day=DAY))
        self.assertTrue(needs_review(approved, day=date(2027, 1, 2)))
        (saved,) = merge([approved], [ROW], "2026-12-30T18:00:00Z")
        self.assertEqual(saved["postedAt"], "2026-11-13")
        self.assertTrue(needs_review(saved, day=DAY))
        self.assertFalse(saved["closed"])

    def test_reject_cross_post_stale_and_incompatible(self):
        for v in [
            page("24 Desember 2026"),
            page("1 Januari 2027"),
            page("31 Februari 2026"),
            page(title="Other"),
            page(validThrough="2026-12-29"),
            page(datePosted="2026-11-14"),
            page(identifier={"value": "987", "name": "Example"}),
            page(hiringOrganization={"name": "Other"}),
            page(description=ENTRY["deskripsi"] + " Minimum 5 years of experience."),
            page(description=ENTRY["deskripsi"] + " FSA required."),
            page(description=ENTRY["deskripsi"] + " Posting End Date: 30/12/2026"),
        ]:
            self.assertIsNone(confirmation(ROW, v))
        self.assertFalse(eligible(dict(ROW, postedAt="2025-04-01")))
        self.assertFalse(eligible(dict(ROW, url=URL + "?next=example")))
        self.assertFalse(eligible(dict(ROW, degreeSignal=False)))
        self.assertFalse(eligible(dict(ROW, experienceSignal="title_only")))
        self.assertFalse(
            eligible(dict(ROW, url=URL.replace("lokr.id", "other.example")))
        )

    def test_expiry_not_us_format_by_default(self):
        self.assertEqual(closing_date("Posting End Date: 30/12/2026"), "2026-12-30")
        self.assertEqual(closing_date("Posting End Date: 12/30/2026"), "2026-12-30")
        for text in ("02/03/2026", "31/02/2026"):
            with self.assertRaises(ValueError):
                closing_date("Posting End Date: " + text)

    def test_engineering_requirement_and_unconfirmed_intern(self):
        for title, desc in [
            (
                "Graduate Trainee",
                "Fresh graduate with a Bachelor's degree in Engineering (all disciplines are welcome).",
            ),
            (
                "Actuarial Modelling Intern",
                "Insurance modelling and financial projections. Requirements unavailable.",
            ),
        ]:
            d = dict(ENTRY, judul=title, deskripsi=desc, diposting="2026-12-18")
            self.assertTrue(
                indonesia.detail(indonesia.LOKR, d, d)["applicationUnconfirmed"]
            )

    def test_review_groups_not_rows_and_never_reopen_closed(self):
        last = "2026-12-30T18:00:00Z"
        j = dict(ROW, lastSeen=last)
        copy = dict(j, url="https://example.org/job")
        prior = dict(
            lastSync=last,
            jobs=[j, copy, None, dict(copy, title="Other", closed=True)],
            coverage={"pendingReview": 1},
        )
        stats = review_audit(prior, [dict(j, closed=True)])
        self.assertEqual(
            (
                stats["reported"],
                stats["reconstructed"],
                stats["ageOrMissingDate"],
                stats["reobserved"],
                stats["nowEligible"],
            ),
            (1, 1, 1, 1, 0),
        )
        self.assertNotIn("Example", str(stats))
        self.assertEqual(
            review_audit(prior, [dict(copy, source="Company")])["nowEligible"], 1
        )
        self.assertTrue(needs_review(j, day=DAY))

    def test_net_new_graduates_exclude_snippets_reposts_and_history(self):
        job = dict(ROW, source="Insurer", url="https://example.org/1")
        jobs = [
            job,
            dict(job, url="https://example.org/2"),
            dict(
                job,
                url="https://example.org/3",
                title="Actuarial Analyst",
                verification="snippet",
            ),
        ]
        current = coverage(jobs, [], [])
        self.assertEqual(current["newGraduateGroups"], 1)
        self.assertEqual(current["newGraduates"], {"Aktuaria": 1})
        self.assertEqual(coverage(jobs, [], [job])["newGraduateGroups"], 0)

    def test_deloitte_identity_and_department(self):
        title = "SR&T - Amplify Program - Strategy, Risk & Transactions - Indonesia"
        url = "https://jobs.sea.deloitte.com/job/Jakarta-Example/123"
        body = f"""<link rel="canonical" href="{url}"><main><h1>{title}</h1><div class="jobLocation">Jakarta, ID</div>
        <div class="jobdescription">Fresh graduates welcome. Mathematics.</div><a class="apply" href="/talentcommunity/apply/123/">Apply</a></main>"""
        self.assertEqual(indonesia.rank(title, "Deloitte Southeast Asia"), 1)
        self.assertIsNone(indonesia.rank("Sr. Actuarial Analyst", "Example"))
        job = parse_detail(url, body, board="Deloitte")
        self.assertEqual(
            key(job),
            key(dict(job, company="Deloitte Southeast Asia", location="Jakarta")),
        )
        self.assertNotEqual(key(job), key(dict(job, title="T&T - Amplify Program")))
        with self.assertRaises(FetchError):
            parse_detail(url, body.replace("apply/123", "apply/456"), board="Deloitte")

    def test_skha_application_form_is_required_and_never_submitted(self):
        self.assertNotIn(early.SKHA, early.SOURCES)
        self.assertEqual(early.search(early.SKHA)[1]["status"], "policy")
        url = "https://skha.co.id/job/research-analyst/"
        listing = f'<main><a href="{url}">Research Analyst</a></main>'
        page = f"""<link rel="canonical" href="{url}"><main><div><div><h1>Research Analyst</h1></div>Jakarta</div>
        <div class="job_description">Data analysis for a management consulting team in Indonesia.</div>
        <div class="job_qualifications">Fresh graduate or final year students from all majors, based in Jakarta.</div>
        APPLY NOW<form class="forminator-custom-form"><input type="file"><button class="forminator-button-submit">Submit</button></form></main>"""
        obj = client(listing, page)
        (job,), info = early.search(early.SKHA, obj)
        self.assertEqual(
            (job["category"], job["experienceSignal"], job["location"]),
            ("Consulting & Advisory", "graduate", "Jakarta"),
        )
        self.assertEqual(info["status"], "ok")
        self.assertEqual(obj.for_feed.call_count, 2)
        for bad in [
            page.replace("APPLY NOW", "No longer accepting applicants"),
            page.replace("type=", "other="),
            page.replace(url, "https://example.org"),
            page.replace("all majors", "Law"),
        ]:
            self.assertFalse(early.search(early.SKHA, client(listing, bad))[0])


class Referrals(TestCase):
    def test_rss_does_not_fetch_targets_or_count_them_as_active(self):
        from radar import syndication as feed
        from radar.feeds import collect_remote

        url = "https://id.jobstreet.com/job/12345678"
        linkedin = "https://www.linkedin.com/jobs/view/management-trainee-at-example-4475515248/"
        rss = """<rss xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
        <link>https://www.butuhkerja.id/</link><atom:link href="https://www.butuhkerja.id/?s=actuarial&amp;feed=rss2"/>
        <item><link>https://www.butuhkerja.id/jobs/123/</link><title>Example</title><pubDate>Tue, 15 Dec 2026 08:20:00 +0000</pubDate>
        <content:encoded><![CDATA[<h2>Lowongan Kerja Example</h2><h3>Management Trainee</h3>
        <ul><li>Terbuka bagi fresh graduate dari berbagai jurusan. Seluruh wilayah Indonesia. Dapat menggunakan Excel dan memiliki kemampuan analisis.</li></ul>
        <a href="TARGET">Lamar</a>]]></content:encoded></item></channel></rss>"""
        with (
            patch.object(feed, "SECOND_TERMS", ("actuarial",)),
            patch.object(feed, "today", return_value=DAY),
        ):
            for target in (url, linkedin):
                obj = client(rss.replace("TARGET", target))
                rows, info = collect_remote(feed.SECOND, [], client=obj)
                self.assertEqual(info["status"], "ok")
                self.assertEqual(obj.for_feed.call_count, 1)
                self.assertEqual(rows[0]["url"], target)
                self.assertNotIn("postedAt", rows[0])
                self.assertEqual(coverage(rows, [], [])["estimatedUnique"], 0)
                trusted = dict(
                    rows[0], source="Info Loker Banten", applicationUnconfirmed=False
                )
                (saved,) = merge([trusted], rows, "2026-12-31T00:00:00Z")
                self.assertEqual(saved, trusted)
            for bad in [
                rss.replace("TARGET", url + "?next=x"),
                rss.replace("TARGET", linkedin.replace(".com/", ".com.invalid/")),
                rss.replace("TARGET", url).replace("15 Dec", "15 Oct"),
                rss.replace("TARGET", url).replace("Kerja Example", "Kerja Other"),
                rss.replace("TARGET", url).replace("</h3>", "</h3><h3>Other</h3>"),
            ]:
                self.assertFalse(collect_remote(feed.SECOND, [], client=client(bad))[0])
