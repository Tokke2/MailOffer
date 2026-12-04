#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""En enda sanning för vad som får ingå i en release och hur den verifieras.

Både release-verktyget (`tools/sync_latest_release.py`) och appens
uppdaterare (`core/github_update.py`) importerar härifrån. Då kan en release
aldrig innehålla något som uppdateraren vägrar installera, och tvärtom.

Skyddsnivåerna är medvetet försiktiga:

* Användardata (`Mallar/`, `adresslistor/`, `logs/`, `.data/`, `*.json`)
  följer aldrig med i ett release-paket.
* Binärer, cachar och hemligheter blockerar hela releasen (fail fast).
* Varje paket får en `RELEASE-MANIFEST.json` med SHA-256 per fil, så att
  en halv eller manipulerad nedladdning kan upptäckas innan något skrivs.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Dict, Iterable, List, Optional, Tuple

MANIFEST_NAME = "RELEASE-MANIFEST.json"
MANIFEST_VERSION = 1

# Kataloger som aldrig hör hemma i ett release-paket.
EXCLUDED_DIR_NAMES = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".arena",
        ".cache",
        "node_modules",
        "build",
        "dist",
        "logs",
        ".data",
        "adresslistor",
        "Mallar",
        "coverage",
        "htmlcov",
    }
)

# Binärer och hemligheter: om de finns i paketet ska releasen STOPPAS.
FORBIDDEN_SUFFIXES = frozenset(
    {
        ".exe",
        ".dll",
        ".msi",
        ".scr",
        ".com",
        ".pif",
        ".cpl",
        ".hta",
        ".sys",
        ".pem",
        ".key",
        ".p12",
        ".pfx",
        ".pyc",
        ".pyo",
    }
)

FORBIDDEN_NAME_PARTS = ("credential", "secret", "id_rsa", ".netrc")

# Användardata som aldrig får skickas med, men som inte ska stoppa releasen
# (den kan finnas lokalt i arbetskatalogen).
USER_DATA_DIR_NAMES = frozenset({"mallar", "adresslistor", "logs", ".data"})
USER_DATA_SUFFIXES = frozenset({".json"})


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _looks_like_code_json(rel: PurePosixPath) -> bool:
    """Några få JSON-filer är källkod (t.ex. Thunderbirds manifest)."""
    return rel.as_posix().lower() in {"thunderbird/manifest.json", "thunderbird/protocol.json"}


# E-postadresser hör aldrig hemma i ett release-paket: en riktig kund- eller
# leverantörsadress som råkar hamna i en testfil eller dokumentation ska
# stoppa releasen innan den publiceras.
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SAFE_EMAIL_DOMAINS = ("example.com", "example.se", "exempel.se", "example.org")
SAFE_EMAIL_TLDS = (".invalid", ".test", ".example", ".local", ".localdomain")

# Filer där en e-postadress är själva programlogiken (bryggan till
# Thunderbird använder ett lokalt ID, inte en riktig adress).
EMAIL_SCAN_ALLOWED = frozenset(
    {
        "thunderbird/manifest.json",
        "thunderbird/protocol.json",
        "core/tb_bridge.py",
        # Tredjepartslicens som återges ordagrant (Debian/fontprojektet).
        "docs/branding-font-license.txt",
    }
)


def is_safe_email(address: str) -> bool:
    """True för dokumentationsadresser (example.com, *.test, *.invalid …)."""
    text = str(address or "").strip().lower()
    if "@" not in text:
        return True
    domain = text.rsplit("@", 1)[1]
    if domain in SAFE_EMAIL_DOMAINS:
        return True
    return domain.endswith(SAFE_EMAIL_TLDS)


def is_release_member(rel: PurePosixPath) -> bool:
    """True om den relativa sökvägen får ingå i ett release-paket."""
    parts = [p.lower() for p in rel.parts]
    if not parts:
        return False
    # Användardata (Mallar/, adresslistor/, logs/, .data/ …) följer aldrig med.
    if any(part in EXCLUDED_DIR_NAMES or part in USER_DATA_DIR_NAMES for part in parts):
        return False
    name = parts[-1]
    if name.endswith((".log", ".pyc", ".pyo", ".tmp", ".bak", ".orig", ".rej")):
        return False
    if name.startswith(".mailoffer-") or name.startswith("~$"):
        return False
    if name == MANIFEST_NAME.lower():
        return False
    if rel.suffix.lower() in FORBIDDEN_SUFFIXES:
        return False
    if any(marker in name for marker in FORBIDDEN_NAME_PARTS):
        return False
    if rel.suffix.lower() in USER_DATA_SUFFIXES and not _looks_like_code_json(rel):
        return False
    return True


# Bara textfiler kan bära en e-postadress; binärer hoppas över.
_TEXT_SUFFIXES = frozenset(
    {".py", ".pyw", ".md", ".txt", ".json", ".yml", ".yaml", ".html", ".js", ".css", ".csv", ".tsv"}
)


def find_email_leaks(paths: Iterable[Path], root: Path) -> List[str]:
    """Riktiga e-postadresser i repot.

    Avsiktligt bredare än release-paketet: även filer som *inte* publiceras
    (t.ex. ``docs/``-licenstexter) ska vara fria från riktiga adresser, så
    att inget kan läcka ut av misstag vid en framtida ändring.
    """
    root = Path(root)
    hits: List[str] = []
    for path in paths:
        path = Path(path)
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if rel.as_posix().lower() in EMAIL_SCAN_ALLOWED:
            continue
        if rel.suffix.lower() not in _TEXT_SUFFIXES:
            continue
        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in EMAIL_PATTERN.findall(text):
            if not is_safe_email(match):
                hits.append(f"{rel.as_posix()} ({match})")
                break
    return sorted(set(hits))


def find_forbidden(paths: Iterable[Path], root: Path) -> List[str]:
    """Returnera relativa sökvägar som absolut inte får publiceras."""
    root = Path(root)
    hits: List[str] = []
    for path in paths:
        try:
            rel = Path(path).relative_to(root)
        except ValueError:
            continue
        rel_posix = PurePosixPath(rel.as_posix())
        name = rel_posix.name.lower()
        suffix = rel_posix.suffix.lower()
        if suffix in FORBIDDEN_SUFFIXES:
            hits.append(rel_posix.as_posix())
            continue
        if any(part in name for part in FORBIDDEN_NAME_PARTS):
            hits.append(rel_posix.as_posix())
    return sorted(set(hits))


def collect_release_files(
    root: Path,
    *,
    extra_excludes: Iterable[str] = (),
) -> List[Path]:
    """Alla filer som hör till releasen, sorterat och utan användardata."""
    root = Path(root)
    extra = {str(item).replace("\\", "/").strip("/").lower() for item in extra_excludes if item}
    files: List[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        rel_posix = PurePosixPath(rel.as_posix())
        rel_lower = rel_posix.as_posix().lower()
        if any(rel_lower == item or rel_lower.startswith(item + "/") for item in extra):
            continue
        if is_release_member(rel_posix):
            files.append(path)
    return files


def release_stats(root: Path, *, extra_excludes: Iterable[str] = ()) -> Dict[str, object]:
    """Sammanfattning att visa i release-noten: filer, storlek, förbjudna filer."""
    root = Path(root)
    files = collect_release_files(root, extra_excludes=extra_excludes)
    total = sum(p.stat().st_size for p in files)
    by_suffix: Dict[str, int] = {}
    for path in files:
        key = path.suffix.lower() or "(ingen ändelse)"
        by_suffix[key] = by_suffix.get(key, 0) + 1
    return {
        "count": len(files),
        "bytes": total,
        "by_suffix": dict(sorted(by_suffix.items(), key=lambda kv: (-kv[1], kv[0]))),
        "forbidden": find_forbidden(files, root),
    }


def sha256_of(path: Path) -> str:
    return _sha256(Path(path))


def build_manifest(
    root: Path,
    *,
    build_id: str = "",
    version: str = "",
    commit_sha: str = "",
    extra_excludes: Iterable[str] = (),
) -> Dict[str, object]:
    """Manifest med storlek + SHA-256 för varje fil i releasen."""
    root = Path(root)
    files = collect_release_files(root, extra_excludes=extra_excludes)
    entries: Dict[str, Dict[str, object]] = {}
    for path in files:
        rel = PurePosixPath(path.relative_to(root).as_posix()).as_posix()
        entries[rel] = {"sha256": _sha256(path), "bytes": path.stat().st_size}
    return {
        "manifest_version": MANIFEST_VERSION,
        "build_id": str(build_id or ""),
        "version": str(version or ""),
        "commit_sha": str(commit_sha or ""),
        "file_count": len(entries),
        "total_bytes": sum(int(item["bytes"]) for item in entries.values()),
        "files": dict(sorted(entries.items())),
    }


def write_manifest(path: Path, manifest: Dict[str, object]) -> Path:
    path = Path(path)
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    return path


def read_manifest(path: Path) -> Optional[Dict[str, object]]:
    """Läs och validera ett manifest. Trasigt manifest → None."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    if int(payload.get("manifest_version") or 0) != MANIFEST_VERSION:
        return None
    files = payload.get("files")
    if not isinstance(files, dict) or not files:
        return None
    return payload


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def verify_tree_against_manifest(
    root: Path, manifest: Dict[str, object]
) -> Tuple[List[str], List[str], List[str]]:
    """Jämför ett uppackat paket mot manifestet.

    Returns: ``(missing, mismatched, extra)`` – alla tre tomma = frisk release.
    """
    root = Path(root)
    files = manifest.get("files") if isinstance(manifest, dict) else {}
    if not isinstance(files, dict):
        return ["<manifest>"], [], []
    missing: List[str] = []
    mismatched: List[str] = []
    expected = set()
    for rel, meta in files.items():
        rel_posix = PurePosixPath(str(rel).replace("\\", "/")).as_posix()
        expected.add(rel_posix)
        if not isinstance(meta, dict):
            mismatched.append(rel_posix)
            continue
        want = str(meta.get("sha256") or "").lower()
        path = root / rel_posix
        if not path.is_file():
            missing.append(rel_posix)
            continue
        if not _SHA256_RE.fullmatch(want):
            mismatched.append(rel_posix)
            continue
        if _sha256(path) != want:
            mismatched.append(rel_posix)
    extra: List[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel_posix = PurePosixPath(path.relative_to(root).as_posix()).as_posix()
        if rel_posix == MANIFEST_NAME or rel_posix in expected:
            continue
        # Användardata, loggar och cachar är inte "extra" – de hör till
        # installationen och får aldrig röras av en uppdatering.
        if not is_release_member(PurePosixPath(rel_posix)):
            continue
        extra.append(rel_posix)
    return sorted(missing), sorted(mismatched), sorted(extra)
