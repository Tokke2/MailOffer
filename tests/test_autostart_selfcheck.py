#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F66) Autostarten verifieras och lagas – varje start.

Kravet från användaren är "100 % fungerande autostart". Det som går att
garantera i kod är att appen **kontrollerar** att posten finns och pekar rätt,
och registrerar om den när den inte gör det. Windows egna blockeringar
(Autostart-appar, StartupApproved, gruppolicy) läses bara av – de kringgås
aldrig, och därför måste de ge ett eget, tydligt statusvärde.

Testerna använder en påhittad inställningsobjekt, så de kräver varken Qt eller
Windows.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import desktop_startup  # noqa: E402


class FakeSettings:
    """Minsta möjliga inställningsobjekt – bara det autostarten rör."""

    def __init__(
        self,
        *,
        wanted: bool = True,
        classification: str = "correct",
        blocked: bool = False,
        enabled=True,
        command: str = '"C:\\Python\\pythonw.exe" "C:\\MailOffer\\main.pyw"',
        repair_to: str | None = None,
        raise_on_get: bool = False,
    ) -> None:
        self.values = {"autostart": wanted}
        self.classification = classification
        self.blocked = blocked
        self.enabled = enabled
        self.command = command
        self.repair_to = repair_to
        self.raise_on_get = raise_on_get
        self.repair_calls = 0
        self.saved = 0

    def get(self, key, default=None):
        if self.raise_on_get:
            raise RuntimeError("trasig inställningsfil")
        return self.values.get(key, default)

    def set(self, key, value):
        self.values[key] = value

    def save(self):
        self.saved += 1
        return True

    def get_autostart_info(self):
        return {
            "wanted": bool(self.values.get("autostart", False)),
            "classification": self.classification,
            "os_blocked": self.blocked,
            "os_enabled": self.enabled,
            "command": self.command,
        }

    def set_autostart(self, enabled: bool):
        self.repair_calls += 1
        self.values["autostart"] = bool(enabled)
        if self.repair_to is not None:
            self.classification = self.repair_to
        return True


class AutostartHealthTests(unittest.TestCase):
    def test_correct_post_is_healthy(self) -> None:
        health = desktop_startup.autostart_health(FakeSettings())
        self.assertTrue(health["healthy"])
        self.assertTrue(health["wanted"])

    def test_disabled_autostart_is_not_unhealthy(self) -> None:
        health = desktop_startup.autostart_health(FakeSettings(wanted=False))
        self.assertFalse(health["healthy"])
        self.assertFalse(health["wanted"])

    def test_unreadable_settings_give_failed_instead_of_crash(self) -> None:
        report = desktop_startup.ensure_autostart(FakeSettings(raise_on_get=True))
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_FAILED)
        self.assertIn("kunde inte läsas", report["message"].lower())


class EnsureAutostartTests(unittest.TestCase):
    def test_off_when_user_turned_it_off(self) -> None:
        settings = FakeSettings(wanted=False)
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_OFF)
        self.assertEqual(settings.repair_calls, 0, "avstängd autostart ska inte slås på")

    def test_ok_when_registration_is_correct(self) -> None:
        settings = FakeSettings()
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_OK)
        self.assertTrue(report["healthy"])
        self.assertEqual(settings.repair_calls, 0)
        self.assertIn("Autostart verifierad", report["message"])

    def test_missing_registration_is_repaired(self) -> None:
        settings = FakeSettings(classification="missing", repair_to="correct")
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_REPAIRED)
        self.assertTrue(report["repaired"])
        self.assertTrue(report["healthy"])
        self.assertEqual(settings.repair_calls, 1)

    def test_stale_path_is_repaired(self) -> None:
        """Uppdatering som flyttat filerna får inte lämna en död post."""
        settings = FakeSettings(classification="stale", repair_to="correct")
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_REPAIRED)

    def test_blocked_by_windows_is_reported_not_bypassed(self) -> None:
        settings = FakeSettings(classification="missing", blocked=True)
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_BLOCKED)
        self.assertFalse(report["healthy"])
        self.assertEqual(settings.repair_calls, 0, "blockering får aldrig kringgås")
        self.assertIn("Ingen blockering har kringgåtts", report["message"])

    def test_blocked_after_repair_is_reported(self) -> None:
        settings = FakeSettings(classification="missing", repair_to="blocked_hint")
        settings.blocked = False

        def repair(enabled: bool) -> bool:  # blockeras först efter försöket
            settings.repair_calls += 1
            settings.blocked = True
            return True

        settings.set_autostart = repair  # type: ignore[assignment]
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_BLOCKED)

    def test_blocked_in_windows_settings_apps_is_reported(self) -> None:
        """os_enabled=False är också en blockering – inte ett fel att laga."""
        settings = FakeSettings(classification="correct", enabled=False)
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_FAILED)
        self.assertFalse(report["healthy"])

    def test_repair_that_does_not_help_ends_as_failed(self) -> None:
        settings = FakeSettings(classification="wrong_path")
        report = desktop_startup.ensure_autostart(settings)
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_FAILED)
        self.assertEqual(settings.repair_calls, 2, "två försök, sedan tydligt besked")
        self.assertIn("Kontrollera/reparera autostart", report["message"])

    def test_raises_nothing_when_settings_explode(self) -> None:
        class Broken(FakeSettings):
            def set_autostart(self, enabled: bool):  # noqa: D401 - teststub
                raise OSError("registret svarar inte")

        report = desktop_startup.ensure_autostart(Broken(classification="missing"))
        self.assertEqual(report["status"], desktop_startup.AUTOSTART_FAILED)

    def test_report_has_stable_keys(self) -> None:
        report = desktop_startup.ensure_autostart(FakeSettings())
        for key in (
            "status",
            "wanted",
            "healthy",
            "blocked",
            "repaired",
            "classification",
            "command",
            "message",
        ):
            self.assertIn(key, report)
        self.assertTrue(report["message"])


class StartupWiringTests(unittest.TestCase):
    """Kontrollen måste faktiskt anropas vid start – annars gör den ingen nytta."""

    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.main = (root / "main.pyw").read_text(encoding="utf-8")

    def test_startup_calls_ensure_autostart(self) -> None:
        self.assertIn("from core.desktop_startup import ensure_autostart", self.main)
        self.assertIn("health = ensure_autostart(settings)", self.main)

    def test_startup_still_calls_the_one_time_repair(self) -> None:
        self.assertIn("repair_requested_autostart(settings)", self.main)

    def test_startup_logs_status_and_message(self) -> None:
        self.assertIn('"Autostart: status=%s ok=%s', self.main)
        self.assertIn('log.info("Autostart: %s", health.get("message"))', self.main)

    def test_startup_warns_when_autostart_cannot_be_verified(self) -> None:
        self.assertIn('health.get("status") != "off"', self.main)
        self.assertIn("Autostart ej verifierad", self.main)


if __name__ == "__main__":
    unittest.main()
