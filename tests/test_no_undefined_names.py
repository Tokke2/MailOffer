#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ingen kodfil får använda ett namn som inte finns.

`compileall` och enhetstesterna upptäcker inte ett namn som bara används i en
kodväg testerna aldrig når. Verkligt fall: ``_refresh_dpi_assets()`` anropade
``get_logo_pixmap`` som bara importerades lokalt i två *andra* metoder. När
``ui/screen_fit`` anropade metoden vid skärmbyte kastades ``NameError`` – och
eftersom anropet låg i en ``try/except`` syntes ingenting alls. Logotypen
ritades bara i fel skala, utan ett spår i loggen.

Det här testet hittar alla sådana namn statiskt, utan att köra Qt.
"""
from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Moduler som bara finns på vissa plattformar eller installeras separat.
OPTIONAL_MODULES = {
    "PyQt6",
    "docx",
    "win32api",
    "win32con",
    "win32gui",
    "win32com",
    "pythoncom",
    "AppKit",
    "Foundation",
}


def _python_files() -> list[Path]:
    files: list[Path] = []
    for pattern in ("*.py", "*.pyw"):
        for path in ROOT.rglob(pattern):
            parts = set(path.parts)
            if parts & {".venv", ".git", "__pycache__", "build", "dist", "node_modules"}:
                continue
            files.append(path)
    return sorted(files)


def _assigned_names(target: ast.AST) -> set[str]:
    """Namn som binds av en tilldelning (även uppackning: a, b = ...)."""
    return {
        node.id
        for node in ast.walk(target)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
    }


def _bound_names(node: ast.AST) -> set[str]:
    """Namn som binds direkt i en scope-nod (import, def, class, tilldelning, arg)."""
    names: set[str] = set()
    body = getattr(node, "body", None) or []
    if not isinstance(body, list):
        body = [body]
    for child in body:
        if isinstance(child, (ast.Import, ast.ImportFrom)):
            for alias in child.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(child.name)
        elif isinstance(child, ast.Assign):
            for target in child.targets:
                names.update(_assigned_names(target))
        elif isinstance(child, ast.AnnAssign):
            names.update(_assigned_names(child.target))
        elif isinstance(child, ast.AugAssign):
            names.update(_assigned_names(child.target))
        elif isinstance(child, ast.Global):
            names.update(child.names)
        elif isinstance(child, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
            # Villkorliga importer och tilldelningar inuti block räknas också.
            for sub in ast.walk(child):
                if isinstance(sub, (ast.Import, ast.ImportFrom)):
                    for alias in sub.names:
                        names.add(alias.asname or alias.name.split(".")[0])
                elif isinstance(sub, ast.Assign):
                    for target in sub.targets:
                        names.update(_assigned_names(target))
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for arg in (
            list(node.args.args)
            + list(node.args.kwonlyargs)
            + list(node.args.posonlyargs)
        ):
            names.add(arg.arg)
        if node.args.vararg:
            names.add(node.args.vararg.arg)
        if node.args.kwarg:
            names.add(node.args.kwarg.arg)
    return names


def undefined_names(path: Path) -> list[str]:
    """Namn som används men varken finns i scope-kedjan eller är inbyggda.

    Scope-kedjan är det viktiga: en lokal import i en *syskonfunktion* räknas
    inte, men en variabel i en *omslutande* funktion gör det (closure).
    """
    import builtins as _b

    source = path.read_text(encoding="utf-8", errors="ignore")
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:  # pragma: no cover - ska aldrig hända
        return [f"kunde inte tolka filen: {exc}"]

    builtin_names = set(dir(_b)) | {"__file__", "__name__", "__doc__"}

    # Bygg förälder-länkar så att vi kan gå uppåt i scope-kedjan.
    parents: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node

    module_names = _bound_names(tree)
    problems: list[str] = []

    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        visible: set[str] = set(module_names)
        scope: ast.AST | None = func
        while scope is not None:
            visible |= _bound_names(scope)
            scope = parents.get(scope)
        # En except-handler binder sitt namn bara i sitt eget block – samla dem
        # och räkna dem som kända enbart där de faktiskt gäller.
        handler_names: dict[int, set[str]] = {}
        for node in ast.walk(func):
            if isinstance(node, ast.ExceptHandler) and node.name:
                for sub in ast.walk(node):
                    handler_names.setdefault(id(sub), set()).add(node.name)
        used: dict[str, int] = {}
        for node in ast.walk(func):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                handler_names.get(id(node), set())
                used.setdefault(node.id, node.lineno)
        # Namn som binds var som helst i funktionen (även i en inre def eller
        # sent i kroppen) räknas som kända – annars blir det falsklarm.
        assigned_anywhere = {
            node.id
            for node in ast.walk(func)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
        }
        # Comprehension- och lambdavariabler binds i sin egen lilla scope men
        # används inuti den – de måste räknas som kända här.
        for node in ast.walk(func):
            if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                for gen in node.generators:
                    assigned_anywhere.update(_assigned_names(gen.target))
            elif isinstance(node, ast.Lambda):
                for arg in (
                    list(node.args.args)
                    + list(node.args.kwonlyargs)
                    + list(node.args.posonlyargs)
                ):
                    assigned_anywhere.add(arg.arg)
                if node.args.vararg:
                    assigned_anywhere.add(node.args.vararg.arg)
                if node.args.kwarg:
                    assigned_anywhere.add(node.args.kwarg.arg)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not func:
                # En nästlad def binder sitt EGET namn i den omslutande
                # funktionen (det var felet som gav falsklarm på _cached_parse).
                assigned_anywhere.add(node.name)
                assigned_anywhere.update(_bound_names(node))
            elif isinstance(node, ast.ClassDef) and node is not func:
                assigned_anywhere.add(node.name)
        except_bound = set()
        for node in ast.walk(func):
            if isinstance(node, ast.ExceptHandler) and node.name:
                except_bound.add(node.name)
        for name in sorted(set(used) - visible - builtin_names - assigned_anywhere - except_bound):
            if name.split(".")[0] in OPTIONAL_MODULES:
                continue
            lineno = used.get(name, func.lineno)
            try:
                shown = path.resolve().relative_to(ROOT).as_posix()
            except ValueError:
                shown = path.name  # testfiler skapade i en temporärkatalog
            problems.append(
                f"{shown}:{lineno}: {func.name}() använder '{name}'"
            )
    return problems


class UndefinedNameTests(unittest.TestCase):
    def test_no_source_file_uses_an_undefined_name(self) -> None:
        problems: list[str] = []
        for path in _python_files():
            problems.extend(undefined_names(path))
        self.assertEqual(problems, [], "odefinierade namn:\n" + "\n".join(problems))

    def test_the_checker_actually_catches_a_missing_name(self) -> None:
        """Ett test som alltid är grönt bevisar ingenting."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "prov.py"
            sample.write_text(
                "def yttre():\n"
                "    from math import sqrt\n"
                "    return sqrt(4)\n"
                "\n"
                "def inre():\n"
                "    return sqrt(9)\n",
                encoding="utf-8",
            )
            problems = undefined_names(sample)
        self.assertEqual(len(problems), 1)
        self.assertIn("sqrt", problems[0])

    def test_local_imports_are_accepted(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "prov.py"
            sample.write_text(
                "def f():\n"
                "    from math import sqrt\n"
                "    return sqrt(4)\n",
                encoding="utf-8",
            )
            self.assertEqual(undefined_names(sample), [])

    def test_builtins_are_accepted(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "prov.py"
            sample.write_text(
                "def f(items):\n"
                "    return len([str(x) for x in items if x is not None])\n",
                encoding="utf-8",
            )
            self.assertEqual(undefined_names(sample), [])


if __name__ == "__main__":
    unittest.main()
