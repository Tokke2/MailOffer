#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BUILD 2026102375 – krav: "bättre layout, minimalt med scrollande".

Testerna läser källkoden (fungerar utan Qt i CI) och verifierar att
skickaflödet är komprimerat: kompakta stegrader utan radbrytning, låga
minimumhöjder som låter ytorna växa med fönstret i stället för att tvinga
fram scroll, samt att adressboken anpassas till skärmen i stället för att
öppnas i en fast storlek som hamnar utanför skärmen.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "ui" / "main_window.py"
RECIPIENTS = ROOT / "script" / "recipients.py"
SCREEN_FIT = ROOT / "ui" / "screen_fit.py"


class LayoutCompressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.main_src = MAIN.read_text(encoding="utf-8")
        cls.recipients_src = RECIPIENTS.read_text(encoding="utf-8")
        cls.screen_fit_src = SCREEN_FIT.read_text(encoding="utf-8")

    def _step_header_block(self) -> str:
        start = self.main_src.index("def _add_step(")
        end = self.main_src.index("def _build_step_mail(")
        return self.main_src[start:end]

    def test_step_headers_are_single_line_and_compact(self) -> None:
        block = self._step_header_block()
        # Ingen radbrytning i hinten → ingen extra höjd per steg.
        self.assertNotIn("hint_label.setWordWrap(True)", block)
        self.assertIn("hint_label.setWordWrap(False)", block)
        # Kompakta marginaler (högst 6 px uppe/nere).
        margins = re.search(r"step_layout\.setContentsMargins\((\d+), (\d+), (\d+), (\d+)\)", block)
        self.assertIsNotNone(margins)
        top, bottom = int(margins.group(2)), int(margins.group(4))
        self.assertLessEqual(top, 6)
        self.assertLessEqual(bottom, 6)
        # Stegraden ska vara Fixed i höjd – den ska aldrig sluka skärmyta.
        self.assertIn("QSizePolicy.Policy.Fixed", block)

    def test_wizard_area_uses_tight_margins_and_spacing(self) -> None:
        start = self.main_src.index("def _build_send_wizard_tab(")
        end = self.main_src.index("def _add_step(")
        block = self.main_src[start:end]
        margins = re.search(r"layout\.setContentsMargins\((\d+), (\d+), (\d+), (\d+)\)", block)
        self.assertIsNotNone(margins)
        self.assertLessEqual(int(margins.group(2)), 6)
        spacing = re.search(r"layout\.setSpacing\((\d+)\)", block)
        self.assertIsNotNone(spacing)
        self.assertLessEqual(int(spacing.group(1)), 8)

    def test_editor_and_recipient_list_grow_instead_of_forcing_scroll(self) -> None:
        # Editor: låg minimumhöjd + Expanding så den fyller fönstret.
        editor = re.search(r"self\._editor\.setMinimumHeight\((\d+)\)", self.main_src)
        self.assertIsNotNone(editor)
        self.assertLessEqual(int(editor.group(1)), 110)
        self.assertIn("self._editor.setSizePolicy(", self.main_src)
        # Mottagarlistan: låg minimumhöjd + Expanding.
        lst = re.search(r"list_widget\.setMinimumHeight\((\d+)\)", self.main_src)
        self.assertIsNotNone(lst)
        self.assertLessEqual(int(lst.group(1)), 110)
        self.assertIn("list_widget.setSizePolicy(", self.main_src)

    def test_long_hints_do_not_wrap_inside_send_flow(self) -> None:
        # Tipsraderna i steg 3/4 ska vara en rad (ellipsis) i stället för
        # tre rader text som puttar ned knapparna utanför skärmen.
        for name in ("lang_hint", "info", "self._send_summary"):
            pattern = re.compile(
                rf"{re.escape(name)}\.setProperty\(\"cssClass\", \"subtext\"\)\s*\n\s*"
                rf"{re.escape(name)}\.setWordWrap\((True|False)\)"
            )
            match = pattern.search(self.main_src)
            self.assertIsNotNone(match, f"{name} saknar wordWrap-inställning")
            self.assertEqual(match.group(1), "False", f"{name} bryter fortfarande rader")

    def test_address_book_fits_screen_instead_of_fixed_size(self) -> None:
        self.assertIn("def fit_dialog_to_screen(", self.screen_fit_src)
        start = self.recipients_src.index("class AddressBookDialog")
        block = self.recipients_src[start:start + 6000]
        # Anpassningen sker i showEvent (inte i __init__) så att dialogen
        # aldrig töjs ut på fel skärm innan den syns.
        self.assertIn("def showEvent(", block)
        self.assertIn("fit_dialog_to_screen(", block)
        # Får inte längre tvinga 440 px höjd som minimum på små skärmar.
        self.assertNotIn("self.setMinimumSize(520, 440)", block)
        self.assertIn("self.setMinimumSize(520, 400)", block)

    def test_fit_dialog_to_screen_bounds_geometry(self) -> None:
        src = self.screen_fit_src
        self.assertIn("bounded_geometry(", src)
        self.assertIn("QGuiApplication.screenAt(QCursor.pos())", src)
        # Skärmen får aldrig överskridas.
        self.assertIn("area.adjusted(12, 12, -12, -12)", src)


if __name__ == "__main__":
    unittest.main()
