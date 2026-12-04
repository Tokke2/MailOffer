#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kvalitetsgrind före publicering: en release får aldrig gå ut trasig.

`verify_release_ready()` svarar på frågan "är det här säkert att publicera,
och kommer appens egen uppdaterare att acceptera paketet?". Den används av
`tools/sync_latest_release.py` innan taggen flyttas och av CI-jobbet
`sync-latest-release` innan releasen markeras som `Latest`.

Kontrollerna är avsiktligt hårda men snabba (några sekunder på 200 filer):

1. Alla Python-filer kompilerar och har korrekt kodning.
2. `BUILD_ID` finns, är numeriskt och matchar release-noten.
3. Inga förbjudna filer (binärer, hemligheter, användardata) i paketet.
4. Release-manifestet stämmer med filerna på disk (SHA-256).
5. Kritiska startfiler finns (annars kan appen inte starta alls).
6. Inga trasiga importer i kärnmodulerna (statisk kontroll, ingen körning).
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from core.release_manifest import (
    build_manifest,
    find_forbidden,
    collect_release_files,
    release_stats,
    verify_tree_against_manifest,
)

REQUIRED_FILES = (
    "main.pyw",
    "core/version.py",
    "core/github_update.py",
    "core/app_update.py",
    "core/release_manifest.py",
    "core/self_heal.py",
    "ui/main_window.py",
    "requirements.txt",
)

# Moduler som måste vara importerbara för att appen ska starta.
CRITICAL_MODULES = (
    "core/version.py",
    "core/github_update.py",
    "core/app_update.py",
    "core/self_heal.py",
    "core/release_manifest.py",
    "core/version.py",
)

_BUILD_RE = re.compile(r'BUILD_ID\s*=\s*["\']([0-9]{6,})["\']')


@dataclass
class ReleaseCheck:
    ok: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: Dict[str, object] = field(default_factory=dict)

    def fail(self, message: str) -> None:
        self.ok = False
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def summary(self) -> str:
        if self.ok:
            return f"Release klar: {self.info.get('file_count', '?')} filer, inga fel."
        return "Release stoppad: " + "; ".join(self.errors[:4])


def check_python_syntax(root: Path, check: ReleaseCheck) -> None:
    root = Path(root)
    broken: List[str] = []
    checked = 0
    for path in sorted(root.rglob("*.py")) + sorted(root.rglob("*.pyw")):
        rel = path.relative_to(root).as_posix()
        if "/.git/" in rel or rel.startswith(".git/") or "__pycache__" in rel:
            continue
        checked += 1
        try:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=rel)
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            broken.append(f"{rel}: {exc}")
    check.info["python_files"] = checked
    if broken:
        check.fail("Trasig Python-kod: " + "; ".join(broken[:5]))


def check_build_id(root: Path, check: ReleaseCheck, *, expected: str = "") -> None:
    version_file = Path(root) / "core" / "version.py"
    try:
        match = _BUILD_RE.search(version_file.read_text(encoding="utf-8"))
    except OSError as exc:
        check.fail(f"Kan inte läsa core/version.py: {exc}")
        return
    if not match:
        check.fail("core/version.py saknar ett numeriskt BUILD_ID.")
        return
    build_id = match.group(1)
    check.info["build_id"] = build_id
    if expected and str(expected).strip() and str(expected).strip() != build_id:
        check.fail(f"BUILD_ID {build_id} matchar inte förväntat {expected}.")


def check_required_files(root: Path, check: ReleaseCheck) -> None:
    root = Path(root)
    missing = [rel for rel in REQUIRED_FILES if not (root / rel).is_file()]
    if missing:
        check.fail("Saknade startfiler: " + ", ".join(missing))


def check_critical_imports(root: Path, check: ReleaseCheck) -> None:
    """Statisk kontroll: kritiska moduler ska parsa och ha rimliga importer."""
    root = Path(root)
    problems: List[str] = []
    for rel in CRITICAL_MODULES:
        path = root / rel
        if not path.is_file():
            problems.append(f"{rel} saknas")
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            problems.append(f"{rel}: {exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                if node.module.split(".")[0] in {"core", "ui", "script", "tools"}:
                    target = root / (node.module.replace(".", "/") + ".py")
                    package = root / node.module.replace(".", "/")
                    if not target.is_file() and not (package / "__init__.py").is_file():
                        problems.append(f"{rel} importerar saknad modul {node.module}")
    if problems:
        check.fail("Trasiga importer: " + "; ".join(problems[:5]))


def check_no_forbidden_files(root: Path, check: ReleaseCheck) -> None:
    root = Path(root)
    files = collect_release_files(root)
    # Skanna ALLA filer (inte bara paketmedlemmarna) efter hemligheter och
    # binärer – en fil som uteslutits ur paketet kan ändå vara en läcka.
    all_files = [
        p
        for p in root.rglob("*")
        if p.is_file()
        and not any(
            part in {".git", ".venv", "venv", "__pycache__", "node_modules", ".data", "logs"}
            for part in p.relative_to(root).parts
        )
    ]
    forbidden = find_forbidden(all_files + files, root)
    from core.release_manifest import find_email_leaks

    leaks = find_email_leaks(all_files, root)
    if leaks:
        check.fail(
            "Riktiga e-postadresser får inte publiceras: " + ", ".join(leaks[:5])
        )
    check.info["file_count"] = len(files)
    check.info["total_bytes"] = sum(p.stat().st_size for p in files)
    if forbidden:
        check.fail("Förbjudna filer i paketet: " + ", ".join(forbidden[:5]))


def check_manifest_roundtrip(root: Path, check: ReleaseCheck, *, build_id: str = "") -> None:
    """Bygg manifestet i minnet och verifiera att det matchar disken."""
    root = Path(root)
    manifest = build_manifest(root, build_id=build_id)
    missing, mismatched, extra = verify_tree_against_manifest(root, manifest)
    if missing or mismatched:
        check.fail(
            "Release-manifestet stämmer inte: "
            + ", ".join((missing + mismatched)[:5])
        )
    stats = release_stats(root)
    check.info["by_suffix"] = stats["by_suffix"]


def check_release_notes_are_clean(note: str, check: ReleaseCheck) -> None:
    text = str(note or "")
    if len(text) > 30000:
        check.warn("Release-noten är mycket lång (>30 000 tecken).")
    if "<!-- build:" in text and not re.search(r"<!--\s*build:\s*\d+\s*-->", text):
        check.warn("Release-noten innehåller en trasig build-markör.")


def verify_release_ready(
    root: Path,
    *,
    expected_build_id: str = "",
    note: str = "",
) -> ReleaseCheck:
    """Kör alla grindar. `ok=False` betyder: publicera inte."""
    root = Path(root)
    check = ReleaseCheck()
    steps: Iterable = (
        lambda: check_required_files(root, check),
        lambda: check_python_syntax(root, check),
        lambda: check_build_id(root, check, expected=expected_build_id),
        lambda: check_critical_imports(root, check),
        lambda: check_no_forbidden_files(root, check),
        lambda: check_manifest_roundtrip(root, check, build_id=expected_build_id),
        lambda: check_release_notes_are_clean(note, check),
    )
    for step in steps:
        try:
            step()
        except Exception as exc:  # en trasig grind får aldrig se ut som grönt
            check.fail(f"Kontrollen kraschade: {exc}")
    return check
