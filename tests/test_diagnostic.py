"""No network, production credentials, or raw vacancy content in diagnostic tests."""

import contextlib
import io
import json
import runpy
import unittest
from unittest.mock import patch


class Diagnostic(unittest.TestCase):
    def test_paused_hosts_and_aggregates_only(self):
        rows = [{
            "title": "PRIVATE-MARKER", "company": "Example",
            "url": "https://example.com/private-marker", "source": "Example",
            "category": "Aktuaria", "experienceSignal": "graduate",
            "evidence": "private content", "verification": "verified",
        }]
        output = io.StringIO()
        with (
            patch("sync_jobs.gather", return_value=[(rows, {"source": "Example", "status": "ok", "found": 1, "unsafe": "private content"})]) as gather,
            patch("sys.argv", ["measure-coverage.py"]),
            contextlib.redirect_stdout(output),
        ):
            runpy.run_path("scripts/measure-coverage.py", run_name="__main__")
        old, count, prior, feeds_only = gather.call_args.args
        self.assertEqual((old, count, feeds_only), ([], 0, False))
        self.assertEqual(set(prior), {"LinkedIn", "JobStreet", "Kalibrr", "YubHub", "Glints", "Jobs Every Hour"})
        self.assertFalse(gather.call_args.kwargs)
        self.assertNotIn("PRIVATE-MARKER", output.getvalue())
        self.assertNotIn("private content", output.getvalue())
        self.assertNotIn("example.com", output.getvalue())
        report = json.loads(output.getvalue().removeprefix("DIAGNOSTIC "))
        self.assertEqual(report["coverage"]["graduateSignals"], 1)
        self.assertEqual(report["coverage"]["categoryExperience"],{"Aktuaria":{"graduate":1}})

    def test_explicit_include_and_skip(self):
        with (
            patch("sync_jobs.gather", return_value=[([], {"source": "Example", "status": "ok", "found": 0})]) as gather,
            patch("sys.argv", ["measure-coverage.py", "--include-paused", "Kalibrr", "--skip", "Glints"]),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            runpy.run_path("scripts/measure-coverage.py", run_name="__main__")
        prior = gather.call_args.args[2]
        self.assertNotIn("Kalibrr", prior)
        self.assertIn("Glints", prior)
        self.assertIn("JobStreet", prior)


if __name__ == "__main__":
    unittest.main()
