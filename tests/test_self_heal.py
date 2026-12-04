#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Självläkningen ska laga trasig miljö tyst – och aldrig kasta vidare fel."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from core.self_heal import (
    MAX_UPDATE_CACHE_DAYS,
    clean_update_cache,
    ensure_directories,
    ensure_log_files,
    ensure_settings_file,
    ensure_writable,
    self_check,
    SelfHealReport,
)


class SelfHealTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    # ── kataloger & rättigheter ────────────────────────────────────────
    def test_missing_directories_are_recreated(self) -> None:
        report = SelfHealReport()
        ensure_directories(self.base, report)
        for name in ("logs", ".data", "Mallar"):
            self.assertTrue((self.base / name).is_dir(), name)
        self.assertTrue(any("skapade" in item for item in report.repaired))
        self.assertTrue(report.healthy)

    def test_writable_check_reports_problem_instead_of_raising(self) -> None:
        report = SelfHealReport()
        ensure_writable(self.base / "finns-inte", report)
        self.assertFalse(report.healthy)
        self.assertTrue(any("inte skrivbar" in p for p in report.problems))

    # ── inställningsfilen ──────────────────────────────────────────────
    def test_missing_settings_file_is_created_with_defaults(self) -> None:
        report = SelfHealReport()
        ensure_settings_file(self.base, report, defaults={"language": "sv"})
        data = json.loads((self.base / "email_settings.json").read_text(encoding="utf-8"))
        self.assertEqual(data["language"], "sv")
        self.assertTrue(report.repaired)

    def test_corrupt_settings_file_is_backed_up_not_lost(self) -> None:
        path = self.base / "email_settings.json"
        path.write_text("{ trasig json", encoding="utf-8")
        report = SelfHealReport()
        ensure_settings_file(self.base, report, defaults={"language": "sv"})

        repaired = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(repaired["language"], "sv")
        backups = list(self.base.glob("email_settings.json.broken-*"))
        self.assertEqual(len(backups), 1)
        self.assertIn("trasig json", backups[0].read_text(encoding="utf-8"))
        self.assertTrue(any("återställde" in item for item in report.repaired))

    def test_settings_file_with_non_dict_json_is_replaced(self) -> None:
        path = self.base / "email_settings.json"
        path.write_text("[1, 2, 3]", encoding="utf-8")
        report = SelfHealReport()
        ensure_settings_file(self.base, report, defaults={"ok": True})
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"ok": True})

    def test_valid_settings_file_is_untouched(self) -> None:
        path = self.base / "email_settings.json"
        path.write_text('{"language": "en"}', encoding="utf-8")
        before = path.stat().st_mtime_ns
        report = SelfHealReport()
        ensure_settings_file(self.base, report, defaults={"language": "sv"})
        self.assertEqual(path.stat().st_mtime_ns, before)
        self.assertEqual(report.repaired, [])

    # ── loggar & cache ────────────────────────────────────────────────
    def test_log_files_are_created(self) -> None:
        report = SelfHealReport()
        ensure_log_files(self.base, report)
        self.assertTrue((self.base / "logs" / "app.log").is_file())
        self.assertTrue((self.base / "logs" / "errors.log").is_file())

    def test_update_cache_removes_partials_and_old_files(self) -> None:
        cache = self.base / ".data" / "update_cache"
        cache.mkdir(parents=True)
        partial = cache / "halv.zip.part"
        partial.write_bytes(b"x" * 100)
        old = cache / "gammal.zip"
        old.write_bytes(b"y" * 100)
        old_stamp = time.time() - (MAX_UPDATE_CACHE_DAYS + 1) * 86400
        os.utime(old, (old_stamp, old_stamp))
        fresh = cache / "farsk.zip"
        fresh.write_bytes(b"z" * 10)

        report = SelfHealReport()
        clean_update_cache(self.base, report)

        self.assertFalse(partial.exists())
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(any("städade" in item for item in report.repaired))

    def test_update_cache_is_capped(self) -> None:
        from core import self_heal

        cache = self.base / ".data" / "update_cache"
        cache.mkdir(parents=True)
        for index in range(3):
            path = cache / f"stor{index}.zip"
            path.write_bytes(b"0" * 400)
            stamp = time.time() - index * 3600
            os.utime(path, (stamp, stamp))

        original = self_heal.MAX_CACHE_BYTES
        self_heal.MAX_CACHE_BYTES = 900  # rymmer bara två av tre
        try:
            report = SelfHealReport()
            clean_update_cache(self.base, report)
        finally:
            self_heal.MAX_CACHE_BYTES = original

        remaining = sorted(p.name for p in cache.glob("*.zip"))
        self.assertEqual(len(remaining), 2)
        # Äldsta filen ska vara borttagen först.
        self.assertNotIn("stor2.zip", remaining)

    # ── hela kontrollen ───────────────────────────────────────────────
    def test_full_self_check_repairs_and_never_raises(self) -> None:
        (self.base / "email_settings.json").write_text("trasig", encoding="utf-8")
        report = self_check(self.base, defaults={"language": "sv"})
        self.assertIsInstance(report, SelfHealReport)
        self.assertTrue((self.base / "logs").is_dir())
        self.assertTrue((self.base / ".data").is_dir())
        self.assertTrue(json.loads((self.base / "email_settings.json").read_text(encoding="utf-8")))

    def test_self_check_second_run_is_stable(self) -> None:
        first = self_check(self.base)
        second = self_check(self.base)
        self.assertTrue(first.repaired)
        # Andra körningen ska inte behöva laga något igen (idempotent).
        self.assertEqual(
            [item for item in second.repaired if "skapade" in item or "återskapade" in item],
            [],
        )
        self.assertEqual(first.problems, second.problems)

    def test_summary_is_human_readable(self) -> None:
        report = SelfHealReport()
        self.assertIn("allt är helt", report.summary())
        report.repaired.append("skapade logs/")
        self.assertIn("lagade 1", report.summary())


class ExampleTemplateTests(unittest.TestCase):
    """Mallmappen ska aldrig stå tom – men aldrig heller skrivas över."""

    def test_missing_example_template_is_recreated(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            report = self_check(base)
            target = base / "Mallar" / "Exempel – Offertförfrågan Bilglas.txt"
            self.assertTrue(target.is_file())
            self.assertTrue(any("exempelmall" in item for item in report.repaired))

    def test_existing_user_templates_are_left_alone(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "Mallar").mkdir()
            mine = base / "Mallar" / "Min egen mall.txt"
            mine.write_text("Egen text ::modell::", encoding="utf-8")
            report = self_check(base)
            self.assertEqual(mine.read_text(encoding="utf-8"), "Egen text ::modell::")
            self.assertFalse(
                any("exempelmall" in item for item in report.repaired),
                "en befintlig mall ska räcka",
            )


if __name__ == "__main__":
    unittest.main()
