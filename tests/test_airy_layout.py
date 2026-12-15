#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F63) Luft i layouten – en skala, inte lösa siffror.

Tre saker testas utan Qt (som saknas i CI-sandlådan):

1. Nivåerna är ordnade och väljs förutsägbart av fönsterstorlek/textskala.
2. QSS-måtten kommer från skalan i stället för att vara hårdkodade lite var
   stans – både luftigare tabbar/knappar/fält och luft mellan listrader.
3. Fönstret sätter luften på ett ställe, växlar när fönstret ändras och låter
   användaren stänga av den. Skickaflödet förblir kompakt (tidigare krav:
   minimalt med scrollande).
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui import spacing  # noqa: E402


class ScaleTests(unittest.TestCase):
    def test_levels_are_ordered(self) -> None:
        self.assertEqual(spacing.LEVELS, ("compact", "normal", "airy"))
        previous = None
        for level in spacing.LEVELS:
            metrics = spacing.metrics(level)
            for key in ("page", "section", "row", "control", "label_gap"):
                self.assertIn(key, metrics)
            if previous is not None:
                self.assertGreater(metrics["page"], previous["page"])
                self.assertGreaterEqual(metrics["row"], previous["row"])
            previous = metrics

    def test_metrics_returns_a_copy(self) -> None:
        first = spacing.metrics("normal")
        first["page"] = 999
        self.assertNotEqual(spacing.metrics("normal")["page"], 999)

    def test_page_and_group_margins_follow_the_scale(self) -> None:
        compact = spacing.page_margins("compact")
        airy = spacing.page_margins("airy")
        self.assertLess(compact[0], airy[0])
        self.assertEqual(len(spacing.group_margins("normal")), 4)

    def test_unknown_level_falls_back_to_normal(self) -> None:
        self.assertEqual(spacing.metrics("finns-inte")["level"], "normal")
        self.assertEqual(spacing.metrics(None)["level"], "normal")

    def test_describe_is_human_readable(self) -> None:
        self.assertIn("luftig", spacing.describe("airy"))
        self.assertIn("px", spacing.describe("airy"))


class AirLevelTests(unittest.TestCase):
    def test_small_window_is_compact(self) -> None:
        self.assertEqual(spacing.air_level(800, 600), "compact")
        self.assertEqual(spacing.air_level(1400, 620), "compact")

    def test_large_screen_with_normal_text_is_airy(self) -> None:
        self.assertEqual(spacing.air_level(1600, 1000, 100), "airy")
        self.assertEqual(spacing.air_level(1280, 820, 105), "airy")

    def test_medium_window_is_normal(self) -> None:
        self.assertEqual(spacing.air_level(1100, 720, 100), "normal")

    def test_large_text_never_gets_more_air(self) -> None:
        self.assertEqual(spacing.air_level(1920, 1080, 130), "compact")
        self.assertEqual(spacing.air_level(1920, 1080, 150), "compact")

    def test_switched_off_is_always_compact(self) -> None:
        self.assertEqual(spacing.air_level(1920, 1080, 100, enabled=False), "compact")

    def test_garbage_input_does_not_raise(self) -> None:
        self.assertIn(spacing.air_level(None, None, None), spacing.LEVELS)
        self.assertIn(spacing.air_level("", "", "abc"), spacing.LEVELS)


class QssSpacingTests(unittest.TestCase):
    """.qss byggs med Qt, men källan kan granskas utan."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.styles = (ROOT / "ui" / "styles.py").read_text(encoding="utf-8")

    def test_paddings_come_from_the_scale(self) -> None:
        for token in ("tab", "button", "input", "list_item", "tree_item", "header",
                      "group_margin_top", "checkbox", "tooltip"):
            self.assertIn(f"pad['{token}']", self.styles, f"{token} är inte kopplad till skalan")

    def test_scale_values_are_airier_than_before(self) -> None:
        pad = spacing.control_paddings()
        # Tidigare: tabbar 9/18, knappar 8/16, fält 7/11, listrader 5/10.
        self.assertEqual(pad["tab"], "11px 22px")
        self.assertEqual(pad["button"], "9px 18px")
        self.assertEqual(pad["input"], "8px 12px")
        self.assertEqual(pad["list_item"], "7px 12px")
        self.assertEqual(pad["group_margin_top"], "20px")

    def test_no_hardcoded_tab_padding_left(self) -> None:
        self.assertNotIn("padding: 9px 18px;", self.styles)
        self.assertNotIn("padding: 8px 16px;", self.styles)
        self.assertNotIn("padding: 5px 10px;", self.styles)


class WindowWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.main = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")

    def test_air_is_applied_from_one_place(self) -> None:
        self.assertIn("def _apply_air_spacing(self, *, force: bool = False)", self.main)
        self.assertIn("self._apply_air_spacing(force=True)", self.main)
        self.assertIn("QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow", self.main)
        self.assertIn("spacing.group_margins", self.main)

    def test_level_follows_the_window(self) -> None:
        self.assertIn("def _air_level_now(self)", self.main)
        resize = self.main[self.main.index("def resizeEvent("):]
        resize = resize[: resize.index("def _explorer(")]
        self.assertIn("_air_level_now()", resize)

    def test_user_can_switch_it_off(self) -> None:
        self.assertIn('self._make_settings_checkbox(\n            "airy_layout"', self.main)
        self.assertIn("def _on_airy_layout_toggled(self, checked: bool)", self.main)

    def test_send_flow_is_skipped_at_runtime_too(self) -> None:
        """Källkoden räcker inte – luften måste också hoppa över fliken."""
        self.assertIn("self._send_wizard_tab = self._build_send_wizard_tab()", self.main)
        self.assertIn("def _in_send_flow(self, widget: Any, send_tab: Any = None) -> bool", self.main)
        self.assertIn("if self._in_send_flow(form, send_tab):", self.main)
        self.assertIn("if self._in_send_flow(group, send_tab):", self.main)

    def test_settings_default_is_on(self) -> None:
        settings = (ROOT / "core" / "settings_manager.py").read_text(encoding="utf-8")
        self.assertIn('"airy_layout": True', settings)

    def test_send_flow_stays_compact(self) -> None:
        """Tidigare krav: skickaflödet ska inte tvinga fram scroll."""
        start = self.main.index("def _build_send_wizard_tab(")
        end = self.main.index("def _add_step(")
        block = self.main[start:end]
        margins = re.search(r"layout\.setContentsMargins\((\d+), (\d+), (\d+), (\d+)\)", block)
        spacing_value = re.search(r"layout\.setSpacing\((\d+)\)", block)
        self.assertIsNotNone(margins)
        self.assertIsNotNone(spacing_value)
        self.assertLessEqual(int(margins.group(2)), 6)
        self.assertLessEqual(int(margins.group(4)), 8)
        self.assertLessEqual(int(spacing_value.group(1)), 8)


if __name__ == "__main__":
    unittest.main()
