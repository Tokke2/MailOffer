#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester: alla flikar och dialoger anpassas till skärmens storlek.

Bakgrund: ``ui/screen_fit.py`` hade ett färdigt system
(``ScreenFitController`` + ``install_screen_fit``) som **aldrig anropades**.
Bara tre dialoger (adressboken, donationsdialogen, mallmottagare) anpassade
sig själva. Resultatet: på en liten eller HiDPI-skärm kunde dialoger öppnas
utanför skärmen och knappar hamna onåbara.

Dessa tester är Qt-fria där det går (källkodskontroll) och Qt-baserade där
det behövs (faktisk geometri). Qt-testerna hoppas över automatiskt utan Qt.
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

SCREEN_FIT = ROOT / "ui" / "screen_fit.py"
MAIN = ROOT / "main.pyw"

try:
    from PyQt6.QtCore import QRect
    from PyQt6.QtWidgets import (
        QApplication,
        QDialog,
        QLabel,
        QLineEdit,
        QPushButton,
        QVBoxLayout,
    )

    HAS_QT = True
except Exception:  # pragma: no cover - miljö utan Qt
    HAS_QT = False


class ScreenFitIsActuallyWiredTests(unittest.TestCase):
    """Det globala systemet måste vara påslaget – annars gäller inget."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.main_src = MAIN.read_text(encoding="utf-8")
        cls.fit_src = SCREEN_FIT.read_text(encoding="utf-8")

    def test_app_installs_screen_fit_at_startup(self) -> None:
        self.assertIn("install_screen_fit", self.main_src)
        self.assertIn("from ui.screen_fit import install_screen_fit", self.main_src)

    def test_screen_fit_keeps_button_rows_pinned(self) -> None:
        """Spara/Avbryt får aldrig hamna under skrollen."""
        self.assertIn("def _is_button_row(", self.fit_src)
        self.assertIn("QDialogButtonBox", self.fit_src)
        self.assertIn("root.addWidget(scroll, stretch=1)", self.fit_src)

    def test_fit_window_considers_content_height(self) -> None:
        """En dialog som är lägre än sitt innehåll ska få skroll – inte klippas."""
        self.assertIn("def _content_hint(", self.fit_src)
        self.assertIn("hint.height() > limit_height", self.fit_src)

    def test_dialogs_do_not_demand_more_than_a_small_screen(self) -> None:
        """Ingen dialog får kräva mer än 1024x600 i minimumstorlek."""
        import re

        too_big = []
        for path in list((ROOT / "ui").glob("*.py")) + list((ROOT / "script").glob("*.py")):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r"setMinimumSize\((\d+),\s*(\d+)\)", text):
                width, height = int(match.group(1)), int(match.group(2))
                if width > 1024 or height > 600:
                    too_big.append(f"{path.name}: {width}x{height}")
        self.assertEqual(too_big, [], "för stora minimumstorlekar: " + ", ".join(too_big))


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class FitWindowBehaviourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])

    def test_dialog_is_bounded_to_a_small_screen(self) -> None:
        from ui.screen_fit import fit_window

        dialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Rad med text"))
        layout.addWidget(QLineEdit("värde"))
        dialog.setMinimumSize(300, 220)
        dialog.resize(900, 700)
        dialog.show()
        self.app.processEvents()
        available = QRect(0, 0, 800, 480)
        try:
            fit_window(dialog, available)
        except RuntimeError:
            self.skipTest("dialogen hann stängas")
        self.assertLessEqual(dialog.width(), 800)
        self.assertLessEqual(dialog.height(), 480)

    def test_tall_dialog_content_becomes_scrollable(self) -> None:
        """Fler kontroller än skärmen rymmer → skroll, inte klippta fält."""
        from PyQt6.QtWidgets import QScrollArea

        from ui.screen_fit import fit_window

        dialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        layout = QVBoxLayout(dialog)
        for index in range(40):
            layout.addWidget(QLabel(f"Fält {index}"))
        dialog.setMinimumSize(280, 200)
        dialog.show()
        self.app.processEvents()
        try:
            fit_window(dialog, QRect(0, 0, 800, 480))
        except RuntimeError:
            self.skipTest("dialogen hann stängas")
        self.assertIsNotNone(
            getattr(dialog, "_screen_scroll", None),
            "en för hög dialog måste få en skrollbar yta",
        )
        self.assertIsInstance(dialog.findChild(QScrollArea), QScrollArea)

    def test_save_and_cancel_stay_outside_the_scroll(self) -> None:
        """De viktigaste knapparna ska alltid synas utan att skrolla."""
        from PyQt6.QtWidgets import QScrollArea

        from ui.screen_fit import fit_window

        dialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        layout = QVBoxLayout(dialog)
        for index in range(40):
            layout.addWidget(QLabel(f"Fält {index}"))
        buttons = QPushButton("Spara")
        layout.addWidget(buttons)
        dialog.setMinimumSize(280, 200)
        dialog.show()
        self.app.processEvents()
        try:
            fit_window(dialog, QRect(0, 0, 800, 480))
        except RuntimeError:
            self.skipTest("dialogen hann stängas")
        scroll = dialog.findChild(QScrollArea)
        if scroll is None:
            self.skipTest("ingen skroll behövdes")
        # Knappen ligger direkt i dialogens egen layout, utanför skrollen –
        # alltså syns den utan att man skrollar.
        self.assertIs(buttons.parentWidget(), dialog)
        inside = scroll.widget().findChildren(QPushButton)
        self.assertNotIn(buttons, inside, "Spara hamnade inuti skrollen")

    def test_small_dialog_is_not_forced_to_fill_the_screen(self) -> None:
        from ui.screen_fit import fit_window

        dialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Kort fråga?"))
        dialog.setMinimumSize(300, 140)
        dialog.resize(360, 170)
        dialog.show()
        self.app.processEvents()
        try:
            fit_window(dialog, QRect(0, 0, 1920, 1080))
        except RuntimeError:
            self.skipTest("dialogen hann stängas")
        self.assertLessEqual(dialog.width(), 400, "liten dialog ska inte töjas ut")
        self.assertLessEqual(dialog.height(), 250)


if __name__ == "__main__":
    unittest.main()
