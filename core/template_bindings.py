#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Koppling mellan avsändarprofiler och mallar – ren logik utan Qt.

En verkstad med flera bolag ska inte kunna skicka Arcantils offert från
verkstadens profil. Regeln lagras i ``template_profile_rules``:

    {"Exempel – Offert.txt": ["arcantil-ab"]}

Saknas mallen i reglerna får **alla** profiler använda den. En tom lista
betyder att **ingen** profil får använda den (spärrad).

Modulen innehåller hjälparna som UI:t använder för att visa och ändra
kopplingen, så att regeln aldrig behöver skrivas för hand. Den verkställande
kontrollen finns i ``core.send_safety.template_allowed`` och används både i
förhandskontrollen och i sändningstråden.

FIL: core/template_bindings.py
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from core.send_safety import template_allowed as _template_allowed
from core.send_safety import template_allowed  # noqa: F401  (re-exporteras)

SUMMARY_ALL = "Alla profiler"
SUMMARY_NONE = "Ingen profil"


def normalize_rules(rules: Any) -> Dict[str, List[str]]:
    """Rensa reglerna: mallnamn → unika profil-id i inskriven ordning."""
    cleaned: Dict[str, List[str]] = {}
    if not isinstance(rules, Mapping):
        return cleaned
    for raw_name, raw_ids in rules.items():
        name = str(raw_name or "").strip()
        if not name:
            continue
        ids: List[str] = []
        if isinstance(raw_ids, (list, tuple, set)):
            for value in raw_ids:
                text = str(value or "").strip()
                if text and text not in ids:
                    ids.append(text)
        cleaned[name] = ids
    return cleaned


def is_restricted(name: str, rules: Mapping[str, Any]) -> bool:
    """Är mallen bunden till vissa profiler?"""
    return str(name or "") in normalize_rules(rules)


def allowed_profile_ids(name: str, rules: Mapping[str, Any]) -> Optional[List[str]]:
    """Profil-id som får använda mallen – ``None`` betyder alla."""
    cleaned = normalize_rules(rules)
    key = str(name or "")
    if key not in cleaned:
        return None
    return list(cleaned[key])


def can_send(name: str, profile_id: str, rules: Mapping[str, Any]) -> bool:
    """Får profilen skicka den här mallen?"""
    return _template_allowed(str(name or ""), str(profile_id or ""), normalize_rules(rules))


def templates_for_profile(
    profile_id: str,
    rules: Mapping[str, Any],
    names: Iterable[str],
) -> List[str]:
    """Mallar som profilen får använda (ordningen bevaras)."""
    return [str(name) for name in names if can_send(name, profile_id, rules)]


def blocked_templates(
    profile_id: str,
    rules: Mapping[str, Any],
    names: Iterable[str],
) -> List[str]:
    """Mallar som är bundna till andra profiler (alltså dolda för denna)."""
    return [str(name) for name in names if not can_send(name, profile_id, rules)]


def access_map(
    profile_id: str,
    rules: Mapping[str, Any],
    names: Iterable[str],
) -> List[Tuple[str, bool]]:
    """(mallnamn, får användas) för kryssrutorna i profildialogen."""
    return [(str(name), can_send(name, profile_id, rules)) for name in names]


def _prune(rules: Dict[str, List[str]], all_profile_ids: Sequence[str]) -> Dict[str, List[str]]:
    """Ta bort regler som ändå tillåter alla profiler (de är ingen begränsning)."""
    everyone = {str(pid) for pid in all_profile_ids if str(pid or "").strip()}
    result: Dict[str, List[str]] = {}
    for name, ids in rules.items():
        if everyone and set(ids) == everyone:
            continue
        result[name] = ids
    return result


def set_profile_access(
    rules: Mapping[str, Any],
    profile_id: str,
    template_name: str,
    allowed: bool,
    all_profile_ids: Sequence[str],
) -> Dict[str, List[str]]:
    """Slå på/av en mall för en profil och returnera de nya reglerna."""
    cleaned = normalize_rules(rules)
    pid = str(profile_id or "").strip()
    name = str(template_name or "").strip()
    if not pid or not name:
        return cleaned
    others = [str(item) for item in all_profile_ids if str(item or "").strip() and str(item) != pid]
    current = cleaned.get(name)

    if allowed:
        if current is None:
            # Redan tillåten för alla – ingen regel behövs.
            return cleaned
        if pid not in current:
            current.append(pid)
        cleaned[name] = current
    else:
        if current is None:
            cleaned[name] = others
        else:
            cleaned[name] = [item for item in current if item != pid]
    return _prune(cleaned, all_profile_ids)


def set_profile_templates(
    rules: Mapping[str, Any],
    profile_id: str,
    names: Iterable[str],
    allowed_names: Iterable[str],
    all_profile_ids: Sequence[str],
) -> Dict[str, List[str]]:
    """Sätt hela uppsättningen på en gång (det profildialogen sparar)."""
    allowed = {str(name) for name in allowed_names}
    updated: Dict[str, List[str]] = normalize_rules(rules)
    for name in names:
        updated = set_profile_access(
            updated, profile_id, name, str(name) in allowed, all_profile_ids
        )
    return updated


def allow_everything(
    rules: Mapping[str, Any],
    profile_id: str,
    all_profile_ids: Sequence[str],
) -> Dict[str, List[str]]:
    """Släpp alla mallar för profilen (övriga profilers kopplingar behålls)."""
    pid = str(profile_id or "").strip()
    cleaned = normalize_rules(rules)
    if not pid:
        return cleaned
    updated: Dict[str, List[str]] = {}
    for name, ids in cleaned.items():
        remaining = [item for item in ids if item != pid]
        if remaining:
            # Tom lista skulle betyda "ingen får använda mallen" – det är inte
            # vad användaren bad om när hen släpper profilen fri.
            updated[name] = remaining
    return _prune(updated, all_profile_ids)


def profile_summary(
    profile_id: str,
    rules: Mapping[str, Any],
    names: Iterable[str],
) -> str:
    """Kort text till profilkortet: hur många mallar profilen får skicka."""
    all_names = [str(name) for name in names]
    if not all_names:
        return "Inga mallar i mappen"
    allowed = templates_for_profile(profile_id, rules, all_names)
    if len(allowed) == len(all_names):
        return f"Alla mallar ({len(all_names)})"
    if not allowed:
        return "⚠️ Inga mallar – profilen kan inte skicka"
    return f"🔗 {len(allowed)} av {len(all_names)} mallar"


def template_summary(
    name: str,
    rules: Mapping[str, Any],
    profile_names: Mapping[str, str],
) -> str:
    """Kort text om en mall: vilka profiler den hör till."""
    ids = allowed_profile_ids(name, rules)
    if ids is None:
        return SUMMARY_ALL
    if not ids:
        return SUMMARY_NONE
    labels = [str(profile_names.get(pid) or pid) for pid in ids]
    return ", ".join(labels)


__all__ = [
    "SUMMARY_ALL",
    "SUMMARY_NONE",
    "access_map",
    "allow_everything",
    "allowed_profile_ids",
    "blocked_templates",
    "can_send",
    "is_restricted",
    "normalize_rules",
    "profile_summary",
    "set_profile_access",
    "set_profile_templates",
    "template_allowed",
    "template_summary",
    "templates_for_profile",
]
