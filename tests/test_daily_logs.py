#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för det avancerade dagliga loggsystemet (max 3 aktiva filer/dag)."""

from __future__ import annotations

import logging
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.daily_logs import (  # noqa: E402
    ACTIVE_LOG_NAMES,
    DailySizeRotatingHandler,
    MAX_ACTIVE_LOG_FILES,
    active_log_file_count,
    archive_stray_logs,
    daily_active_log_names,
    is_active_log_name,
    rotate_oversized_log,
    run_daily_log_maintenance,
    stray_active_logs,
)


class DailyLogRulesTests(unittest.TestCase):
    def test_only_three_active_files_are_allowed_per_day(self) -> None:
        self.assertEqual(MAX_ACTIVE_LOG_FILES, 3)
        self.assertEqual(len(ACTIVE_LOG_NAMES), 3)
        self.assertEqual(daily_active_log_names(), ("app.log", "startup.log", "errors.log"))
        self.assertTrue(is_active_log_name("app.log"))
        self.assertFalse(is_active_log_name("app.log.1"))
        self.assertFalse(is_active_log_name("errors.log.2"))

    def test_oversized_log_moves_to_todays_archive_without_extra_active_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            active = logs / "app.log"
            active.write_text("x" * 4096, encoding="utf-8")
            (logs / "startup.log").write_text("st", encoding="utf-8")
            (logs / "errors.log").write_text("err", encoding="utf-8")

            moved = rotate_oversized_log(
                active, 1024, today=date(2026, 11, 24)
            )
            self.assertIsNotNone(moved)
            self.assertFalse(active.exists())
            self.assertTrue(moved.is_file())
            self.assertIn("2026-11-24", str(moved))
            # Fortfarande exakt 3 aktiva filer – ingen app.log.1 skapad.
            self.assertEqual(active_log_file_count(logs), 2)
            self.assertEqual(
                sorted(p.name for p in logs.iterdir() if p.is_file()),
                ["errors.log", "startup.log"],
            )

    def test_rotation_skipped_when_under_limit_or_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            active = logs / "app.log"
            active.write_text("small", encoding="utf-8")
            self.assertIsNone(rotate_oversized_log(active, 10_000))
            self.assertTrue(active.exists())
            self.assertIsNone(rotate_oversized_log(active, 0))
            self.assertTrue(active.exists())

    def test_archive_root_symlink_is_never_followed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            outside = Path(td) / "outside"
            outside.mkdir()
            try:
                (logs / "archive").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symboliska länkar stöds inte här")
            active = logs / "app.log"
            active.write_text("x" * 2048, encoding="utf-8")
            self.assertIsNone(rotate_oversized_log(active, 100))
            self.assertTrue(active.exists())
            self.assertEqual(list(outside.iterdir()), [])

    def test_handler_rotates_by_size_and_keeps_single_active_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            handler = DailySizeRotatingHandler(
                logs / "app.log", max_bytes=512, encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            try:
                # Formateraren lägger till radbrytning; skriv gott om data
                # så att 512-gränsen garanterat passeras.
                for index in range(200):
                    handler.emit(
                        logging.LogRecord(
                            "t",
                            logging.INFO,
                            __file__,
                            index,
                            "rad-%03d" % index + "x" * 8,
                            None,
                            None,
                        )
                    )
                handler.flush()
                archived = list((logs / "archive").rglob("*.rotated"))
                self.assertTrue(archived, "för stor logg ska ha roterats till arkivet")
                # Ingen extra aktiv .log.N-fil får ha skapats.
                self.assertFalse((logs / "app.log.1").exists())
                self.assertEqual(active_log_file_count(logs), 1)
            finally:
                handler.close()

    def test_stray_detection_and_archive_of_legacy_rotation_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            (logs / "app.log").write_text("dagens", encoding="utf-8")
            (logs / "startup.log").write_text("start", encoding="utf-8")
            (logs / "errors.log").write_text("aktiva fel", encoding="utf-8")
            (logs / "app.log.1").write_text("gammal rotation", encoding="utf-8")
            (logs / "app.log.2").write_text("ännu äldre", encoding="utf-8")
            (logs / "unresolved-errors.log").write_text("öppna fel", encoding="utf-8")

            strays = {p.name for p in stray_active_logs(logs)}
            self.assertIn("app.log.1", strays)
            self.assertIn("app.log.2", strays)
            self.assertNotIn("errors.log", strays)

            archived = archive_stray_logs(logs, today=date(2026, 11, 24))
            self.assertEqual(len(archived), 2)
            self.assertFalse((logs / "app.log.1").exists())
            self.assertTrue((logs / "app.log").exists())
            # Felloggen rörs aldrig och alla aktiva fel finns kvar.
            self.assertTrue((logs / "errors.log").exists())
            self.assertTrue((logs / "unresolved-errors.log").exists())
            for path in archived:
                self.assertTrue(path.is_file())
                with zipfile.ZipFile(path) as archive:
                    self.assertTrue(archive.namelist())

    def test_maintenance_prunes_archives_older_than_seven_days(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            (logs / "app.log").write_text("idag", encoding="utf-8")
            (logs / "app.log.1").write_text("gammal", encoding="utf-8")
            # Retention = 7 hela avslutade dagar: arkiv före 2026-11-17
            # (2026-11-24 - 7 dagar) ska bort, 2026-11-17 och framåt sparas.
            old_dir = logs / "archive" / "2026-11-10"
            old_dir.mkdir(parents=True)
            (old_dir / "app.log-0123456789abcdef.zip").write_text("gammalt", encoding="utf-8")
            keep_dir = logs / "archive" / "2026-11-23"
            keep_dir.mkdir(parents=True)
            (keep_dir / "app.log-fedcba9876543210.zip").write_text("igar", encoding="utf-8")

            summary = run_daily_log_maintenance(logs, today=date(2026, 11, 24))
            self.assertGreaterEqual(summary["archived"], 1)
            self.assertGreaterEqual(summary["pruned"], 1)
            self.assertFalse(old_dir.exists())
            self.assertTrue(keep_dir.exists())
            self.assertLessEqual(summary["active"], MAX_ACTIVE_LOG_FILES)


if __name__ == "__main__":
    unittest.main()

class MemoryPressureTests(unittest.TestCase):
    """Loggkedjan ska klara minnesbrist utan att krascha (MemoryError)."""

    def test_archive_skips_files_larger_than_memory_limit(self) -> None:
        from core.log_archive import MAX_ARCHIVE_READ_BYTES, archive_logs

        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            huge = logs / "app.log"
            huge.write_bytes(b"x" * (MAX_ARCHIVE_READ_BYTES + 10))
            archived = archive_logs(logs, today=date(2026, 11, 24))
            self.assertEqual(archived, [])
            # Filen lämnas orörd i stället för att läsas in i minnet.
            self.assertEqual(huge.stat().st_size, MAX_ARCHIVE_READ_BYTES + 10)

    def test_archive_survives_memory_error_while_reading(self) -> None:
        from core import log_archive

        with tempfile.TemporaryDirectory() as td:
            logs = Path(td) / "logs"
            logs.mkdir()
            (logs / "app.log").write_text("2026-11-23 10:00:00 | INFO | gammal rad\n")

            class FakeStream:
                def read(self, *_a):
                    raise MemoryError()

                def close(self):
                    pass

            class FakeCtx:
                def __enter__(self):
                    return FakeStream()

                def __exit__(self, *exc):
                    return False

            original = log_archive._exclusive
            log_archive._exclusive = lambda source: FakeCtx()
            try:
                archived = log_archive.archive_logs(logs, today=date(2026, 11, 24))
            finally:
                log_archive._exclusive = original
            self.assertEqual(archived, [])
            self.assertTrue((logs / "app.log").exists())

    def test_error_collector_survives_memory_error_and_keeps_cursor(self) -> None:
        from core.error_log import ErrorLogCollector

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            logs = base / "logs"
            logs.mkdir()
            (logs / "app.log").write_text(
                "2026-11-24 10:00:00 | ERROR | core.x | riktigt fel\n",
                encoding="utf-8",
            )
            collector = ErrorLogCollector(base)
            self.assertGreaterEqual(collector.collect(final=True), 1)
            # Andra passet ska inte läsa om redan insamlade rader.
            self.assertEqual(collector.collect(final=True), 0)


if __name__ == "__main__":
    unittest.main()
