#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F61) "Kopiera allt" – hela loggtexten till urklipp med ett klick.

Testerna täcker det som annars går sönder tyst: att alla tre aktiva loggar
kommer med, att UTF-16 och CRLF från Windows-startkedjan blir läsbar text,
att en enorm logg avkortas i stället för att fylla urklippet, att arkivet är
opt-in och att den maskerade varianten verkligen tar bort e-postadresserna.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import log_copy  # noqa: E402
from core.version import BUILD_ID  # noqa: E402

STAMP = datetime(2026, 11, 24, 14, 7)


def _write(path: Path, text: str, encoding: str = "utf-8") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)
    return path


class LogDumpTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.logs = self.base / "logs"
        _write(self.logs / "app.log", "2026-11-24 10:00:00 | INFO | start\n")
        _write(self.logs / "errors.log", "2026-11-24 10:01:00 | ERROR | något gick fel\n")
        (self.logs / "startup.log").write_bytes(
            "Launcher started\r\nPython ok\r\n".encode("utf-16-le")
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_all_three_active_logs_are_included(self) -> None:
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertEqual([p.name for p in dump.files], ["app.log", "startup.log", "errors.log"])
        for name in ("app.log", "startup.log", "errors.log"):
            self.assertIn(f"FIL: logs/{name}", dump.text)
        self.assertIn("något gick fel", dump.text)
        self.assertIn("2026-11-24 10:00:00 | INFO | start", dump.text)

    def test_header_has_context_needed_for_troubleshooting(self) -> None:
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertIn("E-postofferten – loggtext för felsökning", dump.text)
        self.assertIn(f"Bygg: {BUILD_ID}", dump.text)
        self.assertIn("Kopierat: 2026-11-24 14:07 (lokal tid)", dump.text)
        self.assertIn("Sekretess:", dump.text)
        self.assertIn("Filer (3)", dump.text)

    def test_utf16_and_crlf_are_normalised(self) -> None:
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertIn("Launcher started", dump.text)
        self.assertNotIn("\x00", dump.text)
        self.assertNotIn("\r\n", dump.text)

    def test_missing_files_are_skipped_and_reported(self) -> None:
        (self.logs / "startup.log").unlink()
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertEqual([p.name for p in dump.files], ["app.log", "errors.log"])
        self.assertIn("startup.log", dump.missing)
        self.assertIn("app.log", dump.text)

    def test_missing_logs_directory_still_gives_text(self) -> None:
        empty = self.base / "tom"
        empty.mkdir()
        dump = log_copy.build_dump(empty, now=STAMP)
        self.assertEqual(dump.files, ())
        self.assertIn("inga loggfiler hittades", dump.text)
        self.assertIn("inga loggfiler", dump.status_line())

    def test_status_line_is_never_empty(self) -> None:
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertTrue(dump.status_line().startswith("📋"))
        self.assertIn("3 filer", dump.status_line())
        self.assertIn(str(dump.chars), dump.status_line())

    def test_huge_file_is_truncated_to_the_tail(self) -> None:
        big = self.logs / "app.log"
        big.write_text("FÖRSTA RADEN\n" + ("x" * 79 + "\n") * 40000 + "SISTA RADEN\n", encoding="utf-8")
        self.assertGreater(big.stat().st_size, log_copy.MAX_FILE_BYTES)
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertTrue(dump.truncated)
        self.assertIn("endast de sista", dump.text)
        self.assertIn("SISTA RADEN", dump.text)
        self.assertNotIn("FÖRSTA RADEN", dump.text)
        self.assertIn("avkortade", dump.status_line())

    def test_clipboard_text_stays_below_a_sane_size(self) -> None:
        for name in ("app.log", "startup.log", "errors.log"):
            (self.logs / name).write_text("y" * 5000 + "\n", encoding="utf-8")
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertLess(dump.chars, 20000)

    def test_archive_is_opt_in(self) -> None:
        _write(self.logs / "archive" / "2026-11-20" / "app.log", "gammal rad\n")
        without = log_copy.build_dump(self.base, now=STAMP)
        self.assertNotIn("gammal rad", without.text)
        with_archive = log_copy.build_dump(self.base, include_archive=True, now=STAMP)
        self.assertIn("gammal rad", with_archive.text)

    def test_unreadable_file_does_not_break_the_dump(self) -> None:
        broken = self.logs / "errors.log"
        broken.unlink()
        broken.mkdir()  # en mapp där det ska vara en fil
        dump = log_copy.build_dump(self.base, now=STAMP, files=[self.logs / "app.log", broken])
        self.assertIn("app.log", dump.text)
        self.assertIn("Kunde inte läsa", dump.text)


class RedactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.logs = self.base / "logs"
        _write(
            self.logs / "app.log",
            "2026-11-24 10:00:00 | INFO | skickat till kund@example.se\n",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_redacted_dump_hides_local_part_but_keeps_domain(self) -> None:
        dump = log_copy.build_dump(self.base, redacted=True, now=STAMP)
        self.assertNotIn("kund@example.se", dump.text)
        self.assertIn("***@example.se", dump.text)
        self.assertTrue(dump.redacted)
        self.assertIn("utan e-postadresser", dump.status_line())

    def test_raw_dump_keeps_addresses_for_local_troubleshooting(self) -> None:
        dump = log_copy.build_dump(self.base, now=STAMP)
        self.assertIn("kund@example.se", dump.text)

    def test_redact_helper_is_idempotent(self) -> None:
        once = log_copy.redact_emails("a@example.se och b@example.com")
        twice = log_copy.redact_emails(once)
        self.assertEqual(once, twice)
        self.assertEqual(once, "***@example.se och ***@example.com")

    def test_redact_helper_handles_empty_text(self) -> None:
        self.assertEqual(log_copy.redact_emails(""), "")
        self.assertEqual(log_copy.redact_emails(None), "")  # type: ignore[arg-type]


class FormattingTests(unittest.TestCase):
    def test_format_bytes_uses_swedish_decimal_comma(self) -> None:
        self.assertEqual(log_copy.format_bytes(0), "0 B")
        self.assertEqual(log_copy.format_bytes(900), "900 B")
        self.assertEqual(log_copy.format_bytes(42300), "41,3 kB")
        self.assertEqual(log_copy.format_bytes(4404019), "4,2 MB")


class ButtonWiringTests(unittest.TestCase):
    """Knappen måste finnas i Loggar-fliken – Qt saknas i CI-sandlådan."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (Path(__file__).resolve().parents[1] / "ui" / "main_window.py").read_text(
            encoding="utf-8"
        )

    def test_copy_button_exists_in_the_log_tab(self) -> None:
        self.assertIn('QPushButton("📋 Kopiera allt")', self.source)
        self.assertIn('copyAllLogsButton', self.source)
        self.assertIn("self.copy_all_logs", self.source)

    def test_redacted_variant_exists(self) -> None:
        self.assertIn('QPushButton("🔒 Kopiera utan adresser")', self.source)
        self.assertIn("copy_all_logs(redact=True)", self.source)

    def test_handler_flushes_and_reports(self) -> None:
        self.assertIn("def copy_all_logs(self, *, redact: bool = False)", self.source)
        self.assertIn("flush_logging()", self.source)
        self.assertIn("dump.status_line()", self.source)
        self.assertIn("Loggtext kopierad till urklipp", self.source)

    def test_shortcut_is_scoped_to_the_log_tab(self) -> None:
        self.assertIn('QKeySequence("Ctrl+Shift+C")', self.source)
        self.assertIn("WidgetWithChildrenShortcut", self.source)

    def test_help_text_mentions_the_shortcut(self) -> None:
        i18n = (Path(__file__).resolve().parents[1] / "core" / "i18n.py").read_text(encoding="utf-8")
        self.assertEqual(i18n.count("Ctrl+Shift+C"), 2, "genvägen ska stå i både svensk och engelsk hjälp")


if __name__ == "__main__":
    unittest.main()
