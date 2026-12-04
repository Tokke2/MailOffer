#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regressionstester: felloggen ska alltid gå att öppna i appen.

Bakgrundsinsamlaren (``ErrorLogCollector``) håller låset ``logs/errors.lock``
under varje pass. När användaren klickade "Öppna samlad fellogg" i samma
ögonblick krockade UI-anropet med sin egen bakgrundstråd, fick ett
``BlockingIOError`` och appen svarade "Kunde inte öppna felloggen – kontrollera
skrivbehörighet och ledigt diskutrymme." Inget var fel på vare sig
behörigheter eller diskutrymme.

Dessa tester kräver ingen Qt: de bevisar att ``collect_errors`` returnerar en
läsbar sökväg även när låset är upptaget, när ``logs/`` saknas och när
katalogen inte går att skriva i.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.diagnostics import collect_errors  # noqa: E402
from core.error_log import ErrorLogCollector, _locked  # noqa: E402


def _write_app_log(base: Path, lines: int = 200) -> Path:
    logs = base / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    payload = "".join(
        f"2026-12-04 12:00:{i % 60:02d} | ERROR | core.test | Fel nummer {i}\n"
        for i in range(lines)
    )
    (logs / "app.log").write_text(payload, encoding="utf-8")
    return logs


class CollectedErrorLogAlwaysOpenableTests(unittest.TestCase):
    """`collect_errors` (UI-knappen) får aldrig kasta på grund av låset."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.base = Path(self._temp.name)

    def test_locked_error_log_still_returns_readable_path(self) -> None:
        logs = _write_app_log(self.base)
        collector = ErrorLogCollector(self.base, canonical_layout=True)
        collector.start()
        self.addCleanup(collector.stop)
        time.sleep(0.2)

        failures: list[tuple[str, str]] = []
        for _ in range(25):
            try:
                path = collect_errors(self.base)
                self.assertEqual(path.parent, logs)
                self.assertTrue(path.exists())
            except Exception as exc:  # pragma: no cover - felet vi förbjöd
                failures.append((type(exc).__name__, str(exc)))
            time.sleep(0.02)
        self.assertEqual(failures, [], "collect_errors fick inte kasta när låset var upptaget")

    def test_lock_held_by_other_thread_does_not_break_collection(self) -> None:
        logs = _write_app_log(self.base)
        held = threading.Event()
        release = threading.Event()

        def holder() -> None:
            with _locked(logs):
                held.set()
                release.wait(5)

        thread = threading.Thread(target=holder, daemon=True)
        thread.start()
        self.assertTrue(held.wait(5), "testlåset kunde inte tas")
        try:
            path = collect_errors(self.base)
            self.assertTrue(path.exists())
        finally:
            release.set()
            thread.join(timeout=5)

    def test_missing_logs_directory_is_created_and_openable(self) -> None:
        self.assertFalse((self.base / "logs").exists())
        path = collect_errors(self.base)
        self.assertTrue(path.exists(), "felloggen ska skapas även när logs/ saknas")
        self.assertEqual(path.parent, self.base / "logs")

    def test_unwritable_logs_directory_returns_existing_path(self) -> None:
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("kör som root/Windows – katalogbehörigheter kan inte testas")
        logs = self.base / "logs"
        logs.mkdir()
        (logs / "errors.log").write_text("OPEN ERRORS\n", encoding="utf-8")
        os.chmod(logs, 0o555)
        self.addCleanup(os.chmod, logs, 0o755)
        path = collect_errors(self.base)
        self.assertEqual(path, logs / "errors.log")

    def test_missing_errors_file_is_created_by_touch_fallback(self) -> None:
        logs = self.base / "logs"
        logs.mkdir()
        collector = ErrorLogCollector(self.base, canonical_layout=True)
        collector.path.unlink(missing_ok=True)
        path = collect_errors(self.base)
        self.assertTrue(path.exists())


class CollectorLockContractTests(unittest.TestCase):
    """Låset ska vara ett skydd – inte en dörr som slår igen för användaren."""

    def test_lock_file_is_created_in_logs_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with _locked(directory):
                pass
            self.assertTrue((directory / "errors.lock").exists())


if __name__ == "__main__":
    unittest.main()
