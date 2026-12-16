#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F61) "Kopiera dagens loggar" – alla dagens rader, inget annat.

Testerna täcker det som annars går sönder tyst: att alla tre aktiva loggar
kommer med, att rader från tidigare dygn filtreras bort (även ur errors.log,
som samlar öppna fel över flera dagar), att dagens roterade rader följer med
medan äldre arkivdagar lämnas utanför, att UTF-16 och CRLF från
Windows-startkedjan blir läsbar text och att den maskerade varianten
verkligen tar bort e-postadresserna.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import log_copy  # noqa: E402
from core.version import BUILD_ID  # noqa: E402

TODAY = date(2026, 11, 24)
YESTERDAY = date(2026, 11, 23)
LAST_WEEK = date(2026, 11, 17)
STAMP = datetime(2026, 11, 24, 14, 7)


def _write(path: Path, text: str, encoding: str = "utf-8") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)
    return path


def _dump(base: Path, **kwargs):
    kwargs.setdefault("today", TODAY)
    kwargs.setdefault("now", STAMP)
    return log_copy.build_dump(base, **kwargs)


class LogDumpTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.logs = self.base / "logs"
        _write(
            self.logs / "app.log",
            f"{TODAY.isoformat()} 10:00:00 | INFO | start\n"
            f"{TODAY.isoformat()} 10:01:00 | INFO | skickar\n"
            f"{YESTERDAY.isoformat()} 23:59:00 | INFO | gårdagens rad\n",
        )
        _write(
            self.logs / "errors.log",
            "OPEN ERRORS — active unfixed errors.\n"
            # Post som fortfarande inträffar idag – hör hemma i dagens logg.
            f"\n=== ID abc | source=app.log | first={LAST_WEEK} 09:00 | last={TODAY} 10:02 | count=2 ===\n"
            f"{TODAY.isoformat()} 10:02:00 | ERROR | något gick fel idag\n"
            # Post som inte setts sedan i förra veckan – hör inte hit.
            f"\n=== ID def | source=app.log | first={LAST_WEEK} 08:00 | last={LAST_WEEK} 08:05 | count=1 ===\n"
            f"{LAST_WEEK.isoformat()} 08:05:00 | ERROR | gammalt fel som inte återkommit\n",
        )
        (self.logs / "startup.log").write_bytes(
            f"{TODAY.isoformat()} 09:59:00 | Launcher started\r\n"
            f"{TODAY.isoformat()} 09:59:01 | Python ok\r\n".encode("utf-16-le")
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ── vad som ingår ─────────────────────────────────────────────
    def test_all_three_active_logs_are_included(self) -> None:
        dump = _dump(self.base)
        self.assertEqual([p.name for p in dump.files], ["app.log", "startup.log", "errors.log"])
        for name in ("app.log", "startup.log", "errors.log"):
            self.assertIn(f"FIL: logs/{name}", dump.text)
        self.assertIn("något gick fel idag", dump.text)
        self.assertIn(f"{TODAY.isoformat()} 10:00:00 | INFO | start", dump.text)

    def test_header_says_today_plus_open_errors(self) -> None:
        dump = _dump(self.base)
        self.assertIn("E-postofferten – loggtext för felsökning", dump.text)
        self.assertIn(
            f"Urval: dagens loggar ({TODAY.isoformat()}) samt alla kvarvarande, "
            "ej åtgärdade fel",
            dump.text,
        )
        self.assertIn(f"Bygg: {BUILD_ID}", dump.text)
        self.assertIn("Kopierat: 2026-11-24 14:07 (lokal tid)", dump.text)
        self.assertIn("Sekretess:", dump.text)
        self.assertIn("Filer (3)", dump.text)

    # ── bara idag ─────────────────────────────────────────────────
    def test_yesterdays_lines_are_dropped(self) -> None:
        dump = _dump(self.base)
        self.assertNotIn("gårdagens rad", dump.text)
        self.assertGreaterEqual(dump.dropped, 1)
        self.assertIn("från tidigare dagar är inte med", dump.text)

    def test_open_errors_are_all_included_regardless_of_age(self) -> None:
        """(#F66) Kvarvarande fel är åtgärdspunkter – även gamla sådana."""
        dump = _dump(self.base)
        self.assertIn("ID abc", dump.text)
        self.assertIn("ID def", dump.text)
        # Felet som bara setts förra veckan är fortfarande öppet och följer med.
        self.assertIn("gammalt fel som inte återkommit", dump.text)
        self.assertIn("[Alla 2 öppna fel är med", dump.text)
        self.assertEqual(dump.open_errors, 2)
        self.assertIn("2 öppna fel med (alla, oavsett datum)", dump.status_line())

    def test_keep_open_errors_false_falls_back_to_today_only(self) -> None:
        dump = _dump(self.base, keep_open_errors=False)
        self.assertIn("ID abc", dump.text)
        self.assertNotIn("ID def", dump.text)
        self.assertNotIn("gammalt fel som inte återkommit", dump.text)
        self.assertIn("post(er) från tidigare dagar", dump.text)
        self.assertEqual(dump.open_errors, 1)

    def test_error_log_without_open_errors_gets_a_clear_note(self) -> None:
        _write(self.logs / "errors.log", "OPEN ERRORS — active unfixed errors.\n")
        dump = _dump(self.base)
        self.assertIn("Inga öppna fel", dump.text)
        self.assertEqual(dump.open_errors, 0)
        self.assertNotIn("[Alla 0 öppna fel", dump.text)

    def test_summary_block_reports_scope(self) -> None:
        dump = _dump(self.base)
        self.assertIn("SAMMANFATTNING", dump.text)
        self.assertIn("Öppna, ej åtgärdade fel: 2", dump.text)
        self.assertIn("Åtgärdade fel rensas automatiskt ur errors.log", dump.text)

    def test_todays_rotated_segment_is_included(self) -> None:
        _write(
            self.logs / "archive" / TODAY.isoformat() / "app.log",
            f"{TODAY.isoformat()} 08:00:00 | INFO | roterad tidigare idag\n",
        )
        dump = _dump(self.base)
        self.assertIn("roterad tidigare idag", dump.text)
        self.assertEqual(len(dump.files), 4)

    def test_older_archive_days_are_never_included(self) -> None:
        _write(
            self.logs / "archive" / YESTERDAY.isoformat() / "app.log",
            f"{YESTERDAY.isoformat()} 12:00:00 | INFO | gammalt arkiv\n",
        )
        dump = _dump(self.base)
        self.assertNotIn("gammalt arkiv", dump.text)
        full = _dump(self.base, include_archive=True)
        self.assertIn("gammalt arkiv", full.text)

    def test_opt_out_keeps_everything(self) -> None:
        dump = _dump(self.base, today_only=False)
        self.assertIn("gårdagens rad", dump.text)
        self.assertIn("Urval: alla loggfiler på disken", dump.text)
        self.assertEqual(dump.dropped, 0)
        self.assertFalse(dump.today_only)

    def test_status_line_names_the_day(self) -> None:
        dump = _dump(self.base)
        line = dump.status_line()
        self.assertTrue(line.startswith("📋 Dagens loggtext"))
        self.assertIn(TODAY.isoformat(), line)
        self.assertIn("3 filer", line)
        self.assertIn("utanför urvalet", line)

    # ── robusthet ─────────────────────────────────────────────────
    def test_utf16_and_crlf_are_normalised(self) -> None:
        dump = _dump(self.base)
        self.assertIn("Launcher started", dump.text)
        self.assertNotIn("\x00", dump.text)
        self.assertNotIn("\r\n", dump.text)

    def test_missing_files_are_skipped_and_reported(self) -> None:
        (self.logs / "startup.log").unlink()
        dump = _dump(self.base)
        self.assertEqual([p.name for p in dump.files], ["app.log", "errors.log"])
        self.assertIn("startup.log", dump.missing)
        self.assertIn("app.log", dump.text)

    def test_missing_logs_directory_still_gives_text(self) -> None:
        empty = self.base / "tom"
        empty.mkdir()
        dump = _dump(empty)
        self.assertEqual(dump.files, ())
        self.assertIn("inga loggfiler hittades", dump.text)
        self.assertIn("inga loggfiler", dump.status_line())

    def test_huge_file_is_truncated_to_the_tail(self) -> None:
        big = self.logs / "app.log"
        big.write_text(
            f"{TODAY.isoformat()} 00:00:01 | INFO | FÖRSTA RADEN\n"
            + "".join(f"{TODAY.isoformat()} 00:00:02 | INFO | {'x' * 60}\n" for _ in range(40000))
            + f"{TODAY.isoformat()} 23:59:59 | INFO | SISTA RADEN\n",
            encoding="utf-8",
        )
        self.assertGreater(big.stat().st_size, log_copy.MAX_FILE_BYTES)
        dump = _dump(self.base)
        self.assertTrue(dump.truncated)
        self.assertIn("endast de sista", dump.text)
        self.assertIn("SISTA RADEN", dump.text)
        self.assertNotIn("FÖRSTA RADEN", dump.text)
        self.assertIn("avkortade", dump.status_line())

    def test_clipboard_text_stays_below_a_sane_size(self) -> None:
        for name in ("app.log", "startup.log", "errors.log"):
            (self.logs / name).write_text(
                "".join(f"{TODAY.isoformat()} 10:00:00 | INFO | rad {n}\n" for n in range(120)),
                encoding="utf-8",
            )
        dump = _dump(self.base)
        self.assertLess(dump.chars, 40000)

    def test_unreadable_file_does_not_break_the_dump(self) -> None:
        broken = self.logs / "errors.log"
        broken.unlink()
        broken.mkdir()  # en mapp där det ska vara en fil
        dump = _dump(self.base, files=[self.logs / "app.log", broken])
        self.assertIn("app.log", dump.text)
        self.assertIn("Kunde inte läsa", dump.text)


class RedactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.logs = self.base / "logs"
        _write(
            self.logs / "app.log",
            f"{TODAY.isoformat()} 10:00:00 | INFO | skickat till kund@example.se\n",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_redacted_dump_hides_local_part_but_keeps_domain(self) -> None:
        dump = _dump(self.base, redacted=True)
        self.assertNotIn("kund@example.se", dump.text)
        self.assertIn("***@example.se", dump.text)
        self.assertTrue(dump.redacted)
        self.assertIn("utan e-postadresser", dump.status_line())

    def test_raw_dump_keeps_addresses_for_local_troubleshooting(self) -> None:
        dump = _dump(self.base)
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

    def test_copy_button_is_scoped_to_today(self) -> None:
        self.assertIn('QPushButton("📋 Kopiera dagens loggar")', self.source)
        self.assertIn('copyAllLogsButton', self.source)
        self.assertIn("self.copy_all_logs", self.source)

    def test_redacted_variant_exists(self) -> None:
        self.assertIn('QPushButton("🔒 Dagens utan adresser")', self.source)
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
