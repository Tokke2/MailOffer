"""Expose Windows script-test failures as CI annotations as well as console output.

(#F66) Ett hängande Qt-test fick tidigare hela Windows-jobbet att stå i sex
timmar innan det avbröts – utan att säga *vilket* test som hängde. Nu finns
två spärrar:

* barnet dumpar alla trådars stackar med ``faulthandler`` efter
  ``WINDOWS_STACK_DUMP_S`` sekunder (standard 600),
* föräldern dödar barnet efter ``WINDOWS_TEST_TIMEOUT_S`` sekunder
  (standard 900) och rapporterar en tydlig ``::error title=TIMEOUT`` med
  sista utskriften i stället för att vänta i timmar.
"""
import faulthandler
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.stderr.reconfigure(encoding='utf-8', errors='backslashreplace')
    faulthandler.enable()
except Exception:
    pass

root = Path(__file__).resolve().parents[1]


def _ascii_workflow_arg(text: str, limit: int = 800) -> str:
    safe = text.encode('ascii', 'backslashreplace').decode('ascii')
    safe = safe[-limit:] if len(safe) > limit else safe
    return safe.replace('%', '%25').replace('\r', '').replace('\n', '%0A')


def _last_marker(output: str) -> str:
    """Senaste ``[TEST] …``-markören – namnet på testet som aldrig blev klart.

    Markören hamnar ofta *efter* unittest:s egen ``test_x (modul.Klass.test_x)
    ... `` på samma rad (unittest skriver tre punkter utan radbrytning), så
    den letas upp var som helst i raden – inte bara i början.
    """
    marker = ''
    for line in (output or '').splitlines():
        index = line.rfind('[TEST] ')
        if index < 0:
            continue
        candidate = line[index + len('[TEST] '):].strip()
        if candidate:
            marker = candidate
    return marker


def _seconds(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


if len(sys.argv) >= 3 and sys.argv[1] == '--inner':
    report_path = Path(sys.argv[2])
    pattern = sys.argv[3] if len(sys.argv) > 3 else 'test_windows_launcher.py'
    # Skriv ut varje tråds stack om något hänger – det är enda sättet att i
    # efterhand se vilket test som aldrig blev klart.
    dump_after = _seconds('WINDOWS_STACK_DUMP_S', 600)
    try:
        faulthandler.dump_traceback_later(dump_after, repeat=False)
    except Exception:
        pass
    sys.path.insert(0, str(root))

    class _MarkerResult(unittest.TextTestResult):
        """Skriv ut vilket test som körs, rad för rad och utan buffring.

        (#F66) Om ett test hänger sig i C++-kod kan ``faulthandler`` inte få
        ordet (GIL är upptagen), men den sista markören i utskriften säger
        ändå exakt vilket test som aldrig blev klart.
        """

        def startTest(self, test):  # noqa: N802 - unittest-API
            super().startTest(test)
            print(f'[TEST] {test.id()}', flush=True)

    suite = unittest.defaultTestLoader.discover(str(root / 'tests'), pattern=pattern)
    result = unittest.TextTestRunner(verbosity=2, resultclass=_MarkerResult).run(suite)
    items = [
        {'test': str(case), 'traceback': text}
        for case, text in (result.errors + result.failures)
    ]
    report_path.write_text(json.dumps(items), encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)

pattern = sys.argv[1] if len(sys.argv) > 1 else 'test_windows_launcher.py'
with tempfile.TemporaryDirectory() as tmp:
    report_file = Path(tmp) / 'report.json'
    timeout = _seconds('WINDOWS_TEST_TIMEOUT_S', 900)
    env = dict(os.environ, PYTHONUNBUFFERED='1')
    try:
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), '--inner', str(report_file), pattern],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='backslashreplace',
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired as expired:
        partial = expired.output or ''
        if isinstance(partial, bytes):
            partial = partial.decode('utf-8', 'backslashreplace')
        sys.stdout.write(partial)
        sys.stdout.flush()
        last_test = _last_marker(partial)
        body = _ascii_workflow_arg(partial or '(ingen utskrift alls)', 850)
        where = f' - senaste test: {last_test}' if last_test else ''
        print(
            f'::error title=TIMEOUT {pattern} ({timeout} s){_ascii_workflow_arg(where, 120)}::'
            f'Testet hängde och dödades efter {timeout} s. Sista utskriften: {body}',
            flush=True,
        )
        raise SystemExit(3)
    output = proc.stdout or ''
    sys.stdout.write(output)
    if not output.endswith('\n'):
        sys.stdout.write('\n')
    sys.stdout.flush()

    reported = []
    if report_file.is_file():
        try:
            reported = json.loads(report_file.read_text(encoding='utf-8'))
        except Exception:
            reported = []

    for item in reported:
        title = _ascii_workflow_arg(f"{pattern}: {item.get('test', '')}", 120)
        body = _ascii_workflow_arg(item.get('traceback', ''), 850)
        print(f'::error title={title}::{body}', flush=True)

    if proc.returncode != 0 and not reported:
        hex_code = hex(proc.returncode & 0xFFFFFFFF)
        body = _ascii_workflow_arg(output, 850)
        print(
            f'::error title=EXIT {pattern} ({proc.returncode} / {hex_code})::{body}',
            flush=True,
        )

raise SystemExit(proc.returncode)
