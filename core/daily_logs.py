#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Avancerat dagligt loggsystem för E-postofferten.

Regler (hårda, se ``AGENTS.md`` §14):

* Dagens aktiva logg består av **högst 3 filer** i ``logs/``:
  ``app.log``, ``startup.log`` och ``errors.log``.
* Rullar ``app.log`` över storleksgränsen flyttas den *direkt* till
  ``logs/archive/YYYY-MM-DD/`` – aldrig till ``app.log.1``/``.2`` som
  skulle bli extra aktiva filer för dagen.
* Gårdagens loggar arkiveras (verifierat, zippat) och raderas efter
  ``RETENTION_DAYS = 7`` dagar (se ``core/log_archive.py``).
* ``errors.log`` är den samlade felloggen med **alla aktiva, ej
  åtgärdade fel** och arkiveras aldrig medan fel är öppna.

Modulen är avsiktligt beroendefri (endast stdlib) så att den kan
användas både av ``core/logger.py`` och av test/CI utan Qt.

FIL: core/daily_logs.py
"""

from __future__ import annotations

import logging
import os
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

#: Maximalt antal aktiva loggfiler för en och samma dag.
MAX_ACTIVE_LOG_FILES = 3

#: De filnamn som får vara aktiva i ``logs/`` under dagen.
ACTIVE_LOG_NAMES: Tuple[str, ...] = ("app.log", "startup.log", "errors.log")

#: Roll-back-filer som alltid hör till den samlade felloggen.
RESERVED_ERROR_NAMES: Tuple[str, ...] = (
    "errors.log",
    "unresolved-errors.log",
    "resolved-errors.log",
)


def daily_active_log_names() -> Tuple[str, ...]:
    """Returnera de filnamn som räknas som dagens aktiva loggar."""
    return ACTIVE_LOG_NAMES


def is_active_log_name(name: str) -> bool:
    """True om filnamnet är en av dagens aktiva loggfiler."""
    return str(name or "") in ACTIVE_LOG_NAMES


def rotate_oversized_log(
    log_file: Path,
    max_bytes: int,
    *,
    today: Optional[date] = None,
    keep_max_active: int = MAX_ACTIVE_LOG_FILES,
) -> Optional[Path]:
    """Flytta en för stor aktiv logg till dagens arkivmapp.

    Returnerar sökvägen till den arkiverade kopian, eller ``None`` om
    ingen rotation behövdes/gick att göra. Filen flyttas (inte kopieras)
    så att antalet aktiva filer för dagen aldrig ökar.

    Säkerhet: arkivmappen får aldrig vara en symbolisk länk, och
    ``max_bytes <= 0`` stänger av rotationen.
    """
    try:
        path = Path(log_file)
        limit = int(max_bytes)
    except (TypeError, ValueError):
        return None
    if limit <= 0 or not path.is_file() or path.is_symlink():
        return None
    try:
        if path.stat().st_size < limit:
            return None
    except OSError:
        return None
    if keep_max_active < 1:
        keep_max_active = 1
    day = today or date.today()
    archive_root = path.parent / "archive"
    if archive_root.is_symlink():
        return None
    day_dir = archive_root / day.isoformat()
    try:
        day_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    stamp = datetime.now().strftime("%H%M%S")
    target = day_dir / f"{path.name}.{stamp}.rotated"
    counter = 1
    while target.exists():
        target = day_dir / f"{path.name}.{stamp}-{counter}.rotated"
        counter += 1
    try:
        os.replace(path, target)
    except OSError:
        # Windows: filen kan vara öppen av en annan skrivare just nu.
        # Då behåller vi originalfilen och försöker igen nästa gång.
        return None
    return target


class DailySizeRotatingHandler(logging.FileHandler):
    """FileHandler som roterar till dagens arkiv i stället för ``.1``-filer.

    ``logging.handlers.RotatingFileHandler`` skapar ``app.log.1`` …
    ``app.log.N`` vilket bryter mot regeln om högst 3 aktiva loggfiler
    per dag. Den här hanteraren flyttar den fulla filen till
    ``logs/archive/YYYY-MM-DD/`` och fortsätter skriva i en ny,
    tom ``app.log`` – alltså fortfarande bara en aktiv ``app.log``.
    """

    def __init__(
        self,
        filename,
        max_bytes: int = 2 * 1024 * 1024,
        *args,
        **kwargs,
    ) -> None:
        self.max_bytes = max(0, int(max_bytes))
        super().__init__(filename, *args, **kwargs)

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D102
        try:
            if self.max_bytes and self.stream is not None:
                if self.stream.tell() >= self.max_bytes:
                    self._rotate_now()
        except (OSError, ValueError):
            pass
        super().emit(record)

    def _rotate_now(self) -> None:
        """Stäng, flytta till dagens arkiv och öppna en ny tom fil."""
        try:
            if self.stream is not None:
                self.stream.flush()
                self.stream.close()
        finally:
            self.stream = None
        rotate_oversized_log(Path(self.baseFilename), self.max_bytes)
        self.stream = self._open()


def stray_active_logs(
    directory: Path, *, extra_active: Iterable[str] = ()
) -> List[Path]:
    """Lista aktiva loggfiler utöver de tillåtna tre.

    Används för städning/diagnostik: allt som heter ``app.log.1``,
    ``startup.log.2`` eller liknande är rester från den gamla
    rotationsmodellen och ska arkiveras i stället.
    """
    root = Path(directory)
    allowed = set(ACTIVE_LOG_NAMES) | {str(name) for name in extra_active}
    strays: List[Path] = []
    try:
        entries = list(root.iterdir())
    except OSError:
        return strays
    for entry in entries:
        if not entry.is_file() or entry.is_symlink():
            continue
        name = entry.name
        if name in allowed:
            continue
        if name.startswith("."):
            continue
        if ".log." in name or (name.endswith(".log") and name not in allowed):
            strays.append(entry)
    return strays


def active_log_file_count(directory: Path) -> int:
    """Antal aktiva loggfiler i ``logs/`` (ska vara <= 3)."""
    root = Path(directory)
    try:
        return sum(
            1
            for entry in root.iterdir()
            if entry.is_file() and entry.name in ACTIVE_LOG_NAMES
        )
    except OSError:
        return 0


def _existing_archive(directory: Path, name: str, day: date, data: bytes):
    """Returnera befintlig verifierad arkivfil för *data*, annars None."""
    import hashlib

    digest = hashlib.sha256(data).hexdigest()[:16]
    target = Path(directory) / "archive" / day.isoformat() / f"{name}-{digest}.zip"
    return target if target.is_file() else None


def archive_stray_logs(
    directory: Path, *, today: Optional[date] = None
) -> List[Path]:
    """Arkivera rester från gamla rotationer (``app.log.1`` m.fl.).

    Bara *dagens aktiva* filer får ligga kvar i ``logs/``. Äldre
    ``.log.N``-filer och okända ``*.log``-filer flyttas verifierat in i
    ``logs/archive/YYYY-MM-DD/`` så att katalogen åter har högst tre
    aktiva filer. ``errors.log`` och dess syskon rörs aldrig.
    """
    from core.log_archive import snapshot

    day = today or date.today()
    archived: List[Path] = []
    for stray in stray_active_logs(directory):
        name = stray.name
        if name in RESERVED_ERROR_NAMES or name.startswith(
            ("errors.log", "unresolved-errors", "resolved-errors")
        ):
            continue
        try:
            raw = stray.read_bytes()
            if len(raw) > 50 * 1024 * 1024:
                continue
            target = snapshot(Path(directory), name, day, raw)
        except OSError:
            continue
        if target is None:
            # Redan arkiverad med identiskt innehåll (samma zip finns) –
            # då är det säkert att ta bort den lösa kopian.
            existing = _existing_archive(Path(directory), name, day, raw)
            if existing is None:
                continue
            target = existing
        try:
            stray.unlink()
        except OSError:
            continue
        archived.append(target)
    return archived


def run_daily_log_maintenance(
    directory: Path, *, today: Optional[date] = None
) -> dict:
    """Kör dagligt loggunderhåll: städa, arkivera och rensa efter 7 dagar.

    Returnerar en kort sammanfattning ``{archived, pruned, active}``.
    Den samlade felloggen (``errors.log``) arkiveras aldrig här – den
    hanteras av ``core/error_log.py`` som bara pensionerar loggar vars
    fel redan registrerats.
    """
    from core.log_archive import prune_archived_logs

    day = today or date.today()
    root = Path(directory)
    archived = archive_stray_logs(root, today=day)
    pruned = 0
    try:
        pruned = int(prune_archived_logs(root, today=day))
    except Exception:  # pragma: no cover - defekt arkiv ska aldrig krascha appen
        pruned = 0
    return {
        "archived": len(archived),
        "pruned": pruned,
        "active": active_log_file_count(root),
    }


__all__ = [
    "ACTIVE_LOG_NAMES",
    "DailySizeRotatingHandler",
    "MAX_ACTIVE_LOG_FILES",
    "RESERVED_ERROR_NAMES",
    "active_log_file_count",
    "archive_stray_logs",
    "daily_active_log_names",
    "is_active_log_name",
    "rotate_oversized_log",
    "run_daily_log_maintenance",
    "stray_active_logs",
]
