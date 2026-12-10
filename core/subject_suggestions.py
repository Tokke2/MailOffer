#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ämnesförslag från tidigare utskick (#F60).

När ämnesfältet fokuseras ska de senast använda ämnesraderna finnas ett
klick bort, så att en återkommande förfrågan får samma formulering som
förra gången. Ren logik utan Qt – testbar överallt.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List

log = logging.getLogger(__name__)

# Hur många förslag som högst visas.
MAX_SUGGESTIONS = 10
# Ämnen kortare än så här är oftast platshållare eller skräp.
MIN_LENGTH = 3


def suggestions_from_history(
    rows: Iterable[Dict[str, Any]],
    *,
    limit: int = MAX_SUGGESTIONS,
    prefix: str = "",
) -> List[str]:
    """Returnera de senaste unika ämnena, nyast först.

    ``rows`` är sändhistoriken (äldst först). ``prefix`` filtrerar på det
    användaren redan skrivit, utan hänsyn till versaler.
    """
    seen: set[str] = set()
    out: List[str] = []
    needle = (prefix or "").strip().lower()
    try:
        limit = max(1, int(limit))
    except (TypeError, ValueError):
        limit = MAX_SUGGESTIONS

    for row in reversed(list(rows or [])):
        if not isinstance(row, dict):
            continue
        subject = str(row.get("subject") or "").strip()
        # Radbrytningar gör förslaget oanvändbart i en lista.
        subject = " ".join(subject.split())
        if len(subject) < MIN_LENGTH:
            continue
        key = subject.lower()
        if key in seen:
            continue
        if needle and needle not in key:
            continue
        seen.add(key)
        out.append(subject)
        if len(out) >= limit:
            break
    return out


def apply_suggestion(current: str, suggestion: str) -> str:
    """Slå ihop ett valt förslag med det användaren redan skrivit.

    Är det befintliga värdet en början på förslaget ersätts det helt,
    annars behålls användarens text och förslaget läggs till efter.
    """
    current = str(current or "")
    suggestion = str(suggestion or "").strip()
    if not suggestion:
        return current
    if not current.strip():
        return suggestion
    if suggestion.lower().startswith(current.strip().lower()):
        return suggestion
    return f"{current} {suggestion}".strip()


__all__ = ["MAX_SUGGESTIONS", "apply_suggestion", "suggestions_from_history"]
