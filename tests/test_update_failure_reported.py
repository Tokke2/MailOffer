#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för två fel som syntes i samma skärmbild.

**Fel 1 – uppdateringen rullades tillbaka i onödan.** Meddelandet löd
"Uppdateringen rörde användardata och återställdes: logs/errors…". Orsaken:
appen loggar medan uppdateringen kopierar filer, ``logs/errors.log`` växer,
och jämförelsen före/efter trodde att *uppdateringen* hade rört användardata.
Hela den korrekta installationen rullades då tillbaka.

**Fel 2 – feltexten klipptes mitt i ett ord.** Felet visades i en
``QMessageBox`` som inte växer med innehållet, så raden blev
"logg/errorsställd" och gick varken att läsa eller kopiera.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.user_data_guard import (  # noqa: E402
    NOISY_PREFIXES,
    NOISY_SUFFIXES,
    changed_paths,
    is_noisy_path,
)

DIALOGS = ROOT / "ui" / "dialogs.py"
MAIN = ROOT / "ui" / "main_window.py"
I18N = ROOT / "core" / "i18n.py"

try:
    from PyQt6.QtWidgets import QApplication, QPlainTextEdit

    from ui.dialogs import UpdateFailureDialog

    HAS_QT = True
except Exception:  # pragma: no cover - miljö utan Qt
    HAS_QT = False


class NoisyPathTests(unittest.TestCase):
    """Loggning får aldrig se ut som att uppdateringen rörde användardata."""

    def test_log_change_alone_is_not_user_data(self) -> None:
        """Detta var hela buggen: en växande logg rullade tillbaka allt."""
        before = {"logs/errors.log": (100, 1)}
        after = {"logs/errors.log": (140, 2)}
        self.assertEqual(changed_paths(before, after), [])

    def test_real_user_data_change_is_still_detected(self) -> None:
        """Skyddet får inte bli för trubbigt – riktig data ska fortfarande larma."""
        for path in ("email_settings.json", "Mallar/offert.docx", ".data/sent_history.json"):
            with self.subTest(path=path):
                self.assertEqual(
                    changed_paths({path: (10, 1)}, {path: (20, 2)}),
                    [path],
                )

    def test_mixed_changes_report_only_real_data(self) -> None:
        before = {
            "logs/errors.log": (10, 1),
            "Mallar/a.docx": (5, 2),
            ".data/sent_history.json": (4, 3),
        }
        after = {
            "logs/errors.log": (99, 9),
            "Mallar/a.docx": (5, 2),
            ".data/sent_history.json": (7, 8),
        }
        self.assertEqual(changed_paths(before, after), [".data/sent_history.json"])

    def test_unchanged_files_are_never_reported(self) -> None:
        same = {"Mallar/a.docx": (5, 2), "email_settings.json": (9, 3)}
        self.assertEqual(changed_paths(same, dict(same)), [])

    def test_lock_and_temp_files_are_noise(self) -> None:
        for path in (
            "logs/errors.lock",
            ".data/errors.lock",
            ".data/pre_update_backups/pre-update-1.zip",
            "logs/archive/2026-11-20.log",
        ):
            with self.subTest(path=path):
                self.assertTrue(is_noisy_path(path))

    def test_ordinary_documents_are_not_noise(self) -> None:
        for path in ("Mallar/offert.docx", "email_settings.json", "adresslistor/contacts.json"):
            with self.subTest(path=path):
                self.assertFalse(is_noisy_path(path))

    def test_windows_separators_are_handled(self) -> None:
        self.assertTrue(is_noisy_path("logs\\errors.log"))

    def test_noise_rules_are_documented(self) -> None:
        self.assertIn("logs/", NOISY_PREFIXES)
        self.assertIn(".log", NOISY_SUFFIXES)


class FailureDialogSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dialogs_src = DIALOGS.read_text(encoding="utf-8")
        cls.main_src = MAIN.read_text(encoding="utf-8")
        cls.i18n_src = I18N.read_text(encoding="utf-8")

    def test_dialog_class_exists(self) -> None:
        self.assertIn("class UpdateFailureDialog(QDialog)", self.dialogs_src)

    def test_details_are_scrollable_and_copyable(self) -> None:
        start = self.dialogs_src.index("class UpdateFailureDialog")
        block = self.dialogs_src[start:start + 6000]
        self.assertIn("QPlainTextEdit", block)
        self.assertIn("setReadOnly(True)", block)
        self.assertIn("clipboard()", block)

    def test_update_failure_uses_the_dialog_not_a_messagebox(self) -> None:
        self.assertIn("_show_update_failure", self.main_src)
        self.assertIn("UpdateFailureDialog(", self.main_src)

    def test_modal_is_never_opened_in_a_hidden_window(self) -> None:
        """(#F66) En modal i ett dolt fönster blockerar uppdateringen för alltid.

        Hittades genom att Windows-sviten hängde i 15 minuter på ett test som
        öppnade dialogen medan fönstret var dolt.
        """
        start = self.main_src.index("def _show_update_failure")
        block = self.main_src[start:start + 2600]
        self.assertIn("if self.isVisible() and not self.isMinimized():", block)
        self.assertIn("dialog.setModal(False)", block)
        self.assertIn("WA_DeleteOnClose", block)

    def test_both_languages_have_the_new_strings(self) -> None:
        for key in (
            "update.failed_title",
            "update.failed_short",
            "update.show_details",
            "update.copy_details",
        ):
            self.assertEqual(
                self.i18n_src.count(f'"{key}"'),
                2,
                f"{key} saknas i ett av språken",
            )

    def test_summary_text_does_not_contain_a_file_list(self) -> None:
        """Sammanfattningen ska vara lugn och begriplig – detaljerna hör hemma bakom knappen."""
        start = self.i18n_src.index('"update.failed_short": "Uppdateringen kunde inte slutföras')
        line = self.i18n_src[start:self.i18n_src.index("\n", start)]
        self.assertNotIn("{error}", line)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar dialoglayouten")
class FailureDialogBehaviourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])

    def test_long_error_text_is_kept_in_full(self) -> None:
        """Den avklippta texten ska finnas kvar ordagrant i dialogen."""
        text = (
            "Uppdateringen rörde användardata och återställdes: "
            "logs/errors.log, logs/archive/2026-11-20.log, .data/errors.lock"
        )
        dialog = UpdateFailureDialog(details=text)
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.details_text(), text)
        view = dialog.findChild(QPlainTextEdit)
        self.assertIsNotNone(view)
        self.assertEqual(view.toPlainText(), text)

    def test_details_are_hidden_until_requested(self) -> None:
        dialog = UpdateFailureDialog(details="fel")
        self.addCleanup(dialog.deleteLater)
        view = dialog.findChild(QPlainTextEdit)
        self.assertFalse(view.isVisible(), "den tekniska texten ska vara stängd från början")

    def test_dialog_is_wide_enough_for_the_summary(self) -> None:
        dialog = UpdateFailureDialog(details="fel")
        self.addCleanup(dialog.deleteLater)
        self.assertGreaterEqual(dialog.minimumWidth(), 500)


if __name__ == "__main__":
    unittest.main()
