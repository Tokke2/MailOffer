#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F65) Mallkopplingen i gränssnittet – granskas i källkoden.

Det som ska vara sant:

1. Profilkortet har en knapp och en sammanfattning för profilens mallar.
2. Steg ① visar vilka profiler den valda mallen hör till.
3. Steg ④ varnar direkt om mallen och profilen inte hör ihop.
4. Sändningen stoppas av förhandskontrollen (blockeraren finns kvar).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MAIN = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")


class ProfileCardTests(unittest.TestCase):
    def test_button_and_summary_exist(self) -> None:
        self.assertIn('prof_form.addRow("Mallar för profilen"', MAIN)
        self.assertIn("self._btn_profile_templates", MAIN)
        self.assertIn('QPushButton("🔗 Välj mallar …")', MAIN)
        self.assertIn("self._profile_templates_label", MAIN)

    def test_editor_lists_every_template_with_a_checkbox(self) -> None:
        self.assertIn("def _edit_profile_templates(self)", MAIN)
        self.assertIn("from core import template_bindings", MAIN)
        block = MAIN[MAIN.index("def _edit_profile_templates(self)"):]
        block = block[: block.index("def _update_template_profile_warning")]
        self.assertIn("QCheckBox(name)", block)
        self.assertIn("template_bindings.set_profile_templates(", block)
        self.assertIn("template_bindings.allow_everything(", block)
        self.assertIn("self.settings.set(\"template_profile_rules\", updated)", block)

    def test_save_failure_rolls_back(self) -> None:
        block = MAIN[MAIN.index("def _edit_profile_templates(self)"):]
        block = block[: block.index("def _update_template_profile_warning")]
        self.assertIn("previous = self.settings.get(\"template_profile_rules\", {})", block)
        self.assertIn("self.settings.set(\"template_profile_rules\", previous)", block)

    def test_summary_is_refreshed_when_the_profile_changes(self) -> None:
        self.assertIn("self._refresh_profile_templates_label(profile)", MAIN)
        self.assertIn("self._refresh_profile_templates_label()", MAIN)


class SendStepTests(unittest.TestCase):
    def test_template_hint_lists_the_owners(self) -> None:
        self.assertIn("self._tpl_binding_label", MAIN)
        self.assertIn("def _update_template_binding_hint(self)", MAIN)
        self.assertIn("🔗 Mallen hör till:", MAIN)
        block = MAIN[MAIN.index("def _on_tpl_sel("):]
        self.assertIn("self._update_template_binding_hint()", block[:2000])

    def test_wrong_template_is_flagged_in_step_four(self) -> None:
        self.assertIn("self._template_profile_warning", MAIN)
        self.assertIn("def _update_template_profile_warning(self)", MAIN)
        self.assertIn("⛔ Mallen", MAIN)
        summary = MAIN[MAIN.index("def _update_send_summary("):]
        self.assertIn("self._update_template_profile_warning()", summary[:4000])

    def test_template_list_only_shows_allowed_templates(self) -> None:
        block = MAIN[MAIN.index("def _template_names("):]
        block = block[: block.index("def _active_profile_id(")]
        self.assertIn("from core.send_safety import template_allowed", block)
        self.assertIn("templates = [name for name in templates if template_allowed(", block)

    def test_preflight_still_blocks_the_send(self) -> None:
        block = MAIN[MAIN.index("def _preflight_report("):]
        block = block[:4000]
        self.assertIn('report.blockers.append(("profile_template", {}))', block)


if __name__ == "__main__":
    unittest.main()
