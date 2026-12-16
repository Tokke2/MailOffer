#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hela loggtexten till urklipp med ett klick – för snabb felsökning (#F61).

Varför modulen finns
--------------------
När något går fel ber supporten (eller utvecklaren) om "loggarna". Tidigare
fick användaren öppna ``logs/`` i Utforskaren, leta upp tre filer, öppna dem
och kopiera var för sig – och glömde nästan alltid ``startup.log`` eller
``errors.log``. Resultatet blev en halv bild och en extra fråga.

Här byggs **en** text av det som behövs för felsökning (#F66):

* ``logs/app.log`` och ``logs/startup.log`` filtreras till **dagens datum**.
* ``logs/errors.log`` samlar **alla kvarvarande, ej åtgärdade fel**. Hela
  filen följer med – även fel som först sågs en tidigare dag – eftersom de
  fortfarande är åtgärdspunkter. Åtgärdade fel finns inte kvar i filen
  (``core.open_errors.auto_cleanup_fixed_issues`` tar bort dem), så urvalet
  blir automatiskt "det som fortfarande är trasigt".
* Loggarna roterar vid midnatt och när en fil blir stor. Rader som redan
  flyttats till ``logs/archive/<dagens datum>/`` **är** dagens loggar och
  följer därför med, medan äldre dagar i arkivet lämnas utanför.
* Övriga dagar finns kvar i ``logs/archive/`` för den som behöver dem – men de
  hör inte hemma i ett urklipp som ska förklara "vad hände idag".

Sätt ``keep_open_errors=False`` för att i stället filtrera även ``errors.log``
på dagens datum (används av test och av en strikt "bara idag"-vy).

Hela modulen är Qt-oberoende så att den kan testas utan PyQt6.

Hårda regler
------------
* Läser **aldrig** mer än ``MAX_FILE_BYTES`` per fil (den sista delen), så att
  urklippet aldrig kan bli hundratals megabyte av en enorm logg.
* Saknade filer hoppas över, och en oläsbar fil blir en rad i texten i stället
  för ett undantag – kopieringen får aldrig misslyckas för att *en* fil bråkar.
* ``redact_emails()`` maskerar e-postadresser men lovar inget mer: resten av
  texten kan innehålla kunduppgifter, och rubriken säger det rakt ut.

FIL: core/log_copy.py
"""

from __future__ import annotations

import platform
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from core.daily_logs import RESERVED_ERROR_NAMES, daily_active_log_names
from core.log_archive import filter_today_log_text
from core.version import BUILD_ID, __version__ as APP_VERSION

#: Max antal byte som läses per loggfil (den sista delen av filen).
MAX_FILE_BYTES = 2 * 1024 * 1024

#: Hur många arkiverade loggfiler som får följa med när arkivet tas med.
MAX_ARCHIVE_FILES = 6

#: Filnamn som hör till en dag men aldrig är "dagens aktiva" logg.
ARCHIVE_SUFFIXES: Tuple[str, ...] = (".log", ".txt")

_RULE = "=" * 78

#: E-postadresser (medvetet enkel – hellre en maskering för mycket).
_EMAIL_RE = re.compile(r"([A-Za-z0-9._%+\-]{1,64})@([A-Za-z0-9.\-]+\.[A-Za-z]{2,24})")


def format_bytes(size: int) -> str:
    """Mänsklig storlek med svenskt decimalkomma: ``41,3 kB``."""
    try:
        value = float(int(size))
    except (TypeError, ValueError):
        return "0 B"
    if value < 1024:
        return f"{int(value)} B"
    for unit in ("kB", "MB", "GB"):
        value /= 1024.0
        if value < 1024 or unit == "GB":
            text = f"{value:.1f}".replace(".", ",")
            return f"{text} {unit}"
    return f"{int(value)} B"  # pragma: no cover - nås aldrig


def _looks_utf16(head: bytes) -> bool:
    """Loggar från Windows-startkedjan skrivs ibland som UTF-16."""
    if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return True
    if not head:
        return False
    return head.count(b"\x00") > 0 and head.count(b"\x00") >= len(head) // 4


def _decode(data: bytes, *, utf16: bool) -> str:
    if utf16:
        return data.decode("utf-16-le", errors="replace").lstrip("\ufeff")
    return data.decode("utf-8-sig", errors="replace")


def read_tail(path: Path, max_bytes: int = MAX_FILE_BYTES) -> Tuple[str, bool, int]:
    """Läs (högst) de sista ``max_bytes`` av ``path``.

    Returnerar ``(text, trunkerad, filstorlek_i_byte)``. Kastar aldrig för
    läsproblem – då blir texten en tydlig felrad i stället.
    """
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as exc:
        return (f"[Kunde inte läsa filens storlek: {type(exc).__name__}]", False, 0)

    if path.is_dir():
        return ("[Kunde inte läsa filen: det är en mapp, inte en loggfil]", False, 0)
    try:
        with path.open("rb") as stream:
            head = stream.read(400)
    except OSError as exc:
        return (f"[Kunde inte läsa filen: {type(exc).__name__}: {exc}]", False, size)
    utf16 = _looks_utf16(head)

    start = max(0, size - max_bytes) if max_bytes and size > max_bytes else 0
    truncated = start > 0
    if utf16 and start % 2:
        # UTF-16 läses i tvåbytepar – en udda startpunkt ger skräptecken.
        start -= 1
    try:
        with path.open("rb") as stream:
            stream.seek(start, 0)
            data = stream.read()
    except OSError as exc:
        return (f"[Kunde inte läsa filen: {type(exc).__name__}: {exc}]", False, size)
    return (_decode(data, utf16=utf16), truncated, size)


def today_archive_files(base_dir, *, today: Optional[date] = None) -> List[Path]:
    """Rader som roterats **idag** – de är fortfarande dagens loggar."""
    folder = Path(base_dir) / "logs" / "archive" / (today or date.today()).isoformat()
    if not folder.is_dir():
        return []
    candidates = [
        path
        for path in sorted(folder.rglob("*"))
        if path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() in ARCHIVE_SUFFIXES
    ]
    return candidates[:MAX_ARCHIVE_FILES]


def log_files(
    base_dir,
    *,
    include_archive: bool = False,
    today: Optional[date] = None,
    today_archive: bool = True,
) -> List[Path]:
    """Dagens aktiva loggfiler (+ dagens roterade rader, + valfritt äldre arkiv)."""
    folder = Path(base_dir) / "logs"
    files: List[Path] = []
    for name in daily_active_log_names():
        candidate = folder / name
        if candidate.is_file() and not candidate.is_symlink():
            files.append(candidate)
    if today_archive:
        files.extend(today_archive_files(base_dir, today=today))
    if include_archive:
        archive = folder / "archive"
        if archive.is_dir():
            candidates = [
                path
                for path in archive.rglob("*")
                if path.is_file()
                and not path.is_symlink()
                and path.suffix.lower() in ARCHIVE_SUFFIXES
            ]
            candidates.sort(key=lambda p: (p.stat().st_mtime, str(p)), reverse=True)
            files.extend(candidates[:MAX_ARCHIVE_FILES])
    return files


def redact_emails(text: str) -> str:
    """Maskera e-postadresser: ``kund@företag.se`` → ``***@företag.se``.

    Domänen behålls med flit – den är ofta det som behövs för felsökningen,
    medan lokal-delen är kundens identitet. Ingen garanti för mer än så:
    telefonnummer, namn och fritext lämnas orörda.
    """
    if not text:
        return ""
    return _EMAIL_RE.sub(lambda match: "***@" + match.group(2), text)


_ERROR_ENTRY = re.compile(r"^===\s*ID\s", re.MULTILINE)
_ERROR_LAST = re.compile(r"last=(\d{4}-\d{2}-\d{2})")


def filter_today_error_entries(text: str, *, today: Optional[date] = None) -> Tuple[str, int]:
    """Behåll bara felloggens poster som **senast setts idag**.

    ``errors.log`` listar *öppna* fel, inte dagens rader. Ett fel som först
    sågs i förra veckan men fortfarande inträffar idag hör hemma i dagens
    logg – ett fel som inte setts sedan i förrgår gör det inte. Därför
    filtreras hela poster (``=== ID … last=ÅÅÅÅ-MM-DD …``) i stället för
    enskilda rader.
    """
    day = (today or date.today()).isoformat()
    if not text or "=== ID " not in text:
        return text, 0
    header: List[str] = []
    blocks: List[List[str]] = []
    current: Optional[List[str]] = None
    for line in text.splitlines(keepends=True):
        if _ERROR_ENTRY.match(line):
            current = [line]
            blocks.append(current)
        elif current is None:
            header.append(line)
        else:
            current.append(line)
    if not blocks:
        return text, 0
    kept: List[str] = []
    dropped = 0
    for block in blocks:
        match = _ERROR_LAST.search(block[0])
        if match and match.group(1) >= day:
            kept.append("".join(block))
        else:
            dropped += 1
    if not kept:
        return "", dropped
    return "".join(header) + "".join(kept), dropped


@dataclass(frozen=True)
class LogDump:
    """Resultatet av :func:`build_dump` – texten plus vad som ingick."""

    text: str
    files: Tuple[Path, ...] = ()
    truncated: bool = False
    redacted: bool = False
    missing: Tuple[str, ...] = ()
    today_only: bool = False
    day: str = ""
    dropped: int = 0
    open_errors: int = 0
    extras: dict = field(default_factory=dict, compare=False)

    @property
    def chars(self) -> int:
        return len(self.text)

    def status_line(self) -> str:
        """Kort rad till statusfältet – aldrig tom, aldrig en roman."""
        if not self.files:
            return (
                "📋 Loggtexten kopierad – men inga loggfiler fanns ännu "
                "(de skapas vid första loggposten)."
            )
        scope = "Dagens loggtext" if self.today_only else "All loggtext"
        when = f" ({self.day})" if self.today_only and self.day else ""
        parts = [f"📋 {scope}{when} kopierad – {len(self.files)} filer, {self.chars} tecken"]
        if self.open_errors:
            parts.append(f"{self.open_errors} öppna fel med (alla, oavsett datum)")
        if self.dropped:
            parts.append(f"{self.dropped} äldre rader utanför urvalet")
        if self.redacted:
            parts.append("utan e-postadresser")
        if self.truncated:
            parts.append("stora filer avkortade")
        return " · ".join(parts)


def _header(
    files: Sequence[Path],
    base_dir: Path,
    *,
    redacted: bool,
    now: Optional[datetime],
    day: Optional[date] = None,
) -> List[str]:
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H:%M")
    lines = [
        "E-postofferten – loggtext för felsökning",
        (
            f"Urval: dagens loggar ({day.isoformat()}) samt alla kvarvarande, "
            "ej åtgärdade fel"
            if day
            else "Urval: alla loggfiler på disken"
        ),
        f"Kopierat: {stamp} (lokal tid)",
        f"Version: {APP_VERSION} · Bygg: {BUILD_ID}",
        f"Dator: {platform.platform()} · Python {platform.python_version()}",
    ]
    if files:
        try:
            names = [str(path.relative_to(Path(base_dir))) for path in files]
        except ValueError:  # pragma: no cover - fil utanför basmappen

            names = [str(path) for path in files]
        lines.append(f"Filer ({len(files)}): {', '.join(names)}")
    else:
        lines.append("Filer: inga loggfiler hittades i logs/")
    if redacted:
        lines.append("Adresser: e-postadresser maskerade (***@domän). Övrig text är orörd.")
        lines.append("Sekretess: namn, telefonnummer och kundtext kan ändå förekomma – granska före delning.")
    else:
        lines.append("Sekretess: texten kan innehålla e-postadresser och kunduppgifter – granska före delning.")
        lines.append("Tips: knappen \"Dagens utan adresser\" maskerar e-postadresser men inget annat.")
    lines.append("")
    return lines


def _section(
    path: Path,
    base_dir: Path,
    *,
    day: Optional[date] = None,
    all_open_errors: bool = False,
) -> Tuple[List[str], bool, int]:
    """En fil som avsnitt. ``day`` filtrerar bort rader från andra dygn."""
    text, truncated, size = read_tail(path)
    try:
        relative = str(path.relative_to(Path(base_dir)))
    except ValueError:  # pragma: no cover - fil utanför basmappen
        relative = str(path)
    try:
        changed = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        stamp = f" · ändrad {changed}"
    except OSError:  # pragma: no cover - racade filer
        stamp = ""
    dropped = 0
    if all_open_errors and "=== ID " not in text:
        # Tom fellogg är ett bra besked: inget är trasigt just nu.
        text = "[Inga öppna fel – allt som rapporterats är åtgärdat.]\n" + text
    elif all_open_errors and "=== ID " in text:
        # Felloggen innehåller bara *öppna* fel. Här tas alla med – även de som
        # först sågs en tidigare dag – eftersom de fortfarande är åtgärdspunkter.
        resumed = text.count("=== ID ")
        header_lines = [
            f"[Alla {resumed} öppna fel är med, oavsett när de först sågs. "
            "De försvinner automatiskt när felet är åtgärdat.]"
        ]
        text = "\n".join(header_lines) + "\n" + text
    elif day is not None:
        if "=== ID " in text:
            text, dropped = filter_today_error_entries(text, today=day)
        else:
            kept = filter_today_log_text(text, today=day, default_date=day)
            dropped = max(0, len(text.splitlines()) - len(kept.splitlines()))
            text = kept
    lines = [
        _RULE,
        f"FIL: {relative} · {format_bytes(size)}{stamp}",
        _RULE,
    ]
    if truncated:
        lines.append(
            f"[Filen är {format_bytes(size)} – endast de sista {format_bytes(MAX_FILE_BYTES)} togs med.]"
        )
    if dropped:
        lines.append(
            f"[{dropped} post(er) från tidigare dagar är inte med – de finns i logs/archive/.]"
        )
    # Radbrytningarna normaliseras så att texten ser likadan ut i ett mejl,
    # en terminal och ett ärende-system – Windows-loggar har CRLF.
    body = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    if body:
        lines.append(body)
    elif dropped:
        lines.append("[Inga rader från idag i den här filen.]")
    else:
        lines.append("[Filen är tom.]")
    lines.append("")
    return lines, truncated, dropped


def build_dump(
    base_dir,
    *,
    include_archive: bool = False,
    now: Optional[datetime] = None,
    redacted: bool = False,
    files: Optional[Iterable[Path]] = None,
    today_only: bool = True,
    today: Optional[date] = None,
    keep_open_errors: bool = True,
) -> LogDump:
    """Bygg en kopieringsklar text av **dagens** loggar.

    ``today_only`` (standard) filtrerar bort rader från andra dygn och tar med
    dagens roterade rader i ``logs/archive/<dagens datum>/``. Sätt den till
    ``False`` för att få hela filerna – det används bara av test och av den som
    uttryckligen vill ha allt.

    ``files`` finns för test och för att kunna kopiera en exakt lista; annars
    används dagens aktiva loggar (``app.log``, ``startup.log``, ``errors.log``).
    """
    base = Path(base_dir)
    day = today or date.today()
    picked = (
        list(files)
        if files is not None
        else log_files(base, include_archive=include_archive, today=day, today_archive=today_only)
    )
    scope_day = day if today_only else None

    def _is_old_archive(path: Path) -> bool:
        """Filer under en *äldre* arkivdag filtreras inte – de är ett undantag."""
        try:
            relative = path.relative_to(base)
        except ValueError:
            return False
        parts = relative.parts
        if len(parts) < 3 or parts[0] != "logs" or parts[1] != "archive":
            return False
        return parts[2] != day.isoformat()

    lines = _header(picked, base, redacted=redacted, now=now, day=scope_day)
    truncated = False
    dropped = 0
    open_errors = 0
    for path in picked:
        candidate = Path(path)
        is_error_log = (
            candidate.name in RESERVED_ERROR_NAMES
            or candidate.name.startswith("errors.log")
        )
        keep_all_errors = bool(keep_open_errors and is_error_log and today_only)
        if keep_all_errors:
            # Öppna fel är åtgärdspunkter oavsett när de först sågs.
            file_day = None
        else:
            file_day = None if _is_old_archive(candidate) else scope_day
        section, cut, skipped = _section(
            candidate, base, day=file_day, all_open_errors=keep_all_errors
        )
        if is_error_log:
            open_errors += "".join(section).count("=== ID ")
        lines.extend(section)
        truncated = truncated or cut
        dropped += skipped

    missing: List[str] = []
    if files is None:
        present = {path.name for path in picked}
        missing = [name for name in daily_active_log_names() if name not in present]

    if today_only:
        summary = [
            _RULE,
            "SAMMANFATTNING",
            _RULE,
            f"Dagens loggfiler: {len(picked)} (app.log, startup.log, errors.log + dagens rotation)",
            f"Öppna, ej åtgärdade fel: {open_errors}"
            + (" (alla är med ovan, oavsett datum)" if open_errors else ""),
            "Åtgärdade fel rensas automatiskt ur errors.log – de finns kvar i logs/archive/.",
            "",
        ]
        lines.extend(summary)

    text = "\n".join(lines).rstrip("\n") + "\n"
    if redacted:
        text = redact_emails(text)
    return LogDump(
        text=text,
        files=tuple(Path(path) for path in picked),
        truncated=truncated,
        redacted=redacted,
        missing=tuple(missing),
        today_only=today_only,
        day=day.isoformat() if today_only else "",
        dropped=dropped if today_only else 0,
        open_errors=open_errors if today_only else 0,
        extras={"include_archive": include_archive, "keep_open_errors": keep_open_errors},
    )


__all__ = [
    "ARCHIVE_SUFFIXES",
    "MAX_ARCHIVE_FILES",
    "MAX_FILE_BYTES",
    "LogDump",
    "build_dump",
    "filter_today_error_entries",
    "format_bytes",
    "log_files",
    "read_tail",
    "redact_emails",
    "today_archive_files",
]
