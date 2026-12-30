from datetime import UTC, datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from radar import jooble
from radar.boards import career_priority
from radar.collect import parse_detail
from radar.http_client import FetchError
from sync_jobs import collect_one

START = datetime(2026, 10, 1, 7, tzinfo=UTC)


class CompletedBatch(TestCase):
    def run_batch(self, hours=30, **override):
        state = dict(
            source=jooble.NAME,
            status="parse_error",
            failures=5,
            cooldown=True,
            at=START.isoformat(),
            retryAt=(START + timedelta(hours=72, minutes=2)).isoformat(),
            apiRequests=8,
            completedQueries=8,
            checked=0,
            found=0,
            uniqueJobs=10,
            invalidRows=19,
        )
        state.update(override)
        with patch(
            "sync_jobs.jooble.search",
            return_value=(
                [],
                dict(
                    status="parse_error",
                    completedQueries=8,
                    usableRows=38,
                    invalidRows=2,
                ),
            ),
        ) as fetch:
            t = START + timedelta(hours=hours)
            _, info = collect_one((jooble.NAME, None), [], 0, state, t.isoformat())
            if fetch.called:
                fetch.assert_called_once()
                self.assertEqual(info["failures"], 0)
                self.assertTrue(info["partial"])
                self.assertEqual(
                    datetime.fromisoformat(info["retryAt"]), t + timedelta(hours=6)
                )
                _, waiting = collect_one(
                    (jooble.NAME, None),
                    [],
                    0,
                    info,
                    (t + timedelta(hours=5)).isoformat(),
                )
                self.assertTrue(waiting["cooldown"])
                fetch.assert_called_once()
            return info

    def test_persisted_completed_parse_warning_only(self):
        self.assertEqual(self.run_batch()["recoveredLocalDelay"], 1)
        for change in [
            dict(status="blocked"),
            dict(status="rate_limited"),
            dict(http=429),
            dict(wait=1),
            dict(retryAfter=100),
            dict(apiRequests=9),
            dict(completedQueries=7),
            dict(uniqueJobs=0),
            dict(invalidRows=0),
            dict(at=None),
            dict(hours=5),
            dict(partial=True),
            dict(stage="robots"),
            dict(hostPause=True),
            dict(retryAt=(START + timedelta(hours=74)).isoformat()),
            dict(retryAt="broken"),
        ]:
            with self.subTest(change=change):
                self.assertTrue(self.run_batch(**change)["cooldown"])


class CareerEvidence(TestCase):
    def test_no_pool_or_wrong_application(self):
        self.assertIsNone(career_priority("Talent Pool - Risk Analyst"))
        self.assertIsNotNone(career_priority("Business Transformation - Intern"))
        url = "https://careersatadvisory.kpmg.co.id/job/Jakarta-Analyst/123"
        page = (
            '<link rel="canonical" href="'
            + url
            + '"><h1>Business Transformation Intern</h1>'
            '<div class="jobdescription">Fresh graduates welcome</div>'
            '<span class="jobLocation">Jakarta</span><a href="/talentcommunity/apply/123/">Apply</a>'
        )
        j = parse_detail(url, page, board="KPMG")
        self.assertEqual(
            (j["category"], j["verification"], j["experienceSignal"]),
            ("Consulting & Advisory", "verified", "graduate"),
        )
        for wrong in [
            page.replace("apply/123", "apply/999"),
            page.replace("Analyst/123", "Analyst/999"),
        ]:
            with self.assertRaises(FetchError):
                parse_detail(url, wrong, board="KPMG")


class CreditPortal(TestCase):
    def test_verified_identity_no_external_redirect_and_partial_result(self):
        from unittest.mock import Mock
        from radar import flin
        from radar.http_client import Body

        uid = "11111111-2222-3333-4444-555555555555"
        path = "/karir/?flinjob=" + uid
        url = "https://flin.co.id" + path
        title = "Credit Risk Trainee"
        city = '<span class="flc-badge">📍 Jakarta, Jakarta</span>'
        card = f'<a class="flc-card" href="{path}"><div class="flc-card__title">{title}</div>{city}</a>'
        page = f'<div class="flin-careers">{card}{card}</div>'
        desc = "A learning opportunity for fresh graduates looking to build a career in credit underwriting and risk analysis."
        detail = f'<div class="flin-careers"><h1 class="flc-detail__title">{title}</h1><a class="flc-btn" href="https://flin.co.id/detail-career/?job={uid}">Apply</a>{city}<div class="flc-detail__body">{desc}</div></div>'

        def read(index, body):
            c = Mock()
            c.for_feed.side_effect = [
                Body(200, {}, flin.BOARD, index),
                body if isinstance(body, FetchError) else Body(200, {}, url, body),
            ]
            result = flin.search(c)
            self.assertLessEqual(c.for_feed.call_count, 2)
            return result

        (j,), info = read(page, detail)
        self.assertEqual(
            (info["status"], j["experienceSignal"], j["category"]),
            ("ok", "graduate", "Risk & Kredit"),
        )
        self.assertNotIn("postedAt", j)
        self.assertNotIn("evidence", j)
        for index, body in [
            (page, detail.replace(uid, "wrong")),
            (page, detail.replace("Jakarta", "Bandung")),
            (page, detail.replace(title, "Risk Analyst")),
            (page.replace(path, "https://elsewhere.example" + path), detail),
        ]:
            rows, info = read(index, body)
            self.assertEqual((rows, info["status"]), ([], "parse_error"))
        for msg in [
            "We are no longer accepting applications.",
            "Application deadline: 1 January 2021",
            "Minimum 4 years of experience.",
        ]:
            self.assertFalse(read(page, detail.replace(desc, desc + " " + msg))[0])
        rows, info = read(page, FetchError("blocked", 403))
        self.assertEqual((rows, info["status"]), ([], "blocked"))


class SectorRotation(TestCase):
    def test_nationwide_and_city_searches(self):
        from radar import indonesia

        terms = set()
        for i in range(4):
            batch = jooble.searches(i)
            self.assertEqual(len(set(batch)), 8)
            self.assertIn(("actuarial", "Indonesia"), jooble.searches(0))
            self.assertTrue(
                all(
                    city == "Indonesia"
                    for keyword, city in batch
                    if keyword.startswith("actuar")
                )
            )
            with patch.object(indonesia, "Published") as api:
                api.return_value.read.return_value = {"lowongan": []}
                _, status = indonesia.search(indonesia.LOKR, i)
                queries = [
                    call.kwargs["kata_kunci"]
                    for call in api.return_value.read.call_args_list
                ]
                self.assertEqual(
                    (len(set(queries)), status["completedQueries"]), (24, 24)
                )
                self.assertEqual(
                    queries[:3], ["actuarial", "actuarial pricing", "graduate program"]
                )
                terms.update(queries)
        self.assertTrue(
            {
                "actuarial analyst",
                "reserving",
                "valuation",
                "modelling",
                "actuarial pricing",
                "reinsurance",
                "graduate development",
            }.issubset(terms)
        )


class CrossPost(TestCase):
    def test_verified_parent_and_dated_subsidiary_ad_are_one_discovery(self):
        from radar.core import merge, now, today
        from sync_jobs import coverage

        detail = dict(
            source="Lokr",
            company="Prudential Indonesia",
            title="Actuarial Modelling Intern",
            location="Jakarta",
            url="https://lokr.id/job-opening/example",
            verification="verified",
            postedAt=today().isoformat(),
            experienceSignal="title_only",
        )
        index = {
            **detail,
            "source": "Freehire",
            "company": "Prudential Syariah",
            "publisher": "workday",
            "publisherSeen": today().isoformat(),
            "verification": "snippet",
            "url": "https://freehire.me/jobs/example",
            "experienceSignal": "graduate",
        }
        for rows in ([detail, index], [index, detail]):
            info = [{"source": r["source"], "status": "ok"} for r in rows]
            result = coverage(rows, info, [])
            self.assertEqual(
                (result["activeUrls"], result["estimatedUnique"], result["overlap"]),
                (2, 1, 1),
            )
            self.assertEqual(result["graduateSignals"], 0)
            self.assertEqual([s["exclusive"] for s in info], [0, 0])
            self.assertEqual(coverage(rows[:1], [], rows[1:])["newGroups"], 0)
            saved = merge(rows[:1], rows[1:], now())
            self.assertEqual([r["url"] for r in saved], [r["url"] for r in rows])
        for edit in (
            dict(publisher="linkedin"),
            dict(location="Bandung"),
            dict(title="Actuarial Pricing Intern"),
            dict(postedAt=(today() - timedelta(days=1)).isoformat()),
        ):
            self.assertEqual(
                coverage([{**index, **edit}, detail], [], [])["estimatedUnique"], 2
            )
