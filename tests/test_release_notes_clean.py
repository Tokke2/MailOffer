#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Release-noten ska vara kort, sann och idempotent – byggd från repot."""

from __future__ import annotations

import unittest

from tools.build_release_notes import (
    build_history,
    default_note_for,
    readme_sections,
    render_clean_notes,
)


class CleanReleaseNotesTests(unittest.TestCase):
    def test_notes_are_small_and_well_formed(self) -> None:
        text = render_clean_notes(
            build_id="2026102376",
            version="1.0.0",
            sha="a" * 40,
            branch="arena/447b9635-mailoffer",
            note="Glastyp scrollar inte längre med mushjulet.",
        )
        # Den gamla noten var 62 000 tecken; den nya ska vara ett par kilobyte.
        self.assertLess(len(text), 4000)
        self.assertEqual(text.count("<!-- build:"), 1)
        self.assertIn("<!-- build: 2026102376 -->", text)
        self.assertEqual(text.count("# E-postofferten"), 1)
        self.assertIn("## BUILD2026102376", text)
        self.assertIn("Glastyp scrollar inte längre", text)
        self.assertIn("## ✨ Funktioner", text)
        self.assertIn("## Licens", text)

    def test_notes_are_idempotent(self) -> None:
        first = render_clean_notes(build_id="2026102376", sha="b" * 40, note="Samma.")
        second = render_clean_notes(build_id="2026102376", sha="b" * 40, note="Samma.")
        self.assertEqual(first, second)

    def test_notes_do_not_grow_between_builds(self) -> None:
        small = render_clean_notes(build_id="2026102377", sha="c" * 40, note="Bygg A.")
        again = render_clean_notes(build_id="2026102378", sha="d" * 40, note="Bygg B.")
        self.assertLess(abs(len(small) - len(again)), 500)

    def test_release_page_has_no_personal_data(self) -> None:
        text = render_clean_notes(
            build_id="2026102383", sha="e" * 40, note="Kort not utan personuppgifter."
        )
        # Inga betalnings-/personuppgifter på release-sidan (Swish, PayPal,
        # Ko-fi och e-postadresser hör till appen, inte till release-noten).
        lowered = text.lower()
        for forbidden in (
            "0721817177",
            "rickard3dprint",
            "ko-fi.com",
            "paypal",
            "swish",
            "rickard",
            "längkvist",
        ):
            self.assertNotIn(forbidden, lowered)
        self.assertNotRegex(text, r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

    def test_history_excludes_current_build_and_is_short(self) -> None:
        history = build_history(limit=5, skip_build="2026102376")
        self.assertLessEqual(len(history), 5)
        self.assertFalse(any("2026102376" in line for line in history))
        for line in history:
            self.assertTrue(line.startswith("- `"))

    def test_readme_sections_are_reused_verbatim(self) -> None:
        features, getting_started = readme_sections()
        self.assertTrue(features.startswith("## ✨ Funktioner"))
        self.assertIn("Kom igång", getting_started)

    def test_default_note_comes_from_the_build_commit(self) -> None:
        # CI-synken körs utan --note och ska då använda byggens egen
        # beskrivning, aldrig en tom "teknisk förbättring". (Historiken kan
        # vara grund vid utcheckningen – då hoppas kontrollen över.)
        note = default_note_for("2026102376")
        if not note:
            self.skipTest("grund git-historik i denna utcheckning")
        self.assertNotIn("Teknisk förbättring", note)
        # Alla kända bygg-ämnen beskriver ändringen, inte tomma ord.
        self.assertGreater(len(note), 10)

    def test_swedish_note_trailer_wins_over_ascii_subject(self) -> None:
        import subprocess

        from tools import build_release_notes as brn

        fake_log = (
            "BUILD 2099000001: ascii utan prickar\x00"
            "Co-authored-by: x <x@example.com>\n"
            "Not: Riktig svensk beskrivning med å, ä och ö.\n\x01"
        )
        real_run = subprocess.run

        def fake(*args, **kwargs):  # noqa: ANN001, ARG001
            class Done:
                stdout = fake_log
                returncode = 0

            return Done()

        subprocess.run = fake
        try:
            note = brn.default_note_for("2099000001")
        finally:
            subprocess.run = real_run
        self.assertEqual(note, "Riktig svensk beskrivning med å, ä och ö.")

    def test_default_note_is_empty_for_unknown_build(self) -> None:
        self.assertEqual(default_note_for("9999999999", sha=""), "")

    def test_plain_note_becomes_a_bullet(self) -> None:
        text = render_clean_notes(build_id="2026102379", note="Ingen punkt här")
        self.assertIn("- Ingen punkt här", text)


if __name__ == "__main__":
    unittest.main()
