#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för tools/check_suggestions_status.py.

Verktyget svarar på frågan "är det här förslaget redan byggt?" innan en ny
förslagsomgång skrivs. Det måste vara ärligt – ett verktyg som svarar
"allt är byggt" är värre än inget verktyg alls.

Första versionen hade exakt det felet: signaturerna stod i verktygets egen
källkod, så sökningen hittade sig själv och alla 14 förslag såg byggda ut.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import check_suggestions_status as checker  # noqa: E402


class SuggestionCheckerTests(unittest.TestCase):
    def test_tool_does_not_search_its_own_source(self) -> None:
        """Annars hittar sökningen sina egna signatursträngar.

        Signaturerna *får* förstås finnas i den riktiga källkoden – det är
        hela poängen. Det som inte får hända är att verktygets egen fil
        ingår i sökningen, för då räcker det med att signaturen står i
        SUGGESTIONS-tabellen för att förslaget ska se byggt ut.
        """
        text = checker._source_text()
        own_marker = "SUGGESTIONS: dict[str, tuple[str, list[str]]]"
        self.assertIn(own_marker, Path(checker.__file__).read_text(encoding="utf-8"))
        self.assertNotIn(own_marker, text, "verktygets egen källkod ingår i sökningen")

    def test_self_path_is_excluded(self) -> None:
        self.assertEqual(checker.SELF, Path(checker.__file__).resolve())

    def test_unbuilt_suggestion_is_reported_as_open(self) -> None:
        made_up = {"T01": ("Påhittad funktion", ["def den_har_finns_inte_nagonstans_xyz"])}
        results = checker.evaluate(made_up)
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]["built"])
        self.assertIn("def den_har_finns_inte_nagonstans_xyz", results[0]["missing"])

    def test_suggestion_counts_as_built_only_when_all_signatures_exist(self) -> None:
        half = {"T02": ("Halvfunktion", ["urlopen", "finns_inte_alls_xyz"])}
        results = checker.evaluate(half)
        self.assertFalse(results[0]["built"], "en delvis matchning får inte räknas som byggd")

    def test_known_built_suggestion_is_detected(self) -> None:
        """F43 (adressbok som PDF) finns verkligen i core/contact_pdf.py."""
        results = checker.evaluate({"F43": checker.SUGGESTIONS["F43"]})
        self.assertTrue(results[0]["built"])

    def test_ids_exist_in_the_log(self) -> None:
        """Varje id verktyget känner till ska också stå i loggen."""
        logged = set(checker.logged_ids())
        for key in checker.SUGGESTIONS:
            self.assertIn(key, logged, f"#{key} saknas i docs/forslagslogg.md")

    def test_current_round_is_logged(self) -> None:
        logged = set(checker.logged_ids())
        for number in range(51, 61):
            self.assertIn(f"F{number}", logged, f"#F{number} saknas i loggen")

    def test_directly_requested_feature_is_logged_and_built(self) -> None:
        """#F61 beställdes direkt i chatten – den ska stå i loggen och vara byggd."""
        ledger = (Path(__file__).resolve().parents[1] / "docs" / "forslagslogg.md").read_text(
            encoding="utf-8"
        )
        bullets = re.findall(r"^-\s+\*\*`#(F\d{2,})`", ledger, re.MULTILINE)
        numbered = re.findall(r"^\d+\.\s+\*\*`#(F\d{2,})`", ledger, re.MULTILINE)
        for key in ("F61", "F62"):
            self.assertEqual(bullets.count(key), 1, f"#{key} ska stå som en punkt, inte flera")
            self.assertNotIn(key, numbered, "direktbeställda punkter får inte fylla ut en tio-grupp")
            self.assertIn(key, set(checker.logged_ids()))
        results = checker.evaluate({key: checker.SUGGESTIONS[key] for key in ("F61", "F62")})
        for row in results:
            self.assertTrue(row["built"], row["missing"])


if __name__ == "__main__":
    unittest.main()
