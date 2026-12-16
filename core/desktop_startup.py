"""Portable desktop-entry paths and escaping (no shell commands are executed)."""
import os
from pathlib import Path


# Statusar som ``ensure_autostart`` kan rapportera.
AUTOSTART_OFF = "off"          # användaren har stängt av autostart
AUTOSTART_OK = "ok"            # registreringen finns och pekar rätt
AUTOSTART_REPAIRED = "repaired"  # saknades/fel – lagades nu
AUTOSTART_BLOCKED = "blocked"  # Windows tillåter den inte (inget kringgås)
AUTOSTART_FAILED = "failed"    # gick inte att laga


def linux_autostart_dir():
    configured = os.environ.get('XDG_CONFIG_HOME', '')
    root = Path(configured) if configured and Path(configured).is_absolute() else Path.home() / '.config'
    return root / 'autostart'


def desktop_exec(arguments):
    def quote(value):
        value = str(value)
        if any(ch in value for ch in '\r\n\0'):
            raise ValueError('Radbrytning/NUL tillåts inte i autostartkommandot')
        # Desktop Entry escaping is not shell quoting; literal % must be %%.
        value = value.replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%')
        return '"' + value + '"'
    return ' '.join(quote(arg) for arg in arguments)


def repair_requested_autostart(settings):
    """One-time activation requested in build 2343; later explicit opt-outs survive.

    Mark complete only after OS registration and settings persistence succeed.
    StartupApproved/policy blocks are reported, never modified or bypassed.
    """
    marker = 'autostart_request_2343_applied'
    pending = not settings.get(marker, False)
    if pending:
        if not settings.set_autostart(True):
            return False
        settings.set('start_minimized', True)
    elif not settings.sync_autostart():
        return False
    info = settings.get_autostart_info()
    wanted = bool(settings.get('autostart', False))
    if wanted and (info.get('os_blocked') or not info.get('os_enabled') or
                   info.get('classification') != 'correct'):
        return False
    if pending:
        settings.set(marker, True)
        if not settings.save():
            settings.set(marker, False)
            return False
    return True


def _autostart_state(settings):
    """Läs autostartläget utan att kasta – trasig data ger "failed"."""
    try:
        wanted = bool(settings.get("autostart", False))
    except Exception:
        return {"wanted": False, "readable": False, "blocked": False,
                "enabled": None, "classification": "", "command": ""}
    try:
        info = settings.get_autostart_info() or {}
    except Exception:
        info = {}
    return {
        "wanted": wanted,
        "readable": True,
        "blocked": bool(info.get("os_blocked")),
        "enabled": info.get("os_enabled"),
        "classification": str(info.get("classification") or ""),
        "command": str(info.get("command") or ""),
    }


def autostart_health(settings):
    """Returnerar en ren lägesbild av autostarten (rör ingenting)."""
    state = _autostart_state(settings)
    healthy = bool(
        state["wanted"]
        and state["readable"]
        and not state["blocked"]
        and state["enabled"] is not False
        and state["classification"] == "correct"
    )
    return {**state, "healthy": healthy}


def ensure_autostart(settings, *, attempts: int = 2):
    """Se till att en *önskad* autostart verkligen fungerar – och laga den.

    Bakgrund: en uppdatering kan lämna en autostartpost som pekar på en fil
    som inte längre finns (eller på en gammal sökväg). Då startar appen
    aldrig vid inloggning, trots att inställningen säger "på". Här verifieras
    posten vid varje start och registreras om vid behov.

    Windows-blockeringar (Inställningar → Autostart-appar, StartupApproved,
    gruppolicy) läses bara av och rapporteras – de kringgås aldrig.

    Kastar aldrig. Returnerar ``{"status", "wanted", "healthy", "blocked",
    "repaired", "classification", "command", "message"}`` där ``status`` är
    en av ``AUTOSTART_*``.
    """
    report = {
        "status": AUTOSTART_OFF,
        "wanted": False,
        "healthy": False,
        "blocked": False,
        "repaired": False,
        "classification": "",
        "command": "",
        "message": "",
    }
    state = _autostart_state(settings)
    report.update(
        wanted=state["wanted"],
        blocked=state["blocked"],
        classification=state["classification"],
        command=state["command"],
    )
    if not state["readable"]:
        report["status"] = AUTOSTART_FAILED
        report["message"] = "Autostartinställningen kunde inte läsas."
        return report
    if not state["wanted"]:
        report["message"] = "Autostart är avstängd enligt inställningarna."
        return report

    def _healthy(current):
        return bool(
            not current["blocked"]
            and current["enabled"] is not False
            and current["classification"] == "correct"
        )

    if _healthy(state):
        report.update(status=AUTOSTART_OK, healthy=True,
                      message=f"Autostart verifierad: {state['command'] or 'posten pekar rätt'}.")
        return report
    if state["blocked"]:
        report.update(status=AUTOSTART_BLOCKED,
                      message="Windows blockerar autostarten (Inställningar → Autostart-appar). "
                              "Ingen blockering har kringgåtts.")
        return report

    # Posten saknas eller pekar fel – registrera om och verifiera igen.
    last = state
    for _ in range(max(1, int(attempts))):
        try:
            settings.set_autostart(True)
        except Exception:
            pass
        last = _autostart_state(settings)
        report.update(blocked=last["blocked"],
                      classification=last["classification"],
                      command=last["command"] or report["command"])
        if _healthy(last):
            report.update(status=AUTOSTART_REPAIRED, healthy=True, repaired=True,
                          message=f"Autostarten lagades och verifierades: {last['command']}.")
            return report
        if last["blocked"]:
            report.update(status=AUTOSTART_BLOCKED,
                          message="Windows blockerar autostarten (Inställningar → Autostart-appar). "
                                  "Ingen blockering har kringgåtts.")
            return report

    report.update(
        status=AUTOSTART_FAILED,
        message=("Autostarten kunde inte verifieras "
                 f"(klass={last['classification'] or 'okänd'}). "
                 "Kontrollera Inställningar → Kontrollera/reparera autostart."),
    )
    return report
