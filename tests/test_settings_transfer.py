#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F38) Export/import av enbart inställningar – utan hemligheter."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import settings_transfer  # noqa: E402


class SecretFilterTests(unittest.TestCase):
    def test_password_is_never_exported(self) -> None:
        picked = settings_transfer.select_settings({
            "smtp_server": "smtp.gmail.com",
            "password": "hemligt",
            "username": "nisse",
        })
        self.assertIn("smtp_server", picked)
        self.assertNotIn("password", picked)

    def test_profile_passwords_are_stripped(self) -> None:
        picked = settings_transfer.select_settings({
            "sender_profiles": [
                {"id": "p1", "email": "a@example.se", "password": "hemligt"},
            ]
        })
        self.assertNotIn("password", picked["sender_profiles"][0])

    def test_contacts_are_not_settings(self) -> None:
        picked = settings_transfer.select_settings({
            "smtp_server": "x",
            "contacts": [{"email": "kund@example.com"}],
            "sent_history": [{"subject": "Hej"}],
        })
        self.assertEqual(set(picked), {"smtp_server"})

    def test_nested_secret_keys_are_removed(self) -> None:
        picked = settings_transfer.select_settings({
            "rules": {"a": {"pin_hash": "abc", "keep": 1}},
        })
        self.assertEqual(picked["rules"], {"a": {"keep": 1}})


class PackageTests(unittest.TestCase):
    def test_package_marks_that_secrets_are_absent(self) -> None:
        package = settings_transfer.build_package({"smtp_port": 587})
        self.assertFalse(package["contains_secrets"])
        self.assertEqual(package["format"], settings_transfer.MAGIC)

    def test_round_trip_through_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "paket.json"
            package = settings_transfer.build_package(
                {"smtp_port": 587, "default_template": "Vindruta.docx"}
            )
            settings_transfer.write_package(package, target)
            meta, settings = settings_transfer.read_package(target)
            self.assertEqual(settings["smtp_port"], 587)
            self.assertEqual(meta["format_version"], settings_transfer.FORMAT_VERSION)

    def test_foreign_json_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "annan.json"
            target.write_text(json.dumps({"hej": 1}), encoding="utf-8")
            with self.assertRaises(ValueError):
                settings_transfer.read_package(target)

    def test_broken_json_is_rejected_with_a_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "trasig.json"
            target.write_text("{inte json", encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                settings_transfer.read_package(target)
            self.assertIn("JSON", str(caught.exception))

    def test_missing_file_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            settings_transfer.read_package("/finns/inte/paket.json")

    def test_a_tampered_file_cannot_smuggle_in_a_password(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "manipulerad.json"
            target.write_text(json.dumps({
                "format": settings_transfer.MAGIC,
                "settings": {"smtp_server": "x", "password": "ont"},
            }), encoding="utf-8")
            _meta, settings = settings_transfer.read_package(target)
            self.assertNotIn("password", settings)


class DiffTests(unittest.TestCase):
    def test_diff_reports_new_changed_and_same(self) -> None:
        new, changed, same = settings_transfer.diff_keys(
            {"a": 1, "b": 2}, {"a": 1, "b": 3, "c": 4}
        )
        self.assertEqual(new, ["c"])
        self.assertEqual(changed, ["b"])
        self.assertEqual(same, ["a"])

    def test_diff_tolerates_bad_input(self) -> None:
        new, changed, same = settings_transfer.diff_keys(None, None)  # type: ignore[arg-type]
        self.assertEqual((new, changed, same), ([], [], []))

    def test_summary_mentions_counts(self) -> None:
        text = settings_transfer.summarise(
            {"exported_at": "2026-11-24T12:00:00", "build_id": "2026102404"},
            ["a"], ["b", "c"],
        )
        self.assertIn("1 nya", text)
        self.assertIn("2 ändrade", text)

    def test_summary_without_changes(self) -> None:
        text = settings_transfer.summarise({}, [], [])
        self.assertIn("inga ändringar", text)


if __name__ == "__main__":
    unittest.main()
