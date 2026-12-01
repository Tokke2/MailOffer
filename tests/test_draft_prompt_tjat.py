#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regressionstester: autosparat utkast får inte tjata om återställning."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))



class DraftPromptTjatTests(unittest.TestCase):
    """Autosparat utkast får fråga EN gång – aldrig tjata varannan sekund."""

    @classmethod
    def setUpClass(cls) -> None:
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PyQt6.QtWidgets import QApplication
        except Exception as exc:  # PyQt6 saknas (t.ex. ren CI utan Qt)
            raise unittest.SkipTest(f"PyQt6 otillgänglig: {exc}")
        try:
            from ui.main_window import MainWindow  # noqa: F401
        except Exception as exc:
            raise unittest.SkipTest(f"MainWindow otillgänglig: {exc}")
        cls.app = QApplication.instance() or QApplication([])

    def _window(self):
        import tempfile
        from pathlib import Path
        from core.event_bus import EventBus
        from core.recovery_manager import RecoveryManager
        from core.settings_manager import SettingsManager
        from ui.main_window import MainWindow

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / ".portable").touch()
        settings = SettingsManager(Path(tmp.name))
        settings.set("auto_update_check", False)
        settings.set("close_to_tray", False)
        bus = EventBus()
        win = MainWindow(settings, bus, RecoveryManager(bus))
        self.addCleanup(win.close)
        return win

    def test_empty_compose_never_counts_as_draft(self) -> None:
        from ui.main_window import MainWindow

        self.assertFalse(MainWindow._has_compose_content({}))
        self.assertFalse(
            MainWindow._has_compose_content({"subject": "  ", "body": "", "to": []})
        )
        self.assertTrue(MainWindow._has_compose_content({"subject": "Hej"}))
        self.assertTrue(MainWindow._has_compose_content({"to": ["a@example.com"]}))

    def test_startup_discards_empty_saved_draft_silently(self) -> None:
        from unittest import mock

        from core.compose_draft import save_draft

        win = self._window()
        save_draft(win._draft_path(), {"template_name": "A.txt", "subject": ""})
        self.assertTrue(win._draft_path().exists())
        win._setup_draft_autosave()
        self.assertFalse(win._draft_pending)
        self.assertFalse(win._draft_path().exists())
        with mock.patch("ui.main_window.QMessageBox.question") as question:
            win._autosave_draft()
            question.assert_not_called()

    def test_prompt_is_asked_at_most_once_per_session(self) -> None:
        from unittest import mock

        from PyQt6.QtWidgets import QMessageBox

        win = self._window()
        win.show()
        win.activateWindow()
        win._draft_pending = True
        win._draft_prompt_shown = False
        with mock.patch.object(
            win, "isActiveWindow", return_value=True
        ), mock.patch(
            "ui.main_window.QMessageBox.question",
            return_value=QMessageBox.StandardButton.No,
        ) as question:
            win._autosave_draft()
            self.assertEqual(question.call_count, 1)
            win._draft_pending = True  # även om flaggan skulle sättas igen
            for _ in range(5):
                win._autosave_draft()
            self.assertEqual(question.call_count, 1, "frågan fick inte upprepas")

    def test_autosave_is_quiet_and_skips_empty_form(self) -> None:
        from unittest import mock

        win = self._window()
        win._draft_last = None
        with mock.patch("ui.main_window.QMessageBox.question") as question, mock.patch(
            "core.compose_draft.save_draft"
        ) as save:
            win._autosave_draft()
            question.assert_not_called()
            save.assert_not_called()
        self.assertFalse(win._draft_path().exists())

    def test_draft_saved_indicator_is_quiet_and_self_clearing(self) -> None:
        """#F15: tyst "Utkast sparat"-notis i egen statuswidget."""
        from unittest import mock

        win = self._window()
        self.assertTrue(hasattr(win, "_sb_draft"))
        self.assertEqual(win._sb_draft.text(), "")
        with mock.patch("core.compose_draft.save_draft"):
            win._draft_last = None
            win._subject.setText("Offertförfrågan XC60")
            win._autosave_draft()
        self.assertTrue(win._sb_draft.text().startswith("💾 Utkast sparat"))
        self.assertTrue(win._draft_saved_timer.isActive())
        self.assertLessEqual(win._draft_saved_timer.interval(), 6000)
        # Huvudstatusen får aldrig röras av notisen (notisen har egen widget).
        self.assertNotIn("Utkast sparat", win._sb_label.text())
        win._clear_draft_saved_indicator()
        self.assertEqual(win._sb_draft.text(), "")

    def test_draft_indicator_disappears_after_send(self) -> None:
        from unittest import mock

        win = self._window()
        win._show_draft_saved_indicator("10:27")
        self.assertIn("10:27", win._sb_draft.text())
        with mock.patch.object(win, "_draft_snapshot", return_value={}):
            win._discard_sent_draft()
        self.assertEqual(win._sb_draft.text(), "")

    def test_draft_indicator_survives_missing_widget(self) -> None:
        """Notisen får aldrig krascha om statusraden redan rivits."""
        win = self._window()
        win._sb_draft = None
        win._show_draft_saved_indicator()
        win._clear_draft_saved_indicator()

    def test_pending_draft_never_blocks_sending(self) -> None:
        from unittest import mock

        win = self._window()
        win._draft_pending = True
        with mock.patch.object(win, "_gather_send_params", return_value={
            "template_name": "", "subject": "", "body_plain": "", "free_text": "",
            "replacements": {}, "recipients_to": [], "recipients_bcc": [],
            "recipients_to_lang": {}, "recipients_bcc_lang": {}, "attachments": [],
            "sender_profile_id": "", "default_bcc": [],
        }), mock.patch.object(win, "_confirm_send", return_value=False):
            win._begin_send()
        # Blockerades den fick _confirm_send aldrig anropas – men den ska
        # heller aldrig fastna på utkastflaggan.
        self.assertFalse(win._draft_pending)


if __name__ == "__main__":
    unittest.main()
