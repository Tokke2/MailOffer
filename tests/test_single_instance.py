#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""En och endast en instans av appen får köra mot samma datafiler.

``core/single_instance.py`` (625 rader) hade inga tester alls. Det är den
modul som avgör om två appfönster kan skriva i samma ``contacts.json`` och
``email_settings.json`` samtidigt – ett klassiskt dataförlustscenario.

Testerna använder ett unikt appnamn per test, så de krockar aldrig med en
riktig app som råkar köra på maskinen och aldrig med varandra.
"""
from __future__ import annotations

import os
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.single_instance import SingleInstance, ensure_single_instance  # noqa: E402


def _name() -> str:
    """Unikt appnamn per test – inga krockar med verkliga instanser."""
    return f"MailOfferTest-{uuid.uuid4().hex[:12]}"


class SingleInstanceTests(unittest.TestCase):
    def test_first_instance_acquires_the_lock(self) -> None:
        instance = SingleInstance(_name())
        self.addCleanup(instance.release)
        self.assertTrue(instance.acquire())
        self.assertTrue(instance.acquired)

    def test_second_instance_is_refused(self) -> None:
        """Kärnan i skyddet: två instanser mot samma datafiler."""
        name = _name()
        first = SingleInstance(name)
        second = SingleInstance(name)
        self.addCleanup(first.release)
        self.addCleanup(second.release)
        self.assertTrue(first.acquire())
        self.assertFalse(second.acquire(), "en andra instans släpptes in")
        self.assertFalse(second.acquired)

    def test_lock_is_released_for_the_next_start(self) -> None:
        name = _name()
        first = SingleInstance(name)
        self.assertTrue(first.acquire())
        first.release()
        self.assertFalse(first.acquired)
        # Efter release ska appen kunna startas igen – annars låser den ute sig själv.
        second = SingleInstance(name)
        self.addCleanup(second.release)
        self.assertTrue(second.acquire(), "låset släpptes aldrig")

    def test_acquire_is_idempotent(self) -> None:
        """Två acquire() i samma instans får inte skapa två lås."""
        instance = SingleInstance(_name())
        self.addCleanup(instance.release)
        self.assertTrue(instance.acquire())
        self.assertTrue(instance.acquire())
        self.assertTrue(instance.acquired)

    def test_release_without_acquire_is_safe(self) -> None:
        instance = SingleInstance(_name())
        instance.release()  # ska inte kasta
        self.assertFalse(instance.acquired)

    def test_empty_name_still_gets_a_lock_file(self) -> None:
        instance = SingleInstance("   ")
        self.addCleanup(instance.release)
        self.assertEqual(instance.app_name, "EmailApp")
        self.assertTrue(instance.acquire())

    def test_unsafe_characters_are_sanitized(self) -> None:
        """Ett appnamn med snedstreck får inte skapa filer i andra mappar."""
        instance = SingleInstance("../../etc/passwd")
        self.addCleanup(instance.release)
        self.assertNotIn("/", instance._safe_name)
        self.assertNotIn("\\", instance._safe_name)
        self.assertNotIn("..", instance._safe_name)

    def test_lock_file_is_written_in_temp_directory(self) -> None:
        import tempfile

        instance = SingleInstance(_name())
        self.addCleanup(instance.release)
        instance.acquire()
        self.assertEqual(instance._lock_path.parent, Path(tempfile.gettempdir()))
        self.assertTrue(instance._lock_path.exists())

    def test_ensure_single_instance_returns_both_values(self) -> None:
        """Anroparen behöver instansen även när låset inte gick att få."""
        name = _name()
        acquired, instance = ensure_single_instance(name)
        self.addCleanup(instance.release)
        self.assertTrue(acquired)
        self.assertIsNotNone(instance)

        again, second = ensure_single_instance(name)
        self.addCleanup(second.release)
        self.assertFalse(again)
        self.assertIsNotNone(second, "instansen måste returneras för focus_existing()")

    def test_lock_file_contains_the_pid(self) -> None:
        instance = SingleInstance(_name())
        self.addCleanup(instance.release)
        instance.acquire()
        if instance._lock_mode != "flock":
            self.skipTest("flock används inte på den här plattformen")
        self.assertEqual(instance._lock_path.read_text().strip(), str(os.getpid()))


if __name__ == "__main__":
    unittest.main()
