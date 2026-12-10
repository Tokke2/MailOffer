#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kontaktens historik i kontaktkortet (#F58).

Visar de senaste utskicken till en viss adress, så att man ser om
leverantören brukar svara innan man skickar en påminnelse. Läser samma
``.data/sent_history.json`` som Historik-fliken och är Qt-fri.
"""
from __future__ import annotations

import datetime as _dt
import logging
from typing import Any, Dict, Iterable, List, Optional

log = logging.getLogger(__name__)

MAX_ROWS = 5


def _addresses_of(row: Dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for key in ("to", "bcc", "delivered_recipients"):
        value = row.get(key)
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple)):
            continue
        for item in value:
            text = str(item or "").strip().lower()
            if not text:
                continue
            # "Namn <adress>" → adress
            if "<" in text and ">" in text:
                text = text[text.rfind("<") + 1: text.rfind(">")].strip()
            out.add(text)
    return out


def _parse_stamp(value: Any) -> Optional[_dt.datetime]:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return _dt.datetime.fromisoformat(text)
    except ValueError:
        return None


def rows_for(
    email: str, rows: Iterable[Dict[str, Any]], *, limit: int = MAX_ROWS
) -> List[Dict[str, Any]]:
    """De senaste utskicken till ``email``, nyast först.

    Varje rad är ``{datum, amne, skickat, sekunder}`` – kort och färdig
    att visa i en etikett.
    """
    target = str(email or "").strip().lower()
    if not target:
        return []
    try:
        limit = max(1, int(limit))
    except (TypeError, ValueError):
        limit = MAX_ROWS

    hits: List[Dict[str, Any]] = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if target not in _addresses_of(row):
            continue
        stamp = _parse_stamp(row.get("timestamp"))
        hits.append({
            "raw_time": stamp,
            "datum": stamp.strftime("%Y-%m-%d %H:%M") if stamp else "",
            "amne": str(row.get("subject") or "").strip() or "(inget ämne)",
            "skickat": bool(row.get("success", False)),
            "sekunder": float(row.get("elapsed_seconds", 0) or 0),
        })

    hits.sort(key=lambda item: item["raw_time"] or _dt.datetime.min, reverse=True)
    for item in hits:
        item.pop("raw_time", None)
    return hits[:limit]


def summary(rows: List[Dict[str, Any]]) -> str:
    """En rad text som sammanfattar historiken."""
    if not rows:
        return "Inga tidigare utskick till den här adressen."
    ok = sum(1 for row in rows if row.get("skickat"))
    newest = rows[0].get("datum") or "okänt datum"
    return (
        f"{len(rows)} senaste utskick · {ok} lyckade · "
        f"senast {newest}"
    )


__all__ = ["MAX_ROWS", "rows_for", "summary"]
