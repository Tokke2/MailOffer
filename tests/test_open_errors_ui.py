#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regressionstester: "Öppna samlad fellogg" får aldrig svara "kunde inte öppna".

Användaren klickade på knappen och fick beskedet
"Kunde inte öppna felloggen – kontrollera skrivbehörighet och ledigt
diskutrymme." trots att varken behörigheter eller diskutrymme var problemet:
appens egen bakgrundstråd höll felloggens lås i samma sekund.

Två saker testas här:
1. Att ``_open_combined_errors`` visar felloggen **i appen** och att den
   statusraden aldrig blir det gamla felbeskedet – även när insamlingen
   kastar och när den externa öppningen misslyckas.
2. Att en funnen uppdatering inte kan fastna i tyst läge: frågan ställs
   när fönstret syns, en gång per release.

Hoppas över automatiskt när PyQt6 inte kan importeras.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from PyQt6.QtWidgets import QApplication

    HAS_QT = True
except Exception:  # pragma: no cover - beror på miljön
    HAS_QT = False

GAMMALT_FELBESKED = "Kunde inte öppna felloggen"


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class OpenCombinedErrorsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from ui.main_window import MainWindow  # noqa: F401
        except Exception as exc:  # pragma: no cover - lätt miljö
            raise unittest.SkipTest(f"MainWindow otillgänglig: {exc}")

    def _window(self):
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
        settings.set("ui_language", "sv")
        bus = EventBus()
        win = MainWindow(settings, bus, RecoveryManager(bus))
        self.addCleanup(win.close)
        return win

    def _status_text(self, win) -> str:
        return str(getattr(win, "_sb_label", None).text()) if getattr(
            win, "_sb_label", None
        ) is not None else ""

    def test_felloggen_visas_i_appen_nar_extern_oppning_misslyckas(self) -> None:
        win = self._window()
        logs = win._base_dir() / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "errors.log").write_text(
            "OPEN ERRORS — active unfixed errors\n\n=== ID abc123 ===\nsource=app.log\n"
            "2026-12-04 12:00:00 | ERROR | core.x | Något gick fel\n",
            encoding="utf-8",
        )
        with mock.patch.object(win, "_explorer", side_effect=OSError("ingen textredigerare")):
            win._open_combined_errors()
        self.assertIn("Något gick fel", win._log_edit.toPlainText())
        self.assertNotIn(GAMMALT_FELBESKED, self._status_text(win))

    def test_felloggen_visas_i_appen_nar_insamlingen_kastar(self) -> None:
        """Bakgrundstrådens lås fick förr hela knappen att ge upp."""
        win = self._window()
        logs = win._base_dir() / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "errors.log").write_text(
            "OPEN ERRORS — active unfixed errors\n\n=== ID def456 ===\n"
            "2026-12-04 12:00:00 | ERROR | core.y | SMTP-fel vid försök 1/3\n",
            encoding="utf-8",
        )
        with mock.patch(
            "core.diagnostics.collect_errors",
            side_effect=BlockingIOError(11, "Resource temporarily unavailable"),
        ), mock.patch.object(win, "_explorer"):
            win._open_combined_errors()
        self.assertIn("SMTP-fel", win._log_edit.toPlainText())
        self.assertNotIn(GAMMALT_FELBESKED, self._status_text(win))

    def test_tom_fellogg_visar_begriplig_text_i_stallet_for_fel(self) -> None:
        win = self._window()
        with mock.patch.object(win, "_explorer"):
            win._open_combined_errors()
        self.assertNotIn(GAMMALT_FELBESKED, self._status_text(win))
        self.assertNotEqual(win._log_edit.toPlainText().strip(), "")

    def test_refresh_log_talar_om_att_filen_inte_gar_att_lasa(self) -> None:
        """Låst/skrivskyddad fil ska ge förklaring – inte tom ruta eller krasch."""
        from pathlib import Path as _Path

        win = self._window()
        logs = win._base_dir() / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        path = logs / "errors.log"
        path.write_text("OPEN ERRORS\n", encoding="utf-8")

        def boom(*args, **kwargs):
            raise PermissionError(13, "Permission denied")

        # Bara felloggens egen läsning ska fela – inte Qt eller inställningar.
        with mock.patch(
            "core.diagnostics.collect_errors", return_value=path
        ), mock.patch.object(
            _Path, "read_text", autospec=True, side_effect=boom
        ) as read:
            win._set_log_view_mode("errors")
        text = win._log_edit.toPlainText()
        self.assertTrue(read.called)
        self.assertIn("kunde inte läsas", text)
        self.assertIn(str(path), text)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class PendingUpdateNeverStuckTests(unittest.TestCase):
    """Tyst autosökning fick uppdateringen att ligga kvar utan att fråga."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from ui.main_window import MainWindow  # noqa: F401
        except Exception as exc:  # pragma: no cover
            raise unittest.SkipTest(f"MainWindow otillgänglig: {exc}")

    def _window(self):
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

    @staticmethod
    def _info():
        from core.github_update import UpdateInfo

        return UpdateInfo(
            available=True,
            latest_version="1.0.0",
            tag="v1.0.0",
            download_url="https://example.invalid/x.zip",
            build_id="2026102386",
        )

    def test_autofunnen_uppdatering_fragas_nar_fonstret_syns(self) -> None:
        win = self._window()
        info = self._info()
        win._pending_update_info = info
        win._pending_update_prompted = False
        prompted: list = []
        win._prompt_update_install = lambda i: prompted.append(i)  # type: ignore[method-assign]
        with mock.patch.object(win, "isVisible", return_value=True):
            win._maybe_prompt_pending_update()
        self.assertEqual(prompted, [info], "autofunnen uppdatering måste frågas om")

    def test_fragan_stalls_bara_en_gang_per_release(self) -> None:
        win = self._window()
        win._pending_update_info = self._info()
        win._pending_update_prompted = False
        calls: list = []
        win._prompt_update_install = lambda i: calls.append(i)  # type: ignore[method-assign]
        with mock.patch.object(win, "isVisible", return_value=True):
            for _ in range(4):
                win._maybe_prompt_pending_update()
        self.assertEqual(len(calls), 1, "frågan fick inte upprepas")

    def test_ingen_fraga_i_traylage(self) -> None:
        win = self._window()
        win._pending_update_info = self._info()
        win._pending_update_prompted = False
        calls: list = []
        win._prompt_update_install = lambda i: calls.append(i)  # type: ignore[method-assign]
        with mock.patch.object(win, "isVisible", return_value=False):
            win._maybe_prompt_pending_update()
        self.assertEqual(calls, [], "ingen modal dialog medan fönstret är dolt")

    def test_ny_release_aterstaller_fragan(self) -> None:
        win = self._window()
        win._pending_update_prompted = True
        win._update_check_manual = False
        win._on_update_checked(self._info())
        self.assertFalse(win._pending_update_prompted)


if __name__ == "__main__":
    unittest.main()
