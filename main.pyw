#!/usr/bin/env pythonw
# -*- coding: utf-8 -*-
"""
main.pyw – EmailApp Entry Point (PyQt6)

Version: 5.4 – MALL-WIZARD + SV/EN-UI + GITHUB-UPDATE + DONATION
(tidigare: 5.0 – AUTOSTART v2 + DUBBELKLICK (stale_console + --background))

Nytt i 5.4:
- ✅ MALL-WIZARD (ui/template_wizard): skapa mallar steg för steg
    (TXT/HTML/DOCX, SV + valfritt [en]-block, förhandsgranskning)
- ✅ APPEN PÅ SV/EN (core/i18n): skal, menyer, flikar, wizard,
    uppdatering och donation via tr(); språkbyte i Språk-menyn
- ✅ AUTOUPDATE FRÅN GITHUB RELEASES (core/github_update): tyst
    sökning vid start (max 1/dygn) + manuell sökknapp; mallar, JSON
    och inställningar rörs aldrig (Mallar/ skyddas nu också)
- ✅ DONATION via Ko-fi: ❤️-knapp/dialog, länk i Inställningar
- ✅ core/version.py = enda versionskällan; EMAILAPP_RELAUNCH ger
    ren omstart (låset släpps först) efter språkbyte/uppdatering

Fixar mot v4.8:
- ✅ MUSHJULSSKYDD (ui/wheel_guard v1.0): mushjulet ändrar ALDRIG
    värden i dropdowns/spinnrutor/reglage/radfält – det skrollar
    i stället närmaste skrollområde (sidan). Installeras på
    QApplication direkt efter skapandet (steg 9.6).
- ✅ APP-IKON: QApplication.setWindowIcon (via core/app_icon v1.0)

Fixar mot v4.7:
- ✅ _ensure_pythonw(): om appen startats med python.exe (konsol) på
    Windows startas den OM automatiskt med pythonw.exe (ingen terminal)
    * Sökkedja: bredvid sys.executable → sys.base_prefix → PATH
    * Skyddad mot loop via miljövariabel EMAILAPP_USE_PYTHONW=1
    * Fungerar för dubbelklick, .bat, registry-autostart – allt
    * Hoppas över vid frozen (pyinstaller) och icke-Windows
- ✅ Autostart via registret (Windows Run-nyckeln) skrivs med
    pythonw.exe – se core/settings_manager v24.6 (_find_pythonw + _script_path)
- ✅ Kompletteras av Starta EmailApp.vbs – dubbelklick utan terminal
    även om .pyw-associationen saknas

Fixar mot v4.6:
- ✅ APP-IKON: QApplication.setWindowIcon (via core/app_icon v1.0)
    * Ikonen (icons/app_icon.png) visas på: huvudfönster, taskbar,
      alla dialoger (SendConfirmDialog, inställningar, meddelanden)
    * _safe_show_critical sätter ikonen även på tillfällig QApplication
    * Fallback: saknas ikonfilen ritas en kuvertikon programmatiskt
- ✅ APP_VERSION synkad till app-versionen (5.1.0) – låg tidigare på
  4.6.0 trots att UI visade v5.1

Fixar mot v4.5:
- ✅ Korrupt markdown/inklistringssyntax borttagen
  (__future__, __name__, log.info, settings.save,
   _safe_show_critical, _write_startup_crash_file,
   main_window.show(), main_window.save_geometry())
- ✅ shutdown_logging() anropas i finally
    * core.logger v3.5 är queue-baserad (QueueListener i bakgrundstråd)
    * Utan shutdown_logging() tappas loggposter vid avslut
    * Körs innan EventBus stängs
- ✅ handle_uncaught_exception() använder samma _safe_show_critical-logik
- ✅ Qt-runtime-env sätts före QApplication (ingen ctypes-DPI-hack)

Startsekvens:
 1.  Projektrot/sys.path + Qt-runtime env före QApplication
 2.  Logging setup
 3.  sys.excepthook
 4.  Single instance check
 5.  SettingsManager
 6.  EventBus singleton
 7.  RecoveryManager
 8.  CacheManager
 9.  QApplication
 10. MainWindow
 11. SystemTray
 11.5 main_window.set_tray(tray)
 12. sync_autostart
 13. bus.publish("app.startup")
 14. show/hide beroende på start_minimized
 15. app.exec()
 16. finally: geometri, tray.shutdown, settings.save,
     cache.cleanup, bus.shutdown, shutdown_logging,
     app.quit, instance.release

Viktigt v4.6:
- Ingen ctypes-DPI-hack. Qt6 hanterar DPI själv.
- Detta undviker Windows-varningen/kollisionen med
  SetProcessDpiAwarenessContext() failed: Åtkomst nekad.
- Projektroten läggs i sys.path innan lokala imports.
- Startup-fel loggas alltid och visas i QMessageBox om möjligt.
- Lokala imports för centrala moduler görs i main() så importfel också kan
  fångas, loggas och presenteras tydligt.

FIL: main.pyw
"""

from __future__ import annotations

# stdlib
import logging
import os
import platform
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Any, Optional

# Projektrot måste in i sys.path INNAN lokala imports.
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Direct .pyw launches also go through the shared-runtime startup check.
if __name__ == "__main__" and os.name == "nt" and os.environ.get("MAILOFFER_STARTUP_READY") != "1":
    try:
        launcher = BASE_DIR / "Starta EmailApp.vbs"
        if not launcher.is_file():
            raise FileNotFoundError("Starta EmailApp.vbs saknas. Packa upp hela releasen.")
        subprocess.Popen(
            [str(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'wscript.exe'),
             str(launcher), *sys.argv[1:]],
            cwd=str(BASE_DIR),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
        )
    except Exception as exc:
        # No Qt imports required: pythonw otherwise swallows this failure.
        import ctypes
        message = "Direktstart misslyckades: " + str(exc)
        try:
            folder = BASE_DIR / 'logs'
            folder.mkdir(exist_ok=True)
            from datetime import datetime
            with (folder / 'startup.log').open('a', encoding='utf-16') as stream:
                stream.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | ERROR | {message}\n")
        except OSError:
            pass
        ctypes.windll.user32.MessageBoxW(None, message, "E-postofferten", 0x10)
        raise SystemExit(1)

    raise SystemExit(0)

# Diagnostics must precede third-party imports, especially pythonw import failures.
from core.diagnostics import install as install_diagnostics
_diagnostics = install_diagnostics(BASE_DIR)
_diagnostics.info("STAGE: importing Qt")

# Qt runtime-env måste sättas före QApplication skapas.
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
os.environ.setdefault("QT_SCALE_FACTOR_ROUNDING_POLICY", "PassThrough")

# third-party
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox
from core.diagnostics import install_qt
install_qt()
_diagnostics.info("STAGE: Qt imports complete")

# Tidig logging – denna modul måste finnas för att bootstrap ska kunna logga.
from core.logger import get_logger, setup_logging

APP_NAME = "E-postofferten"
# (v5.4) Versionen bor i core/version.py – enda sanningskällan
# (GitHub-uppdateraren jämför release-taggar mot samma värde).
try:
    from core.version import __version__ as APP_VERSION, BUILD_ID
except Exception:  # pragma: no cover – nödfall om core/version saknas
    APP_VERSION = "1.0.0"
    BUILD_ID = "unknown"
IS_WINDOWS = sys.platform.startswith("win")
IS_MACOS = sys.platform == "darwin"
BACKGROUND_FLAGS = frozenset({"--background", "--minimized", "-background"})
# (#F62) Sonderingsflaggan: autostartens eget kommando får bara skriva bevis
# och avsluta – inget fönster, ingen låsning, ingen andra instans.
AUTOSTART_PROBE_FLAG = "--autostart-probe"
CREATE_NO_WINDOW = 0x08000000
MIN_PYTHON_VERSION = (3, 10)


def setup_qt_runtime() -> None:
    """Runtime-setup före QApplication.

    Qt6 sätter normalt DPI-awareness själv. Vi kör därför inte ctypes-anrop som
    SetProcessDpiAwarenessContext/SetProcessDpiAwareness/SetProcessDPIAware,
    eftersom de kan ge 'Åtkomst nekad' om DPI-context redan är satt.
    """
    # Qt renders directly at the monitor scale (125/150/175%), no forced 96-DPI
    # or Windows bitmap stretching. Preserve explicitly configured overrides.
    if QApplication.instance() is None:
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QGuiApplication
        if os.environ.get('QT_SCALE_FACTOR_ROUNDING_POLICY') == 'PassThrough':
            QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)


def _find_pythonw() -> Optional[str]:
    """Hitta pythonw.exe (Windows – ingen konsol).

    Sökkedjan bor i ``core/relaunch.find_pythonw`` så att omstarten och
    autostarten alltid väljer samma tolk.
    """
    try:
        from core.relaunch import find_pythonw

        return find_pythonw()
    except Exception:
        return None


def _should_start_hidden(background: bool, tray_available: bool) -> bool:
    """Always start in the tray when available; otherwise use taskbar minimization."""
    return bool(tray_available)


def _consume_background_flag(argv: list) -> bool:
    """Ta bort --background/--minimized från argv (Qt ska inte se dem)."""
    background = False
    kept = [argv[0]] if argv else [""]
    for arg in argv[1:]:
        if arg in BACKGROUND_FLAGS:
            background = True
        else:
            kept.append(arg)
    argv[:] = kept
    return background


def _consume_probe_flag(argv: list) -> bool:
    """(#F62) Ta bort --autostart-probe från argv och säg om den fanns."""
    found = False
    if not argv:
        return False
    kept = [argv[0]]
    for arg in argv[1:]:
        if arg == AUTOSTART_PROBE_FLAG:
            found = True
        else:
            kept.append(arg)
    argv[:] = kept
    return found


def _ensure_pythonw() -> None:
    """(v5.0) Starta om med pythonw.exe om appen körs med konsol.

    Om appen startats med python.exe (t.ex. via .bat, fel association
    eller registry-start med fel tolk) startas den OM med pythonw.exe
    så att INGEN terminal syns. Skyddad mot loopar via
    miljövariabeln EMAILAPP_USE_PYTHONW=1.

    Hoppas över: icke-Windows, pythonw redan aktiv, frozen (pyinstaller),
    eller när ingen pythonw.exe hittas (då körs appen ändå).
    """
    if not IS_WINDOWS:
        return
    if getattr(sys, "frozen", False):
        return
    try:
        exe_name = Path(sys.executable).name.lower()
    except Exception:
        return
    if exe_name == "pythonw.exe":
        return
    if os.environ.get("EMAILAPP_USE_PYTHONW") == "1":
        return

    pythonw = _find_pythonw()
    if not pythonw:
        return

    script = Path(__file__).resolve()
    os.environ["EMAILAPP_USE_PYTHONW"] = "1"
    try:
        kwargs: dict = {
            "cwd": str(script.parent),
            "close_fds": True,
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = CREATE_NO_WINDOW
        extra = list(sys.argv[1:])
        subprocess.Popen([pythonw, str(script), *extra], **kwargs)
        sys.exit(0)
    except Exception:
        # Kan inte starta om – kör vidare med konsol ändå
        try:
            os.environ.pop("EMAILAPP_USE_PYTHONW", None)
        except Exception:
            pass
        return


def _python_supported(version_info: Any = None) -> bool:
    """True om tolken uppfyller minimikravet (Python 3.10+)."""
    info = version_info or sys.version_info
    try:
        return tuple(info[:2]) >= MIN_PYTHON_VERSION
    except Exception:
        return False


def _safe_show_critical(title: str, message: str) -> None:
    """Visa kritiskt fel i QMessageBox om Qt finns; annars skriv till stderr."""
    try:
        app = QApplication.instance()
        temp_app: Optional[QApplication] = None
        if app is None:
            temp_app = QApplication(sys.argv)
            app = temp_app
        from ui.screen_fit import install_screen_fit
        install_screen_fit(app)
        # (v4.7) App-ikonen även på kritiska dialoger
        try:
            from core.app_icon import set_app_icon

            set_app_icon(app)
        except Exception:
            pass
        QMessageBox.critical(None, title, message)
        if temp_app is not None:
            temp_app.quit()
    except Exception:
        try:
            sys.stderr.write(f"{title}\n{message}\n")
        except Exception:
            pass


def handle_uncaught_exception(
    exc_type: type,
    exc_value: BaseException,
    exc_traceback: object,
) -> None:
    """Fångar ohanterade exceptions, loggar och visar Qt-dialog."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    try:
        log = get_logger(__name__)
        log.critical(
            "Uncaught exception",
            exc_info=(exc_type, exc_value, exc_traceback),
        )
    except Exception:
        pass

    log_file = BASE_DIR / "logs" / "app.log"
    message = (
        f"{APP_NAME} har stött på ett oväntat fel:\n\n"
        f"{exc_value}\n\n"
        f"Se loggen:\n{log_file}"
    )

    app = QApplication.instance()
    if app is None:
        _safe_show_critical("Kritiskt fel", message)
        return

    def show_dialog() -> None:
        try:
            QMessageBox.critical(app.activeWindow(), "Kritiskt fel", message)
        except Exception:
            pass

    QTimer.singleShot(0, show_dialog)


def save_window_geometry(
    settings: Any, main_window: Any, log: logging.Logger
) -> None:
    """Spara fönstergeometri till settings."""
    try:
        if hasattr(main_window, "save_geometry"):
            main_window.save_geometry()
            log.debug("Geometri sparad via main_window.save_geometry().")
            return
    except Exception as exc:
        log.debug("save_geometry() misslyckades: %s", exc)

    try:
        if hasattr(main_window, "geometry"):
            is_min = bool(
                hasattr(main_window, "isMinimized") and main_window.isMinimized()
            )
            is_max = bool(
                hasattr(main_window, "isMaximized") and main_window.isMaximized()
            )
            geo = (
                main_window.normalGeometry()
                if (is_min or is_max) and hasattr(main_window, "normalGeometry")
                else main_window.geometry()
            )
            w, h, x, y = geo.width(), geo.height(), geo.x(), geo.y()
            if w >= 320 and h >= 220 and abs(x) < 16000 and abs(y) < 16000:
                geometry_str = f"{w}x{h}{x:+d}{y:+d}"
                settings.set("window_geometry", geometry_str)
                log.debug("Geometri sparad via geometry(): %s", geometry_str)
    except Exception as exc:
        log.debug("Kunde inte spara geometri via fallback: %s", exc)


def _setup_app_logging(log_dir: Path) -> bool:
    """An unwritable app log folder is a visible startup failure, not a reroute."""
    try:
        setup_logging(log_dir, level="INFO", debug=False)
        return True
    except OSError as exc:
        _safe_show_critical("Loggningen kunde inte starta", str(exc))
        return False


def _write_startup_crash_file(exc: BaseException) -> None:
    """Sista skyddsnät för pythonw/tyst krasch: skriv crash-fil."""
    try:
        crash_path = BASE_DIR / "logs" / "startup.log"
        crash_path.parent.mkdir(parents=True, exist_ok=True)
        with crash_path.open("a", encoding="utf-16" if os.name == "nt" else "utf-8") as crash_stream:
            crash_stream.write(
            __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " | ERROR | Startup crash\n"
            f"Python: {sys.version}\n"
            f"Platform: {platform.platform()}\n"
            f"Error: {exc}\n\n"
            f"{traceback.format_exc()}\n"
            )
    except Exception:
        pass


def _install_python_addons_with_progress(app: QApplication) -> None:
    """Visa progressbar och installera/uppdatera saknade tillägg."""
    try:
        from core.dep_check import install_needed, needed_packages
    except Exception:
        return
    todo = needed_packages(True)
    if not todo:
        return
    try:
        from PyQt6.QtWidgets import QProgressDialog
        from PyQt6.QtCore import Qt
    except Exception:
        install_needed(True, None)
        return

    dialog = QProgressDialog(
        "Kontrollerar Python-tillägg…", None, 0, max(1, len(todo)), None
    )
    dialog.setWindowTitle("E-postofferten – tillägg")
    dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
    dialog.setMinimumDuration(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    dialog.setCancelButton(None)
    dialog.setValue(0)
    dialog.show()
    app.processEvents()

    def on_progress(current: int, total: int, message: str) -> None:
        try:
            dialog.setMaximum(max(1, total))
            dialog.setLabelText(message)
            dialog.setValue(min(current, total))
            app.processEvents()
        except Exception:
            pass

    try:
        summary = install_needed(True, on_progress)
    finally:
        try:
            dialog.close()
        except Exception:
            pass
    failed = summary.get("failed") or []
    if failed:
        QMessageBox.warning(
            None,
            "Tillägg",
            "Kunde inte installera:\n" + "\n".join(failed),
        )


def main() -> None:
    """Tunn bootstrapper – ingen affärslogik."""
    # (v4.8/v5.0) Först av allt: garantera pythonw (ingen terminal) på Windows
    _ensure_pythonw()
    # Python itself is managed by the user or IT, never by the app.
    if not _python_supported():
        _safe_show_critical(
            APP_NAME,
            "E-postofferten kräver befintlig Python 3.10 eller nyare.\n\n"
            "Appen installerar eller uppgraderar inte Python. "
            "Välj en lämplig systeminstallation eller kontakta IT.",
        )
        return
    background_start = _consume_background_flag(sys.argv)

    setup_qt_runtime()

    # Initiera logging så tidigt som möjligt.
    log_dir = BASE_DIR / "logs"
    if not _setup_app_logging(log_dir):
        raise SystemExit(1)
    log = get_logger(__name__)

    log.info(
        "🚀 %s v%s startar på %s",
        APP_NAME, APP_VERSION, platform.platform(),
    )
    # (#F62) Autostartens eget kommando har startat appen med --autostart-probe:
    # skriv kvittot och avsluta direkt. Det är detta kvitto "Testa autostart"
    # i Inställningar väntar på – hela kedjan OS-post → VBS → Python → appen
    # är därmed bevisad, inte bara förmodad.
    if _consume_probe_flag(sys.argv):
        try:
            from core import autostart_probe

            written = autostart_probe.write_probe(
                BASE_DIR,
                build_id=BUILD_ID,
                command=" ".join(sys.argv),
                args=sys.argv,
            )
            log.info(
                "AUTOSTART-PROBE: kvitto %s, bygg %s, tolk %s",
                "skrivet" if written else "KUNDE INTE SKRIVAS",
                BUILD_ID,
                sys.executable,
            )
        except Exception:
            log.exception("AUTOSTART-PROBE misslyckades")
        return

    def combined_exception_hook(kind, value, tb):
        _diagnostics.critical("Unhandled exception after logger setup", exc_info=(kind, value, tb))
        handle_uncaught_exception(kind, value, tb)
    sys.excepthook = combined_exception_hook

    acquired = False
    instance: Optional[Any] = None
    app: Optional[QApplication] = None
    settings: Optional[Any] = None
    tray: Optional[Any] = None
    cache: Optional[Any] = None
    main_window: Optional[Any] = None
    event_bus: Optional[Any] = None
    exit_code = 0

    try:
        # Importera projektmoduler här så även importfel kan fångas i bootstrap.
        from core.cache_manager import CacheManager
        from core.event_bus import bus
        from core.recovery_manager import init_recovery_manager
        from core.settings_manager import SettingsManager
        from core.single_instance import ensure_single_instance
        from ui.main_window import MainWindow
        from ui.tray import SystemTray

        event_bus = bus

        # Single instance
        acquired, instance = ensure_single_instance(APP_NAME)
        if not acquired:
            log.info(
                "En annan instans kör – avslutar extra start (bakgrund=%s).", background_start
            )
            if instance is not None and not background_start:
                try:
                    instance.focus_existing()
                except Exception:
                    log.debug(
                        "focus_existing misslyckades", exc_info=True
                    )
            return

        # Settings
        settings = SettingsManager(BASE_DIR)
        # (v5.4) Sätt UI-språket (sv/en) så tidigt att även eventuella
        # startdialoger använder rätt språk (MainWindow sätter det igen).
        try:
            from core.i18n import set_language as _set_ui_language

            _set_ui_language(
                settings.get_ui_language()
                if hasattr(settings, "get_ui_language")
                else settings.get("language", "sv")
            )
        except Exception:
            log.debug("i18n-språkinit hoppades över", exc_info=True)
        try:
            from core.user_backup import backup_address_lists, backup_settings

            backup_address_lists(BASE_DIR)
            backup_settings(BASE_DIR)
        except Exception:
            log.debug("Adresslist-backup hoppades över", exc_info=True)
        try:
            from core.tb_bridge import register_thunderbird_host

            register_thunderbird_host(BASE_DIR)
        except Exception:
            log.debug("Thunderbird-koppling hoppades över", exc_info=True)
        log.debug(
            "Settings laddade: %s",
            getattr(settings, "settings_file_path", "?"),
        )

        # Re-konfigurera logging efter laddade settings för korrekt nivå/debug.
        try:
            setup_logging(
                log_dir,
                level=str(settings.get("log_level", "INFO")),
                debug=bool(settings.get("debug_logging", False)),
            )
            log = get_logger(__name__)
            log.debug("Logging omkonfigurerad från settings.")
        except Exception:
            log.warning(
                "Kunde inte omkonfigurera logging från settings",
                exc_info=True,
            )

        # (#F62) Hjärtpuls + kvittens av en beställd omstart. Pulsen är det
        # som bevisar för övervakaren (tools/relaunch_watch.py) att appen är
        # tillbaka; kvittot säger i klartext om den bygg som ligger på disk
        # efter uppdateringen verkligen körs nu.
        try:
            from core import relaunch as relaunch_mod

            relaunch_mod.write_heartbeat(BASE_DIR, build_id=BUILD_ID, source="start")
            verdict = relaunch_mod.verify_pending_relaunch(BASE_DIR, BUILD_ID)
            if verdict.get("pending"):
                if verdict.get("verified"):
                    log.info("✅ %s", verdict.get("message"))
                    relaunch_mod.append_startup_log(BASE_DIR, "RELAUNCH OK: " + str(verdict.get("message")))
                else:
                    log.error("❌ %s", verdict.get("message"))
                    relaunch_mod.append_startup_log(BASE_DIR, "RELAUNCH FEL: " + str(verdict.get("message")))
                    _diagnostics.error("Relaunch verification failed: %s", verdict.get("message"))
        except Exception:
            log.debug("Omstartskvittens kunde inte hanteras", exc_info=True)

        # Recovery
        recovery = init_recovery_manager(event_bus)
        log.debug("RecoveryManager initierad.")

        # Cache
        cache = CacheManager(
            base_dir=BASE_DIR,
            mode=settings.get("mode", "prod"),
            smart_cache=settings.get("smart_cache", True),
        )
        log.debug("CacheManager initierad: %s", cache)

        # QApplication – exakt fraktionell HiDPI-skalning (125 %, 150 %, 175 %,
        # 200 %, 300 %) utan mellanskalningsoskärpa samt skarp typsnitts-hinting.
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QFont, QGuiApplication
        from core.app_icon import set_windows_app_id
        set_windows_app_id()
        if QApplication.instance() is None:
            try:
                QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
                    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
                )
            except Exception:
                pass
        app = QApplication.instance() or QApplication(sys.argv)
        try:
            base_font = app.font()
            base_font.setStyleStrategy(
                QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.PreferQuality
            )
            base_font.setHintingPreference(
                QFont.HintingPreference.PreferFullHinting
                if IS_WINDOWS
                else QFont.HintingPreference.PreferVerticalHinting
            )
            app.setFont(base_font)
        except Exception:
            pass
        app.setApplicationName(APP_NAME)
        app.setApplicationVersion(APP_VERSION)
        app.setQuitOnLastWindowClosed(False)
        from ui.screen_fit import install_screen_fit
        install_screen_fit(app)

        # Saknade/för gamla Python-tillägg – progressbar, sedan vidare
        try:
            _install_python_addons_with_progress(app)
        except Exception:
            log.debug("Tilläggsinstallation hoppades över", exc_info=True)

        # (v4.7) App-ikonen – ärvs av huvudfönster, dialoger och taskbar
        try:
            from core.app_icon import set_app_icon

            if set_app_icon(app):
                log.debug("App-ikon satt (QApplication.setWindowIcon).")
        except Exception:
            log.debug("Kunde inte sätta app-ikonen", exc_info=True)

        # (v5.7) Självläkning – appen lagar sin egen miljö innan fönstret
        # visas: kataloger, inställningsfil, loggar, uppdateringscache.
        # Tyst, idempotent och kastar aldrig vidare fel.
        try:
            from core.self_heal import self_check

            heal_report = self_check(
                BASE_DIR,
                defaults=dict(getattr(settings, "_data", {}) or {}),
                log=lambda text: log.info(text),
            )
            if heal_report.repaired:
                log.info("Självläkning: %s", "; ".join(heal_report.repaired))
            if heal_report.problems:
                log.warning("Självkontroll: %s", "; ".join(heal_report.problems))
        except Exception:
            log.debug("Självläkning hoppades över", exc_info=True)

        # (v4.9) Muskjulsskydd – mushjulet skrollar sidan, ändrar
        # aldrig fältvärden (dropdowns, spinnrutor, reglage, radfält)
        try:
            from ui.wheel_guard import install_wheel_guard

            if install_wheel_guard(app):
                log.debug("Muskjulsskydd installerat.")
        except Exception:
            log.debug("Kunde inte installera muskjulsskydd", exc_info=True)

        # Skärmpassning: varje dialog/flik anpassas till skärmens storlek.
        # Små skärmar får skrollbara ytor med fästa knapprader, stora får
        # luftigare fönster. Följer även med när skärmen/DPI:t ändras.
        try:
            from ui.screen_fit import install_screen_fit

            if install_screen_fit(app) is not None:
                log.debug("Skärmpassning installerad.")
        except Exception:
            log.debug("Kunde inte installera skärmpassning", exc_info=True)

        # MainWindow
        main_window = MainWindow(settings, event_bus, recovery)
        from core.app_icon import get_app_icon
        main_window.setWindowIcon(get_app_icon())
        from core.window_focus import install_focus_handler
        install_focus_handler(main_window)
        log.debug("MainWindow initierad.")

        # SystemTray
        tray = SystemTray(app, settings, event_bus, main_window)
        tray.setup()
        log.debug("SystemTray setup klar.")

        # Koppla tray till MainWindow
        if hasattr(main_window, "set_tray"):
            main_window.set_tray(tray)
            log.debug("main_window.set_tray() anropad.")

        # Apply requested login startup once; later user opt-outs are respected.
        try:
            from core.desktop_startup import ensure_autostart, repair_requested_autostart
            autostart_ok = repair_requested_autostart(settings)
            # (2026102412) Verifiera att posten faktiskt startar appen – en
            # uppdatering kan lämna en post som pekar på en fil som inte
            # längre finns. Repareras här, varje start, utan att kringgå
            # Windows egna blockeringar.
            health = ensure_autostart(settings)
            info = settings.get_autostart_info()
            autostart_ok = bool(autostart_ok and health.get("healthy"))
            log.info("Autostart: status=%s ok=%s wanted=%s klass=%s blocked=%s command=%s",
                     health.get("status"), autostart_ok, info.get('wanted'),
                     info.get('classification'), info.get('os_blocked'), info.get('command'))
            if health.get("status") in ("repaired", "ok", "off", "blocked"):
                log.info("Autostart: %s", health.get("message"))
            else:
                log.warning("Autostart: %s", health.get("message"))
            if not autostart_ok and health.get("status") != "off":
                log.warning("Autostart kunde inte aktiveras/verifieras. Kontrollera Inställningar → "
                            "Kontrollera/reparera autostart och Windows Autostart-appar. "
                            "Ingen OS-blockering har kringgåtts.")
                main_window.statusBar().showMessage(
                    "Autostart ej verifierad – se Inställningar och logs/app.log.")
        except Exception:
            log.exception("Autostartkontroll misslyckades")

        # Startkedjan kontrolleras varje start: minst en väg måste fungera,
        # annars kan varken uppdateringens omstart eller autostarten lyckas.
        try:
            from core import relaunch as _relaunch_check
            _relaunch_check.log_launch_chain(
                BASE_DIR, log, reason="start",
                pythonw=_find_pythonw() if IS_WINDOWS else None,
            )
        except Exception:
            log.exception("Startkedjekontroll misslyckades")

        # Startup event
        try:
            event_bus.publish(
                "app.startup",
                {
                    "version": APP_VERSION,
                    "mode": settings.get("mode", "prod"),
                },
            )
        except Exception:
            log.debug("Kunde inte publicera app.startup", exc_info=True)

        # Always minimized, independent of old settings or launch arguments.
        tray_icon = getattr(tray, "_tray", None)
        tray_available = bool(tray_icon is not None and tray_icon.isVisible())
        if _should_start_hidden(background_start, tray_available):
            main_window.hide()
            log.debug(
                "Startar minimerat (background=%s, start_minimized=%s).",
                background_start,
                settings.get("start_minimized", True),
            )
        else:
            main_window.showMinimized()
            log.info("Startar minimerad i aktivitetsfältet eftersom systembrickan saknas.")

        log.info("Bygg=%s | Python=%s | bakgrund=%s | bricka=%s", BUILD_ID, sys.executable, background_start, tray_available)
        log.info(
            "✅ %s v%s redo – enter app.exec().", APP_NAME, APP_VERSION
        )
        _diagnostics.info("STAGE: entering Qt event loop; visible=%s", main_window.isVisible())
        exit_code = app.exec()
        _diagnostics.info("STAGE: Qt event loop exited code=%s", exit_code)

    except Exception as exc:
        _diagnostics.exception("STARTUP FAILED")
        _write_startup_crash_file(exc)
        log.exception("Kritiskt fel vid uppstart av %s.", APP_NAME)
        _safe_show_critical(
            "Startfel",
            f"{APP_NAME} kunde inte starta:\n\n{exc}\n\n"
            f"Se loggar:\n{BASE_DIR / 'logs'}",
        )
        exit_code = 1

    finally:
        try:
            log.info("🛑 %s stängs ner…", APP_NAME)
        except Exception:
            pass

        if settings is not None and main_window is not None:
            try:
                save_window_geometry(settings, main_window, log)
            except Exception as exc:
                log.debug("Geometri kunde inte sparas: %s", exc)

        if main_window is not None:
            cleanup_focus = getattr(main_window, '_cleanup_focus_signal', None)
            if cleanup_focus is not None:
                try:
                    cleanup_focus()
                except Exception:
                    _diagnostics.exception('Could not close focus event')
        try:
            from core.diagnostics import stop_background_collection
            stop_background_collection()
        except Exception:
            _diagnostics.exception('Could not stop background log collection')

        if tray is not None:
            try:
                tray.shutdown()
                log.debug("SystemTray stoppad.")
            except Exception as exc:
                log.exception("tray.shutdown() fel")

        if event_bus is not None:
            try:
                event_bus.publish("app.shutdown", {"reason": "exit"})
            except Exception:
                pass

        if settings is not None:
            try:
                settings.save()
                log.debug("Inställningar sparade.")
            except Exception as exc:
                log.error("Kunde inte spara inställningar: %s", exc)

        if cache is not None:
            try:
                # Daily smart cleanup owns bytecode eviction; do not bypass
                # its age filter with a full sweep at every shutdown.
                cache.clear_temp_files()
                log.debug("Registrerade temporära filer rensade.")
            except Exception as exc:
                log.exception("cache.clear_temp_files() fel")

        if event_bus is not None:
            try:
                event_bus.shutdown()
                log.debug("EventBus stoppad.")
            except Exception as exc:
                log.exception("bus.shutdown() fel")

        # (v4.6) Töm logg-kön – annars tappas poster vid avslut
        try:
            from core.logger import shutdown_logging
            shutdown_logging()
        except Exception:
            pass

        if app is not None:
            try:
                app.quit()
            except Exception:
                pass

        if instance is not None:
            try:
                instance.release()
                log.debug("Single instance lock frigjord.")
            except Exception as exc:
                log.debug("instance.release() fel: %s", exc)

        # (v5.4) Omstart begärd inifrån appen (språkbyte eller
        # GitHub-uppdatering): starta ersättaren FÖRST NU, när
        # single-instance-låset ovan är släppt och allt är sparat.
        if os.environ.pop("EMAILAPP_RELAUNCH", "") == "1":
            background_relaunch = os.environ.pop("EMAILAPP_RELAUNCH_BACKGROUND", "0") == "1"
            try:
                from core import relaunch as relaunch_mod

                pythonw = _find_pythonw() if IS_WINDOWS else None
                # Skriv startkedjan före varje omstart: syns i startup.log om
                # uppdateringen lämnar appen utan fungerande startväg.
                relaunch_mod.log_launch_chain(
                    BASE_DIR, log, reason="omstart", pythonw=pythonw
                )
                ok, command, relaunch_errors = relaunch_mod.spawn_replacement(
                    BASE_DIR,
                    pythonw=pythonw,
                    background=background_relaunch,
                    executable=sys.executable,
                )
                if ok:
                    log.info("Omstart: ny instans startad via %s", " ".join(command))
                    relaunch_mod.append_startup_log(
                        BASE_DIR, "RELAUNCH: ny instans startad via " + " ".join(command)
                    )
                else:
                    log.error("Omstart misslyckades – alla startvägar föll: %s", " | ".join(relaunch_errors))
                    relaunch_mod.append_startup_log(
                        BASE_DIR, "RELAUNCH MISSLYCKADES: " + " | ".join(relaunch_errors)
                    )
                    relaunch_mod.notify_user(
                        APP_NAME,
                        "Appen kunde inte startas om automatiskt.\n\n"
                        "Starta E-postofferten igen från Starta EmailApp.vbs.\n"
                        "Teknisk information finns i logs\\startup.log.",
                    )
                # Övervakaren är sista reserven: den väntar på att den här
                # processen dör, ger ersättaren tid att pulsa och startar
                # appen själv om ingen hjärtpuls kommer. Utan den kan en
                # misslyckad omstart lämna användaren utan program.
                if not relaunch_mod.start_watchdog(
                    BASE_DIR, pythonw=pythonw, wait_pid=os.getpid()
                ):
                    log.warning("Omstartens övervakare kunde inte startas")
            except Exception:
                _diagnostics.exception("Kunde inte starta om appen")

        _diagnostics.info("STAGE: shutdown complete exit_code=%s", exit_code)
        try:
            log.info("✅ %s avslutad.", APP_NAME)
        except Exception:
            pass

    if exit_code:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
