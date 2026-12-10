#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inga tysta ``except: pass`` i gränssnittet.

Ett svalt undantag var orsaken till att en verklig bugg var osynlig i
månader: ``_refresh_dpi_assets()`` kastade ``NameError`` varje gång skärmen
byttes, anropet låg i ``try/except``, och ingenting hamnade i loggen.
Logotypen ritades bara i fel skala.

Regeln är inte "fånga inget" – tvärtom. Regeln är att **allt som fångas ska
lämna ett spår**, så att nästa felsökning har något att gå på.
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Moduler som körs i tighta loopar (mushjul, idle-polling) får inte logga per
# undantag – det skulle fylla loggen. De har egna, dokumenterade undantag.
ALLOWED = {
    "ui/wheel_guard.py",
    "ui/idle_polling.py",
}


def _silent_handlers(path: Path) -> list[int]:
    source = path.read_text(encoding="utf-8", errors="ignore")
    tree = ast.parse(source)
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler)
        and node.body
        and all(isinstance(statement, ast.Pass) for statement in node.body)
    ]


class NoSilentExceptionTests(unittest.TestCase):
    def test_ui_and_script_leave_a_trace_when_swallowing(self) -> None:
        problems: list[str] = []
        for folder in ("ui", "script"):
            for path in sorted((ROOT / folder).glob("*.py")):
                rel = path.relative_to(ROOT).as_posix()
                if rel in ALLOWED:
                    continue
                for lineno in _silent_handlers(path):
                    problems.append(f"{rel}:{lineno}")
        self.assertEqual(
            problems,
            [],
            "tysta except: pass – lägg till log.debug(..., exc_info=True):\n"
            + "\n".join(problems),
        )

    def test_allowed_loop_modules_are_still_documented(self) -> None:
        """Undantagen ska vara medvetna, inte bortglömda."""
        for rel in ALLOWED:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"{rel} är tom")

    def test_checker_catches_a_silent_handler(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "prov.py"
            sample.write_text(
                "def f():\n"
                "    try:\n"
                "        g()\n"
                "    except Exception:\n"
                "        pass\n",
                encoding="utf-8",
            )
            self.assertEqual(_silent_handlers(sample), [4])

    def test_logged_handler_is_accepted(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "prov.py"
            sample.write_text(
                "def f():\n"
                "    try:\n"
                "        g()\n"
                "    except Exception:\n"
                "        log.debug('x', exc_info=True)\n",
                encoding="utf-8",
            )
            self.assertEqual(_silent_handlers(sample), [])


if __name__ == "__main__":
    unittest.main()
