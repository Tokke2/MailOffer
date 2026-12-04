#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PIN-skydd för adressboken (förslag #F42).

En administratör sätter en PIN-kod som krävs för att lägga till eller ta
bort adresser. Testerna bevisar att koden aldrig sparas i klartext, att
fel kod inte släpper igenom något, att väntetid införs efter upprepade fel
och att vanlig läsning/användning av adresserna aldrig blockeras.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from core.addressbook_pin import (
    LOCKOUT_AFTER,
    PIN_FILE_NAME,
    PinStore,
    hash_pin,
    is_valid_pin_format,
    pin_path,
)


class PinFormatTests(unittest.TestCase):
    def test_only_digits_of_sane_length(self) -> None:
        for good in ("1234", "123456", "123456789012"):
            self.assertTrue(is_valid_pin_format(good), good)
        for bad in ("", "123", "1234567890123", "12ab", "  12 34", None, "①②③④"):
            self.assertFalse(is_valid_pin_format(bad), bad)


class PinStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.path = self.base / ".data" / PIN_FILE_NAME
        self.store = PinStore(self.base, path=self.path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_no_pin_means_no_lock(self) -> None:
        self.assertFalse(self.store.enabled)
        self.assertTrue(self.store.verify(""))
        self.assertEqual(self.store.require("add", "")[0], True)

    def test_set_pin_and_verify(self) -> None:
        ok, message = self.store.set_pin("4711")
        self.assertTrue(ok, message)
        self.assertTrue(self.store.enabled)
        self.assertTrue(self.store.verify("4711"))
        self.assertFalse(self.store.verify("0000"))
        self.assertFalse(self.store.verify(""))

    def test_pin_is_never_stored_in_plain_text(self) -> None:
        self.store.set_pin("9182")
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("9182", raw)
        data = json.loads(raw)
        self.assertIn("salt", data)
        self.assertGreaterEqual(int(data["iterations"]), 100_000)
        self.assertTrue(data["hash"])
        # Samma kod + salt ger samma hash (stabil), olika salt ger olika.
        self.assertEqual(hash_pin("9182", data["salt"], int(data["iterations"])), data["hash"])
        self.assertNotEqual(hash_pin("9182", "aa" * 16), data["hash"])

    def test_wrong_pin_blocks_add_and_delete(self) -> None:
        self.store.set_pin("2468")
        ok, message = self.store.require("add", "1111")
        self.assertFalse(ok)
        self.assertIn("Fel PIN", message)
        self.assertFalse(self.store.require("delete", "")[0])
        self.assertTrue(self.store.require("add", "2468")[0])
        self.assertTrue(self.store.require("delete", "2468")[0])

    def test_lockout_after_repeated_failures(self) -> None:
        self.store.set_pin("1357")
        for _ in range(LOCKOUT_AFTER):
            self.assertFalse(self.store.verify("9999"))
        locked, remaining = self.store.is_locked()
        self.assertTrue(locked)
        self.assertGreater(remaining, 0)
        # Även rätt kod avvisas under väntetiden.
        self.assertFalse(self.store.verify("1357"))
        ok, message = self.store.require("delete", "1357")
        self.assertFalse(ok)
        self.assertIn("vänta", message)

    def test_change_and_remove_require_current_pin(self) -> None:
        self.store.set_pin("1111")
        ok, _ = self.store.set_pin("2222", current_pin="0000")
        self.assertFalse(ok)
        self.assertTrue(self.store.verify("1111"))
        ok, _ = self.store.set_pin("2222", current_pin="1111")
        self.assertTrue(ok)
        self.assertTrue(self.store.verify("2222"))
        self.assertFalse(self.store.clear(current_pin="1111")[0])
        self.assertTrue(self.store.clear(current_pin="2222")[0])
        self.assertFalse(self.store.enabled)

    def test_status_text_is_helpful(self) -> None:
        self.assertIn("Inget PIN-skydd", self.store.describe())
        self.store.set_pin("4321")
        self.assertIn("PIN-skydd aktivt", self.store.describe())

    def test_pin_file_is_found_in_data_dir(self) -> None:
        self.store.set_pin("5555")
        self.assertTrue(self.path.is_file())
        self.assertEqual(pin_path(self.base), self.path)


class StoreGateTests(unittest.TestCase):
    """ContactStore ska respektera PIN-koden utan att blockera läsning."""

    def setUp(self) -> None:
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        try:
            from script.contacts_ui import Contact, ContactStore  # noqa: F401
        except Exception as exc:  # PyQt6 saknas i testmiljön
            self.skipTest(f"PyQt6 saknas: {exc}")
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.data = self.base / "adresslistor" / "contacts.json"
        self.pin_path = self.base / ".data" / PIN_FILE_NAME
        self.pin = PinStore(self.base, path=self.pin_path)
        self.Contact = Contact
        self.store = ContactStore(self.data, pin_store=self.pin)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_store_uses_pin_and_blocks_changes_but_not_reading(self) -> None:
        self.store.upsert("a@example.se", name="Anna")
        self.pin.set_pin("9876")
        self.assertTrue(self.store.pin_required())
        self.assertFalse(self.store.add(self.Contact(email="b@example.se")))
        self.assertFalse(self.store.delete("a@example.se"))
        # Rätt kod släpper igenom.
        self.assertTrue(self.store.add(self.Contact(email="c@example.se"), pin="9876"))
        self.assertTrue(self.store.delete("c@example.se", pin="9876"))
        # Läsning och användning påverkas aldrig.
        self.assertEqual(self.store.get("a@example.se").name, "Anna")
        self.assertEqual(len(self.store.all()), 1)

    def test_import_skips_new_addresses_without_pin(self) -> None:
        self.pin.set_pin("2468")
        stats = self.store.import_email_list_text("ny@example.se", category="Kunder")
        self.assertEqual(stats["added"], 0)
        self.assertEqual(stats["locked"], 1)
        stats = self.store.import_email_list_text(
            "ny@example.se", category="Kunder", pin="2468"
        )
        self.assertEqual(stats["added"], 1)
        self.assertEqual(stats["locked"], 0)


if __name__ == "__main__":
    unittest.main()
