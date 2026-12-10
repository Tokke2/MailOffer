#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ett tidsbegränsat undantag för den senaste borttagningen (#F24).

Ren logik utan Qt, så att den kan testas i alla miljöer – även i en
headless-CI utan grafiska bibliotek. ``ContactStore`` använder den för
"Ångra borttagning" i adressboken, men modulen vet inget om kontakter.
"""
from __future__ import annotations

import datetime as _dt
import logging
from typing import Any, Callable, Optional

log = logging.getLogger(__name__)

# Standardfönster: en felklickning ska gå att ångra, men borttagningen ska
# inte ligga kvar som ett osynligt "spöke" hela dagen.
DEFAULT_WINDOW_SECONDS = 30


class UndoSlot:
    """Håller det senaste borttagna objektet en kort stund.

    Användning::

        slot = UndoSlot()
        slot.remember(contact)          # efter lyckad borttagning
        slot.armed                      # True
        slot.take()                     # tar tillbaka objektet eller None
    """

    def __init__(
        self,
        window_seconds: int = DEFAULT_WINDOW_SECONDS,
        *,
        clock: Optional[Callable[[], _dt.datetime]] = None,
    ) -> None:
        try:
            window = int(window_seconds)
        except (TypeError, ValueError):
            window = DEFAULT_WINDOW_SECONDS
        self.window_seconds = max(1, window)
        self._clock = clock or _dt.datetime.now
        self._item: Any = None
        self._when: Optional[_dt.datetime] = None

    # ── tillstånd ───────────────────────────────────────────────────────
    @property
    def armed(self) -> bool:
        """Sant om något kan ångras just nu."""
        return self.peek() is not None

    def peek(self) -> Any:
        """Väntande objekt utan att ta det – None om fönstret gått ut."""
        if self._item is None:
            return None
        if self._when is None:
            self.clear()
            return None
        try:
            age = (self._clock() - self._when).total_seconds()
        except (TypeError, ValueError, AttributeError):
            self.clear()
            return None
        if age > self.window_seconds:
            log.debug("UndoSlot: tidsfönstret gick ut efter %.1f s", age)
            self.clear()
            return None
        return self._item

    def seconds_left(self) -> int:
        """Återstående sekunder, 0 om inget väntar."""
        if self._item is None or self._when is None:
            return 0
        try:
            age = (self._clock() - self._when).total_seconds()
        except (TypeError, ValueError, AttributeError):
            return 0
        return max(0, int(self.window_seconds - age))

    # ── åtgärder ────────────────────────────────────────────────────────
    def remember(self, item: Any) -> None:
        """Kom ihåg ett objekt som just tagits bort."""
        self._item = item
        self._when = self._clock()
        log.debug(
            "UndoSlot: kan ångras i %s s", self.window_seconds
        )

    def take(self) -> Any:
        """Ta tillbaka objektet (och töm platsen). None om inget väntar."""
        item = self.peek()
        self.clear()
        return item

    def clear(self) -> None:
        self._item = None
        self._when = None


__all__ = ["UndoSlot", "DEFAULT_WINDOW_SECONDS"]
