#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Övervakare som ser till att appen verkligen kommer tillbaka (#F62).

Startas av ``main.pyw`` alldeles före avslut, med ``pythonw`` och utan
konsolfönster::

    pythonw tools/relaunch_watch.py --base <appmapp> --wait-pid <pid> [--attempts 3]

Arbetsgång:

1. Vänta på att den gamla instansen (``--wait-pid``) har avslutats, och att
   dess single-instance-lås därmed är släppt.
2. Om appen redan har pulsat (``.data/instance-heartbeat.json``) efter
   omstartsbegäran – avsluta tyst. Då lyckades omstarten utan oss.
3. Annars: försök starta appen med samma kedja som appen själv använder
   (``core.relaunch.launch_candidates``), högst ``--attempts`` gånger, och
   vänta varje gång på en ny hjärtpuls.
4. Först om alla försök misslyckas skrivs felet till ``logs/startup.log``
   och användaren får en MessageBox – ingen tyst död app.

Skriptet importerar bara stdlib plus appens egna Qt-fria moduler, så det kan
köras även när appens gränssnitt inte kan startas.

FIL: tools/relaunch_watch.py
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

#: Hur länge vi väntar på att den gamla processen ska försvinna.
DEFAULT_WAIT_S = 120.0

#: Hur länge vi först ger den redan startade ersättaren att pulsa.
DEFAULT_GRACE_S = 90.0

#: Hur länge varje startförsök får på sig att pulsa.
DEFAULT_ATTEMPT_TIMEOUT_S = 30.0

#: Paus mellan försöken.
RETRY_PAUSE_S = 2.0


def _pid_alive(pid: int) -> bool:
    """True om processen lever (utan att röra den)."""
    if pid <= 0:
        return False
    try:
        import os

        if os.name == "nt":
            import ctypes

            synchronize = 0x00100000
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(synchronize, False, int(pid))
            if not handle:
                return False
            try:
                # WAIT_TIMEOUT (258) = lever fortfarande
                return kernel32.WaitForSingleObject(handle, 0) == 0x00000102
            finally:
                kernel32.CloseHandle(handle)
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # finns, men vi får inte röra den
    except Exception:
        return False


def _wait_for_exit(pid: int, timeout: float) -> bool:
    deadline = time.monotonic() + max(0.0, timeout)
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            return True
        time.sleep(0.25)
    return not _pid_alive(pid)


def _load(base: Path):
    """Importera appens Qt-fria moduler från appmappen."""
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))
    from core import relaunch  # noqa: WPS433 (medveten sen import)

    return relaunch


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Startar om E-postofferten om omstarten uteblir.")
    parser.add_argument("--base", required=True, help="Appmappen (där main.pyw ligger).")
    parser.add_argument("--wait-pid", type=int, default=0, help="PID för instansen som ska avslutas.")
    parser.add_argument("--attempts", type=int, default=3, help="Antal startförsök.")
    parser.add_argument("--grace", type=float, default=DEFAULT_GRACE_S,
                        help="Sekunder vi först väntar på att ersättaren pulsar själv.")
    parser.add_argument("--attempt-timeout", type=float, default=DEFAULT_ATTEMPT_TIMEOUT_S)
    parser.add_argument("--wait-timeout", type=float, default=DEFAULT_WAIT_S)
    parser.add_argument("--pythonw", default="", help="Tolk att starta appen med (annars sys.executable).")
    parser.add_argument("--quiet", action="store_true", help="Inga dialogrutor (för test).")
    args = parser.parse_args(argv)

    base = Path(args.base).resolve()
    if not (base / "main.pyw").is_file():
        return 2
    relaunch = _load(base)

    since = time.time()
    if args.wait_pid and _wait_for_exit(args.wait_pid, args.wait_timeout):
        relaunch.append_startup_log(base, f"RELAUNCH watchdog: instans {args.wait_pid} har avslutats")
    elif args.wait_pid:
        relaunch.append_startup_log(
            base, f"RELAUNCH watchdog: instans {args.wait_pid} lever fortfarande – försöker ändå"
        )

    def _heartbeat_is_new() -> bool:
        heartbeat = relaunch.read_heartbeat(base) or {}
        try:
            started = float(heartbeat.get("started_at") or 0.0)
        except (TypeError, ValueError):
            started = 0.0
        return started >= since

    # Ersättaren kan behöva en stund på sig (Qt-import, veckokontroll av
    # Python). Vi väntar hellre än startar en andra instans i onödan.
    grace_deadline = time.monotonic() + max(0.0, float(args.grace))
    while time.monotonic() < grace_deadline:
        if _heartbeat_is_new():
            relaunch.append_startup_log(base, "RELAUNCH watchdog: ny instans pulsar redan – inget att göra")
            return 0
        time.sleep(0.5)

    pythonw = args.pythonw or None
    errors: list[str] = []
    for attempt in range(1, max(1, int(args.attempts)) + 1):
        moment = time.time()
        ok, command, attempt_errors = relaunch.spawn_replacement(
            base, pythonw=pythonw, background=True, executable=sys.executable
        )
        errors.extend(attempt_errors)
        if not ok:
            relaunch.append_startup_log(
                base,
                f"RELAUNCH watchdog försök {attempt}: ingen startväg fungerade: "
                + " | ".join(attempt_errors[-3:]),
            )
        else:
            relaunch.append_startup_log(
                base, f"RELAUNCH watchdog försök {attempt}: startade via {' '.join(command)}"
            )
            deadline = time.monotonic() + max(1.0, float(args.attempt_timeout))
            while time.monotonic() < deadline:
                if relaunch.heartbeat_since(base, moment):
                    relaunch.append_startup_log(base, "RELAUNCH watchdog: appen är tillbaka – klart")
                    return 0
                time.sleep(0.5)
            relaunch.append_startup_log(
                base, f"RELAUNCH watchdog försök {attempt}: ingen hjärtpuls inom tidsgränsen"
            )
        time.sleep(RETRY_PAUSE_S)

    message = (
        "Appen kunde inte startas om automatiskt efter uppdateringen.\n\n"
        "Starta E-postofferten igen från Starta EmailApp.vbs.\n"
        "Teknisk information finns i logs\\startup.log.\n\n"
        + "\n".join(errors[-3:])
    )
    relaunch.append_startup_log(base, "RELAUNCH watchdog: GAV UPP – " + " | ".join(errors[-3:]))
    if not args.quiet:
        relaunch.notify_user("E-postofferten", message)
    return 1


if __name__ == "__main__":
    sys.exit(main())
