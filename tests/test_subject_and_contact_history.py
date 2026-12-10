#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F60) Ämnesförslag och (#F58) kontaktens historik."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import contact_history, subject_suggestions  # noqa: E402


class SubjectSuggestionTests(unittest.TestCase):
    def test_newest_subject_comes_first(self) -> None:
        rows = [{"subject": "Äldre"}, {"subject": "Nyare"}]
        self.assertEqual(
            subject_suggestions.suggestions_from_history(rows),
            ["Nyare", "Äldre"],
        )

    def test_duplicates_are_collapsed(self) -> None:
        rows = [{"subject": "Ruta"}, {"subject": "ruta"}, {"subject": "Annat"}]
        result = subject_suggestions.suggestions_from_history(rows)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], "Annat")

    def test_limit_is_respected(self) -> None:
        rows = [{"subject": f"Ämne {i}"} for i in range(50)]
        self.assertEqual(len(subject_suggestions.suggestions_from_history(rows)), 10)
        self.assertEqual(
            len(subject_suggestions.suggestions_from_history(rows, limit=3)), 3
        )

    def test_prefix_filters_case_insensitively(self) -> None:
        rows = [{"subject": "Offert ruta"}, {"subject": "Bekräftelse"}]
        self.assertEqual(
            subject_suggestions.suggestions_from_history(rows, prefix="offert"),
            ["Offert ruta"],
        )

    def test_garbage_rows_are_ignored(self) -> None:
        rows = [None, "text", {"subject": None}, {"subject": "  ab  "},
                {"subject": "Riktigt ämne"}]
        self.assertEqual(
            subject_suggestions.suggestions_from_history(rows),  # type: ignore[arg-type]
            ["Riktigt ämne"],
        )

    def test_line_breaks_are_flattened(self) -> None:
        rows = [{"subject": "Offert\n  ruta"}]
        self.assertEqual(
            subject_suggestions.suggestions_from_history(rows),
            ["Offert ruta"],
        )

    def test_empty_history_gives_empty_list(self) -> None:
        self.assertEqual(subject_suggestions.suggestions_from_history([]), [])
        self.assertEqual(subject_suggestions.suggestions_from_history(None), [])  # type: ignore[arg-type]

    def test_apply_completes_a_started_word(self) -> None:
        self.assertEqual(
            subject_suggestions.apply_suggestion("Offert", "Offert vindruta"),
            "Offert vindruta",
        )

    def test_apply_keeps_existing_text(self) -> None:
        self.assertEqual(
            subject_suggestions.apply_suggestion("Hej", "Offert"),
            "Hej Offert",
        )

    def test_apply_on_empty_field(self) -> None:
        self.assertEqual(subject_suggestions.apply_suggestion("", "Offert"), "Offert")
        self.assertEqual(subject_suggestions.apply_suggestion("Hej", ""), "Hej")


class ContactHistoryTests(unittest.TestCase):
    ROWS = [
        {
            "timestamp": "2026-11-01T09:00:00",
            "subject": "Första",
            "to": ["kund@example.com"],
            "success": True,
            "elapsed_seconds": 2,
        },
        {
            "timestamp": "2026-11-20T10:00:00",
            "subject": "Andra",
            "to": ["Kund <KUND@example.com>"],
            "success": False,
            "elapsed_seconds": 5,
        },
        {
            "timestamp": "2026-11-21T11:00:00",
            "subject": "Annans",
            "to": ["nagon@example.org"],
            "success": True,
        },
    ]

    def test_only_this_address_is_included(self) -> None:
        rows = contact_history.rows_for("kund@example.com", self.ROWS)
        self.assertEqual([row["amne"] for row in rows], ["Andra", "Första"])

    def test_case_and_display_name_are_handled(self) -> None:
        rows = contact_history.rows_for(" KUND@example.com ", self.ROWS)
        self.assertEqual(len(rows), 2)

    def test_bcc_recipients_count(self) -> None:
        rows = contact_history.rows_for(
            "dold@example.com",
            [{"timestamp": "2026-11-01T09:00:00", "bcc": ["dold@example.com"]}],
        )
        self.assertEqual(len(rows), 1)

    def test_delivered_recipients_count(self) -> None:
        rows = contact_history.rows_for(
            "lev@example.com",
            [{"delivered_recipients": ["lev@example.com"], "success": True}],
        )
        self.assertEqual(len(rows), 1)

    def test_limit_is_respected(self) -> None:
        rows = contact_history.rows_for("kund@example.com", self.ROWS, limit=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["amne"], "Andra")

    def test_unknown_address_gives_empty_list(self) -> None:
        self.assertEqual(contact_history.rows_for("ingen@example.com", self.ROWS), [])
        self.assertEqual(contact_history.rows_for("", self.ROWS), [])

    def test_missing_subject_gets_a_placeholder(self) -> None:
        rows = contact_history.rows_for(
            "a@example.se", [{"to": ["a@example.se"], "timestamp": "2026-11-01T09:00:00"}]
        )
        self.assertEqual(rows[0]["amne"], "(inget ämne)")

    def test_broken_timestamp_does_not_crash(self) -> None:
        rows = contact_history.rows_for(
            "a@example.se", [{"to": ["a@example.se"], "timestamp": "igår"}]
        )
        self.assertEqual(rows[0]["datum"], "")

    def test_summary_counts_successes(self) -> None:
        rows = contact_history.rows_for("kund@example.com", self.ROWS)
        text = contact_history.summary(rows)
        self.assertIn("1 lyckade", text)

    def test_summary_without_history(self) -> None:
        self.assertIn(
            "Inga tidigare utskick", contact_history.summary([])
        )


if __name__ == "__main__":
    unittest.main()
