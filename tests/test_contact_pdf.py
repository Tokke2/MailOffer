#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tryckvänlig kontaktlista som PDF (förslag #F43).

Funktionen ska vara helt lokal, aldrig röra kontakterna och fungera även
när Qt:s PDF-skrivare inte finns (då med ett tydligt fel i stället för en
krasch).
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from core.contact_pdf import (
    PdfUnavailable,
    header_lines,
    normalise_rows,
    render_rows_text,
    split_columns,
    write_contacts_pdf,
)

try:  # PyQt6 finns bara på utvecklingsmaskinen/CI med GUI-paket
    from PyQt6.QtWidgets import QApplication  # noqa: F401

    HAS_QT = True
except Exception:
    HAS_QT = False


class ContactPdfLayoutTests(unittest.TestCase):
    """Ren logik – körs alltid, utan Qt."""

    def test_rows_are_normalised_and_sorted(self) -> None:
        rows = normalise_rows(
            [
                {"name": "Bertil", "email": "bertil@example.se", "language": "en"},
                {"namn": "Anna", "epost": "anna@example.se"},
                {"email": ""},  # utan adress hoppas över
            ]
        )
        self.assertEqual(
            rows,
            [
                ("Anna", "anna@example.se", "SV"),
                ("Bertil", "bertil@example.se", "EN"),
            ],
        )

    def test_rows_from_objects(self) -> None:
        class _Contact:
            def __init__(self, name, email, language="sv"):
                self.name = name
                self.email = email
                self.language = language

        rows = normalise_rows([_Contact("Cia", "cia@example.se", "en")])
        self.assertEqual(rows, [("Cia", "cia@example.se", "EN")])

    def test_columns_are_balanced(self) -> None:
        rows = [(f"Kund {i}", f"k{i}@example.se", "SV") for i in range(5)]
        left, right = split_columns(rows)
        self.assertEqual((len(left), len(right)), (3, 2))
        self.assertEqual(left + right, rows)
        self.assertEqual(split_columns([]), ([], []))

    def test_header_shows_count_and_date(self) -> None:
        lines = header_lines("Kunder", 12, "2026-11-24")
        self.assertEqual(lines[0], "Kunder")
        self.assertIn("12 adresser", lines[1])
        self.assertIn("2026-11-24", lines[1])
        # Utan kategori blir rubriken läsbar i stället för tom.
        self.assertEqual(header_lines("", 0)[0], "Alla kontakter")

    def test_text_render_contains_every_address(self) -> None:
        rows = normalise_rows([{"name": "Anna", "email": "anna@example.se"}])
        text = render_rows_text(rows)[0]
        self.assertIn("Anna", text)
        self.assertIn("anna@example.se", text)
        self.assertIn("[SV]", text)


class ContactPdfFileTests(unittest.TestCase):
    def setUp(self) -> None:
        if not HAS_QT:
            self.skipTest("PyQt6 saknas i testmiljön")

    def test_writes_a_real_pdf_and_leaves_contacts_untouched(self) -> None:
        contacts = [
            {"name": "Anna Andersson", "email": "anna@example.se", "language": "sv"},
            {"name": "Bertil", "email": "bertil@example.com", "language": "en"},
        ]
        snapshot = [dict(item) for item in contacts]
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "kontakter.pdf"
            result = write_contacts_pdf(target, contacts, category="Kunder")
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 500)
            self.assertEqual(result.read_bytes()[:5], b"%PDF-")
        self.assertEqual(contacts, snapshot, "kontakterna får aldrig ändras")

    def test_temporary_write_failure_is_reported_cleanly(self) -> None:
        """En fil som inte går att skriva ska ge ett fel – inte krascha appen."""
        with tempfile.TemporaryDirectory() as folder:
            blocker = Path(folder) / "blockerad"
            blocker.write_text("inte en katalog", encoding="utf-8")
            with self.assertRaises((OSError, PdfUnavailable)):
                write_contacts_pdf(blocker / "kontakter.pdf", [])

    def test_missing_qt_gives_a_clear_error(self) -> None:
        """Utan Qt ska appen få ett tydligt fel att visa, inte en krasch."""
        import builtins

        import core.contact_pdf as module

        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name.startswith("PyQt6"):
                raise ImportError("PyQt6 saknas")
            return real_import(name, *args, **kwargs)

        builtins.__import__ = fake_import
        try:
            with tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(PdfUnavailable):
                    module.write_contacts_pdf(Path(folder) / "x.pdf", [])
        finally:
            builtins.__import__ = real_import


if __name__ == "__main__":
    unittest.main()
