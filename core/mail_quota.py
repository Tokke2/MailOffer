#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kvot och etapplanering för massutskick – ren logik utan Qt.

Ett webhotell (t.ex. Websupport) tar emot ett begränsat antal mejl per
timme och per dygn. Med 420 mottagare och en gräns på 300/timme måste
appen skicka 300 först och resten när kvoten fyllts på igen – utan att
användaren behöver räkna själv.

Modulen svarar på tre frågor:

* Hur många får skickas just nu? (`remaining_quota`)
* När öppnar nästa lucka? (`next_allowed_time`)
* Hur ser hela utskicket ut i etapper? (`plan_batches`)

Fönstren är glidande: en sändning räknas i en timme/det dygn som följer
på sändningstillfället. Det är den tolkning som ligger närmast hur
webhotellen mäter, och den kan aldrig överskrida gränsen.

FIL: core/mail_quota.py
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Iterable, List, Mapping, Optional, Sequence

HOUR_SECONDS = 3600
DAY_SECONDS = 86400

MAX_LIMIT = 100000
DEFAULT_DELAY_MINUTES = 60
MAX_DELAY_MINUTES = 1440

# Nycklar i avsändarprofilen (samma namn som i inställningsfilen).
PROFILE_HOURLY_KEY = "hourly_limit"
PROFILE_DAILY_KEY = "daily_limit"
PROFILE_DELAY_KEY = "batch_delay_minutes"


def _as_int(value: Any, default: int = 0) -> int:
    """Tål trasig text utan att kasta – t.ex. "" eller "abc"."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return default
        return int(value)
    text = str(value or "").strip().replace(" ", "").replace("\u00a0", "")
    if not text:
        return default
    try:
        return int(float(text.replace(",", ".")))
    except (TypeError, ValueError):
        return default


def _clamp(value: Any, low: int, high: int, default: int) -> int:
    return max(low, min(high, _as_int(value, default)))


@dataclass(frozen=True)
class QuotaLimits:
    """Gränsen för ett konto: per timme, per dygn och väntetid mellan etapper."""

    hourly: int = 0
    daily: int = 0
    delay_minutes: int = DEFAULT_DELAY_MINUTES

    def active(self) -> bool:
        return self.hourly > 0 or self.daily > 0

    def delay_seconds(self) -> int:
        return max(0, int(self.delay_minutes)) * 60

    def to_dict(self) -> dict:
        return {
            PROFILE_HOURLY_KEY: self.hourly,
            PROFILE_DAILY_KEY: self.daily,
            PROFILE_DELAY_KEY: self.delay_minutes,
        }

    def describe(self) -> str:
        """Kort text om gränsen, för statusraden ("300/timme · 2000/dygn")."""
        parts: List[str] = []
        if self.hourly > 0:
            parts.append(f"{self.hourly}/timme")
        if self.daily > 0:
            parts.append(f"{self.daily}/dygn")
        return " · ".join(parts) if parts else "ingen gräns"


@dataclass(frozen=True)
class BatchPlan:
    """En etapp: när den startar och hur många mejl den rymmer."""

    start_at: float
    count: int

    def minutes_from(self, now: float) -> int:
        return max(0, int(round((self.start_at - now) / 60.0)))


# Oförändrade standardvärden så att en profil utan gräns beter sig som förut.
NO_LIMITS = QuotaLimits(hourly=0, daily=0, delay_minutes=DEFAULT_DELAY_MINUTES)


def normalize_limits(
    hourly: Any = 0,
    daily: Any = 0,
    delay_minutes: Any = DEFAULT_DELAY_MINUTES,
) -> QuotaLimits:
    """Städa tre användarinmatade värden till en giltig gräns."""
    return QuotaLimits(
        hourly=_clamp(hourly, 0, MAX_LIMIT, 0),
        daily=_clamp(daily, 0, MAX_LIMIT, 0),
        delay_minutes=_clamp(delay_minutes, 0, MAX_DELAY_MINUTES, DEFAULT_DELAY_MINUTES),
    )


def limits_from_profile(
    profile: Optional[Mapping[str, Any]],
    *,
    fallback: Optional[QuotaLimits] = None,
) -> QuotaLimits:
    """Läs gränsen ur en avsändarprofil (saknade nycklar = ingen gräns)."""
    base = fallback or NO_LIMITS
    if not profile:
        return base
    return normalize_limits(
        profile.get(PROFILE_HOURLY_KEY, base.hourly),
        profile.get(PROFILE_DAILY_KEY, base.daily),
        profile.get(PROFILE_DELAY_KEY, base.delay_minutes),
    )


def _clean_times(times: Iterable[Any]) -> List[float]:
    cleaned: List[float] = []
    for value in times or ():
        try:
            stamp = float(value)
        except (TypeError, ValueError):
            continue
        if stamp > 0 and not (math.isnan(stamp) or math.isinf(stamp)):
            cleaned.append(stamp)
    cleaned.sort()
    return cleaned


def used_in_window(
    times: Sequence[float],
    now: float,
    window_seconds: float = HOUR_SECONDS,
) -> int:
    """Antal sändningar som ligger inom fönstret som slutar vid ``now``."""
    if window_seconds <= 0:
        return 0
    limit_start = float(now) - float(window_seconds)
    return sum(1 for stamp in _clean_times(times) if limit_start < stamp <= float(now))


def remaining_quota(
    limits: QuotaLimits,
    times: Sequence[float] = (),
    now: Optional[float] = None,
) -> int:
    """Hur många mejl som får skickas just nu (stort tal = ingen gräns)."""
    moment = time.time() if now is None else float(now)
    if not limits.active():
        return MAX_LIMIT
    free = MAX_LIMIT
    if limits.hourly > 0:
        free = min(free, limits.hourly - used_in_window(times, moment, HOUR_SECONDS))
    if limits.daily > 0:
        free = min(free, limits.daily - used_in_window(times, moment, DAY_SECONDS))
    return max(0, free)


def next_allowed_time(
    limits: QuotaLimits,
    times: Sequence[float] = (),
    now: Optional[float] = None,
) -> float:
    """Tidpunkten då minst ett mejl får skickas igen.

    Är kvoten ledig nu returneras ``now``. Annars räknas den tidigaste
    sändningen som måste åldras ut ur tim- respektive dygnsfönstret.
    """
    moment = time.time() if now is None else float(now)
    if remaining_quota(limits, times, moment) > 0:
        return moment

    candidates: List[float] = []
    stamps = _clean_times(times)
    if limits.hourly > 0:
        in_hour = [stamp for stamp in stamps if stamp > moment - HOUR_SECONDS]
        if len(in_hour) >= limits.hourly:
            # Den äldsta sändningen som måste lämna fönstret först.
            candidates.append(in_hour[len(in_hour) - limits.hourly] + HOUR_SECONDS)
    if limits.daily > 0:
        in_day = [stamp for stamp in stamps if stamp > moment - DAY_SECONDS]
        if len(in_day) >= limits.daily:
            candidates.append(in_day[len(in_day) - limits.daily] + DAY_SECONDS)
    if not candidates:
        return moment
    return min(candidates)


def plan_batches(
    total: int,
    limits: QuotaLimits,
    times: Sequence[float] = (),
    now: Optional[float] = None,
) -> List[BatchPlan]:
    """Dela upp ``total`` mottagare i etapper som håller sig inom gränsen.

    ``times`` är de sändningar som redan gjorts (epoch-sekunder) och gör att
    en avbruten sändning kan fortsätta utan att spränga timkvoten.
    """
    try:
        count = int(total)
    except (TypeError, ValueError):
        return []
    if count <= 0:
        return []
    moment = time.time() if now is None else float(now)
    if not limits.active():
        return [BatchPlan(start_at=moment, count=count)]

    plans: List[BatchPlan] = []
    simulated = _clean_times(times)
    remaining = count
    cursor = moment
    delay = limits.delay_seconds()

    for _ in range(2000):  # hårt tak: aldrig en oändlig plan
        if remaining <= 0:
            break
        start = next_allowed_time(limits, simulated, cursor)
        if plans:
            # Etapperna får aldrig komma tätare än användarens väntetid.
            start = max(start, plans[-1].start_at + delay)
        free = remaining_quota(limits, simulated, start)
        take = min(free, remaining)
        if take <= 0:
            cursor = start + 1.0
            continue
        plans.append(BatchPlan(start_at=start, count=take))
        simulated.extend([start] * take)
        remaining -= take
        cursor = start
    return plans


def first_batch_size(
    total: int,
    limits: QuotaLimits,
    times: Sequence[float] = (),
    now: Optional[float] = None,
) -> int:
    """Hur många som kan skickas **just nu** (0 = vänta på nästa lucka)."""
    moment = time.time() if now is None else float(now)
    plans = plan_batches(total, limits, times, moment)
    if not plans:
        return 0
    if plans[0].start_at <= moment + 0.5:
        return plans[0].count
    return 0


def needs_queue(
    total: int,
    limits: QuotaLimits,
    times: Sequence[float] = (),
    now: Optional[float] = None,
) -> bool:
    """Behöver utskicket delas upp i fler än en etapp?"""
    return len(plan_batches(total, limits, times, now)) > 1


__all__ = [
    "BatchPlan",
    "DAY_SECONDS",
    "DEFAULT_DELAY_MINUTES",
    "HOUR_SECONDS",
    "MAX_DELAY_MINUTES",
    "MAX_LIMIT",
    "NO_LIMITS",
    "PROFILE_DAILY_KEY",
    "PROFILE_DELAY_KEY",
    "PROFILE_HOURLY_KEY",
    "QuotaLimits",
    "first_batch_size",
    "limits_from_profile",
    "needs_queue",
    "next_allowed_time",
    "normalize_limits",
    "plan_batches",
    "remaining_quota",
    "used_in_window",
]
