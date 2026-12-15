#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F65) Kopplingen mellan avsändarprofil och mall – ren logik utan Qt.

Regeln: ``template_profile_rules`` = {mallnamn: [profil-id som får skicka]}.
Saknad mall = alla får. Tom lista = ingen får. Här testas att hjälparna
aldrig kan råka öppna en spärr av misstag.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import template_bindings as tb  # noqa: E402

PROFILES = ["arcantil", "verkstad"]
NAMES = ["Offert – Arcantil.txt", "Offert – Verkstad.txt", "Informationsbrev.txt"]


class NormalizeTests(unittest.TestCase):
    def test_rules_are_cleaned(self) -> None:
        cleaned = tb.normalize_rules(
            {
                " A.txt ": ["arcantil", "arcantil", "", None],
                "B.txt": "arcantil",       # fel typ → tom lista
                "": ["arcantil"],          # tomt namn → bort
                5: ["verkstad"],
            }
        )
        self.assertEqual(cleaned["A.txt"], ["arcantil"])
        self.assertEqual(cleaned["B.txt"], [])
        self.assertNotIn("", cleaned)
        self.assertIn("5", cleaned)

    def test_garbage_gives_empty_rules(self) -> None:
        for value in (None, "trasigt", 42, []):
            self.assertEqual(tb.normalize_rules(value), {})


class RuleTests(unittest.TestCase):
    def test_missing_rule_means_everyone_may_send(self) -> None:
        self.assertTrue(tb.can_send("Offert.txt", "arcantil", {}))
        self.assertTrue(tb.can_send("Offert.txt", "verkstad", {}))
        self.assertIsNone(tb.allowed_profile_ids("Offert.txt", {}))
        self.assertFalse(tb.is_restricted("Offert.txt", {}))

    def test_binding_one_profile_blocks_the_other(self) -> None:
        rules = {"Offert – Arcantil.txt": ["arcantil"]}
        self.assertTrue(tb.can_send("Offert – Arcantil.txt", "arcantil", rules))
        self.assertFalse(tb.can_send("Offert – Arcantil.txt", "verkstad", rules))
        self.assertTrue(tb.can_send("Informationsbrev.txt", "verkstad", rules))

    def test_empty_list_blocks_everyone(self) -> None:
        rules = {"Spärrad.txt": []}
        self.assertFalse(tb.can_send("Spärrad.txt", "arcantil", rules))
        self.assertFalse(tb.can_send("Spärrad.txt", "", rules))

    def test_blocking_from_unrestricted_keeps_the_other_profiles(self) -> None:
        rules = tb.set_profile_access({}, "arcantil", "Offert.txt", False, PROFILES)
        self.assertEqual(rules, {"Offert.txt": ["verkstad"]})
        self.assertFalse(tb.can_send("Offert.txt", "arcantil", rules))
        self.assertTrue(tb.can_send("Offert.txt", "verkstad", rules))

    def test_allowing_an_already_open_template_writes_no_rule(self) -> None:
        self.assertEqual(
            tb.set_profile_access({}, "arcantil", "Offert.txt", True, PROFILES), {}
        )

    def test_reopening_removes_the_restriction(self) -> None:
        rules = {"Offert.txt": ["verkstad"]}
        reopened = tb.set_profile_access(rules, "arcantil", "Offert.txt", True, PROFILES)
        self.assertEqual(reopened, {})

    def test_rule_equal_to_everyone_is_pruned(self) -> None:
        rules = {"Offert.txt": ["arcantil", "verkstad"]}
        updated = tb.set_profile_access(rules, "arcantil", "Offert.txt", True, PROFILES)
        self.assertEqual(updated, {})

    def test_original_rules_are_never_mutated(self) -> None:
        original = {"Offert.txt": ["verkstad"]}
        tb.set_profile_access(original, "arcantil", "Offert.txt", True, PROFILES)
        tb.set_profile_templates(original, "arcantil", NAMES, NAMES, PROFILES)
        self.assertEqual(original, {"Offert.txt": ["verkstad"]})

    def test_full_set_from_the_profile_dialog(self) -> None:
        rules = tb.set_profile_templates(
            {}, "arcantil", NAMES, {"Offert – Arcantil.txt"}, PROFILES
        )
        self.assertTrue(tb.can_send("Offert – Arcantil.txt", "arcantil", rules))
        self.assertFalse(tb.can_send("Offert – Verkstad.txt", "arcantil", rules))
        # Den andra profilen påverkas inte av Arcantils val.
        self.assertTrue(tb.can_send("Offert – Verkstad.txt", "verkstad", rules))

    def test_free_profile_keeps_the_other_profiles_bindings(self) -> None:
        rules = {
            "A.txt": ["arcantil", "verkstad"],
            "B.txt": ["arcantil"],
        }
        freed = tb.allow_everything(rules, "arcantil", PROFILES)
        self.assertEqual(freed, {"A.txt": ["verkstad"]})
        self.assertTrue(tb.can_send("B.txt", "arcantil", freed))

    def test_missing_profile_id_is_ignored(self) -> None:
        self.assertEqual(tb.set_profile_access({}, "", "A.txt", False, PROFILES), {})
        self.assertEqual(tb.set_profile_access({}, "arcantil", "", False, PROFILES), {})


class ListingTests(unittest.TestCase):
    def test_templates_for_profile_and_blocked(self) -> None:
        rules = {"Offert – Verkstad.txt": ["verkstad"]}
        self.assertEqual(
            tb.templates_for_profile("arcantil", rules, NAMES),
            ["Offert – Arcantil.txt", "Informationsbrev.txt"],
        )
        self.assertEqual(
            tb.blocked_templates("arcantil", rules, NAMES),
            ["Offert – Verkstad.txt"],
        )

    def test_access_map_matches_can_send(self) -> None:
        rules = {"Offert – Verkstad.txt": ["verkstad"]}
        mapping = dict(tb.access_map("arcantil", rules, NAMES))
        self.assertTrue(mapping["Offert – Arcantil.txt"])
        self.assertFalse(mapping["Offert – Verkstad.txt"])

    def test_profile_summary(self) -> None:
        self.assertEqual(tb.profile_summary("arcantil", {}, NAMES), "Alla mallar (3)")
        self.assertEqual(tb.profile_summary("arcantil", {}, []), "Inga mallar i mappen")
        rules = {"Offert – Verkstad.txt": ["verkstad"]}
        self.assertIn("2 av 3", tb.profile_summary("arcantil", rules, NAMES))
        everything = {name: ["verkstad"] for name in NAMES}
        self.assertIn("Inga mallar", tb.profile_summary("arcantil", everything, NAMES))

    def test_template_summary(self) -> None:
        names = {"arcantil": "Arcantil AB", "verkstad": "Verkstaden"}
        self.assertEqual(tb.template_summary("A.txt", {}, names), tb.SUMMARY_ALL)
        self.assertEqual(
            tb.template_summary("A.txt", {"A.txt": ["arcantil"]}, names), "Arcantil AB"
        )
        self.assertEqual(tb.template_summary("A.txt", {"A.txt": []}, names), tb.SUMMARY_NONE)

    def test_send_safety_is_the_same_rule_engine(self) -> None:
        """Bara en implementation får bestämma om en mall får skickas."""
        from core.send_safety import template_allowed

        rules = {"A.txt": ["arcantil"]}
        self.assertEqual(
            tb.can_send("A.txt", "verkstad", rules),
            template_allowed("A.txt", "verkstad", rules),
        )


if __name__ == "__main__":
    unittest.main()
