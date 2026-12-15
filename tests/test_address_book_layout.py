#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F65) Adressboken ska andas och använda skärmen.

Qt går inte att starta i sandlådan, så layouten granskas i källkoden:
luft från avståndsskalan, tre paneler med en riktig detaljpanel, stor
standardstorlek, maximerbar och med skärm­anpassning vid visning.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RECIPIENTS = (ROOT / "script" / "recipients.py").read_text(encoding="utf-8")
SPACING = (ROOT / "ui" / "spacing.py").read_text(encoding="utf-8")


def dialog_block() -> str:
    start = RECIPIENTS.index("class AddressBookDialog")
    end = RECIPIENTS.index("class RecipientsTab")
    return RECIPIENTS[start:end]


class AirTests(unittest.TestCase):
    def test_air_comes_from_the_shared_scale(self) -> None:
        block = dialog_block()
        self.assertIn("def _air(self)", block)
        self.assertIn("from ui import spacing", block)
        self.assertIn('air["page"]', block)
        self.assertIn('air["section"]', block)
        self.assertIn('air["row"]', block)

    def test_old_tight_margins_are_gone(self) -> None:
        block = dialog_block()
        self.assertNotIn("layout.setContentsMargins(10, 8, 10, 8)", block)
        self.assertNotIn("layout.setSpacing(6)", block)

    def test_scale_has_the_keys_the_dialog_uses(self) -> None:
        for key in ('"page"', '"section"', '"row"', '"label_gap"'):
            self.assertIn(key, SPACING)


class LayoutTests(unittest.TestCase):
    def test_three_panes_with_a_details_panel(self) -> None:
        block = dialog_block()
        self.assertIn("splitter.addWidget(self._cat_list)", block)
        self.assertIn("splitter.addWidget(self._right_stack)", block)
        self.assertIn("splitter.addWidget(self._build_details_pane())", block)
        self.assertIn("splitter.setStretchFactor(1, 1)", block)
        self.assertIn("layout.addWidget(splitter, stretch=1)", block)

    def test_details_panel_shows_the_selected_contact(self) -> None:
        block = dialog_block()
        for name in ("_detail_avatar", "_detail_name", "_detail_email", "_detail_meta"):
            self.assertIn(f"self.{name}", block)
        self.assertIn("def _build_details_pane(self)", block)
        self.assertIn("def _update_details(self)", block)
        self.assertIn("self._update_details()", block)
        self.assertIn("self._btn_detail_add.clicked.connect(self._on_add_to)", block)
        self.assertIn("self._btn_detail_delete.clicked.connect(self._delete_selected)", block)

    def test_header_and_footer_bars_exist(self) -> None:
        block = dialog_block()
        self.assertIn('title = QLabel("📒 Adressbok")', block)
        self.assertIn("self._header_count", block)
        self.assertIn("button_bar.addStretch(1)", block)
        self.assertIn('btn_to.setDefault(True)', block)

    def test_list_rows_have_air(self) -> None:
        block = dialog_block()
        self.assertIn("self._contact_list.setSpacing(2)", block)
        self.assertIn("self._cat_list.setSpacing(2)", block)
        self.assertIn("splitter.setHandleWidth(air[\"row\"])", block)


class ScreenTests(unittest.TestCase):
    def test_opens_large_and_can_be_maximized(self) -> None:
        block = dialog_block()
        self.assertIn("self.resize(1180, 780)", block)
        self.assertIn("self.setSizeGripEnabled(True)", block)
        self.assertIn("WindowMaximizeButtonHint", block)
        self.assertIn("WindowMinimizeButtonHint", block)

    def test_fills_the_screen_when_shown(self) -> None:
        block = dialog_block()
        self.assertIn("def showEvent(", block)
        self.assertIn(
            "fit_dialog_to_screen(self, fraction=0.96, min_width=1000, min_height=680)",
            block,
        )

    def test_small_screen_contract_is_kept(self) -> None:
        """Får aldrig kräva mer än en liten skärm klarar i minimumstorlek."""
        block = dialog_block()
        self.assertIn("self.setMinimumSize(520, 400)", block)
        self.assertNotIn("self.setMinimumSize(900, 620)", block)


if __name__ == "__main__":
    unittest.main()
