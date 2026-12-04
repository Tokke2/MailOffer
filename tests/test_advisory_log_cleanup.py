#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BUILD 2026102375 – rådgivande sändningskontroller hör inte i felloggen.

Användaren ska aldrig behöva städa ``errors.log`` manuellt. Rådgivande
SEND_CHECK-rader (t.ex. ``signature_not_configured`` eller ofullständig DNS)
är konfigurationsinformation, inte driftfel, och ska:
* aldrig registreras som öppna fel,
* automatiskt arkiveras och tas bort om en äldre version redan lagt dem där,
* aldrig tränga undan riktiga fel (ERROR/Traceback) i samma post.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.error_log import is_advisory, is_error, is_test_fixture
from core.open_errors import open_issues, purge_advisory_issues, record_error

ADVISORY_LINES = (
    "2026-12-03 13:47:03 | WARNING  | core.send_diagnostics     | "
    "SEND_CHECK signature_not_configured",
    "2026-12-03 13:47:03 | WARNING  | core.send_diagnostics     | "
    "SEND_CHECK DNS incomplete; use domain diagnostics and provider settings",
)

REAL_ERROR_LINES = (
    "2026-12-03 13:47:03 | ERROR    | core.email_sender | SMTP 535 auth failed",
    'Traceback (most recent call last):\n  File "x.py", line 1\nRuntimeError: boom',
)


class AdvisoryClassificationTests(unittest.TestCase):
    def test_send_check_advisories_are_not_errors(self) -> None:
        for line in ADVISORY_LINES:
            with self.subTest(line=line[:40]):
                self.assertTrue(is_advisory(line))
                self.assertFalse(is_error(line, "app.log"))

    def test_real_errors_are_still_errors(self) -> None:
        for line in REAL_ERROR_LINES:
            with self.subTest(line=line[:40]):
                self.assertFalse(is_advisory(line))
                self.assertTrue(is_error(line, "app.log"))

    def test_crash_in_same_record_wins_over_advisory(self) -> None:
        record = ADVISORY_LINES[0] + (
            "\nTraceback (most recent call last):\n  File \"x.py\", line 3\n"
            "RuntimeError: nedfall"
        )
        self.assertFalse(is_advisory(record))
        self.assertTrue(is_error(record, "app.log"))


class TestFixtureNoiseTests(unittest.TestCase):
    def test_simulated_test_failures_never_become_logged_errors(self) -> None:
        traceback = (
            "Traceback (most recent call last):\n"
            '  File "/home/runner/work/MailOffer/MailOffer/tests/test_github_update.py", '
            "line 688, in fail_on_z\n"
            "    raise PermissionError('filen är låst')\n"
            "PermissionError: filen är låst"
        )
        self.assertTrue(is_test_fixture(traceback))
        self.assertFalse(is_error(traceback, "app.log"))

    def test_real_locked_file_error_is_still_an_error(self) -> None:
        real = "2026-12-03 10:00:00 | ERROR | core.app_update | PermissionError: filen är låst"
        self.assertFalse(is_test_fixture(real))
        self.assertTrue(is_error(real, "app.log"))


class AdvisoryCleanupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.logs = Path(self._tmp.name) / "logs"
        self.addCleanup(self._tmp.cleanup)

    def test_purge_removes_only_advisories_and_archives_them(self) -> None:
        for line in ADVISORY_LINES:
            record_error(self.logs, "app.log", line)
        record_error(self.logs, "app.log", REAL_ERROR_LINES[0])
        self.assertEqual(len(open_issues(self.logs)), 3)

        removed = purge_advisory_issues(self.logs)

        self.assertEqual(len(removed), 2)
        remaining = open_issues(self.logs)
        self.assertEqual(len(remaining), 1)
        self.assertIn("SMTP 535", remaining[0][2])
        combined = (self.logs / "errors.log").read_text(encoding="utf-8")
        self.assertNotIn("SEND_CHECK", combined)
        self.assertIn("SMTP 535", combined)
        archived = list((self.logs / "archive").rglob("resolved-errors.log*"))
        self.assertTrue(archived, "Rådgivningarna ska arkiveras, inte raderas spårlöst")

    def test_purge_is_idempotent(self) -> None:
        record_error(self.logs, "app.log", ADVISORY_LINES[1])
        self.assertEqual(len(purge_advisory_issues(self.logs)), 1)
        self.assertEqual(purge_advisory_issues(self.logs), [])

    def test_reimport_does_not_reopen_purged_advisories(self) -> None:
        record_error(self.logs, "app.log", ADVISORY_LINES[0])
        purge_advisory_issues(self.logs)
        # En ny insamling över samma loggfil får inte återuppstå som fel.
        from core.error_log import ErrorLogCollector

        collector = ErrorLogCollector(self.logs)
        source = self.logs / "app.log"
        source.write_text(ADVISORY_LINES[0] + "\n", encoding="utf-8")
        try:
            collector.collect()
        except Exception:
            pass
        self.assertEqual([row for row in open_issues(self.logs) if is_advisory(row[2])], [])


if __name__ == "__main__":
    unittest.main()
