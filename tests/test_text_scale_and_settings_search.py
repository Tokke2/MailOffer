#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för #F51 (textskala 85–150 %) och #F52 (sökfält i Inställningar).

Bakgrund #F51: QSS-filerna i ui/styles.py har hårdkodade ``font-size: 10.5pt``.
Att bara sätta ``app.setFont()`` räcker alltså inte – storlekarna måste skalas
i själva QSS-strängen. Dessa tester kontrollerar att skalningen faktiskt sker,
att den kläms till 85–150 % och att QSS-cachen inte kan servera gamla
storlekar efter ett byte.

Bakgrund #F52: Inställningar har fyra underflikar med dussintals fält.
Sökfältet ska filtrera korten, tåla att en widget redan är borttagen, och
byta till rätt underflik när träffen ligger i en annan.
"""
from __future__ import annotations

import os
import re
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

STYLES = ROOT / "ui" / "styles.py"
MAIN = ROOT / "ui" / "main_window.py"

try:
    from PyQt6.QtWidgets import QApplication

    from ui import styles as style_mod

    HAS_QT = True
except Exception:  # pragma: no cover - miljö utan Qt
    HAS_QT = False


class TextScaleSourceTests(unittest.TestCase):
    """Qt-fria kontroller av skalningslogiken."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.styles_src = STYLES.read_text(encoding="utf-8")
        cls.main_src = MAIN.read_text(encoding="utf-8")

    def test_scale_module_exists(self) -> None:
        for name in (
            "TEXT_SCALE_MIN",
            "TEXT_SCALE_MAX",
            "TEXT_SCALE_DEFAULT",
            "def normalize_text_scale",
            "def set_text_scale",
            "def get_text_scale",
            "def scale_qss_fonts",
        ):
            self.assertIn(name, self.styles_src)

    def test_qss_fonts_are_scaled_not_only_app_font(self) -> None:
        """Det var hela poängen: QSS:en måste skalas, inte bara app.setFont()."""
        self.assertIn("scale_qss_fonts(build_qss(palette))", self.styles_src)
        self.assertIn("scaled_font_pt(10.5)", self.styles_src)

    def test_cache_key_includes_scale(self) -> None:
        """Annars serveras gamla teckenstorlekar efter ett byte."""
        self.assertIn('f"{theme_key}:{preferred_ui_font()}:{_text_scale}"', self.styles_src)

    def test_slider_is_wired_in_settings_tab(self) -> None:
        for name in (
            "_text_scale_slider",
            "_on_text_scale_changed",
            "_reset_text_scale",
            "form.addRow(\"Textskala\"",
        ):
            self.assertIn(name, self.main_src)

    def test_search_field_is_wired_in_settings_tab(self) -> None:
        for name in (
            "_settings_search",
            "_filter_settings",
            "_clear_settings_search",
            "_settings_search_hint",
        ):
            self.assertIn(name, self.main_src)

    def test_search_tolerates_deleted_widgets(self) -> None:
        """En stängd dialog får inte krascha sökningen."""
        start = self.main_src.index("def _filter_settings(")
        block = self.main_src[start:start + 2200]
        self.assertIn("except RuntimeError", block)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar skalningstester")
class TextScaleBehaviourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])

    def tearDown(self) -> None:
        style_mod.set_text_scale(style_mod.TEXT_SCALE_DEFAULT)

    def test_scale_is_clamped_to_the_allowed_range(self) -> None:
        self.assertEqual(style_mod.normalize_text_scale(500), 150)
        self.assertEqual(style_mod.normalize_text_scale(10), 85)
        self.assertEqual(style_mod.normalize_text_scale(120), 120)

    def test_garbage_falls_back_to_default(self) -> None:
        for garbage in (None, "", "abc", object()):
            self.assertEqual(style_mod.normalize_text_scale(garbage), 100)

    def test_qss_font_sizes_actually_change(self) -> None:
        style_mod.set_text_scale(150)
        big = style_mod.scale_qss_fonts("QWidget { font-size: 10.5pt; }")
        style_mod.set_text_scale(100)
        normal = style_mod.scale_qss_fonts("QWidget { font-size: 10.5pt; }")
        self.assertNotEqual(big, normal)
        self.assertIn("15.8pt", big)
        self.assertIn("10.5pt", normal)

    def test_normal_scale_leaves_qss_untouched(self) -> None:
        style_mod.set_text_scale(100)
        original = "QWidget { font-size: 10.5pt; } QLabel { font-size: 9pt; }"
        self.assertEqual(style_mod.scale_qss_fonts(original), original)

    def test_all_font_sizes_are_scaled(self) -> None:
        style_mod.set_text_scale(150)
        qss = style_mod.scale_qss_fonts(
            "A { font-size: 10pt; } B { font-size: 20pt; } C { font-size: 9pt; }"
        )
        self.assertIn("15.0pt", qss)
        self.assertIn("30.0pt", qss)
        self.assertIn("13.5pt", qss)
        self.assertNotIn("font-size: 10pt", qss)

    def test_cache_is_cleared_on_scale_change(self) -> None:
        """Annars returnerar get_cached_qss den gamla storleken."""
        style_mod.set_text_scale(100)
        small = style_mod.get_cached_qss("dark")
        style_mod.set_text_scale(150)
        large = style_mod.get_cached_qss("dark")
        self.assertNotEqual(small, large, "QSS-cachen serverade gamla teckenstorlekar")

    def test_app_font_follows_the_scale(self) -> None:
        style_mod.set_text_scale(100)
        normal = style_mod.scaled_font_pt(10.5)
        style_mod.set_text_scale(150)
        big = style_mod.scaled_font_pt(10.5)
        self.assertAlmostEqual(normal, 10.5, places=3)
        self.assertAlmostEqual(big, 15.75, places=3)

    def test_scale_is_never_below_readable_minimum(self) -> None:
        style_mod.set_text_scale(85)
        self.assertGreaterEqual(style_mod.scaled_font_pt(10.5), 6.0)


if __name__ == "__main__":
    unittest.main()
