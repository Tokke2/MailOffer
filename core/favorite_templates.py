#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Favoritmallar (★) per avsändarprofil (#F54).

Verkstaden använder oftast samma 3–5 mallar. De ska ligga överst i
mallväljaren i stället för att man skrollar i en alfabetisk lista.

Lagringen sker i inställningarna under ``favorite_templates`` som en dict
``{profil_id: [malnamn, ...]}``. Modulen är Qt-fri och muterar aldrig
indata.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, Iterable, List, Sequence, Tuple

log = logging.getLogger(__name__)

SETTINGS_KEY = "favorite_templates"
# Fler än så här blir ingen genväg längre.
MAX_FAVORITES = 8
_STAR = "★"


def _clean(name: Any) -> str:
    return " ".join(str(name or "").split())


def normalise(raw: Any) -> Dict[str, List[str]]:
    """Gör om det lagrade värdet till ``{profil: [namn]}``.

    Trasig data ska aldrig krascha mallväljaren – hellre tom lista.
    """
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, List[str]] = {}
    for profile, names in raw.items():
        profile = str(profile or "").strip()
        if not profile:
            continue
        if isinstance(names, str):
            names = [names]
        if not isinstance(names, (list, tuple)):
            continue
        cleaned: List[str] = []
        for name in names:
            name = _clean(name)
            if name and name not in cleaned:
                cleaned.append(name)
        if cleaned:
            out[profile] = cleaned[:MAX_FAVORITES]
    return out


def favorites_for(raw: Any, profile: str) -> List[str]:
    """Favoriterna för en viss profil (tom lista om inga)."""
    return list(normalise(raw).get(str(profile or "").strip(), []))


def is_favorite(raw: Any, profile: str, template: str) -> bool:
    return _clean(template) in favorites_for(raw, profile)


def toggle(
    raw: Any, profile: str, template: str
) -> Tuple[Dict[str, List[str]], bool]:
    """Lägg till eller ta bort en favorit.

    Returnerar ``(ny_dict, ar_favorit_nu)``. Kastar ``ValueError`` om
    listan redan är full, så att UI:t kan förklara varför.
    """
    profile = str(profile or "").strip()
    template = _clean(template)
    if not profile or not template:
        raise ValueError("Mall och profil måste vara valda.")
    data = normalise(raw)
    current = data.get(profile, [])
    if template in current:
        current = [name for name in current if name != template]
        if current:
            data[profile] = current
        else:
            data.pop(profile, None)
        return data, False
    if len(current) >= MAX_FAVORITES:
        raise ValueError(
            f"Högst {MAX_FAVORITES} favoriter per profil. "
            "Ta bort en stjärna först."
        )
    data[profile] = current + [template]
    return data, True


def order(
    templates: Sequence[str], favorites: Iterable[str]
) -> List[str]:
    """Sortera mallarna med favoriterna först (★), resten alfabetiskt."""
    favourites = [name for name in favorites if name in templates]
    rest = sorted(
        (name for name in templates if name not in favourites),
        key=lambda value: value.lower(),
    )
    return [f"{_STAR} {name}" for name in favourites] + rest


def strip_star(label: str) -> str:
    """Ta bort stjärnan från en visad etikett."""
    return re.sub(r"^\s*" + re.escape(_STAR) + r"\s*", "", str(label or ""))


__all__ = [
    "MAX_FAVORITES",
    "SETTINGS_KEY",
    "favorites_for",
    "is_favorite",
    "normalise",
    "order",
    "strip_star",
    "toggle",
]
