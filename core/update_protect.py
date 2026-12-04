#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skyddade sökvägar vid uppdatering.

Inställningar, kontakter, mallar, historik och loggar är **användarens**
data. En uppdatering får aldrig skriva över, radera eller flytta dem.

Den faktiska bedömningen bor i :mod:`core.user_data_guard` (en enda
sanning för uppdateraren, gränssnittet och testerna). Modulen här finns
kvar som tunt gränssnitt eftersom resten av appen redan importerar den.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from core.user_data_guard import (
    USER_DIRS as PROTECTED_DIRS,
    USER_FILE_NAMES as PROTECTED_NAMES,
    USER_SUFFIXES as PROTECTED_SUFFIXES,
    is_user_data,
)

# Bakåtkompatibelt namn.
CODE_JSON_OK = {"thunderbird/manifest.json", "thunderbird/protocol.json"}


def is_protected(path: Path, base_dir: Path) -> bool:
    """True om sökvägen är användardata och inte får röras vid uppdatering."""
    return is_user_data(path, base_dir)


def protected_roots(base_dir: Path) -> Iterable[Path]:
    root = Path(base_dir)
    for name in PROTECTED_DIRS:
        yield root / name


__all__ = [
    "PROTECTED_DIRS",
    "PROTECTED_NAMES",
    "PROTECTED_SUFFIXES",
    "is_protected",
    "protected_roots",
]
