#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Omstart efter uppdatering som bevisar att den lyckades (#F62).

Varför modulen finns
--------------------
En uppdatering är bara klar när den **nya** koden faktiskt kör. Tidigare
förlitade sig appen på att ett enda ``subprocess.Popen`` av
``Starta EmailApp.vbs`` skulle lyckas: gick det fel stängdes appen och
användaren satt utan program – utan att någon fick veta varför.

Här finns tre saker som tillsammans gör omstarten kontrollerbar:

1. **Ett kvitto på omstarten** (``relaunch-pending.json``) skrivs *innan*
   appen stänger och innehåller den build som låg på disk efter
   uppdateringen. Den nya instansen läser kvittot vid start och loggar
   uttryckligen om den förväntade builden verkligen kör. Stämmer det inte
   är det ett fel som syns i loggen – inte något som förklaras bort.
2. **En hjärtpuls** (``instance-heartbeat.json``) skrivs av varje riktig
   instans. Den gör det möjligt att *bevisa* att en ny instans startade,
   i stället för att bara hoppas på att ``Popen`` inte kastade.
3. **En startkedja med reservvägar** (``launch_candidates`` /
   ``spawn_replacement``): VBS via wscript med full sökväg, wscript via
   PATH, ``pythonw main.pyw`` och sist tolkens egen ``sys.executable``.
   Först när alla misslyckats ger vi upp – och då skrivs felet till
   ``logs/startup.log`` och visas för användaren.

Dessutom finns ``start_watchdog``: en liten stdlib-process
(``tools/relaunch_watch.py``) som väntar på att den gamla instansen dör och
sedan startar appen om den inte redan har pulserat. Den är den yttersta
reserven när den döende processen inte lyckas starta någonting alls.

Modulen är medvetet Qt-fri och beroendefri (endast stdlib) så att den kan
testas utan PyQt6.

FIL: core/relaunch.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

#: Katalogen (relativ appmappen) där kvitton, puls och sondering bor.
STATE_DIR_NAME = ".data"

#: Kvittot som skrivs före en beställd omstart.
PENDING_NAME = "relaunch-pending.json"

#: Hjärtpulsen som varje riktig instans skriver vid start.
HEARTBEAT_NAME = "instance-heartbeat.json"

#: Spärrfil så att två övervakare aldrig startas för samma omstart.
WATCHDOG_STATE_NAME = "relaunch-watchdog.json"

#: Så länge anses en redan startad övervakare vara giltig.
WATCHDOG_GUARD_S = 300

#: Hur länge ett kvitto är intressant (en kväll utan omstart är inget bevis).
MAX_PENDING_AGE_S = 15 * 60

#: Hjärtpulsen får vara högst så här gammal för att räknas som "ny instans".
MAX_HEARTBEAT_AGE_S = 10 * 60

#: Flaggan som gör att en instans bara skriver bevis och avslutar.
PROBE_FLAG = "--autostart-probe"

#: Flaggan som används av autostarten (tyst start i systemfältet).
BACKGROUND_FLAG = "--background"

#: Startskriptet som dubbelklick, autostart och omstart använder på Windows.
LAUNCHER_NAME = "Starta EmailApp.vbs"

#: Huvudskriptet.
SCRIPT_NAME = "main.pyw"

#: Standardnamn för övervakaren.
WATCHDOG_SCRIPT = Path("tools") / "relaunch_watch.py"

_BUILD_RE = re.compile(r'BUILD_ID\s*=\s*["\']([^"\']+)["\']')


# ──────────────────────────────────────────────────────────────
# Filer och sökvägar
# ──────────────────────────────────────────────────────────────


def state_dir(base) -> Path:
    return Path(base) / STATE_DIR_NAME


def pending_path(base) -> Path:
    return state_dir(base) / PENDING_NAME


def heartbeat_path(base) -> Path:
    return state_dir(base) / HEARTBEAT_NAME


def _write_json(path: Path, payload: Dict[str, Any]) -> bool:
    """Skriv atomiskt. Kastar aldrig – en trasig disk får inte stoppa start."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
        return True
    except Exception:
        try:
            Path(str(path) + ".tmp").unlink(missing_ok=True)
        except Exception:
            pass
        return False


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    path = Path(path)
    try:
        if not path.is_file() or path.is_symlink():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


# ──────────────────────────────────────────────────────────────
# Build-id på disk (efter uppdateringen) och i minnet
# ──────────────────────────────────────────────────────────────


def installed_build_id(base) -> str:
    """Läs BUILD_ID ur ``core/version.py`` **på disk**.

    Den körande processen har den gamla koden i minnet. Efter en
    uppdatering är det alltså filen på disk som är sanningen om vad
    omstarten ska leda till.
    """
    try:
        text = (Path(base) / "core" / "version.py").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    match = _BUILD_RE.search(text)
    return match.group(1) if match else ""


# ──────────────────────────────────────────────────────────────
# Kvitto på en beställd omstart
# ──────────────────────────────────────────────────────────────


def write_pending_relaunch(
    base,
    *,
    expected_build: str = "",
    running_build: str = "",
    reason: str = "update",
    when: Optional[float] = None,
) -> bool:
    """Skriv kvittot som den nya instansen ska kvittera."""
    payload = {
        "expected_build": str(expected_build or ""),
        "running_build": str(running_build or ""),
        "reason": str(reason or ""),
        "requested_at": float(when if when is not None else time.time()),
        "pid": os.getpid(),
    }
    return _write_json(pending_path(base), payload)


def read_pending_relaunch(base) -> Optional[Dict[str, Any]]:
    return _read_json(pending_path(base))


def clear_pending_relaunch(base) -> None:
    try:
        pending_path(base).unlink(missing_ok=True)
    except Exception:
        pass


def verify_pending_relaunch(
    base,
    running_build: str,
    *,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Kvittera en beställd omstart – och säg sanningen om den.

    Returnerar alltid en dict med ``pending``, ``verified`` och ``message``.
    Kvittot tas bort när det har tolkats, så samma omstart inte kvitteras
    två gånger i loggen.
    """
    result: Dict[str, Any] = {
        "pending": False,
        "verified": False,
        "expected": "",
        "running": str(running_build or ""),
        "reason": "",
        "age_s": None,
        "message": "",
    }
    data = read_pending_relaunch(base)
    if not data:
        return result
    clear_pending_relaunch(base)

    moment = float(now if now is not None else time.time())
    try:
        requested = float(data.get("requested_at") or 0.0)
    except (TypeError, ValueError):
        requested = 0.0
    age = max(0.0, moment - requested) if requested else None
    expected = str(data.get("expected_build") or "")
    reason = str(data.get("reason") or "")

    result.update(
        {
            "pending": True,
            "expected": expected,
            "reason": reason,
            "age_s": age,
            "running": str(running_build or ""),
        }
    )
    if age is not None and age > MAX_PENDING_AGE_S:
        result["message"] = (
            f"Omstarten begärdes för {int(age)} s sedan och hann aldrig köras – ingen kvittens."
        )
        return result
    if not expected:
        # Utan förväntad build finns inget att jämföra, men omstarten har
        # onekligen skett (vi kör just nu).
        result["verified"] = True
        result["message"] = "Omstarten körs (kvittot saknade förväntad build)."
        return result
    if expected == str(running_build or ""):
        result["verified"] = True
        label = {
            "update": " efter uppdateringen",
            "language": " efter språkbytet",
            "restore": " efter återställningen",
        }.get(reason, "")
        result["message"] = f"Omstarten verifierad: bygg {expected} körs{label}."
        return result
    result["message"] = (
        f"Omstarten körde FEL build: förväntade {expected}, kör {running_build or 'okänd'}. "
        "Uppdateringen kan ha skrivits över eller starten gått till en annan mapp."
    )
    return result


# ──────────────────────────────────────────────────────────────
# Hjärtpuls
# ──────────────────────────────────────────────────────────────


def write_heartbeat(
    base,
    *,
    build_id: str = "",
    pid: Optional[int] = None,
    source: str = "start",
    when: Optional[float] = None,
) -> bool:
    """Skriv att en instans lever (används för att bevisa omstarter)."""
    payload = {
        "build_id": str(build_id or ""),
        "pid": int(pid if pid is not None else os.getpid()),
        "source": str(source or ""),
        "started_at": float(when if when is not None else time.time()),
        "platform": sys.platform,
    }
    return _write_json(heartbeat_path(base), payload)


def read_heartbeat(base) -> Optional[Dict[str, Any]]:
    return _read_json(heartbeat_path(base))


def heartbeat_since(base, since: float, *, expect_build: str = "") -> bool:
    """True om en instans har pulsat efter ``since`` (och rätt build)."""
    data = read_heartbeat(base)
    if not data:
        return False
    try:
        started = float(data.get("started_at") or 0.0)
    except (TypeError, ValueError):
        return False
    if started < float(since):
        return False
    if expect_build and str(data.get("build_id") or "") != str(expect_build):
        return False
    return True


# ──────────────────────────────────────────────────────────────
# Startkedja
# ──────────────────────────────────────────────────────────────


def _dedupe(commands: Sequence[Sequence[str]]) -> List[List[str]]:
    seen: set[Tuple[str, ...]] = set()
    result: List[List[str]] = []
    for command in commands:
        key = tuple(command)
        if key and key not in seen:
            seen.add(key)
            result.append([str(part) for part in command])
    return result


def launch_candidates(
    base,
    *,
    pythonw: Optional[str] = None,
    script: Optional[str] = None,
    launcher: Optional[str] = None,
    background: bool = False,
    platform_name: Optional[str] = None,
    system_root: Optional[str] = None,
    executable: Optional[str] = None,
) -> List[List[str]]:
    """Möjliga kommandon för att starta en ny instans, i bästa ordning.

    Ordningen är medveten: VBS-startfilen först (den hanterar Python-kedjan
    och visar fel för användaren), därefter tolkarna direkt. Först när allt
    annat fallerar duger ``sys.executable`` – som kan vara en konsoltolk.
    """
    base_path = Path(base)
    script_path = Path(script) if script else base_path / SCRIPT_NAME
    launcher_path = Path(launcher) if launcher else base_path / LAUNCHER_NAME
    extra = [BACKGROUND_FLAG] if background else []
    current_platform = platform_name if platform_name is not None else sys.platform
    exe = str(executable or sys.executable)

    commands: List[List[str]] = []
    if str(current_platform).startswith("win"):
        root = Path(system_root or os.environ.get("SystemRoot", r"C:\Windows"))
        wscript = root / "System32" / "wscript.exe"
        if launcher_path.is_file():
            commands.append([str(wscript), "//B", "//nologo", str(launcher_path), *extra])
            commands.append(["wscript.exe", str(launcher_path), *extra])
        if pythonw:
            commands.append([str(pythonw), str(script_path), *extra])
        commands.append([exe, str(script_path), *extra])
    else:
        commands.append([str(pythonw or exe), str(script_path), *extra])
        if pythonw:
            commands.append([exe, str(script_path), *extra])
    return _dedupe(commands)


def launch_chain_report(
    base,
    *,
    pythonw: Optional[str] = None,
    script: Optional[str] = None,
    launcher: Optional[str] = None,
    platform_name: Optional[str] = None,
    watchdog: Optional[str] = None,
) -> Dict[str, Any]:
    """Kontroll av startkedjan: finns det minst en väg att starta appen?

    Skrivs till ``logs/startup.log`` vid start och före varje omstart, så att
    en uppdatering som lämnar appen utan startväg syns direkt i loggen i
    stället för först nästa gång datorn startas om. Läser bara filsystemet.
    """
    base_path = Path(base)
    script_path = Path(script) if script else base_path / SCRIPT_NAME
    launcher_path = Path(launcher) if launcher else base_path / LAUNCHER_NAME
    watchdog_path = Path(watchdog) if watchdog else base_path / WATCHDOG_SCRIPT
    current_platform = platform_name if platform_name is not None else sys.platform
    is_windows = str(current_platform).startswith("win")

    resolved_pythonw = pythonw
    if resolved_pythonw is None and is_windows:
        try:
            resolved_pythonw = find_pythonw()
        except Exception:
            resolved_pythonw = None

    try:
        commands = launch_candidates(
            base_path,
            pythonw=resolved_pythonw,
            script=str(script_path),
            launcher=str(launcher_path),
            platform_name=current_platform,
        )
    except Exception:
        commands = []

    report: Dict[str, Any] = {
        "platform": str(current_platform),
        "script": str(script_path),
        "launcher": str(launcher_path),
        "launcher_exists": launcher_path.is_file(),
        "script_exists": script_path.is_file(),
        "pythonw": str(resolved_pythonw or ""),
        "pythonw_exists": bool(resolved_pythonw and Path(resolved_pythonw).is_file()),
        "watchdog": str(watchdog_path),
        "watchdog_exists": watchdog_path.is_file(),
        "candidates": [list(command) for command in commands],
        # Utan skriptfilen på disken är *ingen* startväg användbar – även om
        # kommandona går att bygga (tolkningen finns ju). Det var just det
        # felet som gjorde att en trasig uppdatering såg frisk ut i loggen.
        "ok": bool(commands) and script_path.is_file(),
    }
    report["summary"] = (
        f"startvägar={len(commands)} vbs={'ja' if report['launcher_exists'] else 'nej'} "
        f"skript={'ja' if report['script_exists'] else 'nej'} "
        f"pythonw={'ja' if report['pythonw_exists'] else 'nej'} "
        f"övervakare={'ja' if report['watchdog_exists'] else 'nej'}"
    )
    return report


def log_launch_chain(base, logger=None, *, reason: str = "", **kwargs) -> Dict[str, Any]:
    """Skriv startkedjan till startup.log (och loggen) – alltid, utan att kasta."""
    try:
        report = launch_chain_report(base, **kwargs)
    except Exception:
        if logger is not None:
            logger.debug("Kunde inte kontrollera startkedjan", exc_info=True)
        return {"ok": False, "summary": "startkedjan kunde inte kontrolleras", "candidates": []}
    prefix = f"STARTKEDJA ({reason})" if reason else "STARTKEDJA"
    line = f"{prefix}: {report['summary']}"
    if not report["ok"]:
        line += "  ⚠ INGEN STARTVÄG FUNGERAR"
    try:
        append_startup_log(base, line)
    except Exception:
        pass
    if logger is not None:
        if report["ok"]:
            logger.info("%s – %s", line, " | ".join(" ".join(c) for c in report["candidates"]))
        else:
            logger.error("%s – appen kan inte startas om automatiskt", line)
    return report


def spawn_replacement(
    base,
    *,
    pythonw: Optional[str] = None,
    script: Optional[str] = None,
    launcher: Optional[str] = None,
    background: bool = False,
    platform_name: Optional[str] = None,
    system_root: Optional[str] = None,
    executable: Optional[str] = None,
    popen=None,
    working_dir: Optional[str] = None,
    creationflags: Optional[int] = None,
) -> Tuple[bool, List[str], List[str]]:
    """Starta ersättaren. Returnerar ``(ok, använt_kommando, fel)``.

    Varje försök loggas separat, så att loggen alltid svarar på frågan
    "vilken väg tog omstarten?". Kastar aldrig.
    """
    spawn = popen or subprocess.Popen
    commands = launch_candidates(
        base,
        pythonw=pythonw,
        script=script,
        launcher=launcher,
        background=background,
        platform_name=platform_name,
        system_root=system_root,
        executable=executable,
    )
    errors: List[str] = []
    if not commands:
        return False, [], ["Inga startkommandon kunde byggas."]
    flags = creationflags
    if flags is None and str(platform_name or sys.platform).startswith("win"):
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    for command in commands:
        kwargs: Dict[str, Any] = {
            "cwd": working_dir or str(Path(base)),
            "close_fds": True,
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if flags is not None:
            kwargs["creationflags"] = flags
        try:
            spawn(command, **kwargs)
        except Exception as exc:
            errors.append(f"{' '.join(command)}: {type(exc).__name__}: {exc}")
            continue
        return True, list(command), errors
    return False, [], errors


# ──────────────────────────────────────────────────────────────
# Övervakaren (sista reserven)
# ──────────────────────────────────────────────────────────────


def watchdog_command(
    base,
    *,
    pythonw: Optional[str] = None,
    wait_pid: Optional[int] = None,
    attempts: int = 3,
    executable: Optional[str] = None,
    watchdog: Optional[str] = None,
) -> List[str]:
    script = Path(watchdog) if watchdog else Path(base) / WATCHDOG_SCRIPT
    interpreter = str(pythonw or executable or sys.executable)
    return [
        interpreter,
        str(script),
        "--base",
        str(Path(base)),
        "--wait-pid",
        str(int(wait_pid if wait_pid is not None else os.getpid())),
        "--attempts",
        str(int(attempts)),
    ]


def find_pythonw() -> Optional[str]:
    """Hitta ``pythonw.exe`` (Windows, ingen konsolfönster).

    Samma sökkedja som appen alltid använt: bredvid ``sys.executable``, i
    ``sys.base_prefix``/``sys.prefix``, under ``%LOCALAPPDATA%\\Programs\\Python``
    och sist via ``PATH``. Ligger här så att både ``main.pyw`` och UI:t
    använder exakt samma tolk när de startar om appen.
    """
    import shutil

    seen: set[str] = set()
    candidates: List[Path] = []
    try:
        candidates.append(Path(sys.executable).with_name("pythonw.exe"))
    except Exception:
        pass
    for prefix in (getattr(sys, "base_prefix", ""), getattr(sys, "prefix", "")):
        if prefix:
            candidates.append(Path(prefix) / "pythonw.exe")
    local = os.getenv("LOCALAPPDATA") or ""
    if local:
        py_root = Path(local) / "Programs" / "Python"
        try:
            if py_root.is_dir():
                for child in sorted(py_root.glob("Python3*"), reverse=True):
                    candidates.append(child / "pythonw.exe")
        except Exception:
            pass
    for candidate in candidates:
        try:
            key = str(candidate)
            if key in seen:
                continue
            seen.add(key)
            if candidate.is_file():
                return key
        except Exception:
            continue
    try:
        found = shutil.which("pythonw.exe")
        if found:
            return found
    except Exception:
        pass
    return None


def pid_alive(pid: int) -> bool:
    """True om processen lever. Rör den aldrig – bara frågar."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        if sys.platform.startswith("win"):
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x00100000, False, pid)
            if not handle:
                return False
            try:
                return kernel32.WaitForSingleObject(handle, 0) == 0x00000102
            finally:
                kernel32.CloseHandle(handle)
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except Exception:
        return False


def watchdog_state_path(base) -> Path:
    return state_dir(base) / WATCHDOG_STATE_NAME


def start_watchdog(
    base,
    *,
    pythonw: Optional[str] = None,
    wait_pid: Optional[int] = None,
    attempts: int = 3,
    popen=None,
    executable: Optional[str] = None,
    watchdog: Optional[str] = None,
    creationflags: Optional[int] = None,
) -> bool:
    """Starta övervakaren som startar appen om ersättaren aldrig kommer upp.

    Hjärtpulsen gör att övervakaren inte startar en andra instans när
    omstarten redan har lyckats.
    """
    script = Path(watchdog) if watchdog else Path(base) / WATCHDOG_SCRIPT
    if not script.is_file():
        return False
    # En övervakare per omstart räcker: UI:t startar den före avslut och
    # main.pyw försöker igen i sin finally. Utan spärren skulle två
    # övervakare kunna tävla om att starta appen.
    existing = _read_json(watchdog_state_path(base))
    if existing:
        try:
            age = time.time() - float(existing.get("started_at") or 0.0)
        except (TypeError, ValueError):
            age = WATCHDOG_GUARD_S + 1
        if 0 <= age < WATCHDOG_GUARD_S and pid_alive(int(existing.get("pid") or 0)):
            return True
    spawn = popen or subprocess.Popen
    flags = creationflags
    if flags is None and sys.platform.startswith("win"):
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
        process = spawn(
            watchdog_command(
                base,
                pythonw=pythonw,
                wait_pid=wait_pid,
                attempts=attempts,
                executable=executable,
                watchdog=str(script),
            ),
            **kwargs,
        )
    except Exception:
        return False
    # Spärren pekar på övervakarens egen PID, så en ny övervakare bara
    # startas om den förra verkligen har dött.
    _write_json(
        watchdog_state_path(base),
        {
            "pid": int(getattr(process, "pid", 0) or 0),
            "started_at": time.time(),
            "waits_for": int(wait_pid if wait_pid is not None else os.getpid()),
        },
    )
    return True


# ──────────────────────────────────────────────────────────────
# Startloggen (samma fil som VBS skriver till)
# ──────────────────────────────────────────────────────────────


def append_startup_log(base, message: str, *, when: Optional[float] = None) -> bool:
    """Skriv en rad till ``logs/startup.log`` med filens egen kodning.

    VBS-startfilen skriver UTF-16, äldre installationer UTF-8. Att blanda
    skulle göra filen oläsbar för supportrapporten, så kodningen avgörs av
    innehållet i filen.
    """
    try:
        folder = Path(base) / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "startup.log"
        encoding = "utf-16"
        if path.is_file():
            try:
                head = path.read_bytes()[:200]
            except OSError:
                head = b""
            if b"\x00" not in head:
                encoding = "utf-8"
        stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(when) if when is not None else time.localtime())
        with path.open("a", encoding=encoding) as stream:
            stream.write(f"{stamp} | {message}\n")
        return True
    except Exception:
        return False


def notify_user(title: str, message: str) -> bool:
    """Säg till utan Qt – MessageBox på Windows, stderr annars."""
    try:
        if sys.platform.startswith("win"):
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, str(message), str(title), 0x10)
            return True
    except Exception:
        pass
    try:
        print(f"{title}: {message}", file=sys.stderr)
    except Exception:
        pass
    return False


__all__ = [
    "BACKGROUND_FLAG",
    "HEARTBEAT_NAME",
    "LAUNCHER_NAME",
    "MAX_HEARTBEAT_AGE_S",
    "MAX_PENDING_AGE_S",
    "PENDING_NAME",
    "PROBE_FLAG",
    "SCRIPT_NAME",
    "STATE_DIR_NAME",
    "WATCHDOG_GUARD_S",
    "WATCHDOG_SCRIPT",
    "WATCHDOG_STATE_NAME",
    "append_startup_log",
    "clear_pending_relaunch",
    "find_pythonw",
    "heartbeat_path",
    "heartbeat_since",
    "installed_build_id",
    "launch_candidates",
    "notify_user",
    "pending_path",
    "pid_alive",
    "read_heartbeat",
    "read_pending_relaunch",
    "spawn_replacement",
    "start_watchdog",
    "state_dir",
    "verify_pending_relaunch",
    "watchdog_command",
    "watchdog_state_path",
    "write_heartbeat",
    "write_pending_relaunch",
]
