#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F62) Omstart efter uppdatering – kvitto, hjärtpuls och reservvägar.

Det som testas är det som annars går sönder tyst: att kvittot faktiskt
jämförs med den build som ligger på disk, att en trivia-omstart inte ser ut
som en lyckad uppdatering, att startkedjan har flera vägar och att
övervakaren bara startas en gång per omstart.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import relaunch  # noqa: E402


class FakeProcess:
    def __init__(self, pid: int = 4242) -> None:
        self.pid = pid

    def poll(self):  # pragma: no cover - används av UI, inte här
        return None


class FakePopen:
    """Registrerar alla försök och kan låta de första misslyckas."""

    def __init__(self, fail_first: int = 0, pid: int = 4242) -> None:
        self.fail_first = fail_first
        self.calls = []
        self.pid = pid

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if len(self.calls) <= self.fail_first:
            raise OSError("antivirus blockerade starten")
        return FakeProcess(self.pid)


def _read_startup_log(base) -> str:
    """Läs startup.log oavsett om VBS (UTF-16) eller Python (UTF-8) skrev den."""
    data = (Path(base) / "logs" / "startup.log").read_bytes()
    encoding = "utf-16" if b"\x00" in data[:200] else "utf-8"
    return data.decode(encoding, errors="replace")


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class BuildIdTests(unittest.TestCase):
    def test_reads_build_from_disk_not_memory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp) / "core" / "version.py", 'BUILD_ID = "2026102499"\n')
            self.assertEqual(relaunch.installed_build_id(tmp), "2026102499")

    def test_missing_file_gives_empty_string(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(relaunch.installed_build_id(tmp), "")


class PendingRelaunchTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_marker_roundtrip(self) -> None:
        self.assertTrue(
            relaunch.write_pending_relaunch(
                self.base, expected_build="2026102406", running_build="2026102405", reason="update"
            )
        )
        data = relaunch.read_pending_relaunch(self.base)
        self.assertIsNotNone(data)
        self.assertEqual(data["expected_build"], "2026102406")
        self.assertEqual(data["reason"], "update")

    def test_matching_build_is_verified_and_marker_removed(self) -> None:
        relaunch.write_pending_relaunch(self.base, expected_build="2026102406", running_build="2026102405")
        verdict = relaunch.verify_pending_relaunch(self.base, "2026102406")
        self.assertTrue(verdict["pending"])
        self.assertTrue(verdict["verified"])
        self.assertIn("verifierad", verdict["message"])
        self.assertIsNone(relaunch.read_pending_relaunch(self.base))

    def test_old_build_is_reported_as_failure(self) -> None:
        relaunch.write_pending_relaunch(self.base, expected_build="2026102406", running_build="2026102405")
        verdict = relaunch.verify_pending_relaunch(self.base, "2026102405")
        self.assertTrue(verdict["pending"])
        self.assertFalse(verdict["verified"])
        self.assertIn("FEL build", verdict["message"])

    def test_stale_marker_is_not_a_proof(self) -> None:
        moment = time.time()
        relaunch.write_pending_relaunch(
            self.base, expected_build="2026102406", when=moment - relaunch.MAX_PENDING_AGE_S - 60
        )
        verdict = relaunch.verify_pending_relaunch(self.base, "2026102406", now=moment)
        self.assertTrue(verdict["pending"])
        self.assertFalse(verdict["verified"])
        self.assertIn("hann aldrig", verdict["message"])

    def test_no_marker_means_nothing_to_verify(self) -> None:
        verdict = relaunch.verify_pending_relaunch(self.base, "2026102406")
        self.assertFalse(verdict["pending"])
        self.assertFalse(verdict["verified"])

    def test_marker_is_only_verified_once(self) -> None:
        relaunch.write_pending_relaunch(self.base, expected_build="2026102406")
        self.assertTrue(relaunch.verify_pending_relaunch(self.base, "2026102406")["verified"])
        self.assertFalse(relaunch.verify_pending_relaunch(self.base, "2026102406")["pending"])


class HeartbeatTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_heartbeat_can_prove_a_new_instance(self) -> None:
        moment = time.time()
        self.assertTrue(relaunch.write_heartbeat(self.base, build_id="2026102406", when=moment))
        self.assertTrue(relaunch.heartbeat_since(self.base, moment - 1))
        self.assertFalse(relaunch.heartbeat_since(self.base, moment + 1))
        self.assertTrue(relaunch.heartbeat_since(self.base, moment - 1, expect_build="2026102406"))
        self.assertFalse(relaunch.heartbeat_since(self.base, moment - 1, expect_build="2026102405"))

    def test_heartbeat_survives_garbage(self) -> None:
        _write(relaunch.heartbeat_path(self.base), "{ inte json")
        self.assertFalse(relaunch.heartbeat_since(self.base, 0))


class LaunchCandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        _write(self.base / "main.pyw", "# app\n")
        _write(self.base / relaunch.LAUNCHER_NAME, "' launcher\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_windows_prefers_launcher_with_absolute_wscript(self) -> None:
        commands = relaunch.launch_candidates(
            self.base,
            pythonw=r"C:\Python312\pythonw.exe",
            platform_name="win32",
            system_root=r"C:\Windows",
            executable=r"C:\Python312\python.exe",
            background=True,
        )
        first = commands[0]
        self.assertTrue(first[0].endswith("wscript.exe"))
        self.assertIn("System32", first[0])
        self.assertIn("//B", first)
        self.assertIn("//nologo", first)
        self.assertTrue(first[-1] == relaunch.BACKGROUND_FLAG)
        # Fyra vägar: wscript (full), wscript (PATH), pythonw, python
        self.assertEqual(len(commands), 4)
        self.assertTrue(commands[2][0].endswith("pythonw.exe"))
        self.assertTrue(commands[3][0].endswith("python.exe"))

    def test_without_launcher_only_interpreters_remain(self) -> None:
        (self.base / relaunch.LAUNCHER_NAME).unlink()
        commands = relaunch.launch_candidates(
            self.base, pythonw="pyw.exe", platform_name="win32", executable="py.exe"
        )
        self.assertEqual([Path(cmd[0]).name for cmd in commands], ["pyw.exe", "py.exe"])

    def test_posix_uses_interpreter_directly(self) -> None:
        commands = relaunch.launch_candidates(
            self.base, pythonw="/usr/bin/python3", platform_name="linux", executable="/usr/bin/python3"
        )
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0][1], str(self.base / "main.pyw"))

    def test_no_duplicates(self) -> None:
        commands = relaunch.launch_candidates(
            self.base, pythonw="/usr/bin/python3", platform_name="linux", executable="/usr/bin/python3"
        )
        self.assertEqual(len(commands), len({tuple(c) for c in commands}))


class SpawnReplacementTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        _write(self.base / "main.pyw", "# app\n")
        _write(self.base / relaunch.LAUNCHER_NAME, "' launcher\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_falls_through_broken_launchers(self) -> None:
        fake = FakePopen(fail_first=2)
        ok, command, errors = relaunch.spawn_replacement(
            self.base, pythonw="pyw.exe", platform_name="win32", popen=fake
        )
        self.assertTrue(ok)
        self.assertEqual(len(fake.calls), 3)
        self.assertEqual(len(errors), 2)
        self.assertIn("pyw.exe", command[0])
        self.assertTrue(any("antivirus" in error for error in errors))

    def test_all_paths_failing_is_reported_not_raised(self) -> None:
        fake = FakePopen(fail_first=99)
        ok, command, errors = relaunch.spawn_replacement(
            self.base, pythonw="pyw.exe", platform_name="win32", popen=fake
        )
        self.assertFalse(ok)
        self.assertEqual(command, [])
        self.assertEqual(len(errors), 4)

    def test_quiet_windowless_launch(self) -> None:
        fake = FakePopen()
        relaunch.spawn_replacement(self.base, pythonw="pyw.exe", platform_name="win32", popen=fake)
        _command, kwargs = fake.calls[0]
        self.assertEqual(kwargs["cwd"], str(self.base))
        self.assertEqual(kwargs["stdin"], relaunch.subprocess.DEVNULL)


class WatchdogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        _write(self.base / "main.pyw", "# app\n")
        _write(self.base / relaunch.WATCHDOG_SCRIPT, "# watchdog\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_command_carries_pid_and_attempts(self) -> None:
        command = relaunch.watchdog_command(self.base, pythonw="pyw.exe", wait_pid=1234, attempts=2)
        self.assertEqual(command[0], "pyw.exe")
        self.assertIn("--wait-pid", command)
        self.assertEqual(command[command.index("--wait-pid") + 1], "1234")
        self.assertEqual(command[command.index("--attempts") + 1], "2")

    def test_missing_script_gives_false(self) -> None:
        (self.base / relaunch.WATCHDOG_SCRIPT).unlink()
        self.assertFalse(relaunch.start_watchdog(self.base, popen=FakePopen()))

    def test_started_once_per_relaunch(self) -> None:
        fake = FakePopen(pid=os.getpid())
        self.assertTrue(relaunch.start_watchdog(self.base, popen=fake, wait_pid=os.getpid()))
        self.assertEqual(len(fake.calls), 1)
        # Spärren pekar på en levande övervakare – ingen andra start.
        self.assertTrue(relaunch.start_watchdog(self.base, popen=fake, wait_pid=os.getpid()))
        self.assertEqual(len(fake.calls), 1)

    def test_dead_watchdog_does_not_block_a_new_one(self) -> None:
        fake = FakePopen(pid=2 ** 22 + 7)  # ingen verklig process
        self.assertTrue(relaunch.start_watchdog(self.base, popen=fake))
        self.assertTrue(relaunch.start_watchdog(self.base, popen=fake))
        self.assertEqual(len(fake.calls), 2)

    def test_pid_alive(self) -> None:
        self.assertTrue(relaunch.pid_alive(os.getpid()))
        self.assertFalse(relaunch.pid_alive(0))
        self.assertFalse(relaunch.pid_alive(2 ** 22 + 7))


class StartupLogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_appends_utf8_when_file_is_utf8(self) -> None:
        path = self.base / "logs" / "startup.log"
        path.parent.mkdir(parents=True)
        path.write_text("första raden\n", encoding="utf-8")
        self.assertTrue(relaunch.append_startup_log(self.base, "RELAUNCH: test"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("första raden", text)
        self.assertIn("RELAUNCH: test", text)

    def test_keeps_utf16_of_the_vbs_launcher(self) -> None:
        path = self.base / "logs" / "startup.log"
        path.parent.mkdir(parents=True)
        path.write_text("första raden\n", encoding="utf-16")
        self.assertTrue(relaunch.append_startup_log(self.base, "RELAUNCH: test"))
        text = path.read_text(encoding="utf-16")
        self.assertIn("första raden", text)
        self.assertIn("RELAUNCH: test", text)

    def test_never_raises_on_unwritable_target(self) -> None:
        blocker = self.base / "blocker"
        blocker.write_text("jag är en fil, inte en mapp", encoding="utf-8")
        self.assertFalse(relaunch.append_startup_log(blocker / "undertill", "rad"))


class WatchdogIntegrationTest(unittest.TestCase):
    """Kör övervakaren på riktigt mot en låtsad app (riktig subprocess).

    Enhetstesterna ovan använder falska Popen-objekt. Det här testet svarar
    på den enda fråga som verkligen betyder något: startar övervakaren appen
    när ersättaren aldrig kommer upp?
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        (self.base / "core").mkdir()
        (self.base / "core" / "__init__.py").write_text("", encoding="utf-8")
        source = Path(relaunch.__file__)
        (self.base / "core" / "relaunch.py").write_text(
            source.read_text(encoding="utf-8"), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_watchdog_starts_the_app_when_nobody_else_does(self) -> None:
        import subprocess

        # Låtsad app: skriver hjärtpulsen och avslutar – precis som main.pyw
        # gör när den har startat på riktigt.
        (self.base / "main.pyw").write_text(
            "import json, time, pathlib\n"
            "state = pathlib.Path(__file__).parent / '.data'\n"
            "state.mkdir(exist_ok=True)\n"
            "(state / 'instance-heartbeat.json').write_text("
            "json.dumps({'build_id': 'test', 'pid': 1, 'started_at': time.time()}))\n",
            encoding="utf-8",
        )
        watchdog = Path(__file__).resolve().parents[1] / "tools" / "relaunch_watch.py"
        completed = subprocess.run(
            [
                sys.executable,
                str(watchdog),
                "--base",
                str(self.base),
                "--wait-pid",
                "0",
                "--grace",
                "0",
                "--attempts",
                "1",
                "--attempt-timeout",
                "20",
                "--quiet",
            ],
            capture_output=True,
            timeout=90,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr.decode(errors="replace"))
        self.assertTrue(relaunch.read_heartbeat(self.base), "appen startades aldrig")

    def test_watchdog_stays_quiet_when_the_app_is_already_back(self) -> None:
        import subprocess

        # Skriptet markerar sig om övervakaren startar det i onödan.
        (self.base / "main.pyw").write_text(
            "import pathlib\n"
            "(pathlib.Path(__file__).parent / 'startades.txt').write_text('ja')\n",
            encoding="utf-8",
        )
        watchdog = Path(__file__).resolve().parents[1] / "tools" / "relaunch_watch.py"
        process = subprocess.Popen(
            [
                sys.executable,
                str(watchdog),
                "--base",
                str(self.base),
                "--wait-pid",
                "0",
                "--grace",
                "10",
                "--attempts",
                "1",
                "--quiet",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            time.sleep(1.5)
            # Ersättaren pulsar strax efter att övervakaren börjat vänta.
            relaunch.write_heartbeat(self.base, build_id="test")
            code = process.wait(timeout=60)
        finally:
            if process.poll() is None:
                process.kill()
        self.assertEqual(code, 0)
        self.assertIn("pulsar redan", _read_startup_log(self.base))
        self.assertFalse((self.base / "startades.txt").exists())


class WiringTests(unittest.TestCase):
    """Kedjan måste sitta i main.pyw och UI:t – Qt saknas i CI-sandlådan."""

    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.main = (root / "main.pyw").read_text(encoding="utf-8")
        cls.window = (root / "ui" / "main_window.py").read_text(encoding="utf-8")

    def test_main_writes_heartbeat_and_verifies_relaunch(self) -> None:
        self.assertIn("write_heartbeat(BASE_DIR", self.main)
        self.assertIn("verify_pending_relaunch(BASE_DIR", self.main)

    def test_main_spawns_with_fallback_chain_and_watchdog(self) -> None:
        self.assertIn("spawn_replacement(", self.main)
        self.assertIn("start_watchdog(", self.main)
        self.assertIn("RELAUNCH MISSLYCKADES", self.main)

    def test_ui_writes_the_receipt_before_restart(self) -> None:
        self.assertIn("write_pending_relaunch(", self.window)
        self.assertIn("def _restart_app(self, reason: str", self.window)
        self.assertIn('self._restart_app(reason="update")', self.window)

    def test_update_restart_cannot_wait_forever(self) -> None:
        self.assertIn("UPDATE_RESTART_MAX_WAIT_S", self.window)
        self.assertIn("startar ändå", self.window)


if __name__ == "__main__":
    unittest.main()
