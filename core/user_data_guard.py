#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Användardata-skydd vid uppdatering – en enda sanning för hela appen.

Uppdateringen (från GitHub eller från en mapp) får **aldrig** skriva över,
radera eller flytta något som användaren har sparat. Det gäller både
standardplatsen (``<app>/.data``, ``Mallar/``, ``adresslistor/``, ``logs/``)
och de operativsystemsspecifika konfigurationsmappar appen annars använder
(``%APPDATA%\\E-postofferten``, ``~/Library/Application Support/E-postofferten``,
``~/.config/E-postofferten``).

Modulen är avsiktligt beroende-fri (bara stdlib) så att den kan användas av
uppdateraren innan något annat i appen är importerat.

FIL: core/user_data_guard.py
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List

# Kataloger (relativa app-roten) som är användarens egna.
USER_DIRS = (
    "Mallar",
    "adresslistor",
    "logs",
    ".data",
)

# Enskilda filnamn som alltid är användardata, oavsett var de ligger.
USER_FILE_NAMES = (
    "email_settings.json",
    "email_settings.json.bak",
    "sent_history.json",
    "contacts.json",
    "drafts.json",
    "recent_recipients.json",
)

# Ändelser som i praktiken alltid är lokalt tillstånd.
USER_SUFFIXES = (
    ".json",
    ".json.bak",
    ".log",
    ".sqlite",
    ".db",
)

# Katalognamn som appen använder för inställningar utanför appmappen.
CONFIG_DIR_NAMES = (
    "E-postofferten",
    "EmailApp",
)

# Undantag: källkod som råkar vara JSON och som SKA uppdateras med appen.
CODE_JSON_ALLOWED = frozenset(
    {
        "thunderbird/manifest.json",
        "thunderbird/protocol.json",
        "RELEASE-MANIFEST.json",
    }
)


def app_config_dirs(base_dir: Path) -> List[Path]:
    """Kataloger där appen kan spara inställningar på den här datorn."""
    base = Path(base_dir)
    dirs: List[Path] = [base / ".data"]
    try:
        appdata = os.getenv("APPDATA")
    except Exception:
        appdata = ""
    if appdata:
        dirs.append(Path(appdata) / "E-postofferten")
    try:
        home = Path.home()
    except Exception:
        home = None
    if home is not None:
        dirs.extend(
            [
                home / "Library" / "Application Support" / "E-postofferten",
                home / ".config" / "E-postofferten",
            ]
        )
    return dirs


def _parts(path: Path) -> tuple:
    return tuple(part.lower() for part in Path(path).parts)


def is_user_data(path: Path, base_dir: Path) -> bool:
    """True om ``path`` är användarens sparade data och aldrig får skrivas över.

    Kontrollen är avsiktligt *bred*: hellre att en kodfil hoppas över än att
    en enda sparad kontakt, mall eller inställning skrivs över.
    """
    raw = Path(path)
    try:
        rel = raw.resolve().relative_to(Path(base_dir).resolve())
    except Exception:
        rel = None

    if rel is not None:
        rel_posix = rel.as_posix().lstrip("./")
        if rel_posix.lower() in CODE_JSON_ALLOWED:
            return False
        parts = _parts(rel)
        if parts and parts[0] in {name.lower() for name in USER_DIRS}:
            return True
        name = rel.name.lower()
    else:
        name = raw.name.lower()
        # Utanför app-roten: en känd datafil, eller en fil som ligger i en
        # katalog appen använder för användardata (%APPDATA%/E-postofferten,
        # ~/.config/E-postofferten, …), är också användardata.
        lowered = {part.lower() for part in raw.parts}
        in_user_dir = bool(lowered & {n.lower() for n in USER_DIRS}) or bool(
            lowered & {n.lower() for n in CONFIG_DIR_NAMES}
        )
        if not (in_user_dir or name in {n.lower() for n in USER_FILE_NAMES}):
            return False

    if name in {n.lower() for n in USER_FILE_NAMES}:
        return True
    if any(name.endswith(suffix) for suffix in USER_SUFFIXES):
        return True
    return False


def protected_paths(base_dir: Path) -> Iterable[Path]:
    """Alla kataloger som uppdateringen ska lämna helt i fred."""
    base = Path(base_dir)
    for name in USER_DIRS:
        yield base / name


def snapshot(base_dir: Path) -> dict:
    """Liten ``relativ sökväg → (storlek, mtime)``-bild av användardata.

    Används av testerna (och av uppdaterarens egenkontroll) för att bevisa
    att inget användardata ändrades under en uppdatering.
    """
    base = Path(base_dir)
    result = {}
    for root in protected_paths(base):
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            result[path.relative_to(base).as_posix()] = (stat.st_size, stat.st_mtime_ns)
    for name in USER_FILE_NAMES:
        candidate = base / name
        if candidate.is_file():
            try:
                stat = candidate.stat()
            except OSError:
                continue
            result[name] = (stat.st_size, stat.st_mtime_ns)
    return result


# Tak för innehållsbackupen (användardata är normalt små textfiler).
MAX_BACKUP_FILE_BYTES = 5 * 1024 * 1024
MAX_BACKUP_TOTAL_BYTES = 64 * 1024 * 1024


def capture_contents(base_dir: Path) -> dict:
    """Läs in användardata till minnet så att den kan återställas exakt.

    Används av uppdateraren: om något mot förmodan rör användardata under en
    uppdatering skrivs originalet tillbaka byte-för-byte. Stora filer
    (t.ex. enorma loggar) hoppas över – de täcks av den vanliga
    föruppdateringsbackupen i ``.data/pre_update_backups``.
    """
    base = Path(base_dir)
    captured: dict = {}
    total = 0
    for root in protected_paths(base):
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.is_symlink():
                continue
            try:
                if path.stat().st_size > MAX_BACKUP_FILE_BYTES:
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            total += len(data)
            if total > MAX_BACKUP_TOTAL_BYTES:
                return captured
            captured[path.relative_to(base).as_posix()] = data
    for name in USER_FILE_NAMES:
        candidate = base / name
        if not candidate.is_file():
            continue
        try:
            if candidate.stat().st_size > MAX_BACKUP_FILE_BYTES:
                continue
            data = candidate.read_bytes()
        except OSError:
            continue
        total += len(data)
        if total > MAX_BACKUP_TOTAL_BYTES:
            return captured
        captured[name] = data
    return captured


def restore_contents(base_dir: Path, captured: dict) -> List[str]:
    """Skriv tillbaka tidigare inläst användardata. Returnerar felrader."""
    base = Path(base_dir)
    failures: List[str] = []
    for rel, data in sorted(captured.items()):
        target = base / rel
        try:
            if target.is_file() and target.read_bytes() == data:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".mailoffer-restore")
            tmp.write_bytes(data)
            os.replace(tmp, target)
        except OSError as exc:
            failures.append(f"{rel}: {exc}")
    return failures


# Filer som appen skriver i hela tiden, även medan en uppdatering pågår.
# De får aldrig räknas som "uppdateringen rörde användardata" – det var
# precis den fällan som fick uppdateraren att rulla tillbaka en fullt giltig
# installation: loggningen skrev en rad i logs/errors.log under kopieringen,
# jämförelsen såg en ändrad fil och allt återställdes.
NOISY_PREFIXES = (
    "logs/",
    ".data/pre_update_backups/",
)
NOISY_SUFFIXES = (
    ".log",
    ".lock",
    ".tmp",
    ".pid",
)


def is_noisy_path(relative: str) -> bool:
    """Sant för loggar, lås och temporärfiler som ändras av ren drift."""
    text = str(relative or "").replace("\\", "/").lower()
    if any(text.startswith(prefix) for prefix in NOISY_PREFIXES):
        return True
    return any(text.endswith(suffix) for suffix in NOISY_SUFFIXES)


def is_noisy_change(relative: str, before, after) -> bool:
    """Bara *tillväxt* i en logg är ofarlig drift – allt annat ska granskas.

    ``is_noisy_path`` undantar hela ``logs/``. Det var nödvändigt (appen skriver
    i loggen medan uppdateringen kopierar filer), men det gjorde skyddet för
    trubbigt: om en logg *krymper*, byts ut eller försvinner kan det betyda att
    uppdateraren skrev över något den inte skulle. Här skiljer vi på:
    * loggen blev större eller ny       → ofarlig drift
    * loggen blev mindre, ändrad trots samma storlek, eller borta → granska
    """
    if not is_noisy_path(relative):
        return False
    # Lås- och temporärfiler lever sitt eget liv och försvinner hela tiden.
    text = str(relative or "").replace("\\", "/").lower()
    if any(text.endswith(suffix) for suffix in (".lock", ".tmp", ".pid")):
        return True
    if before is None:
        return True  # ny fil – appen får skapa egen data
    if after is None:
        return False  # borta – det ska granskas
    try:
        size_before, size_after = int(before[0]), int(after[0])
    except (TypeError, ValueError, IndexError):
        return False
    return size_after >= size_before


def changed_paths(before: dict, after: dict) -> List[str]:
    """Sökvägar som ändrades, försvann eller tillkom mellan två bilder.

    Loggar, låsfiler och temporärfiler undantas: appen skriver dem under
    tiden uppdateringen körs, och de säger ingenting om användarens data.
    """
    changed = [
        key
        for key in sorted(before)
        if after.get(key) != before.get(key)
        and not is_noisy_change(key, before.get(key), after.get(key))
    ]
    # Bara *ändrade* och *borttagna* filer räknas: appen får själv skapa ny
    # data i de skyddade mapparna, men aldrig röra det som redan finns.
    return changed


__all__ = [
    "CODE_JSON_ALLOWED",
    "CONFIG_DIR_NAMES",
    "USER_DIRS",
    "USER_FILE_NAMES",
    "USER_SUFFIXES",
    "app_config_dirs",
    "capture_contents",
    "changed_paths",
    "is_noisy_path",
    "is_noisy_change",
    "NOISY_PREFIXES",
    "NOISY_SUFFIXES",
    "is_user_data",
    "protected_paths",
    "restore_contents",
    "snapshot",
]
