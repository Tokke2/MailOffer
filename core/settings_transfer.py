#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export och import av enbart inställningar (#F38).

Flyttar upplägget (profil, mallar, utskicksinställningar) till en annan
dator **utan** att röra adressboken. Paketet är ett litet JSON-dokument.

Tre saker är viktigare än funktionerna i sig:

* **Lösenord följer aldrig med** – varken SMTP-lösenordet eller
  profilernas. De måste anges på den nya datorn.
* **Adressboken rörs aldrig** – filen innehåller bara inställningsnycklar.
* **Importen är additiv och säkerhetskopierar först** – ett fel mitt i
  skrivningen får inte lämna en halv konfiguration.
"""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

log = logging.getLogger(__name__)

# Format-version så att en framtida ändring kan tolkas rätt.
FORMAT_VERSION = 1
MAGIC = "mailoffer-settings"

# Nycklar som aldrig får exporteras: hemligheter och kontaktdata.
_SECRET_KEYS = frozenset({
    "password",
    "smtp_password",
    "pin",
    "pin_hash",
    "addressbook_pin",
    "addressbook_pin_hash",
})

# Nycklar som hör till adressboken/sändhistoriken och därför inte är
# "inställningar" i den här meningen.
_CONTACT_KEYS = frozenset({
    "contacts",
    "contact_list",
    "sent_history",
    "history",
})


def _strip_secrets(value: Any) -> Any:
    """Ta bort hemligheter ur en godtyckligt nästlad struktur."""
    if isinstance(value, dict):
        return {
            key: _strip_secrets(item)
            for key, item in value.items()
            if str(key).lower() not in _SECRET_KEYS
        }
    if isinstance(value, list):
        return [_strip_secrets(item) for item in value]
    return value


def select_settings(data: Dict[str, Any]) -> Dict[str, Any]:
    """Plocka ut de nycklar som får flyttas till en annan dator."""
    if not isinstance(data, dict):
        return {}
    picked: Dict[str, Any] = {}
    for key, value in data.items():
        lowered = str(key).lower()
        if lowered in _SECRET_KEYS or lowered in _CONTACT_KEYS:
            continue
        picked[key] = _strip_secrets(value)
    return picked


def build_package(
    data: Dict[str, Any],
    *,
    app_version: str = "",
    build_id: str = "",
    now: Optional[_dt.datetime] = None,
) -> Dict[str, Any]:
    """Bygg exportpaketet som en dict (redo att skrivas som JSON)."""
    stamp = (now or _dt.datetime.now()).isoformat(timespec="seconds")
    return {
        "format": MAGIC,
        "format_version": FORMAT_VERSION,
        "exported_at": stamp,
        "app_version": str(app_version or ""),
        "build_id": str(build_id or ""),
        # Tydligt i filen att hemligheter medvetet saknas.
        "contains_secrets": False,
        "settings": select_settings(data),
    }


def write_package(package: Dict[str, Any], path: str | Path) -> Path:
    """Skriv paketet till disk och returnera sökvägen."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(package, ensure_ascii=False, indent=2, sort_keys=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.replace(tmp, target)
    except OSError:
        log.debug("Kunde inte byta namn på tillfällig fil", exc_info=True)
        tmp.unlink(missing_ok=True)
        target.write_text(text, encoding="utf-8")
    log.info("Inställningarna exporterades till %s", target)
    return target


def read_package(path: str | Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Läs och kontrollera ett exportpaket.

    Returnerar ``(metadata, settings)``. Kastar ``ValueError`` med ett
    begripligt svenskt meddelande om filen inte är ett giltigt paket.
    """
    source = Path(path)
    try:
        raw = source.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError(f"Kunde inte läsa filen: {exc}") from exc
    try:
        package = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("Filen är inte giltig JSON.") from exc
    if not isinstance(package, dict):
        raise ValueError("Filen innehåller inte ett inställningspaket.")
    if package.get("format") != MAGIC:
        raise ValueError(
            "Filen är inte ett MailOffer-inställningspaket."
        )
    settings = package.get("settings")
    if not isinstance(settings, dict):
        raise ValueError("Paketet saknar inställningar.")
    # Ett paket som ändå innehåller hemligheter ska inte kunna smyga in dem.
    settings = select_settings(settings)
    meta = {
        "exported_at": str(package.get("exported_at", "")),
        "app_version": str(package.get("app_version", "")),
        "build_id": str(package.get("build_id", "")),
        "format_version": int(package.get("format_version", 0) or 0),
    }
    return meta, settings


def diff_keys(
    current: Dict[str, Any], incoming: Dict[str, Any]
) -> Tuple[list[str], list[str], list[str]]:
    """Jämför nuvarande och inkommande inställningar.

    Returnerar ``(nya, ändrade, oförändrade)`` som sorterade nyckellistor –
    så att användaren får veta vad importen faktiskt gör.
    """
    current = current if isinstance(current, dict) else {}
    incoming = incoming if isinstance(incoming, dict) else {}
    new: list[str] = []
    changed: list[str] = []
    same: list[str] = []
    for key in sorted(incoming):
        if key not in current:
            new.append(key)
        elif current[key] != incoming[key]:
            changed.append(key)
        else:
            same.append(key)
    return new, changed, same


def summarise(meta: Dict[str, Any], new: Iterable[str], changed: Iterable[str]) -> str:
    """Kort svensk sammanfattning att visa i dialogen."""
    new = list(new)
    changed = list(changed)
    parts = []
    if new:
        parts.append(f"{len(new)} nya")
    if changed:
        parts.append(f"{len(changed)} ändrade")
    if not parts:
        parts.append("inga ändringar")
    when = meta.get("exported_at") or "okänt datum"
    build = meta.get("build_id") or meta.get("app_version") or ""
    origin = f" från {when}" + (f" (build {build})" if build else "")
    return f"Paketet{origin} innehåller {', '.join(parts)} inställningar."


__all__ = [
    "FORMAT_VERSION",
    "MAGIC",
    "build_package",
    "diff_keys",
    "read_package",
    "select_settings",
    "summarise",
    "write_package",
]
