#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för #F24 (ångra borttagning) och #F55 (bilagsmätare).

#F24: Ett felklick i adressboken ska inte kräva återställning från backup.
Tidsfönstret är 30 sekunder – efter det är borttagningen slutgiltig.

#F55: Totalstorleken ska synas medan man fyller i, inte först när utskicket
avvisas vid sändning.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.undo_slot import DEFAULT_WINDOW_SECONDS, UndoSlot  # noqa: E402

try:
    from script.contacts_ui import Contact, ContactStore  # noqa: E402

    HAS_QT = True
except Exception:  # PyQt6 saknas i den här miljön
    HAS_QT = False


class UndoSlotTests(unittest.TestCase):
    """Själva tidslogiken – Qt-fri, så den verifieras i varje miljö."""

    @staticmethod
    def _clock_at(seconds: float):
        import datetime as dt

        base = dt.datetime(2026, 11, 24, 12, 0, 0)

        class Clock:
            offset = 0.0

            def __call__(self) -> dt.datetime:
                return base + dt.timedelta(seconds=self.offset)

        return Clock()

    def test_nothing_is_armed_initially(self) -> None:
        slot = UndoSlot()
        self.assertFalse(slot.armed)
        self.assertIsNone(slot.take())

    def test_remember_arms_the_slot(self) -> None:
        slot = UndoSlot()
        slot.remember("kontakt@example.com")
        self.assertTrue(slot.armed)
        self.assertEqual(slot.peek(), "kontakt@example.com")

    def test_take_returns_the_item_once(self) -> None:
        slot = UndoSlot()
        slot.remember("a@example.se")
        self.assertEqual(slot.take(), "a@example.se")
        self.assertIsNone(slot.take())

    def test_window_expires(self) -> None:
        clock = self._clock_at(0)
        slot = UndoSlot(30, clock=clock)
        slot.remember("a@example.se")
        clock.offset = 31
        self.assertIsNone(slot.take(), "en borttagning kunde ångras efter fönstret")

    def test_inside_the_window_it_still_works(self) -> None:
        clock = self._clock_at(0)
        slot = UndoSlot(30, clock=clock)
        slot.remember("a@example.se")
        clock.offset = 29
        self.assertEqual(slot.take(), "a@example.se")

    def test_seconds_left_counts_down(self) -> None:
        clock = self._clock_at(0)
        slot = UndoSlot(30, clock=clock)
        slot.remember("a@example.se")
        self.assertEqual(slot.seconds_left(), 30)
        clock.offset = 12
        self.assertEqual(slot.seconds_left(), 18)

    def test_second_removal_replaces_the_first(self) -> None:
        slot = UndoSlot()
        slot.remember("forsta")
        slot.remember("andra")
        self.assertEqual(slot.take(), "andra")

    def test_window_is_clamped_to_at_least_one_second(self) -> None:
        self.assertGreaterEqual(UndoSlot(0).window_seconds, 1)
        self.assertGreaterEqual(UndoSlot("trasigt").window_seconds, 1)

    def test_default_window_is_30_seconds(self) -> None:
        self.assertEqual(DEFAULT_WINDOW_SECONDS, 30)

    def test_clear_disarms(self) -> None:
        slot = UndoSlot()
        slot.remember("a@example.se")
        slot.clear()
        self.assertFalse(slot.armed)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar lagringstesterna")
class ContactUndoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ContactStore(Path(self.tmp.name) / "contacts.json")

    def _add(self, email: str, name: str = "") -> None:
        self.assertTrue(self.store.add(Contact(email=email, name=name)))

    def test_nothing_to_undo_initially(self) -> None:
        self.assertIsNone(self.store.pending_undo())
        self.assertIsNone(self.store.undo_delete())

    def test_deleted_contact_can_be_restored(self) -> None:
        self._add("leverantor@example.com", "Glas AB")
        self.assertTrue(self.store.delete("leverantor@example.com"))
        self.assertEqual(self.store.count(), 0)

        restored = self.store.undo_delete()

        self.assertIsNotNone(restored)
        self.assertEqual(restored.email, "leverantor@example.com")
        self.assertEqual(self.store.count(), 1)
        self.assertEqual(self.store.get("leverantor@example.com").name, "Glas AB")

    def test_undo_works_only_once(self) -> None:
        self._add("a@example.se")
        self.store.delete("a@example.se")
        self.assertIsNotNone(self.store.undo_delete())
        self.assertIsNone(self.store.undo_delete(), "samma borttagning ångrades två gånger")

    def test_undo_is_persisted_to_disk(self) -> None:
        """Återställningen måste överleva en omstart, annars är den illusorisk."""
        self._add("kvar@example.se")
        self.store.delete("kvar@example.se")
        self.store.undo_delete()
        reloaded = ContactStore(Path(self.tmp.name) / "contacts.json")
        self.assertIsNotNone(reloaded.get("kvar@example.se"))

    def test_undo_window_expires(self) -> None:
        import datetime as dt

        self._add("gammal@example.se")
        self.store.delete("gammal@example.se")
        # Flytta tidsstämpeln bakåt förbi fönstret.
        contact, _ = self.store._last_deleted
        self.store._last_deleted = (
            contact,
            dt.datetime.now() - dt.timedelta(seconds=ContactStore.UNDO_WINDOW_SECONDS + 5),
        )
        self.assertIsNone(self.store.pending_undo())
        self.assertIsNone(self.store.undo_delete())

    def test_undo_window_is_30_seconds(self) -> None:
        self.assertEqual(ContactStore.UNDO_WINDOW_SECONDS, 30)

    def test_deleting_another_contact_replaces_the_undo(self) -> None:
        self._add("forsta@example.se")
        self._add("andra@example.se")
        self.store.delete("forsta@example.se")
        self.store.delete("andra@example.se")
        restored = self.store.undo_delete()
        self.assertEqual(restored.email, "andra@example.se")
        self.assertIsNone(self.store.get("forsta@example.se"))

    def test_failed_delete_does_not_arm_undo(self) -> None:
        self.assertFalse(self.store.delete("finns-inte@example.se"))
        self.assertIsNone(self.store.pending_undo())


class SizeFormatTests(unittest.TestCase):
    """#F55: läsbar storlek på bilagorna."""

    def _fmt(self, value: int) -> str:
        source = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
        start = source.index("def _format_size")
        end = source.index("def _attachment_key")
        namespace: dict = {}
        exec(source[start:end], namespace)  # noqa: S102 - testar ren funktion
        return namespace["_format_size"](value)

    def test_bytes(self) -> None:
        self.assertEqual(self._fmt(0), "0 B")
        self.assertEqual(self._fmt(900), "900 B")

    def test_kilobytes_use_swedish_decimal_comma(self) -> None:
        self.assertEqual(self._fmt(42_300), "41,3 kB")

    def test_megabytes(self) -> None:
        self.assertEqual(self._fmt(4_404_019), "4,2 MB")
        self.assertEqual(self._fmt(52_428_800), "50,0 MB")

    def test_garbage_does_not_crash(self) -> None:
        self.assertEqual(self._fmt(None), "0 B")
        self.assertEqual(self._fmt("abc"), "0 B")


if __name__ == "__main__":
    unittest.main()
