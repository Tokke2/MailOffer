#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regressionstester: mallens platshållare ska fyllas i och synas i offerten.

Användaren rapporterade två saker om glastypen:

1. "vid val av mall, Vindruta.docx" – vid mallval ska glastypen vara
   förvald på Vindruta.
2. "men om man byter i rullgardinsmenyn så ändras texten i offerten" –
   byter man till Bakruta ska offertens text följa med.

Felet var att ``_read_template()`` anropade ``parse_subject_and_body`` med
``replacements={}``, vilket **raderade** ``::ruta::`` (och ``::modell::``,
``::reg::``) redan när mallen laddades. Då stod "Glastyp: " tomt hur man än
valde i menyn – det fanns ingen platshållare kvar att fylla i.

Dessa tester är Qt-fria och bevisar att platshållarna behålls och att
texten ändras när värdet ändras.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from script.templates import (  # noqa: E402
    PLACEHOLDER_DROPDOWNS,
    apply_placeholders,
    parse_subject_and_body,
)

TEMPLATE = """ÄMNE: Offertförfrågan ::ruta:: – ::modell:: (::reg::)

INNEHÅLL:
Hej,

Vi önskar pris och leveranstid på följande glas:

Bilmodell: ::modell::
Reg.nr: ::reg::
Glastyp: ::ruta::

Kommentar: ::kommentar::

Tack på förhand!
"""


class TemplateKeepsPlaceholdersTests(unittest.TestCase):
    """Mallen ska laddas MED platshållarna kvar (keep_unknown=True)."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.path = self.root / "Vindruta.txt"
        self.path.write_text(TEMPLATE, encoding="utf-8")

    def test_template_is_loaded_with_placeholders_intact(self) -> None:
        subject, body = parse_subject_and_body(
            self.path,
            replacements={},
            include_english=False,
            remove_lines_with_missing=False,
            keep_unknown=True,
        )
        for token in ("::ruta::", "::modell::", "::reg::", "::kommentar::"):
            self.assertIn(token, body, f"{token} försvann när mallen laddades")
        self.assertIn("::ruta::", subject, "ämnesraden tappade glastypen")

    def test_without_keep_unknown_placeholders_would_be_erased(self) -> None:
        """Visar det gamla felet: utan keep_unknown raderas platshållarna."""
        _subject, body = parse_subject_and_body(
            self.path,
            replacements={},
            include_english=False,
            remove_lines_with_missing=False,
        )
        self.assertNotIn("::ruta::", body)
        self.assertIn("Glastyp: \n", body, "platshållaren blev tom text")

    def test_changing_glass_type_changes_the_quote_text(self) -> None:
        _subject, body = parse_subject_and_body(
            self.path, replacements={}, keep_unknown=True
        )
        rendered = {
            value: apply_placeholders(body, {"ruta": value})
            for value in ("Vindruta", "Bakruta", "Taklucka / Panoramatak")
        }
        self.assertIn("Glastyp: Vindruta", rendered["Vindruta"])
        self.assertIn("Glastyp: Bakruta", rendered["Bakruta"])
        self.assertIn("Glastyp: Taklucka / Panoramatak", rendered["Taklucka / Panoramatak"])
        self.assertEqual(
            len(set(rendered.values())), 3, "texten ändrades inte mellan valen"
        )

    def test_every_glass_type_renders_without_leftover_tokens(self) -> None:
        _subject, body = parse_subject_and_body(
            self.path, replacements={}, keep_unknown=True
        )
        for value in PLACEHOLDER_DROPDOWNS["ruta"]:
            with self.subTest(glass_type=value):
                out = apply_placeholders(body, {"ruta": value})
                self.assertIn(f"Glastyp: {value}", out)
                self.assertNotIn("::ruta::", out)

    def test_default_glass_type_is_windshield(self) -> None:
        self.assertEqual(PLACEHOLDER_DROPDOWNS["ruta"][0], "Vindruta")
        self.assertEqual(len(PLACEHOLDER_DROPDOWNS["ruta"]), 13)


class DocxTemplateTests(unittest.TestCase):
    """Vindruta.docx – den mall användaren faktiskt väljer – ska bete sig likadant."""

    def setUp(self) -> None:
        try:
            from script.templates import create_template  # noqa: F401
        except Exception as exc:  # python-docx saknas
            self.skipTest(f"python-docx otillgängligt: {exc}")
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def test_docx_keeps_placeholders_and_follows_the_dropdown(self) -> None:
        from script.templates import create_template

        path = self.root / "Vindruta.docx"
        create_template(
            path,
            "Offertförfrågan ::ruta:: – ::modell::",
            "Hej!\nGlastyp: ::ruta::\nBil: ::modell::\n",
            overwrite=True,
        )
        subject, body = parse_subject_and_body(
            str(path),
            replacements={},
            include_english=False,
            remove_lines_with_missing=False,
            keep_unknown=True,
        )
        self.assertIn("::ruta::", subject)
        self.assertIn("::ruta::", body)
        self.assertIn("Glastyp: Vindruta", apply_placeholders(body, {"ruta": "Vindruta"}))
        self.assertIn("Glastyp: Bakruta", apply_placeholders(body, {"ruta": "Bakruta"}))


class ReadTemplateWiringTests(unittest.TestCase):
    """``MainWindow._read_template`` måste skicka keep_unknown=True."""

    def test_read_template_source_keeps_unknown_placeholders(self) -> None:
        source = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
        start = source.index("def _read_template")
        end = source.index("def ", start + 10)
        block = source[start:end]
        self.assertIn("keep_unknown=True", block)
        self.assertNotIn("replacements=self._get_ph()", block)


if __name__ == "__main__":
    unittest.main()
