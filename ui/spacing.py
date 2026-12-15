#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Luften i gränssnittet – en avståndsskala i stället för lösa siffror (#F63).

Varför modulen finns
--------------------
Marginaler och radavstånd var tidigare utspridda som magiska tal i
``ui/main_window.py`` och ``ui/styles.py`` (6, 7, 8, 10, 12, 14 …). Det gav
ett gränssnitt som såg olika tätt ut på olika ställen, och ingen kunde svara
på frågan "hur mycket luft ska det vara?".

Här finns **en** skala i tre nivåer:

* ``compact`` – små skärmar, stor textskala eller när användaren stängt av
  luftig layout. Skickaflödet använder den här nivån med flit: det ska aldrig
  tvinga fram scroll.
* ``normal`` – standard på en vanlig laptop.
* ``airy`` – stor skärm och normal textskala.

Nivån väljs **automatiskt** av :func:`air_level` utifrån fönsterstorlek och
textskala (85–150 %), så att luften aldrig tränger ut innehåll. Användaren kan
stänga av den helt med inställningen ``airy_layout``.

Modulen är Qt-fri (bara stdlib) så att skalan kan testas utan PyQt6.

FIL: ui/spacing.py
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

#: Nivåerna i stigande luftighet.
LEVELS: Tuple[str, ...] = ("compact", "normal", "airy")

#: Nivån som används när inget annat går att avgöra.
DEFAULT_LEVEL = "normal"

#: Svenska etiketter för statusrad och logg.
LEVEL_LABELS: Dict[str, str] = {
    "compact": "kompakt",
    "normal": "normal",
    "airy": "luftig",
}

#: px-värden per nivå. ``page`` = ytterkant, ``section`` = mellan block,
#: ``row`` = mellan rader i ett formulär, ``control`` = mellan närliggande
#: kontroller, ``label_gap`` = mellan etikett och fält.
_SCALES: Dict[str, Dict[str, int]] = {
    "compact": {
        "page": 10,
        "section": 10,
        "row": 7,
        "control": 6,
        "label_gap": 12,
        "group_side": 12,
        "group_top": 10,
        "group_bottom": 12,
    },
    "normal": {
        "page": 16,
        "section": 14,
        "row": 10,
        "control": 8,
        "label_gap": 16,
        "group_side": 18,
        "group_top": 16,
        "group_bottom": 16,
    },
    "airy": {
        "page": 22,
        "section": 18,
        "row": 13,
        "control": 10,
        "label_gap": 22,
        "group_side": 22,
        "group_top": 18,
        "group_bottom": 20,
    },
}

#: Inre luft i kontroller (QSS-värden). Samma för båda teman – färgerna byts,
#: måtten ska vara förutsägbara.
CONTROL_PADDINGS: Dict[str, str] = {
    "tab": "11px 22px",
    "tab_margin": "6px",
    "button": "9px 18px",
    "button_height": "26px",
    "accent_button": "11px 26px",
    "input": "8px 12px",
    "input_height": "26px",
    "list_item": "7px 12px",
    "tree_item": "6px 12px",
    "header": "9px 24px 9px 12px",
    "group_margin_top": "20px",
    "group_padding_top": "20px",
    "group_title": "4px 12px",
    "checkbox": "10px",
    "tooltip": "8px 12px",
}


def air_level(
    width: int = 0,
    height: int = 0,
    text_scale: Any = 100,
    *,
    enabled: bool = True,
) -> str:
    """Välj nivå utifrån fönsterstorlek och textskala.

    Reglerna är medvetet enkla och förutsägbara:

    * Avstängd luftig layout → ``compact``.
    * Textskala 125 % eller mer → ``compact`` (stor text behöver inte mer luft).
    * Litet fönster (under 960×640) → ``compact``.
    * Stor skärm (minst 1280×820) och textskala ≤ 105 % → ``airy``.
    * Annars ``normal``.
    """
    if not enabled:
        return "compact"
    try:
        scale = int(text_scale) if text_scale not in (None, "") else 100
    except (TypeError, ValueError):
        scale = 100
    try:
        w = int(width or 0)
        h = int(height or 0)
    except (TypeError, ValueError):
        w = h = 0
    if scale >= 125 or (h and h < 640) or (w and w < 960):
        return "compact"
    if scale <= 105 and (not w or w >= 1280) and (not h or h >= 820):
        return "airy"
    return "normal"


def metrics(level: Optional[str] = None) -> Dict[str, Any]:
    """Avstånden för en nivå (alltid en kopia – ingen kan smutsa ned skalan)."""
    key = level if level in LEVELS else DEFAULT_LEVEL
    scale = dict(_SCALES[key])
    scale["level"] = key
    scale["label"] = LEVEL_LABELS.get(key, key)
    return scale


def page_margins(value: Any = None) -> Tuple[int, int, int, int]:
    """Yttermarginaler (vänster, över, höger, under) för en nivå eller metrics."""
    scale = _as_metrics(value)
    pad = int(scale["page"])
    return (pad, pad, pad, pad)


def group_margins(value: Any = None) -> Tuple[int, int, int, int]:
    """Inre marginaler i ett kort/en gruppruta."""
    scale = _as_metrics(value)
    side = int(scale["group_side"])
    return (side, int(scale["group_top"]), side, int(scale["group_bottom"]))


def control_paddings() -> Dict[str, str]:
    """QSS-måtten för kontroller (kopia)."""
    return dict(CONTROL_PADDINGS)


def describe(level: Optional[str] = None) -> str:
    """Kort svensk beskrivning, t.ex. till statusfältet."""
    key = level if level in LEVELS else DEFAULT_LEVEL
    return f"{LEVEL_LABELS.get(key, key)} layout ({_SCALES[key]['page']} px marginal)"


def _as_metrics(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        merged = metrics(str(value.get("level") or DEFAULT_LEVEL))
        merged.update({k: v for k, v in value.items() if k in _SCALES[DEFAULT_LEVEL]})
        return merged
    return metrics(value if isinstance(value, str) else None)


__all__ = [
    "CONTROL_PADDINGS",
    "DEFAULT_LEVEL",
    "LEVELS",
    "LEVEL_LABELS",
    "air_level",
    "control_paddings",
    "describe",
    "group_margins",
    "metrics",
    "page_margins",
]
