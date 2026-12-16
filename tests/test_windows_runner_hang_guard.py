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


if __name__ == "__main__":
    unittest.main()
