#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Autostarten ska bevisa att den fungerar – inte bara se rätt ut (#F62).

Klassificeringen i ``SettingsManager`` svarar på frågan "står rätt kommando i
registret/desktopfilen?". Det är **inte** samma sak som "startar appen när
användaren loggar in": en trasig Python-kedja, en VBS-fil som flyttats eller
ett antivirus som stoppar ``wscript.exe`` syns inte där.

Här startas därför **exakt det registrerade kommandot** med flaggan
``--autostart-probe``. Den instansen skriver ett litet kvitto
(``.data/autostart-probe.json``) och avslutar direkt, utan fönster. Kommer
kvittot tillbaka är hela kedjan bevisad: OS-post → VBS → Python → appens kod.

Modulen är Qt-fri (bara stdlib) så att den kan testas utan PyQt6.

FIL: core/autostart_probe.py
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple

from core.relaunch import PROBE_FLAG

#: Kvittot som sonderingsinstansen skriver.
PROBE_NAME = "autostart-probe.json"

#: Kvitton äldre än så här räknas inte som svar på en ny sändning.
MAX_PROBE_AGE_S = 5 * 60

#: Hur länge UI:t väntar innan det ger upp (VBS kan behöva starta Python-kollen).
DEFAULT_PROBE_TIMEOUT_S = 90.0


def probe_path(base) -> Path:
    return Path(base) / ".data" / PROBE_NAME


def _write_json(path: Path, payload: Dict[str, Any]) -> bool:
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
        return True
    except Exception:
        return False


def write_probe(
    base,
    *,
    build_id: str = "",
    command: str = "",
    args: Optional[Sequence[str]] = None,
    when: Optional[float] = None,
) -> bool:
    """Skriv kvittot från en sonderingsinstans (kallas tidigt i main.pyw)."""
    payload = {
        "build_id": str(build_id or ""),
        "command": str(command or ""),
        "argv": [str(part) for part in (args or [])],
        "pid": os.getpid(),
        "when": float(when if when is not None else time.time()),
        "platform": sys.platform,
    }
    return _write_json(probe_path(base), payload)


def read_probe(base) -> Optional[Dict[str, Any]]:
    try:
        path = probe_path(base)
        if not path.is_file() or path.is_symlink():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def clear_probe(base) -> None:
    try:
        probe_path(base).unlink(missing_ok=True)
    except Exception:
        pass


def probe_result(base, *, since: float, expect_build: str = "", now: Optional[float] = None) -> Dict[str, Any]:
    """Tolka kvittot som svar på en sändning som började vid ``since``."""
    result: Dict[str, Any] = {
        "answered": False,
        "ok": False,
        "build_id": "",
        "expected_build": str(expect_build or ""),
        "message": "",
    }
    data = read_probe(base)
    if not data:
        return result
    try:
        stamped = float(data.get("when") or 0.0)
    except (TypeError, ValueError):
        stamped = 0.0
    moment = float(now if now is not None else time.time())
    if stamped < float(since):
        return result
    if moment - stamped > MAX_PROBE_AGE_S:
        return result
    build = str(data.get("build_id") or "")
    result.update({"answered": True, "build_id": build})
    if expect_build and build and build != str(expect_build):
        result["message"] = (
            f"Autostarten startade en annan build ({build}) än den här appen ({expect_build})."
        )
        return result
    result["ok"] = True
    result["message"] = "Autostarten fungerar: det registrerade kommandot startade appen."
    return result


def probe_command(
    command: str,
    *,
    platform_name: Optional[str] = None,
    flag: str = PROBE_FLAG,
) -> Tuple[Any, bool]:
    """Bygg kommandot som sonderar autostartposten.

    Returnerar ``(kommando, shell)``. På Windows skickas kommandosträngen
    vidare som den är – det är precis den form registret använder. På
    POSIX delas den upp med ``shlex`` eftersom ``Popen`` kräver en lista.
    """
    text = str(command or "").strip()
    if not text:
        raise ValueError("Autostartkommandot är tomt.")
    if str(platform_name or sys.platform).startswith("win"):
        return f"{text} {flag}", False
    return [*shlex.split(text), flag], False


def start_probe(
    base,
    *,
    command: str,
    build_id: str = "",
    platform_name: Optional[str] = None,
    popen=None,
    creationflags: Optional[int] = None,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Starta sonderingsinstansen. Returnerar ``{"ok", "since", "process", "error"}``.

    Kvittot från en tidigare sändning rensas först, annars skulle ett gammalt
    svar kunna se ut som ett nytt.
    """
    spawn = popen or subprocess.Popen
    outcome: Dict[str, Any] = {"ok": False, "since": 0.0, "process": None, "error": "", "command": command}
    try:
        args, shell = probe_command(command, platform_name=platform_name)
    except Exception as exc:
        outcome["error"] = str(exc)
        return outcome
    clear_probe(base)
    since = float(now if now is not None else time.time())
    flags = creationflags
    if flags is None and str(platform_name or sys.platform).startswith("win"):
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    kwargs: Dict[str, Any] = {
        "cwd": str(Path(base)),
        "close_fds": True,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if flags is not None:
        kwargs["creationflags"] = flags
    try:
        process = spawn(args, shell=shell, **kwargs)
    except Exception as exc:
        outcome["error"] = f"{type(exc).__name__}: {exc}"
        return outcome
    outcome.update({"ok": True, "since": since, "process": process})
    return outcome


__all__ = [
    "DEFAULT_PROBE_TIMEOUT_S",
    "MAX_PROBE_AGE_S",
    "PROBE_FLAG",
    "PROBE_NAME",
    "clear_probe",
    "probe_command",
    "probe_path",
    "probe_result",
    "read_probe",
    "start_probe",
    "write_probe",
]
