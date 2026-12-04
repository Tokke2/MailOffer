#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Administratörens PIN-kod som skyddar adressboken (förslag #F42).

Kontakter är känsliga: en felaktig borttagning eller en påhittad adress kan
kosta ett offertutskick. Därför kan en administratör sätta en PIN-kod som
krävs för att **lägga till eller ta bort adresser**. Att bara titta, filtrera,
exportera eller använda adresserna som mottagare påverkas aldrig.

Designval (avsiktligt):

* PIN-koden sparas **aldrig i klartext**. Filen innehåller salt + PBKDF2-
  hash (SHA-256, 200 000 iterationer) och jämförs i konstant tid.
* Koden är **lokal** och gäller per installation – ingen server, inget konto.
* Glömd kod: återställning kräver filen ``.data/addressbook_pin.json``
  (dokumenterat i README). Borttagen fil = inget PIN-skydd.
* För många felaktiga försök ger en växande väntetid (5 fel → 30 s), så en
  PIN-kod inte kan gissas fram vid tangentbordet.

FIL: core/addressbook_pin.py
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from typing import Optional, Tuple

PIN_FILE_NAME = "addressbook_pin.json"
PIN_VERSION = 1
PIN_MIN_LENGTH = 4
PIN_MAX_LENGTH = 12
PBKDF2_ITERATIONS = 200_000
LOCKOUT_AFTER = 5
LOCKOUT_SECONDS = 30
MAX_TRACKED_FAILURES = 20


def _config_dirs(base_dir: Path) -> list:
    """Var PIN-filen kan ligga (appen kan spara inställningar på flera ställen)."""
    base = Path(base_dir)
    dirs = [base / ".data"]
    try:
        appdata = os.getenv("APPDATA")
    except Exception:
        appdata = ""
    if appdata:
        dirs.append(Path(appdata) / "E-postofferten")
    try:
        home = Path.home()
        dirs.append(home / "Library" / "Application Support" / "E-postofferten")
        dirs.append(home / ".config" / "E-postofferten")
    except Exception:
        pass
    return dirs


def pin_path(base_dir: Path) -> Path:
    """Filen PIN-koden sparas i (förstagångsskapande i ``.data/``)."""
    for folder in _config_dirs(base_dir):
        candidate = Path(folder) / PIN_FILE_NAME
        if candidate.is_file():
            return candidate
    return Path(base_dir) / ".data" / PIN_FILE_NAME


def is_valid_pin_format(pin: object) -> bool:
    """Bara ASCII-siffror, 4–12 tecken (lätt att knappa på verkstadsgolvet)."""
    text = str(pin or "").strip()
    # ``str.isdigit`` godtar även ① och arabiska siffror – PIN-koden ska
    # bara kunna bestå av 0–9 så att den går att knappa på vilket tangentbord
    # som helst.
    return bool(text) and all("0" <= char <= "9" for char in text) and (
        PIN_MIN_LENGTH <= len(text) <= PIN_MAX_LENGTH
    )


def hash_pin(pin: str, salt: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """PBKDF2-HMAC-SHA256 i hex – aldrig reversibelt."""
    digest = hashlib.pbkdf2_hmac(
        "sha256", str(pin).encode("utf-8"), bytes.fromhex(salt), int(iterations)
    )
    return digest.hex()


class PinStore:
    """Läser, sätter, verifierar och tar bort PIN-skyddet. Kastar aldrig."""

    def __init__(self, base_dir: Path, *, path: Optional[Path] = None) -> None:
        self.base_dir = Path(base_dir)
        self.path = Path(path) if path else pin_path(self.base_dir)
        self._failures = 0
        self._lock_until = 0.0

    # ── Läge ───────────────────────────────────────────────────────────
    def _read(self) -> Optional[dict]:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError:
            return None
        try:
            data = json.loads(raw)
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        if not data.get("hash") or not data.get("salt"):
            return None
        return data

    @property
    def enabled(self) -> bool:
        """True när en PIN-kod är satt."""
        return self._read() is not None

    def is_locked(self) -> Tuple[bool, int]:
        """True + återstående sekunder när för många felaktiga försök gjorts."""
        remaining = int(round(self._lock_until - time.monotonic()))
        if remaining > 0:
            return True, remaining
        return False, 0

    # ── Ändring ────────────────────────────────────────────────────────
    def set_pin(self, pin: str, *, current_pin: str = "") -> Tuple[bool, str]:
        """Sätt eller byt PIN-kod. Kräver nuvarande kod om en redan finns."""
        if not is_valid_pin_format(pin):
            return False, f"PIN-koden måste vara {PIN_MIN_LENGTH}–{PIN_MAX_LENGTH} siffror."
        if self.enabled and not self.verify(current_pin):
            return False, "Nuvarande PIN-kod är fel."
        salt = secrets.token_hex(16)
        data = {
            "version": PIN_VERSION,
            "salt": salt,
            "iterations": PBKDF2_ITERATIONS,
            "hash": hash_pin(pin, salt),
            "set_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError as exc:
            return False, f"Kunde inte spara PIN-koden: {exc}"
        self._failures = 0
        self._lock_until = 0.0
        return True, "PIN-koden är sparad."

    def verify(self, pin: object) -> bool:
        """True om koden stämmer. Konstant-tidsjämförelse, växande väntetid."""
        locked, _remaining = self.is_locked()
        if locked:
            return False
        data = self._read()
        if data is None:
            return True  # inget PIN-skydd satt
        try:
            iterations = int(data.get("iterations") or PBKDF2_ITERATIONS)
            expected = str(data.get("hash"))
            actual = hash_pin(str(pin or ""), str(data.get("salt")), iterations)
        except Exception:
            return False
        if hmac.compare_digest(expected, actual):
            self._failures = 0
            self._lock_until = 0.0
            return True
        self._failures += 1
        if self._failures >= LOCKOUT_AFTER:
            self._lock_until = time.monotonic() + LOCKOUT_SECONDS
            self._failures = 0
        return False

    def clear(self, *, current_pin: str = "") -> Tuple[bool, str]:
        """Ta bort PIN-skyddet (kräver nuvarande kod om ett är satt)."""
        if self.enabled and not self.verify(current_pin):
            return False, "Nuvarande PIN-kod är fel."
        try:
            self.path.unlink(missing_ok=True)
        except OSError as exc:
            return False, f"Kunde inte ta bort PIN-koden: {exc}"
        return True, "PIN-skyddet är borttaget."

    # ── Grind ──────────────────────────────────────────────────────────
    def require(self, action: str, pin: object = "") -> Tuple[bool, str]:
        """Får ``action`` (t.ex. "add"/"delete") utföras med angiven kod?"""
        if not self.enabled:
            return True, ""
        locked, remaining = self.is_locked()
        if locked:
            return False, f"För många felaktiga försök – vänta {remaining} sekunder."
        if self.verify(pin):
            return True, ""
        return False, "Fel PIN-kod – adressboken är låst."

    def describe(self) -> str:
        """Kort statusrad till gränssnittet."""
        if not self.enabled:
            return "Inget PIN-skydd – vem som helst kan lägga till eller ta bort adresser."
        try:
            stamp = json.loads(self.path.read_text(encoding="utf-8")).get("set_at", "")
        except Exception:
            stamp = ""
        return (
            f"PIN-skydd aktivt sedan {stamp}." if stamp else "PIN-skydd aktivt."
        )


__all__ = [
    "LOCKOUT_AFTER",
    "LOCKOUT_SECONDS",
    "PIN_FILE_NAME",
    "PIN_MAX_LENGTH",
    "PIN_MIN_LENGTH",
    "PinStore",
    "hash_pin",
    "is_valid_pin_format",
    "pin_path",
]
