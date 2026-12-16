#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F66) Ett hängande Windows-test får aldrig blockera i timmar.

Windows-jobbet stod i **sex timmar** och avbröts av GitHub utan att säga
vilket test som hängde – både för bygg 2026102411 och tidigare. Felet var
alltså inte i appen utan i testkörningen: det fanns ingen tidsgräns och ingen
stack-dump.

Nu gäller tre saker, och de vaktas här:

* `tools/run_windows_tests.py` dödar barnet efter `WINDOWS_TEST_TIMEOUT_S`
  (standard 900 s) och rapporterar `::error title=TIMEOUT …` med sista
  utskriften – i stället för att vänta i timmar.
* Barnet dumpar alla trådars stackar med `faulthandler` efter
  `WINDOWS_STACK_DUMP_S` (standard 600 s), så nästa körning visar *var* det
  fastnade.
* Jobbet i `.github/workflows/tests.yml` har `timeout-minutes`, så en hängning
  fälls inom en timme i stället för att blockera kön.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tools" / "run_windows_tests.py"
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"


class RunnerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = RUNNER.read_text(encoding="utf-8")

    def test_child_process_has_a_timeout(self) -> None:
        self.assertIn("WINDOWS_TEST_TIMEOUT_S", self.source)
        self.assertIn("timeout=timeout", self.source)
        self.assertIn("subprocess.TimeoutExpired", self.source)

    def test_timeout_is_reported_as_an_annotation(self) -> None:
        self.assertIn("::error title=TIMEOUT", self.source)
        self.assertIn("Testet hängde", self.source)

    def test_stack_dump_is_scheduled(self) -> None:
        self.assertIn("faulthandler.dump_traceback_later", self.source)
        self.assertIn("WINDOWS_STACK_DUMP_S", self.source)

    def test_each_test_prints_a_marker_before_running(self) -> None:
        """Sista markören i utskriften pekar ut testet som hängde."""
        self.assertIn("class _MarkerResult", self.source)
        self.assertIn("print(f'[TEST] {test.id()}', flush=True)", self.source)

    def test_timeout_reports_the_last_started_test(self) -> None:
        self.assertIn("def _last_marker(", self.source)
        self.assertIn("last_test = _last_marker(partial)", self.source)
        self.assertIn("senaste test:", self.source)

    def test_child_output_is_unbuffered(self) -> None:
        """Utan PYTHONUNBUFFERED kommer markörerna aldrig fram vid en hängning."""
        self.assertIn("PYTHONUNBUFFERED", self.source)

    def test_default_timeout_is_generous_but_bounded(self) -> None:
        self.assertIn("_seconds('WINDOWS_TEST_TIMEOUT_S', 900)", self.source)
        self.assertIn("_seconds('WINDOWS_STACK_DUMP_S', 600)", self.source)


class WorkflowTests(unittest.TestCase):
    def test_windows_job_cannot_run_for_hours(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("timeout-minutes:", workflow)
        for line in workflow.splitlines():
            if "timeout-minutes:" in line:
                minutes = int(line.split(":", 1)[1].strip())
                self.assertLessEqual(minutes, 60, line)


class KnownHangTests(unittest.TestCase):
    """Det test som faktiskt hängde ska vara lagat, inte bara tidsbegränsat."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.wizard = (ROOT / "tests" / "test_wizard_ui.py").read_text(encoding="utf-8")

    def test_partial_update_test_patches_the_real_path(self) -> None:
        start = self.wizard.index("def test_partial_update_does_not_restart")
        block = self.wizard[start:start + 1500]
        self.assertIn('_show_update_failure', block)
        self.assertNotIn('mock.patch.object(main_mod.QMessageBox, "warning")', block)

    def test_hang_is_explained_in_the_test(self) -> None:
        self.assertIn("hängde sig", self.wizard.replace("hängde sig därför", "hängde sig"))


class TimeoutBehaviourTests(unittest.TestCase):
    """Ett barn som hänger ska dödas – inte väntas på."""

    def test_python_child_is_killed_and_exit_code_is_clear(self) -> None:
        """Samma mekanik som runnern använder, provad på ett sovande barn."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "hang.py"
            script.write_text("import time\nprint('sover', flush=True)\ntime.sleep(60)\n", encoding="utf-8")
            try:
                proc = subprocess.run(
                    [sys.executable, str(script)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=2,
                )
            except subprocess.TimeoutExpired as expired:
                output = expired.output or ""
                if isinstance(output, bytes):
                    output = output.decode("utf-8", "replace")
                self.assertIn("sover", output, "det som hann skrivas ska med i rapporten")
            else:  # pragma: no cover - hade inneburit att testet sov klart
                self.fail(f"barnet borde ha dödats, fick returkod {proc.returncode}")


class LastMarkerTests(unittest.TestCase):
    """``_last_marker`` får inte importeras (modulen kör tester vid import)."""

    @classmethod
    def setUpClass(cls) -> None:
        import ast

        tree = ast.parse(RUNNER.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "_last_marker":
                module = ast.Module(
                    body=[node],
                    type_ignores=[],
                )
                ast.fix_missing_locations(module)
                namespace: dict = {}
                exec(compile(module, str(RUNNER), "exec"), namespace)  # noqa: S102
                cls.last_marker = staticmethod(namespace["_last_marker"])
                break
        else:  # pragma: no cover - skyddar mot att hjälparen döps om
            raise unittest.SkipTest("_last_marker saknas")

    def test_finds_the_latest_test_id(self) -> None:
        output = (
            "[TEST] test_a.A.test_one\n"
            "some noise\n"
            "[TEST] test_wizard_ui.TestTemplateWizardUi.test_silent_restart_saves_and_restores_compose_state\n"
            "Traceback (most recent call last):\n"
        )
        self.assertEqual(
            self.last_marker(output),
            "test_wizard_ui.TestTemplateWizardUi.test_silent_restart_saves_and_restores_compose_state",
        )

    def test_marker_after_unittest_prefix_is_found(self) -> None:
        """unittest skriver ``test_x (…) ... `` utan radbrytning före vår markör."""
        output = (
            "test_hangs (test_wizard_ui.TestTemplateWizardUi.test_hangs) ... "
            "[TEST] test_wizard_ui.TestTemplateWizardUi.test_hangs\n"
            "Timeout (0:00:05)!\n"
        )
        self.assertEqual(
            self.last_marker(output),
            "test_wizard_ui.TestTemplateWizardUi.test_hangs",
        )

    def test_empty_output_gives_empty_marker(self) -> None:
        self.assertEqual(self.last_marker(""), "")
        self.assertEqual(self.last_marker("inget alls"), "")


if __name__ == "__main__":
    unittest.main()
