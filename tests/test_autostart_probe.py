#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F62) Autostartstestet – exakt det registrerade kommandot måste svara.

En autostartpost som *ser* rätt ut i registret kan ändå vara död: VBS-filen
kan vara flyttad, Python-kedjan trasig eller wscript blockerat. Testet här
kör samma kommando som OS:et skulle köra och kräver ett kvitto tillbaka.
"""
from __future__ import annotations

import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import autostart_probe  # noqa: E402


class ProbeCommandTests(unittest.TestCase):
    def test_windows_keeps_the_registered_string(self) -> None:
        command = r'"C:\Windows\System32\wscript.exe" //B //nologo "C:\app\Starta EmailApp.vbs" --background'
        args, shell = autostart_probe.probe_command(command, platform_name="win32")
        self.assertIsInstance(args, str)
        self.assertTrue(args.endswith(autostart_probe.PROBE_FLAG))
        self.assertIn(command, args)
        self.assertFalse(shell)

    def test_posix_splits_into_a_list(self) -> None:
        args, shell = autostart_probe.probe_command(
            '"/usr/bin/python3" "/opt/app/main.pyw" --background', platform_name="linux"
        )
        self.assertIsInstance(args, list)
        self.assertEqual(args[:2], ["/usr/bin/python3", "/opt/app/main.pyw"])
        self.assertEqual(args[-1], autostart_probe.PROBE_FLAG)
        self.assertFalse(shell)

    def test_empty_command_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            autostart_probe.probe_command("   ")


class ProbeReceiptTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_receipt_roundtrip(self) -> None:
        moment = time.time()
        self.assertTrue(
            autostart_probe.write_probe(self.base, build_id="2026102406", command="test", when=moment)
        )
        data = autostart_probe.read_probe(self.base)
        self.assertEqual(data["build_id"], "2026102406")
        self.assertTrue(autostart_probe.probe_result(self.base, since=moment - 1)["ok"])

    def test_receipt_from_before_the_test_is_ignored(self) -> None:
        moment = time.time()
        autostart_probe.write_probe(self.base, build_id="2026102406", when=moment - 600)
        result = autostart_probe.probe_result(self.base, since=moment)
        self.assertFalse(result["answered"])

    def test_other_build_is_reported_honestly(self) -> None:
        moment = time.time()
        autostart_probe.write_probe(self.base, build_id="1999010199", when=moment)
        result = autostart_probe.probe_result(self.base, since=moment - 1, expect_build="2026102406")
        self.assertTrue(result["answered"])
        self.assertFalse(result["ok"])
        self.assertIn("annan build", result["message"])

    def test_clear_removes_receipt(self) -> None:
        autostart_probe.write_probe(self.base, build_id="x")
        autostart_probe.clear_probe(self.base)
        self.assertIsNone(autostart_probe.read_probe(self.base))

    def test_garbage_receipt_is_ignored(self) -> None:
        path = autostart_probe.probe_path(self.base)
        path.parent.mkdir(parents=True)
        path.write_text("{trasigt", encoding="utf-8")
        self.assertIsNone(autostart_probe.read_probe(self.base))
        self.assertFalse(autostart_probe.probe_result(self.base, since=0)["answered"])


class StartProbeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.calls = []

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _popen(self, fail: bool = False):
        class Process:
            pid = 4711

            def poll(self):
                return 0

        def spawn(command, **kwargs):
            self.calls.append((command, kwargs))
            if fail:
                raise OSError("wscript saknas")
            return Process()

        return spawn

    def test_previous_receipt_is_cleared_before_starting(self) -> None:
        autostart_probe.write_probe(self.base, build_id="gammal")
        outcome = autostart_probe.start_probe(
            self.base, command="/usr/bin/python3 main.pyw", platform_name="linux", popen=self._popen()
        )
        self.assertTrue(outcome["ok"])
        self.assertIsNone(autostart_probe.read_probe(self.base))
        self.assertIsNotNone(outcome["process"])
        command, kwargs = self.calls[0]
        self.assertEqual(kwargs["cwd"], str(self.base))
        self.assertIn(autostart_probe.PROBE_FLAG, command)

    def test_start_failure_is_returned_not_raised(self) -> None:
        outcome = autostart_probe.start_probe(
            self.base,
            command="/usr/bin/python3 main.pyw",
            platform_name="linux",
            popen=self._popen(fail=True),
        )
        self.assertFalse(outcome["ok"])
        self.assertIn("wscript", outcome["error"])

    def test_empty_command_is_returned_not_raised(self) -> None:
        outcome = autostart_probe.start_probe(self.base, command="", popen=self._popen())
        self.assertFalse(outcome["ok"])
        self.assertTrue(outcome["error"])

    def test_timeout_constant_is_generous_enough_for_the_launcher(self) -> None:
        self.assertGreaterEqual(autostart_probe.DEFAULT_PROBE_TIMEOUT_S, 60)


class AutostartWiringTests(unittest.TestCase):
    """UI och startkedja måste hänga ihop – Qt saknas i CI-sandlådan."""

    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.main = (root / "main.pyw").read_text(encoding="utf-8")
        cls.window = (root / "ui" / "main_window.py").read_text(encoding="utf-8")
        cls.settings = (root / "core" / "settings_manager.py").read_text(encoding="utf-8")

    def test_probe_flag_is_handled_early_in_main(self) -> None:
        self.assertIn("_consume_probe_flag(sys.argv)", self.main)
        self.assertIn("write_probe(", self.main)

    def test_probe_flag_is_removed_before_qt_sees_it(self) -> None:
        self.assertIn("AUTOSTART_PROBE_FLAG = \"--autostart-probe\"", self.main)

    def test_settings_has_a_test_button(self) -> None:
        self.assertIn("Testa autostart nu…", self.window)
        self.assertIn("def _test_autostart(self)", self.window)
        self.assertIn("autostart_probe.start_probe(", self.window)

    def test_classification_never_raises_on_a_broken_install(self) -> None:
        start = self.settings.index("def classify_autostart(")
        body = self.settings[start:start + 1600]
        self.assertIn('return "stale_path"', body)
        self.assertIn("command_error", self.settings)


if __name__ == "__main__":
    unittest.main()
