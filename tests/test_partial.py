from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from radar import indonesia, jooble
from radar.boards import career_priority
from radar.core import key, match, now
from sync_jobs import collect_one


class RecoveryWindow(TestCase):
    def check(self, name, **fields):
        row = {
            "company": "Example",
            "title": "Credit Analyst",
            "url": "https://example.org/1",
        }
        prior = {"lastSuccess": "2025-10-10T12:00:00+00:00", "failures": 6}
        at = now()
        target = "jooble.search" if name == jooble.NAME else "collect_remote"
        info = {
            "status": "parse_error",
            "completedQueries": 8 if name == jooble.NAME else 24,
        }
        info.update(fields)
        with patch("sync_jobs." + target, return_value=([row], info)) as read:
            jobs, status = collect_one((name, None), [], 0, prior, at)
            self.assertEqual(jobs, [row])
            self.assertEqual(status["lastSuccess"], prior["lastSuccess"])
            retry = datetime.fromisoformat(status["retryAt"])
            earlier = (retry - timedelta(seconds=1)).isoformat()
            self.assertTrue(
                collect_one((name, None), [], 0, status, earlier)[1]["cooldown"]
            )
            self.assertEqual(read.call_count, 1)
            collect_one((name, None), [], 0, status, retry.isoformat())
            self.assertEqual(read.call_count, 2)
        return status, retry - datetime.fromisoformat(at)

    def test_complete_queries_with_bad_rows(self):
        for name in (jooble.NAME, indonesia.LOKR, indonesia.FUNGSI):
            status, delay = self.check(name)
            self.assertTrue(status["partial"])
            self.assertEqual(status["status"], "parse_error")
            self.assertEqual(delay, timedelta(hours=6))

    def test_no_shortcut_for_access_or_broken_query(self):
        for error in [
            {"status": "blocked", "http": 403},
            {"status": "rate_limited", "http": 429, "wait": 300000},
            {"status": "timeout"},
            {"completedQueries": 2},
            {"wait": 300000},
        ]:
            status, delay = self.check(jooble.NAME, **error)
            self.assertFalse(status.get("partial"))
            self.assertGreaterEqual(
                delay.total_seconds(), max(72 * 3600, error.get("wait", 0))
            )


class Reconciliation(TestCase):
    def test_finance_context_required(self):
        for title in ("Reconciliation Intern", "Magang Rekonsiliasi"):
            self.assertIsNotNone(indonesia.rank(title, "Example"))
            self.assertIsNotNone(career_priority(title))
            self.assertIsNone(match(title, "Inventory control", "Jakarta"))
            job = match(
                title,
                "Loan payments. Requirements Fresh graduate with a degree in Math",
                "Bandung",
            )
            self.assertEqual(
                (job["category"], job["experienceSignal"]), ("Perbankan", "graduate")
            )
            self.assertIsNone(
                match(title, "Bank operations. 3 years of experience", "Jakarta")
            )

    def test_graduate_division_vs_seniority(self):
        title = "SR&T - Amplify Program - Strategy, Risk & Transactions"
        text = "Eligibility:\u200b Recent graduates from 2023-2026 with less than 3 years of full-time work experience"
        self.assertEqual(career_priority(title), -1)
        job = match(title, text, "Jakarta")
        self.assertEqual(
            (job["category"], job["experienceSignal"]),
            ("Graduate Programs", "graduate"),
        )
        for bad in ("SR&T Senior Analyst", "Sr. Analyst", "SR&T Manager"):
            self.assertIsNone(match(bad, text, "Jakarta"))
            self.assertIsNone(career_priority(bad))
        for extra in ("Minimum 3 years of experience", "3 years of work experience"):
            self.assertIsNone(match(title, text + ". " + extra, "Jakarta"))

    def test_bank_program_alias_only_for_known_placements(self):
        for title, cities in [
            ("Credit Analyst Program", "Bandung Jakarta Medan Semarang Surabaya"),
            ("Management Development Program (MDP)", "Indonesia"),
            ("Wealth Management Program (WMP)", "Indonesia"),
        ]:
            listing = {
                "company": "PT Bank Central Asia Tbk",
                "source": "Kalibrr",
                "title": title,
                "location": "Jakarta",
            }
            direct = {**listing, "company": "BCA", "source": "BCA", "location": cities}
            self.assertEqual(key(listing), key(direct))
            self.assertNotEqual(key({**listing, "location": "Bali"}), key(direct))
            self.assertNotEqual(key({**listing, "title": title + " II"}), key(direct))

    def test_transaction_internship_is_not_credit_risk(self):
        title = "SR&T Intern, M&A Transaction Diligence"
        self.assertIsNotNone(career_priority(title))
        self.assertEqual(
            match(
                title,
                "Graduates who have completed an accredited university degree",
                "Jakarta",
            )["category"],
            "Consulting & Advisory",
        )
        self.assertIsNone(
            match("SR&T Administrator", "Fresh graduates welcome", "Jakarta")
        )

    def test_late_graduate_requirements_survive_long_introductions(self):
        from bs4 import BeautifulSoup
        from radar.boards import employer_job

        soup = BeautifulSoup(
            '<h1>Graduate Analyst</h1><span class="jobLocation">Jakarta</span>'
            '<a href="/apply/1">Apply</a><div class="jobdescription">'
            + "Introduction " * 350
            + "Eligibility: Recent graduates from 2023-2026 with less than 3 years of work experience. Mathematics.</div>",
            "html.parser",
        )
        row = employer_job("Deloitte", "https://example.org/job", soup)
        self.assertIn("Mathematics", row["evidence"])
        self.assertLessEqual(len(row["evidence"]), 3500)
        self.assertEqual(row["experienceSignal"], "graduate")
