#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Självläkande drift: appen lagar sig själv innan den ger upp.

Varje kontroll (`self_check`) är billig, tyst och idempotent:

1. **Kataloger** – `logs/`, `.data/` och `Mallar/` återskapas om de saknas.
2. **Inställningsfil** – trasig JSON säkerhetskopieras och ersätts av en
   fungerande standardfil (användarens fil flyttas, aldrig raderas).
3. **Loggskrivning** – loggkatalogen kontrolleras och `errors.log` skapas.
4. **Uppdateringscache** – halva nedladdningar och för gamla backups städas.
5. **Python-tillägg** – rapporteras (installeras av startflödet, inte här).
6. **Behörigheter** – skrivtest i logg- och datakatalogen.

Resultatet är alltid en `SelfHealReport` med vad som hände. Inget här
kastar vidare fel: en trasig installation ska aldrig hindra appen från att
starta, och en lyckad lagning ska aldrig fråga användaren om lov.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

MAX_UPDATE_CACHE_DAYS = 7
MAX_CACHE_BYTES = 512 * 1024 * 1024  # 512 MB – cachen får aldrig växa fritt


@dataclass
class SelfHealReport:
    repaired: List[str] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)
    checked: List[str] = field(default_factory=list)

    @property
    def healthy(self) -> bool:
        return not self.problems

    def as_dict(self) -> Dict[str, object]:
        return {
            "repaired": list(self.repaired),
            "problems": list(self.problems),
            "checked": list(self.checked),
            "healthy": self.healthy,
        }

    def summary(self) -> str:
        if not self.repaired and not self.problems:
            return "Självkontroll: allt är helt."
        parts = []
        if self.repaired:
            parts.append(f"lagade {len(self.repaired)} sak(er)")
        if self.problems:
            parts.append(f"{len(self.problems)} kvarstående problem")
        return "Självkontroll: " + ", ".join(parts)


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".mailoffer-heal.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _backup_and_remove(path: Path, *, reason: str) -> Optional[Path]:
    """Flytta undan en trasig fil (radera aldrig användarens data)."""
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.name}.broken-{stamp}")
    try:
        shutil.move(str(path), str(target))
        return target
    except OSError:
        return None


def ensure_directories(base_dir: Path, report: SelfHealReport) -> None:
    base = Path(base_dir)
    for name in ("logs", ".data", "Mallar", ".data/update_cache"):
        target = base / name
        report.checked.append(f"katalog:{name}")
        if target.is_dir():
            continue
        try:
            target.mkdir(parents=True, exist_ok=True)
            report.repaired.append(f"skapade {name}/")
        except OSError as exc:
            report.problems.append(f"kunde inte skapa {name}/: {exc}")


def ensure_writable(base_dir: Path, report: SelfHealReport) -> None:
    base = Path(base_dir)
    for name in ("logs", ".data"):
        probe = base / name / ".mailoffer-write-test"
        try:
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
        except OSError as exc:
            report.problems.append(f"{name}/ är inte skrivbar: {exc}")


def ensure_settings_file(
    base_dir: Path,
    report: SelfHealReport,
    *,
    file_name: str = "email_settings.json",
    defaults: Optional[Dict[str, object]] = None,
) -> None:
    base = Path(base_dir)
    path = base / file_name
    report.checked.append(f"inställningar:{file_name}")
    if not path.exists():
        try:
            _atomic_write_text(path, json.dumps(defaults or {}, indent=2, ensure_ascii=False))
            report.repaired.append(f"återskapade {file_name}")
        except OSError as exc:
            report.problems.append(f"kunde inte skapa {file_name}: {exc}")
        return
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("inte ett JSON-objekt")
        return
    except (OSError, ValueError) as exc:
        moved = _backup_and_remove(path, reason=str(exc))
        try:
            _atomic_write_text(path, json.dumps(defaults or {}, indent=2, ensure_ascii=False))
            note = f"återställde trasig {file_name}"
            if moved is not None:
                note += f" (gammal fil sparad som {moved.name})"
            report.repaired.append(note)
        except OSError as write_exc:
            report.problems.append(f"kunde inte återställa {file_name}: {write_exc}")


def ensure_log_files(base_dir: Path, report: SelfHealReport) -> None:
    logs = Path(base_dir) / "logs"
    report.checked.append("loggar")
    for name in ("app.log", "errors.log"):
        target = logs / name
        if target.exists():
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch()
            report.repaired.append(f"skapade logs/{name}")
        except OSError as exc:
            report.problems.append(f"kunde inte skapa logs/{name}: {exc}")


def clean_update_cache(base_dir: Path, report: SelfHealReport) -> None:
    """Ta bort halva nedladdningar, gamla zip-filer och för stor cache."""
    cache = Path(base_dir) / ".data" / "update_cache"
    if not cache.is_dir():
        return
    report.checked.append("uppdateringscache")
    now = time.time()
    removed = 0
    freed = 0
    for path in sorted(cache.rglob("*")):
        if not path.is_file():
            continue
        try:
            age_days = (now - path.stat().st_mtime) / 86400.0
            partial = path.name.endswith((".part", ".tmp", ".download"))
            too_old = age_days > MAX_UPDATE_CACHE_DAYS
            if partial or too_old:
                freed += path.stat().st_size
                path.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    # För stor cache: ta bort äldsta zip-filerna först.
    try:
        zips = sorted(
            (p for p in cache.rglob("*.zip") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
        )
        total = sum(p.stat().st_size for p in zips)
        while zips and total > MAX_CACHE_BYTES:
            victim = zips.pop(0)
            try:
                total -= victim.stat().st_size
                victim.unlink(missing_ok=True)
                removed += 1
            except OSError:
                break
    except OSError:
        pass
    if removed:
        report.repaired.append(
            f"städade uppdateringscachen ({removed} fil(er), {freed // 1024} kB)"
        )


def check_optional_addons(report: SelfHealReport) -> None:
    report.checked.append("python-tillägg")
    try:
        import docx  # noqa: F401
    except Exception:
        report.problems.append("python-docx saknas (DOCX-mallar kan inte läsas)")


EXAMPLE_TEMPLATE_NAME = "Exempel – Offertförfrågan Bilglas.txt"


def ensure_example_template(
    base_dir: Path,
    report: SelfHealReport,
    *,
    template_root: Optional[Path] = None,
) -> None:
    """Se till att det alltid finns minst en mall att utgå från.

    ``Mallar/`` är användardata och skrivs aldrig över. Är mappen helt tom
    (t.ex. efter en manuell rensning) återskapas den inbyggda exempelmallen,
    så fliken Mallar aldrig står tom.
    """
    target_dir = Path(template_root) if template_root else Path(base_dir) / "Mallar"
    try:
        if target_dir.is_dir() and any(target_dir.glob("*.txt")):
            return
    except OSError:
        return
    source = Path(__file__).resolve().parents[1] / "Mallar" / EXAMPLE_TEMPLATE_NAME
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / EXAMPLE_TEMPLATE_NAME
        if target.exists():
            return
        if source.is_file():
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            report.repaired.append(f"återskapade exempelmallen {EXAMPLE_TEMPLATE_NAME}")
    except Exception as exc:  # pragma: no cover - filsystemet strular
        report.problems.append(f"exempelmall: {exc}")


def self_check(
    base_dir: Path,
    *,
    defaults: Optional[Dict[str, object]] = None,
    log: Optional[Callable[[str], None]] = None,
) -> SelfHealReport:
    """Kör alla självläkande kontroller. Kastar aldrig."""
    report = SelfHealReport()
    steps = (
        ("kataloger", lambda: ensure_directories(base_dir, report)),
        ("skrivrättigheter", lambda: ensure_writable(base_dir, report)),
        ("inställningar", lambda: ensure_settings_file(base_dir, report, defaults=defaults)),
        ("exempelmall", lambda: ensure_example_template(base_dir, report)),
        ("loggfiler", lambda: ensure_log_files(base_dir, report)),
        ("uppdateringscache", lambda: clean_update_cache(base_dir, report)),
        ("tillägg", lambda: check_optional_addons(report)),
    )
    for name, step in steps:
        try:
            step()
        except Exception as exc:  # en trasig kontroll får aldrig stoppa appen
            report.problems.append(f"{name}: {exc}")
    if log is not None:
        try:
            log(report.summary())
        except Exception:
            pass
    return report
