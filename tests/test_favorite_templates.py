#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F54) Favoritmallar (★) per avsändarprofil."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import favorite_templates as fav  # noqa: E402


class NormaliseTests(unittest.TestCase):
    def test_broken_storage_gives_empty_result(self) -> None:
        # En enskild sträng tolkas däremot som ett mallnamn (se nedan).
        for bad in (None, 42, [], True, {"": ["A.docx"]}, {"p1": 42}):
            self.assertEqual(fav.normalise(bad), {}, f"fel för {bad!r}")

    def test_a_single_name_is_accepted(self) -> None:
        self.assertEqual(
            fav.normalise({"p1": "Vindruta.docx"}),
            {"p1": ["Vindruta.docx"]},
        )

    def test_duplicates_and_blanks_are_removed(self) -> None:
        data = fav.normalise({"p1": [" A.docx ", "A.docx", "", None]})
        self.assertEqual(data["p1"], ["A.docx"])

    def test_storage_is_capped(self) -> None:
        names = [f"Mall{i}.docx" for i in range(20)]
        data = fav.normalise({"p1": names})
        self.assertEqual(len(data["p1"]), fav.MAX_FAVORITES)


class ToggleTests(unittest.TestCase):
    def test_toggle_adds_then_removes(self) -> None:
        data, is_fav = fav.toggle({}, "p1", "Vindruta.docx")
        self.assertTrue(is_fav)
        self.assertEqual(fav.favorites_for(data, "p1"), ["Vindruta.docx"])
        data, is_fav = fav.toggle(data, "p1", "Vindruta.docx")
        self.assertFalse(is_fav)
        self.assertEqual(fav.favorites_for(data, "p1"), [])

    def test_profiles_are_kept_apart(self) -> None:
        data, _ = fav.toggle({}, "p1", "A.docx")
        self.assertEqual(fav.favorites_for(data, "p2"), [])
        self.assertTrue(fav.is_favorite(data, "p1", "A.docx"))
        self.assertFalse(fav.is_favorite(data, "p2", "A.docx"))

    def test_full_list_is_refused_with_an_explanation(self) -> None:
        raw: object = {}
        for i in range(fav.MAX_FAVORITES):
            raw, _ = fav.toggle(raw, "p1", f"Mall{i}.docx")
        with self.assertRaises(ValueError) as caught:
            fav.toggle(raw, "p1", "EnTill.docx")
        self.assertIn(str(fav.MAX_FAVORITES), str(caught.exception))

    def test_empty_input_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            fav.toggle({}, "", "A.docx")
        with self.assertRaises(ValueError):
            fav.toggle({}, "p1", "   ")

    def test_original_is_not_mutated(self) -> None:
        original = {"p1": ["A.docx"]}
        fav.toggle(original, "p1", "B.docx")
        self.assertEqual(original, {"p1": ["A.docx"]})


class OrderTests(unittest.TestCase):
    def test_favorites_come_first_with_a_star(self) -> None:
        ordered = fav.order(
            ["B.docx", "Vindruta.docx", "A.docx"], ["Vindruta.docx"]
        )
        self.assertEqual(ordered[0], "★ Vindruta.docx")
        self.assertEqual(ordered[1:], ["A.docx", "B.docx"])

    def test_no_favorites_gives_alphabetical_order(self) -> None:
        self.assertEqual(
            fav.order(["b.docx", "A.docx"], []), ["A.docx", "b.docx"]
        )

    def test_missing_favorite_is_ignored(self) -> None:
        self.assertEqual(fav.order(["A.docx"], ["Saknas.docx"]), ["A.docx"])

    def test_star_can_be_stripped(self) -> None:
        self.assertEqual(fav.strip_star("★ Vindruta.docx"), "Vindruta.docx")
        self.assertEqual(fav.strip_star("Vindruta.docx"), "Vindruta.docx")


if __name__ == "__main__":
    unittest.main()
