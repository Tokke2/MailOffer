#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grindarna ska stoppa en trasig release innan den publiceras."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.release_verify import (
    REQUIRED_FILES,
    ReleaseCheck,
    check_build_id,
    check_critical_imports,
    check_no_forbidden_files,
    check_python_syntax,
    check_required_files,
    verify_release_ready,
)
from tools.sync_latest_release import clean_release_body, render_release_notes


class _Repo:
    """Minimal applikationskopia som grindarna kan köras mot."""

    def __init__(self, base: Path) -> None:
        self.base = base
        for rel in REQUIRED_FILES:
            path = base / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if rel == "core/version.py":
                path.write_text('BUILD_ID = "2026102375"\n', encoding="utf-8")
            elif rel.endswith(".py"):
                path.write_text("VALUE = 1\n", encoding="utf-8")
            else:
                path.write_text("placeholder\n", encoding="utf-8")
        (base / "requirements.txt").write_text("python-docx\n", encoding="utf-8")


class ReleaseGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        _Repo(self.base)

    def test_healthy_tree_passes(self) -> None:
        check = verify_release_ready(self.base, expected_build_id="2026102375")
        self.assertTrue(check.ok, check.errors)
        self.assertEqual(check.info["build_id"], "2026102375")

    def test_syntax_error_blocks_release(self) -> None:
        (self.base / "ui" / "main_window.py").write_text(
            "def trasig(:\n  pass\n", encoding="utf-8"
        )
        check = ReleaseCheck()
        check_python_syntax(self.base, check)
        self.assertFalse(check.ok)
        self.assertIn("Trasig Python-kod", check.errors[0])

    def test_missing_required_file_blocks_release(self) -> None:
        (self.base / "main.pyw").unlink()
        check = ReleaseCheck()
        check_required_files(self.base, check)
        self.assertFalse(check.ok)
        self.assertIn("main.pyw", check.errors[0])

    def test_wrong_build_id_blocks_release(self) -> None:
        check = ReleaseCheck()
        check_build_id(self.base, check, expected="9999999999")
        self.assertFalse(check.ok)
        self.assertIn("matchar inte", check.errors[0])

    def test_missing_build_id_blocks_release(self) -> None:
        (self.base / "core" / "version.py").write_text("X = 1\n", encoding="utf-8")
        check = ReleaseCheck()
        check_build_id(self.base, check)
        self.assertFalse(check.ok)

    def test_forbidden_files_block_release(self) -> None:
        # .pem utesluts redan ur paketet – men en hemlighet med kodändelse
        # skulle annars slinka igenom, så den måste stoppas av grinden.
        (self.base / "core" / "secret_config.py").write_text("X = 1\n", encoding="utf-8")
        check = ReleaseCheck()
        check_no_forbidden_files(self.base, check)
        self.assertFalse(check.ok)
        self.assertIn("Förbjudna filer", check.errors[0])

    def test_missing_import_is_detected_statically(self) -> None:
        (self.base / "core" / "github_update.py").write_text(
            "from core.finns_inte import something\n", encoding="utf-8"
        )
        check = ReleaseCheck()
        check_critical_imports(self.base, check)
        self.assertFalse(check.ok)
        self.assertIn("saknad modul", check.errors[0])

    def test_verify_never_raises_on_broken_tree(self) -> None:
        (self.base / "core" / "version.py").unlink()
        (self.base / "ui").mkdir(exist_ok=True)
        (self.base / "ui" / "main_window.py").write_text("\x00\x01", encoding="utf-8")
        check = verify_release_ready(self.base)
        self.assertFalse(check.ok)
        self.assertTrue(check.errors)


class ReleaseNotesTests(unittest.TestCase):
    MESSY = """<!-- build: 2026102300 -->

# 📧 E-postofferten 1.0.0

**Nytt i bygg 2026102340: gammal rad som ska bort.**

**Aktuellt bygg 2026102336: ännu en gammal rad.**

## ✨ Funktioner
- Mallar
- Mottagare

## Uppdaterade filer – 22 oktober 2026
- Daterad lista som ska bort.

## BUILD2026102370
- Äldre bygg.

## BUILD2026102374
- Nyare bygg.
"""

    def test_old_dated_blocks_and_duplicates_are_removed(self) -> None:
        cleaned = clean_release_body(self.MESSY, build_id="2026102375", keep_history=2)
        self.assertNotIn("Uppdaterade filer – 22 oktober 2026", cleaned)
        self.assertNotIn("Nytt i bygg 2026102340", cleaned)
        self.assertNotIn("Aktuellt bygg 2026102336", cleaned)
        self.assertIn("## ✨ Funktioner", cleaned)
        self.assertIn("BUILD2026102374", cleaned)

    def test_history_is_capped(self) -> None:
        body = "\n".join(f"## BUILD20261023{n}\n- sak {n}\n" for n in range(60, 70))
        cleaned = clean_release_body(body, build_id="2026102375", keep_history=3)
        self.assertEqual(cleaned.count("## BUILD"), 3)
        self.assertIn("BUILD2026102369", cleaned)
        self.assertNotIn("BUILD2026102360", cleaned)

    def test_rendered_notes_have_single_clean_header(self) -> None:
        rendered = render_release_notes(
            self.MESSY,
            build_id="2026102375",
            version="1.0.0",
            sha="a" * 40,
            branch="arena/447b9635-mailoffer",
            note="- Glastyp scrollar inte längre.",
        )
        self.assertEqual(rendered.count("<!-- build:"), 1)
        self.assertIn("<!-- build: 2026102375 -->", rendered)
        self.assertEqual(rendered.count("# 📧"), 1)
        self.assertIn("## BUILD2026102375", rendered)
        self.assertIn("Glastyp scrollar inte längre", rendered)
        self.assertLess(len(rendered), len(self.MESSY) + 2000)

    def test_rendering_twice_is_stable(self) -> None:
        once = render_release_notes(self.MESSY, build_id="2026102375", sha="a" * 40)
        twice = render_release_notes(once, build_id="2026102375", sha="a" * 40)
        self.assertEqual(once, twice)


if __name__ == "__main__":
    unittest.main()
