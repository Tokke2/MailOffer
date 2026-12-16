#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F66) Startkedjan måste alltid ha minst en väg tillbaka.

"100 % fungerande automatisk omstart" betyder i praktiken: efter en
uppdatering ska appen starta om av sig själv, och om *det* misslyckas ska
övervakaren starta den. Förutsättningen är att minst en startväg finns kvar på
disken. Den kontrollen görs nu vid varje start och före varje omstart, och
resultatet hamnar i ``logs/startup.log`` – annars syns ett trasigt paket först
nästa gång datorn startas om.

Testerna är rena filsystemstester; ingen process startas.
"""
from __future__ import annotations

import logging
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import relaunch  # noqa: E402


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# finns\n", encoding="utf-8")
    return path


class LaunchChainReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_complete_install_reports_a_working_chain(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        _touch(self.base / relaunch.LAUNCHER_NAME)
        _touch(self.base / relaunch.WATCHDOG_SCRIPT)
        report = relaunch.launch_chain_report(
            self.base, platform_name="win32", pythonw=""
        )
        self.assertTrue(report["ok"])
        self.assertTrue(report["script_exists"])
        self.assertTrue(report["launcher_exists"])
        self.assertTrue(report["watchdog_exists"])
        self.assertTrue(report["candidates"])
        self.assertIn("vbs=ja", report["summary"])
        self.assertIn("övervakare=ja", report["summary"])

    def test_vbs_launcher_is_preferred_when_it_exists(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        _touch(self.base / relaunch.LAUNCHER_NAME)
        report = relaunch.launch_chain_report(
            self.base, platform_name="win32", pythonw=""
        )
        first = " ".join(report["candidates"][0])
        self.assertIn("wscript", first.lower())
        self.assertIn(relaunch.LAUNCHER_NAME, first)

    def test_missing_script_is_reported_as_broken_chain(self) -> None:
        report = relaunch.launch_chain_report(
            self.base, platform_name="win32", pythonw=""
        )
        self.assertFalse(report["ok"])
        self.assertFalse(report["script_exists"])
        self.assertIn("skript=nej", report["summary"])

    def test_linux_chain_uses_script_path(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        report = relaunch.launch_chain_report(
            self.base, platform_name="linux", pythonw=None
        )
        self.assertTrue(report["ok"])
        self.assertTrue(any(str(self.base / relaunch.SCRIPT_NAME) in " ".join(c)
                            for c in report["candidates"]))

    def test_report_does_not_need_pythonw_on_posix(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        report = relaunch.launch_chain_report(
            self.base, platform_name="linux", pythonw=None
        )
        self.assertFalse(report["pythonw_exists"])

    def test_broken_base_path_does_not_raise(self) -> None:
        report = relaunch.launch_chain_report(
            Path(self.base) / "finns-inte" / "djupare", platform_name="win32"
        )
        self.assertFalse(report["ok"])
        self.assertFalse(report["script_exists"])
        self.assertTrue(report["summary"])


class LaunchChainLoggingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.logger = logging.getLogger("test.launch_chain")
        self.logger.setLevel(logging.DEBUG)
        self.records: list[logging.LogRecord] = []
        handler = logging.Handler()
        handler.emit = self.records.append  # type: ignore[assignment]
        self.logger.addHandler(handler)
        self.addCleanup(self.logger.removeHandler, handler)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _startup_log(self) -> str:
        """Läs startup.log oavsett om den skrivits som UTF-16 eller UTF-8."""
        path = self.base / "logs" / "startup.log"
        if not path.is_file():
            return ""
        raw = path.read_bytes()
        for encoding in ("utf-16", "utf-8"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")

    def test_chain_is_written_to_startup_log(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        report = relaunch.log_launch_chain(
            self.base, self.logger, reason="start", platform_name="linux", pythonw=None
        )
        self.assertTrue(report["ok"])
        text = self._startup_log()
        self.assertIn("STARTKEDJA (start)", text)
        self.assertIn("startvägar=", text)

    def test_failure_is_written_loudly(self) -> None:
        report = relaunch.log_launch_chain(
            self.base, self.logger, reason="omstart", platform_name="win32", pythonw=""
        )
        self.assertFalse(report["ok"])
        text = self._startup_log()
        self.assertIn("INGEN STARTVÄG FUNGERAR", text)
        self.assertTrue(any(r.levelno >= logging.ERROR for r in self.records))

    def test_logging_never_raises_on_bad_base(self) -> None:
        report = relaunch.log_launch_chain(
            Path(self.base) / ("x" * 300), self.logger, reason="test"
        )
        self.assertIn("ok", report)

    def test_logger_is_optional(self) -> None:
        _touch(self.base / relaunch.SCRIPT_NAME)
        report = relaunch.log_launch_chain(self.base, None, platform_name="linux")
        self.assertTrue(report["ok"])


class WiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.main = (root / "main.pyw").read_text(encoding="utf-8")
        cls.window = (root / "ui" / "main_window.py").read_text(encoding="utf-8")

    def test_startup_checks_the_chain(self) -> None:
        self.assertIn('reason="start"', self.main)
        self.assertIn("log_launch_chain", self.main)

    def test_relaunch_checks_the_chain_before_spawning(self) -> None:
        self.assertIn('reason="omstart"', self.main)
        self.assertLess(
            self.main.index('log_launch_chain('),
            self.main.index("spawn_replacement("),
            "kontrollen ska ske före spawn",
        )

    def test_ui_restart_checks_the_chain(self) -> None:
        self.assertIn('reason=f"omstart:{reason}"', self.window)


if __name__ == "__main__":
    unittest.main()
