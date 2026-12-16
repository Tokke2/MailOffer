#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ui/main_window.py – Huvudfönster för EmailApp (PyQt6)

Version: 5.8 – TEMA-KNAPP + TYDLIGARE ÖPPNA I HISTORIK

ÄNDRINGAR mot v5.7:
- ✅ Tema-knapp 🌙/☀️ i verktygsraden (ett klick, StyleEngine.toggle)
- ✅ Historik: egen knapp «✏️ Öppna / skicka om», hint och tooltip
  (dubbelklick och högerklick finns kvar)

Version: 5.7 – VIN ENDAST I ENGELSKT MAIL (EN-mottagare)

ÄNDRINGAR mot v5.6:
- ✅ VIN-fält (::vin::) syns BARA när minst en mottagare är [EN]
- ✅ VIN skickas BARA i den engelska versionen (aldrig till SV)
- ✅ Tom VIN → raden utelämnas (ingen tom "VIN:"-rad)

ÄNDRINGAR mot v5.5:
- ✅ Efter formulärrensning (skickat mail) återställs dropdown-
    placeholders (::ruta:: = glastyp) till FÖRSTA alternativet:
    "Vindruta" – dropdownen finns kvar och är förinställd, men
    användaren kan alltid välja i menyn
    * _reset_form_after_send(): efter tömning sätts varje fält vars
      nyckel finns i PLACEHOLDER_DROPDOWNS till options[0]
    * Spara: settings "replacements_values" = {"ruta": "Vindruta"}
      → förinställningen gäller även när man byter mall
    * Övriga fält (modell/reg/kommentar/…) töms som förut

ÄNDRINGAR mot v5.4:
- ✅ MUSHJULSSKYDD installeras även från MainWindow (idempotent –
    installeras normalt av main.pyw steg 9.6 via ui/wheel_guard v1.0):
    mushjulet över dropdowns/spinnrutor/reglage/radfält skrollar
    närmaste skrollområde i stället för att ändra värdet

ÄNDRINGAR mot v5.3:
- ✅ "Inkludera engelsk version"-checkboxen BORTTAGEN (steg 1 + 
    inställningsfliken) – språket styrs helt per mottagare
- ✅ include_english härleds automatiskt i _gather_send_params:
    om någon mottagare (To ELLER Bcc) är märkt EN → engelsk version
    skickas till EN-mottagarna, alltid
- ✅ Ersatt med info-text i steg 1: "🌐 Språk per mottagare: EN får
    engelsk version, SV får svensk – skickas automatiskt"
- ✅ Placeholder-labels alltid svenska (_PH_SV)
- ✅ _on_en_toggle borttagen · historik-återställning hoppar över
    engelsk-knappen (mottagarnas språktaggar styr) · inställningen
    include_english lämnas som legacy (oanvänd)

ÄNDRINGAR mot v5.2:
- ✅ Kontakter kan ha eget språk (contacts_ui v4.4: fältet language)
    * Redigera kontakt → "🌐 Språk": 🇸🇪 Svenska / 🇬🇧 Engelska
    * Kontaktfliken visar språkkolumn (🇸🇪 SV / 🇬🇧 EN) + sortering
- ✅ När en kontakt läggs till i To/Bcc (adressboken eller
    kontaktfliken) märks den automatiskt med kontaktens språk
    * _contact_lang(email) slår upp språket i ContactStore
    * Används i _address_book_add_callback, _contacts_tab_add_to och
      fallback-adressboken – _add_recipient(..., lang=...)
    * Handinmatade mottagare får språk från dropdownen (som förut)

ÄNDRINGAR mot v5.1:
- ✅ SPRÅK PER MOTTAGARE i steg ③ (Mottagare):
    * "🌐 Språk för nya mottagare"-dropdown (SV/EN) – alla nya
      mottagare märks med valt språk
    * Varje mottagare visas med tagg: "namn@example.se [SV]" / [EN]
    * Högerklick på mottagare → "🇸🇪 Sätt svenska / 🇬🇧 Sätt engelska"
    * Dubbelklick på en mottagare växlar språk snabbt
    * _gather_send_params() skickar recipients_to_lang/bcc_lang
      → email_sender v3.9 skickar SV-gruppen svensk version och
      EN-gruppen engelsk version (även när "Inkludera engelsk
      version" är ikryssad – SV får ALDRIG engelsk)
    * Engelska av → alla får svensk version (som förut)
- ✅ SendConfirmDialog (dialogs v4.8) visar "🌐 Språk: SV n · EN n"
    + varning om EN-markerade finns men engelska är av
- ✅ Historiken sparar språktaggarna (to_lang/bcc_lang) och återställer
    dem vid "Öppna för redigering / Skicka om"

ÄNDRINGAR mot v5.0:
- ✅ STANDARDMALL: ny inställning "default_template" (settings v24.5)
    * Inställningar → ny grupp "📝 Standardmall": dropdown med alla
      mallar i Mallar/ + "(ingen – senast valda)"
    * Vid start väljs standardmallen automatiskt (om satt och finns);
      annars första mallen som förut
    * Manuella val i dropdown-menyn på Skicka-fliken VINNER alltid –
      standardmallen gäller tills användaren byter eller appen
      startas om
    * När standardmallen sparas i inställningarna appliceras den direkt
    * "🔄 Uppdatera mallista"-knapp + kombo uppdateras vid "Läs om"
    * _scan_tpls(): vid omskanning behålls användarens val om mallen
      fortfarande finns (byter inte tillbaka till första mallen)

ÄNDRINGAR mot v4.9:
- ✅ LÄSKVITTO: checkbox i SendConfirmDialog (dialogs v4.7)
    * _gather_send_params() inkluderar request_receipts (settings v24.4)
    * _confirm_send() hämtar dialogens result_params() efter bekräftelse
      → request_receipts skickas till send_email() (email_sender v3.8)
- ✅ LEVERANSBARHETS-GUIDE: ny inställningsgrupp
    * _build_settings_group_deliverability() – checkbox (standard för
      kvitton) + knapp "📖 Leveransbarhets-guide"
    * _open_deliverability_guide() → DeliverabilityGuideDialog
    * Guide: SPF/DKIM/DMARC (WebSupport), SMTP, innehållstips,
      Thunderbird-träning, kvitton
- ✅ ANTISPAM-MALL: Mallar/Offertförfrågan – anti-spam.txt (ren signatur,
    rak ämnesrad, [en]-block behålls)

Fixar mot v4.8:
- ✅ STANDARD-TO (spec): settings "default_to" – fasta To-adresser
    som alltid fylls i vid start och efter formulärrensning
    * Inställningar → Sökvägar → "Standard-To (kommaseparerat)"
    * _load_default_recipients() (ny) laddar To + Bcc + arkivkopia
    * _load_default_bcc() finns kvar som alias
- ✅ DUBBELKLICK på historikrad → "Öppna för redigering / Skicka om"
    (samma som högerklicksmenyn, v4.9)
- ✅ RENSNING sker INNAN "✅ Klart"-dialogen visas – när användaren
    stänger dialogen är alla fält redan tomma (v4.9)
- ✅ Standard-To sparas/valideras som lista (settings v24.3)

Bevarat från v4.8:
- ✅ ARKIVKOPIA: "archive_copy_email" – fast e-postadress som alltid
    får kopia (dold Bcc) på varje skickat mail
    * Inställningar → SMTP → "Arkivkopia (alltid kopia)"
    * _load_default_bcc() laddar tillbaka den efter formulärrensning
    * SendWorker._resolve_default_bcc() + _default_bcc_with_archive()
      inkluderar den (deduplicerat, case-insensitivt)
- ✅ ÖPPNA FRÅN HISTORIK (spec): högerklick på historikpost →
    "✏️ Öppna för redigering / Skicka om"
    * Återställer mall, ämne, brödtext, platshållarvärden, mottagare,
      fritext, engelska + bilagor (via sparade sökvägar)
    * Historikposter sparar nu extra data (template_name, body,
      free_text, replacements, include_english, attachment_paths)
    * Tydlig status om mall/bilagor saknas
- ✅ RENSNING: _reset_form_after_send() tömmer även ämnesraden,
    duck-typad (kraschar aldrig), visar status
- ✅ _load_default_bcc(): bus-guard (kraschar ej utan EventBus)

Bevarat från v4.6:

Flöde:
  ① Mall
  ② Bilagor/Bilder
  ③ Mottagare
  ④ Skicka mail

Fixar mot v4.5:
- ✅ Korrupt markdown/inklistringssyntax borttagen
  (__future__, __all__, _PROJECT_ROOT, _PH_SV/_PH_EN/_PH_PATTERN,
   _EMAIL_RE, _IMAGE_SUFFIXES, _PLACEHOLDER_VALUE_EN,
   _NO_TRANSLATE_PLACEHOLDERS, alla _-metoder, path.name, path.read_text,
   re.search, match.group, dialog.show, self.select_tab,
   self.settings.save, datetime.datetime.now, subprocess.run,
   self._contact_store.save, item.data, mailto.group, angle.group,
   bracket.group, plain.group, path.is_file, QMessageBox.StandardButton.No,
   namn@example.se, <title>, <body, <br, </p, <[^>]+>,
   "Bekräfta & skicka", "Drag & drop", "Bilder & bifogade filer",
   "SMTP & Avsändare", "UI & Beteende", "Loggning & drift",
   ui.tab_visibility_changed)
- ✅ BUGG: EventBus-prenumeration med lambdas (GC:as av weakrefs)
    * mail.sent / mail.failed / ui.theme_changed / module.disabled
      nådde ALDRIG fönstret
    * Nu: bundna metoder _on_mail_sent/_on_mail_failed/
      _on_theme_changed/_on_module_disabled
- ✅ BUGG: QClipboard användes men importerades inte
    * _copy_history_recipients kraschade med NameError
- ✅ BUGG: SendWorker skickade bildinställningar till send_email()
    * preserve_image_dimensions/image_jpeg_quality m.fl. – dessa finns
      nu i core/email_sender.py v3.7 (annars TypeError)
- ✅ SNABBARE: debounce av placeholder-omskapning
    * _on_editor_changed triggade _rebuild_ph vid VARJE tangenttryckning
    * Nu: QTimer 220 ms – endast när användaren pausar
- ✅ _save_tpl: .docx-mallar sparas via create_template (ej rå text)
- ✅ _set_theme applicerar temat + publicerar ui.theme_changed

Viktiga regler som uppfylls här:
- Ingen CC i UI eller sändflöde
- Bilagesteget stödjer drag and drop
- Adressboken stängs inte när användaren trycker på "Lägg till"
- Inställningsfliken visar en redigerbar sammanställning av settings
- Historik har högerklick för att visa mottagare
- QThread + pyqtSignal används för sändning
- Förhandsgranskning och skickat mail följer samma ordning
- Fritext ska ligga ovan signaturen (rendering i core.email_sender)
- Kontakter-fliken laddar om adressboken när fliken öppnas

FIL: ui/main_window.py
"""

from __future__ import annotations

# stdlib
import datetime
import inspect
import json
import logging
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


def theme_button_caption(resolved_mode: str) -> Tuple[str, str]:
    """Knapptext + tooltip för tema-knappen (🌙/☀️).

    Visar det läge man byter TILL: mörkt ger ☀️ Ljust, ljust ger 🌙 Mörkt.
    """
    mode = str(resolved_mode or "").strip().lower()
    if mode == "dark":
        return ("☀️ Ljust", "Byt till ljust tema")
    return ("🌙 Mörkt", "Byt till mörkt tema")


def history_selected_row(current_row: int, n_rows: int) -> int:
    """Returnerar giltigt radindex, annars -1."""
    try:
        row = int(current_row)
        total = int(n_rows)
    except (TypeError, ValueError):
        return -1
    if 0 <= row < total:
        return row
    return -1


def history_open_feedback(
    tpl_loaded: bool,
    tpl_name: str,
    missing_attachments: int,
) -> Tuple[str, str]:
    """Statusrad efter öppna-från-historik: (meddelande, stil)."""
    parts: List[str] = []
    name = str(tpl_name or "").strip()
    if not tpl_loaded and name:
        parts.append(f"⚠️ Mallen '{name}' saknas")
    try:
        missing = int(missing_attachments or 0)
    except (TypeError, ValueError):
        missing = 0
    if missing:
        parts.append(f"{missing} bilaga(or) saknas")
    if parts:
        return (" · ".join(parts), "warning")
    return ("✏️ Öppnad från historik – granska och skicka om", "info")


# Lägg projektroten först i importvägen innan lokala imports.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# third-party
from PyQt6.QtCore import (
    QEvent,
    QPoint,
    Qt,
    QThread,
    QTimer,
    QUrl,
    QStringListModel,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import (
    QAction,
    QClipboard,
    QDesktopServices,
    QFont,
    QColor,
    QIcon,
    QPixmap,
    QKeySequence,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QCompleter,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

# local
from core.email_lists import (
    extract_email_addresses,
    parse_email_list_text,
    read_email_list_file,
)
from core import favorite_templates, subject_suggestions
from core.email_sender import SendResult, send_email, test_smtp_connection
from core.sender_profiles import (
    SENDER_PROFILE_FIELDS,
    normalize_sender_profile,
)
from core.mail_quota import (
    QuotaLimits,
    limits_from_profile,
    plan_batches,
)
from core.mass_mail_queue import (
    MassMailJob,
    MassMailQueue,
    batch_params,
    job_from_params,
    queue_path as mass_queue_path,
)
from core import template_bindings
from core.send_preflight import build_send_preflight
from core.dns_checks import check_domain, normalize_domain
from core.smtp_presets import (
    all_presets,
    preset_by_id,
    preset_for_email,
    preset_for_server,
    server_for_preset,
)
from core.user_backup import (
    create_full_backup,
    inspect_backup,
    restore_full_backup,
)
from core.i18n import get_language as i18n_get_language
from core.i18n import normalize_language
from core.i18n import set_language as i18n_set_language
from core.i18n import tr
from core.logger import get_log_file_path
from core.recovery_manager import RecoveryManager
from core.settings_manager import SettingsManager
from core.version import BUILD_ID as APP_BUILD_ID, GITHUB_REPO_URL
from core.version import __version__ as APP_VERSION

try:
    from core.event_bus import EventBus
except Exception:  # pragma: no cover
    class EventBus:  # type: ignore[no-redef]
        def publish(self, *args: Any, **kwargs: Any) -> None:
            return None

        def subscribe(self, *args: Any, **kwargs: Any) -> None:
            return None

try:
    from ui.styles import (
        TEXT_SCALE_DEFAULT,
        TEXT_SCALE_MAX,
        TEXT_SCALE_MIN,
        StyleEngine,
        get_colors,
        normalize_text_scale,
    )
except Exception:  # pragma: no cover
    class StyleEngine:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self._theme = "dark"

        def apply(self) -> None:
            return None

        def set_theme(self, theme: str) -> None:
            self._theme = theme

        def get_theme(self) -> str:
            return str(self._theme)

        def toggle(self) -> None:
            self._theme = "light" if self._theme == "dark" else "dark"

        def get_colors(self) -> Dict[str, str]:
            return get_colors(self._theme)

    def get_colors(_theme: str = "dark") -> Dict[str, str]:  # type: ignore[no-redef]
        return {
            "accent": "#5C9EFF",
            "success": "#2ECC71",
            "warning": "#F5A623",
            "error": "#E74C3C",
            "surface": "#2A2A3E",
            "border": "#4A4A6A",
            "text": "#FFFFFF",
            "text_secondary": "#BBBBCC",
            "entry_bg": "#1E1E2E",
            "entry_fg": "#FFFFFF",
            "panel_bg": "#232336",
        }

    # Samma gränser som ui.styles – fallbacken får aldrig sakna dem, annars
    # kraschar inställningsfliken när ui.styles inte kan importeras.
    TEXT_SCALE_MIN = 85
    TEXT_SCALE_MAX = 150
    TEXT_SCALE_DEFAULT = 100

    def normalize_text_scale(value: Any) -> int:  # type: ignore[no-redef]
        try:
            number = int(round(float(value)))
        except (TypeError, ValueError):
            return TEXT_SCALE_DEFAULT
        return max(TEXT_SCALE_MIN, min(TEXT_SCALE_MAX, number))

try:
    from ui.preview import PreviewTab
except Exception:  # pragma: no cover
    PreviewTab = None  # type: ignore[assignment]

try:
    from ui.dialogs import SendConfirmDialog, DeliverabilityGuideDialog, UpdateFailureDialog
except Exception:  # pragma: no cover
    SendConfirmDialog = None  # type: ignore[assignment]
    DeliverabilityGuideDialog = None  # type: ignore[assignment]
    UpdateFailureDialog = None  # type: ignore[assignment]

try:
    from script.recipients import (
        _StoreAdapter,
        AddContactDialog,
        AddressBookDialog,
        ContactStore,
        validate_email_address,
    )
except Exception:  # pragma: no cover
    _StoreAdapter = None  # type: ignore[assignment]
    AddContactDialog = None  # type: ignore[assignment]
    AddressBookDialog = None  # type: ignore[assignment]
    ContactStore = None  # type: ignore[assignment]

    def validate_email_address(email: str) -> bool:  # type: ignore[no-redef]
        return bool(
            re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(email or "").strip())
        )

try:
    from script.contacts_ui import ContactsTab as ContactsTabUI
    from script.contacts_ui import ContactStore as ContactsStoreUI
except Exception:  # pragma: no cover
    ContactsTabUI = None  # type: ignore[assignment]
    ContactsStoreUI = None  # type: ignore[assignment]

log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════
# Konstanter och hjälpdata
# ═══════════════════════════════════════════════════════════════════════════

PLACEHOLDER_DROPDOWNS: Dict[str, List[str]] = {
    "ruta": [
        "Vindruta",
        "Bakruta",
        "Höger sidoruta fram",
        "Vänster sidoruta fram",
        "Höger sidoruta bak",
        "Vänster sidoruta bak",
        "Höger ventilationsruta",
        "Vänster ventilationsruta",
        "Höger kvarts-/hörn-ruta",
        "Vänster kvarts-/hörn-ruta",
        "Taklucka / Panoramatak",
        "Vindruteglas (laminerad)",
        "Vindruteglas (härdad)",
    ],
}

_PH_SV: Dict[str, str] = {
    "ruta": "🪟 Glastyp",
    "modell": "🚗 Bilmodell",
    "reg": "🔢 Reg.nummer",
    "vin": "🔢 VIN (obligatoriskt för EN)",
    "kommentar": "💬 Kommentar",
    "name": "👤 Namn",
    "email": "📧 E-post",
    "company": "🏢 Företag",
    "date": "📅 Datum",
    "order_id": "📋 Ordernr",
    "price": "💰 Pris",
    "delivery": "🚚 Leverans",
}

_PH_EN: Dict[str, str] = {
    "ruta": "🪟 Glass type",
    "modell": "🚗 Car model",
    "reg": "🔢 Reg. number",
    "vin": "🔢 VIN (English only)",
    "kommentar": "💬 Comment",
    "name": "👤 Name",
    "email": "📧 Email",
    "company": "🏢 Company",
    "date": "📅 Date",
    "order_id": "📋 Order no.",
    "price": "💰 Price",
    "delivery": "🚚 Delivery",
}

_PH_PATTERN = re.compile(
    r"\(\(([^)]+)\)\)|::([^:]+)::|\{([^}]+)\}", re.IGNORECASE
)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# (v5.2) Språktagg på mottagare: "namn@example.se [SV]" / "[EN]"
_LANG_TAG_RE = re.compile(r"\s*\[(SV|EN)\]\s*$", re.IGNORECASE)


def _lang_tag(lang: str) -> str:
    """Språktagg för mottagarlistor: [SV] eller [EN]."""
    return "[EN]" if str(lang or "").lower() == "en" else "[SV]"


def _strip_lang_tag(text: str) -> str:
    """Ta bort språktaggen från en mottagartext (behåller e-posten)."""
    return _LANG_TAG_RE.sub("", str(text or "")).strip()

_IMAGE_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff",
}

_PLACEHOLDER_VALUE_EN: Dict[str, Dict[str, str]] = {
    "ruta": {
        "vindruta": "Windshield",
        "bakruta": "Rear window",
        "höger sidoruta fram": "Front right door glass",
        "vänster sidoruta fram": "Front left door glass",
        "höger sidoruta bak": "Rear right door glass",
        "vänster sidoruta bak": "Rear left door glass",
        "höger ventilationsruta": "Right vent glass",
        "vänster ventilationsruta": "Left vent glass",
        "höger kvarts-/hörn-ruta": "Right quarter glass",
        "vänster kvarts-/hörn-ruta": "Left quarter glass",
        "taklucka / panoramatak": "Sunroof / panoramic roof glass",
        "vindruteglas (laminerad)": "Laminated windshield glass",
        "vindruteglas (härdad)": "Tempered windshield glass",
        "sidoruta höger fram": "Front right door glass",
        "sidoruta vänster fram": "Front left door glass",
        "sidoruta högidoruta vänster bak": "Rear left door glass",
        "höger framruta": "Front right door glass",
        "vänster framruta": "Front left door glass",
        "höger bakruta": "Rear right door glass",
        "vänster bakruta": "Rear left door glass",
        "panoramatak": "Panoramic roof glass",
        "taklucka": "Sunroof glass",
    }
}

# Platshållare som bara hör till [en]-mailet (UI + sändning)
EN_ONLY_PLACEHOLDERS = frozenset({"vin"})

# (v5.4) Flikalias för select_tab(): nyckel + SV/EN-namn ger samma flik
# oavsett UI-språk (tray.py anropar fortfarande med svenskt namn).
_TAB_ALIASES: Dict[str, str] = {
    "send": "send", "skicka": "send",
    "contacts": "contacts", "kontakter": "contacts",
    "templates": "templates", "mallar": "templates",
    "preview": "preview", "förhandsgranskning": "preview",
    "history": "history", "historik": "history",
    "logs": "logs", "loggar": "logs", "logg": "logs",
    "settings": "settings", "inställningar": "settings",
}


def vin_required_missing(
    replacements: Dict[str, str],
    include_english: bool,
    no_vin: bool = False,
) -> bool:
    """True om EN-mottagare finns, 'Har ej VIN' ej är ikryssad och VIN är tomt."""
    if not include_english or no_vin:
        return False
    vin = ""
    for key, value in (replacements or {}).items():
        if str(key).lower() == "vin":
            vin = str(value or "").strip()
            break
    return not vin

_NO_TRANSLATE_PLACEHOLDERS = {
    "reg",
    "vin",
    "registration",
    "registreringsnummer",
    "email",
    "e-post",
    "order_id",
    "ordernr",
}


# ═══════════════════════════════════════════════════════════════════════════
# Översättningshjälpare
# ═══════════════════════════════════════════════════════════════════════════

_UI_TRANSLATE_CACHE: Dict[str, str] = {}
_UI_TRANSLATE_CACHE_MAX = 256


def _translate(text: str) -> str:
    """sv→en med minnescache och fallback-kedja."""
    stripped = text.strip()
    if not stripped:
        return text
    cached = _UI_TRANSLATE_CACHE.get(stripped)
    if cached is not None:
        return cached
    for module_name in ("deep_translator", "googletrans"):
        try:
            if module_name == "deep_translator":
                from deep_translator import GoogleTranslator  # type: ignore
                result = GoogleTranslator(
                    source="sv", target="en"
                ).translate(stripped)
            else:
                from googletrans import Translator  # type: ignore
                result = Translator().translate(
                    stripped, src="sv", dest="en"
                ).text
            if result:
                clean = str(result)
                if len(_UI_TRANSLATE_CACHE) >= _UI_TRANSLATE_CACHE_MAX:
                    _UI_TRANSLATE_CACHE.pop(next(iter(_UI_TRANSLATE_CACHE)), None)
                _UI_TRANSLATE_CACHE[stripped] = clean
                return clean
        except ImportError:
            continue
        except Exception:
            log.warning(
                "Översättning via %s misslyckades",
                module_name, exc_info=True,
            )
    return text


def _translate_placeholder_value(key: str, value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return text
    key_l = str(key or "").strip().lower()
    if key_l in _NO_TRANSLATE_PLACEHOLDERS:
        return text
    mapped = _PLACEHOLDER_VALUE_EN.get(key_l, {}).get(text.lower())
    if mapped:
        return mapped
    if key_l in {"modell", "model", "name", "namn", "company", "företag"}:
        return text
    try:
        from core.email_sender import _translate_placeholder_values

        return _translate_placeholder_values({str(key): text}, True, True).get(
            str(key), text
        )
    except Exception:
        return _translate(text)


# ═══════════════════════════════════════════════════════════════════════════
# Övriga småhjälpare
# ═══════════════════════════════════════════════════════════════════════════

def _dedupe(values: Iterable[str]) -> List[str]:
    seen: set = set()
    out: List[str] = []
    for raw in values:
        value = str(raw or "").strip()
        if not value:
            continue
        key = value.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(value)
    return out


def _looks_like_email(value: str) -> bool:
    return bool(_EMAIL_RE.match(value.strip()))


def _is_image(path: str) -> bool:
    return Path(path).suffix.lower() in _IMAGE_SUFFIXES


def _clean_email(value: object) -> str:
    text = str(value or "").strip()
    mailto = re.search(r"mailto:([^\)\]\s>]+)", text, re.IGNORECASE)
    if mailto:
        return mailto.group(1).strip()
    angle = re.search(r"<([^<>\s]+@[^<>\s]+)>", text)
    if angle:
        return angle.group(1).strip()
    bracket = re.search(r"\[([^\]\s]+@[^\]\s]+)\]", text)
    if bracket:
        return bracket.group(1).strip()
    plain = re.search(r"[^\s<>\(\)\[\]]+@[^\s<>\(\)\[\]]+", text)
    return plain.group(0).strip() if plain else text


def _format_size(num_bytes: int) -> str:
    """Läsbar storlek: 900 B, 42,3 kB, 4,2 MB (#F55)."""
    try:
        value = float(num_bytes)
    except (TypeError, ValueError):
        return "0 B"
    if value < 1024:
        return f"{int(value)} B"
    for unit in ("kB", "MB"):
        value /= 1024.0
        if value < 1024 or unit == "MB":
            text = f"{value:.1f}".replace(".", ",")
            return f"{text} {unit}"
    return f"{value:.1f} MB"


def _attachment_key(path: str) -> str:
    try:
        return str(Path(path).resolve()).lower()
    except Exception:
        return str(path).strip().lower()


# ═══════════════════════════════════════════════════════════════════════════
# Fallback preview om ui.preview saknas
# ═══════════════════════════════════════════════════════════════════════════

class _FallbackPreviewTab(QWidget):
    """Enkel fallback-preview om riktig PreviewTab inte finns tillgänglig."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self._subject = QLabel("(ingen preview ännu)")
        self._subject.setStyleSheet("font-weight: bold; font-size: 12pt;")
        layout.addWidget(self._subject)
        self._body = QPlainTextEdit()
        self._body.setReadOnly(True)
        layout.addWidget(self._body, stretch=1)

    def render(
        self,
        subject: str,
        body_plain: str,
        body_html: Optional[str] = None,
        placeholders: Optional[Dict[str, str]] = None,
    ) -> None:
        del body_html, placeholders
        self._subject.setText(subject or "(utan ämne)")
        self._body.setPlainText(body_plain or "")


# ═══════════════════════════════════════════════════════════════════════════
# Drag & drop-lista för bilagor
# ═══════════════════════════════════════════════════════════════════════════

class AttachmentDropListWidget(QListWidget):
    """QListWidget med drag-and-drop för filer i bilagesteget."""

    filesDropped = pyqtSignal(list)

    def __init__(
        self, colors: Dict[str, str], parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self._colors = dict(colors)
        self.setAcceptDrops(True)
        self.setDragEnabled(False)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.setMinimumHeight(150)
        self._drag_active = False
        self._apply_drop_style()

    def set_theme_colors(self, colors: Dict[str, str]) -> None:
        self._colors = dict(colors)
        self._apply_drop_style()

    def _apply_drop_style(self) -> None:
        border = (
            self._colors.get("accent", "#5C9EFF")
            if self._drag_active
            else self._colors.get("border", "#4A4A6A")
        )
        surface = self._colors.get(
            "panel_bg", self._colors.get("surface", "#232336")
        )
        text = self._colors.get("text", "#FFFFFF")
        self.setStyleSheet(
            f"QListWidget {{"
            f"border: 2px dashed {border}; border-radius: 10px; "
            f"background: {surface}; color: {text}; padding: 6px;"
            f"}}"
        )

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        from core.compose_helpers import dropped_local_files
        if dropped_local_files(event.mimeData().urls()):
            event.acceptProposedAction()
            self._drag_active = True
            self._apply_drop_style()
        else:
            event.ignore()

    def dragMoveEvent(self, event: Any) -> None:  # noqa: N802
        from core.compose_helpers import dropped_local_files
        if dropped_local_files(event.mimeData().urls()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: Any) -> None:  # noqa: N802
        self._drag_active = False
        self._apply_drop_style()
        event.accept()

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        self._drag_active = False
        self._apply_drop_style()
        if not event.mimeData().hasUrls():
            event.ignore()
            return

        from core.compose_helpers import dropped_local_files
        paths = dropped_local_files(event.mimeData().urls())

        if paths:
            self.filesDropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


# ═══════════════════════════════════════════════════════════════════════════
# QThread för sändning
# ═══════════════════════════════════════════════════════════════════════════

class SendWorker(QThread):
    """Trådsäker sändning via QThread + pyqtSignal."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(
        self, settings: SettingsManager, params: Dict[str, Any]
    ) -> None:
        super().__init__()
        self.s = settings
        self.p = params

    def _sender_profile(self) -> Dict[str, Any]:
        raw = self.p.get("sender_profile")
        return dict(raw) if isinstance(raw, dict) else {}

    def _profile_value(self, key: str, fallback: Any = None) -> Any:
        profile = self._sender_profile()
        if key in profile:
            return profile.get(key)
        return self.s.get(key, fallback)

    def _resolve_default_bcc(self) -> List[str]:
        """Standard-Bcc + arkivkopia (deduplicerat, v4.7)."""
        default_bcc = list(
            self.p.get("default_bcc", self.s.get("default_bcc", [])) or []
        )
        archive = str(
            self._profile_value("archive_copy_email", "") or ""
        ).strip()
        if archive:
            lowered = {str(email).lower() for email in default_bcc}
            if archive.lower() not in lowered:
                default_bcc.append(archive)
        return default_bcc

    def run(self) -> None:
        try:
            from core.send_safety import template_allowed
            name = Path(str(self.p.get("template_path") or "")).name
            if not template_allowed(name, self.p.get("sender_profile_id") or self._sender_profile().get("id", ""), self.s.get("template_profile_rules", {})):
                self.error.emit(tr("safety.forbidden"))
                return
            include_english = bool(self.p.get("include_english", False))
            replacements_sv = dict(self.p.get("replacements", {}))
            explicit_replacements_en = self.p.get("replacements_en")
            replacements_en = (
                dict(explicit_replacements_en)
                if isinstance(explicit_replacements_en, dict)
                else None
            )

            image_settings = {}
            getter = getattr(self.s, "image_compression_settings", None)
            if callable(getter):
                try:
                    image_settings = dict(getter())
                except Exception:
                    image_settings = {}

            profile = self._sender_profile()
            is_test = bool(self.p.get("test_mode"))
            sender_email_value = str(
                self._profile_value("sender_email", "") or ""
            )
            own_email_value = ""
            if not is_test:
                if "own_email" in profile:
                    own_email_value = str(profile.get("own_email") or "")
                elif hasattr(self.s, "get_own_email"):
                    own_email_value = str(self.s.get_own_email() or "")
                else:
                    own_email_value = str(self.s.get("own_email", "") or "")
            if profile:
                reply_to_value = str(
                    profile.get("reply_to") or sender_email_value
                )
            elif hasattr(self.s, "get_reply_to"):
                reply_to_value = str(self.s.get_reply_to() or "")
            else:
                reply_to_value = str(self.s.get("reply_to", "") or "")

            kwargs = dict(
                smtp_server=self._profile_value("smtp_server"),
                smtp_port=self._profile_value("smtp_port"),
                sender_email=sender_email_value,
                sender_name=self._profile_value("sender_name"),
                signature_text=self._profile_value("signature_text"),
                signature_contact=self._profile_value("signature_contact"),
                signature_logo=self._profile_value("signature_logo"),
                username=self._profile_value("username"),
                password=self._profile_value("password"),
                word_file_path=self.p.get("template_path", ""),
                replacements=replacements_sv,
                include_english=include_english,
                recipients_to=self.p.get("recipients_to", []),
                recipients_bcc=self.p.get("recipients_bcc", []),
                # (v5.2) Språk per mottagare (email_sender v3.9)
                recipients_to_lang=(
                    self.p.get("recipients_to_lang") or None
                ),
                recipients_bcc_lang=(
                    self.p.get("recipients_bcc_lang") or None
                ),
                attachments=self.p.get("attachments", []),
                free_text=self.p.get("free_text", ""),
                validate_recipients=self.s.get(
                    "validate_recipients", False
                ),
                skip_invalid_recipients=self.s.get(
                    "skip_invalid_recipients", True
                ),
                bcc_batch_size=self.s.get("bcc_batch_size", 0) or None,
                delay_between_batches=self.s.get(
                    "delay_between_batches", 0.5
                ),
                max_retries=self.s.get("max_retries", 2),
                timeout=self.s.get("smtp_timeout", 30),
                generate_html_from_plain=self.s.get(
                    "generate_html_from_plain", True
                ),
                own_email=own_email_value,
                reply_to=reply_to_value,
                use_ssl=bool(self._profile_value("use_ssl", False)),
                # Standard-Bcc + arkivkopia används aldrig i testläge.
                default_bcc=[] if is_test else self._resolve_default_bcc(),
                extra_headers=(
                    {"X-Epostofferten-Test": "1"} if is_test else None
                ),
                translate_placeholders=(
                    self.s.should_translate_placeholders()
                    if hasattr(self.s, "should_translate_placeholders")
                    else self.s.get("translate_placeholders", True)
                ),
                # v5.0 – leverans-/läskvitto (email_sender v3.8)
                request_receipts=bool(
                    self.p.get("request_receipts", False) and not is_test
                ),
                dry_run=False,
                on_progress=lambda current, total, message: (
                    self.progress.emit(current, total, message)
                ),
            )
            # v3.7: bildinställningar (compress_images m.fl.) – alla
            # nycklar accepteras nu av core.email_sender.send_email()
            kwargs.update(image_settings)

            if replacements_en is not None:
                try:
                    signature = inspect.signature(send_email)
                    if "replacements_en" in signature.parameters:
                        kwargs["replacements_en"] = replacements_en
                    elif "english_replacements" in signature.parameters:
                        kwargs["english_replacements"] = replacements_en
                except Exception:
                    log.debug("undantag ignorerat", exc_info=True)

            from core.send_diagnostics import audit_dns
            self.progress.emit(0, 1, 'Kontrollerar avsändardomänens DNS (SPF/DMARC/DKIM)…')
            audit_dns(kwargs.get('sender_email', ''))
            result = send_email(**kwargs)
            self.finished.emit(result)
        except Exception as exc:
            log.exception("SendWorker misslyckades")
            self.error.emit(str(exc))


class UpdateWorker(QThread):
    """(v5.4) GitHub-uppdatering i bakgrunden: "check" eller "install".

    Samma mönster som SendWorker (QThread + pyqtSignal) så att UI:t
    aldrig fryser under nätverk/nedladdning.
    """

    checked = pyqtSignal(object)    # core.github_update.UpdateInfo
    installed = pyqtSignal(object)  # dict från apply_github_update
    failed = pyqtSignal(str)
    progress = pyqtSignal(str)

    def __init__(
        self,
        mode: str,
        info: Any = None,
        base_dir: Optional[Path] = None,
        installed_fingerprint: str = "",
        installed_commit: str = "",
    ) -> None:
        super().__init__()
        self._mode = str(mode or "check")
        self._info = info
        self._base_dir = base_dir
        self._installed_fingerprint = str(installed_fingerprint or "")
        self._installed_commit = str(installed_commit or "")

    @staticmethod
    def _supports_kwarg(fn: Any, name: str) -> bool:
        import inspect

        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            return False
        for param in sig.parameters.values():
            if param.kind == inspect.Parameter.VAR_KEYWORD or param.name == name:
                return True
        return False

    def run(self) -> None:
        try:
            from core.github_update import apply_github_update, check_for_update

            if self._mode == "install":
                install_kwargs: Dict[str, Any] = {}
                if self._supports_kwarg(apply_github_update, "on_progress"):
                    install_kwargs["on_progress"] = self.progress.emit
                result = apply_github_update(
                    self._info,
                    Path(self._base_dir or _PROJECT_ROOT),
                    **install_kwargs,
                )
                self.installed.emit(result)
            else:
                check_kwargs: Dict[str, Any] = {
                    "installed_fingerprint": self._installed_fingerprint,
                    "installed_commit": self._installed_commit,
                    "base_dir": Path(self._base_dir or _PROJECT_ROOT),
                }
                if self._supports_kwarg(check_for_update, "on_progress"):
                    check_kwargs["on_progress"] = self.progress.emit
                self.checked.emit(check_for_update(**check_kwargs))
        except Exception as exc:
            log.warning(
                "UpdateWorker (%s) misslyckades", self._mode, exc_info=True
            )
            self.failed.emit(str(exc))


class DnsCheckWorker(QThread):
    """SPF/DKIM/DMARC-kontroll i bakgrunden (blockerar aldrig UI:t)."""

    done = pyqtSignal(object)  # core.dns_checks.DnsReport
    failed = pyqtSignal(str)

    def __init__(self, domain: str) -> None:
        super().__init__()
        self._domain = str(domain or "")

    def run(self) -> None:
        try:
            report = check_domain(self._domain)
            if report.error and report.spf_status == "error":
                self.failed.emit(report.error)
                return
            self.done.emit(report)
        except Exception as exc:  # check_domain kastar normalt inte
            log.warning("DnsCheckWorker misslyckades", exc_info=True)
            self.failed.emit(str(exc))


# ═══════════════════════════════════════════════════════════════════════════
# MainWindow
# ═══════════════════════════════════════════════════════════════════════════

class MainWindow(QMainWindow):
    """Huvudfönster för EmailApp (PyQt6), enkel 4-stegs wizard utan CC."""

    def __init__(
        self,
        settings: SettingsManager,
        event_bus: EventBus,
        recovery: RecoveryManager,
    ) -> None:
        super().__init__()
        self.settings = settings
        self.bus = event_bus
        self.recovery = recovery

        self._tray_ref: Optional[Any] = None
        self._ph_inputs: Dict[str, QWidget] = {}
        self._ph_row_widgets: Dict[str, Tuple[QWidget, ...]] = {}
        self._no_vin_cb: Optional[QCheckBox] = None
        self._in_rebuild_ph: bool = False
        self._log_view_mode: str = "today"
        self._attachments: List[str] = []
        self._last_tpl: Optional[Path] = None
        self._send_busy = False
        self._send_button_labels = {}
        self._worker: Optional[SendWorker] = None
        # (#F64) Massutskick i etapper enligt webhotellets gräns.
        self._mass_job: Optional[MassMailJob] = None
        self._mass_sending = False
        self._mass_batch_emails: List[str] = []
        self._last_send_params: Dict[str, Any] = {}
        self._view_actions: List[QAction] = []
        self._history_rows: List[Dict[str, Any]] = []
        self._settings_widgets: Dict[str, QWidget] = {}
        # (v5.4) Språkoberoende fliknycklar i tab-ordning (se _load_tabs)
        self._tab_keys: List[str] = []
        # (v5.4) GitHub-uppdatering (bakgrundstråd + pending-info)
        self._update_worker: Optional[UpdateWorker] = None
        self._update_check_manual = False
        # 00:00-autouppdatering: installera tyst utan dialoger om ny finns.
        self._update_check_auto_install = False
        self._update_install_silent = False
        # Sätts när en omstart är beställd – closeEvent får då inte
        # avbryta med "stäng till brickan".
        self._restarting_for_relaunch = False
        self._pending_update_info: Any = None
        # Frågan om en funnen uppdatering ställs en gång per release, så att
        # en tyst autosökning aldrig kan lämna uppdateringen oinstallerad.
        self._pending_update_prompted = False
        self._update_progress: Optional[QProgressDialog] = None

        self._style = StyleEngine(settings, event_bus)
        self._style.apply()

        self._contact_store: Optional[Any] = None
        _contact_store_cls = ContactsStoreUI or ContactStore
        if _contact_store_cls is not None:
            try:
                self._contact_store = _contact_store_cls(
                    self._contacts_path(), event_bus=self.bus
                )
            except TypeError:
                try:
                    self._contact_store = _contact_store_cls(
                        self._contacts_path()
                    )
                except Exception:
                    log.warning(
                        "Kunde inte initiera ContactStore", exc_info=True
                          )
                    self._contact_store = None
            except Exception:
                log.warning(
                    "Kunde inte initiera ContactStore", exc_info=True
                )
                self._contact_store = None

        # (v5.4) UI-språket (sv/en) måste sättas INNAN UI:t byggs –
        # alla tr()-anrop under _build_ui använder valt språk.
        try:
            _lang = (
                settings.get_ui_language()
                if hasattr(settings, "get_ui_language")
                else str(settings.get("language", "sv") or "sv")
            )
        except Exception:
            _lang = "sv"
        i18n_set_language(_lang)

        self._build_ui()
        self._install_shortcuts()
        self._bind_events()
        self._setup_keyboard_access()
        from ui.mouse_navigation import install_mouse_navigation
        install_mouse_navigation(self, self.tabs)
        self._restore_geo()
        # (#F63) Luften sätts på ett enda ställe – efter att alla flikar,
        # kort och formulär finns. Nivån väljs av fönsterstorlek + textskala.
        self._apply_air_spacing(force=True)

        # (v5.4) Tyst GitHub-uppdateringssökning strax efter start
        # (respekterar auto_update_check, var tolfte timme).
        QTimer.singleShot(4000, self._maybe_auto_check_update)
        self._update_schedule = QTimer(self)
        self._update_schedule.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self._update_schedule.timeout.connect(self._maybe_auto_check_update)
        self._update_schedule.start(60_000)
        self._cache_cleanup_timer = QTimer(self)
        self._cache_cleanup_timer.timeout.connect(self._run_cache_cleanup)
        self._cache_cleanup_timer.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self._cache_cleanup_timer.start(600_000)
        QTimer.singleShot(8000, self._run_cache_cleanup)
        # Dagligt loggunderhåll (max 3 aktiva filer/dag + 7-dagarsarkiv).
        self._log_maintenance_timer = QTimer(self)
        self._log_maintenance_timer.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self._log_maintenance_timer.timeout.connect(self._run_daily_log_maintenance)
        self._log_maintenance_timer.start(3_600_000)
        QTimer.singleShot(10_000, self._run_daily_log_maintenance)
        self._restore_update_session()
        self._setup_draft_autosave()
        self._automatic_backup_timer = QTimer(self)
        self._automatic_backup_timer.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self._automatic_backup_timer.timeout.connect(self._run_automatic_backup)
        self._automatic_backup_timer.start(60_000)
        QTimer.singleShot(6000, self._run_automatic_backup)
        self._contacts_stamp = self._contact_file_stamp()
        self._contacts_poll = QTimer(self)
        self._contacts_poll.timeout.connect(self._poll_external_contacts)
        self._contacts_poll.start(2000)
        self._mail_images_timer = QTimer(self)
        self._mail_images_timer.timeout.connect(self._poll_mail_images)
        self._mail_images_timer.start(2000)
        # (#F64) Kön kontrolleras var 30:e sekund: en etapp skickas först när
        # webhotellets kvot har fyllts på igen.
        self._mass_timer = QTimer(self)
        self._mass_timer.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self._mass_timer.timeout.connect(self._mass_mail_tick)
        self._mass_timer.start(30_000)
        QTimer.singleShot(3000, self._mass_resume_on_start)
        from ui.idle_polling import install_idle_polling
        install_idle_polling(self)

        # (v5.5) Muskjulsskydd – idempotent (main.pyw installerar normalt)
        try:
            from ui.wheel_guard import install_wheel_guard

            install_wheel_guard()
        except Exception:
            log.debug(
                "wheel_guard ej tillgänglig här", exc_info=True
            )

    # ────────────────────────────────────────────────────────────────
    # Grundläggande hjälpmetoder
    # ────────────────────────────────────────────────────────────────

    def set_tray(self, tray: Any) -> None:
        self._tray_ref = tray

    def _c(self) -> Dict[str, str]:
        return self._style.get_colors()

    def _base_dir(self) -> Path:
        return Path(getattr(self.settings, "base_dir", _PROJECT_ROOT))

    def _contacts_path(self) -> Path:
        return (
            self._base_dir()
            / str(self.settings.get("address_dir", "adresslistor"))
            / "contacts.json"
        )

    # ────────────────────────────────────────────────────────────────
    # UI – skal
    # ────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        self.setWindowTitle(tr("app.window_title"))
        self.setMinimumSize(760, 540)

        central = QWidget()
        central.setProperty("cssClass", "appRoot")
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        self._build_toolbar(layout)

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.tabs.tabBar().customContextMenuRequested.connect(
            self._tab_ctx
        )
        self.tabs.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tabs, stretch=1)

        self._build_menubar()
        self._build_statusbar()
        self._load_tabs()

    def _build_toolbar(self, parent: QVBoxLayout) -> None:
        from PyQt6.QtCore import QSize
        from core.app_icon import get_logo_pixmap
        from ui.vector_icons import action_icon

        def _clean_caption(raw: str) -> str:
            txt = str(raw or "")
            while txt and not txt[0].isalnum():
                txt = txt[1:]
            return txt.strip() or str(raw or "")

        toolbar_frame = QFrame()
        toolbar_frame.setProperty("cssClass", "hero")
        from ui.responsive import WrapLayout
        toolbar = WrapLayout(toolbar_frame)
        toolbar.setContentsMargins(16, 10, 16, 10)
        toolbar.setSpacing(10)

        dpr = (
            max(1.0, float(self.devicePixelRatioF() or 1.0))
            if isinstance(self, QWidget)
            else 1.0
        )
        title = QLabel()
        title.setAccessibleName("E-postofferten")
        logo_px = get_logo_pixmap(height=40, light_text=True, dpr=dpr)
        if logo_px is not None and not logo_px.isNull():
            title.setStyleSheet("background: transparent;")
            title.setPixmap(logo_px)
        else:
            title.setText("📧 E-postofferten")
            title.setStyleSheet(
                "font-size: 16pt; font-weight: bold; background: transparent; "
                "color: #FFFFFF;"
            )
        self._last_rendered_dpr = dpr
        self._hero_logo_label = title
        toolbar.addWidget(title)

        subtitle = QLabel(tr("app.tagline_steps"))
        subtitle.setStyleSheet(
            "background: transparent; color: #FFFFFF; font-weight: bold;"
        )
        subtitle.setWordWrap(True)
        toolbar.addWidget(subtitle)

        self.btn_send = QPushButton(_clean_caption(tr("toolbar.send")))
        self.btn_send.setIcon(action_icon("send", "#FFFFFF", 18))
        self.btn_send.setIconSize(QSize(18, 18))
        self.btn_send.setProperty("cssClass", "send")
        self.btn_send.clicked.connect(self._send)
        toolbar.addWidget(self.btn_send)

        # (v5.4) Mall-wizard + donation direkt i verktygsraden
        btn_wizard = QPushButton(_clean_caption(tr("toolbar.new_template")))
        btn_wizard.setIcon(action_icon("wizard", "#FFFFFF", 18))
        btn_wizard.setIconSize(QSize(18, 18))
        btn_wizard.setProperty("cssClass", "back")
        btn_wizard.clicked.connect(self._open_template_wizard)
        toolbar.addWidget(btn_wizard)

        btn_donate = QPushButton(_clean_caption(tr("toolbar.donate")))
        btn_donate.setIcon(action_icon("donate", "#FFFFFF", 18))
        btn_donate.setIconSize(QSize(18, 18))
        btn_donate.setProperty("cssClass", "back")
        btn_donate.clicked.connect(self._open_donate)
        toolbar.addWidget(btn_donate)

        self.btn_theme = QPushButton()
        self.btn_theme.setIconSize(QSize(18, 18))
        self.btn_theme.setProperty("cssClass", "back")
        # (#F59) Knappen har bara en ikon – skärmläsare behöver ett namn.
        # Texten uppdateras i _update_theme_button() när temat växlar.
        self.btn_theme.setAccessibleName("Byt tema")
        self.btn_theme.setAccessibleDescription(
            "Växlar mellan ljust och mörkt tema"
        )
        self.btn_theme.clicked.connect(self._on_theme_button_clicked)
        self._update_theme_button()
        toolbar.addWidget(self.btn_theme)

        btn_settings = QPushButton(_clean_caption(tr("toolbar.settings")))
        btn_settings.setIcon(action_icon("settings", "#FFFFFF", 18))
        btn_settings.setIconSize(QSize(18, 18))
        btn_settings.setProperty("cssClass", "back")
        btn_settings.clicked.connect(self._open_settings)
        toolbar.addWidget(btn_settings)

        parent.addWidget(toolbar_frame)

    def _refresh_dpi_assets(self) -> None:
        """Uppdatera logotyp i fysiska enhetspixlar vid byte mellan skärmar med olika DPI.

        Anropas av ui/screen_fit vid skärm- och DPI-byten. Importen måste
        ligga här: namnet fanns tidigare bara lokalt i _build_toolbar och
        _refresh_tab_icons, så den här metoden kastade NameError – och felet
        sväljdes tyst av screen_fit, vilket lämnade logotypen i fel skala.
        """
        from core.app_icon import get_logo_pixmap

        label = getattr(self, "_hero_logo_label", None)
        if label is None or not isinstance(self, QWidget):
            return
        dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
        if abs(dpr - float(getattr(self, "_last_rendered_dpr", 0.0) or 0.0)) < 0.01:
            return
        logo_px = get_logo_pixmap(height=40, light_text=True, dpr=dpr)
        if logo_px is not None and not logo_px.isNull():
            label.setPixmap(logo_px)
            self._last_rendered_dpr = dpr

    def _build_menubar(self) -> None:
        bar = self.menuBar()
        self._themed_menu_icons: List[Tuple[QAction, str]] = []

        def _bind_icon(act: QAction, kind: str) -> QAction:
            self._themed_menu_icons.append((act, kind))
            return act

        file_menu = bar.addMenu(tr("menu.file"))
        act_send = _bind_icon(file_menu.addAction(tr("menu.send_mail")), "send")
        act_send.setShortcut(QKeySequence("Ctrl+Return"))
        act_send.triggered.connect(self._send)
        # (v5.4) Skapa ny mall steg för steg
        _bind_icon(
            file_menu.addAction(tr("menu.new_template_wizard")), "wizard"
        ).triggered.connect(self._open_template_wizard)
        _bind_icon(
            file_menu.addAction(tr("menu.save_template")), "backup"
        ).triggered.connect(self._save_tpl)
        _bind_icon(
            file_menu.addAction(tr("menu.backup_lists")), "archive"
        ).triggered.connect(self._backup_lists_dialog)
        file_menu.addSeparator()
        # (v5.4) Manuell uppdateringssökning mot GitHub Releases
        _bind_icon(
            file_menu.addAction(tr("menu.check_updates")), "update"
        ).triggered.connect(lambda: self._check_updates(manual=True))
        _bind_icon(
            file_menu.addAction(tr("menu.update_from_folder")), "folder"
        ).triggered.connect(self._update_from_folder_dialog)
        file_menu.addSeparator()
        act_quit = _bind_icon(file_menu.addAction(tr("menu.quit")), "quit")
        act_quit.setShortcut(QKeySequence("Ctrl+Q"))
        act_quit.triggered.connect(self._quit_app)

        self._view_menu = bar.addMenu(tr("menu.view"))

        theme_menu = bar.addMenu(tr("menu.theme"))
        for label, mode, icon_kind in (
            (tr("menu.theme_dark"), "dark", "theme_dark"),
            (tr("menu.theme_light"), "light", "theme_light"),
            (tr("menu.theme_system"), "system", "theme_system"),
        ):
            action = _bind_icon(theme_menu.addAction(label), icon_kind)
            action.triggered.connect(
                lambda checked=False, selected=mode: self._set_theme(selected)
            )

        # (v5.4) UI-språk sv/en (omstart erbjuds vid byte)
        language_menu = bar.addMenu(tr("menu.language"))
        for label, code in (
            (tr("language.sv"), "sv"),
            (tr("language.en"), "en"),
        ):
            action = language_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(i18n_get_language() == code)
            action.triggered.connect(
                lambda checked=False, lang=code: self._set_ui_language(lang)
            )

        help_menu = bar.addMenu(tr("menu.help"))
        _bind_icon(
            help_menu.addAction(tr("keys.title")), "keyboard"
        ).triggered.connect(self._show_keyboard_help)
        _bind_icon(
            help_menu.addAction(tr("menu.deliverability")), "shield"
        ).triggered.connect(self._open_deliverability_guide)
        _bind_icon(
            help_menu.addAction(tr("menu.check_updates")), "update"
        ).triggered.connect(lambda: self._check_updates(manual=True))
        _bind_icon(
            help_menu.addAction(tr("menu.donate")), "donate"
        ).triggered.connect(self._open_donate)
        _bind_icon(
            help_menu.addAction("Licens – privat och kommersiell användning"), "check"
        ).triggered.connect(self._open_usage_license)
        help_menu.addSeparator()
        _bind_icon(
            help_menu.addAction(tr("menu.about")), "info"
        ).triggered.connect(self._show_about)

    def _build_statusbar(self) -> None:
        self._sb = QStatusBar()
        self.setStatusBar(self._sb)

        self._sb_label = QLabel(tr("app.ready"))
        self._sb_label.setStyleSheet(
            "color: #FFFFFF; font-weight: bold; font-size: 10pt;"
        )
        self._sb.addWidget(self._sb_label, stretch=1)

        # Tyst autospar-indikator (#F15): egen widget så att huvudstatusen
        # (t.ex. "Skickar…") aldrig skrivs över av en utkastnotis.
        self._sb_draft = QLabel("")
        self._sb_draft.setObjectName("statusDraftSaved")
        self._sb_draft.setStyleSheet("color: #FFFFFF; font-size: 9pt;")
        self._sb_draft.setToolTip("Autosparat utkast sparas lokalt i .data/compose-draft.json")
        self._sb.addPermanentWidget(self._sb_draft)
        self._draft_saved_timer = QTimer(self)
        self._draft_saved_timer.setSingleShot(True)
        self._draft_saved_timer.timeout.connect(self._clear_draft_saved_indicator)

        self._sb_time = QLabel("")
        self._sb_time.setStyleSheet("color: #FFFFFF; font-size: 9pt;")
        self._sb.addPermanentWidget(self._sb_time)

        self._sb_timer = QTimer(self)
        self._sb_timer.setSingleShot(True)
        self._sb_timer.timeout.connect(self._status_reset)
        self._status_reset()

    def _load_tabs(self) -> None:
        # (v5.4) _tab_keys[i] = språkoberoende nyckel för flik i –
        # används av select_tab/_on_tab_changed i stället för synlig
        # (översatt) fliktext. ORDNINGEN måste matcha addTab nedan.
        self._tab_keys = [
            "send", "contacts", "templates", "preview",
            "history", "logs", "settings",
        ]
        # (#F63) Hålls som referens så att luften kan hoppa över skickaflödet.
        self._send_wizard_tab = self._build_send_wizard_tab()
        self.tabs.addTab(self._send_wizard_tab, tr("tab.send"))
        self.tabs.addTab(self._build_contacts_tab(), tr("tab.contacts"))
        self.tabs.addTab(self._build_template_tools_tab(), tr("tab.templates"))

        if PreviewTab is not None:
            try:
                self.preview_tab = PreviewTab(
                    event_bus=self.bus, theme_engine=self._style
                )  # type: ignore[misc]
            except Exception:
                log.warning(
                    "PreviewTab kunde inte initieras – använder fallback",
                    exc_info=True,
                )
                self.preview_tab = _FallbackPreviewTab()
        else:
            self.preview_tab = _FallbackPreviewTab()
        self.tabs.addTab(self.preview_tab, tr("tab.preview"))

        self.tabs.addTab(self._build_history_tab(), tr("tab.history"))
        self.tabs.addTab(self._build_log_tab(), tr("tab.logs"))
        self.tabs.addTab(self._build_settings_tab(), tr("tab.settings"))

        from PyQt6.QtCore import QSize, Qt
        self.tabs.setIconSize(QSize(18, 18))
        self.tabs.setUsesScrollButtons(True)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        for index in range(len(self._tab_keys)):
            # Replace inconsistent platform emoji with one consistent icon set.
            text = self.tabs.tabText(index)
            while text and not text[0].isalnum():
                text = text[1:]
            self.tabs.setTabText(index, text.strip())
            self.tabs.setTabToolTip(index, text.strip())
        self._refresh_tab_icons()
        self._build_view_menu()

    def _refresh_tab_icons(self) -> None:
        if not hasattr(self, "tabs") or not hasattr(self, "_tab_keys"):
            return
        from ui.vector_icons import action_icon, tab_icon
        color = self._c().get("text", "#334155")
        for index, key in enumerate(self._tab_keys):
            self.tabs.setTabIcon(index, tab_icon(key, color_hex=color, size=20))
        subtabs = getattr(self, "_settings_subtabs", None)
        if isinstance(subtabs, QTabWidget):
            for sub_idx, icon_kind in getattr(self, "_settings_subtab_icon_specs", ()):
                subtabs.setTabIcon(sub_idx, tab_icon(icon_kind, color_hex=color, size=18))
        for act, kind in getattr(self, "_themed_menu_icons", ()):
            try:
                act.setIcon(action_icon(kind, color_hex=color, size=16))
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)
        hero_lbl = getattr(self, "_hero_logo_label", None)
        if isinstance(hero_lbl, QLabel):
            try:
                from core.app_icon import get_logo_pixmap

                dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
                px = get_logo_pixmap(height=40, light_text=True, dpr=dpr)
                if px is not None and not px.isNull():
                    hero_lbl.setPixmap(px)
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)

    def _build_view_menu(self) -> None:
        self._view_menu.clear()
        self._view_actions.clear()
        for index in range(self.tabs.count()):
            text = self.tabs.tabText(index)
            action = self._view_menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(self.tabs.isTabVisible(index))
            action.triggered.connect(
                lambda checked, idx=index: self._set_tab_visible(
                    idx, checked
                )
            )
            self._view_actions.append(action)
        self._view_menu.addSeparator()
        self._view_menu.addAction(tr("menu.show_all_tabs")).triggered.connect(
            self._restore_tabs
        )

    def _sync_view_menu(self) -> None:
        for index, action in enumerate(self._view_actions):
            if index < self.tabs.count():
                action.blockSignals(True)
                action.setChecked(self.tabs.isTabVisible(index))
                action.blockSignals(False)

    def _set_tab_visible(self, index: int, visible: bool) -> None:
        visible_count = sum(
            1
            for i in range(self.tabs.count())
            if self.tabs.isTabVisible(i)
        )
        if not visible and visible_count <= 1:
            QMessageBox.warning(
                self, "Minst en tab", "Minst en tab måste vara synlig."
            )
            self._sync_view_menu()
            return
        self.tabs.setTabVisible(index, visible)
        self.bus.publish(
            "ui.tab_visibility_changed",
            {
                "tab_key": self.tabs.tabText(index),
                "visible": visible,
            },
        )
        self._sync_view_menu()

    def _restore_tabs(self) -> None:
        for index in range(self.tabs.count()):
            self.tabs.setTabVisible(index, True)
        self._sync_view_menu()

    def _tab_ctx(self, pos: QPoint) -> None:
        index = self.tabs.tabBar().tabAt(pos)
        if index < 0:
            return
        menu = QMenu(self)
        action = menu.addAction(tr("menu.hide_tab"))
        action.triggered.connect(
            lambda: self._set_tab_visible(index, False)
        )
        menu.exec(self.tabs.tabBar().mapToGlobal(pos))

    def select_tab(self, name: str) -> None:
        """Välj flik via nyckel ("send"), SV-namn eller EN-namn.

        (v5.4) Språkoberoende: fliktexterna är översatta, så matchning
        sker först mot _TAB_ALIASES + _tab_keys och först därefter mot
        synlig text (bakåtkompatibilitet, t.ex. tray.py:s svenska anrop).
        """
        needle = str(name or "").strip().lower()
        key = _TAB_ALIASES.get(needle)
        keys = getattr(self, "_tab_keys", []) or []
        if key is not None and key in keys:
            index = keys.index(key)
            if index < self.tabs.count():
                self.tabs.setCurrentIndex(index)
                return
        for index in range(self.tabs.count()):
            if needle and needle in self.tabs.tabText(index).lower():
                self.tabs.setCurrentIndex(index)
                return

    def _install_shortcuts(self) -> None:
        """Tangentbord: Ctrl+Enter skicka, F5 preview, Ctrl+S, Ctrl+K, Ctrl+1–4, Ctrl+Q."""
        pairs = [
            ("Ctrl+Enter", self._send),
            ("F5", lambda: (self.select_tab("preview"), self._refresh_preview())),
            ("Ctrl+S", self._save_tpl),
            ("Ctrl+K", self._focus_contact_search),
            ("Ctrl+L", lambda: self._focus_send_field("_send_profile_combo")),
            ("Ctrl+M", lambda: self._focus_send_field("_tpl_combo")),
            ("Ctrl+Shift+T", self._send_test_mail),
            ("Ctrl+Shift+R", lambda: self._focus_send_field("_to_input")),
            ("Ctrl+Shift+B", lambda: self._focus_send_field("_to_input")),
            ("Ctrl+Shift+A", self._add_att),
            ("Ctrl+Shift+O", self._open_address_book),
            ("Ctrl+Shift+M", self._edit_template_recipients),
            ("Ctrl+Shift+P", self._show_preflight_only),
            ("F1", self._show_keyboard_help),
            ("Ctrl+1", lambda: self._jump_wizard_step(0)),
            ("Ctrl+2", lambda: self._jump_wizard_step(1)),
            ("Ctrl+3", lambda: self._jump_wizard_step(2)),
            ("Ctrl+4", lambda: self._jump_wizard_step(3)),
        ]
        self._shortcuts: List[Any] = []
        for seq, slot in pairs:
            try:
                sc = QShortcut(QKeySequence(seq), self)
                sc.setContext(Qt.ShortcutContext.WindowShortcut)
                sc.activated.connect(slot)
                self._shortcuts.append(sc)
            except Exception:
                log.debug("Kunde inte binda %s", seq, exc_info=True)

    def _setup_keyboard_access(self):
        fields = [("_send_profile_combo", tr("profile.label")),
                  ("_tpl_combo", tr("keys.template")), ("_subject", tr("keys.subject")),
                  ("_editor", tr("keys.body")), ("_free_edit", tr("keys.free"))]
        for name, label in fields:
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setAccessibleName(label)
        from ui.keyboard_navigation import install_keyboard_navigation, configure_tab_flow
        install_keyboard_navigation()
        configure_tab_flow(getattr(self, '_wizard_steps', []))

    def _focus_send_field(self, name):
        self.select_tab("send")
        widget = getattr(self, name, None)
        if widget is not None:
            widget.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _show_keyboard_help(self):
        QMessageBox.information(self, tr("keys.title"), tr("keys.help"))

    def _jump_wizard_step(self, index: int) -> None:
        self.select_tab("send")
        steps = getattr(self, "_wizard_steps", []) or []
        if index < 0 or index >= len(steps):
            return
        widget = steps[index]
        scroll = getattr(self, "_wizard_scroll", None)
        try:
            if scroll is not None and hasattr(scroll, "ensureWidgetVisible"):
                scroll.ensureWidgetVisible(widget)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        try:
            candidates = widget.findChildren(QWidget)
            target = next((child for child in candidates if child.isEnabled()
                           and child.isVisibleTo(widget)
                           and child.focusPolicy() & Qt.FocusPolicy.TabFocus), widget)
            target.setFocus(Qt.FocusReason.ShortcutFocusReason)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

    def _focus_contact_search(self) -> None:
        self.select_tab("contacts")
        line = getattr(self, "_contacts_search", None)
        if line is None:
            tab = getattr(self, "_contacts_tab", None)
            if tab is not None:
                line = tab.findChild(QLineEdit)
        if line is not None:
            try:
                line.setFocus()
                line.selectAll()
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)

    def _quit_app(self) -> None:
        if self._tray_ref is not None and hasattr(self._tray_ref, "_do_quit"):
            try:
                self._tray_ref._do_quit()
                return
            except Exception:
                log.debug("tray._do_quit misslyckades", exc_info=True)
        self.close()

    def _backup_lists_dialog(self) -> None:
        dest = QFileDialog.getExistingDirectory(
            self, "Välj mapp för säkerhetskopia av adresslistor"
        )
        if not dest:
            return
        try:
            from core.user_backup import backup_address_lists_to

            path = backup_address_lists_to(self._base_dir(), Path(dest))
        except Exception as exc:
            QMessageBox.warning(self, "Säkerhetskopia", str(exc))
            return
        if path is None:
            QMessageBox.information(
                self,
                "Säkerhetskopia",
                "Ingen adresslista att kopiera (mappen adresslistor saknas eller är tom).",
            )
            return
        QMessageBox.information(
            self, "Säkerhetskopia", "Adresslistor kopierade till:\n%s" % path
        )
        self._status("📦 Adresslistor säkerhetskopierade", "success")

    def _update_from_folder_dialog(self) -> None:
        src = QFileDialog.getExistingDirectory(
            self, "Välj mapp med ny app-version (endast kod kopieras)"
        )
        if not src:
            return
        reply = QMessageBox.question(
            self,
            "Uppdatera app",
            "Uppdatera kod atomärt från:\n%s\n\n"
            "• Python-filer syntaxkontrolleras före installation\n"
            "• Automatisk återställning om ett fel uppstår\n"
            "• JSON, mallar, adresslistor och inställningar rörs aldrig."
            % src,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            from core.app_update import apply_update_from_dir
            from core.github_update import find_app_root

            try:
                source_root = find_app_root(Path(src))
            except ValueError:
                source_root = Path(src)
            result = apply_update_from_dir(
                source_root,
                self._base_dir(),
                require_app_root=True,
                backup_user_data=True,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Uppdatering", str(exc))
            return
        copied = len(result.get("copied") or [])
        skipped = len(result.get("skipped") or [])
        errors = result.get("errors") or []
        if errors:
            msg = "Fel vid mappuppdatering:\n" + "\n".join(str(e) for e in errors[:8])
            if result.get("rolled_back"):
                msg += tr("update.rolled_back_note")
            QMessageBox.warning(self, "Uppdatering", msg)
            return
        self._status("⬇️ App-uppdatering klar (%d filer)" % copied, "success")
        ask_restart = QMessageBox.question(
            self,
            tr("update.installed_title"),
            tr("update.installed", count=copied)
            + f"\n\n(Skyddade/överhoppade filer: {skipped})",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if ask_restart == QMessageBox.StandardButton.Yes:
            self._last_installed_file_count = copied
            self._finish_update_restart()

    # ────────────────────────────────────────────────────────────────
    # (v5.4) Mall-wizard
    # ────────────────────────────────────────────────────────────────

    def _templates_dir(self) -> Path:
        """Mallmappen enligt inställningen template_dir."""
        return self._base_dir() / str(
            self.settings.get("template_dir", "Mallar")
        )

    def _open_template_wizard(self, edit_name: Any = None) -> None:
        """Öppna mall-wizarden för ny mall eller redigering av vald mall."""
        edit_path: Optional[Path] = None
        if isinstance(edit_name, str) and edit_name:
            edit_path = self._templates_dir() / edit_name
            if not edit_path.is_file():
                QMessageBox.warning(
                    self,
                    tr("wizard.edit_title"),
                    tr(
                        "wizard.error.load_failed",
                        error=str(edit_path),
                    ),
                )
                return
        try:
            from ui.template_wizard import TemplateWizard
        except Exception:
            log.warning("Mall-wizarden kunde inte laddas", exc_info=True)
            QMessageBox.warning(self, tr("wizard.title"), tr("wizard.error.title"))
            return
        wizard = TemplateWizard(
            self,
            templates_dir=self._templates_dir(),
            existing_names=self._template_names(),
            translate_func=_translate,
            edit_path=edit_path,
        )
        if wizard.exec() != QDialog.DialogCode.Accepted:
            return
        created = wizard.saved_path or wizard.created_path
        if created is None:
            return
        self._scan_tpls()
        self._refresh_default_template_combo()
        self._refresh_template_tools_list()
        if wizard.set_as_default:
            try:
                if hasattr(self.settings, "set_default_template"):
                    self.settings.set_default_template(created.name)
                else:
                    self.settings.set("default_template", created.name)
                self.settings.save()
                self._refresh_default_template_combo()
            except Exception:
                log.debug(
                    "Kunde inte sätta standardmall efter wizarden", exc_info=True
                )
        was_selected = self._last_tpl == created
        if wizard.select_after and hasattr(self, "_tpl_combo"):
            idx = self._tpl_index_of(created.name)
            if idx >= 0:
                self._tpl_combo.setCurrentIndex(idx)
                self._on_tpl_sel(created.name)
            self.select_tab("send")
        elif wizard.edited_existing and was_selected and hasattr(
            self, "_tpl_combo"
        ):
            idx = self._tpl_index_of(created.name)
            if idx >= 0:
                self._tpl_combo.setCurrentIndex(idx)
                self._on_tpl_sel(created.name)
        self._status(
            tr(
                "wizard.updated_status"
                if wizard.edited_existing
                else "wizard.created_status",
                name=created.name,
            ),
            "success",
        )

    def _selected_template_tool_name(self) -> str:
        lst = getattr(self, "_tpl_tools_list", None)
        item = lst.currentItem() if lst is not None else None
        return item.text().strip() if item is not None else ""

    def _edit_selected_template_tool(self) -> None:
        name = self._selected_template_tool_name()
        if not name:
            QMessageBox.information(
                self,
                tr("templates_tab.heading"),
                tr("templates_tab.select_first"),
            )
            return
        self._open_template_wizard(name)

    def _show_selected_template_versions(self) -> None:
        name = self._selected_template_tool_name()
        if not name:
            QMessageBox.information(
                self,
                tr("templates_tab.heading"),
                tr("templates_tab.select_first"),
            )
            return
        try:
            from ui.template_wizard import TemplateVersionsDialog
        except Exception:
            log.warning("Versionsdialogen kunde inte laddas", exc_info=True)
            return
        template_path = self._templates_dir() / name
        dialog = TemplateVersionsDialog(self, template_path=template_path)
        dialog.exec()
        if dialog.changed:
            self._scan_tpls()
            self._refresh_default_template_combo()
            self._refresh_template_tools_list()
        if dialog.restored:
            if self._last_tpl == template_path and hasattr(
                self, "_tpl_combo"
            ):
                idx = self._tpl_index_of(name)
                if idx >= 0:
                    self._tpl_combo.setCurrentIndex(idx)
                self._on_tpl_sel(name)
            self._status(
                tr("template_versions.restored_status", name=name),
                "success",
            )

    def _open_template_pack_dialog(self) -> None:
        try:
            from ui.template_wizard import TemplatePackDialog
        except Exception:
            log.warning("Mallpaketsdialogen kunde inte laddas", exc_info=True)
            return
        dialog = TemplatePackDialog(
            self, templates_dir=self._templates_dir()
        )
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.install_result:
            return
        result = dialog.install_result
        self._scan_tpls()
        self._refresh_default_template_combo()
        self._refresh_template_tools_list()
        QMessageBox.information(
            self,
            tr("template_packs.title"),
            tr(
                "template_packs.result",
                created=len(result.created),
                skipped=len(result.skipped),
            ),
        )
        self._status(
            tr(
                "template_packs.installed_status",
                count=len(result.created),
            ),
            "success" if result.created else "info",
        )

    # ────────────────────────────────────────────────────────────────
    # (v5.4) Uppdatering från GitHub Releases (auto + manuellt)
    # ────────────────────────────────────────────────────────────────

    def _maybe_auto_check_update(self) -> None:
        """Tyst autosökning var tolfte timme + 00:00-autouppdatering dagligen.

        Kl. 00:00 (första ticken efter midnatt, en gång per dygn) söks
        efter uppdateringar och en hittad uppdatering installeras
        automatiskt och tyst (utan dialoger) om ``auto_midnight_update``
        är aktiverad. Övriga tider gäller 12-timmarsregeln som bara
        anmäler – aldrig installerar.
        """
        try:
            if not bool(self.settings.get("auto_update_check", True)):
                return
            from core.github_update import (
                should_auto_check,
                should_midnight_auto_update,
            )

            worker = self._update_worker
            if worker is not None and worker.isRunning():
                return  # pågående sökning/installation – vänta till nästa tick
            if bool(self.settings.get("auto_midnight_update", True)) and (
                should_midnight_auto_update(
                    self.settings.get("last_midnight_auto_update_date", "")
                )
            ):
                import datetime as _dt

                self.settings.set(
                    "last_midnight_auto_update_date",
                    _dt.datetime.now().date().isoformat(),
                )
                self.settings.save()
                log.info("00:00-autouppdatering: söker efter ny release")
                self._check_updates(manual=False, auto_install=True)
                return
            if not should_auto_check(self.settings.get("last_update_check", "")):
                return
        except Exception:
            log.debug("Autosökning av uppdatering hoppades över", exc_info=True)
            return
        self._check_updates(manual=False)

    def _check_updates(
        self, manual: bool = True, auto_install: bool = False
    ) -> None:
        """Starta uppdateringssökning i bakgrunden (knapp/meny = manual).

        ``auto_install=True`` (00:00-regeln): en hittad uppdatering
        installeras direkt och tyst i stället för att bara anmälas.
        """
        if self._update_worker is not None and self._update_worker.isRunning():
            if manual and getattr(self._update_worker, "_mode", "") == "check":
                self._update_check_manual = True
                self._status(tr("update.checking"), "info")
            return
        self._update_check_manual = bool(manual)
        self._update_check_auto_install = bool(auto_install)
        self._set_last_update_check_now()
        if manual:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self._status(tr("update.checking"), "info")
        worker = UpdateWorker(
            "check",
            base_dir=self._base_dir(),
            installed_commit=str(self.settings.get("installed_release_commit", "") or ""),
            installed_fingerprint=str(
                self.settings.get("installed_release_fingerprint", "") or ""
            ),
        )
        worker.checked.connect(self._on_update_checked)
        worker.failed.connect(self._on_update_failed)
        if manual:
            worker.progress.connect(lambda msg: self._status(f"🔄 {msg}", "info"))
        worker.finished.connect(worker.deleteLater)
        self._update_worker = worker
        worker.start()

    def _set_last_update_check_now(self) -> None:
        try:
            from core.github_update import now_iso

            self.settings.set("last_update_check", now_iso())
            self.settings.save()
        except Exception:
            log.debug("Kunde inte spara last_update_check", exc_info=True)
        self._refresh_last_check_label()

    def _refresh_last_check_label(self) -> None:
        label = getattr(self, "_lbl_last_check", None)
        if label is None:
            return
        raw = str(self.settings.get("last_update_check", "") or "").strip()
        if raw:
            label.setText(
                tr("update.last_check", when=raw.replace("T", " ")[:16])
            )
        else:
            label.setText(tr("update.last_check_never"))

    def _restore_update_cursor(self) -> None:
        try:
            while QApplication.overrideCursor() is not None:
                QApplication.restoreOverrideCursor()
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

    def _save_release_fingerprint(self, fingerprint: object, commit_sha: str = "") -> None:
        """Kom ihåg vilken release (fingeravtryck) som är installerad."""
        value = str(fingerprint or "").strip()
        if not value:
            return
        try:
            changed = self.settings.get("installed_release_fingerprint", "") != value
            if changed:
                self.settings.set("installed_release_fingerprint", value)
            if commit_sha and self.settings.get("installed_release_commit", "") != commit_sha:
                self.settings.set("installed_release_commit", commit_sha)
                changed = True
            if changed:
                self.settings.save()
        except Exception:
            log.debug(
                "Kunde inte spara release-fingeravtryck", exc_info=True
            )

    def _remember_installed_release_fingerprint(self, info: Any) -> None:
        """Baselinja fingeravtrycket när installerad release är aktuell.

        Körs bara när sökningen INTE fann något att installera – då är
        den senaste releasen samma som den installerade, och dess
        fingeravtryck sparas så att framtida filändringar i samma
        versionsnummer upptäcks.
        """
        try:
            if (
                getattr(info, "available", False)
                or getattr(info, "error", "")
                or getattr(info, "no_releases", False)
            ):
                return
            fingerprint = str(getattr(info, "fingerprint", "") or "").strip()
            latest = str(getattr(info, "latest_version", "") or "")
            if not fingerprint or not latest:
                return
            from core.github_update import compare_versions

            if compare_versions(latest, APP_VERSION) == 0:
                self._save_release_fingerprint(
                    fingerprint, getattr(info, "commit_sha", "") if getattr(info, "files_compared", False) else "")
        except Exception:
            log.debug("Baselinja release-fingeravtryck hoppades över",
                      exc_info=True)

    def _refresh_pending_update_banner(self) -> None:
        frame = getattr(self, "_pending_update_frame", None)
        lbl = getattr(self, "_pending_update_label", None)
        if frame is None or lbl is None:
            return
        info = self._pending_update_info
        if info is None or not getattr(info, "available", False):
            frame.setVisible(False)
            return
        build_id = str(getattr(info, "build_id", "") or "").strip()
        build_part = f" (bygg {build_id})" if build_id else ""
        lbl.setText(
            tr(
                "update.pending_banner",
                latest=getattr(info, "latest_version", APP_VERSION),
                build_part=build_part,
            )
        )
        frame.setVisible(True)

    def _on_update_checked(self, info: Any) -> None:
        self._restore_update_cursor()
        self._update_worker = None
        manual = self._update_check_manual
        auto_install = bool(getattr(self, "_update_check_auto_install", False))
        self._update_check_auto_install = False
        if getattr(info, "available", False):
            self._pending_update_info = info
            # Ny release funnen = frågan får ställas en gång igen.
            self._pending_update_prompted = False
            self._refresh_pending_update_banner()
            self._status(
                tr(
                    "update.status_files_changed"
                    if getattr(info, "same_version_files_changed", False)
                    else "update.status_available",
                    latest=info.latest_version,
                ),
                "success",
            )
            if auto_install:
                # 00:00-regeln: installera direkt och tyst, utan dialoger.
                log.info(
                    "00:00-autouppdatering: installerar bygg=%s",
                    getattr(info, "build_id", ""),
                )
                self._install_update(info, silent=True)
            elif manual:
                self._prompt_update_install(info)
            else:
                log.info("Tyst autosökning: uppdatering finns, bygg=%s", getattr(info, "build_id", ""))
            return
        self._pending_update_info = None
        self._refresh_pending_update_banner()
        self._remember_installed_release_fingerprint(info)
        self._status_reset()
        if getattr(info, "no_releases", False):
            if manual:
                QMessageBox.information(
                    self,
                    tr("update.title"),
                    tr("update.no_releases", repo_url=GITHUB_REPO_URL),
                )
        elif getattr(info, "error", ""):
            if manual:
                QMessageBox.warning(
                    self,
                    tr("update.title"),
                    tr("update.check_failed", error=info.error),
                )
            else:
                log.info("Autosökning: %s", info.error)
        elif manual:
            QMessageBox.information(
                self,
                tr("update.title"),
                tr("update.up_to_date", current=APP_VERSION),
            )

    def _prompt_update_install(self, info: Any) -> None:
        """Fråga om en hittad uppdatering ska installeras nu."""
        from core.github_update import extract_latest_release_notes

        raw_notes = (getattr(info, "notes", "") or "").strip()
        build_id = str(getattr(info, "build_id", "") or "").strip()
        notes = (
            extract_latest_release_notes(raw_notes, build_id=build_id, max_chars=750)
            or getattr(info, "name", "")
            or getattr(info, "tag", "")
        )
        meta_lines: List[str] = []
        changed_files = list(getattr(info, "changed_files", None) or [])
        if changed_files:
            meta_lines.append(tr("update.changed_count", count=len(changed_files)))
        if getattr(info, "files_compared", False) or getattr(info, "archive_sha256", ""):
            meta_lines.append(tr("update.summary_meta"))
        if meta_lines:
            notes = "\n".join(meta_lines) + "\n\n" + notes

        box = QMessageBox(self)
        files_changed = bool(
            getattr(info, "same_version_files_changed", False)
        )
        box.setWindowTitle(
            tr(
                "update.files_changed_title"
                if files_changed
                else "update.available_title"
            )
        )
        box.setText(
            tr(
                "update.files_changed_text"
                if files_changed
                else "update.available_text",
                latest=info.latest_version,
                current=APP_VERSION,
                notes=notes,
            )
        )
        details: List[str] = [
            f"Version: {getattr(info, 'latest_version', '')} ({getattr(info, 'tag', '')})",
        ]
        if build_id:
            details.append(f"Byggstämpel (BUILD_ID): {build_id}")
        commit_sha = str(getattr(info, "commit_sha", "") or "")
        if commit_sha:
            details.append(f"Release-commit: {commit_sha}")
        archive_sha = str(getattr(info, "archive_sha256", "") or "")
        if archive_sha:
            details.append(f"Arkivets SHA-256: {archive_sha}")
        if changed_files:
            details.append(f"\nÄndrade/nya appfiler ({len(changed_files)}):")
            for rel_path in changed_files[:60]:
                details.append(f"  • {rel_path}")
            if len(changed_files) > 60:
                details.append(f"  … och {len(changed_files) - 60} till")
        if raw_notes:
            details.append("\nVersionsanteckningar:\n" + raw_notes[:4000])
        box.setDetailedText("\n".join(details))

        btn_install = box.addButton(
            tr("update.install"), QMessageBox.ButtonRole.AcceptRole
        )
        btn_page = box.addButton(
            tr("update.release_page"), QMessageBox.ButtonRole.ActionRole
        )
        box.addButton(tr("update.later"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is btn_install:
            self._pending_update_info = None
            self._refresh_pending_update_banner()
            self._install_update(info)
        elif clicked is btn_page:
            self._open_url(info.html_url or f"{GITHUB_REPO_URL}/releases")

    def _notify_update_via_tray(self, info: Any) -> None:
        """Tray-notis om ny version (när fönstret är dolt i trayen)."""
        tray = getattr(self, "_tray_ref", None)
        notify = getattr(tray, "show_notification", None)
        if callable(notify):
            try:
                notify(
                    tr("update.tray_title"),
                    tr(
                        "update.tray_files_changed_text"
                        if getattr(
                            info, "same_version_files_changed", False
                        )
                        else "update.tray_text",
                        latest=getattr(info, "latest_version", ""),
                    ),
                )
                return
            except Exception:
                log.debug("Tray-notis om uppdatering misslyckades", exc_info=True)
        log.info(
            "Ny version %s tillgänglig (visas vid nästa fönsteröppning).",
            getattr(info, "latest_version", "?"),
        )

    def _maybe_prompt_pending_update(self) -> None:
        """Visa uppskjuten installationsfråga när fönstret blivit synligt.

        Uppdateringen får inte fastna i tyst läge: när en release väl är
        funnen ska den gå att installera med ett klick, även om sökningen
        gjordes automatiskt. Frågan ställs en gång per funnen release –
        aldrig i en loop, aldrig medan appen ligger i trayen.
        """
        info = self._pending_update_info
        if info is None or not self.isVisible():
            return
        if getattr(self, "_pending_update_prompted", False):
            return
        if not getattr(info, "available", False):
            return
        if getattr(self, "_update_check_auto_install", False):
            return
        self._pending_update_prompted = True
        # Frågan ställs när fönstret syns – oavsett om sökningen var manuell
        # eller tyst. ``_update_check_manual`` styr bara om sökningen visade
        # statusrad, inte om en funnen release får installeras.
        self._prompt_update_install(info)

    def _install_update(self, info: Any, silent: bool = False) -> None:
        """Ladda ner + installera vald release i bakgrunden.

        ``silent=True`` (00:00-regeln): ingen förladdningsdialog, inga
        varningsrutor – lyckad installation tar bort backupen, sparar
        arbetsläget och startar om tyst; fel loggas bara.
        """
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        if self._worker is not None and self._worker.isRunning():
            log.info("Godkänd uppdatering väntar tills sändningen är klar")
            QTimer.singleShot(
                5000, lambda: self._install_update(info, silent=silent)
            )
            return
        self._update_install_active = True
        self._update_install_silent = bool(silent)
        if silent:
            self._pending_update_info = None
            self._refresh_pending_update_banner()
            self._update_progress = None
            worker = UpdateWorker("install", info=info, base_dir=self._base_dir())
            worker.installed.connect(self._on_update_installed)
            worker.failed.connect(self._on_update_failed)
            worker.progress.connect(
                lambda msg: log.debug("00:00-uppdatering: %s", msg)
            )
            worker.finished.connect(worker.deleteLater)
            self._update_worker = worker
            worker.start()
            return
        progress = QProgressDialog(
            tr("update.downloading", latest=getattr(info, "latest_version", "")),
            None, 0, 0, self,
        )
        progress.setWindowTitle(tr("update.title"))
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setCancelButton(None)
        progress.show()
        self._update_progress = progress
        worker = UpdateWorker("install", info=info, base_dir=self._base_dir())
        worker.installed.connect(self._on_update_installed)
        worker.failed.connect(self._on_update_failed)
        worker.progress.connect(progress.setLabelText)
        worker.finished.connect(worker.deleteLater)
        self._update_worker = worker
        worker.start()

    def _close_update_progress(self) -> None:
        if self._update_progress is not None:
            try:
                self._update_progress.close()
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)
            self._update_progress = None

    def _show_update_failure(self, details: str) -> None:
        """Visa uppdateringsfelet läsbart i stället för en avklippt QMessageBox.

        Den tekniska raden kan vara lång (t.ex. en lista med filnamn) och
        klipptes tidigare mitt i ett ord. Nu visas en kort förklaring först
        och hela texten bakom "Visa detaljer", där den också går att kopiera.
        """
        text = str(details or "").strip()
        log.error("Uppdateringen misslyckades: %s", text[:500])
        try:
            dialog = UpdateFailureDialog(
                self, details=text, theme_engine=getattr(self, "_style", None)
            )
            # (#F66) En modal ruta i ett dolt eller minimerat fönster blockerar
            # hela uppdateringsflödet utan att någon kan stänga den – och då
            # kan den automatiska omstarten aldrig komma igång. Då visas
            # felet icke-modalt i stället, med besked i statusraden.
            if self.isVisible() and not self.isMinimized():
                dialog.exec()
            else:
                dialog.setModal(False)
                dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
                dialog.show()
                self._status(tr("update.failed_short"), "warning")
                log.warning(
                    "Uppdateringsfelet visas icke-modalt: fönstret är dolt/minimerat"
                )
        except Exception:
            # Sista utväg: hellre en enkel ruta än ingen information alls.
            log.debug("Kunde inte visa uppdateringsfelet grafiskt", exc_info=True)
            QMessageBox.warning(
                self, tr("update.failed_title"), f"{tr('update.failed_short')}\n\n{text}"
            )

    def _on_update_installed(self, result: Any) -> None:
        self._update_install_active = False
        self._close_update_progress()
        self._completed_update_worker = self._update_worker
        self._update_worker = None
        result = result if isinstance(result, dict) else {}
        copied = len(result.get("copied") or [])
        errors = result.get("errors") or []
        if copied == 0 or errors:
            err_text = "\n".join(str(e) for e in errors[:8])
            if result.get("rolled_back"):
                err_text += tr("update.rolled_back_note")
            if getattr(self, "_update_install_silent", False):
                # 00:00-regeln: aldrig modaler – logga och fortsätt tyst.
                log.error("00:00-autouppdatering misslyckades: %s", err_text)
                self._status(
                    tr("update.install_failed", error=err_text), "warning"
                )
                return
            self._show_update_failure(err_text)
            return
        self._pending_update_info = None
        self._refresh_pending_update_banner()
        # Den nyss installerade releasen är nu baslinjen för framtida
        # filändringar i samma versionsnummer.
        self._save_release_fingerprint(result.get("fingerprint"), str(result.get("commit_sha") or ""))
        self._last_installed_file_count = copied
        if getattr(self, "_update_install_silent", False):
            log.info(
                "00:00-autouppdatering klar: %s fil(er) installerade, backup rensad",
                copied,
            )
        self._update_install_silent = False
        self._status(tr("update.installed_title"), "success")
        self._finish_update_restart()

    def _update_session_path(self):
        return Path(self.settings.settings_path).parent / "update-session.json"

    def _finish_update_restart(self):
        completed = getattr(self, "_completed_update_worker", None)
        if completed is not None:
            try:
                if completed.isRunning():
                    QTimer.singleShot(100, self._finish_update_restart)
                    return
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)
            self._completed_update_worker = None
        # (#F62) En beställd omstart får inte fastna i oändlig väntan: en
        # pågående sändning eller en kvarglömd dialog ska fördröja omstarten,
        # inte stoppa den för alltid. Efter två minuter startar vi ändå, och
        # det står i loggen varför.
        waiting_for_worker = self._worker is not None and self._worker.isRunning()
        waiting_for_modal = QApplication.activeModalWidget() is not None
        if waiting_for_worker or waiting_for_modal:
            deadline = getattr(self, "_update_restart_deadline", None)
            if deadline is None:
                deadline = time.monotonic() + self.UPDATE_RESTART_MAX_WAIT_S
                self._update_restart_deadline = deadline
            if time.monotonic() < deadline:
                QTimer.singleShot(5000, self._finish_update_restart)
                return
            log.warning(
                "Omstarten väntade %s s på %s – startar ändå",
                int(self.UPDATE_RESTART_MAX_WAIT_S),
                "pågående sändning" if waiting_for_worker else "en öppen dialog",
            )
            modal = QApplication.activeModalWidget()
            if modal is not None:
                try:
                    modal.close()
                except Exception:
                    log.debug("Kunde inte stänga modaldialogen före omstart", exc_info=True)
        self._update_restart_deadline = None
        try:
            from core.update_session import save_session
            params = self._gather_send_params()
            # Explicit allowlist: never persist SMTP credentials.
            state = {"template_name": params["template_name"],
                     "subject": params["subject"], "body": params["body_plain"],
                     "free_text": params["free_text"], "replacements": params["replacements"],
                     "no_vin": bool(params.get("no_vin", self._is_no_vin_checked())),
                     "to": params["recipients_to"], "bcc": params["recipients_bcc"],
                     "to_lang": params["recipients_to_lang"], "bcc_lang": params["recipients_bcc_lang"],
                     "attachment_paths": params["attachments"],
                     "profile_id": params["sender_profile_id"], "tab": self.tabs.currentIndex()}
            save_session(self._update_session_path(), state)
        except Exception:
            # (#F62) Arbetsläget är en bekvämlighet – uppdateringen är klar och
            # måste få startas om även om sessionsfilen inte kunde skrivas.
            log.exception("Kunde inte spara arbetsläget före omstart – startar om ändå")
        os.environ["EMAILAPP_RELAUNCH_BACKGROUND"] = "1" if not self.isVisible() or self.isMinimized() else "0"
        # Automatisk omstart efter ALLA uppdateringar (standard på). Stängs
        # det av visar vi en tydlig uppmaning i stället för att tyst låta
        # användaren sitta kvar med gamla filer i minnet.
        if not bool(self.settings.get("auto_restart_after_update", True)):
            log.info("Automatisk omstart avstängd – uppdateringen kräver manuell omstart")
            self._status(
                tr(
                    "update.restart_manual_hint",
                    count=int(getattr(self, "_last_installed_file_count", 0) or 0),
                ),
                "warning",
            )
            return
        self._restart_app(reason="update")

    def _restore_update_session(self):
        from core.update_session import read_session
        path = self._update_session_path()
        try:
            state = read_session(path)
            if state is None:
                return
            index = self._send_profile_combo.findData(state.get("profile_id", ""))
            if index >= 0:
                self._send_profile_combo.setCurrentIndex(index)
            if self._tpl_index_of(str(state.get("template_name", ""))) < 0:
                self._last_tpl = None
                self._tpl_combo.setCurrentIndex(-1)
            previous_rows = self._history_rows
            try:
                if "no_vin" in state:
                    self.settings.set("no_vin_checked", bool(state.get("no_vin", False)))
                self._history_rows = [state]
                self._clr_att()
                self._free_edit.clear()
                self._open_history_for_edit(0)
                if "no_vin" in state:
                    no_vin_val = bool(state.get("no_vin", False))
                    self.settings.set("no_vin_checked", no_vin_val)
                    cb = getattr(self, "_no_vin_cb", None)
                    if cb is not None:
                        try:
                            cb.setChecked(no_vin_val)
                        except RuntimeError:
                            self._no_vin_cb = None
                self.tabs.setCurrentIndex(max(0, min(int(state.get("tab", 0)), self.tabs.count() - 1)))
            finally:
                self._history_rows = previous_rows
            path.unlink()
            self._restored_update_session = True
            log.info("Arbetsläge återställt efter tyst uppdateringsomstart")
        except Exception:
            log.exception("Kunde inte återställa arbetsläge; sessionsfilen behålls")

    def _show_draft_saved_indicator(self, when: Optional[str] = None) -> None:
        """Visa en tyst "Utkast sparat HH:MM"-notis som försvinner själv.

        Notisen ligger i en egen statuswidget, så den skriver aldrig över
        huvudstatusen (t.ex. "Skickar…") och kräver ingen dialog.
        """
        label = getattr(self, "_sb_draft", None)
        if label is None:
            return
        stamp = when or datetime.datetime.now().strftime("%H:%M")
        try:
            label.setText(f"💾 Utkast sparat {stamp}")
        except RuntimeError:
            self._sb_draft = None
            return
        timer = getattr(self, "_draft_saved_timer", None)
        if timer is not None:
            timer.start(6000)

    def _clear_draft_saved_indicator(self) -> None:
        label = getattr(self, "_sb_draft", None)
        if label is None:
            return
        try:
            label.setText("")
        except RuntimeError:
            self._sb_draft = None

    def _draft_path(self):
        return self._base_dir() / ".data" / "compose-draft.json"

    def _draft_snapshot(self):
        return {"template_name": self._tpl_combo.currentText(),
                "subject": self._subject.text(), "body": self._editor.toPlainText(),
                "free_text": self._free_edit.toPlainText(), "replacements": self._get_ph(),
                "no_vin": self._is_no_vin_checked(),
                "to": self._list_items(self._to_list), "bcc": self._list_items(self._bcc_list),
                "to_lang": self._list_langs(self._to_list), "bcc_lang": self._list_langs(self._bcc_list),
                "attachment_paths": list(self._attachments),
                "profile_id": self._send_profile_combo.currentData() or ""}

    #: Frågan om återställt utkast visas EN gång per appkörning.
    _draft_prompt_shown = False

    @staticmethod
    def _has_compose_content(state) -> bool:
        """True bara om utkastet innehåller något användaren faktiskt skrivit.

        Tomma fält (mallval, tomma listor, förinställda dropdowns) räknas
        inte – annars sparar appen ett "utkast" direkt vid start och
        frågar om det varje gång.
        """
        if not isinstance(state, dict):
            return False
        for key in ("subject", "body", "free_text"):
            if str(state.get(key) or "").strip():
                return True
        for key in ("to", "bcc", "attachment_paths"):
            if list(state.get(key) or []):
                return True
        return False

    def showEvent(self, event):  # noqa: N802 - Qt-namn
        """Visa frågan om sparat utkast direkt när fönstret blir synligt.

        Frågan ställs då en enda gång (via ``_autosave_draft``) i stället
        för att vänta på autosparningstimern – och aldrig igen under
        samma appkörning.
        """
        super().showEvent(event)
        if getattr(self, "_draft_pending", False) and not getattr(
            self, "_draft_prompt_shown", False
        ):
            QTimer.singleShot(300, self._autosave_draft)

    def _setup_draft_autosave(self):
        self._draft_pending = False
        self._draft_last = None
        self._draft_prompt_shown = False
        if not getattr(self, "_restored_update_session", False):
            existing = self._draft_path()
            if existing.exists():
                from core.compose_draft import read_draft

                try:
                    saved = read_draft(existing)
                except Exception:
                    saved = None
                if saved is not None and self._has_compose_content(saved):
                    self._draft_pending = True
                else:
                    # Tomt/trasigt utkast: släng det tyst i stället för att
                    # fråga användaren om något som inte innehåller något.
                    existing.unlink(missing_ok=True)
                    log.info("Tomt eller oläsbart utkast rensades vid start")
            self._draft_last = self._draft_snapshot()
        self._draft_timer = QTimer(self)
        self._draft_timer.setTimerType(Qt.TimerType.CoarseTimer)
        self._draft_timer.timeout.connect(self._autosave_draft)
        # Autosparning är billig och tyst: 10 s räcker och ger färre
        # timer-väckningar (energisnålare) än var 2:a sekund.
        self._draft_timer.start(10_000)
        QApplication.instance().aboutToQuit.connect(self._save_draft_at_exit)

    def _save_draft_at_exit(self):
        # Spara bara det användaren faktiskt skrivit, och aldrig medan en
        # sändning pågår (då ägs innehållet av sändningen).
        if getattr(self, "_send_busy", False):
            return
        try:
            state = self._draft_snapshot()
        except Exception:
            return
        if self._has_compose_content(state):
            try:
                from core.compose_draft import save_draft

                save_draft(self._draft_path(), state)
            except Exception:
                log.debug("Kunde inte spara utkast vid avslut", exc_info=True)
        else:
            try:
                self._draft_path().unlink(missing_ok=True)
            except OSError:
                log.debug("undantag ignorerat", exc_info=True)

    def _autosave_draft(self):
        """Tyst autosparning – och EN fråga om ett sparat utkast finns.

        Tjatfix: frågan ställs bara en gång per appkörning, endast när
        fönstret syns och är aktivt, aldrig medan en sändning pågår, och
        flaggan nollställs alltid (även vid fel) så att frågan inte kan
        komma tillbaka varannan sekund.
        """
        from core.compose_draft import read_draft, save_draft

        if getattr(self, "_send_busy", False):
            return
        if self._draft_pending:
            if getattr(self, "_draft_failed", False) or self._draft_prompt_shown:
                return
            if not self.isVisible() or self.isMinimized() or not self.isActiveWindow():
                return
            if QApplication.activeModalWidget() is not None:
                return
            self._draft_prompt_shown = True
            try:
                answer = QMessageBox.question(self, "Sparat utkast",
                    "Ett autosparat utkast finns. Återställa det?\n"
                    "Ja återställer. Nej kastar det sparade utkastet. Inget skickas automatiskt.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes)
                if answer == QMessageBox.StandardButton.Yes:
                    state = read_draft(self._draft_path())
                    if state is not None:
                        self._restore_compose_draft(state)
                else:
                    self._draft_path().unlink(missing_ok=True)
                    self._status("Sparat utkast kastades.", "info")
            except Exception:
                log.exception("Kunde inte återställa utkast")
            finally:
                # Frågan ställs aldrig igen under samma appkörning.
                self._draft_pending = False
                # Markören sätts efter återställningen så att det just
                # återställda innehållet inte sparas om direkt igen.
                try:
                    self._draft_last = self._draft_snapshot()
                except Exception:
                    self._draft_last = None
            return
        try:
            state = self._draft_snapshot()
            if state == self._draft_last:
                return
            self._draft_last = state
            if not self._has_compose_content(state):
                # Inget att spara – ta bort ett gammalt utkast i stället.
                self._draft_path().unlink(missing_ok=True)
                return
            save_draft(self._draft_path(), state)
            self._show_draft_saved_indicator()
        except Exception:
            if not getattr(self, "_draft_failed", False):
                log.exception("Kunde inte spara utkast")
                self._status("Utkast kunde inte sparas. Tidigare fil behålls.", "error")
            self._draft_failed = True

    def _restore_compose_draft(self, state):
        index = self._send_profile_combo.findData(state.get("profile_id", ""))
        if index >= 0:
            self._send_profile_combo.setCurrentIndex(index)
        index = self._tpl_index_of(state.get("template_name", ""))
        self._tpl_combo.setCurrentIndex(index)
        if index >= 0:
            self._on_tpl_sel(state["template_name"])
        else:
            self._last_tpl = None
        self._subject.setText(state.get("subject", ""))
        self._editor.setPlainText(state.get("body", ""))
        self._free_edit.setPlainText(state.get("free_text", ""))
        self.settings.set("no_vin_checked", bool(state.get("no_vin", False)))
        self.settings.set("replacements_values", state.get("replacements", {}))
        self._rebuild_ph()
        for target in ("to", "bcc"):
            getattr(self, "_" + target + "_list").clear()
            for email in state.get(target, []):
                self._add_recipient(target, email=email, show_warning=False,
                    lang=state.get(target + "_lang", {}).get(email, "sv"))
        self._clr_att()
        paths = state.get("attachment_paths", [])
        added = self._add_attachment_paths(paths)
        self._refresh_preview()
        self.select_tab("send")
        self._status(f"Utkast återställt. {len(paths) - added} bilagor saknas/ignorerades.", "warning" if added != len(paths) else "success")

    def _discard_sent_draft(self):
        self._draft_path().unlink(missing_ok=True)
        self._draft_pending = False
        self._draft_last = self._draft_snapshot()
        self._clear_draft_saved_indicator()

    def _on_update_failed(self, message: str) -> None:
        self._update_install_active = False
        was_install = self._update_progress is not None
        silent_install = bool(getattr(self, "_update_install_silent", False))
        self._close_update_progress()
        self._restore_update_cursor()
        self._update_worker = None
        if silent_install:
            # 00:00-regeln: tyst felhantering, ingen modal dialog.
            self._update_install_silent = False
            log.error("00:00-autouppdatering misslyckades: %s", message)
            self._status(
                tr("update.install_failed", error=str(message)), "warning"
            )
        elif was_install:
            QMessageBox.warning(
                self, tr("update.title"),
                tr("update.install_failed", error=str(message)),
            )
        elif self._update_check_manual:
            QMessageBox.warning(
                self, tr("update.title"),
                tr("update.check_failed", error=str(message)),
            )
        else:
            log.info("Autosökning misslyckades: %s", message)

    # ────────────────────────────────────────────────────────────────
    # (v5.4) Donation, språkbyte, omstart, Om-dialog
    # ────────────────────────────────────────────────────────────────

    def _open_url(self, url: str) -> bool:
        """Öppna URL i webbläsaren (via ui.donate-hjälparen)."""
        try:
            from ui.donate import open_url_in_browser

            return open_url_in_browser(str(url))
        except Exception:
            try:
                return bool(QDesktopServices.openUrl(QUrl(str(url))))
            except Exception:
                log.warning("Kunde inte öppna URL: %s", url, exc_info=True)
                return False

    def _donation_url_setting(self) -> str:
        if hasattr(self.settings, "get_donation_url"):
            return self.settings.get_donation_url()
        return str(self.settings.get("donation_url", "") or "")

    def _open_usage_license(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Licens – E-postofferten')
        layout = QVBoxLayout(dialog)
        text = QTextBrowser()
        try:
            text.setPlainText((Path(__file__).resolve().parents[1] / 'LICENSE').read_text(encoding='utf-8'))
        except OSError:
            text.setPlainText('Licensfilen saknas. Hämta hela releasen från GitHub.')
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(700, 560)
        from ui.screen_fit import fit_window
        fit_window(dialog)
        dialog.exec()

    def _open_donate(self) -> None:
        """Open the shared donation dialog with fixed recipients."""
        try:
            from ui.donate import DonateDialog
        except Exception:
            log.warning("Donationsdialogen kunde inte laddas", exc_info=True)
            return
        DonateDialog(self).exec()

    def _open_paypal_donation(self) -> None:
        from core.donate import DEFAULT_PAYPAL_URL
        self._open_url(DEFAULT_PAYPAL_URL)

    def _open_kofi_donation(self) -> None:
        from core.donate import DEFAULT_KOFI_URL
        self._open_url(DEFAULT_KOFI_URL)

    def _open_donation_page(self) -> None:
        """Open the fixed, in-app support dialog, never a settings override."""
        self._open_donate()

    def _set_ui_language(self, language: str) -> None:
        """Byt UI-språk (sv/en), spara och erbjud omstart."""
        lang = normalize_language(language)
        current_setting = normalize_language(self.settings.get("language", "sv"))
        if lang == i18n_get_language() and lang == current_setting:
            return
        self.settings.set("language", lang)
        try:
            self.settings.save()
        except Exception:
            log.debug("Kunde inte spara språkvalet", exc_info=True)
        i18n_set_language(lang)
        self._prompt_restart_for_language(lang)

    def _prompt_restart_for_language(self, lang: str) -> None:
        name = tr("language.en") if lang == "en" else tr("language.sv")
        reply = QMessageBox.question(
            self,
            tr("language.changed_title"),
            tr("language.changed_text", language=name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._restart_app()

    #: Hur länge en beställd omstart väntar på pågående arbete (sekunder).
    UPDATE_RESTART_MAX_WAIT_S = 120

    def _restart_app(self, reason: str = "manual") -> None:
        """Be main.pyw starta en ny instans EFTER att denna stängt rent.

        Sätter EMAILAPP_RELAUNCH=1 och avslutar event-loopen; städning
        (settings, tray, single-instance-låset) sker i main.pyw:s
        finally – först därefter spawnas ersättaren, så låset aldrig
        krockar med den nya instansen.
        """
        app = QApplication.instance()
        if app is None:
            QMessageBox.warning(self, tr("app.window_title"), tr("restart.failed"))
            return
        os.environ["EMAILAPP_RELAUNCH"] = "1"
        # (#F62) Skriv kvittot INNAN appen stänger. Den nya instansen läser
        # det vid start och loggar om den förväntade builden – den som ligger
        # på disk efter uppdateringen – verkligen kör. Utan kvitto skulle en
        # omstart till gamla filer se ut som en lyckad uppdatering.
        try:
            from core import relaunch as relaunch_mod

            relaunch_mod.log_launch_chain(
                self._base_dir(), log, reason=f"omstart:{reason}",
                pythonw=relaunch_mod.find_pythonw(),
            )
            expected = relaunch_mod.installed_build_id(self._base_dir()) or APP_BUILD_ID
            relaunch_mod.write_pending_relaunch(
                self._base_dir(),
                expected_build=expected,
                running_build=APP_BUILD_ID,
                reason=reason,
            )
            log.info(
                "Omstart begärd (%s): förväntar bygg %s, kör bygg %s",
                reason,
                expected,
                APP_BUILD_ID,
            )
            # Övervakaren startas redan nu: den väntar på att den här
            # processen dör och startar appen om ersättaren aldrig pulsar.
            # På så sätt finns reserven även om avslutningen kraschar.
            relaunch_mod.start_watchdog(
                self._base_dir(),
                pythonw=relaunch_mod.find_pythonw(),
                wait_pid=os.getpid(),
            )
        except Exception:
            log.debug("Kunde inte skriva omstartskvittot", exc_info=True)
        # Stängning till brickan får ALDRIG stoppa en beställd omstart
        # (t.ex. efter en uppdatering). Flaggan gör att closeEvent
        # accepterar stängningen i stället för att bara gömma fönstret.
        self._restarting_for_relaunch = True
        self._save_draft_at_exit()
        try:
            self.save_geometry()
        except Exception:
            log.debug("Kunde inte spara geometri vid omstart", exc_info=True)
        try:
            self._close_update_progress()
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        try:
            self.hide()
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        log.info("Omstart begärd (EMAILAPP_RELAUNCH=1) – avslutar instansen.")
        app.exit(0)

    def _show_about(self) -> None:
        """Om-dialog med version + skarp logotyp + genvägar till GitHub och donation."""
        box = QMessageBox(self)
        box.setWindowTitle(tr("about.title"))
        try:
            from core.app_icon import get_brand_mark_pixmap

            dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
            mark = get_brand_mark_pixmap(size=72, dpr=dpr)
            if mark is not None and not mark.isNull():
                box.setIconPixmap(mark)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        box.setText(
            tr("about.text", version=APP_VERSION, repo_url=GITHUB_REPO_URL)
        )
        btn_donate = box.addButton(
            tr("toolbar.donate"), QMessageBox.ButtonRole.ActionRole
        )
        btn_github = box.addButton(
            tr("donate.github_btn"), QMessageBox.ButtonRole.ActionRole
        )
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        clicked = box.clickedButton()
        if clicked is btn_donate:
            self._open_donate()
        elif clicked is btn_github:
            self._open_url(GITHUB_REPO_URL)

    def _on_tab_changed(self, index: int) -> None:
        self._sync_view_menu()
        # (v5.4) Nyckelbaserat (språkoberoende) i stället för svensk
        # fliktext – med text-fallback om nycklarna saknas.
        keys = getattr(self, "_tab_keys", []) or []
        key = keys[index] if 0 <= index < len(keys) else ""
        if not key:
            text = self.tabs.tabText(index).lower()
            key = _TAB_ALIASES.get(text.split()[-1] if text.split() else "", "")
        if key == "contacts":
            self._reload_contacts_tab()
        elif key == "history":
            self._refresh_history()
        elif key == "logs":
            self._refresh_log()
        elif key == "templates":
            self._refresh_template_tools_list()

    # ────────────────────────────────────────────────────────────────
    # 4-STEGS WIZARD
    # ────────────────────────────────────────────────────────────────

    def _build_send_wizard_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        inner = QWidget()
        layout = QVBoxLayout(inner)
        # Minimalt scrollande: tighta marginaler och litet mellanrum.
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(8)

        self._wizard_scroll = scroll
        self._wizard_steps: List[QWidget] = []

        self._add_step(
            layout, "①", "📝", tr("step1.title"), tr("step1.hint"),
            "step-blue",
        )
        step1 = self._build_step_mail()
        layout.addWidget(step1)
        self._wizard_steps.append(step1)

        self._add_step(
            layout,
            "②",
            "🖼️",
            tr("step2.title"),
            tr("step2.hint"),
            "step-orange",
        )
        step2 = self._build_step_attachments()
        layout.addWidget(step2)
        self._wizard_steps.append(step2)

        self._add_step(
            layout,
            "③",
            "📬",
            tr("step3.title"),
            tr("step3.hint"),
            "step-green",
        )
        step3 = self._build_step_recipients()
        layout.addWidget(step3)
        self._wizard_steps.append(step3)

        self._add_step(
            layout,
            "④",
            "🚀",
            tr("step4.title"),
            tr("step4.hint"),
            "step-red",
        )
        step4 = self._build_step_send()
        layout.addWidget(step4)
        self._wizard_steps.append(step4)

        layout.addStretch()
        scroll.setWidget(inner)

        self._scan_tpls()
        self._load_default_recipients()
        return scroll

    def _add_step(
        self,
        layout: QVBoxLayout,
        number: str,
        emoji: str,
        title: str,
        hint: str,
        css_class: str,
    ) -> None:
        # Kompakt stegrad (minimalt scrollande): en rad, liten höjd.
        frame = QFrame()
        frame.setProperty("cssClass", css_class)
        frame.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        step_layout = QHBoxLayout(frame)
        step_layout.setContentsMargins(14, 5, 14, 5)
        step_layout.setSpacing(10)

        label = QLabel(f"{number}  {emoji}  {title}")
        label.setStyleSheet(
            "color: #FFFFFF; font-size: 12pt; font-weight: bold; "
            "background: transparent;"
        )
        step_layout.addWidget(label)

        hint_label = QLabel(hint)
        hint_label.setStyleSheet(
            "color: #FFFFFF; background: transparent; font-size: 9pt;"
        )
        hint_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        # Ingen radbrytning: långa hintar får ellipsis i stället för extra höjd.
        hint_label.setWordWrap(False)
        hint_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        hint_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        step_layout.addWidget(hint_label, stretch=1)

        layout.addWidget(frame)

    # ── Steg 1: mall ───────────────────────────────────────────────
    def _build_step_mail(self) -> QWidget:
        card = QFrame()
        card.setProperty("cssClass", "card")
        outer = QVBoxLayout(card)
        # Luftigt men fortfarande kompakt: inget fält ska kännas trångt och
        # inget ska behöva skrollas fram i onödan.
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)

        from ui.responsive import WrapLayout
        top = WrapLayout()
        top.addWidget(QLabel("Mall:"))

        self._tpl_combo = QComboBox()
        self._tpl_combo.setMinimumWidth(240)
        self._tpl_combo.setMinimumHeight(32)
        self._tpl_combo.setToolTip("Välj mall – glastypen förvaljs på Vindruta")
        self._tpl_combo.currentTextChanged.connect(self._on_tpl_sel)
        top.addWidget(self._tpl_combo)

        # (#F54) Stjärnmärk mallen så att den hamnar överst i listan.
        self._btn_favorite = QPushButton("☆")
        self._btn_favorite.setMinimumWidth(40)
        self._btn_favorite.setMinimumHeight(32)
        self._btn_favorite.setAccessibleName("Favoritmall")
        self._btn_favorite.setToolTip(
            "Stjärnmärk mallen – favoriterna ligger överst i listan"
        )
        self._btn_favorite.clicked.connect(self._toggle_favorite_template)
        top.addWidget(self._btn_favorite)

        btn_scan = QPushButton("🔄 Sök")
        btn_scan.clicked.connect(self._scan_tpls)
        top.addWidget(btn_scan)

        btn_dir = QPushButton("📂 Öppna mapp")
        btn_dir.clicked.connect(self._open_tpl_dir)
        top.addWidget(btn_dir)

        self._tpl_badge = QLabel("⏳ Ingen mall vald")
        self._tpl_badge.setProperty("cssClass", "pill")
        top.addWidget(self._tpl_badge)
        outer.addLayout(top)

        # (#F65) Är mallen bunden till vissa profiler visas det direkt här.
        self._tpl_binding_label = QLabel("")
        self._tpl_binding_label.setWordWrap(True)
        self._tpl_binding_label.setProperty("cssClass", "subtext")
        self._tpl_binding_label.setVisible(False)
        outer.addWidget(self._tpl_binding_label)
        self._template_bcc_label = QLabel()
        self._template_bcc_label.setWordWrap(True)
        outer.addWidget(self._template_bcc_label)

        recipient_row = WrapLayout()
        recipient_row.addWidget(QLabel('Mallens mottagare:'))
        self._template_recipient_combo = QComboBox()
        self._template_recipient_combo.setMinimumWidth(180)
        recipient_row.addWidget(self._template_recipient_combo)
        self._template_recipient_add = QPushButton('Lägg till mottagare')
        self._template_recipient_add.clicked.connect(self._add_template_recipient)
        recipient_row.addWidget(self._template_recipient_add)
        link_recipients = QPushButton('Koppla adresser…')
        link_recipients.clicked.connect(self._edit_template_recipients)
        recipient_row.addWidget(link_recipients)
        outer.addLayout(recipient_row)

        subject_row = QHBoxLayout()
        subject_row.setSpacing(10)
        subject_label = QLabel("Ämne:")
        subject_label.setMinimumWidth(70)
        subject_row.addWidget(subject_label)
        self._subject = QLineEdit()
        self._subject.setPlaceholderText("Skriv ämnesrad…")
        self._subject.setMinimumHeight(32)
        self._subject.setClearButtonEnabled(True)
        self._subject.setToolTip("Ämnesraden – ::ruta:: m.fl. fylls i automatiskt")
        self._subject.textChanged.connect(self._schedule_preview_refresh)
        # (#F60) Ämnesförslag från tidigare utskick.
        self._subject_completer = QCompleter([], self)
        self._subject_completer.setCaseSensitivity(
            Qt.CaseSensitivity.CaseInsensitive
        )
        self._subject_completer.setFilterMode(
            Qt.MatchFlag.MatchContains
        )
        self._subject_completer.setMaxVisibleItems(10)
        self._subject.setCompleter(self._subject_completer)
        self._subject.installEventFilter(self)
        subject_row.addWidget(self._subject, stretch=1)
        # (#F56) Kopiera hela utskicket som text – ämne, mottagare och
        # brödtext – för att klistra in i ett annat system.
        self._btn_copy_compose = QPushButton("📋 Kopiera")
        self._btn_copy_compose.setMinimumHeight(32)
        self._btn_copy_compose.setToolTip(
            "Kopiera ämne, mottagare och brödtext som vanlig text"
        )
        self._btn_copy_compose.clicked.connect(self._copy_compose_as_text)
        subject_row.addWidget(self._btn_copy_compose)
        outer.addLayout(subject_row)

        self._editor = QTextEdit()
        # Lågt minimum + stretch: ytan följer fönstrets höjd i stället för att
        # tvinga fram en massa scrollande i wizard-ytan. 110 px visar
        # rubrik + fyra rader – mindre än så blir det trångt.
        self._editor.setMinimumHeight(110)
        self._editor.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self._editor.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._editor.setPlaceholderText(
            "Mallinnehåll visas här efter att du valt en mall…"
        )
        self._editor.textChanged.connect(self._on_editor_changed)
        outer.addWidget(self._editor)

        ph_group = QGroupBox("🔑 Uppgifter i mallen")
        ph_layout = QVBoxLayout(ph_group)
        self._ph_area = QVBoxLayout()
        ph_layout.addLayout(self._ph_area)
        self._ph_status = QLabel("⏳ Välj en mall")
        self._ph_status.setProperty("cssClass", "subtext")
        ph_layout.addWidget(self._ph_status)
        outer.addWidget(ph_group)

        bottom = QHBoxLayout()
        # (v5.4) Ingen "Inkludera engelsk version"-knapp – språket styrs
        # per mottagare: EN-mottagare får alltid engelsk version
        lang_info = QLabel(
            "🌐 Språk per mottagare: EN får engelsk version, SV får "
            "svensk – skickas automatiskt"
        )
        lang_info.setProperty("cssClass", "subtext")
        lang_info.setWordWrap(True)
        bottom.addWidget(lang_info, stretch=1)

        btn_save = QPushButton("💾 Spara mall")
        btn_save.clicked.connect(self._save_tpl)
        bottom.addWidget(btn_save)
        outer.addLayout(bottom)

        return card

    # ── Steg 2: bilagor/bilder ─────────────────────────────────────
    def _build_step_attachments(self) -> QWidget:
        from PyQt6.QtCore import QSize
        from ui.responsive import WrapLayout
        card = QFrame()
        card.setProperty("cssClass", "card")
        outer = QVBoxLayout(card)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(12)

        grid = QGridLayout()
        grid.setSpacing(12)
        self._step2_grid = grid

        att_group = QGroupBox("🖼️ Bilder & bifogade filer")
        att_layout = QVBoxLayout(att_group)
        self._step2_att_group = att_group

        self._drop_hint = QLabel(
            "Dra filer hit eller klicka på “Lägg till bilder/filer”"
        )
        self._drop_hint.setWordWrap(True)
        self._drop_hint.setProperty("cssClass", "subtext")
        att_layout.addWidget(self._drop_hint)

        self._att_list = AttachmentDropListWidget(self._c())
        self._att_list.setIconSize(QSize(26, 26))
        self._att_list.filesDropped.connect(self._handle_dropped_files)
        att_layout.addWidget(self._att_list)

        att_buttons = WrapLayout()
        btn_add = QPushButton("➕ Lägg till bilder/filer")
        btn_add.setProperty("cssClass", "accent")
        btn_add.clicked.connect(self._add_att)
        att_buttons.addWidget(btn_add)

        btn_rm = QPushButton("🗑️ Ta bort")
        btn_rm.setProperty("cssClass", "danger")
        btn_rm.clicked.connect(self._rm_att)
        att_buttons.addWidget(btn_rm)

        btn_clear = QPushButton("🧹 Rensa")
        btn_clear.setProperty("cssClass", "danger")
        btn_clear.clicked.connect(self._clr_att)
        att_buttons.addWidget(btn_clear)

        self._att_label = QLabel("0 bilagor")
        self._att_label.setProperty("cssClass", "subtext")
        att_buttons.addWidget(self._att_label)
        att_layout.addLayout(att_buttons)

        # (#F55) Levande storleksmätare: totalstorleken syns hela tiden, inte
        # först när utskicket redan är för stort för att gå iväg.
        self._attachment_size_label = QLabel("")
        self._attachment_size_label.setProperty("cssClass", "subtext")
        self._attachment_size_label.setWordWrap(True)
        self._attachment_size_label.setMinimumHeight(20)
        self._attachment_size_label.setToolTip(
            "Total storlek på alla bilagor. Gränsen är 50 MB per utskick."
        )
        att_layout.addWidget(self._attachment_size_label)

        grid.addWidget(att_group, 0, 0)

        free_group = QGroupBox("💬 Fritext")
        free_layout = QVBoxLayout(free_group)
        self._step2_free_group = free_group

        free_hint = QLabel("Fritext skickas med ovan signaturen i mailet.")
        free_hint.setWordWrap(True)
        free_hint.setProperty("cssClass", "subtext")
        free_layout.addWidget(free_hint)

        self._free_edit = QPlainTextEdit()
        self._free_edit.setMaximumHeight(140)
        self._free_edit.setPlaceholderText(
            "Skriv valfri extra text som läggs till i mailet…"
        )
        self._free_edit.textChanged.connect(self._schedule_preview_refresh)
        free_layout.addWidget(self._free_edit)

        grid.addWidget(free_group, 0, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self._step2_columns = 2

        outer.addLayout(grid)
        return card

    def _reflow_step2_attachments(self, width: Optional[int] = None) -> None:
        grid = getattr(self, "_step2_grid", None)
        att_group = getattr(self, "_step2_att_group", None)
        free_group = getattr(self, "_step2_free_group", None)
        if grid is None or att_group is None or free_group is None:
            return
        avail = int(width if width is not None else self.width())
        want_cols = 1 if avail < 880 else 2
        if getattr(self, "_step2_columns", 2) == want_cols:
            return
        self._step2_columns = want_cols
        grid.removeWidget(att_group)
        grid.removeWidget(free_group)
        if want_cols == 1:
            grid.addWidget(att_group, 0, 0)
            grid.addWidget(free_group, 1, 0)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 0)
        else:
            grid.addWidget(att_group, 0, 0)
            grid.addWidget(free_group, 0, 1)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)

    # ── Steg 3: mottagare ──────────────────────────────────────────
    def _build_step_recipients(self) -> QWidget:
        from ui.responsive import WrapLayout
        card = QFrame()
        card.setProperty("cssClass", "card")
        outer = QVBoxLayout(card)
        outer.setContentsMargins(12, 8, 12, 8)
        outer.setSpacing(7)

        top = WrapLayout()
        title = QLabel("📒 Välj mottagare")
        title.setProperty("cssClass", "heading")
        top.addWidget(title)

        btn_address_book = QPushButton("📒 Öppna adressbok")
        btn_address_book.setProperty("cssClass", "accent")
        btn_address_book.clicked.connect(self._open_address_book)
        top.addWidget(btn_address_book)
        outer.addLayout(top)

        # (v5.2) Språk för nya mottagare
        lang_row = WrapLayout()
        lang_row.addWidget(QLabel("🌐 Språk för nya mottagare:"))
        self._new_lang_combo = QComboBox()
        self._new_lang_combo.addItem("🇸🇪 Svenska (SV)", "sv")
        self._new_lang_combo.addItem("🇬🇧 Engelska (EN)", "en")
        lang_row.addWidget(self._new_lang_combo)
        lang_hint = QLabel(
            "Högerklick → byt språk · dubbelklick växlar · SV/EN skickas automatiskt"
        )
        lang_hint.setProperty("cssClass", "subtext")
        lang_hint.setWordWrap(False)
        lang_row.addWidget(lang_hint)
        outer.addLayout(lang_row)

        grid = QGridLayout()
        grid.setSpacing(8)
        grid.addWidget(self._build_recipient_box("📨 Mottagare – individuella mejl", "to"), 0, 0)
        # Retained only to read older drafts/settings without losing addresses.
        legacy_box = self._build_recipient_box("Äldre mottagare", "bcc")
        legacy_box.setParent(card)
        legacy_box.hide()
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 0)
        outer.addLayout(grid)

        info = QLabel(
            "Eget mejl per mottagare – ingen ser de andra. Inga Cc/Bcc används."
        )
        info.setProperty("cssClass", "subtext")
        info.setWordWrap(False)
        outer.addWidget(info)
        return card

    def _build_recipient_box(self, title: str, target: str) -> QGroupBox:
        group = QGroupBox(title)
        layout = QVBoxLayout(group)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(5)

        input_row = QHBoxLayout()
        line = QLineEdit()
        line.setPlaceholderText(tr("emaillist.many_placeholder"))
        input_row.addWidget(line, stretch=1)

        btn_add = QPushButton("➕ Lägg till")
        input_row.addWidget(btn_add)
        layout.addLayout(input_row)

        list_widget = QListWidget()
        list_widget.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        # Listan får växa med fönstret i stället för att tvinga scroll.
        list_widget.setMinimumHeight(96)
        list_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        # (v5.2) Språk: högerklick → välj språk, dubbelklick → växla
        list_widget.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        list_widget.customContextMenuRequested.connect(
            lambda pos, w=list_widget, t=target: self._recipient_context_menu(
                w, t, pos
            )
        )
        list_widget.itemDoubleClicked.connect(
            lambda item, w=list_widget: self._toggle_recipient_lang(w, item)
        )
        layout.addWidget(list_widget)

        buttons = QHBoxLayout()
        btn_remove = QPushButton("🗑️ Ta bort")
        btn_remove.setProperty("cssClass", "danger")
        buttons.addWidget(btn_remove)

        btn_clear = QPushButton("🧹 Rensa")
        btn_clear.setProperty("cssClass", "danger")
        buttons.addWidget(btn_clear)

        btn_paste_list = QPushButton(tr("emaillist.paste_btn"))
        btn_paste_list.clicked.connect(
            lambda _checked=False, t=target: self._paste_recipient_list(t)
        )
        buttons.addWidget(btn_paste_list)

        btn_import_list = QPushButton(tr("emaillist.import_btn"))
        btn_import_list.clicked.connect(
            lambda _checked=False, t=target: self._import_recipient_list(t)
        )
        buttons.addWidget(btn_import_list)
        buttons.addStretch()
        layout.addLayout(buttons)

        if target == "to":
            self._to_input = line
            self._to_list = list_widget
            btn_add.clicked.connect(lambda: self._add_recipient("to"))
            line.returnPressed.connect(lambda: self._add_recipient("to"))
            btn_remove.clicked.connect(
                lambda: self._remove_selected_recipients("to")
            )
            btn_clear.clicked.connect(lambda: self._clear_recipients("to"))
        else:
            self._bcc_input = line
            self._bcc_list = list_widget
            btn_add.clicked.connect(lambda: self._add_recipient("bcc"))
            line.returnPressed.connect(lambda: self._add_recipient("bcc"))
            btn_remove.clicked.connect(
                lambda: self._remove_selected_recipients("bcc")
            )
            btn_clear.clicked.connect(lambda: self._clear_recipients("bcc"))
        return group

    # ── Steg 4: skicka ─────────────────────────────────────────────
    def _build_step_send(self) -> QWidget:
        card = QFrame()
        card.setProperty("cssClass", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)

        self._send_summary = QLabel(
            "Kontrollera uppgifterna och klicka Skicka mail."
        )
        self._send_summary.setProperty("cssClass", "subtext")
        self._send_summary.setWordWrap(False)
        layout.addWidget(self._send_summary)

        # (#F65) Fel mall för profilen ska synas här, inte först vid sändning.
        self._template_profile_warning = QLabel("")
        self._template_profile_warning.setWordWrap(True)
        self._template_profile_warning.setVisible(False)
        self._template_profile_warning.setStyleSheet("font-weight: bold;")
        layout.addWidget(self._template_profile_warning)

        profile_row = QHBoxLayout()
        profile_row.addWidget(QLabel(tr("profile.label")))
        self._send_profile_combo = QComboBox()
        self._send_profile_combo.setMinimumWidth(280)
        self._send_profile_combo.currentIndexChanged.connect(
            self._on_send_profile_preview_changed
        )
        profile_row.addWidget(self._send_profile_combo, stretch=1)
        self._send_profile_marker = QLabel()
        self._send_profile_marker.setWordWrap(True)
        profile_row.addWidget(self._send_profile_marker)
        layout.addLayout(profile_row)
        self._refresh_sender_profile_combos()

        # (#F64) Etapplanen: webhotellets gräns avgör om utskicket delas upp.
        self._mass_plan_label = QLabel("")
        self._mass_plan_label.setProperty("cssClass", "muted")
        self._mass_plan_label.setWordWrap(True)
        layout.addWidget(self._mass_plan_label)

        self._mass_state_label = QLabel("")
        self._mass_state_label.setProperty("cssClass", "subtext")
        self._mass_state_label.setWordWrap(True)
        layout.addWidget(self._mass_state_label)

        mass_buttons = QHBoxLayout()
        self._btn_mass_now = QPushButton("▶️ Skicka nästa etapp nu")
        self._btn_mass_now.setProperty("cssClass", "accent")
        self._btn_mass_now.setToolTip(
            "Skicka nästa etapp direkt i stället för att vänta på att "
            "webhotellets kvot fylls på. Varnar om gränsen då överskrids."
        )
        self._btn_mass_now.clicked.connect(self._on_mass_send_now)
        mass_buttons.addWidget(self._btn_mass_now)
        self._btn_mass_pause = QPushButton("⏸️ Pausa kön")
        self._btn_mass_pause.setCheckable(True)
        self._btn_mass_pause.toggled.connect(self._on_mass_pause_toggled)
        mass_buttons.addWidget(self._btn_mass_pause)
        self._btn_mass_clear = QPushButton("🗑️ Ta bort kön")
        self._btn_mass_clear.setProperty("cssClass", "danger")
        self._btn_mass_clear.clicked.connect(self._on_mass_clear_queue)
        mass_buttons.addWidget(self._btn_mass_clear)
        mass_buttons.addStretch()
        self._mass_buttons_widget = QWidget()
        self._mass_buttons_widget.setLayout(mass_buttons)
        layout.addWidget(self._mass_buttons_widget)
        self._mass_buttons_widget.setVisible(False)

        buttons = QHBoxLayout()
        btn_preview = QPushButton("👁️ Visa preview-tab")
        btn_preview.setProperty("cssClass", "purple")
        btn_preview.clicked.connect(lambda: self.select_tab("preview"))
        buttons.addWidget(btn_preview)

        btn_preflight = QPushButton(tr("send.preflight_btn"))
        btn_preflight.setProperty("cssClass", "accent")
        btn_preflight.clicked.connect(self._show_preflight_only)
        buttons.addWidget(btn_preflight)

        self._btn_test_send = QPushButton(tr("send.test_btn"))
        self._btn_test_send.setProperty("cssClass", "back")
        self._btn_test_send.clicked.connect(self._send_test_mail)
        buttons.addWidget(self._btn_test_send)

        buttons.addStretch()

        btn_send = QPushButton("📤 Skicka mail")
        self._btn_send_step = btn_send
        btn_send.setProperty("cssClass", "send")
        btn_send.setMinimumHeight(42)
        btn_send.clicked.connect(self._send)
        buttons.addWidget(btn_send)
        layout.addLayout(buttons)

        return card

    # ────────────────────────────────────────────────────────────────
    # Mallar / placeholders
    # ────────────────────────────────────────────────────────────────

    def _template_names(self, all_profiles=False) -> List[str]:
        """Alla mallfiler i Mallar/-mappen (utan ~$, .bak, .tmp)."""
        templates_dir = self._base_dir() / str(
            self.settings.get("template_dir", "Mallar")
        )
        templates: List[str] = []
        if templates_dir.exists():
            for pattern in ("*.docx", "*.html", "*.htm", "*.txt"):
                for path in sorted(templates_dir.glob(pattern)):
                    if path.name.startswith("~$"):
                        continue
                    if path.name.endswith((".bak", ".tmp")):
                        continue
                    templates.append(path.name)
        if not all_profiles:
            from core.send_safety import template_allowed
            profile = self._selected_sender_profile(getattr(self, "_send_profile_combo", None))
            rules = self.settings.get("template_profile_rules", {})
            templates = [name for name in templates if template_allowed(name, profile.get("id", ""), rules)]
        return templates

    # ── (#F54) Favoritmallar ───────────────────────────────────────────
    def _active_profile_id(self) -> str:
        """Id för vald avsändarprofil ('' om ingen)."""
        try:
            profile = self._selected_sender_profile(
                getattr(self, "_send_profile_combo", None)
            )
            return str(profile.get("id", "") or "")
        except Exception:
            log.debug("Kunde inte läsa avsändarprofil", exc_info=True)
            return ""

    def _favorite_templates(self) -> List[str]:
        """Favoritmallarna för aktiv profil."""
        raw = self.settings.get(favorite_templates.SETTINGS_KEY, {})
        return favorite_templates.favorites_for(raw, self._active_profile_id())

    def _tpl_index_of(self, name: str) -> int:
        """Index för ett mallnamn, oavsett om det är stjärnmärkt (#F54)."""
        combo = getattr(self, "_tpl_combo", None)
        if combo is None:
            return -1
        plain = favorite_templates.strip_star(name)
        if not plain:
            return -1
        for idx in range(combo.count()):
            if favorite_templates.strip_star(combo.itemText(idx)) == plain:
                return idx
        return -1

    def _update_favorite_button(self) -> None:
        """Visa fylld eller tom stjärna beroende på vald mall."""
        button = getattr(self, "_btn_favorite", None)
        if button is None:
            return
        combo = getattr(self, "_tpl_combo", None)
        name = favorite_templates.strip_star(
            combo.currentText() if combo is not None else ""
        )
        is_fav = bool(name) and favorite_templates.is_favorite(
            self.settings.get(favorite_templates.SETTINGS_KEY, {}),
            self._active_profile_id(),
            name,
        )
        button.setText("★" if is_fav else "☆")
        button.setAccessibleDescription(
            f"{name} är en favorit" if is_fav else f"{name} är ingen favorit"
        )
        button.setToolTip(
            f"Ta bort stjärnan från {name}" if is_fav
            else f"Stjärnmärk {name} – favoriterna ligger överst i listan"
        )

    def _toggle_favorite_template(self) -> None:
        """Stjärnmärk eller avmarkera vald mall (#F54)."""
        combo = getattr(self, "_tpl_combo", None)
        name = favorite_templates.strip_star(
            combo.currentText() if combo is not None else ""
        )
        if not name:
            self._status("Välj en mall först", "warning")
            return
        profile_id = self._active_profile_id()
        try:
            data, is_fav = favorite_templates.toggle(
                self.settings.get(favorite_templates.SETTINGS_KEY, {}),
                profile_id,
                name,
            )
        except ValueError as exc:
            self._status(f"⚠️ {exc}", "warning")
            return
        self.settings.set(favorite_templates.SETTINGS_KEY, data)
        try:
            self.settings.save()
        except Exception:
            log.debug("Kunde inte spara favoritmallar", exc_info=True)
        # Behåll valet men flytta mallen på plats i listan.
        self._tpl_combo.blockSignals(True)
        self._tpl_combo.clear()
        self._tpl_combo.addItems(
            favorite_templates.order(self._template_names(), self._favorite_templates())
        )
        idx = self._tpl_index_of(
            ("★ " + name) if is_fav else name
        )
        if idx < 0:
            idx = self._tpl_index_of(name)
        self._tpl_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self._tpl_combo.blockSignals(False)
        self._update_favorite_button()
        self._status(
            f"★ {name} ligger nu överst" if is_fav
            else f"☆ {name} är ingen favorit längre",
            "success",
        )

    def _apply_default_template(self) -> None:
        """(v5.1) Välj standardmallen om inställningen är satt.

        Anropas vid första mallinläsningen och när inställningarna
        sparas. Manuella val i dropdown-menyn VINNER alltid – standarden
        gäller bara tills användaren byter (eller appen startas om).
        """
        name = self.settings.get_default_template() if hasattr(
            self.settings, "get_default_template"
        ) else str(self.settings.get("default_template", "") or "").strip()
        if not name or not hasattr(self, "_tpl_combo"):
            return
        idx = self._tpl_index_of(name)
        if idx >= 0:
            self._tpl_combo.setCurrentIndex(idx)
            self._status(f"📝 Standardmall: {name}", "success")

    def _scan_tpls(self) -> None:
        templates = self._template_names()
        previous = self._last_tpl.name if self._last_tpl else ""

        # (#F54) Favoriterna (★) först, resten alfabetiskt.
        ordered = favorite_templates.order(
            templates, self._favorite_templates()
        )
        self._tpl_combo.blockSignals(True)
        self._tpl_combo.clear()
        self._tpl_combo.addItems(ordered)
        self._tpl_combo.blockSignals(False)
        self._update_favorite_button()

        if templates:
            if self._last_tpl is None:
                # Första inläsningen (v5.1): standardmallen om satt,
                # annars första mallen som förut.
                default = (
                    self.settings.get_default_template()
                    if hasattr(self.settings, "get_default_template")
                    else str(
                        self.settings.get("default_template", "") or ""
                    ).strip()
                )
                idx = self._tpl_index_of(default) if default else -1
                if idx >= 0:
                    self._tpl_combo.setCurrentIndex(idx)
                    self._on_tpl_sel(default)
                else:
                    if default:
                        self._status(
                            f"⚠️ Standardmallen '{default}' saknas – "
                            "valde första mallen",
                            "warning",
                        )
                    self._tpl_combo.setCurrentIndex(0)
                    self._on_tpl_sel(templates[0])
            else:
                # Omskanning (t.ex. "🔄 Sök"): behåll användarens val
                # om mallen fortfarande finns – byt inte tillbaka.
                current = previous
                if current in templates:
                    self._tpl_combo.setCurrentIndex(self._tpl_index_of(current))
                if not current or current not in templates:
                    self._tpl_combo.setCurrentIndex(0)
                    self._on_tpl_sel(templates[0])
        else:
            self._last_tpl = None
            self._editor.clear()
            self._subject.clear()
            self._tpl_badge.setText("⚠️ Inga mallar hittades")
            self._status("⚠️ Inga mallar hittades", "warning")

    def _on_tpl_sel(self, name: str) -> None:
        # (#F54) Etiketten i listan kan ha en stjärna före namnet.
        name = favorite_templates.strip_star(name)
        from core.send_safety import template_allowed
        profile = self._selected_sender_profile(getattr(self, "_send_profile_combo", None))
        if not template_allowed(name, profile.get("id", ""), self.settings.get("template_profile_rules", {})):
            self._status(tr("safety.forbidden"), "error")
            return
        if not name:
            return
        path = (
            self._base_dir()
            / str(self.settings.get("template_dir", "Mallar"))
            / name
        )
        if not path.exists():
            self._status(f"❌ Mall saknas: {name}", "error")
            return

        self._last_tpl = path
        self._refresh_template_bcc_label()
        try:
            subject, body = self._read_template(path)
            self._subject.setText(subject)
            self._editor.blockSignals(True)
            self._editor.setPlainText(body)
            self._editor.blockSignals(False)
        except Exception as exc:
            log.warning(
                "Ladda mall '%s' misslyckades", name, exc_info=True
            )
            self._editor.setPlainText(f"⚠️ Fel: {exc}")

        self._update_template_binding_hint()
        self._update_template_profile_warning()
        self._tpl_badge.setText(f"✅ {name}")
        self._tpl_badge.setProperty("cssClass", "pillGreen")
        if self._tpl_badge.style() is not None:
            self._tpl_badge.style().unpolish(self._tpl_badge)
            self._tpl_badge.style().polish(self._tpl_badge)

        self._rebuild_ph()
        self._refresh_preview()
        self._status(f"📝 Mall vald: {name}", "success")

    def _read_template(self, path: Path) -> Tuple[str, str]:
        """Läs mallens ämne + brödtext MED platshållarna kvar som ``::nyckel::``.

        Mallen laddas i redigeringsläge: ``::ruta::``, ``::modell::`` osv.
        måste stå kvar ordagrant så att de kan fyllas i live när
        användaren väljer i rullgardinsmenyn (t.ex. glastyp = Bakruta).
        Med ``replacements={}`` raderades platshållarna redan här – då stod
        "Glastyp: " tomt i offerten hur man än valde i menyn.
        """
        suffix = path.suffix.lower()
        if suffix == ".docx":
            from script.templates import parse_subject_and_body

            try:
                return parse_subject_and_body(
                    str(path),
                    replacements={},
                    include_english=False,
                    remove_lines_with_missing=False,
                    keep_unknown=True,
                )
            except TypeError:
                return parse_subject_and_body(str(path), keep_unknown=True)

        raw = path.read_text(encoding="utf-8", errors="replace")
        if suffix in (".html", ".htm"):
            title_match = re.search(
                r"<title>(.*?)</title>", raw, re.I | re.DOTALL
            )
            subject = (
                title_match.group(1).strip()
                if title_match
                else ""
            )
            body_match = re.search(
                r"<body[^>]*>(.*?)</body>", raw, re.I | re.DOTALL
            )
            body_html = body_match.group(1) if body_match else raw
            body = re.sub(r"<br\s*/?>", "\n", body_html, flags=re.I)
            body = re.sub(r"</?p[^>]*>", "\n", body, flags=re.I)
            body = re.sub(r"<[^>]+>", "", body)
            return subject, body.strip()

        lines = raw.splitlines()
        if lines and lines[0].lower().startswith(("ämne:", "subject:")):
            subject = lines[0].split(":", 1)[1].strip()
            body = "\n".join(lines[1:]).strip()
            return subject, body
        return (lines[0].strip() if lines else ""), "\n".join(
            lines[1:]
        ).strip()

    def _extract_placeholder_keys(self) -> List[str]:
        content = f"{self._subject.text()}\n{self._editor.toPlainText()}"
        keys: List[str] = []
        seen: set = set()

        def add_key(raw: object) -> None:
            key = str(raw or "").strip()
            if key and key.lower() not in seen:
                seen.add(key.lower())
                keys.append(key)

        for match in _PH_PATTERN.finditer(content):
            add_key(match.group(1) or match.group(2) or match.group(3))

        if self._last_tpl is not None and self._last_tpl.exists():
            try:
                from script.templates import list_placeholders

                for key in list_placeholders(self._last_tpl):
                    add_key(key)
            except Exception:
                try:
                    from script.templates import find_placeholders_in_file

                    for key in find_placeholders_in_file(self._last_tpl):
                        add_key(key)
                except Exception:
                    log.debug(
                        "Kunde inte läsa placeholders direkt från mallfil",
                        exc_info=True,
                    )
        if (keys or self._has_en_recipient()) and "vin" not in seen:
            add_key("vin")
        return keys

    def _is_no_vin_checked(self) -> bool:
        cb = getattr(self, "_no_vin_cb", None)
        if cb is not None:
            try:
                return bool(cb.isChecked())
            except RuntimeError:
                self._no_vin_cb = None
        return bool(self.settings.get("no_vin_checked", False))

    def _on_no_vin_toggled(self, checked: bool) -> None:
        self.settings.set("no_vin_checked", bool(checked))
        for key, widget in self._ph_inputs.items():
            if key.lower() == "vin" and isinstance(widget, QLineEdit):
                widget.setEnabled(not checked)
                widget.setPlaceholderText(
                    "VIN saknas – utelämnas i engelskt mejl"
                    if checked
                    else "Skriv 🔢 vin (obligatoriskt för en)…"
                )
        self._on_ph_chg()

    def _rebuild_ph(self) -> None:
        self._in_rebuild_ph = True
        try:
            self._no_vin_cb = None
            self._clear_layout(self._ph_area)
            self._ph_inputs.clear()
            self._ph_row_widgets.clear()

            keys = self._extract_placeholder_keys()
            if not keys:
                self._ph_status.setText(
                    "ℹ️ Inga uppgifter behöver fyllas i för denna mall."
                )
                self._refresh_preview()
                return

            # (v5.4) Labels alltid svenska – mallen fylls i på svenska,
            # engelsk version genereras automatiskt till EN-mottagare
            labels = _PH_SV
            saved = self.settings.get("replacements_values", {}) or {}
            no_vin_saved = bool(self.settings.get("no_vin_checked", False))

            header = QLabel(f"🔑 Fyll i mallens uppgifter här: {', '.join(keys)}")
            header.setWordWrap(True)
            header.setStyleSheet(
                f"color: {self._c().get('accent', '')}; font-weight: bold;"
            )
            self._ph_area.addWidget(header)

            grid = QGridLayout()
            # Luft mellan raderna: 13 glastyper/uppgifter ska gå att läsa
            # utan att fälten känns ihoptryckta.
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(10)
            grid.setContentsMargins(2, 6, 2, 6)
            colors = ["accent", "purple", "success", "warning"]
            palette = self._c()
            # Standardvärden för rullgardinsmenyer (glastyp = Vindruta) som
            # användaren inte angett själv – sparas efter uppbyggnaden.
            defaults_to_save: Dict[str, str] = {}

            for row, key in enumerate(keys):
                key_l = key.lower()
                label_text = labels.get(key_l, key.replace("_", " ").title())
                color = palette.get(
                    colors[row % len(colors)], palette.get("accent", "")
                )

                label = QLabel(f"{label_text}:")
                label.setStyleSheet(
                    f"color: {color}; font-weight: bold; font-size: 10pt;"
                )
                # Etiketten får aldrig tryckas ihop till "Glastyp…" –
                # den ska alltid gå att läsa i sin helhet.
                label.setMinimumWidth(150)
                label.setWordWrap(True)
                grid.addWidget(label, row, 0, Qt.AlignmentFlag.AlignVCenter)

                default = str(saved.get(key, saved.get(key_l, "")) or "")
                if key_l in PLACEHOLDER_DROPDOWNS:
                    from ui.clickable_combo import ClickableComboBox
                    options = PLACEHOLDER_DROPDOWNS[key_l]
                    # Rullgardinsmenyer har en standard (glastyp = Vindruta)
                    # som gäller direkt – inte bara efter en sändning.
                    if not default.strip() and options:
                        default = options[0]
                    field: QWidget = ClickableComboBox()
                    field.addItems(options)  # type: ignore[attr-defined]
                    field.setEditable(True)  # type: ignore[attr-defined]
                    # Hög nog att visa "Taklucka / Panoramatak" utan att
                    # texten klipps, och bred nog att läsas.
                    field.setMinimumHeight(32)  # type: ignore[attr-defined]
                    field.setMinimumWidth(220)  # type: ignore[attr-defined]
                    field.setSizePolicy(  # type: ignore[attr-defined]
                        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
                    )
                    field.setToolTip(  # type: ignore[attr-defined]
                        "Välj glastyp – valet uppdaterar offerten direkt. "
                        "Mushjulet ändrar aldrig valet."
                    )
                    if default:
                        field.setCurrentText(default)  # type: ignore[attr-defined]
                    field.currentTextChanged.connect(self._on_ph_chg)  # type: ignore[attr-defined]
                    cell_widget: QWidget = field
                elif key_l == "vin":
                    vin_edit = QLineEdit(default)
                    vin_edit.setPlaceholderText(
                        "VIN saknas – utelämnas i engelskt mejl"
                        if no_vin_saved
                        else f"Skriv {label_text.lower()}…"
                    )
                    vin_edit.setEnabled(not no_vin_saved)
                    vin_edit.textChanged.connect(self._on_ph_chg)
                    field = vin_edit

                    vin_container = QWidget()
                    vin_row = QHBoxLayout(vin_container)
                    vin_row.setContentsMargins(0, 0, 0, 0)
                    vin_row.setSpacing(8)
                    vin_row.addWidget(vin_edit, stretch=1)

                    no_vin_cb = QCheckBox("Har ej VIN")
                    no_vin_cb.setObjectName("noVinCheckbox")
                    no_vin_cb.setToolTip(
                        "Markera om VIN-nummer saknas – engelskt mejl kan då skickas utan VIN-rad."
                    )
                    no_vin_cb.setChecked(no_vin_saved)
                    no_vin_cb.toggled.connect(self._on_no_vin_toggled)
                    vin_row.addWidget(no_vin_cb)
                    self._no_vin_cb = no_vin_cb
                    cell_widget = vin_container
                else:
                    line_edit = QLineEdit(default)
                    line_edit.setPlaceholderText(f"Skriv {label_text.lower()}…")
                    line_edit.setMinimumHeight(32)
                    line_edit.setClearButtonEnabled(True)
                    line_edit.textChanged.connect(self._on_ph_chg)
                    field = line_edit
                    cell_widget = line_edit
                grid.addWidget(cell_widget, row, 1)
                if key_l in PLACEHOLDER_DROPDOWNS and default.strip():
                    # Kom ihåg standarden (t.ex. "Vindruta") så att den gäller
                    # även när mallen byts och fälten byggs om.
                    defaults_to_save[key] = default.strip()

                is_done = bool(default.strip()) or (key_l == "vin" and no_vin_saved)
                indicator = QLabel("✅" if is_done else "⬜")
                indicator.setStyleSheet("font-size: 15pt;")
                indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
                indicator.setMinimumWidth(30)
                grid.addWidget(indicator, row, 2)
                self._ph_inputs[key] = field
                self._ph_row_widgets[key] = (label, cell_widget, indicator)

            # Fältet tar all ledig bredd; etiketten och bocken har fast plats.
            grid.setColumnStretch(0, 0)
            grid.setColumnStretch(1, 1)
            grid.setColumnStretch(2, 0)
            grid.setColumnMinimumWidth(2, 34)
            self._ph_area.addLayout(grid)
            if defaults_to_save:
                merged = dict(saved)
                merged.update(defaults_to_save)
                if merged != saved:
                    self.settings.set("replacements_values", merged)
            from ui.keyboard_navigation import configure_tab_flow
            configure_tab_flow(getattr(self, '_wizard_steps', []))
            self._ensure_subject_contains_model_and_reg(update_field=True)
            self._update_en_only_placeholder_visibility()
            self._update_ph_status()
            self._refresh_preview()
        finally:
            self._in_rebuild_ph = False

    def _clear_layout(self, layout: Any) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _schedule_preview_refresh(self, *_: Any) -> None:
        if not hasattr(self, "_preview_debounce"):
            self._preview_debounce = QTimer(self)
            self._preview_debounce.setSingleShot(True)
            self._preview_debounce.setInterval(120)
            self._preview_debounce.timeout.connect(self._refresh_preview)
        self._preview_debounce.start()

    def _on_ph_chg(self) -> None:
        values = self._get_ph()
        self._ensure_subject_contains_model_and_reg(update_field=True)
        self._update_ph_status()
        self.settings.set("replacements_values", values)
        self.bus.publish(
            "template.placeholder_changed",
            {"key": "", "value": "", "all_values": values},
        )
        self._schedule_preview_refresh()

    # ── (#F60) Ämnesförslag från historiken ────────────────────────────
    def _refresh_subject_suggestions(self) -> None:
        """Fyll ämnesfältets förslagslista med de senaste ämnena."""
        completer = getattr(self, "_subject_completer", None)
        if completer is None:
            return
        try:
            rows = self._load_history()
        except Exception:
            log.debug("Kunde inte läsa sändhistorik", exc_info=True)
            return
        subjects = subject_suggestions.suggestions_from_history(rows)
        completer.setModel(QStringListModel(subjects, completer))
        self._subject_completer_count = len(subjects)

    def _apply_subject_suggestion(self, index: int) -> None:
        """Sätt ett valt ämnesförslag i fältet."""
        completer = getattr(self, "_subject_completer", None)
        if completer is None:
            return
        model = completer.model()
        if model is None or not (0 <= index < model.rowCount()):
            return
        chosen = model.index(index, 0).data()
        self._subject.setText(subject_suggestions.apply_suggestion("", str(chosen)))

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt-namn)
        """(#F60) Läs om ämnesförslagen när fältet fokuseras."""
        subject = getattr(self, "_subject", None)
        if obj is subject and event.type() == QEvent.Type.FocusIn:
            self._subject_focus_refresh()
        return super().eventFilter(obj, event)

    def _subject_focus_refresh(self) -> None:
        """Läs om förslagen när ämnesfältet fokuseras (#F60)."""
        self._refresh_subject_suggestions()

    def _copy_compose_as_text(self) -> None:
        """Kopiera ämne, mottagare och brödtext till urklipp (#F56).

        Användbart när utskicket ska klistras in i en webbshop, ett
        ärendesystem eller ett annat mejlprogram – utan att först spara en
        fil. Kopierar det som faktiskt syns i fälten, inklusive ifyllda
        platshållare.
        """
        try:
            from PyQt6.QtWidgets import QApplication

            subject = str(self._subject.text() or "").strip()
            body = str(self._editor.toPlainText() or "").strip()
            recipients: List[str] = []
            widget = getattr(self, "_to_list", None)  # mottagarlistan i steg 3
            if widget is not None:
                for row in range(widget.count()):
                    item = widget.item(row)
                    if item is not None:
                        text = str(item.text() or "").strip()
                        if text:
                            recipients.append(text)
            parts: List[str] = []
            if subject:
                parts.append(f"Ämne: {subject}")
            if recipients:
                parts.append("Mottagare: " + "; ".join(recipients))
            parts.append("")
            parts.append(body or "(ingen brödtext)")
            text = "\n".join(parts)
            QApplication.clipboard().setText(text)
            self._status("📋 Utskicket kopierat till urklipp", "success")
        except Exception:
            log.debug("Kunde inte kopiera utskicket", exc_info=True)
            self._status("⚠️ Kunde inte kopiera utskicket", "warning")

    def _on_editor_changed(self) -> None:
        # Debounce (v4.6): omskapa placeholder-fält endast när
        # användaren pausar – inte vid varje tangenttryckning.
        if not hasattr(self, "_ph_debounce"):
            self._ph_debounce = QTimer(self)
            self._ph_debounce.setSingleShot(True)
            self._ph_debounce.setInterval(220)
            self._ph_debounce.timeout.connect(self._rebuild_ph)
        self._ph_debounce.start()
        self._schedule_preview_refresh()

    def _update_ph_status(self) -> None:
        values = self._get_ph()
        show_en_only = self._has_en_recipient()
        no_vin = self._is_no_vin_checked()
        counted = {
            key: value
            for key, value in values.items()
            if show_en_only or str(key).lower() not in EN_ONLY_PLACEHOLDERS
        }
        filled = sum(
            1
            for key, value in counted.items()
            if value.strip() or (str(key).lower() == "vin" and no_vin)
        )
        total = len(counted)
        colors = self._c()

        if total == 0:
            self._ph_status.setText("")
            return

        if filled == total:
            text = f"✅ Alla {total} uppgifter ifyllda – redo!"
            style = f"color: {colors.get('success', '')}; font-weight: bold;"
        elif filled > 0:
            text = f"⚠️ {filled}/{total} uppgifter ifyllda"
            style = f"color: {colors.get('warning', '')}; font-weight: bold;"
        else:
            text = f"❌ 0/{total} uppgifter ifyllda"
            style = f"color: {colors.get('error', '')}; font-weight: bold;"

        self._ph_status.setText(text)
        self._ph_status.setStyleSheet(style)

        grid = None
        for index in range(self._ph_area.count()):
            item = self._ph_area.itemAt(index)
            if item and item.layout():
                grid = item.layout()
                break
        if grid is None:
            return

        for row, key in enumerate(self._ph_inputs):
            value = self._widget_text(self._ph_inputs[key])
            done = bool(value.strip()) or (str(key).lower() == "vin" and no_vin)
            item = grid.itemAtPosition(row, 2)
            if item and item.widget():
                item.widget().setText("✅" if done else "⬜")

    def _get_ph(self) -> Dict[str, str]:
        no_vin = self._is_no_vin_checked()
        return {
            key: (
                ""
                if (str(key).lower() == "vin" and no_vin)
                else self._widget_text(widget).strip()
            )
            for key, widget in self._ph_inputs.items()
        }

    @staticmethod
    def _widget_text(widget: QWidget) -> str:
        if isinstance(widget, QComboBox):
            return widget.currentText()
        if isinstance(widget, QLineEdit):
            return widget.text()
        return ""

    @staticmethod
    def _subject_placeholder_keys(subject_text: str) -> set:
        keys: set = set()
        for match in _PH_PATTERN.finditer(subject_text or ""):
            raw = (
                match.group(1)
                or match.group(2)
                or match.group(3)
                or ""
            ).strip().lower()
            if raw:
                keys.add(raw)
        return keys

    def _get_model_and_reg_values(
        self, values: Optional[Dict[str, str]] = None
    ) -> Tuple[str, str]:
        values = values or self._get_ph()
        model = ""
        reg = ""
        for key in ("modell", "model"):
            candidate = str(values.get(key, "") or "").strip()
            if candidate:
                model = candidate
                break
        for key in ("reg", "registration", "registreringsnummer"):
            candidate = str(values.get(key, "") or "").strip()
            if candidate:
                reg = candidate
                break
        return model, reg

    def _ensure_subject_contains_model_and_reg(
        self, *, update_field: bool = False
    ) -> str:
        """Säkerställ att ämnesraden innehåller modell och reg.

        Regler:
        - Om ämnesraden redan innehåller modell/reg-värdet görs inget.
        - Om ämnesraden innehåller en placeholder för modell/reg görs inget.
        - Om värden finns men saknas i ämnet appenderas de som suffix.
        """
        subject_text = self._subject.text().strip()
        placeholder_keys = self._subject_placeholder_keys(subject_text)
        model, reg = self._get_model_and_reg_values()

        parts_to_add: List[str] = []
        if model and model.lower() not in subject_text.lower() and not (
            {"modell", "model"} & placeholder_keys
        ):
            parts_to_add.append(model)
        if reg and reg.lower() not in subject_text.lower() and not (
            {"reg", "registration", "registreringsnummer"} & placeholder_keys
        ):
            parts_to_add.append(reg)

        updated = subject_text
        if parts_to_add:
            separator = " – " if updated else ""
            updated = f"{updated}{separator}{' – '.join(parts_to_add)}"
            if update_field and updated != self._subject.text():
                self._subject.blockSignals(True)
                self._subject.setText(updated)
                self._subject.blockSignals(False)
        return updated

    # ────────────────────────────────────────────────────────────────
    # Bilagor / drag & drop
    # ────────────────────────────────────────────────────────────────

    def _handle_dropped_files(self, paths: List[str]) -> None:
        added = self._add_attachment_paths(paths)
        if added:
            self._status(
                f"🖼️ {added} fil(er) lades till via drag & drop", "success"
            )
        else:
            self._status("ℹ️ Inga nya filer lades till", "info")

    def _poll_mail_images(self):
        from core.mail_images import pending_requests, read_request, finish_request
        if (not self.isVisible() or self.isMinimized() or QApplication.activeModalWidget() is not None
                or getattr(self, "_mail_images_prompt", False) or getattr(self, "_send_busy", False)
                or getattr(self, "_update_install_active", False)):
            return
        requests = pending_requests(self._base_dir())
        if not requests:
            return
        request = requests[0]
        self._mail_images_prompt = True
        try:
            subject, paths = read_request(request)
            dialog = QDialog(self)
            dialog.setWindowTitle("Importera bildbilagor från Thunderbird")
            layout = QVBoxLayout(dialog)
            info = QLabel("Välj bilder att lägga till i det aktuella utskicket. Inget skickas automatiskt.\nMejl: " + subject)
            info.setTextFormat(Qt.TextFormat.PlainText)
            info.setWordWrap(True)
            layout.addWidget(info)
            choices = QListWidget()
            for path in paths:
                image = Path(path)
                item = QListWidgetItem(f"{image.name} ({self._format_bytes(image.stat().st_size)})")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, path)
                choices.addItem(item)
            layout.addWidget(choices)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                selected = [choices.item(i).data(Qt.ItemDataRole.UserRole) for i in range(choices.count())
                            if choices.item(i).checkState() == Qt.CheckState.Checked]
                # Acknowledge before adding, so a later UI failure cannot duplicate a request.
                finish_request(request, "imported" if selected else "dismissed")
                added = self._add_attachment_paths(selected)
                if selected:
                    self.select_tab("send")
                self._status(f"{added} bildbilagor importerade från Thunderbird.", "success")
            else:
                finish_request(request, "dismissed")
        except Exception:
            log.exception("Kunde inte importera bildbilagor från Thunderbird")
            try:
                if request.exists():
                    finish_request(request, "failed")
            except OSError:
                log.exception("Kunde inte markera misslyckad bildimport")
            self._status("Bildimporten misslyckades – se felloggen.", "error")
        finally:
            self._mail_images_prompt = False

    def _add_attachment_paths(self, paths: Sequence[str]) -> int:
        from ui.vector_icons import attachment_icon
        existing = {_attachment_key(path) for path in self._attachments}
        added = 0
        self._att_list.setUpdatesEnabled(False)
        try:
            for file_path in paths:
                cleaned = str(file_path).strip()
                if not cleaned:
                    continue
                path = Path(cleaned)
                if not path.exists() or not path.is_file():
                    continue
                key = _attachment_key(cleaned)
                if key in existing:
                    continue
                existing.add(key)
                self._attachments.append(cleaned)
                prefix = "🖼️ " if _is_image(cleaned) else "📎 "
                item = QListWidgetItem(attachment_icon(cleaned, size=26), prefix + path.name)
                item.setToolTip(cleaned)
                self._att_list.addItem(item)
                added += 1
        finally:
            self._att_list.setUpdatesEnabled(True)

        if added:
            self._update_attachment_label()
            self._refresh_preview()
        return added

    def _add_att(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Välj bilder eller bifogade filer",
            "",
            "Alla filer (*);;Bilder (*.png *.jpg *.jpeg *.gif *.bmp "
            "*.webp *.tif *.tiff);;PDF (*.pdf);;Dokument (*.docx *.xlsx *.txt)",
        )
        added = self._add_attachment_paths(files)
        if added:
            self._status(
                f"📎 {added} bilaga/bild(er) tillagda", "success"
            )

    def _rm_att(self) -> None:
        rows = sorted(
            {
                self._att_list.row(item)
                for item in self._att_list.selectedItems()
            },
            reverse=True,
        )
        for row in rows:
            self._att_list.takeItem(row)
            if 0 <= row < len(self._attachments):
                self._attachments.pop(row)
        self._update_attachment_label()
        self._refresh_preview()

    def _clr_att(self) -> None:
        self._attachments.clear()
        self._att_list.clear()
        self._update_attachment_label()
        self._refresh_preview()

    def _update_attachment_label(self) -> None:
        images = sum(1 for path in self._attachments if _is_image(path))
        files = len(self._attachments) - images
        if not self._attachments:
            text = "0 bilagor"
        else:
            text = f"{len(self._attachments)} bilagor"
            if images:
                text += f" · {images} bilder"
            if files:
                text += f" · {files} filer"
        self._att_label.setText(text)
        self._update_attachment_size()

    def _attachment_total_bytes(self) -> int:
        """Total storlek på bilagorna (okända filer räknas som 0)."""
        total = 0
        for path in self._attachments:
            try:
                total += int(Path(path).stat().st_size)
            except (OSError, ValueError):
                continue
        return total

    def _update_attachment_size(self) -> None:
        """Visa totalstorlek och varna innan gränsen nås (#F55).

        Gränsen är 50 MB per utskick (`MAX_TOTAL_ATTACHMENTS_MB`). Tidigare
        upptäcktes ett för stort utskick först vid sändning, efter att man
        fyllt i allt annat.
        """
        label = getattr(self, "_attachment_size_label", None)
        if label is None:
            return
        total = self._attachment_total_bytes()
        if not self._attachments:
            label.setText("")
            label.setVisible(False)
            return
        label.setVisible(True)
        try:
            from core.email_sender import MAX_TOTAL_ATTACHMENTS_MB

            limit_mb = int(MAX_TOTAL_ATTACHMENTS_MB)
        except Exception:
            limit_mb = 50
        used_mb = total / (1024 * 1024)
        text = f"📦 {_format_size(total)} av {limit_mb} MB"
        if used_mb >= limit_mb:
            label.setText(f"⛔ {text} – för stort, ta bort något innan du skickar")
        elif used_mb >= limit_mb * 0.8:
            label.setText(f"⚠️ {text} – nära gränsen")
        else:
            label.setText(text)

    # ────────────────────────────────────────────────────────────────
    # Mottagare och adressbok
    # ────────────────────────────────────────────────────────────────

    def _load_contacts_for_address_book(self) -> List[Dict[str, Any]]:
        path = self._contacts_path()
        if not path.exists():
            self._status(f"⚠️ contacts.json saknas: {path}", "warning")
            return []

        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            QMessageBox.warning(
                self, "Adressbok", f"Kunde inte läsa contacts.json:\n{exc}"
            )
            return []

        raw_contacts: List[Any]
        if isinstance(data, dict) and isinstance(data.get("contacts"), list):
            raw_contacts = data["contacts"]
        elif isinstance(data, list):
            raw_contacts = data
        elif isinstance(data, dict):
            raw_contacts = []
            for email, value in data.items():
                if isinstance(value, dict):
                    item = dict(value)
                    item.setdefault("email", email)
                    raw_contacts.append(item)
        else:
            raw_contacts = []

        contacts: List[Dict[str, Any]] = []
        seen: set = set()
        for item in raw_contacts:
            if not isinstance(item, dict):
                continue
            email = _clean_email(item.get("email", ""))
            if not _looks_like_email(email):
                continue
            key = email.lower()
            if key in seen:
                continue
            seen.add(key)

            categories = item.get(
                "categories",
                item.get("category", item.get("group", "Okategoriserad")),
            )
            if isinstance(categories, str):
                categories = [categories]
            if not isinstance(categories, list):
                categories = ["Okategoriserad"]

            contacts.append(
                {
                    "email": email,
                    "name": str(item.get("name", "") or email),
                    "company": str(item.get("company", "") or ""),
                    "categories": [
                        str(cat)
                        for cat in categories
                        if str(cat).strip()
                    ]
                    or ["Okategoriserad"],
                }
            )
        return contacts

    def _contact_lang(self, email: str) -> str:
        """(v5.3) Språk för en kontakt från adressboken, annars 'sv'."""
        store = getattr(self, "_contact_store", None)
        if store is not None:
            try:
                contact = store.get(email)
                if contact is not None:
                    lang = str(getattr(contact, "language", "sv") or "sv")
                    return "en" if lang.lower() == "en" else "sv"
            except Exception:
                log.debug("Kunde inte läsa kontaktspråk för %s", email,
                          exc_info=True)
        return "sv"

    def _address_book_add_callback(
        self, emails: List[str], target: str
    ) -> None:
        """Callback från AddressBookDialog – dialogen ska förbli öppen."""
        added = 0
        for email in emails:
            added += self._add_recipient(
                target,
                email=email,
                show_warning=False,
                lang=self._contact_lang(email),
            )
        self._refresh_preview()
        if added:
            self._status(
                f"📒 {added} mottagare tillagda i "
                f"{'To' if target == 'to' else 'Bcc'}",
                "success",
            )
        else:
            self._status("ℹ️ Inga nya mottagare tillagda", "info")

    def _open_address_book(self) -> None:
        if AddressBookDialog is not None and self._contact_store is not None:
            try:
                dialog = AddressBookDialog(
                    self,
                    self._contact_store,
                    self._style,
                    on_add=self._address_book_add_callback,
                )
                dialog.show()
                return
            except TypeError:
                # Om äldre signatur saknar on_add, kör kompatibilitetsväg.
                try:
                    dialog = AddressBookDialog(
                        self, self._contact_store, self._style
                    )
                    result = dialog.show()
                    for email in result.get("to", []):
                        self._add_recipient(
                            "to",
                            email=email,
                            show_warning=False,
                            lang=self._contact_lang(email),
                        )
                    for email in result.get("bcc", []):
                        self._add_recipient(
                            "bcc",
                            email=email,
                            show_warning=False,
                            lang=self._contact_lang(email),
                        )
                    self._refresh_preview()
                    return
                except Exception:
                    log.exception(
                        "Kunde inte öppna AddressBookDialog via "
                        "kompatibilitetsväg"
                    )
            except Exception:
                log.exception("Kunde inte öppna AddressBookDialog")

        # Fallback om script.recipients saknas.
        contacts = self._load_contacts_for_address_book()
        if not contacts:
            QMessageBox.information(
                self,
                "Adressbok",
                "Inga kontakter hittades i adresslistor/contacts.json.",
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("📒 Adressbok – välj mottagare")
        dialog.setModal(True)
        dialog.resize(760, 520)
        try:
            from ui.screen_fit import fit_dialog_to_screen
            fit_dialog_to_screen(dialog, fraction=0.94, min_width=720, min_height=480)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

        layout = QVBoxLayout(dialog)
        info = QLabel(
            "Markera kontakter och lägg till dem som mottagare för individuella mejl. "
            "Dialogen stannar öppen."
        )
        info.setProperty("cssClass", "subtext")
        layout.addWidget(info)

        tree = QTreeWidget()
        tree.setColumnCount(4)
        tree.setHeaderLabels(["Namn", "E-post", "Företag", "Kategorier"])
        tree.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        tree.setRootIsDecorated(False)
        tree.setAlternatingRowColors(True)
        tree.header().setSectionsMovable(True)
        tree.header().setSectionsClickable(True)
        tree.header().setSortIndicatorShown(True)
        for contact in contacts:
            row = QTreeWidgetItem(
                [
                    contact["name"],
                    contact["email"],
                    contact["company"],
                    ", ".join(contact["categories"]),
                ]
            )
            row.setData(0, Qt.ItemDataRole.UserRole, contact["email"])
            tree.addTopLevelItem(row)
        tree.setSortingEnabled(True)
        tree.sortItems(0, Qt.SortOrder.AscendingOrder)
        tree.resizeColumnToContents(0)
        tree.resizeColumnToContents(1)
        layout.addWidget(tree, stretch=1)

        feedback = QLabel(
            "Välj kontakter och klicka på Lägg till mottagare."
        )
        feedback.setProperty("cssClass", "subtext")
        feedback.setWordWrap(True)
        layout.addWidget(feedback)

        buttons = QHBoxLayout()
        btn_all = QPushButton("Markera alla")
        btn_all.clicked.connect(lambda: tree.selectAll())
        buttons.addWidget(btn_all)

        btn_none = QPushButton("Avmarkera")
        btn_none.clicked.connect(lambda: tree.clearSelection())
        buttons.addWidget(btn_none)

        buttons.addStretch()

        btn_to = QPushButton("➕ Lägg till mottagare")
        btn_to.setProperty("cssClass", "accent")
        buttons.addWidget(btn_to)

        btn_bcc = QPushButton("➕ Lägg i Bcc")
        btn_bcc.hide()
        btn_bcc.setProperty("cssClass", "purple")
        buttons.addWidget(btn_bcc)

        # (v5.5) Lägg till ALLA visade kontakter direkt i To/Bcc
        btn_all_to = QPushButton("➕ Lägg till alla visade")
        btn_all_to.setProperty("cssClass", "accent")
        btn_all_to.clicked.connect(lambda: add_all("to"))
        buttons.addWidget(btn_all_to)

        btn_all_bcc = QPushButton("➕ Alla visade → Bcc")
        btn_all_bcc.hide()
        btn_all_bcc.setProperty("cssClass", "purple")
        btn_all_bcc.clicked.connect(lambda: add_all("bcc"))
        buttons.addWidget(btn_all_bcc)

        btn_done = QPushButton("✅ Klar")
        btn_done.clicked.connect(dialog.accept)
        buttons.addWidget(btn_done)

        btn_cancel = QPushButton("Stäng")
        btn_cancel.clicked.connect(dialog.reject)
        buttons.addWidget(btn_cancel)
        layout.addLayout(buttons)

        def selected_emails() -> List[str]:
            return _dedupe(
                [
                    str(item.data(0, Qt.ItemDataRole.UserRole) or "")
                    for item in tree.selectedItems()
                ]
            )

        def add_selected(target: str) -> None:
            emails = selected_emails()
            if not emails:
                QMessageBox.information(
                    dialog, "Adressbok", "Markera minst en kontakt först."
                )
                return
            added = 0
            for email in emails:
                added += self._add_recipient(
                    target,
                    email=email,
                    show_warning=False,
                    lang=self._contact_lang(email),
                )
            self._refresh_preview()
            feedback.setText(
                f"✅ {added} adress(er) lades till i "
                f"{'To' if target == 'to' else 'Bcc'}."
            )

        def all_emails() -> List[str]:
            """Alla e-postadresser i trädet (alla visade kontakter)."""
            emails: List[str] = []
            for index in range(tree.topLevelItemCount()):
                item = tree.topLevelItem(index)
                raw = item.data(0, Qt.ItemDataRole.UserRole)
                if raw:
                    emails.append(str(raw))
            return _dedupe(emails)

        def add_all(target: str) -> None:
            """(v5.5) Lägg till ALLA visade kontakter direkt i To/Bcc."""
            emails = all_emails()
            if not emails:
                QMessageBox.information(
                    dialog,
                    "Adressbok",
                    "Inga kontakter att lägga till.",
                )
                return
            added = 0
            for email in emails:
                added += self._add_recipient(
                    target,
                    email=email,
                    show_warning=False,
                    lang=self._contact_lang(email),
                )
            self._refresh_preview()
            feedback.setText(
                f"✅ {added} adress(er) lades till i "
                f"{'To' if target == 'to' else 'Bcc'} "
                f"(alla visade)."
            )

        btn_to.clicked.connect(lambda: add_selected("to"))
        btn_bcc.clicked.connect(lambda: add_selected("bcc"))
        tree.itemDoubleClicked.connect(lambda *_args: add_selected("to"))
        dialog.exec()

    def _add_recipient(
        self,
        target: str,
        email: Optional[str] = None,
        show_warning: bool = True,
        lang: Optional[str] = None,
    ) -> int:
        target = "to"  # Unified individual-recipient list, including legacy imports.
        line = self._to_input
        list_widget = self._to_list if target == "to" else self._bcc_list

        value = (email if email is not None else line.text()).strip()
        if not value:
            return 0

        # E-postlistor kan klistras direkt i inmatningsfältet:
        # flera adresser med komma/semikolon/mellanslag hanteras i bulk.
        extracted = extract_email_addresses(value)
        if len(extracted) > 1:
            added = self._add_recipients(target, extracted, lang=lang)
            if email is None:
                line.clear()
            return added
        if len(extracted) == 1:
            value = extracted[0]

        if not _looks_like_email(value):
            if show_warning:
                QMessageBox.warning(
                    self,
                    "Ogiltig e-post",
                    f"'{value}' ser inte ut som en e-postadress.",
                )
            return 0

        current = self._list_items(list_widget)
        if value.lower() in {item.lower() for item in current}:
            if show_warning:
                QMessageBox.warning(self, "Dubbel mottagare", "Adressen finns redan i den här mottagarlistan.")
            if email is None:
                line.clear()
            return 0

        # (v5.2) Språk för mottagaren: explicit → dropdown → SV
        if lang is None:
            lang = "sv"
            combo = getattr(self, "_new_lang_combo", None)
            if combo is not None:
                try:
                    lang = str(combo.currentData() or "sv")
                except Exception:
                    lang = "sv"

        item = QListWidgetItem(f"{value} {_lang_tag(lang)}")
        item.setData(Qt.ItemDataRole.UserRole, "en" if str(lang).lower() == "en" else "sv")
        # (#F57) Kontaktens anteckning som verktygstips i mottagarlistan.
        note = self._contact_note_for(value)
        if note:
            item.setToolTip(f"📝 {note}")
        list_widget.addItem(item)
        if email is None:
            line.clear()
        self._update_en_only_placeholder_visibility()
        self._refresh_preview()
        return 1

    def _contact_note_for(self, email: str) -> str:
        """Anteckningen för en adress (#F57), tom sträng om ingen finns."""
        store = getattr(self, "_contact_store", None)
        if store is None or not email:
            return ""
        try:
            contact = store.get(email)
        except Exception:
            log.debug("Kunde inte läsa kontaktanteckning", exc_info=True)
            return ""
        return str(getattr(contact, "note", "") or "").strip() if contact else ""

    def _add_recipients(
        self,
        target: str,
        emails: Sequence[str],
        *,
        lang: Optional[str] = None,
    ) -> int:
        """Lägg till flera mottagare och returnera antal nya adresser."""
        added = 0
        seen = set()
        for raw_email in emails:
            email = str(raw_email or "").strip().lower()
            if not email or email in seen:
                continue
            seen.add(email)
            use_lang = lang
            if use_lang is None:
                store = getattr(self, "_contact_store", None)
                contact = None
                if store is not None:
                    try:
                        contact = store.get(email)
                    except Exception:
                        contact = None
                if contact is not None:
                    use_lang = self._contact_lang(email)
            added += self._add_recipient(
                target,
                email=email,
                show_warning=False,
                lang=use_lang,
            )
        return added

    def _add_parsed_recipient_list(self, target: str, parsed: Any) -> Dict[str, int]:
        """Lägg en tolkad e-postlista i To/Bcc och visa importstatistik."""
        list_widget = self._to_list if target == "to" else self._bcc_list
        existing = {
            item.strip().lower()
            for item in self._list_items(list_widget)
            if item.strip()
        }
        stats = {
            "added": 0,
            "duplicates": int(getattr(parsed, "duplicates", 0) or 0),
            "invalid": int(getattr(parsed, "invalid", 0) or 0),
        }

        for contact in getattr(parsed, "contacts", []):
            email = str(getattr(contact, "email", "") or "").strip().lower()
            if not email:
                stats["invalid"] += 1
                continue
            if email in existing:
                stats["duplicates"] += 1
                continue
            language = str(getattr(contact, "language", "") or "").strip().lower()
            added = self._add_recipients(
                target,
                [email],
                lang=language if language in ("sv", "en") else None,
            )
            if added:
                stats["added"] += added
                existing.add(email)
            else:
                stats["duplicates"] += 1

        target_label = "To" if target == "to" else "Bcc"
        if stats["added"]:
            self._status(
                tr(
                    "emaillist.added_status",
                    added=stats["added"],
                    target=target_label,
                    duplicates=stats["duplicates"],
                    invalid=stats["invalid"],
                ),
                "success",
            )
        else:
            self._status(
                tr(
                    "emaillist.no_new_status",
                    target=target_label,
                    duplicates=stats["duplicates"],
                    invalid=stats["invalid"],
                ),
                "info",
            )
        return stats

    def _paste_recipient_list(self, target: str) -> None:
        """Dialog: klistra in adresser/rader direkt i To eller Bcc."""
        target_label = "To" if target == "to" else "Bcc"
        dialog = QDialog(self)
        dialog.setWindowTitle(
            tr("emaillist.paste_recipients_title", target=target_label)
        )
        dialog.setModal(True)
        dialog.resize(720, 540)

        layout = QVBoxLayout(dialog)
        editor = QPlainTextEdit()
        editor.setPlaceholderText(tr("emaillist.text_placeholder"))
        editor.setMinimumHeight(260)
        layout.addWidget(editor, stretch=1)

        hint = QLabel(tr("emaillist.hint"))
        hint.setWordWrap(True)
        hint.setProperty("cssClass", "subtext")
        layout.addWidget(hint)

        store = getattr(self, "_contact_store", None)
        can_save_contacts = bool(
            store is not None
            and callable(getattr(store, "import_email_list_text", None))
        )
        save_checkbox = QCheckBox(tr("emaillist.save_contacts"))
        save_checkbox.setEnabled(can_save_contacts)
        layout.addWidget(save_checkbox)

        category_row = QHBoxLayout()
        category_row.addWidget(QLabel(tr("emaillist.list_name_label")))
        category_edit = QLineEdit()
        category_edit.setPlaceholderText(tr("emaillist.list_name_placeholder"))
        category_edit.setEnabled(False)
        category_row.addWidget(category_edit, stretch=1)
        layout.addLayout(category_row)
        save_checkbox.toggled.connect(category_edit.setEnabled)

        parsed_holder: Dict[str, Any] = {}
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        import_button = buttons.addButton(
            tr("emaillist.import_action"),
            QDialogButtonBox.ButtonRole.AcceptRole,
        )
        import_button.setProperty("cssClass", "success")
        import_button.setDefault(True)

        def _accept_paste() -> None:
            text = editor.toPlainText()
            if not text.strip():
                QMessageBox.warning(
                    dialog,
                    tr("emaillist.paste_recipients_title", target=target_label),
                    tr("emaillist.empty_text"),
                )
                return
            parsed = parse_email_list_text(text)
            if not parsed.emails:
                QMessageBox.warning(
                    dialog,
                    tr("emaillist.paste_recipients_title", target=target_label),
                    tr("emaillist.no_valid"),
                )
                return
            parsed_holder["parsed"] = parsed
            dialog.accept()

        buttons.accepted.connect(_accept_paste)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        parsed = parsed_holder.get("parsed")
        if parsed is None:
            return

        if save_checkbox.isChecked() and can_save_contacts:
            default_language = "sv"
            combo = getattr(self, "_new_lang_combo", None)
            if combo is not None:
                try:
                    default_language = str(combo.currentData() or "sv")
                except Exception:
                    default_language = "sv"
            try:
                store.import_email_list_text(
                    editor.toPlainText(),
                    category=category_edit.text().strip(),
                    default_language=default_language,
                )
            except Exception:
                log.warning(
                    "Kunde inte spara inklistrad mottagarlista i adressboken",
                    exc_info=True,
                )

        self._add_parsed_recipient_list(target, parsed)

    def _import_recipient_list(self, target: str) -> None:
        """Importera TXT/CSV/TSV direkt till To eller Bcc."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("emaillist.file_title"),
            "",
            tr("emaillist.file_filter"),
        )
        if not path:
            return
        try:
            parsed = read_email_list_file(path)
        except Exception as exc:
            QMessageBox.critical(
                self, tr("emaillist.failed_title"), str(exc)
            )
            return
        if not parsed.emails:
            QMessageBox.warning(
                self,
                tr("emaillist.file_title"),
                tr("emaillist.no_valid"),
            )
            return
        self._add_parsed_recipient_list(target, parsed)

    def _remove_selected_recipients(self, target: str) -> None:
        list_widget = self._to_list if target == "to" else self._bcc_list
        for item in reversed(list_widget.selectedItems()):
            list_widget.takeItem(list_widget.row(item))
        self._update_en_only_placeholder_visibility()
        self._refresh_preview()

    def _clear_recipients(self, target: str) -> None:
        list_widget = self._to_list if target == "to" else self._bcc_list
        list_widget.clear()
        self._update_en_only_placeholder_visibility()
        self._refresh_preview()

    def _list_items(self, widget: QListWidget) -> List[str]:
        """Alla e-postadresser i listan (språktaggen tas bort, v5.2)."""
        return [
            _strip_lang_tag(widget.item(index).text()).strip()
            for index in range(widget.count())
            if _strip_lang_tag(widget.item(index).text()).strip()
        ]

    def _list_langs(self, widget: QListWidget) -> Dict[str, str]:
        """(v5.2) Språk per mottagare: {e-post: "sv"/"en"} (fallback sv)."""
        langs: Dict[str, str] = {}
        for index in range(widget.count()):
            item = widget.item(index)
            email = _strip_lang_tag(item.text()).strip()
            if not email:
                continue
            raw = str(item.data(Qt.ItemDataRole.UserRole) or "sv")
            langs[email] = "en" if raw.lower() == "en" else "sv"
        return langs

    def _has_en_recipient(self) -> bool:
        """True om minst en To/Bcc-mottagare är märkt [EN]."""
        try:
            to_lang = self._list_langs(self._to_list) if hasattr(self, "_to_list") else {}
            bcc_lang = (
                self._list_langs(self._bcc_list) if hasattr(self, "_bcc_list") else {}
            )
        except Exception:
            return False
        return any(v == "en" for v in to_lang.values()) or any(
            v == "en" for v in bcc_lang.values()
        )

    def _update_en_only_placeholder_visibility(self) -> None:
        """Visa VIN-fältet (inkl. 'Har ej VIN') bara när det finns EN-mottagare."""
        show = self._has_en_recipient()
        if (
            show
            and not getattr(self, "_in_rebuild_ph", False)
            and "vin" not in {str(k).lower() for k in self._ph_inputs}
        ):
            self._rebuild_ph()
            return
        rows = getattr(self, "_ph_row_widgets", {}) or {}
        for key, widgets in rows.items():
            if str(key).lower() not in EN_ONLY_PLACEHOLDERS:
                continue
            for widget in widgets:
                try:
                    widget.setVisible(show)
                except Exception:
                    log.debug("undantag ignorerat", exc_info=True)
        self._update_ph_status()

    def _toggle_recipient_lang(
        self, widget: QListWidget, item: Any
    ) -> None:
        """(v5.2) Dubbelklick: växla språk SV↔EN för en mottagare."""
        email = _strip_lang_tag(item.text()).strip()
        if not email:
            return
        current = str(item.data(Qt.ItemDataRole.UserRole) or "sv")
        new_lang = "sv" if current.lower() == "en" else "en"
        item.setText(f"{email} {_lang_tag(new_lang)}")
        item.setData(Qt.ItemDataRole.UserRole, new_lang)
        self._update_en_only_placeholder_visibility()
        self._refresh_preview()
        self._status(f"🌐 {email}: {_lang_tag(new_lang)}", "info")

    def _recipient_context_menu(
        self, widget: QListWidget, target: str, pos: QPoint
    ) -> None:
        """(v5.2) Högerklick: sätt språk SV/EN på markerade mottagare."""
        del target
        item = widget.itemAt(pos)
        if item is not None and not item.isSelected():
            widget.setCurrentItem(item)
            item.setSelected(True)
        selected = widget.selectedItems()
        if not selected:
            return

        menu = QMenu(self)
        act_sv = menu.addAction("🇸🇪 Sätt svenska (SV)")
        act_en = menu.addAction("🇬🇧 Sätt engelska (EN)")
        chosen = menu.exec(widget.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        new_lang = "en" if chosen == act_en else "sv"
        for it in selected:
            email = _strip_lang_tag(it.text()).strip()
            if not email:
                continue
            it.setText(f"{email} {_lang_tag(new_lang)}")
            it.setData(Qt.ItemDataRole.UserRole, new_lang)
        self._update_en_only_placeholder_visibility()
        self._refresh_preview()
        self._status(
            f"🌐 {len(selected)} mottagare: {_lang_tag(new_lang)}", "info"
        )

    def _load_default_recipients(self) -> None:
        """Ladda standard-To + standard-Bcc + arkivkopia (v4.9).

        Körs vid start OCH efter formulärrensning – så standardadresserna
        kommer alltid tillbaka efter att mailet skickats.
        """
        # Standard-To (v4.9) – slipper lägga till varje gång
        for email in self.settings.get("default_to", []) or []:
            if isinstance(email, str) and _looks_like_email(email):
                self._add_recipient("to", email=email, show_warning=False)

        # Standard-Bcc
        for email in self.settings.get("default_bcc", []) or []:
            if isinstance(email, str) and _looks_like_email(email):
                self._add_recipient("bcc", email=email, show_warning=False)

        # Arkivkopia: fast adress som alltid får kopia (dold Bcc)
        archive = str(
            self.settings.get("archive_copy_email", "") or ""
        ).strip()
        if archive and _looks_like_email(archive):
            self._add_recipient("bcc", email=archive, show_warning=False)

        bcc_count = self._bcc_list.count()
        if bcc_count and self.bus is not None:
            try:
                self.bus.publish(
                    "recipients.default_loaded", {"bcc_count": bcc_count}
                )
            except Exception:
                log.debug(
                    "recipients.default_loaded publish misslyckades",
                    exc_info=True,
                )

    # Bakåtkompatibelt alias
    _load_default_bcc = _load_default_recipients

    # ────────────────────────────────────────────────────────────────
    # Preview och sändsammanfattning
    # ────────────────────────────────────────────────────────────────

    def _on_send_profile_preview_changed(self, _index=-1):
        if hasattr(self, "_tpl_combo"):
            self._scan_tpls()
            self._refresh_template_tools_list()
        self._refresh_preview()
        profile = self._selected_sender_profile(getattr(self, "_send_profile_combo", None))
        preview = getattr(self, "preview_tab", None)
        if preview is not None and profile.get("signature_logo"):
            preview.set_view("html")

    def _update_profile_color_markers(self):
        from core.sender_profiles import normalize_profile_color
        profile = self._selected_sender_profile(getattr(self, "_send_profile_combo", None))
        color = normalize_profile_color(profile.get("profile_color"))
        text = self._sender_profile_display(profile)
        for owner, attr in ((self, "_send_profile_marker"),
                            (getattr(self, "preview_tab", None), "_preview_profile_marker")):
            if owner is None:
                continue
            marker = getattr(owner, attr, None)
            if marker is None:
                marker = QLabel(owner)
                marker.setWordWrap(True)
                setattr(owner, attr, marker)
                if owner is not self:
                    owner.layout().insertWidget(0, marker)
            marker.setText(text)
            marker.setStyleSheet("border-left: 8px solid " + color + "; padding: 6px;")
        for attr in ("_tpl_combo", "_tpl_tools_list"):
            widget = getattr(self, attr, None)
            if widget is not None:
                widget.setStyleSheet("border-left: 6px solid " + color + ";")

    def _refresh_preview(self) -> None:
        self._refresh_template_bcc_label()
        preview = getattr(self, "preview_tab", None)
        if preview is None or not hasattr(preview, "render"):
            return
        try:
            self._update_profile_color_markers()
            body = self._editor.toPlainText()
            free_text = (
                self._free_edit.toPlainText().strip()
                if hasattr(self, "_free_edit")
                else ""
            )
            if free_text:
                from core.email_sender import append_free_text
                body = append_free_text(body, free_text, False)
            from core.signatures import preview_signature
            from core.email_sender import text_to_html
            from script.templates import apply_placeholders
            body = apply_placeholders(body, self._get_ph())
            profile = self._selected_sender_profile(getattr(self, "_send_profile_combo", None))
            body, body_html = preview_signature(body, text_to_html(body), profile)
            subject_for_preview = self._ensure_subject_contains_model_and_reg(
                update_field=False
            )
            preview.render(
                subject_for_preview, body, body_html=body_html, placeholders=self._get_ph()
            )
            self._update_send_summary()
        except Exception as exc:
            preview.render(subject_for_preview if "subject_for_preview" in locals() else "", tr("signature.error", error=str(exc)))
            log.debug("Kunde inte uppdatera preview", exc_info=True)

    def _update_send_summary(self) -> None:
        if not hasattr(self, "_send_summary"):
            return
        to_n = self._to_list.count() if hasattr(self, "_to_list") else 0
        bcc_n = self._bcc_list.count() if hasattr(self, "_bcc_list") else 0
        img_n = sum(1 for path in self._attachments if _is_image(path))
        file_n = len(self._attachments) - img_n
        subject_text = (
            self._ensure_subject_contains_model_and_reg(update_field=False)
            or "(tomt)"
        )
        # (v5.2) Språkfördelning i sammanfattningen
        lang_text = ""
        if hasattr(self, "_to_list") and hasattr(self, "_bcc_list"):
            en_n = sum(
                1 for v in self._list_langs(self._to_list).values() if v == "en"
            ) + sum(
                1 for v in self._list_langs(self._bcc_list).values() if v == "en"
            )
            total_n = to_n + bcc_n
            if total_n > 0:
                lang_text = f" · 🌐 SV {total_n - en_n} · EN {en_n}"
        profile_text = ""
        try:
            profile = self._selected_sender_profile(
                getattr(self, "_send_profile_combo", None)
            )
            if profile:
                profile_text = " · " + tr(
                    "profile.summary",
                    name=str(profile.get("name") or "Standard"),
                    email=str(profile.get("sender_email") or "–"),
                )
        except Exception:
            profile_text = ""
        self._send_summary.setText(
            f"Individuella mottagare: {to_n + bcc_n} · Bilagor: {len(self._attachments)} "
            f"({img_n} bilder, {file_n} övriga filer){lang_text} · "
            f"Ämne: {subject_text}{profile_text}"
        )
        self._update_mass_plan_hint(to_n + bcc_n)
        self._update_template_profile_warning()

    # ────────────────────────────────────────────────────────────────
    # Kontakter-flik
    # ────────────────────────────────────────────────────────────────

    def _build_contacts_tab(self) -> QWidget:
        # Primär modern implementation via separat ContactsTab-modul.
        if ContactsTabUI is not None and self._contact_store is not None:
            try:
                self._contacts_tab = ContactsTabUI(
                    parent=self,
                    store=self._contact_store,
                    event_bus=self.bus,
                    on_add_to=self._contacts_tab_add_to,
                    theme_engine=self._style,
                )
                return self._contacts_tab
            except Exception:
                log.warning(
                    "Kunde inte initiera ContactsTabUI – fallback används",
                    exc_info=True,
                )

        # Fallback om extern kontaktflik inte är tillgänglig.
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self._contacts_search = QLineEdit()
        self._contacts_search.setPlaceholderText(
            "Sök namn, e-post, företag eller kategori…"
        )
        self._contacts_search.textChanged.connect(
            self._populate_contacts_table
        )
        top.addWidget(self._contacts_search, stretch=1)

        btn_reload = QPushButton("🔄 Ladda om")
        btn_reload.clicked.connect(self._reload_contacts_tab)
        top.addWidget(btn_reload)

        btn_add = QPushButton("➕ Ny kontakt")
        btn_add.setProperty("cssClass", "success")
        btn_add.clicked.connect(self._add_contact)
        top.addWidget(btn_add)

        btn_edit = QPushButton("✏️ Redigera")
        btn_edit.clicked.connect(self._edit_contact)
        top.addWidget(btn_edit)

        btn_delete = QPushButton("🗑️ Ta bort")
        btn_delete.setProperty("cssClass", "danger")
        btn_delete.clicked.connect(self._delete_contact)
        top.addWidget(btn_delete)
        layout.addLayout(top)

        self._contacts_info = QLabel("Kontakter laddas när fliken öppnas.")
        self._contacts_info.setProperty("cssClass", "subtext")
        layout.addWidget(self._contacts_info)

        self._contacts_table = QTableWidget(0, 4)
        self._contacts_table.setHorizontalHeaderLabels(
            ["Namn", "E-post", "Företag", "Kategorier"]
        )
        self._contacts_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self._contacts_table.setSelectionBehavior(
            QTableWidget.EditTrigger.SelectRows
            if hasattr(QTableWidget.EditTrigger, "SelectRows")
            else QTableWidget.SelectionBehavior.SelectRows
        )
        self._contacts_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._contacts_table.setAlternatingRowColors(True)
        c_header = self._contacts_table.horizontalHeader()
        c_header.setSectionsMovable(True)
        c_header.setSectionsClickable(True)
        c_header.setSortIndicatorShown(True)
        c_header.setStretchLastSection(True)
        c_header.setToolTip(
            "Klicka på en kolumnrubrik för att sortera – dra en rubrik i sidled för att flytta kolumnen."
        )
        self._contacts_table.setSortingEnabled(True)
        self._restore_header_order(c_header, "contacts_table_col_order")
        c_header.sectionMoved.connect(
            lambda *_a, h=c_header: self._save_header_order(h, "contacts_table_col_order")
        )
        self._contacts_table.itemDoubleClicked.connect(
            lambda *_args: self._edit_contact()
        )
        layout.addWidget(self._contacts_table, stretch=1)
        return widget

    def _save_header_order(self, header: QHeaderView, key: str) -> None:
        try:
            order = [header.logicalIndex(v) for v in range(header.count())]
            self.settings.set(key, order)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

    def _restore_header_order(self, header: QHeaderView, key: str) -> None:
        try:
            order = self.settings.get(key)
            if not isinstance(order, list) or len(order) != header.count():
                return
            if sorted(int(x) for x in order) != list(range(header.count())):
                return
            for target_visual, logical in enumerate(order):
                cur_visual = header.visualIndex(int(logical))
                if cur_visual != target_visual:
                    header.moveSection(cur_visual, target_visual)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

    def _contacts_tab_add_to(self, emails: List[str], target: str) -> None:
        """Callback från ContactsTab för att lägga markerade i To/Bcc."""
        added = 0
        for email in emails:
            added += self._add_recipient(
                target,
                email=email,
                show_warning=False,
                lang=self._contact_lang(email),
            )
        self._refresh_preview()
        if added:
            self._status(
                f"👥 {added} kontakt(er) lades till i "
                f"{'To' if target == 'to' else 'Bcc'}",
                "success",
            )
        else:
            self._status("ℹ️ Inga nya mottagare tillagda", "info")

    def _reload_contacts_tab(self) -> None:
        if hasattr(self, "_contacts_tab") and self._contacts_tab is not None:
            try:
                if hasattr(self._contacts_tab, "reload"):
                    self._contacts_tab.reload()
                elif hasattr(self._contacts_tab, "refresh_list"):
                    self._contacts_tab.refresh_list()
                return
            except Exception:
                log.warning(
                    "Kunde inte ladda om ContactsTabUI", exc_info=True
                )

        if self._contact_store is None:
            if hasattr(self, "_contacts_info"):
                self._contacts_info.setText(
                    "⚠️ Kontaktlagring är inte tillgänglig."
                )
            return

        try:
            self._contact_store.reload()
        except Exception:
            log.warning("Kunde inte ladda om ContactStore", exc_info=True)
        self._populate_contacts_table()

    def _populate_contacts_table(self) -> None:
        if self._contact_store is None:
            return
        query = (
            self._contacts_search.text().strip().lower()
            if hasattr(self, "_contacts_search")
            else ""
        )
        contacts = self._contact_store.all()
        if query:
            filtered = []
            for contact in contacts:
                categories = ", ".join(getattr(contact, "categories", []))
                haystack = " | ".join(
                    [
                        str(getattr(contact, "name", "")),
                        str(getattr(contact, "email", "")),
                        str(getattr(contact, "company", "")),
                        categories,
                    ]
                ).lower()
                if query in haystack:
                    filtered.append(contact)
            contacts = filtered

        contacts.sort(
            key=lambda contact: (
                getattr(contact, "name", "")
                or getattr(contact, "email", "")
            ).lower()
        )

        table = self._contacts_table
        was_sorting = table.isSortingEnabled()
        table.setSortingEnabled(False)
        try:
            table.setRowCount(len(contacts))
            for row, contact in enumerate(contacts):
                name = str(getattr(contact, "name", ""))
                email = str(getattr(contact, "email", ""))
                company = str(getattr(contact, "company", ""))
                categories = ", ".join(getattr(contact, "categories", []))
                values = [name, email, company, categories]
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if column == 1:
                        item.setData(Qt.ItemDataRole.UserRole, email)
                    table.setItem(row, column, item)
            table.resizeColumnsToContents()
        finally:
            table.setSortingEnabled(was_sorting)
        self._contacts_info.setText(f"📒 {len(contacts)} kontakt(er) visas")

    def _selected_contact_email(self) -> Optional[str]:
        items = self._contacts_table.selectedItems()
        if not items:
            return None
        row = items[0].row()
        item = self._contacts_table.item(row, 1)
        return item.text().strip() if item else None

    def _add_contact(self) -> None:
        if (
            self._contact_store is None
            or AddContactDialog is None
            or _StoreAdapter is None
        ):
            QMessageBox.warning(
                self, "Kontakter", "Kontaktredigering är inte tillgänglig just nu."
            )
            return
        adapter = _StoreAdapter(self._contact_store)
        dialog = AddContactDialog(self, adapter, self._style)
        result = dialog.show()
        if result:
            self._reload_contacts_tab()
            self._status(
                f"✅ Kontakt sparad: {result.display_name()}", "success"
            )

    def _edit_contact(self) -> None:
        email = self._selected_contact_email()
        if not email:
            QMessageBox.information(
                self, "Kontakter", "Markera en kontakt först."
            )
            return
        if (
            self._contact_store is None
            or AddContactDialog is None
            or _StoreAdapter is None
        ):
            QMessageBox.warning(
                self, "Kontakter", "Kontaktredigering är inte tillgänglig just nu."
            )
            return
        contact = self._contact_store.get(email)
        if contact is None:
            return
        adapter = _StoreAdapter(self._contact_store)
        dialog = AddContactDialog(
            self, adapter, self._style, edit_contact=contact
        )
        result = dialog.show()
        if result:
            self._reload_contacts_tab()
            self._status(
                f"✅ Kontakt uppdaterad: {result.display_name()}", "success"
            )

    def _delete_contact(self) -> None:
        email = self._selected_contact_email()
        if not email:
            QMessageBox.information(
                self, "Kontakter", "Markera en kontakt först."
            )
            return
        if self._contact_store is None:
            return

        reply = QMessageBox.question(
            self,
            "Ta bort kontakt",
            f"Vill du ta bort {email}?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            if self._contact_store.delete(email):
                self._contact_store.save()
                self._reload_contacts_tab()
                self._status(f"🗑️ Kontakt borttagen: {email}", "success")
        except Exception:
            log.exception("Kunde inte ta bort kontakt")
            QMessageBox.critical(
                self, "Kontakter", "Kunde inte ta bort kontakt."
            )

    # ────────────────────────────────────────────────────────────────
    # Historik-flik
    # ────────────────────────────────────────────────────────────────

    def _build_history_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        header = QFrame()
        header.setProperty("cssClass", "step-green")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 16, 10)
        title = QLabel("📨 Historik över skickade mail")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 13pt; font-weight: bold; "
            "background: transparent;"
        )
        header_layout.addWidget(title, stretch=1)
        layout.addWidget(header)

        self._history_table = QTableWidget(0, 7)
        self._history_table.setHorizontalHeaderLabels(
            ["Tid", "Ämne", "Mall", "Mottagare", "Äldre mottagare", "Bilagor", "Status"]
        )
        self._history_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self._history_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self._history_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._history_table.setColumnHidden(4, True)
        self._history_table.setAlternatingRowColors(True)
        h_header = self._history_table.horizontalHeader()
        h_header.setStretchLastSection(True)
        h_header.setSectionsMovable(True)
        h_header.setSectionsClickable(True)
        h_header.setSortIndicatorShown(True)
        h_header.setToolTip(
            "Klicka på en rubrik för att sortera – dra en rubrik i sidled för att flytta kolumnen."
        )
        self._history_table.setSortingEnabled(True)
        self._restore_header_order(h_header, "history_table_col_order")
        h_header.sectionMoved.connect(
            lambda *_a, h=h_header: self._save_header_order(h, "history_table_col_order")
        )
        self._history_table.setToolTip(
            "Dubbelklicka en rad för att öppna mailet i Skicka-fliken. "
            "Kolumnrubriker kan sorteras med klick och flyttas med dra-och-släpp."
        )
        self._history_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self._history_table.customContextMenuRequested.connect(
            self._history_context_menu
        )
        # Dubbelklick på rad → öppna för redigering/återsändning (v4.9)
        self._history_table.itemDoubleClicked.connect(
            self._on_history_double_clicked
        )
        self._history_table.itemSelectionChanged.connect(
            self._update_history_open_button
        )
        layout.addWidget(self._history_table, stretch=1)

        hint = QLabel(
            "💡 Markera ett mail och klicka ✏️ Öppna / skicka om "
            "(eller dubbelklicka raden). Högerklick ger samma meny."
        )
        hint.setWordWrap(True)
        hint.setProperty("cssClass", "subtext")
        layout.addWidget(hint)

        from ui.responsive import WrapLayout
        buttons = WrapLayout()
        self._btn_open_history_mail = QPushButton("✏️ Öppna / skicka om")
        self._btn_open_history_mail.setProperty("cssClass", "send")
        self._btn_open_history_mail.setToolTip(
            "Öppna valt mail i Skicka-fliken för redigering eller återsändning."
        )
        self._btn_open_history_mail.clicked.connect(self._open_selected_history)
        self._btn_open_history_mail.setEnabled(False)
        buttons.addWidget(self._btn_open_history_mail)

        btn_refresh = QPushButton("🔄 Uppdatera")
        btn_refresh.setProperty("cssClass", "accent")
        btn_refresh.clicked.connect(self._refresh_history)
        buttons.addWidget(btn_refresh)

        btn_open = QPushButton("📂 Öppna historikfil")
        btn_open.clicked.connect(self._open_history_file)
        buttons.addWidget(btn_open)

        btn_clear = QPushButton("🧹 Rensa historik")
        btn_clear.setProperty("cssClass", "danger")
        btn_clear.clicked.connect(self._clear_history)
        buttons.addWidget(btn_clear)

        layout.addLayout(buttons)

        self._refresh_history()
        return widget

    def _history_path(self) -> Path:
        path = self._base_dir() / ".data" / "sent_history.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def _load_history(self) -> List[Dict[str, Any]]:
        path = self._history_path()
        if not path.exists():
            self._history_cache = None
            self._history_cache_sig = None
            return []
        try:
            st = path.stat()
            sig = (st.st_mtime_ns, st.st_size)
            if (
                getattr(self, "_history_cache_sig", None) == sig
                and isinstance(getattr(self, "_history_cache", None), list)
            ):
                return list(self._history_cache)
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            rows = data if isinstance(data, list) else []
            self._history_cache = list(rows)
            self._history_cache_sig = sig
            return rows
        except Exception:
            log.warning("Kunde inte läsa sändhistorik", exc_info=True)
            return []

    def _save_history(self, rows: List[Dict[str, Any]]) -> None:
        trimmed = rows[-500:]
        path = self._history_path()
        path.write_text(
            json.dumps(trimmed, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        try:
            st = path.stat()
            self._history_cache = list(trimmed)
            self._history_cache_sig = (st.st_mtime_ns, st.st_size)
        except OSError:
            self._history_cache = None
            self._history_cache_sig = None

    def _append_send_history(self, result: SendResult) -> None:
        from core.send_safety import registration_number
        params = dict(self._last_send_params or {})
        row = {
            "timestamp": datetime.datetime.now().isoformat(
                timespec="seconds"
            ),
            "subject": getattr(result, "subject", "")
            or params.get("subject", ""),
            "template": params.get(
                "template_name",
                self._tpl_combo.currentText()
                if hasattr(self, "_tpl_combo")
                else "",
            ),
            "to": list(params.get("recipients_to", [])),
            "bcc": list(params.get("recipients_bcc", [])),
            # (v5.2) Språk per mottagare sparas för återsändning
            "to_lang": dict(params.get("recipients_to_lang", {}) or {}),
            "bcc_lang": dict(params.get("recipients_bcc_lang", {}) or {}),
            "attachments": [
                Path(path).name for path in params.get("attachments", [])
            ],
            "attachments_count": len(params.get("attachments", [])),
            "registration_number": registration_number(params),
            "content_fingerprint": params.get("content_fingerprint", ""),
            "delivered_recipients": params.get("delivered_recipients", []),
            "success": bool(getattr(result, "success", False)),
            "elapsed_seconds": float(
                getattr(result, "elapsed_seconds", 0) or 0
            ),
            # (v4.8) Extra data för "Öppna för redigering / Skicka om"
            "template_name": params.get("template_name", ""),
            "body": str(params.get("body_plain", "") or ""),
            "free_text": str(params.get("free_text", "") or ""),
            "replacements": dict(params.get("replacements", {}) or {}),
            "include_english": bool(params.get("include_english", False)),
            "attachment_paths": [
                str(path) for path in params.get("attachments", [])
            ],
        }
        rows = self._load_history()
        rows.append(row)
        self._save_history(rows)
        self._refresh_history()

    def _refresh_history(self) -> None:
        # (#F60) Håll ämnesförslagen i takt med historiken.
        self._refresh_subject_suggestions()
        table = getattr(self, "_history_table", None)
        if table is None:
            return
        self._history_rows = list(reversed(self._load_history()))
        was_sorting = table.isSortingEnabled()
        table.setSortingEnabled(False)
        table.setUpdatesEnabled(False)
        try:
            table.setRowCount(len(self._history_rows))
            for row_idx, item in enumerate(self._history_rows):
                to_count = len(item.get("to", []) or [])
                bcc_count = len(item.get("bcc", []) or [])
                att_count = int(
                    item.get(
                        "attachments_count",
                        len(item.get("attachments", []) or []),
                    )
                    or 0
                )
                values = [
                    str(item.get("timestamp", "")).replace("T", " "),
                    str(item.get("subject", "")),
                    str(item.get("template", "")),
                    str(to_count),
                    str(bcc_count),
                    str(att_count),
                    "✅ Skickat" if item.get("success", False) else "❌ Fel",
                ]
                for col, value in enumerate(values):
                    cell = QTableWidgetItem()
                    if col in (3, 4, 5):
                        cell.setData(Qt.ItemDataRole.DisplayRole, int(value or 0))
                    else:
                        cell.setText(value)
                    cell.setData(Qt.ItemDataRole.UserRole, row_idx)
                    if value:
                        cell.setToolTip(value)
                    table.setItem(row_idx, col, cell)
            table.resizeColumnsToContents()
            for col_idx, max_w in ((0, 175), (1, 320), (2, 220)):
                if table.columnWidth(col_idx) > max_w:
                    table.setColumnWidth(col_idx, max_w)
        finally:
            table.setSortingEnabled(was_sorting)
            table.setUpdatesEnabled(True)
        self._update_history_open_button()

    def _history_index_for_visual_row(self, visual_row: int) -> int:
        table = getattr(self, "_history_table", None)
        total = len(getattr(self, "_history_rows", []) or [])
        if table is None or visual_row < 0 or visual_row >= table.rowCount():
            return -1
        for col in range(table.columnCount()):
            cell = table.item(visual_row, col)
            if cell is not None:
                raw_idx = cell.data(Qt.ItemDataRole.UserRole)
                if isinstance(raw_idx, int):
                    return history_selected_row(raw_idx, total)
        return history_selected_row(visual_row, total)

    def _history_current_row(self) -> int:
        table = getattr(self, "_history_table", None)
        if table is None:
            return -1
        return self._history_index_for_visual_row(table.currentRow())

    def _update_history_open_button(self) -> None:
        btn = getattr(self, "_btn_open_history_mail", None)
        if btn is None:
            return
        btn.setEnabled(self._history_current_row() >= 0)

    def _on_history_double_clicked(self, item: QTableWidgetItem) -> None:
        if item is None:
            return
        raw_idx = item.data(Qt.ItemDataRole.UserRole)
        target_idx = (
            history_selected_row(raw_idx, len(getattr(self, "_history_rows", []) or []))
            if isinstance(raw_idx, int)
            else self._history_index_for_visual_row(item.row())
        )
        if target_idx >= 0:
            self._open_history_for_edit(target_idx)

    def _open_selected_history(self) -> None:
        row = self._history_current_row()
        if row < 0:
            QMessageBox.information(
                self,
                "Historik",
                "Markera ett mail i listan och klicka ✏️ Öppna / skicka om.\n\n"
                "Tips: dubbelklicka på raden.",
            )
            return
        self._open_history_for_edit(row)

    def _history_context_menu(self, pos: QPoint) -> None:
        row = self._history_table.rowAt(pos.y())
        if row < 0 or row >= len(self._history_rows):
            return
        self._history_table.selectRow(row)

        menu = QMenu(self)
        menu.addAction(
            "✏️ Öppna för redigering / Skicka om",
            lambda: self._open_history_for_edit(row),
        )
        menu.addSeparator()
        menu.addAction(
            "👁️ Visa mottagare",
            lambda: self._show_history_recipients(row),
        )
        menu.addAction(
            "📋 Kopiera mottagare",
            lambda: self._copy_history_recipients(row),
        )
        menu.exec(self._history_table.viewport().mapToGlobal(pos))

    def _show_history_recipients(self, row: int) -> None:
        if row < 0 or row >= len(self._history_rows):
            return
        item = self._history_rows[row]
        to_list = list(item.get("to", []) or [])
        bcc_list = list(item.get("bcc", []) or [])
        total = len(to_list) + len(bcc_list)

        text = (
            f"Ämne: {item.get('subject', '')}\n"
            f"Mall: {item.get('template', '')}\n\n"
            f"To ({len(to_list)}):\n"
            + ("\n".join(to_list) if to_list else "(inga)")
            + "\n\n"
            f"Äldre mottagarlista ({len(bcc_list)}):\n"
            + ("\n".join(bcc_list) if bcc_list else "(inga)")
            + "\n\n"
            f"Totalt: {total} mottagare"
        )
        QMessageBox.information(self, "Mottagare för vald historikpost", text)

    def _copy_history_recipients(self, row: int) -> None:
        if row < 0 or row >= len(self._history_rows):
            return
        item = self._history_rows[row]
        recipients = _dedupe(
            list(item.get("to", []) or []) + list(item.get("bcc", []) or [])
        )
        if recipients:
            QApplication.clipboard().setText(
                "\n".join(recipients), QClipboard.Mode.Clipboard
            )
            self._status("📋 Mottagare kopierade från historiken", "success")

    def _open_history_for_edit(self, row: int) -> None:
        """Öppna en historikpost i formuläret för redigering/återsändning (v4.8).

        Återställer mall, ämne, brödtext, platshållarvärden, mottagare,
        fritext, engelska och bilagor (om sökvägarna finns sparade).
        Äldre historikposter utan extra-data återställer det som finns.
        """
        if row < 0 or row >= len(self._history_rows):
            return
        item = self._history_rows[row]

        tpl_name = str(
            item.get("template_name", "")
            or item.get("template", "")
            or ""
        ).strip()
        history_subject = str(item.get("subject", "") or "").strip()
        history_body = str(item.get("body", "") or "").strip()
        history_free = str(item.get("free_text", "") or "").strip()
        history_to = list(item.get("to", []) or [])
        history_bcc = list(item.get("bcc", []) or [])
        # (v5.2) Språktaggar från historiken återställs
        history_to_lang = dict(item.get("to_lang", {}) or {})
        history_bcc_lang = dict(item.get("bcc_lang", {}) or {})
        history_repl = dict(item.get("replacements", {}) or {})
        history_paths = list(item.get("attachment_paths", []) or [])

        # 1. Välj mall (om den fortfarande finns)
        tpl_loaded = False
        if tpl_name:
            idx = self._tpl_index_of(tpl_name)
            if idx >= 0:
                self._tpl_combo.setCurrentIndex(idx)
                self._on_tpl_sel(tpl_name)
                tpl_loaded = True
            else:
                log.warning(
                    "Historik: mallen '%s' saknas – återställer utan mall.",
                    tpl_name,
                )

        # 2. Ämne + brödtext (från historiken – kan skilja sig från mallfilen)
        self._subject.blockSignals(True)
        self._subject.setText(history_subject)
        self._subject.blockSignals(False)
        if history_body:
            self._editor.blockSignals(True)
            self._editor.setPlainText(history_body)
            self._editor.blockSignals(False)

        # 3. (v5.4) Ingen engelsk-knapp – mottagarnas språktaggar styr
        #    (återställs i steg 5 → engelska skickas automatiskt)

        # 4. Platshållarvärden (återuppbyggs med sparade värden)
        self.settings.set("replacements_values", history_repl)
        self._rebuild_ph()

        # 5. Mottagare (v5.2: språktaggar återställs)
        self._to_list.clear()
        self._bcc_list.clear()
        for email in history_to:
            self._add_recipient(
                "to",
                email=email,
                show_warning=False,
                lang=history_to_lang.get(email, "sv"),
            )
        for email in history_bcc:
            self._add_recipient(
                "bcc",
                email=email,
                show_warning=False,
                lang=history_bcc_lang.get(email, "sv"),
            )

        # 6. Fritext
        if history_free:
            self._free_edit.setPlainText(history_free)

        # 7. Bilagor – endast om fullständiga sökvägar finns kvar
        missing_attachments = 0
        if history_paths:
            existing = [p for p in history_paths if Path(p).exists()]
            self._add_attachment_paths(existing)
            missing_attachments = len(history_paths) - len(existing)
        else:
            missing_attachments = len(item.get("attachments", []) or [])

        # 8. Visa Skicka-fliken + uppdatera
        self.select_tab("send")
        self._refresh_preview()
        self._update_send_summary()

        # Status: tydlig återkoppling om något inte kunde återställas
        msg, style = history_open_feedback(
            tpl_loaded, tpl_name, missing_attachments
        )
        self._status(msg, style)

    def _open_history_file(self) -> None:
        self._explorer(self._history_path())

    def _clear_history(self) -> None:
        reply = QMessageBox.question(
            self,
            "Rensa historik",
            "Vill du rensa historiken över skickade mail?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._save_history([])
        self._refresh_history()
        self._status("🧹 Historik rensad", "success")

    # ────────────────────────────────────────────────────────────────
    # Loggar-flik
    # ────────────────────────────────────────────────────────────────

    def _build_log_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        view_row = QHBoxLayout()
        view_row.setSpacing(10)
        self._log_mode_today_btn = QPushButton("📅 Dagens logg (endast idag)")
        self._log_mode_today_btn.setCheckable(True)
        self._log_mode_today_btn.setChecked(True)
        self._log_mode_today_btn.setObjectName("logModeTodayButton")
        self._log_mode_today_btn.clicked.connect(
            lambda: self._set_log_view_mode("today")
        )
        view_row.addWidget(self._log_mode_today_btn)

        self._log_mode_errors_btn = QPushButton(
            "🛠 Samlad felsökningslogg – ej fixade fel"
        )
        self._log_mode_errors_btn.setCheckable(True)
        self._log_mode_errors_btn.setObjectName("logModeErrorsButton")
        self._log_mode_errors_btn.clicked.connect(
            lambda: self._set_log_view_mode("errors")
        )
        view_row.addWidget(self._log_mode_errors_btn)

        self._log_archive_info = QLabel(
            "📦 Max 3 aktiva loggfiler per dag (app.log · startup.log · errors.log) · "
            "äldre dagar arkiveras i logs/archive/ och rensas efter 7 dagar · "
            "åtgärdade fel rensas automatiskt ur errors.log"
        )
        self._log_archive_info.setStyleSheet(
            f"color: {self._c().get('text_secondary', '')}; font-size: 9pt;"
        )
        view_row.addStretch()
        view_row.addWidget(self._log_archive_info)
        layout.addLayout(view_row)

        self._log_edit = QPlainTextEdit()
        self._log_edit.setReadOnly(True)
        log_font = QFont("Consolas" if os.name == "nt" else "Monospace", 10)
        log_font.setStyleHint(QFont.StyleHint.Monospace)
        log_font.setStyleStrategy(
            QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.PreferQuality
        )
        self._log_edit.setFont(log_font)
        layout.addWidget(self._log_edit, stretch=1)

        from ui.responsive import WrapLayout
        buttons = WrapLayout()
        btn_refresh = QPushButton("🔄 Uppdatera")
        btn_refresh.setProperty("cssClass", "accent")
        btn_refresh.clicked.connect(self._refresh_log)
        buttons.addWidget(btn_refresh)

        # (#F61) Ett klick ska räcka för att få hela loggtexten i urklipp –
        # tre filer, tydliga rubriker och context, redo att klistras in i ett
        # mejl eller ärende. Den maskerade varianten finns för situationer där
        # texten ska delas utanför verkstaden.
        self._btn_copy_all_logs = QPushButton("📋 Kopiera dagens loggar")
        self._btn_copy_all_logs.setObjectName("copyAllLogsButton")
        self._btn_copy_all_logs.setProperty("cssClass", "accent")
        self._btn_copy_all_logs.setToolTip(
            "Kopierar dagens loggrader (app.log, startup.log och rader som roterats "
            "idag) PLUS alla kvarvarande, ej åtgärdade fel – även sådana som först "
            "sågs en tidigare dag. Åtgärdade fel följer inte med: de rensas "
            "automatiskt. Rubriker, filstorlek och versionsinfo ingår. "
            "Genväg: Ctrl+Shift+C."
        )
        self._btn_copy_all_logs.setAccessibleName("Kopiera dagens loggar och alla öppna fel")
        self._btn_copy_all_logs.setAccessibleDescription(
            "Lägger dagens loggrader och alla ej åtgärdade fel i urklipp, redo att klistras in i ett mejl eller ärende."
        )
        self._btn_copy_all_logs.clicked.connect(self.copy_all_logs)
        buttons.addWidget(self._btn_copy_all_logs)

        self._btn_copy_all_logs_redacted = QPushButton("🔒 Dagens utan adresser")
        self._btn_copy_all_logs_redacted.setObjectName("copyAllLogsRedactedButton")
        self._btn_copy_all_logs_redacted.setToolTip(
            "Samma text – dagens loggar plus alla öppna fel – men e-postadresser "
            "maskeras (***@domän). Namn, telefonnummer och kundtext maskeras inte "
            "– granska före delning."
        )
        self._btn_copy_all_logs_redacted.setAccessibleName(
            "Kopiera dagens loggar och öppna fel utan e-postadresser"
        )
        self._btn_copy_all_logs_redacted.setAccessibleDescription(
            "Lägger dagens loggrader och alla ej åtgärdade fel i urklipp med e-postadresser maskerade."
        )
        self._btn_copy_all_logs_redacted.clicked.connect(
            lambda: self.copy_all_logs(redact=True)
        )
        buttons.addWidget(self._btn_copy_all_logs_redacted)

        btn_open = QPushButton("📂 Öppna dagens logg")
        btn_open.clicked.connect(self._open_log)
        buttons.addWidget(btn_open)
        btn_errors = QPushButton("🛠 Öppna samlad fellogg")
        btn_errors.clicked.connect(self._open_combined_errors)
        buttons.addWidget(btn_errors)
        btn_open_errors = QPushButton("⚠ Öppna fel / markera åtgärdade")
        btn_open_errors.clicked.connect(self._manage_open_errors)
        buttons.addWidget(btn_open_errors)
        self._btn_clear_resolved_errors = QPushButton("✅ Rensa åtgärdade fel")
        self._btn_clear_resolved_errors.setToolTip(
            "Arkivera och ta bort åtgärdade fel från den aktiva felloggen (errors.log)"
        )
        self._btn_clear_resolved_errors.clicked.connect(self._resolve_all_open_errors)
        buttons.addWidget(self._btn_clear_resolved_errors)
        export_report = QPushButton("Exportera senaste felsökningsrapport…")
        export_report.clicked.connect(self._export_support_report)
        buttons.addWidget(export_report)
        archive_button = QPushButton("📦 Öppna loggarkiv")
        archive_button.clicked.connect(self._open_log_archive)
        buttons.addWidget(archive_button)

        btn_clear = QPushButton("🧹 Rensa")
        btn_clear.setProperty("cssClass", "danger")
        btn_clear.clicked.connect(self._log_edit.clear)
        buttons.addWidget(btn_clear)

        buttons.addStretch()
        layout.addLayout(buttons)

        # Genvägen gäller bara på Loggar-fliken, så att Ctrl+Shift+C inte
        # krockar med kopiering i formulärets textfält.
        self._log_copy_shortcut = QShortcut(QKeySequence("Ctrl+Shift+C"), widget)
        self._log_copy_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._log_copy_shortcut.activated.connect(self.copy_all_logs)
        self._log_copy_shortcut.setEnabled(True)
        return widget

    def _set_log_view_mode(self, mode: str) -> None:
        self._log_view_mode = "errors" if mode == "errors" else "today"
        if hasattr(self, "_log_mode_today_btn"):
            self._log_mode_today_btn.setChecked(self._log_view_mode == "today")
        if hasattr(self, "_log_mode_errors_btn"):
            self._log_mode_errors_btn.setChecked(self._log_view_mode == "errors")
        self._refresh_log()

    def _ensure_logs_archived_and_cleaned(self) -> Path:
        """Uppdatera den samlade felloggen – men krascha aldrig på det.

        Bakgrundsinsamlaren kan hålla felloggens lås i samma sekund som
        användaren klickar. Förr gav det ett undantag som slutade i
        "Kunde inte öppna felloggen". Nu returneras alltid en sökväg;
        uppdateringen är en bekvämlighet, inte ett krav.
        """
        from core.diagnostics import collect_errors

        try:
            return collect_errors(self._base_dir())
        except Exception:
            log.debug("Kunde inte uppdatera samlad fellogg", exc_info=True)
            return self._base_dir() / "logs" / "errors.log"

    def _export_support_report(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Exportera senaste felsökningsrapport',
                                            'E-postofferten-felsokning.txt', 'Text (*.txt)')
        if not path:
            return
        try:
            from core.logger import flush_logging
            from core.support_report import build_support_report
            flush_logging()
            Path(path).write_text(build_support_report(self._base_dir()), encoding='utf-8')
            QMessageBox.information(self, 'Felsökningsrapport',
                'Rapport sparad. Adresser, sökvägar och mejltext är utelämnade. Granska före delning.')
        except Exception:
            log.exception('Kunde inte exportera felsökningsrapport')
            QMessageBox.warning(self, 'Felsökningsrapport', 'Kunde inte spara rapporten.')

    def copy_all_logs(self, *, redact: bool = False) -> None:
        """Kopiera dagens loggtext till urklipp (#F61, #F66).

        Ett klick ska ge det som behövs för felsökning:

        * **alla dagens loggrader** – ``app.log``, ``startup.log`` samt rader
          som redan roterats till ``logs/archive/<dagens datum>/``, filtrerade
          på dagens datum, och
        * **alla kvarvarande, ej åtgärdade fel** ur ``errors.log`` – oavsett
          vilken dag de först sågs. Åtgärdade fel finns inte kvar där
          (``core.open_errors.auto_cleanup_fixed_issues`` tar bort dem), så
          urvalet blir automatiskt "det som fortfarande är trasigt".

        Därför spolas loggen först – annars saknas de sista raderna i
        urklippet – och sedan läses filerna av ``core.log_copy.build_dump``.

        Knappen får aldrig lämna användaren utan besked: misslyckas
        kopieringen sägs det rakt ut, och den visade texten går alltid att
        markera manuellt i rutan ovanför.
        """
        from core.log_copy import build_dump

        try:
            from core.logger import flush_logging

            flush_logging()
        except Exception:
            log.debug("Kunde inte spola loggen före kopiering", exc_info=True)

        try:
            dump = build_dump(self._base_dir(), redacted=redact)
        except Exception:
            log.exception("Kunde inte bygga loggtext för kopiering")
            self._status("Kunde inte läsa loggtexten – se felloggen.", "error")
            return

        clipboard = QApplication.clipboard()
        if clipboard is None:  # pragma: no cover - Qt ger alltid ett objekt
            self._status(
                "Kunde inte komma åt urklipp – markera texten i rutan och kopiera manuellt.",
                "warning",
            )
            return
        try:
            clipboard.setText(dump.text, QClipboard.Mode.Clipboard)
        except Exception:
            log.exception("Kunde inte kopiera loggtexten till urklipp")
            self._status(
                "Kunde inte kopiera till urklipp – markera texten i rutan och kopiera manuellt.",
                "warning",
            )
            return

        log.info(
            "Loggtext kopierad till urklipp: %d tecken, %d filer, maskerad=%s",
            dump.chars,
            len(dump.files),
            redact,
        )
        self._status(dump.status_line(), "success")

    def _refresh_log(self) -> None:
        from datetime import date as _date
        from core.log_archive import filter_today_log_text
        from core.open_errors import open_issues

        errors_path = self._ensure_logs_archived_and_cleaned()
        logs_dir = errors_path.parent
        today = _date.today()

        try:
            open_count = len(open_issues(logs_dir))
        except Exception:
            open_count = 0
        if hasattr(self, "_log_mode_errors_btn"):
            self._log_mode_errors_btn.setText(
                f"🛠 Samlad felsökningslogg – ej fixade fel ({open_count})"
            )

        hint = ""
        if getattr(self, "_log_view_mode", "today") == "errors":
            # Läsfel (låst fil, skrivskyddad mapp) får aldrig ge tom ruta
            # eller "kunde inte öppna" – visa det vi kan och säg varför.
            try:
                content = (
                    errors_path.read_text(encoding="utf-8", errors="replace").strip()
                    if errors_path.exists()
                    else ""
                )
            except OSError as exc:
                hint = (
                    f"Felloggen kunde inte läsas just nu ({type(exc).__name__}). "
                    "Stäng andra program som kan hålla filen och försök igen."
                )
                content = f"⚠️ {hint}\n\nFil: {errors_path}"
            self._log_edit.setPlainText(
                content
                if content
                else "✅ Inga ofixade fel i den samlade felsökningsloggen (fixade fel rensas och arkiveras automatiskt)."
            )
            cursor = self._log_edit.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self._log_edit.setTextCursor(cursor)
            if hint:
                self._status(hint, "warning")
            return

        log_path = self._log_path()
        if not log_path or not log_path.exists():
            self._log_edit.setPlainText(
                f"Ingen loggfil finns ännu ({today.isoformat()}).\n\n"
                "Den skapas när appen skriver sin första loggpost."
            )
            self._status("⚠️ Loggfil saknas", "warning")
            return
        try:
            raw_text = log_path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            self._log_edit.setPlainText(
                f"⚠️ Loggfilen kunde inte läsas just nu ({type(exc).__name__}).\n\n"
                f"Fil: {log_path}"
            )
            self._status(
                "Loggfilen kunde inte läsas – stäng andra program som kan hålla den.",
                "warning",
            )
            return
        today_only = filter_today_log_text(raw_text, today=today, default_date=today)
        self._log_edit.setPlainText(
            today_only
            if today_only.strip()
            else f"Inga loggposter för idag ({today.isoformat()}). Äldre dagar är arkiverade i logs/archive/."
        )
        cursor = self._log_edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self._log_edit.setTextCursor(cursor)

    def _open_log_archive(self):
        try:
            from core.log_archive import prune_archived_logs

            self._ensure_logs_archived_and_cleaned()
            logs_dir = self._base_dir() / "logs"
            prune_archived_logs(logs_dir)
            path = logs_dir / "archive"
            path.mkdir(parents=True, exist_ok=True)
            self._explorer(path)
        except Exception:
            log.exception("Kunde inte öppna loggarkivet")
            self._status("Kunde inte öppna loggarkivet.", "error")

    def _manage_open_errors(self):
        from core.open_errors import open_issues, resolve_issues
        self._ensure_logs_archived_and_cleaned()
        dialog = QDialog(self)
        dialog.setWindowTitle("Öppna fel (ej fixade)")
        layout = QVBoxLayout(dialog)
        info = QLabel("Här visas alla aktiva ej fixade fel i den samlade felsökningsloggen (errors.log). "
                      "Fixade fel arkiveras och rensas automatiskt efter åtgärd/uppdatering, men du kan även markera valda fel som åtgärdade manuellt nedan. Återkommer ett fel öppnas det igen.")
        info.setWordWrap(True)
        layout.addWidget(info)
        choices = QListWidget()
        layout.addWidget(choices)
        directory = self._base_dir() / "logs"
        def refresh():
            choices.clear()
            for key, source, message, first, last, count in open_issues(directory):
                item = QListWidgetItem(f"{key} · {source} · {count} gånger · senast {last}\n{message[:700]}")
                item.setData(Qt.ItemDataRole.UserRole, key)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                choices.addItem(item)
        def resolve():
            selected = [choices.item(i).data(Qt.ItemDataRole.UserRole) for i in range(choices.count())
                        if choices.item(i).checkState() == Qt.CheckState.Checked]
            if not selected:
                return
            if QMessageBox.question(dialog, "Markera åtgärdade", f"Arkivera och ta bort {len(selected)} bekräftat lösta fel från den aktiva felloggen?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            try:
                resolve_issues(directory, selected)
                refresh()
                self._refresh_log()
            except Exception:
                log.exception("Kunde inte markera fel som åtgärdade")
                QMessageBox.warning(dialog, "Öppna fel", "Kunde inte spara ändringen. Se loggen.")
        open_file = QPushButton("Öppna hela felloggen")
        open_file.clicked.connect(lambda: self._explorer(directory / "errors.log"))
        layout.addWidget(open_file)
        select_all_btn = QPushButton("Markera alla fel i listan")
        select_all_btn.clicked.connect(
            lambda: [
                choices.item(i).setCheckState(Qt.CheckState.Checked)
                for i in range(choices.count())
            ]
        )
        layout.addWidget(select_all_btn)
        button = QPushButton("Arkivera valda som lösta")
        button.clicked.connect(resolve)
        layout.addWidget(button)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(dialog.reject)
        layout.addWidget(close)
        try:
            refresh()
            dialog.exec()
        except Exception:
            log.exception("Kunde inte läsa öppna fel")
            self._status("Kunde inte läsa öppna fel – se loggen.", "error")

    def _resolve_all_open_errors(self, *, confirm: bool = True) -> int:
        """Arkivera och ta bort åtgärdade fel från den aktiva felloggen (errors.log)."""
        from core.open_errors import open_issues, resolve_issues

        self._ensure_logs_archived_and_cleaned()
        directory = self._base_dir() / "logs"
        issues = open_issues(directory)
        if not issues:
            self._set_log_view_mode("errors")
            self._status("✅ Inga aktiva fel att rensa – felloggen är redan tom.", "info")
            return 0
        keys = [row[0] for row in issues]
        if confirm:
            ans = QMessageBox.question(
                self,
                "Rensa åtgärdade fel",
                f"Markera alla {len(keys)} aktiva fel som åtgärdade och ta bort dem från felloggen (errors.log)?\n\n"
                "Om ett fel inträffar på nytt öppnas det automatiskt i felloggen igen.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return 0
        resolve_issues(directory, keys)
        self._set_log_view_mode("errors")
        self._status(f"✅ {len(keys)} åtgärdade fel borttagna från felloggen.", "success")
        return len(keys)

    def _open_combined_errors(self) -> None:
        """Öppna den samlade felloggen – alltid, även om filen inte kan öppnas externt.

        Ordningen är medveten: felloggen visas först **i appen** (det är
        det användaren bad om), och därefter försöker vi öppna filen i
        systemets textredigerare. Misslyckas det senare är det ingen
        förlust – innehållet står redan i fönstret.
        """
        path = self._ensure_logs_archived_and_cleaned()
        self._set_log_view_mode("errors")
        try:
            self._explorer(path)
        except Exception:
            log.debug("Kunde inte öppna felloggen externt", exc_info=True)

    def _open_log(self) -> None:
        try:
            self._ensure_logs_archived_and_cleaned()
        except Exception:
            log.debug("Arkivering före öppna logg misslyckades", exc_info=True)
        path = self._log_path()
        if path:
            self._explorer(path)

    def _log_path(self) -> Optional[Path]:
        log_dir = self._base_dir() / "logs"
        try:
            return get_log_file_path(log_dir)
        except Exception:
            path = log_dir / "app.log"
            return path if path.exists() else None

    # ────────────────────────────────────────────────────────────────
    # Inställningar-flik (sammanställning + redigerbar)
    # ────────────────────────────────────────────────────────────────

    def _build_settings_tab(self) -> QWidget:
        from PyQt6.QtCore import QSize
        from ui.vector_icons import action_icon, tab_icon

        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(14, 12, 14, 12)
        outer_layout.setSpacing(12)

        # (#F52) Sökfält överst – filtrerar fram rätt underflik och kort
        # i stället för att leta bland fyra underflikar med dussintals fält.
        search_row = QWidget()
        search_layout = QHBoxLayout(search_row)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(8)
        self._settings_search = QLineEdit()
        self._settings_search.setPlaceholderText(
            "🔎 Sök inställning – t.ex. smtp, signatur, textskala, backup"
        )
        self._settings_search.setClearButtonEnabled(True)
        self._settings_search.setMinimumHeight(32)
        self._settings_search.setMinimumWidth(260)
        self._settings_search.textChanged.connect(self._filter_settings)
        search_layout.addWidget(self._settings_search, stretch=1)
        btn_clear_search = QPushButton("Visa alla")
        btn_clear_search.setMinimumHeight(32)
        btn_clear_search.setToolTip("Rensa sökningen och visa alla inställningar")
        btn_clear_search.clicked.connect(self._clear_settings_search)
        search_layout.addWidget(btn_clear_search)
        outer_layout.addWidget(search_row)

        self._settings_search_hint = QLabel("")
        self._settings_search_hint.setProperty("cssClass", "subtext")
        self._settings_search_hint.setWordWrap(True)
        self._settings_search_hint.setVisible(False)
        outer_layout.addWidget(self._settings_search_hint)

        self._settings_widgets = {}
        self._settings_subtabs = QTabWidget()
        self._settings_subtabs.setDocumentMode(True)
        self._settings_subtabs.setIconSize(QSize(18, 18))
        self._settings_subtab_icon_specs: List[Tuple[int, str]] = []

        def _wrap_scroll(widgets_list: Sequence[QWidget], two_col: bool = False) -> QScrollArea:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            page = QWidget()
            if two_col and len(widgets_list) == 2:
                page_layout = QHBoxLayout(page)
                page_layout.setContentsMargins(16, 14, 16, 14)
                page_layout.setSpacing(14)
                for w in widgets_list:
                    col = QVBoxLayout()
                    col.setContentsMargins(0, 0, 0, 0)
                    col.addWidget(w)
                    col.addStretch(1)
                    page_layout.addLayout(col, stretch=1)
            else:
                page_layout = QVBoxLayout(page)
                page_layout.setContentsMargins(16, 14, 16, 14)
                page_layout.setSpacing(14)
                for w in widgets_list:
                    page_layout.addWidget(w)
                page_layout.addStretch(1)
            sc.setWidget(page)
            return sc

        # Korten byggs först och registreras för sökfiltret (#F52), sedan
        # läggs de i sina underflikar. Ordningen styr både visning och sökning.
        profiles_card, smtp_card = self._build_settings_profiles_and_smtp_cards()
        card_sending = self._build_settings_group_sending()
        card_deliv = self._build_settings_group_deliverability()
        card_tb = self._build_thunderbird_group()
        card_tpl = self._build_settings_group_templates()
        card_paths = self._build_settings_group_paths()
        card_img = self._build_settings_group_images()
        card_ui = self._build_settings_group_ui()
        card_log = self._build_settings_group_logging()
        card_upd = self._build_settings_group_updates()
        card_backup = self._build_settings_group_backup()
        card_transfer = self._build_settings_group_settings_transfer()
        card_support = self._build_settings_group_support()

        self._settings_search_groups: List[Tuple[str, QWidget]] = [
            ("Avsändarprofiler", profiles_card),
            ("SMTP", smtp_card),
            ("Sändning", card_sending),
            ("Leveransbarhet DNS/SPF/DKIM/DMARC", card_deliv),
            ("Thunderbird", card_tb),
            ("Mallar", card_tpl),
            ("Sökvägar", card_paths),
            ("Bilder och bilagor", card_img),
            ("Utseende tema textskala språk", card_ui),
            ("Loggar", card_log),
            ("Uppdateringar", card_upd),
            ("Säkerhetskopiering och backup", card_backup),
            ("Flytta inställningar export import", card_transfer),
            ("Stöd och donation", card_support),
        ]

        # 1. Egen underflik för att skapa & hantera avsändarprofiler (+ profilens SMTP)
        idx_prof = self._settings_subtabs.addTab(
            _wrap_scroll([profiles_card, smtp_card], two_col=True),
            "Avsändarprofiler",
        )
        self._settings_subtab_icon_specs.append((idx_prof, "contacts"))

        # 2. Sändning, leveransbarhet (SPF/DKIM/DMARC) & Thunderbird
        idx_send = self._settings_subtabs.addTab(
            _wrap_scroll([card_sending, card_deliv, card_tb]),
            "Sändning, DNS & Thunderbird",
        )
        self._settings_subtab_icon_specs.append((idx_send, "shield"))

        # 3. Mallar, sökvägar & bildoptimering
        idx_tpl = self._settings_subtabs.addTab(
            _wrap_scroll([card_tpl, card_paths, card_img]),
            "Mallar, Sökvägar & Bilder",
        )
        self._settings_subtab_icon_specs.append((idx_tpl, "templates"))

        # 4. Utseende, loggar, uppdateringar, säkerhetskopiering & stöd
        idx_sys = self._settings_subtabs.addTab(
            _wrap_scroll([card_ui, card_log, card_upd, card_backup, card_transfer, card_support]),
            "Utseende, Drift & Backup",
        )
        self._settings_subtab_icon_specs.append((idx_sys, "settings"))

        color = self._c().get("text", "#334155")
        for sub_idx, icon_kind in self._settings_subtab_icon_specs:
            self._settings_subtabs.setTabIcon(
                sub_idx, tab_icon(icon_kind, color_hex=color, size=18)
            )

        outer_layout.addWidget(self._settings_subtabs, stretch=1)

        # Alltid synlig knapprad längst ned (inget skrollande krävs för att spara/skapa profil)
        buttons = QHBoxLayout()
        buttons.setContentsMargins(4, 2, 4, 2)
        btn_reload = QPushButton("Läs om")
        btn_reload.setIcon(action_icon("refresh", color, 16))
        btn_reload.clicked.connect(self._reload_settings_form)
        buttons.addWidget(btn_reload)

        btn_new_prof = QPushButton(tr("profile.new_btn"))
        btn_new_prof.setIcon(action_icon("plus", color, 16))
        btn_new_prof.clicked.connect(self._new_sender_profile_and_focus_tab)
        buttons.addWidget(btn_new_prof)

        btn_test = QPushButton("Testa SMTP")
        btn_test.setIcon(action_icon("shield", "#FFFFFF", 16))
        btn_test.setProperty("cssClass", "purple")
        btn_test.clicked.connect(self._test_smtp_from_settings)
        buttons.addWidget(btn_test)

        buttons.addStretch()

        btn_save = QPushButton("Spara inställningar")
        btn_save.setIcon(action_icon("backup", "#FFFFFF", 16))
        btn_save.setProperty("cssClass", "success")
        btn_save.clicked.connect(self._save_settings_form)
        buttons.addWidget(btn_save)
        outer_layout.addLayout(buttons)

        self._reload_settings_form()
        return outer

    def _new_sender_profile_and_focus_tab(self) -> None:
        subtabs = getattr(self, "_settings_subtabs", None)
        if isinstance(subtabs, QTabWidget):
            subtabs.setCurrentIndex(0)
        self._new_sender_profile()

    def _make_settings_line(
        self, key: str, label_text: str, password: bool = False
    ) -> QLineEdit:
        del label_text
        line = QLineEdit()
        if password:
            line.setEchoMode(QLineEdit.EchoMode.Password)
        self._settings_widgets[key] = line
        return line

    def _make_settings_checkbox(self, key: str, label_text: str) -> QCheckBox:
        checkbox = QCheckBox(label_text)
        self._settings_widgets[key] = checkbox
        return checkbox

    def _make_settings_combo(self, key: str, items: Sequence[str]) -> QComboBox:
        combo = QComboBox()
        combo.addItems(list(items))
        self._settings_widgets[key] = combo
        return combo

    def _build_settings_profiles_and_smtp_cards(self) -> Tuple[QGroupBox, QGroupBox]:
        prof_group = QGroupBox("👤 Skapa & hantera avsändarprofiler")
        prof_form = QFormLayout(prof_group)

        self._settings_profile_combo = QComboBox()
        self._settings_profile_combo.currentIndexChanged.connect(
            self._on_settings_profile_changed
        )
        prof_form.addRow(tr("profile.label"), self._settings_profile_combo)

        profile_buttons_widget = QWidget()
        from ui.responsive import WrapLayout
        profile_buttons = WrapLayout(profile_buttons_widget)
        profile_buttons.setContentsMargins(0, 0, 0, 0)
        btn_profile_new = QPushButton(tr("profile.new_btn"))
        btn_profile_new.clicked.connect(self._new_sender_profile)
        profile_buttons.addWidget(btn_profile_new)
        btn_profile_save = QPushButton(tr("profile.save_btn"))
        btn_profile_save.setProperty("cssClass", "success")
        btn_profile_save.clicked.connect(self._save_sender_profile_from_form)
        profile_buttons.addWidget(btn_profile_save)
        btn_profile_delete = QPushButton(tr("profile.delete_btn"))
        btn_profile_delete.setProperty("cssClass", "danger")
        btn_profile_delete.clicked.connect(self._delete_sender_profile)
        profile_buttons.addWidget(btn_profile_delete)
        prof_form.addRow("", profile_buttons_widget)

        prof_form.addRow("Avsändarnamn", self._make_settings_line("sender_name", "Avsändarnamn"))
        prof_form.addRow("Avsändaradress", self._make_settings_line("sender_email", "Avsändaradress"))

        color_row = QHBoxLayout()
        color_line = self._make_settings_line("profile_color", "#4f78b8")
        color_line.setAccessibleName(tr("profile.color"))
        color_row.addWidget(color_line)
        color_button = QPushButton(tr("profile.choose_color"))
        color_button.clicked.connect(self._choose_profile_color)
        color_row.addWidget(color_button)
        prof_form.addRow(tr("profile.color"), color_row)

        prof_form.addRow("Reply-To", self._make_settings_line("reply_to", "Reply-To"))
        prof_form.addRow("Own email (To)", self._make_settings_line("own_email", "Own email"))
        prof_form.addRow(
            "Arkivkopia (alltid kopia)",
            self._make_settings_line("archive_copy_email", "Arkivkopia"),
        )

        # (#F64) Webhotellets gräns hör till kontot – alltså till profilen.
        prof_form.addRow(
            "Gräns per timme (0 = ingen)",
            self._make_settings_line("hourly_limit", "300"),
        )
        prof_form.addRow(
            "Gräns per dygn (0 = ingen)",
            self._make_settings_line("daily_limit", "2000"),
        )
        prof_form.addRow(
            "Väntetid mellan etapper (minuter)",
            self._make_settings_line("batch_delay_minutes", "60"),
        )
        limit_hint = QLabel(
            "Fyll i vad webhotellet tillåter, t.ex. 300 mejl per timme hos "
            "Websupport. Ett större utskick delas då upp automatiskt: resten "
            "skickas när kvoten fyllts på igen. 0 = ingen gräns."
        )
        limit_hint.setProperty("cssClass", "muted")
        limit_hint.setWordWrap(True)
        prof_form.addRow("", limit_hint)

        # (#F65) Bind profilen till sina mallar – då kan fel mall inte väljas.
        bind_row = QHBoxLayout()
        bind_row.setSpacing(10)
        self._profile_templates_label = QLabel("")
        self._profile_templates_label.setWordWrap(True)
        bind_row.addWidget(self._profile_templates_label, stretch=1)
        self._btn_profile_templates = QPushButton("🔗 Välj mallar …")
        self._btn_profile_templates.setToolTip(
            "Välj vilka mallar den här avsändarprofilen får skicka. "
            "Övriga mallar försvinner ur mallistan när profilen är vald, "
            "så att fel brev inte kan gå ut av misstag."
        )
        self._btn_profile_templates.clicked.connect(self._edit_profile_templates)
        bind_row.addWidget(self._btn_profile_templates)
        prof_form.addRow("Mallar för profilen", bind_row)

        signature = QTextEdit()
        signature.setPlainText(str(self.settings.get("signature_text", "") or ""))
        signature.setMaximumHeight(96)
        self._settings_widgets["signature_text"] = signature
        prof_form.addRow("Signatur (text)", signature)
        prof_form.addRow(
            "Kontaktinformation",
            self._make_settings_line("signature_contact", "Telefon, webbplats …"),
        )
        logo_row = QHBoxLayout()
        logo_row.addWidget(self._make_settings_line("signature_logo", "PNG/JPG/GIF, max 2 MB"))
        logo_button = QPushButton("Välj logotyp …")
        logo_button.clicked.connect(self._choose_signature_logo)
        logo_row.addWidget(logo_button)
        prof_form.addRow("Logotyp", logo_row)

        self._signature_preview = QTextBrowser()
        self._signature_preview.setOpenExternalLinks(False)
        self._signature_preview.setMaximumHeight(140)
        prof_form.addRow(tr("signature.preview"), self._signature_preview)
        signature.textChanged.connect(self._refresh_signature_preview)
        for key in ("signature_contact", "signature_logo"):
            self._settings_widgets[key].textChanged.connect(self._refresh_signature_preview)
        self._refresh_signature_preview()

        smtp_group = QGroupBox("📡 SMTP-konto för vald profil")
        smtp_form = QFormLayout(smtp_group)

        self._smtp_provider_combo = QComboBox()
        self._smtp_provider_combo.addItem(tr("smtp.provider_manual"), "")
        for preset in all_presets():
            self._smtp_provider_combo.addItem(preset.name, preset.preset_id)
        self._smtp_provider_combo.currentIndexChanged.connect(
            self._on_smtp_provider_changed
        )
        smtp_form.addRow(tr("smtp.provider_label"), self._smtp_provider_combo)

        self._smtp_provider_help = QLabel("")
        self._smtp_provider_help.setProperty("cssClass", "muted")
        self._smtp_provider_help.setWordWrap(True)
        smtp_form.addRow("", self._smtp_provider_help)

        self._btn_app_password = QPushButton(tr("smtp.app_password_btn"))
        self._btn_app_password.clicked.connect(self._open_app_password_page)
        self._btn_app_password.setVisible(False)
        smtp_form.addRow("", self._btn_app_password)

        smtp_form.addRow("SMTP-server", self._make_settings_line("smtp_server", "SMTP-server"))
        smtp_form.addRow("SMTP-port", self._make_settings_line("smtp_port", "SMTP-port"))
        smtp_form.addRow("Användarnamn", self._make_settings_line("username", "Användarnamn"))
        smtp_form.addRow("Lösenord", self._make_settings_line("password", "Lösenord", password=True))
        smtp_form.addRow("SSL", self._make_settings_checkbox("use_ssl", "Använd SSL"))

        sender_widget = self._settings_widgets.get("sender_email")
        if isinstance(sender_widget, QLineEdit):
            sender_widget.editingFinished.connect(
                self._autodetect_smtp_provider
            )
        return prof_group, smtp_group

    def _build_settings_group_smtp(self) -> QGroupBox:
        """Bakåtkompatibel wrapper om anropad separat i test."""
        prof_group, smtp_group = self._build_settings_profiles_and_smtp_cards()
        wrapper = QGroupBox("📡 SMTP & Avsändare")
        lay = QVBoxLayout(wrapper)
        lay.addWidget(prof_group)
        lay.addWidget(smtp_group)
        return wrapper

    def _contact_file_stamp(self):
        try:
            stat = self._contacts_path().stat()
            return (stat.st_mtime_ns, stat.st_size)
        except OSError:
            return None

    def _poll_external_contacts(self):
        stamp = self._contact_file_stamp()
        if stamp == self._contacts_stamp:
            return
        # Do not reload a partially written or invalid external file.
        try:
            import json
            json.loads(self._contacts_path().read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return
        self._contacts_stamp = stamp
        self._reload_contacts_tab()
        self._tb_status.setText(tr("tb.received"))

    def _build_thunderbird_group(self):
        group = QGroupBox(tr("tb.title"))
        layout = QVBoxLayout(group)
        self._tb_status = QLabel(tr("tb.unknown"))
        self._tb_status.setWordWrap(True)
        layout.addWidget(self._tb_status)
        for key, callback in (("tb.register", self._register_thunderbird_ui),
                              ("tb.xpi", self._open_thunderbird_xpi),
                              ("tb.test", self._test_thunderbird_ui)):
            button = QPushButton(tr(key))
            button.clicked.connect(callback)
            layout.addWidget(button)
        info = QLabel(tr("tb.help"))
        info.setWordWrap(True)
        layout.addWidget(info)
        return group

    def _register_thunderbird_ui(self):
        from core.tb_bridge import register_thunderbird_host
        path = register_thunderbird_host(self._base_dir())
        self._tb_status.setText(tr("tb.registered", path=str(path)) if path else tr("tb.failed"))

    def _open_thunderbird_xpi(self):
        path = self._base_dir() / "thunderbird" / "MailOffer.xpi"
        if path.is_file():
            self._explorer(path.parent)
            QMessageBox.information(self, tr("tb.title"), tr("tb.install", path=str(path)))
        else:
            self._tb_status.setText(tr("tb.failed"))

    def _test_thunderbird_ui(self):
        from core.tb_bridge import test_native_host
        try:
            result = test_native_host(self._base_dir())
            if Path(result["contacts_path"]).resolve() != self._contacts_path().resolve():
                self._tb_status.setText(tr("tb.path_mismatch"))
            else:
                self._tb_status.setText(tr("tb.test_ok"))
        except Exception as exc:
            self._tb_status.setText(tr("tb.test_error", error=str(exc)))

    def _build_settings_group_paths(self) -> QGroupBox:
        group = QGroupBox("📂 Sökvägar")
        form = QFormLayout(group)
        form.addRow("Mallmapp", self._make_settings_line("template_dir", "Mallmapp"))
        form.addRow("Adressmapp", self._make_settings_line("address_dir", "Adressmapp"))
        form.addRow("Word-filväg", self._make_settings_line("word_file_path", "Word-filväg"))
        form.addRow(
            "Standard-To (kommaseparerat)",
            self._make_settings_line("default_to", "default_to"),
        )
        form.addRow(
            "Ytterligare standardmottagare (kommaseparerat)",
            self._make_settings_line("default_bcc", "Standardmottagare för individuella mejl"),
        )
        btn_backup = QPushButton("📦 Säkerhetskopiera adresslistor…")
        btn_backup.setProperty("cssClass", "accent")
        btn_backup.clicked.connect(self._backup_lists_dialog)
        form.addRow("", btn_backup)
        return group

    def _build_settings_group_templates(self) -> QGroupBox:
        """(v5.1) Standardmall – väljs automatiskt vid start."""
        group = QGroupBox("📝 Standardmall")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        row = QHBoxLayout()
        row.addWidget(QLabel("<b>Mall vid start:</b>"))

        self._default_tpl_combo = self._make_settings_combo(
            "default_template", []
        )
        self._default_tpl_combo.setMinimumWidth(320)
        self._refresh_default_template_combo()
        row.addWidget(self._default_tpl_combo, stretch=1)

        btn_refresh = QPushButton("🔄 Uppdatera mallista")
        btn_refresh.clicked.connect(self._refresh_default_template_combo)
        row.addWidget(btn_refresh)
        layout.addLayout(row)

        info = QLabel(
            "Standardmallen väljs automatiskt när appen startar. "
            "Du kan alltid byta i dropdown-menyn på fliken Skicka – "
            "ditt manuella val gäller tills appen startas om."
        )
        info.setProperty("cssClass", "muted")
        info.setWordWrap(True)
        layout.addWidget(info)
        return group

    def _refresh_default_template_combo(self) -> None:
        """(v5.1) Fyll dropdownen med mallarna + sätt aktuellt värde."""
        if not hasattr(self, "_default_tpl_combo"):
            return
        combo = self._default_tpl_combo
        value = (
            self.settings.get_default_template()
            if hasattr(self.settings, "get_default_template")
            else str(self.settings.get("default_template", "") or "").strip()
        )
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("(ingen – senast valda)")
        combo.addItems(self._template_names())
        if value:
            idx = combo.findText(value)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
        else:
            combo.setCurrentIndex(0)
        combo.blockSignals(False)

    def _build_settings_group_ui(self) -> QGroupBox:
        group = QGroupBox(tr("settings.ui_group"))
        form = QFormLayout(group)
        form.addRow("Tema", self._make_settings_combo("theme", ["system", "dark", "light"]))
        form.addRow(tr("settings.language_row"), self._make_settings_combo("language", ["sv", "en"]))
        # (#F51) Textskala 85–150 % – gäller hela appen, sparas per dator.
        self._text_scale_slider = QSlider(Qt.Orientation.Horizontal)
        self._text_scale_slider.setRange(TEXT_SCALE_MIN, TEXT_SCALE_MAX)
        self._text_scale_slider.setSingleStep(5)
        self._text_scale_slider.setPageStep(10)
        self._text_scale_slider.setTickInterval(5)
        self._text_scale_slider.setMinimumWidth(220)
        self._text_scale_slider.setMinimumHeight(32)
        self._text_scale_slider.setToolTip(
            "Textskala för hela appen. 100 % är normal storlek."
        )
        try:
            current_scale = normalize_text_scale(self.settings.get("text_scale", 100))
        except Exception:
            current_scale = TEXT_SCALE_DEFAULT
        self._text_scale_slider.setValue(current_scale)
        self._text_scale_label = QLabel(f"{current_scale} %")
        self._text_scale_label.setMinimumWidth(56)
        self._text_scale_label.setWordWrap(False)
        scale_row = QWidget()
        scale_row_layout = QHBoxLayout(scale_row)
        scale_row_layout.setContentsMargins(0, 0, 0, 0)
        scale_row_layout.setSpacing(10)
        scale_row_layout.addWidget(self._text_scale_slider, stretch=1)
        scale_row_layout.addWidget(self._text_scale_label)
        btn_scale_reset = QPushButton("Normal")
        btn_scale_reset.setMinimumHeight(32)
        btn_scale_reset.setToolTip("Återställ textskalan till 100 %")
        btn_scale_reset.clicked.connect(self._reset_text_scale)
        scale_row_layout.addWidget(btn_scale_reset)
        self._text_scale_slider.valueChanged.connect(self._on_text_scale_changed)
        form.addRow("Textskala", scale_row)

        form.addRow("Startläge", QLabel("Alltid minimerad – systemfält eller aktivitetsfält"))
        form.addRow("Close to tray", self._make_settings_checkbox("close_to_tray", "Stäng till tray"))
        form.addRow("Minimize to tray", self._make_settings_checkbox("minimize_to_tray", "Minimera till tray"))
        # (#F63) Luften går att stänga av – då blir allt kompakt och fler rader
        # får plats på en liten skärm. Ändringen syns direkt, utan omstart.
        self._airy_checkbox = self._make_settings_checkbox(
            "airy_layout", "Luftig layout (mer luft mellan rader och kort)"
        )
        self._airy_checkbox.setToolTip(
            "På: marginaler och radavstånd anpassas efter fönstret (kompakt, normal "
            "eller luftig). Av: allt blir tätt – bra på en liten skärm eller med stor "
            "textskala. Skickaflödet är alltid kompakt."
        )
        self._airy_checkbox.toggled.connect(self._on_airy_layout_toggled)
        form.addRow("Luftig layout", self._airy_checkbox)

        form.addRow("Autostart", self._make_settings_checkbox("autostart", "Starta med systemet"))
        startup_help = QPushButton('Kontrollera/reparera autostart…')
        startup_help.clicked.connect(self._check_desktop_startup)
        form.addRow('Startdiagnostik', startup_help)

        # (#F62) Att posten "ser rätt ut" är inte samma sak som att den
        # startar appen. Knappen kör exakt det registrerade kommandot med
        # --autostart-probe och kräver ett kvitto tillbaka.
        self._btn_test_autostart = QPushButton('Testa autostart nu…')
        self._btn_test_autostart.setObjectName('testAutostartButton')
        self._btn_test_autostart.setToolTip(
            'Startar exakt det autostartkommando som är registrerat i Windows/OS '
            'och kontrollerar att appen verkligen kommer igång. Tar upp till 90 sekunder.'
        )
        self._btn_test_autostart.setAccessibleName('Testa autostart nu')
        self._btn_test_autostart.setAccessibleDescription(
            'Kör det registrerade autostartkommandot och kontrollerar att appen startar.'
        )
        self._btn_test_autostart.clicked.connect(self._test_autostart)
        form.addRow('Autostarttest', self._btn_test_autostart)
        # (v5.4) Ingen "Inkludera engelsk del" – språk styrs per mottagare
        return group

    def _check_desktop_startup(self):
        if not self.settings.get('autostart', False):
            answer = QMessageBox.question(self, 'Autostart',
                'Autostart är avstängd. Vill du aktivera start vid inloggning?')
            if answer != QMessageBox.StandardButton.Yes:
                return
            ok = self.settings.set_autostart(True)
            if ok:
                ok = self.settings.save()
            checkbox = self._settings_widgets.get('autostart')
            if checkbox is not None:
                checkbox.setChecked(bool(self.settings.get('autostart', False)))
        else:
            ok = self.settings.sync_autostart()
        try:
            info = self.settings.get_autostart_info()
            status = ('Autostartposten är korrekt registrerad.' if info['classification'] == 'correct'
                      else 'Autostartpostens status: ' + info['classification'])
            if info.get('os_blocked') is True:
                status += '\nWindows har inaktiverat posten. Aktivera den i Inställningar → Appar → Autostart.'
            status += '\nStart gäller vid användarinloggning, inte före inloggning. OS-policy kan blockera starten.'
            status += '\nKommando: ' + info['command']
            if not ok:
                status = 'Autostart kunde inte sparas/repareras. Se loggarna.\n' + status
            QMessageBox.information(self, 'Autostart – kontroll', status)
        except Exception as exc:
            QMessageBox.warning(self, 'Autostart', str(exc))

    def _test_autostart(self) -> None:
        """Bevisa att autostarten fungerar – på riktigt (#F62).

        Knappen kör **exakt** det registrerade autostartkommandot med
        ``--autostart-probe``. Den instansen skriver ett kvitto och avslutar
        utan fönster, så testet varken öppnar ett extra program eller rör
        användarens inställningar. Kommer inget kvitto tillbaka är det ett
        ärligt nej – inte en gissning.
        """
        from core import autostart_probe

        try:
            info = self.settings.get_autostart_info()
        except Exception:
            log.exception("Kunde inte läsa autostartinformation")
            QMessageBox.warning(self, 'Autostart – test', 'Kunde inte läsa autostartinställningen.')
            return
        command = str(info.get('command') or '')
        if not command:
            QMessageBox.warning(
                self, 'Autostart – test',
                'Ingen autostartpost finns att testa.\n\n'
                'Slå på "Starta med systemet" (och kör "Kontrollera/reparera autostart") först.',
            )
            return
        existing = getattr(self, '_autostart_probe_timer', None)
        if existing is not None:
            try:
                existing.stop()
            except RuntimeError:
                self._autostart_probe_timer = None
        outcome = autostart_probe.start_probe(
            self._base_dir(), command=command, build_id=APP_BUILD_ID
        )
        if not outcome.get('ok'):
            QMessageBox.warning(
                self, 'Autostart – test',
                'Kunde inte starta testet.\n\n' + str(outcome.get('error') or '') +
                '\n\nKommando: ' + command,
            )
            return
        since = float(outcome.get('since') or 0.0)
        process = outcome.get('process')
        elapsed_ms = {'value': 0}
        timeout_ms = int(autostart_probe.DEFAULT_PROBE_TIMEOUT_S * 1000)
        self._status('🧪 Testar autostarten – startar det registrerade kommandot…', 'info')
        timer = QTimer(self)
        timer.setInterval(400)
        self._autostart_probe_timer = timer

        def poll() -> None:
            elapsed_ms['value'] += 400
            result = autostart_probe.probe_result(
                self._base_dir(), since=since, expect_build=APP_BUILD_ID
            )
            if result.get('answered'):
                timer.stop()
                try:
                    timer.deleteLater()
                except RuntimeError:
                    log.debug("Autostartstestets timer var redan borta", exc_info=True)
                self._autostart_probe_timer = None
                if result.get('ok'):
                    self._status('✅ Autostarten fungerar', 'success')
                    QMessageBox.information(self, 'Autostart – test', str(result.get('message')))
                else:
                    self._status('⚠️ Autostarten startade fel build', 'warning')
                    QMessageBox.warning(self, 'Autostart – test', str(result.get('message')))
                return
            if elapsed_ms['value'] >= timeout_ms:
                timer.stop()
                try:
                    timer.deleteLater()
                except RuntimeError:
                    log.debug("Autostartstestets timer var redan borta", exc_info=True)
                self._autostart_probe_timer = None
                exit_code = None
                try:
                    if process is not None:
                        exit_code = process.poll()
                except Exception:
                    exit_code = None
                detail = (
                    f'Testprocessen avslutades med kod {exit_code} utan att lämna kvitto.'
                    if exit_code is not None
                    else 'Testprocessen kör fortfarande men har inte lämnat kvitto.'
                )
                self._status('⚠️ Autostarten svarade inte', 'warning')
                QMessageBox.warning(
                    self, 'Autostart – test',
                    'Autostarten svarade inte inom 90 sekunder.\n\n' + detail +
                    '\n\nKommando: ' + command +
                    '\n\nSe logs/startup.log och logs/app.log.',
                )

        timer.timeout.connect(poll)
        timer.start()

    def _build_settings_group_sending(self) -> QGroupBox:
        group = QGroupBox("📤 Sändning")
        form = QFormLayout(group)
        form.addRow("Validera mottagare", self._make_settings_checkbox("validate_recipients", "Validera mottagare"))
        form.addRow("Hoppa över ogiltiga", self._make_settings_checkbox("skip_invalid_recipients", "Hoppa över ogiltiga"))
        form.addRow("Clear form after send", self._make_settings_checkbox("clear_form_after_send", "Rensa formulär efter skickat"))
        form.addRow("Save last recipients", self._make_settings_checkbox("save_last_recipients", "Spara senaste mottagare"))
        form.addRow("Översätt placeholders", self._make_settings_checkbox("translate_placeholders", "Översätt placeholder-värden"))
        form.addRow(QLabel("Alla mottagare får separata mejl; en mottagare per sändning."))
        form.addRow("Delay between batches", self._make_settings_line("delay_between_batches", "Delay between batches"))
        form.addRow("Max retries", self._make_settings_line("max_retries", "Max retries"))
        form.addRow("SMTP timeout", self._make_settings_line("smtp_timeout", "SMTP timeout"))
        return group

    def _build_settings_group_images(self) -> QGroupBox:
        group = QGroupBox("🖼️ Bildhantering")
        form = QFormLayout(group)
        form.addRow("Komprimera bilder", self._make_settings_checkbox("compress_images", "Komprimera bifogade bilder"))
        form.addRow("Behåll dimensioner", self._make_settings_checkbox("preserve_image_dimensions", "Bevara pixelstorlek"))
        form.addRow("Behåll skärpa", self._make_settings_checkbox("preserve_image_sharpness", "Bevara skärpa så långt möjligt"))
        form.addRow("JPEG-kvalitet", self._make_settings_line("image_jpeg_quality", "JPEG-kvalitet"))
        form.addRow("PNG compress level", self._make_settings_line("image_png_compress_level", "PNG compress level"))
        return group

    def _build_settings_group_deliverability(self) -> QGroupBox:
        """(v5.0) Leveransbarhet: kvitton + guide mot skräppost."""
        group = QGroupBox("📨 Leveransbarhet (mot skräppost)")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        layout.addWidget(
            self._make_settings_checkbox(
                "request_receipts",
                "Begär leverans- och läskvitto (standard för sänddialogen)",
            )
        )
        info = QLabel(
            "Kvitto läggs till per mail – checkboxen i sänddialogen "
            "kan ändras varje gång. Läskvitto via "
            "Disposition-Notification-To, leveranskvitto via SMTP-DSN "
            "när servern stödjer det."
        )
        info.setProperty("cssClass", "muted")
        info.setWordWrap(True)
        layout.addWidget(info)

        btn_guide = QPushButton("📖 Öppna leveransbarhets-guide")
        btn_guide.setProperty("cssClass", "purple")
        btn_guide.clicked.connect(self._open_deliverability_guide)
        layout.addWidget(btn_guide, alignment=Qt.AlignmentFlag.AlignLeft)

        tip = QLabel(
            "Guiden innehåller exempel och råd för WebSupport. Hämta alltid "
            "exakta DNS-värden från er kontrollpanel. Testa även ett mottaget "
            "mejls SPF/DKIM/DMARC-resultat; DNS-kontroll garanterar inte inkorg."
        )
        tip.setProperty("cssClass", "muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)

        self._btn_dns_check = QPushButton(tr("smtp.dns_btn"))
        self._btn_dns_check.setProperty("cssClass", "purple")
        self._btn_dns_check.clicked.connect(self._check_dns_from_settings)
        layout.addWidget(
            self._btn_dns_check, alignment=Qt.AlignmentFlag.AlignLeft
        )

        self._dns_result_label = QLabel("")
        self._dns_result_label.setWordWrap(True)
        layout.addWidget(self._dns_result_label)
        return group

    def _open_deliverability_guide(self) -> None:
        """(v5.0) Öppna leveransbarhets-guiden (dialogs v4.7)."""
        if DeliverabilityGuideDialog is not None:
            try:
                dialog = DeliverabilityGuideDialog(
                    self, theme_engine=self._style
                )
                dialog.exec()
                return
            except Exception:
                log.warning(
                    "Kunde inte öppna DeliverabilityGuideDialog",
                    exc_info=True,
                )
        QMessageBox.information(
            self,
            "Leveransbarhets-guide",
            "Guiden är inte tillgänglig just nu.\n\n"
            "Kontrollera SPF (v=spf1 include:_spf.websupport.se ~all), "
            "DKIM och DMARC hos WebSupport – se tidigare instruktioner.",
        )

    def _build_settings_group_logging(self) -> QGroupBox:
        group = QGroupBox("🧾 Loggning & drift")
        form = QFormLayout(group)
        form.addRow("Debug logging", self._make_settings_checkbox("debug_logging", "Aktivera debug logging"))
        form.addRow("Loggnivå", self._make_settings_combo("log_level", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]))
        form.addRow("Mode", self._make_settings_combo("mode", ["prod", "dev"]))
        form.addRow("Cacherensning", self._make_settings_checkbox(
            "auto_cache_cleanup", "Rensa gammal cache automatiskt en gång per dygn"))
        clean_button = QPushButton("🧹 Rensa cache med smartfilter nu")
        clean_button.clicked.connect(lambda: self._run_cache_cleanup(manual=True))
        form.addRow(clean_button)
        info = QLabel("Smartfilter: endast Python-cache äldre än 24 timmar i appens "
                      "egna cachemappar. Mallar, bilagor, kontakter, loggar, "
                      "inställningar och säkerhetskopior rensas inte. "
                      "Automatiken körs bara medan appen är öppen.")
        info.setWordWrap(True)
        form.addRow(info)
        return group

    def _build_settings_group_updates(self) -> QGroupBox:
        """(v5.4) GitHub-uppdateringar: autosökning + manuell knapp + väntande banner."""
        group = QGroupBox(tr("update.group"))
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        version_label = QLabel(
            f"<b>{tr('update.current_version', version=APP_VERSION)}</b>"
            f"  •  <span style='opacity:0.85'>{tr('update.current_build', build=APP_BUILD_ID)}</span>"
        )
        layout.addWidget(version_label)

        pending_frame = QFrame()
        pending_frame.setProperty("cssClass", "card")
        pending_row = QHBoxLayout(pending_frame)
        pending_row.setContentsMargins(10, 8, 10, 8)
        pending_row.setSpacing(10)
        pending_lbl = QLabel("")
        pending_lbl.setWordWrap(True)
        pending_row.addWidget(pending_lbl, 1)
        btn_pending = QPushButton(tr("update.install_pending_btn"))
        btn_pending.setProperty("cssClass", "accent")
        btn_pending.clicked.connect(
            lambda: self._prompt_update_install(self._pending_update_info)
            if self._pending_update_info is not None
            else self._check_updates(manual=True)
        )
        pending_row.addWidget(btn_pending)
        pending_frame.setVisible(False)
        self._pending_update_frame = pending_frame
        self._pending_update_label = pending_lbl
        layout.addWidget(pending_frame)
        self._refresh_pending_update_banner()

        layout.addWidget(
            self._make_settings_checkbox("auto_update_check", tr("update.auto_check"))
        )
        layout.addWidget(
            self._make_settings_checkbox(
                "auto_midnight_update", tr("update.auto_midnight")
            )
        )
        layout.addWidget(
            self._make_settings_checkbox(
                "auto_restart_after_update", tr("update.auto_restart")
            )
        )

        self._lbl_last_check = QLabel("")
        self._lbl_last_check.setProperty("cssClass", "muted")
        layout.addWidget(self._lbl_last_check)
        self._refresh_last_check_label()

        row = QHBoxLayout()
        btn_check = QPushButton(tr("update.check_now_btn"))
        btn_check.setProperty("cssClass", "accent")
        btn_check.clicked.connect(lambda: self._check_updates(manual=True))
        row.addWidget(btn_check)
        btn_folder = QPushButton(tr("update.from_folder_btn"))
        btn_folder.clicked.connect(self._update_from_folder_dialog)
        row.addWidget(btn_folder)
        row.addStretch()
        layout.addLayout(row)

        hint = QLabel(tr("update.folder_hint"))
        hint.setWordWrap(True)
        hint.setProperty("cssClass", "muted")
        layout.addWidget(hint)
        return group

    def _build_settings_group_support(self) -> QGroupBox:
        """(v5.4) Donation (Ko-fi/PayPal/Swish) + projektlänkar."""
        group = QGroupBox(tr("donate.group"))
        form = QFormLayout(group)

        hint = QLabel('Mottagarna är fasta och kan inte ändras via inställningar. Swish visas endast som QR-kod och är förstahandsval. Stöd är helt frivilligt.')
        hint.setWordWrap(True)
        form.addRow(hint)
        row_widget = QWidget()
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(0, 0, 0, 0)
        btn_donate = QPushButton(tr("menu.donate"))
        btn_donate.clicked.connect(self._open_donation_page)
        row.addWidget(btn_donate)
        btn_paypal = QPushButton('PayPal ↗')
        btn_paypal.clicked.connect(self._open_paypal_donation)
        row.addWidget(btn_paypal)
        btn_kofi = QPushButton('Ko-fi ↗')
        btn_kofi.clicked.connect(self._open_kofi_donation)
        row.addWidget(btn_kofi)
        btn_github = QPushButton(tr("donate.github_btn"))
        btn_github.clicked.connect(lambda: self._open_url(GITHUB_REPO_URL))
        row.addWidget(btn_github)
        row.addStretch()
        form.addRow("", row_widget)
        return group

    # ── #F51 Textskala ─────────────────────────────────────────────────────
    def _on_text_scale_changed(self, value: int) -> None:
        """Tillämpa textskalan direkt när reglaget flyttas."""
        applied = normalize_text_scale(value)
        label = getattr(self, "_text_scale_label", None)
        if label is not None:
            label.setText(f"{applied} %")
        engine = getattr(self, "_style", None)
        try:
            if engine is not None and hasattr(engine, "set_text_scale"):
                engine.set_text_scale(applied)
            else:
                self.settings.set("text_scale", applied)
        except Exception:
            log.debug("Kunde inte tillämpa textskalan", exc_info=True)

    def _reset_text_scale(self) -> None:
        """Återställ textskalan till 100 %."""
        slider = getattr(self, "_text_scale_slider", None)
        if slider is not None:
            slider.setValue(TEXT_SCALE_DEFAULT)
        else:
            self._on_text_scale_changed(TEXT_SCALE_DEFAULT)

    # ── #F52 Sökfält i Inställningar ───────────────────────────────────────
    def _filter_settings(self, text: str) -> None:
        """Visa bara de inställningskort som matchar sökordet.

        Tom sökning visar allt igen. En rad vars etikett matchar markeras
        dessutom, så att man ser *varför* kortet kom med.
        """
        needle = str(text or "").strip().lower()
        matches = 0
        for label, group in getattr(self, "_settings_search_groups", []):
            try:
                haystack = f"{label}\n{group.title()}".lower()
                for widget in group.findChildren(QWidget):
                    for attr in ("text", "currentText", "toolTip", "placeholderText"):
                        getter = getattr(widget, attr, None)
                        if callable(getter):
                            try:
                                haystack += "\n" + str(getter() or "")
                            except Exception:
                                continue
                visible = not needle or needle in haystack
                group.setVisible(visible)
                if visible:
                    matches += 1
            except RuntimeError:
                continue  # widgeten är redan borttagen
        hint = getattr(self, "_settings_search_hint", None)
        if hint is not None:
            if not needle:
                hint.setText("")
                hint.setVisible(False)
            else:
                hint.setVisible(True)
                hint.setText(
                    f"🔎 {matches} träffar för \u201c{text.strip()}\u201d"
                    if matches
                    else f"Inget matchar \u201c{text.strip()}\u201d – rensa sökningen för att se allt"
                )
        # Byt till den underflik där första träffen ligger, annars ser man
        # sökningen "fungera" utan att något syns.
        if needle and matches:
            for label, group in getattr(self, "_settings_search_groups", []):
                if not group.isVisible():
                    continue
                page = group
                while page is not None and page.parentWidget() is not None:
                    if self._settings_subtabs.indexOf(page) >= 0:
                        self._settings_subtabs.setCurrentIndex(
                            self._settings_subtabs.indexOf(page)
                        )
                        return
                    page = page.parentWidget()
                return

    def _clear_settings_search(self) -> None:
        field = getattr(self, "_settings_search", None)
        if field is not None:
            field.clear()

    def _reload_settings_form(self) -> None:
        data = (
            self.settings.get_all(redact_secrets=False)
            if hasattr(self.settings, "get_all")
            else {}
        )
        for key, widget in self._settings_widgets.items():
            value = data.get(key)
            if isinstance(widget, QLineEdit):
                if key in ("default_bcc", "default_to"):
                    widget.setText(
                        ", ".join(value or [])
                        if isinstance(value, list)
                        else str(value or "")
                    )
                else:
                    widget.setText("" if value is None else str(value))
            elif isinstance(widget, QTextEdit):
                widget.setPlainText(str(value or ""))
            elif isinstance(widget, QCheckBox):
                widget.setChecked(bool(value))
            elif isinstance(widget, QComboBox):
                if key == "default_template":
                    # (v5.1) Standardmall-kombon uppdateras med
                    # aktuella mallar + valt värde
                    self._refresh_default_template_combo()
                else:
                    widget.setCurrentText(str(value or ""))
        self._refresh_sender_profile_combos()
        self._sync_smtp_provider_combo()

    def _collect_settings_form(self) -> Dict[str, Any]:
        values: Dict[str, Any] = {}
        for key, widget in self._settings_widgets.items():
            if isinstance(widget, QLineEdit):
                raw = widget.text().strip()
                if key in ("default_bcc", "default_to"):
                    values[key] = [
                        part.strip() for part in raw.split(",") if part.strip()
                    ]
                elif key in {
                    "smtp_port",
                    "bcc_batch_size",
                    "max_retries",
                    "smtp_timeout",
                    "image_jpeg_quality",
                    "image_png_compress_level",
                }:
                    values[key] = raw
                elif key == "delay_between_batches":
                    values[key] = raw
                else:
                    values[key] = raw
            elif isinstance(widget, QTextEdit):
                values[key] = widget.toPlainText().strip()
            elif isinstance(widget, QCheckBox):
                values[key] = widget.isChecked()
            elif isinstance(widget, QComboBox):
                if key == "default_template":
                    # (v5.1) "(ingen – senast valda)" → tom sträng
                    text = widget.currentText().strip()
                    values[key] = (
                        "" if text == "(ingen – senast valda)" else text
                    )
                else:
                    values[key] = widget.currentText().strip()
        return values

    def _save_settings_form(self) -> None:
        values = self._collect_settings_form()
        try:
            for key, maximum in (("auto_backup_hours", 8760), ("auto_backup_keep", 100)):
                number = int(values.get(key, self.settings.get(key, "24" if key.endswith("hours") else "10")))
                if not 1 <= number <= maximum:
                    raise ValueError(key)
                values[key] = str(number)
            if values.get("signature_logo"):
                from core.signatures import logo_part
                logo_part(values["signature_logo"])
        except Exception as exc:
            QMessageBox.warning(self, "Kontrollera inställningar", str(exc))
            return
        # (v5.4) "ko-fi.com/namn" eller bara "namn" → fullständig URL;
        # Swish-numret normaliseras till nationellt sifferformat.
        try:
            from core.donate import (
                normalize_donation_url,
                normalize_swish_number,
            )

            if "donation_url" in values:
                values["donation_url"] = normalize_donation_url(
                    values.get("donation_url"), "ko-fi"
                )
            if "donation_paypal_url" in values:
                values["donation_paypal_url"] = normalize_donation_url(
                    values.get("donation_paypal_url"), "paypal"
                )
            if "donation_swish" in values:
                values["donation_swish"] = normalize_swish_number(
                    values.get("donation_swish")
                )
        except Exception:
            log.debug("Kunde inte normalisera donationsfält", exc_info=True)

        selected_profile = self._selected_sender_profile(
            getattr(self, "_settings_profile_combo", None)
        )
        selected_profile_id = str(selected_profile.get("id") or "")
        if selected_profile_id:
            values["active_sender_profile_id"] = selected_profile_id

        if hasattr(self.settings, "update_from_dict"):
            self.settings.update_from_dict(values)
        else:
            for key, value in values.items():
                self.settings.set(key, value)

        try:
            sync_profile = getattr(
                self.settings,
                "sync_active_sender_profile_from_settings",
                None,
            )
            if callable(sync_profile):
                sync_profile(profile_id=selected_profile_id or None)
        except Exception:
            log.debug(
                "Kunde inte synka avsändarprofil efter settings save",
                exc_info=True,
            )

        if self.settings.save():
            try:
                if not self.settings.sync_autostart():
                    QMessageBox.warning(self, 'Autostart', 'Inställningarna sparades, men OS-autostarten kunde inte uppdateras. Använd Kontrollera/reparera autostart.')
            except Exception:
                log.debug(
                    "sync_autostart misslyckades efter settings save",
                    exc_info=True,
                )
            self._status("💾 Inställningar sparade", "success")
            self._refresh_sender_profile_combos(
                settings_selected_id=selected_profile_id or None,
                send_selected_id=selected_profile_id or None,
            )
            # (v5.1) Applicera standardmallen direkt om den ändrades
            if "default_template" in values:
                self._apply_default_template()
            # (v5.4) Språkbyte via formuläret → erbjud omstart
            if values.get("language"):
                new_lang = normalize_language(values.get("language"))
                if new_lang != i18n_get_language():
                    i18n_set_language(new_lang)
                    self._prompt_restart_for_language(new_lang)
            self._refresh_last_check_label()
            self._refresh_preview()
        else:
            QMessageBox.critical(
                self, "Inställningar", "Kunde inte spara inställningarna."
            )

    # ────────────────────────────────────────────────────────────────
    # Avsändarprofiler
    # ────────────────────────────────────────────────────────────────

    def _sender_profiles_list(self) -> List[Dict[str, Any]]:
        getter = getattr(self.settings, "get_sender_profiles", None)
        if callable(getter):
            try:
                return [dict(profile) for profile in getter()]
            except Exception:
                log.debug("Kunde inte läsa avsändarprofiler", exc_info=True)
        raw = {
            field: self.settings.get(field, "")
            for field in SENDER_PROFILE_FIELDS
        }
        raw["id"] = "standard"
        raw["name"] = (
            str(self.settings.get("sender_name", "") or "").strip()
            or str(self.settings.get("sender_email", "") or "").strip()
            or "Standard"
        )
        return [normalize_sender_profile(raw)]

    @staticmethod
    def _sender_profile_display(profile: Mapping[str, Any]) -> str:
        name = str(profile.get("name") or "Standard").strip()
        email = str(profile.get("sender_email") or "").strip()
        return f"{name} – {email}" if email and email != name else name

    def _selected_sender_profile(
        self, combo: Optional[QComboBox] = None
    ) -> Dict[str, Any]:
        profiles = self._sender_profiles_list()
        profile_id = ""
        if combo is not None:
            try:
                profile_id = str(combo.currentData() or "")
            except Exception:
                profile_id = ""
        if profile_id:
            for profile in profiles:
                if str(profile.get("id")) == profile_id:
                    return dict(profile)
        getter = getattr(self.settings, "get_active_sender_profile", None)
        if callable(getter):
            try:
                return dict(getter())
            except Exception:
                log.debug("Kunde inte hämta aktiv avsändarprofil", exc_info=True)
        return dict(profiles[0]) if profiles else {}

    def _refresh_sender_profile_combos(
        self,
        *,
        settings_selected_id: Optional[str] = None,
        send_selected_id: Optional[str] = None,
    ) -> None:
        profiles = self._sender_profiles_list()
        active_id = ""
        getter = getattr(
            self.settings, "get_active_sender_profile_id", None
        )
        if callable(getter):
            try:
                active_id = str(getter() or "")
            except Exception:
                active_id = ""
        combo_specs = (
            ("_settings_profile_combo", settings_selected_id),
            ("_send_profile_combo", send_selected_id),
        )
        valid_ids = {str(profile.get("id")) for profile in profiles}
        for attr, wanted_override in combo_specs:
            combo = getattr(self, attr, None)
            if combo is None:
                continue
            current = ""
            try:
                current = str(combo.currentData() or "")
            except Exception:
                current = ""
            wanted = str(wanted_override or current or active_id or "")
            if wanted not in valid_ids:
                wanted = active_id
            combo.blockSignals(True)
            combo.clear()
            selected_index = 0
            for index, profile in enumerate(profiles):
                combo.addItem(
                    self._sender_profile_display(profile),
                    str(profile.get("id") or ""),
                )
                from core.sender_profiles import normalize_profile_color
                from ui.vector_icons import color_swatch_icon
                combo.setItemIcon(
                    index,
                    color_swatch_icon(
                        normalize_profile_color(profile.get("profile_color")),
                        border_hex=self._c().get("border", "#64748B"),
                        size=16,
                    ),
                )
                if str(profile.get("id")) == wanted:
                    selected_index = index
            if profiles:
                combo.setCurrentIndex(selected_index)
            combo.blockSignals(False)
        # (#F65) Profilkortet visar hur många mallar profilen får skicka.
        self._refresh_profile_templates_label()

    def _apply_sender_profile_to_settings_form(
        self, profile: Mapping[str, Any]
    ) -> None:
        if "smtp_server" not in self._settings_widgets:
            return
        for field in SENDER_PROFILE_FIELDS:
            widget = self._settings_widgets.get(field)
            if widget is None:
                continue
            value = profile.get(field)
            if isinstance(widget, QLineEdit):
                widget.setText("" if value is None else str(value))
            elif isinstance(widget, QTextEdit):
                widget.setPlainText(str(value or ""))
            elif isinstance(widget, QCheckBox):
                widget.setChecked(bool(value))
        self._sync_smtp_provider_combo()
        self._refresh_signature_preview()
        self._refresh_profile_templates_label(profile)

    def _refresh_signature_preview(self):
        if not hasattr(self, "_signature_preview"):
            return
        try:
            from core.signatures import preview_signature
            from html import escape
            values = self._collect_settings_form()
            _, html = preview_signature("", "<div></div>", values)
            has_signature = any(values.get(key) for key in ("signature_text", "signature_contact", "signature_logo"))
            self._signature_preview.setHtml(html if has_signature else escape(tr("signature.empty")))
        except Exception as exc:
            self._signature_preview.setPlainText(tr("signature.error", error=str(exc)))

    # ── (#F65) Koppla profilen till sina mallar ─────────────────────
    def _profile_template_rules(self) -> Dict[str, List[str]]:
        return template_bindings.normalize_rules(
            self.settings.get("template_profile_rules", {})
        )

    def _all_profile_ids(self) -> List[str]:
        try:
            return [str(item.get("id") or "") for item in self.settings.get_sender_profiles()]
        except Exception:
            log.debug("Kunde inte läsa profil-id", exc_info=True)
            return []

    def _selected_settings_profile(self) -> Dict[str, Any]:
        return self._selected_sender_profile(
            getattr(self, "_settings_profile_combo", None)
        )

    def _refresh_profile_templates_label(self, profile: Any = None) -> None:
        """Visa i profilkortet hur många mallar profilen får skicka."""
        label = getattr(self, "_profile_templates_label", None)
        if label is None:
            return
        try:
            selected = profile or self._selected_settings_profile()
            summary = template_bindings.profile_summary(
                str(selected.get("id") or ""),
                self._profile_template_rules(),
                self._template_names(all_profiles=True),
            )
        except Exception:
            log.debug("Kunde inte sammanfatta mallkopplingen", exc_info=True)
            summary = ""
        label.setText(summary)

    def _edit_profile_templates(self) -> None:
        """Dialog: kryssa i vilka mallar profilen får skicka."""
        selected = self._selected_settings_profile()
        profile_id = str(selected.get("id") or "")
        if not profile_id:
            QMessageBox.information(
                self,
                "Spara profilen först",
                "Skapa och spara avsändarprofilen innan du kopplar mallar till den.",
            )
            return
        names = self._template_names(all_profiles=True)
        if not names:
            QMessageBox.information(
                self,
                "Inga mallar",
                f"Det finns inga mallar i {self._templates_dir()} att koppla.",
            )
            return

        rules = self._profile_template_rules()
        profiles = []
        try:
            profiles = [dict(item) for item in self.settings.get_sender_profiles()]
        except Exception:
            log.debug("Kunde inte läsa profiler", exc_info=True)
        profile_names = {
            str(item.get("id") or ""): str(item.get("name") or item.get("sender_email") or "")
            for item in profiles
        }
        all_ids = [str(item.get("id") or "") for item in profiles]

        dialog = QDialog(self)
        dialog.setWindowTitle(f"🔗 Mallar för {selected.get('name') or profile_id}")
        try:
            from ui import spacing as _sp

            air = _sp.metrics()
        except Exception:
            air = {"page": 18, "section": 14, "row": 10, "label_gap": 16}
        outer = QVBoxLayout(dialog)
        outer.setContentsMargins(
            int(air["page"]), int(air["page"]), int(air["page"]), int(air["page"])
        )
        outer.setSpacing(int(air["section"]))

        info = QLabel(
            "Kryssa i de mallar som hör till den här profilen. När profilen är "
            "vald visas bara dessa mallar i mallistan – då kan fel brev inte "
            "skickas av misstag. Omarkerade mallar blir kvar hos sina andra "
            "profiler."
        )
        info.setWordWrap(True)
        info.setProperty("cssClass", "subtext")
        outer.addWidget(info)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        listing = QVBoxLayout(inner)
        listing.setSpacing(int(air["row"]))
        boxes: List[Any] = []
        for name in names:
            allowed = template_bindings.can_send(name, profile_id, rules)
            box = QCheckBox(name)
            box.setChecked(allowed)
            others = [
                profile_names.get(pid, pid)
                for pid in (template_bindings.allowed_profile_ids(name, rules) or [])
                if pid != profile_id
            ]
            if others:
                box.setToolTip("Används också av: " + ", ".join(others))
            listing.addWidget(box)
            boxes.append((name, box))
        listing.addStretch(1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, stretch=1)

        free_box = QCheckBox("Profilen får använda alla mallar (ingen begränsning)")
        free_box.setChecked(
            not any(
                template_bindings.is_restricted(name, rules) for name in names
            )
        )
        outer.addWidget(free_box)

        def _sync_free(checked: bool) -> None:
            for _name, box in boxes:
                box.setEnabled(not checked)
                if checked:
                    box.setChecked(True)

        free_box.toggled.connect(_sync_free)
        _sync_free(free_box.isChecked())

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        outer.addWidget(buttons)

        try:
            from ui.screen_fit import fit_dialog_to_screen

            fit_dialog_to_screen(dialog, fraction=0.6, min_width=560, min_height=480)
        except Exception:
            log.debug("Kunde inte anpassa dialogen till skärmen", exc_info=True)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        if free_box.isChecked():
            updated = template_bindings.allow_everything(rules, profile_id, all_ids)
        else:
            updated = template_bindings.set_profile_templates(
                rules,
                profile_id,
                names,
                [name for name, box in boxes if box.isChecked()],
                all_ids,
            )
        previous = self.settings.get("template_profile_rules", {})
        self.settings.set("template_profile_rules", updated)
        if not self.settings.save():
            self.settings.set("template_profile_rules", previous)
            QMessageBox.warning(
                self, "Mallkoppling", tr("safety.save_failed")
            )
            return
        self._refresh_profile_templates_label(selected)
        self._scan_tpls()
        self._refresh_preview()
        self._update_template_binding_hint()
        self._status(
            "🔗 Mallkopplingen sparad – "
            + template_bindings.profile_summary(profile_id, updated, names),
            "success",
        )

    def _update_template_profile_warning(self) -> None:
        """Varna i steg ④ om mallen inte hör till den valda profilen."""
        label = getattr(self, "_template_profile_warning", None)
        if label is None:
            return
        try:
            name = self._last_tpl.name if self._last_tpl is not None else ""
            profile = self._selected_sender_profile(
                getattr(self, "_send_profile_combo", None)
            )
            rules = self._profile_template_rules()
            if name and not template_bindings.can_send(
                name, str(profile.get("id") or ""), rules
            ):
                owners = template_bindings.template_summary(
                    name, rules, self._profile_name_map()
                )
                label.setText(
                    f"⛔ Mallen «{name}» hör inte till profilen "
                    f"«{profile.get('name') or '–'}» (den tillhör {owners}). "
                    "Byt mall eller profil – annars stoppas sändningen."
                )
                label.setVisible(True)
                return
        except Exception:
            log.debug("Kunde inte kontrollera mallkopplingen", exc_info=True)
        label.setText("")
        label.setVisible(False)

    def _profile_name_map(self) -> Dict[str, str]:
        try:
            return {
                str(item.get("id") or ""): str(
                    item.get("name") or item.get("sender_email") or ""
                )
                for item in self.settings.get_sender_profiles()
            }
        except Exception:
            log.debug("Kunde inte läsa profilnamn", exc_info=True)
            return {}

    def _update_template_binding_hint(self) -> None:
        """Visa i steg ① vilka profiler den valda mallen hör till."""
        label = getattr(self, "_tpl_binding_label", None)
        if label is None:
            return
        try:
            name = self._last_tpl.name if self._last_tpl is not None else ""
            if not name:
                label.setText("")
                label.setVisible(False)
                return
            rules = self._profile_template_rules()
            if not template_bindings.is_restricted(name, rules):
                label.setText("")
                label.setVisible(False)
                return
            try:
                profiles = self.settings.get_sender_profiles()
            except Exception:
                profiles = []
            profile_names = {
                str(item.get("id") or ""): str(
                    item.get("name") or item.get("sender_email") or ""
                )
                for item in profiles
            }
            owners = template_bindings.template_summary(name, rules, profile_names)
            label.setText(f"🔗 Mallen hör till: {owners}")
            label.setVisible(True)
        except Exception:
            log.debug("Kunde inte visa mallkopplingen", exc_info=True)
            label.setVisible(False)

    def _choose_profile_color(self):
        from core.sender_profiles import normalize_profile_color
        line = self._settings_widgets["profile_color"]
        color = QColorDialog.getColor(QColor(normalize_profile_color(line.text())), self, tr("profile.color"))
        if color.isValid():
            line.setText(color.name())

    def _choose_signature_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Välj logotyp", "", "Bilder (*.png *.jpg *.jpeg *.gif)")
        if path:
            self._settings_widgets["signature_logo"].setText(path)

    def _on_settings_profile_changed(self, _index: int = -1) -> None:
        combo = getattr(self, "_settings_profile_combo", None)
        if combo is None:
            return
        profile = self._selected_sender_profile(combo)
        self._apply_sender_profile_to_settings_form(profile)
        if profile:
            self._status(
                tr(
                    "profile.loaded_status",
                    name=str(profile.get("name") or "Standard"),
                ),
                "info",
            )

        self._refresh_preview()

    def _sender_profile_from_form(
        self,
        *,
        name: Optional[str] = None,
        profile_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        values = self._collect_settings_form()
        selected = self._selected_sender_profile(
            getattr(self, "_settings_profile_combo", None)
        )
        profile_name = str(
            name
            or selected.get("name")
            or values.get("sender_name")
            or values.get("sender_email")
            or "Standard"
        ).strip()
        raw: Dict[str, Any] = {
            "id": str(profile_id or selected.get("id") or ""),
            "name": profile_name,
        }
        for field in SENDER_PROFILE_FIELDS:
            raw[field] = values.get(field)
        return normalize_sender_profile(raw)

    def _save_sender_profile_from_form(self) -> None:
        selected = self._selected_sender_profile(
            getattr(self, "_settings_profile_combo", None)
        )
        values = self._collect_settings_form()
        default_name = str(
            values.get("sender_name")
            or selected.get("name")
            or values.get("sender_email")
            or "Standard"
        ).strip()
        name, ok = QInputDialog.getText(
            self,
            tr("profile.save_title"),
            tr("profile.name_prompt"),
            text=default_name,
        )
        if not ok:
            return
        profile = self._sender_profile_from_form(
            name=name.strip() or default_name,
            profile_id=str(selected.get("id") or ""),
        )
        upsert = getattr(self.settings, "upsert_sender_profile", None)
        if not callable(upsert):
            QMessageBox.warning(
                self, tr("profile.save_title"), tr("profile.name_prompt")
            )
            return
        saved = upsert(profile, make_active=True, save=True)
        saved_id = str(saved.get("id") or profile.get("id") or "")
        self._refresh_sender_profile_combos(
            settings_selected_id=saved_id,
            send_selected_id=saved_id,
        )
        self._reload_settings_form()
        self._status(
            tr(
                "profile.saved_status",
                name=str(saved.get("name") or profile.get("name") or ""),
            ),
            "success",
        )
        self._update_send_summary()

    def _new_sender_profile(self) -> None:
        name, ok = QInputDialog.getText(
            self,
            tr("profile.new_title"),
            tr("profile.name_prompt"),
        )
        if not ok or not name.strip():
            return
        raw: Dict[str, Any] = {
            field: "" for field in SENDER_PROFILE_FIELDS
        }
        raw.update(
            {
                "name": name.strip(),
                "sender_name": name.strip(),
                "smtp_port": self.settings.get("smtp_port", 587),
                "use_ssl": bool(self.settings.get("use_ssl", False)),
            }
        )
        profile = normalize_sender_profile(
            raw,
            existing_ids=[
                str(item.get("id") or "")
                for item in self._sender_profiles_list()
            ],
        )
        upsert = getattr(self.settings, "upsert_sender_profile", None)
        if not callable(upsert):
            return
        saved = upsert(profile, make_active=False, save=True)
        saved_id = str(saved.get("id") or profile.get("id") or "")
        self._refresh_sender_profile_combos(
            settings_selected_id=saved_id
        )
        self._apply_sender_profile_to_settings_form(saved)
        self._status(
            tr(
                "profile.saved_status",
                name=str(saved.get("name") or name.strip()),
            ),
            "success",
        )

    def _delete_sender_profile(self) -> None:
        selected = self._selected_sender_profile(
            getattr(self, "_settings_profile_combo", None)
        )
        profile_id = str(selected.get("id") or "")
        if not profile_id:
            return
        name = str(selected.get("name") or profile_id)
        reply = QMessageBox.question(
            self,
            tr("profile.delete_btn"),
            tr("profile.delete_confirm", name=name),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        delete = getattr(self.settings, "delete_sender_profile", None)
        if not callable(delete) or not delete(profile_id, save=True):
            self._status("⚠️ Minst en avsändarprofil måste finnas", "warning")
            return
        self._reload_settings_form()
        self._refresh_sender_profile_combos()
        self._status(
            tr("profile.deleted_status", name=name), "success"
        )
        self._update_send_summary()

    def _test_smtp_from_settings(self) -> None:
        values = self._collect_settings_form()
        try:
            port = int(
                str(
                    values.get(
                        "smtp_port", self.settings.get("smtp_port", 587)
                    )
                    or 587
                )
            )
        except Exception:
            port = 587

        ok, message = test_smtp_connection(
            smtp_server=str(
                values.get(
                    "smtp_server", self.settings.get("smtp_server", "")
                )
            ),
            smtp_port=port,
            username=str(
                values.get("username", self.settings.get("username", ""))
            ),
            password=str(
                values.get("password", self.settings.get("password", ""))
            ),
            use_ssl=bool(
                values.get("use_ssl", self.settings.get("use_ssl", False))
            ),
            timeout=int(self.settings.get("smtp_timeout", 15) or 15),
        )
        if ok:
            QMessageBox.information(self, "SMTP-test", message)
            self._status("🔌 SMTP-test lyckades", "success")
        else:
            QMessageBox.warning(self, "SMTP-test", message)
            self._status("⚠️ SMTP-test misslyckades", "warning")

    # ────────────────────────────────────────────────────────────────
    # SMTP-leverantörsförval + DNS-kontroll + säkerhetskopiering
    # ────────────────────────────────────────────────────────────────

    def _update_smtp_provider_help(self, preset: Any) -> None:
        help_label = getattr(self, "_smtp_provider_help", None)
        if help_label is not None:
            help_label.setText(
                tr(preset.note_key) if preset is not None and preset.note_key else ""
            )
        btn = getattr(self, "_btn_app_password", None)
        if btn is not None:
            btn.setVisible(bool(preset is not None and preset.app_password_url))

    def _on_smtp_provider_changed(self, _index: int = -1) -> None:
        combo = getattr(self, "_smtp_provider_combo", None)
        if combo is None:
            return
        preset = preset_by_id(combo.currentData())
        self._update_smtp_provider_help(preset)
        if preset is None:
            return
        widgets = self._settings_widgets
        if "smtp_server" in widgets:
            sender_w = widgets.get("sender_email")
            server_w = widgets["smtp_server"]
            current_server = (
                server_w.text().strip()
                if isinstance(server_w, QLineEdit)
                else ""
            )
            new_server = server_for_preset(
                preset,
                sender_w.text() if isinstance(sender_w, QLineEdit) else "",
            )
            current_preset = preset_for_server(current_server)
            # Bevara leverantörens nodserver (t.ex.
            # smtp.m101.websupport.se) i stället för att ersätta den
            # med det generella förvalets server.
            if (
                preset.server
                and current_preset is not None
                and current_preset.preset_id == preset.preset_id
                and current_server
            ):
                new_server = current_server
            server_w.setText(new_server)
        if "smtp_port" in widgets:
            widgets["smtp_port"].setText(str(preset.port))
        if "use_ssl" in widgets:
            widgets["use_ssl"].setChecked(bool(preset.use_ssl))
        try:
            username_w = widgets.get("username")
            sender_w = widgets.get("sender_email")
            if (
                isinstance(username_w, QLineEdit)
                and isinstance(sender_w, QLineEdit)
                and not username_w.text().strip()
                and sender_w.text().strip()
            ):
                username_w.setText(sender_w.text().strip())
        except Exception:
            log.debug("Kunde inte fylla i användarnamn", exc_info=True)
        self._status(
            tr("smtp.provider_applied", provider=preset.name), "success"
        )

    def _open_app_password_page(self) -> None:
        combo = getattr(self, "_smtp_provider_combo", None)
        preset = preset_by_id(combo.currentData()) if combo is not None else None
        if preset is not None and preset.app_password_url:
            self._open_url(preset.app_password_url)

    def _sync_smtp_provider_combo(self) -> None:
        """Spegla formulärets SMTP-server i leverantörskombon (utan att
        skriva över några fält)."""
        combo = getattr(self, "_smtp_provider_combo", None)
        if combo is None:
            return
        server_w = self._settings_widgets.get("smtp_server")
        preset = preset_for_server(
            server_w.text() if isinstance(server_w, QLineEdit) else ""
        )
        combo.blockSignals(True)
        try:
            combo.setCurrentIndex(
                combo.findData(preset.preset_id) if preset is not None else 0
            )
        finally:
            combo.blockSignals(False)
        self._update_smtp_provider_help(preset)

    def _autodetect_smtp_provider(self) -> None:
        """Föreslå leverantör från avsändaradressen om servern är tom."""
        server_w = self._settings_widgets.get("smtp_server")
        sender_w = self._settings_widgets.get("sender_email")
        combo = getattr(self, "_smtp_provider_combo", None)
        if combo is None or not isinstance(server_w, QLineEdit):
            return
        if server_w.text().strip():
            return
        preset = preset_for_email(
            sender_w.text() if isinstance(sender_w, QLineEdit) else ""
        )
        if preset is None and isinstance(sender_w, QLineEdit):
            # Egen domän (troligen webbhotell): föreslå mail.<domänen>
            from core.smtp_presets import domain_from_email

            if domain_from_email(sender_w.text()):
                preset = preset_by_id("webhotel_generic")
        if preset is not None:
            index = combo.findData(preset.preset_id)
            if index >= 0:
                combo.setCurrentIndex(index)

    def _check_dns_from_settings(self) -> None:
        values = self._collect_settings_form()
        email = str(
            values.get("sender_email")
            or self.settings.get("sender_email", "")
            or ""
        )
        domain = normalize_domain(email)
        if not domain:
            QMessageBox.information(
                self, tr("app.window_title"), tr("smtp.dns_no_domain")
            )
            return
        btn = getattr(self, "_btn_dns_check", None)
        label = getattr(self, "_dns_result_label", None)
        if btn is not None:
            btn.setEnabled(False)
        if label is not None:
            label.setText(tr("smtp.dns_running", domain=domain))
        self._dns_worker = DnsCheckWorker(domain)
        self._dns_worker.done.connect(self._on_dns_checked)
        self._dns_worker.failed.connect(self._on_dns_failed)
        self._dns_worker.start()

    def _format_dns_report(self, report: Any) -> str:
        def fmt(status: str) -> str:
            return tr(
                {
                    "ok": "smtp.dns_ok",
                    "missing": "smtp.dns_missing",
                }.get(status, "smtp.dns_error_status")
            )

        dmarc = fmt(report.dmarc_status)
        if report.dmarc_status == "ok" and report.dmarc_policy:
            dmarc += tr("smtp.dns_dmarc_policy", policy=report.dmarc_policy)
        dkim = fmt(report.dkim_status)
        if report.dkim_selectors:
            dkim += tr(
                "smtp.dns_dkim_selectors",
                selectors=", ".join(report.dkim_selectors),
            )
        text = tr(
            "smtp.dns_result",
            domain=report.domain,
            spf=fmt(report.spf_status),
            dmarc=dmarc,
            dkim=dkim,
        )
        if report.ok_count < 3:
            text += "\n\n" + tr("smtp.dns_hint")
        text += "\n\n" + tr("safety.dns_limit")
        return text

    def _on_dns_checked(self, report: Any) -> None:
        btn = getattr(self, "_btn_dns_check", None)
        if btn is not None:
            btn.setEnabled(True)
        label = getattr(self, "_dns_result_label", None)
        if label is not None:
            label.setText(self._format_dns_report(report))
        self._status(
            f"🌐 DNS {report.domain}: {report.ok_count}/3",
            "success" if report.ok_count == 3 else "warning",
        )

    def _on_dns_failed(self, error: str) -> None:
        btn = getattr(self, "_btn_dns_check", None)
        if btn is not None:
            btn.setEnabled(True)
        label = getattr(self, "_dns_result_label", None)
        if label is not None:
            label.setText(tr("smtp.dns_failed", error=error))
        self._status("⚠️ DNS-kontrollen misslyckades", "warning")

    def _run_cache_cleanup(self, manual=False):
        from core.smart_cache import run_due_cleanup
        worker = getattr(self, "_worker", None)
        if (worker is not None and worker.isRunning()) or getattr(self, "_update_install_active", False):
            if manual:
                self._status("Cacherensningen får vänta tills sändning/uppdatering är klar.", "info")
            return
        try:
            result = run_due_cleanup(self._base_dir(), self.settings, force=manual)
            if manual and result is not None:
                self._status(
                    f"Cache: {result['removed']} filer rensade, {result['bytes']} byte frigjorda, "
                    f"{result['errors']} fel.", "warning" if result["errors"] else "success")
        except Exception:
            log.exception("Cacherensning misslyckades")
            if manual:
                self._status("Cacherensning misslyckades – se loggen.", "error")

    def _run_daily_log_maintenance(self) -> None:
        """Dagligt loggunderhåll: max 3 aktiva filer, arkiv 7 dagar.

        Flyttar rester från gamla ``app.log.N``-rotationer till
        ``logs/archive/YYYY-MM-DD/`` och rensar arkiv äldre än 7 dagar.
        Den samlade felloggen (``errors.log``) lämnas orörd – aktiva fel
        får aldrig försvinna.
        """
        try:
            from core.daily_logs import run_daily_log_maintenance

            summary = run_daily_log_maintenance(self._base_dir() / "logs")
            if summary.get("archived") or summary.get("pruned"):
                log.info(
                    "Dagligt loggunderhåll: %s arkiverade, %s rensade, %s aktiva filer",
                    summary.get("archived", 0),
                    summary.get("pruned", 0),
                    summary.get("active", 0),
                )
        except Exception:
            log.debug("Dagligt loggunderhåll hoppades över", exc_info=True)

    def _run_automatic_backup(self):
        from core.auto_backup import run_due_backup
        try:
            run_due_backup(self._base_dir(), self.settings,
                           dir_sources=self._backup_dir_map())
        except Exception as exc:
            self._status("Automatisk säkerhetskopia misslyckades: " + str(exc), "error")

    def _build_settings_group_backup(self) -> QGroupBox:
        group = QGroupBox(tr("backup.group"))
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        layout.addWidget(self._make_settings_checkbox(
            "auto_backup_enabled", "Automatisk säkerhetskopiering när appen är öppen"))
        form = QFormLayout()
        form.addRow("Intervall (timmar, 1–8760)", self._make_settings_line("auto_backup_hours", "24"))
        form.addRow("Antal kopior (1–100)", self._make_settings_line("auto_backup_keep", "10"))
        layout.addLayout(form)
        location = QLabel(str(self._base_dir() / ".data" / "automatic-backups"))
        location.setWordWrap(True)
        layout.addWidget(location)
        info = QLabel(tr("backup.info"))
        info.setProperty("cssClass", "muted")
        info.setWordWrap(True)
        layout.addWidget(info)
        row = QHBoxLayout()
        btn_create = QPushButton(tr("backup.create_btn"))
        btn_create.setProperty("cssClass", "success")
        btn_create.clicked.connect(self._create_full_backup_ui)
        row.addWidget(btn_create)
        btn_restore = QPushButton(tr("backup.restore_btn"))
        btn_restore.clicked.connect(self._restore_full_backup_ui)
        row.addWidget(btn_restore)
        row.addStretch()
        layout.addLayout(row)
        return group

    # ── (#F38) Export/import av enbart inställningar ───────────────────
    def _build_settings_group_settings_transfer(self) -> QGroupBox:
        """Kort för att flytta upplägget mellan datorer – utan adressboken."""
        group = QGroupBox("📦 Flytta inställningar till en annan dator")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        info = QLabel(
            "Exporterar profil, mall- och utskicksinställningar till en "
            "liten JSON-fil. Adressboken och sändhistoriken följer aldrig "
            "med, och lösenordet måste anges på den nya datorn."
        )
        info.setProperty("cssClass", "muted")
        info.setWordWrap(True)
        layout.addWidget(info)
        row = QHBoxLayout()
        btn_export = QPushButton("📤 Exportera inställningar…")
        btn_export.setMinimumHeight(32)
        btn_export.setToolTip(
            "Spara inställningarna som en fil – utan kontakter och lösenord"
        )
        btn_export.clicked.connect(self._export_settings_ui)
        row.addWidget(btn_export)
        btn_import = QPushButton("📥 Importera inställningar…")
        btn_import.setMinimumHeight(32)
        btn_import.setToolTip(
            "Läs in inställningar från en fil. Nuvarande värden "
            "säkerhetskopieras först."
        )
        btn_import.clicked.connect(self._import_settings_ui)
        row.addWidget(btn_import)
        row.addStretch()
        layout.addLayout(row)
        return group

    def _export_settings_ui(self) -> None:
        """Skriv inställningspaketet till en fil vald av användaren."""
        from core import settings_transfer
        from core.version import BUILD_ID, __version__

        package = settings_transfer.build_package(
            self.settings.get_all(),
            app_version=str(__version__),
            build_id=str(BUILD_ID),
        )
        suggested = (
            Path.home()
            / f"MailOffer-installningar-{datetime.date.today().isoformat()}.json"
        )
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportera inställningar", str(suggested), "JSON-fil (*.json)"
        )
        if not path:
            return
        try:
            target = settings_transfer.write_package(package, path)
        except OSError as exc:
            log.exception("Kunde inte exportera inställningar")
            QMessageBox.critical(
                self, "Exporten misslyckades",
                f"Filen kunde inte skrivas:\n{exc}",
            )
            return
        count = len(package.get("settings", {}))
        self._status(f"📤 {count} inställningar exporterade till {target.name}", "success")
        QMessageBox.information(
            self, "Inställningarna exporterade",
            f"{count} inställningar sparades i:\n{target}\n\n"
            "Lösenord och kontakter ingår inte i filen.",
        )

    def _import_settings_ui(self) -> None:
        """Läs in ett inställningspaket efter bekräftelse."""
        from core import settings_transfer

        path, _ = QFileDialog.getOpenFileName(
            self, "Importera inställningar", str(Path.home()), "JSON-fil (*.json)"
        )
        if not path:
            return
        try:
            meta, incoming = settings_transfer.read_package(path)
        except ValueError as exc:
            QMessageBox.warning(self, "Kunde inte läsa filen", str(exc))
            return
        current = self.settings.get_all()
        new, changed, _same = settings_transfer.diff_keys(current, incoming)
        summary = settings_transfer.summarise(meta, new, changed)
        if not new and not changed:
            QMessageBox.information(
                self, "Inget att importera",
                summary + "\n\nNuvarande inställningar är redan lika.",
            )
            return
        listing = "\n".join(f"• {key}" for key in (new + changed)[:12])
        more = len(new) + len(changed) - 12
        if more > 0:
            listing += f"\n… och {more} fler"
        answer = QMessageBox.question(
            self, "Importera inställningar?",
            f"{summary}\n\n{listing}\n\n"
            "Nuvarande inställningar säkerhetskopieras först. "
            "Adressboken påverkas inte.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        # Säkerhetskopia innan något skrivs – ett fel mitt i får inte
        # lämna en halv konfiguration.
        backup_note = ""
        try:
            backup_path = self._write_settings_backup()
            if backup_path:
                backup_note = f"\n\nSäkerhetskopia: {backup_path.name}"
        except Exception:
            log.warning("Kunde inte säkerhetskopiera inställningarna", exc_info=True)
        try:
            self.settings.update_from_dict(incoming)
            self.settings.save()
        except Exception as exc:
            log.exception("Kunde inte importera inställningar")
            QMessageBox.critical(
                self, "Importen misslyckades",
                f"Inställningarna kunde inte sparas:\n{exc}",
            )
            return
        self._status(f"📥 {len(new) + len(changed)} inställningar importerade", "success")
        QMessageBox.information(
            self, "Inställningarna importerade",
            f"{len(new)} nya och {len(changed)} ändrade inställningar lästes in."
            f"{backup_note}\n\nStarta om appen om något ser oförändrat ut.",
        )

    def _write_settings_backup(self) -> Optional[Path]:
        """Skriv en tidsstämplad kopia av nuvarande inställningar."""
        source = getattr(self.settings, "settings_path", None)
        if not source:
            return None
        source = Path(source)
        if not source.exists():
            return None
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        target = source.with_name(f"{source.stem}-innan-import-{stamp}{source.suffix}")
        target.write_bytes(source.read_bytes())
        log.info("Inställningskopia före import: %s", target.name)
        return target

    def _backup_dir_map(self) -> Dict[str, Path]:
        """Kanonisk sektion → aktuell mapp (respekterar egna sökvägar)."""
        base = self._base_dir()

        def resolve(value: object, default: str) -> Path:
            path = Path(str(value or default))
            return path if path.is_absolute() else base / path

        return {
            "adresslistor": resolve(
                self.settings.get("address_dir", "adresslistor"), "adresslistor"
            ),
            "Mallar": resolve(
                self.settings.get("template_dir", "Mallar"), "Mallar"
            ),
        }

    def _backup_sections_text(self, sections: Mapping[str, Any]) -> str:
        labels = []
        for key in ("settings", "adresslistor", "Mallar", "history"):
            if sections.get(key):
                labels.append(tr("backup.section_" + key.lower()))
        return ", ".join(labels)

    def _create_full_backup_ui(self) -> None:
        default_name = (
            "Epostofferten-sakerhetskopia-"
            + datetime.datetime.now().strftime("%Y%m%d-%H%M")
            + ".zip"
        )
        path, _ = QFileDialog.getSaveFileName(
            self,
            tr("backup.create_title"),
            str(Path.home() / default_name),
            "ZIP (*.zip)",
        )
        if not path:
            return
        if not path.lower().endswith(".zip"):
            path += ".zip"
        try:
            summary = create_full_backup(
                self._base_dir(),
                getattr(self.settings, "settings_path", None),
                Path(path),
                app_version=APP_VERSION,
                dir_sources=self._backup_dir_map(),
            )
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("backup.group"),
                tr("backup.failed", error=str(exc)),
            )
            return
        QMessageBox.information(
            self,
            tr("backup.create_title"),
            tr(
                "backup.create_done",
                path=path,
                files=summary["files"],
                sections=self._backup_sections_text(summary["sections"]) or "—",
            ),
        )
        self._status("💾 Säkerhetskopia skapad", "success")

    def _restore_full_backup_ui(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("backup.restore_title"),
            str(Path.home()),
            "ZIP (*.zip)",
        )
        if not path:
            return
        try:
            manifest = inspect_backup(Path(path))
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("backup.restore_title"),
                tr("backup.invalid", error=str(exc)),
            )
            return
        reply = QMessageBox.question(
            self,
            tr("backup.restore_title"),
            tr(
                "backup.confirm",
                created=str(manifest.get("created") or "?"),
                version=str(manifest.get("app_version") or "?"),
                sections=self._backup_sections_text(
                    manifest.get("sections") or {}
                ) or "—",
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            result = restore_full_backup(
                Path(path),
                self._base_dir(),
                getattr(self.settings, "settings_path", None),
                app_version=APP_VERSION,
                dir_targets=self._backup_dir_map(),
            )
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("backup.restore_title"),
                tr("backup.failed", error=str(exc)),
            )
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("backup.restore_title"))
        box.setText(
            tr("backup.restored", safety=str(result["safety_backup"]))
        )
        btn_restart = box.addButton(
            tr("backup.restart_now"), QMessageBox.ButtonRole.AcceptRole
        )
        box.addButton(
            tr("backup.later"), QMessageBox.ButtonRole.RejectRole
        )
        box.exec()
        if box.clickedButton() is btn_restart:
            self._restart_app()

    def _open_settings(self) -> None:
        self.select_tab("settings")

    # ────────────────────────────────────────────────────────────────
    # Mallverktyg
    # ────────────────────────────────────────────────────────────────

    def _build_template_tools_tab(self) -> QWidget:
        """(v5.4) Mall-fliken: wizard-start + klickbar mallista."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        icon = QLabel("📝")
        icon.setStyleSheet("font-size: 40pt;")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)

        heading = QLabel(tr("templates_tab.heading"))
        heading.setStyleSheet("font-size: 16pt; font-weight: bold;")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        text = QLabel(tr("templates_tab.text"))
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text.setWordWrap(True)
        layout.addWidget(text)

        btn_wizard = QPushButton(tr("templates_tab.wizard_btn"))
        btn_wizard.setProperty("cssClass", "accent")
        btn_wizard.clicked.connect(self._open_template_wizard)
        layout.addWidget(btn_wizard, alignment=Qt.AlignmentFlag.AlignCenter)

        row = QHBoxLayout()
        btn_open_dir = QPushButton(tr("templates_tab.open_folder"))
        btn_open_dir.clicked.connect(self._open_tpl_dir)
        row.addWidget(btn_open_dir)
        btn_refresh = QPushButton(tr("templates_tab.refresh"))
        btn_refresh.clicked.connect(self._refresh_template_tools_list)
        row.addWidget(btn_refresh)
        row.addStretch()
        self._tpl_tools_count = QLabel("")
        self._tpl_tools_count.setProperty("cssClass", "subtext")
        row.addWidget(self._tpl_tools_count)
        layout.addLayout(row)

        actions = QHBoxLayout()
        btn_edit_template = QPushButton(tr("templates_tab.edit_btn"))
        btn_edit_template.setProperty("cssClass", "accent")
        btn_edit_template.clicked.connect(self._edit_selected_template_tool)
        actions.addWidget(btn_edit_template)
        btn_versions = QPushButton(tr("templates_tab.versions_btn"))
        btn_versions.clicked.connect(self._show_selected_template_versions)
        actions.addWidget(btn_versions)
        access_button = QPushButton(tr("safety.templates"))
        access_button.clicked.connect(self._edit_template_access)
        actions.addWidget(access_button)
        bcc_button = QPushButton(tr("template_bcc.button"))
        bcc_button.clicked.connect(self._edit_template_bcc)
        actions.addWidget(bcc_button)
        btn_packs = QPushButton(tr("templates_tab.pack_btn"))
        btn_packs.clicked.connect(self._open_template_pack_dialog)
        actions.addWidget(btn_packs)
        actions.addStretch()
        layout.addLayout(actions)

        self._tpl_tools_list = QListWidget()
        self._tpl_tools_list.itemDoubleClicked.connect(
            self._on_template_tool_activated
        )
        layout.addWidget(self._tpl_tools_list, stretch=1)

        hint = QLabel(tr("templates_tab.use_hint"))
        hint.setProperty("cssClass", "subtext")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self._refresh_template_tools_list()
        return widget

    def _refresh_template_recipients(self):
        from core.template_recipients import linked_bcc
        combo = getattr(self, '_template_recipient_combo', None)
        if combo is None:
            return
        previous = combo.currentData()
        name = self._last_tpl.name if self._last_tpl else ''
        emails = linked_bcc(name, self.settings.get('template_recipient_rules', {}), self.settings.get('template_bcc_rules', {}))
        combo.clear()
        if emails:
            combo.addItem('Alla kopplade (' + str(len(emails)) + ')', '')
            for email in emails:
                combo.addItem(email, email)
            index = combo.findData(previous)
            if index >= 0:
                combo.setCurrentIndex(index)
        else:
            combo.addItem('Inga adresser kopplade', '')
        combo.setEnabled(bool(emails))
        self._template_recipient_add.setEnabled(bool(emails))

    def _add_template_recipient(self):
        from core.template_recipients import linked_bcc
        name = self._last_tpl.name if self._last_tpl else ''
        emails = linked_bcc(name, self.settings.get('template_recipient_rules', {}), self.settings.get('template_bcc_rules', {}))
        selected = self._template_recipient_combo.currentData()
        if selected:
            emails = [email for email in emails if email == selected]
        count = sum(self._add_recipient('to', email=email, show_warning=False,
            lang=self._contact_lang(email)) for email in emails)
        self._refresh_preview()
        self._status(f'{count} nya mottagare tillagda', 'success' if count else 'info')

    def _edit_template_recipients(self):
        from core.template_recipients import normalize_template_recipients, linked_bcc
        from ui.template_recipients import TemplateRecipientsDialog
        if not self._last_tpl:
            QMessageBox.information(self, 'Koppla adresser', 'Välj en mall först.')
            return
        name = self._last_tpl.name
        contacts = {}
        if self._contact_store is not None:
            for contact in self._contact_store.all():
                email = str(getattr(contact, 'email', '') or '').strip()
                if _looks_like_email(email):
                    contacts[email.lower()] = (email, str(getattr(contact, 'name', '') or email))
        rules = normalize_template_recipients(self.settings.get('template_recipient_rules', {}))
        dialog = TemplateRecipientsDialog(self, name, linked_bcc(name, rules, self.settings.get('template_bcc_rules', {})),
            sorted(contacts.values(), key=lambda row: (row[1].casefold(), row[0].casefold())))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        emails = dialog.emails()
        if emails:
            rules[name] = emails
        else:
            rules.pop(name, None)
        previous = self.settings.get('template_recipient_rules', {})
        old_bcc = self.settings.get('template_bcc_rules', {})
        new_bcc = dict(old_bcc)
        new_bcc.pop(name, None)
        self.settings.set('template_bcc_rules', new_bcc)
        self.settings.set('template_recipient_rules', rules)
        if not self.settings.save():
            self.settings.set('template_recipient_rules', previous)
            self.settings.set('template_bcc_rules', old_bcc)
            QMessageBox.warning(self, 'Koppla adresser', tr('safety.save_failed'))
            return
        self._refresh_preview()

    def _sync_template_bcc(self):
        """Refresh owned rows, preserving manual BCC and removing linked To exposure."""
        from core.template_recipients import linked_bcc
        if not hasattr(self, '_bcc_list') or getattr(self, '_syncing_template_bcc', False):
            return
        self._syncing_template_bcc = True
        try:
            name = self._last_tpl.name if self._last_tpl else ''
            emails = linked_bcc(name, self.settings.get('template_recipient_rules', {}),
                                self.settings.get('template_bcc_rules', {}))
            wanted = {email.casefold() for email in emails}
            role = int(Qt.ItemDataRole.UserRole) + 1
            for row in range(self._to_list.count() - 1, -1, -1):
                item = self._to_list.item(row)
                addresses = extract_email_addresses(item.text())
                if item.data(role) == 'template-bcc' and (not addresses or addresses[0].casefold() not in wanted):
                    self._to_list.takeItem(row)
            existing = {email.casefold() for email in self._list_items(self._to_list)}
            for email in emails:
                if email.casefold() in existing:
                    continue
                if self._add_recipient('to', email=email, show_warning=False, lang=self._contact_lang(email)):
                    self._to_list.item(self._to_list.count() - 1).setData(role, 'template-bcc')
        finally:
            self._syncing_template_bcc = False

    def _refresh_template_bcc_label(self):
        self._sync_template_bcc()
        self._refresh_template_recipients()
        from core.template_recipients import linked_bcc
        label = getattr(self, "_template_bcc_label", None)
        if label is None:
            return
        name = self._last_tpl.name if self._last_tpl else ""
        emails = linked_bcc(name, self.settings.get("template_recipient_rules", {}), self.settings.get("template_bcc_rules", {}))
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setText(tr("template_bcc.active", emails=", ".join(emails)) if emails else "")
        label.setVisible(bool(emails))

    def _edit_template_bcc(self):
        # A single editor avoids conflicting hidden legacy BCC defaults.
        self._edit_template_recipients()

    def _edit_template_access(self):
        names = self._template_names(all_profiles=True)
        if not names:
            return
        current = self._selected_template_tool_name()
        name, ok = QInputDialog.getItem(self, tr("safety.templates"),
            tr("safety.choose_template"), names, names.index(current) if current in names else 0, False)
        if not ok or not name:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("safety.templates") + " – " + name)
        layout = QVBoxLayout(dialog)
        unrestricted = QCheckBox(tr("safety.all_profiles"))
        rules = dict(self.settings.get("template_profile_rules", {}))
        unrestricted.setChecked(name not in rules)
        layout.addWidget(unrestricted)
        boxes = []
        for profile in self.settings.get_sender_profiles():
            box = QCheckBox(self._sender_profile_display(profile))
            box.setChecked(profile["id"] in rules.get(name, []))
            box.setEnabled(not unrestricted.isChecked())
            unrestricted.toggled.connect(lambda checked, b=box: b.setEnabled(not checked))
            boxes.append((profile["id"], box))
            layout.addWidget(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if unrestricted.isChecked():
            rules.pop(name, None)
        else:
            rules[name] = [pid for pid, box in boxes if box.isChecked()]
        previous = self.settings.get("template_profile_rules", {})
        self.settings.set("template_profile_rules", rules)
        if not self.settings.save():
            self.settings.set("template_profile_rules", previous)
            QMessageBox.warning(self, tr("safety.templates"), tr("safety.save_failed"))
            return
        self._scan_tpls()
        self._refresh_preview()

    def _refresh_template_tools_list(self) -> None:
        """Uppdatera mallistan på Mall-fliken (tål att anropas tidigt)."""
        lst = getattr(self, "_tpl_tools_list", None)
        if lst is None:
            return
        names = self._template_names()
        lst.clear()
        lst.addItems(names)
        label = getattr(self, "_tpl_tools_count", None)
        if label is not None:
            if names:
                label.setText(
                    tr(
                        "templates_tab.count",
                        count=len(names),
                        folder=str(self._templates_dir()),
                    )
                )
            else:
                label.setText(tr("templates_tab.empty"))
        if self._last_tpl is not None:
            matches = lst.findItems(
                self._last_tpl.name, Qt.MatchFlag.MatchExactly
            )
            if matches:
                lst.setCurrentItem(matches[0])

    def _on_template_tool_activated(self, item: Any) -> None:
        """Dubbelklick i mallistan → använd mallen i Skicka-fliken."""
        name = item.text() if item is not None else ""
        if not name:
            return
        self._scan_tpls()
        if hasattr(self, "_tpl_combo"):
            idx = self._tpl_index_of(name)
            if idx >= 0:
                self._tpl_combo.setCurrentIndex(idx)
        self._on_tpl_sel(name)
        self.select_tab("send")

    # ────────────────────────────────────────────────────────────────
    # Event / tema / status
    # ────────────────────────────────────────────────────────────────

    def _bind_events(self) -> None:
        # Bundna metoder (v4.6) – lambdas GC:as av weakref-bussen
        try:
            self.bus.subscribe("mail.sent", self._on_mail_sent)
            self.bus.subscribe("mail.failed", self._on_mail_failed)
            self.bus.subscribe("ui.theme_changed", self._on_theme_changed)
            self.bus.subscribe("module.disabled", self._on_module_disabled)
        except Exception:
            log.debug("Kunde inte binda EventBus-events", exc_info=True)

    def _on_mail_sent(self, data: Optional[Dict[str, Any]] = None) -> None:
        data = data or {}
        QTimer.singleShot(
            0,
            lambda: self._status(
                f"✅ '{data.get('subject', '')}' skickad!", "success"
            ),
        )

    def _on_mail_failed(self, data: Optional[Dict[str, Any]] = None) -> None:
        data = data or {}
        QTimer.singleShot(
            0,
            lambda: self._status(f"❌ {data.get('error', '')}", "error"),
        )

    def _on_theme_changed(self, data: Optional[Dict[str, Any]] = None) -> None:
        del data
        QTimer.singleShot(0, self._apply_theme)

    def _on_module_disabled(
        self, data: Optional[Dict[str, Any]] = None
    ) -> None:
        data = data or {}
        QTimer.singleShot(
            0,
            lambda: QMessageBox.warning(
                self,
                "⚠️ Modul inaktiverad",
                f"{data.get('module', '?')} inaktiverades.\n"
                f"{data.get('reason', '')}",
            ),
        )

    def _apply_theme(self) -> None:
        self._style.apply()
        if isinstance(self._att_list, AttachmentDropListWidget):
            self._att_list.set_theme_colors(self._c())
        self._refresh_tab_icons()
        self._refresh_sender_profile_combos()
        self._update_theme_button()
        self._status_reset()
        self._update_ph_status()
        self._refresh_preview()

    def _update_theme_button(self) -> None:
        btn = getattr(self, "btn_theme", None)
        if btn is None:
            return
        mode = "dark"
        try:
            mode = str(self._style.get_theme())
        except Exception:
            mode = str(
                getattr(self._style, "_mode", getattr(self._style, "_theme", "dark"))
            )
        text, tip = theme_button_caption(mode)
        btn.setText(text)
        # (#F59) Läsbart namn som följer med när temat växlar.
        try:
            btn.setAccessibleName(f"Byt tema ({text})")
            btn.setAccessibleDescription(tip)
        except Exception:
            log.debug("Kunde inte sätta läsbart namn på temaknappen", exc_info=True)
        btn.setToolTip(tip)
        try:
            from ui.vector_icons import action_icon

            icon_kind = "theme_light" if str(mode).strip().lower() == "dark" else "theme_dark"
            btn.setIcon(action_icon(icon_kind, "#FFFFFF", 18))
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)

    def _on_theme_button_clicked(self) -> None:
        """Ett klick: växla ljust ↔ mörkt (StyleEngine.toggle)."""
        try:
            self._style.toggle()
        except Exception:
            current = "dark"
            try:
                current = str(self._style.get_theme())
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)
            self._set_theme("light" if current == "dark" else "dark")
            self._update_theme_button()
            return
        self._update_theme_button()
        mode = "dark"
        try:
            mode = str(self._style.get_theme())
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        label = "Mörkt" if str(mode).lower() == "dark" else "Ljust"
        self._status(f"🎨 {label} tema", "success")

    def _set_theme(self, mode: str) -> None:
        self._style.set_theme(mode)
        self.settings.set("theme", mode)
        try:
            self._style.apply()
        except Exception:
            log.debug("style.apply() misslyckades", exc_info=True)
        self.bus.publish(
            "ui.theme_changed", {"theme": mode, "was": ""}
        )
        label = {"dark": "Mörkt", "light": "Ljust", "system": "System"}.get(
            mode, mode
        )
        self._status(f"🎨 {label} tema", "success")

    def _status(self, message: str, style: str = "info") -> None:
        now = datetime.datetime.now().strftime("%H:%M:%S")
        colors = self._c()
        bg_map = {
            "info": colors.get("accent", ""),
            "success": colors.get("success", ""),
            "warning": colors.get("warning", ""),
            "error": colors.get("error", ""),
        }
        bg = bg_map.get(style, bg_map["info"])
        self._sb.setStyleSheet(f"QStatusBar {{ background: {bg}; }}")
        self._sb_label.setText(message)
        self._sb_time.setText(now)
        if style != "info":
            self._sb_timer.start(5000)

    def _status_reset(self) -> None:
        self._sb.setStyleSheet(
            f"QStatusBar {{ background: {self._c().get('accent', '')}; }}"
        )

    # ────────────────────────────────────────────────────────────────
    # Sändning
    # ────────────────────────────────────────────────────────────────

    def _default_bcc_with_archive(
        self, profile: Optional[Mapping[str, Any]] = None
    ) -> List[str]:
        """Standard-Bcc + vald profils arkivkopia (deduplicerat)."""
        from core.template_recipients import linked_bcc
        default_bcc = list(self.settings.get("default_bcc", []) or [])
        name = self._last_tpl.name if self._last_tpl else ""
        archive_source = (
            profile.get("archive_copy_email")
            if profile is not None
            else self.settings.get("archive_copy_email", "")
        )
        archive = str(archive_source or "").strip()
        if archive and _looks_like_email(archive):
            lowered = {str(email).lower() for email in default_bcc}
            if archive.lower() not in lowered:
                default_bcc.append(archive)
        return _dedupe(default_bcc)

    def _gather_send_params(self) -> Dict[str, Any]:
        self._sync_template_bcc()
        recipients_to = _dedupe(self._list_items(self._to_list) + self._list_items(self._bcc_list))
        recipients_bcc = []
        replacements = self._get_ph()
        subject_text = self._ensure_subject_contains_model_and_reg(
            update_field=True
        )

        # (v5.4) Engelska skickas ALLTID automatiskt om någon mottagare
        # (To ELLER Bcc) är märkt EN – ingen global knapp längre
        to_lang = {**self._list_langs(self._bcc_list), **self._list_langs(self._to_list)}
        bcc_lang = {}
        has_en_recipient = (
            any(value == "en" for value in to_lang.values())
            or any(value == "en" for value in bcc_lang.values())
        )
        include_english = has_en_recipient

        # VIN är EN-only: skickas inte alls utan EN-mottagare
        if not has_en_recipient:
            replacements = {
                key: value
                for key, value in replacements.items()
                if str(key).lower() not in EN_ONLY_PLACEHOLDERS
            }

        sender_profile = self._selected_sender_profile(
            getattr(self, "_send_profile_combo", None)
        )

        return {
            "recipients_to": recipients_to,
            "recipients_bcc": recipients_bcc,
            # (v5.2) Språk per mottagare – SV får svensk, EN får engelsk
            "recipients_to_lang": to_lang,
            "recipients_bcc_lang": bcc_lang,
            "subject": subject_text,
            "body_plain": self._editor.toPlainText(),
            "template_path": str(self._last_tpl) if self._last_tpl else "",
            "template_name": self._tpl_combo.currentText() or "ingen",
            "replacements": replacements,
            "include_english": include_english,
            "language": "both" if include_english else "sv",
            "free_text": self._free_edit.toPlainText().strip(),
            "attachments": list(self._attachments),
            "sender_profile": sender_profile,
            "sender_profile_id": str(sender_profile.get("id") or ""),
            "sender_profile_name": str(sender_profile.get("name") or ""),
            "sender_email": str(sender_profile.get("sender_email") or ""),
            "sender_name": str(sender_profile.get("sender_name") or ""),
            "own_email": str(sender_profile.get("own_email") or ""),
            "default_bcc": [email for email in self._default_bcc_with_archive(sender_profile)
                            if email.casefold() not in {x.casefold() for x in recipients_to}],
            "test_mode": False,
            "test_recipient": "",
            # v5.0 – standardvärde för kvittocheckboxen i sänddialogen
            "request_receipts": bool(
                self.settings.get("request_receipts", False)
            ),
            "no_vin": self._is_no_vin_checked(),
            "placeholders_missing": [
                key
                for key, value in replacements.items()
                if not value.strip()
                and not (str(key).lower() == "vin" and self._is_no_vin_checked())
            ],
            "warnings": [],
        }

    @staticmethod
    def _format_bytes(num_bytes: int) -> str:
        size = float(max(0, int(num_bytes or 0)))
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024 or unit == "GB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} GB"

    def _preflight_report(self, params: Dict[str, Any]) -> Any:
        report = build_send_preflight(
            params,
            bcc_batch_size=self.settings.get("bcc_batch_size", 0),
            skip_invalid_recipients=bool(
                self.settings.get("skip_invalid_recipients", True)
            ),
        )
        from core.send_safety import template_allowed, content_fingerprint, recent_duplicates, registration_history_matches, registration_number
        name = Path(str(params.get("template_path") or "")).name
        if not template_allowed(name, params.get("sender_profile_id", ""), self.settings.get("template_profile_rules", {})):
            report.blockers.append(("profile_template", {}))
        fingerprint = content_fingerprint(params)
        params["content_fingerprint"] = fingerprint
        report.warnings = [issue for issue in report.warnings if issue[0] != "bcc_no_batch"]
        params["delivered_recipients"] = report.to_final + report.bcc_final
        history = self._load_history()
        matches = registration_history_matches(params, history)
        if matches:
            report.warnings.append(("registration_duplicate", {"reg": registration_number(params), "count": len(matches)}))
        duplicates = recent_duplicates(fingerprint, params["delivered_recipients"], history)
        if duplicates and not params.get("test_mode"):
            report.warnings.append(("recent_duplicate", {"emails": duplicates}))
        profile = params.get("sender_profile") or {}
        server = str(profile.get("smtp_server", "")).lower()
        if server.endswith("websupport.se"):
            if (not profile.get("use_ssl") and (report.smtp_port != 587 or self.settings.get("disable_tls", False))) or (profile.get("use_ssl") and report.smtp_port != 465):
                report.warnings.append(("websupport_tls", {}))
            sender = str(profile.get("sender_email", "")).lower()
            if sender != str(profile.get("username", "")).lower():
                report.warnings.append(("websupport_sender", {}))
            report.warnings.append(("websupport_dns", {}))
        return report

    @staticmethod
    def _format_preflight_issue(issue: Any) -> str:
        try:
            code, values = issue
            values = dict(values or {})
        except Exception:
            return str(issue)
        joined = {}
        for key, value in values.items():
            if isinstance(value, (list, tuple)):
                joined[key] = ", ".join(str(item) for item in value)
            else:
                joined[key] = value
        key_map = {
            "profile_template": "safety.forbidden",
            "recent_duplicate": "safety.duplicate",
            "registration_duplicate": "safety.registration_duplicate",
            "websupport_tls": "safety.tls",
            "websupport_sender": "safety.sender",
            "websupport_dns": "safety.dns",
            "no_recipients": "send.issue.no_recipients",
            "missing_smtp_server": "send.issue.missing_smtp_server",
            "invalid_smtp_port": "send.issue.invalid_smtp_port",
            "invalid_sender": "send.issue.invalid_sender",
            "missing_template": "send.issue.missing_template",
            "invalid_recipients": "send.issue.invalid_recipients",
            "missing_attachments": "send.issue.missing_attachments",
            "overlap": "send.issue.overlap",
            "invalid_recipients_skipped": "send.issue.invalid_recipients_skipped",
            "missing_subject": "send.issue.missing_subject",
            "missing_placeholders": "send.issue.missing_placeholders",
            "many_recipients": "send.issue.many_recipients",
            "bcc_no_batch": "send.issue.bcc_no_batch",
            "missing_username": "send.issue.missing_username",
            "missing_password": "send.issue.missing_password",
            "sender_username_domain_mismatch": "send.issue.domain_mismatch",
        }
        # Core-rapporten använder "keys"/"files"; i18n-texterna likaså.
        return tr(key_map.get(str(code), "send.issue.missing_subject"), **joined)

    def _format_preflight_text(self, report: Any) -> str:
        lines = [
            tr(
                "send.preflight.sender",
                name=str(getattr(report, "profile_name", "") or "Standard"),
                email=str(getattr(report, "sender_email", "") or "–"),
            ),
            tr(
                "send.preflight.smtp",
                server=str(getattr(report, "smtp_server", "") or "–"),
                port=int(getattr(report, "smtp_port", 0) or 0),
            ),
            tr(
                "send.preflight.recipients",
                total=int(getattr(report, "total", 0) or 0),
                to=len(getattr(report, "to_final", []) or []),
                bcc=len(getattr(report, "bcc_final", []) or []),
            ),
            tr(
                "send.preflight.languages",
                sv=int(getattr(report, "sv_count", 0) or 0),
                en=int(getattr(report, "en_count", 0) or 0),
            ),
            tr(
                "send.preflight.attachments",
                count=int(getattr(report, "attachment_count", 0) or 0),
                size=self._format_bytes(
                    int(getattr(report, "attachment_bytes", 0) or 0)
                ),
            ),
        ]
        blockers = list(getattr(report, "blockers", []) or [])
        warnings = list(getattr(report, "warnings", []) or [])
        lines.append("")
        if blockers:
            lines.append(tr("send.preflight.blockers"))
            lines.extend(
                f"• {self._format_preflight_issue(issue)}"
                for issue in blockers
            )
        else:
            lines.append(tr("send.preflight.no_blockers"))
        if warnings:
            lines.append("")
            lines.append(tr("send.preflight.warnings"))
            lines.extend(
                f"• {self._format_preflight_issue(issue)}"
                for issue in warnings
            )
        return "\n".join(lines)

    def _show_preflight_only(self) -> None:
        params = self._gather_send_params()
        report = self._preflight_report(params)
        text = self._format_preflight_text(report)
        if getattr(report, "blockers", None):
            QMessageBox.warning(
                self, tr("send.preflight_title"), text
            )
        else:
            QMessageBox.information(
                self, tr("send.preflight_title"), text
            )

    def _make_test_params(
        self, params: Dict[str, Any], test_recipient: str
    ) -> Dict[str, Any]:
        """Bygg säkra testparametrar: bara testadressen får mailet."""
        test_email = str(test_recipient or "").strip().lower()
        test_lang = "sv"
        store = getattr(self, "_contact_store", None)
        contact = None
        if store is not None:
            try:
                contact = store.get(test_email)
            except Exception:
                contact = None
        if contact is not None:
            test_lang = self._contact_lang(test_email)
        else:
            combo = getattr(self, "_new_lang_combo", None)
            if combo is not None:
                try:
                    test_lang = (
                        "en" if str(combo.currentData() or "sv") == "en" else "sv"
                    )
                except Exception:
                    test_lang = "sv"

        test_params = dict(params)
        replacements = dict(params.get("replacements") or {})
        if test_lang != "en":
            replacements = {
                key: value
                for key, value in replacements.items()
                if str(key).lower() not in EN_ONLY_PLACEHOLDERS
            }
        free_text = str(params.get("free_text") or "").strip()
        banner = tr("send.test_banner")
        test_params.update(
            {
                "recipients_to": [test_email],
                "recipients_bcc": [],
                "recipients_to_lang": {test_email: test_lang},
                "recipients_bcc_lang": {},
                "include_english": test_lang == "en",
                "language": test_lang,
                "replacements": replacements,
                "default_bcc": [],
                "request_receipts": False,
                "test_mode": True,
                "test_recipient": test_email,
                "test_language": test_lang,
                "free_text": banner + (f"\n\n{free_text}" if free_text else ""),
            }
        )
        return test_params

    def _send_test_mail(self) -> None:
        if getattr(self, "_send_busy", False):
            self._status("⏳ En sändning förbereds eller pågår redan…", "warning")
            return
        if self._worker is not None and self._worker.isRunning():
            self._status("⏳ En sändning pågår redan…", "warning")
            return
        profile = self._selected_sender_profile(
            getattr(self, "_send_profile_combo", None)
        )
        default_test = str(
            profile.get("own_email")
            or profile.get("sender_email")
            or self.settings.get("own_email", "")
            or self.settings.get("sender_email", "")
            or ""
        ).strip()
        address, ok = QInputDialog.getText(
            self,
            tr("send.test_title"),
            tr("send.test_prompt"),
            text=default_test,
        )
        if not ok:
            return
        address = str(address or "").strip().lower()
        if not _looks_like_email(address):
            QMessageBox.warning(
                self, tr("send.test_title"), tr("send.test_invalid")
            )
            return
        self._send(test_recipient=address)

    def _set_send_buttons_enabled(self, enabled: bool) -> None:
        for attr in ("btn_send", "_btn_send_step", "_btn_test_send"):
            button = getattr(self, attr, None)
            if button is not None:
                try:
                    labels = self._send_button_labels
                    if enabled:
                        if attr in labels:
                            button.setText(labels.pop(attr))
                    else:
                        labels.setdefault(attr, button.text())
                        button.setText("⏳ Förbereder / skickar…")
                    button.setEnabled(bool(enabled))
                except Exception:
                    log.debug("undantag ignorerat", exc_info=True)

    def _release_send_lock(self) -> None:
        worker = self._worker
        if worker is not None and worker.isRunning():
            QTimer.singleShot(100, self._release_send_lock)
            return
        self._send_busy = False
        self._set_send_buttons_enabled(True)

    # ────────────────────────────────────────────────────────────────
    # Massutskick i etapper enligt webhotellets gräns (#F64)
    # ────────────────────────────────────────────────────────────────

    def _mass_limits_for(self, profile: Any = None) -> QuotaLimits:
        """Webhotellets gräns för vald profil (0 = ingen gräns)."""
        if profile is None:
            profile = self._selected_sender_profile(
                getattr(self, "_send_profile_combo", None)
            )
        return limits_from_profile(profile)

    def _mass_queue(self) -> MassMailQueue:
        return MassMailQueue(mass_queue_path(self._base_dir()))

    def _mass_save(self) -> None:
        job = getattr(self, "_mass_job", None)
        if job is None:
            return
        if not self._mass_queue().save(job):
            log.warning("Kunde inte spara massutskickskön")

    @staticmethod
    def _mass_format_time(stamp: Any) -> str:
        """Klockslag (eller datum + klockslag om det inte är idag)."""
        try:
            moment = float(stamp)
        except (TypeError, ValueError):
            return "–"
        if moment <= 0:
            return "–"
        local = time.localtime(moment)
        if local[:3] == time.localtime()[:3]:
            return time.strftime("%H:%M", local)
        return time.strftime("%Y-%m-%d %H:%M", local)

    def _mass_plan_summary(self, plans: Any, limits: QuotaLimits, now: float) -> str:
        """Texten som förklarar hur utskicket delas upp."""
        plans = list(plans or [])
        if not plans:
            return ""
        total = sum(plan.count for plan in plans)
        if not limits.active():
            return (
                f"⏱️ Ingen utskottsgräns för profilen – alla {total} mottagare "
                "skickas på en gång. Fyll i gränsen i profilen om webhotellet "
                "sätter ett tak."
            )
        if len(plans) == 1 and plans[0].start_at <= now + 1:
            return (
                f"⏱️ Gräns {limits.describe()} – {total} mottagare ryms inom "
                "kvoten och skickas på en gång."
            )
        if len(plans) == 1:
            return (
                f"⏱️ Gräns {limits.describe()} – kvoten är redan använd. "
                f"{total} mottagare skickas {self._mass_format_time(plans[0].start_at)}."
            )
        parts = []
        for index, plan in enumerate(plans, start=1):
            when = "nu" if index == 1 else f"kl {self._mass_format_time(plan.start_at)}"
            parts.append(f"{plan.count} {when}")
        return (
            f"⏱️ Gräns {limits.describe()} – {total} mottagare delas i "
            f"{len(plans)} etapper: " + " + ".join(parts)
            + f" (minst {limits.delay_minutes} min mellan etapperna)."
        )

    def _update_mass_plan_hint(self, total: Optional[int] = None) -> None:
        """Uppdatera etapplanen i steg ④ (och köpanelen)."""
        label = getattr(self, "_mass_plan_label", None)
        if label is None:
            return
        try:
            if total is None:
                total = self._to_list.count() + self._bcc_list.count()
            profile = self._selected_sender_profile(
                getattr(self, "_send_profile_combo", None)
            )
            limits = self._mass_limits_for(profile)
            now = time.time()
            plans = plan_batches(int(total or 0), limits, self._mass_times(), now)
            label.setText(self._mass_plan_summary(plans, limits, now))
        except Exception:
            log.debug("Kunde inte räkna etapplanen", exc_info=True)
            label.setText("")
        self._update_mass_panel()

    def _mass_times(self) -> List[float]:
        job = getattr(self, "_mass_job", None)
        return list(job.send_times) if job is not None else []

    def _update_mass_panel(self) -> None:
        """Visa köstatus: hur många som är kvar och när nästa etapp går."""
        label = getattr(self, "_mass_state_label", None)
        if label is None:
            return
        job = getattr(self, "_mass_job", None)
        buttons = getattr(self, "_mass_buttons_widget", None)
        if job is None:
            label.setText("")
            if buttons is not None:
                buttons.setVisible(False)
            return
        parts = [f"📨 Massutskick: {job.progress_text()}"]
        if job.failed_count():
            parts.append(f"{job.failed_count()} misslyckade")
        if job.paused:
            parts.append("⏸️ pausad")
        else:
            due = job.next_due()
            if due:
                parts.append(f"nästa etapp {self._mass_format_time(due)}")
        label.setText(" · ".join(parts))
        if buttons is not None:
            buttons.setVisible(True)
        pause = getattr(self, "_btn_mass_pause", None)
        if pause is not None:
            pause.blockSignals(True)
            pause.setChecked(bool(job.paused))
            pause.setText("▶️ Fortsätt kön" if job.paused else "⏸️ Pausa kön")
            pause.blockSignals(False)

    def _mass_profile(self, job: MassMailJob) -> Dict[str, Any]:
        """Färsk profil (inkl. lösenord) för jobbets avsändare."""
        try:
            profiles = self.settings.get_sender_profiles()
        except Exception:
            log.debug("Kunde inte läsa avsändarprofiler", exc_info=True)
            profiles = []
        for profile in profiles or []:
            if str(profile.get("id")) == str(job.profile_id or ""):
                return dict(profile)
        try:
            return dict(self.settings.get_active_sender_profile() or {})
        except Exception:
            log.debug("Kunde inte läsa aktiv profil", exc_info=True)
            return {}

    def _mass_start(self, params: Dict[str, Any], limits: QuotaLimits) -> bool:
        """Skapa kön och skicka första etappen."""
        job = job_from_params(params, limits)
        if job is None:
            self._status("Inga mottagare att köa", "error")
            return False
        self._mass_job = job
        self._mass_save()
        log.info(
            "Massutskick startat: %d mottagare, gräns %s, %d etapper",
            job.total_count(),
            limits.describe(),
            len(plan_batches(job.total_count(), limits, (), job.created_at)),
        )
        self._update_mass_panel()
        return self._mass_send_next()

    def _mass_send_next(self, *, manual: bool = False) -> bool:
        """Skicka nästa etapp om kvoten tillåter det."""
        job = getattr(self, "_mass_job", None)
        if job is None:
            return False
        if self._worker is not None and self._worker.isRunning():
            self._status("⏳ En sändning pågår redan…", "warning")
            return False
        now = time.time()
        if manual:
            pending = job.pending()
            size = job.limits().hourly if job.limits().hourly > 0 else len(pending)
            batch = pending[: max(1, int(size))]
        else:
            batch, _following = job.next_batch(now)
        if not batch:
            if job.paused:
                self._status("⏸️ Massutskicket är pausat – tryck Fortsätt kön", "info")
            elif job.done():
                self._mass_finish()
            else:
                self._status(
                    "⏳ Väntar på att kvoten fylls på – nästa etapp "
                    f"{self._mass_format_time(job.next_due(now))}",
                    "info",
                )
            self._update_mass_panel()
            return False
        if manual:
            due = job.next_due(now)
            if due > now + 2:
                limits = job.limits()
                reply = QMessageBox.question(
                    self,
                    "Skicka utanför kvoten?",
                    f"Webhotellets gräns är {limits.describe()}.\n\n"
                    f"Nästa etapp får skickas {self._mass_format_time(due)}. "
                    "Om du skickar nu kan servern neka eller stänga av kontot "
                    "tillfälligt.\n\nFortsätt ändå?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return False
        params = batch_params(job, self._mass_profile(job), batch)
        self._mass_batch_emails = list(batch)
        self._mass_sending = True
        self._send_busy = True
        self._set_send_buttons_enabled(False)
        self._worker = SendWorker(self.settings, params)
        self._worker.progress.connect(
            lambda cur, tot, msg: self._status(f"📨 {msg} ({cur}/{tot})", "warning")
        )
        self._worker.finished.connect(self._send_done)
        self._worker.error.connect(self._send_err)
        self._worker.start()
        self._status(
            f"📨 Skickar etapp: {len(batch)} mejl "
            f"({job.sent_count()}/{job.total_count()} klara sedan tidigare)…",
            "warning",
        )
        return True

    def _mass_batch_finished(self, result: SendResult) -> bool:
        """Bokför en etapp. Returnerar True om kön tog hand om resultatet."""
        job = getattr(self, "_mass_job", None)
        if job is None:
            return False
        emails = list(getattr(self, "_mass_batch_emails", []) or [])
        self._mass_batch_emails = []
        if bool(getattr(result, "success", False)):
            job.mark_sent(emails)
            self._mass_save()
            self._update_mass_panel()
            if job.done():
                self._mass_finish()
            else:
                self._status(
                    f"✅ Etapp skickad – {job.progress_text()}, nästa "
                    f"{self._mass_format_time(job.next_due())}",
                    "success",
                )
            return True
        errors = list(getattr(result, "errors", []) or [])
        self._mass_batch_failed(errors[0] if errors else "okänt fel")
        return True

    def _mass_batch_failed(self, message: str) -> None:
        """Ett fel pausar kön – inget skickas vidare förrän användaren valt."""
        job = getattr(self, "_mass_job", None)
        emails = list(getattr(self, "_mass_batch_emails", []) or [])
        self._mass_batch_emails = []
        if job is None:
            return
        job.mark_failed(emails, message)
        job.paused = True
        self._mass_save()
        self._update_mass_panel()
        log.error("Massutskicket pausat efter fel: %s", message)
        self._status(
            f"⚠️ Etappen misslyckades – kön är pausad ({job.pending_count()} kvar)",
            "error",
        )
        QMessageBox.warning(
            self,
            "Massutskicket pausades",
            "Etappen kunde inte skickas:\n\n"
            f"{message}\n\n"
            f"{job.pending_count()} mottagare är kvar i kön. Åtgärda felet och "
            "tryck Fortsätt kön – inget skickas vidare automatiskt.",
        )

    def _mass_finish(self) -> None:
        """Alla etapper klara – städa bort kön."""
        job = getattr(self, "_mass_job", None)
        sent = job.sent_count() if job is not None else 0
        failed = job.failed_count() if job is not None else 0
        total = job.total_count() if job is not None else 0
        self._mass_job = None
        self._mass_batch_emails = []
        self._mass_queue().clear()
        self._update_mass_panel()
        self._update_mass_plan_hint()
        log.info("Massutskicket klart: %d av %d skickade, %d misslyckade", sent, total, failed)
        self._status(f"✅ Massutskicket klart – {sent} av {total} mottagare", "success")
        QMessageBox.information(
            self,
            "✅ Massutskick klart",
            f"Alla etapper är skickade.\n\nMottagare: {total}\n"
            f"Skickade: {sent}\nMisslyckade: {failed}",
        )

    def _mass_mail_tick(self) -> None:
        """Körs var 30:e sekund: skicka nästa etapp när kvoten tillåter."""
        try:
            job = getattr(self, "_mass_job", None)
            if job is None or self._mass_sending or job.paused:
                return
            if getattr(self, "_send_busy", False):
                return
            if self._worker is not None and self._worker.isRunning():
                return
            if job.done():
                self._mass_finish()
                return
            due = job.next_due()
            if due and time.time() + 0.5 >= due:
                self._mass_send_next()
            else:
                self._update_mass_panel()
        except Exception:
            log.debug("Massutskickets tidskontroll misslyckades", exc_info=True)

    def _on_mass_send_now(self) -> None:
        """Knappen 'Skicka nästa etapp nu' – frågar om gränsen överskrids."""
        job = getattr(self, "_mass_job", None)
        if job is None:
            self._status("Ingen massutskickskö är aktiv", "info")
            return
        if job.paused:
            job.paused = False
            self._mass_save()
            self._update_mass_panel()
        self._mass_send_next(manual=True)

    def _on_mass_pause_toggled(self, checked: bool) -> None:
        job = getattr(self, "_mass_job", None)
        if job is None:
            return
        job.paused = bool(checked)
        self._mass_save()
        self._update_mass_panel()
        if job.paused:
            self._status(
                f"⏸️ Kön pausad – {job.pending_count()} mottagare väntar", "info"
            )
        else:
            self._status(
                "▶️ Kön fortsätter – nästa etapp "
                f"{self._mass_format_time(job.next_due())}",
                "info",
            )
            self._mass_mail_tick()

    def _on_mass_clear_queue(self) -> None:
        job = getattr(self, "_mass_job", None)
        if job is None:
            return
        reply = QMessageBox.question(
            self,
            "Ta bort kön?",
            f"{job.pending_count()} mottagare i kön skickas då aldrig.\n\n"
            "De som redan fått mejlet påverkas inte. Ta bort kön?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._mass_job = None
        self._mass_queue().clear()
        self._update_mass_panel()
        self._status("🗑️ Massutskickskön är borttagen", "info")

    def _mass_resume_on_start(self) -> None:
        """Fortsätt en kö som blev kvar när appen stängdes."""
        try:
            job = self._mass_queue().load()
        except Exception:
            log.debug("Kunde inte läsa massutskickskön vid start", exc_info=True)
            job = None
        if job is None:
            return
        self._mass_job = job
        self._update_mass_panel()
        if job.done():
            self._mass_finish()
            return
        if job.paused:
            self._status(
                f"📨 Massutskick pausat – {job.pending_count()} mottagare kvar i kön",
                "info",
            )
            return
        log.info(
            "Massutskick återupptas: %d kvar av %d",
            job.pending_count(), job.total_count(),
        )
        self._status(
            f"📨 Massutskick återupptas – {job.pending_count()} av "
            f"{job.total_count()} mottagare kvar",
            "info",
        )
        self._mass_mail_tick()

    def _send(self, test_recipient: Optional[str] = None) -> None:
        # Lock before preflight and nested modal event loops, not just SMTP.
        if getattr(self, "_send_busy", False):
            self._status("⏳ En sändning förbereds eller pågår redan…", "warning")
            return
        if self._worker is not None and self._worker.isRunning():
            self._status("⏳ En sändning pågår redan…", "warning")
            return
        self._send_busy = True
        self._set_send_buttons_enabled(False)
        self._status("⏳ Förbereder sändning…", "info")
        started = False
        try:
            started = bool(self._begin_send(test_recipient))
        except Exception as exc:
            log.exception("Kunde inte starta sändningen")
            self._send_err(str(exc))
        finally:
            if not started:
                self._release_send_lock()

    def _begin_send(self, test_recipient: Optional[str] = None) -> bool:
        if getattr(self, "_draft_pending", False):
            # Ett osparat/oprövat utkast får inte blockera sändningen: frågan
            # har redan ställts (eller ställs vid nästa synliga tillfälle).
            self._draft_pending = False
        if getattr(self, "_update_install_active", False):
            self._status(tr("update.checking"), "warning")
            return False
        if not isinstance(test_recipient, str) or not test_recipient.strip():
            test_recipient = None
        if self._worker is not None and self._worker.isRunning():
            self._status("⏳ En sändning pågår redan…", "warning")
            return False

        params = self._gather_send_params()
        if test_recipient:
            params = self._make_test_params(params, test_recipient)

        if not test_recipient:
            from core.compose_helpers import duplicate_recipients
            duplicates = duplicate_recipients({"Till": self._list_items(self._to_list),
                "Hemlig kopia": self._list_items(self._bcc_list),
                "Standard/arkiv-Bcc": [email for email in params.get("default_bcc", [])
                    if email.casefold() not in {value.casefold() for value in self._list_items(self._bcc_list) + self._list_items(self._to_list)}]})
            if duplicates:
                details = "\n".join(f"{email}: {', '.join(labels)}" for email, labels in duplicates.items())
                QMessageBox.warning(self, "Dubbla mottagare",
                    "Samma adress finns flera gånger. Ta bort överlappningen innan du skickar:\n" + details)
                return False

        report = self._preflight_report(params)
        params["preflight_text"] = self._format_preflight_text(report)
        params["warnings"] = [
            self._format_preflight_issue(issue)
            for issue in (
                list(getattr(report, "blockers", []) or [])
                + list(getattr(report, "warnings", []) or [])
            )
        ]

        recipients_to = params["recipients_to"]
        recipients_bcc = params["recipients_bcc"]
        total = int(getattr(report, "total", 0) or 0)

        if total == 0:
            QMessageBox.warning(
                self,
                "Inga mottagare",
                "Lägg till minst en mottagare i steg ③.",
            )
            self.select_tab("send")
            return False

        invalid = [
            email
            for email in recipients_to + recipients_bcc
            if not _looks_like_email(email)
        ]
        if invalid:
            QMessageBox.warning(
                self,
                "Ogiltiga mottagare",
                "Kontrollera:\n" + "\n".join(invalid[:10]),
            )
            return False

        if vin_required_missing(
            params.get("replacements") or {},
            bool(params.get("include_english")),
            bool(params.get("no_vin", False)),
        ):
            QMessageBox.warning(
                self,
                "VIN saknas",
                "VIN-nummer är obligatoriskt när det finns en "
                "engelsk mottagare [EN], om du inte markerat 'Har ej VIN'.\n\n"
                "Fyll i fältet 🔢 VIN (obligatoriskt för EN) eller kryssa i "
                "'Har ej VIN' i steg ①.",
            )
            self.select_tab("send")
            return False

        if getattr(report, "blockers", None):
            QMessageBox.warning(
                self,
                tr("send.preflight.blocked_title"),
                str(params.get("preflight_text") or ""),
            )
            self._status("⛔ Förhandskontrollen stoppar sändningen", "error")
            return False

        duplicates = [issue for issue in report.warnings if issue[0] in ("recent_duplicate", "registration_duplicate")]
        if duplicates and QMessageBox.question(self, tr("safety.duplicate_title"),
                "\n\n".join(self._format_preflight_issue(issue) for issue in duplicates),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return False
        if not self._confirm_send(params, total):
            self._status("❌ Sändning avbruten")
            return False

        # (#F64) Webhotellets gräns: hellre dela upp utskicket än att skicka
        # allt på en gång och bli avstängd av servern.
        limits = self._mass_limits_for(params.get("sender_profile"))
        if limits.active():
            existing = getattr(self, "_mass_job", None)
            if existing is not None and existing.done():
                self._mass_finish()
                existing = None
            if existing is not None:
                # Två köer samtidigt skulle skriva över varandra.
                QMessageBox.warning(
                    self,
                    "Ett massutskick pågår",
                    f"Det finns redan ett massutskick med "
                    f"{existing.pending_count()} mottagare kvar i kön.\n\n"
                    "Låt kön gå klart, eller ta bort den i steg ④, innan du "
                    "startar ett nytt massutskick.",
                )
                return False
            now = time.time()
            # Kvoten räknas i mejl: varje mottagare får ett eget, så antalet
            # meddelanden är antalet adresser (egen To/arkivkopia räknas inte).
            message_count = len(recipients_to) + len(recipients_bcc)
            plans = plan_batches(message_count, limits, self._mass_times(), now)
            # Fler än en etapp, eller en första etapp som ligger framåt i tiden
            # (kvoten är redan använd) → kön tar över i stället för att skicka.
            if len(plans) > 1 or (plans and plans[0].start_at > now + 1):
                reply = QMessageBox.question(
                    self,
                    "Dela upp utskicket?",
                    self._mass_plan_summary(plans, limits, now)
                    + "\n\nKön sparas och fortsätter även om appen stängs.\n\n"
                    "Skicka första etappen nu?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    self._status("❌ Sändning avbruten", "info")
                    return False
                self._last_send_params = dict(params)
                self._set_send_buttons_enabled(False)
                # False = kön väntar på att kvoten fylls på; låset släpps så
                # att användaren kan fortsätta arbeta medan kön vilar.
                return bool(self._mass_start(params, limits))

        self._last_send_params = dict(params)
        self._set_send_buttons_enabled(False)
        self._status("⏳ Skickar…", "warning")

        if self._tray_ref is not None and hasattr(
            self._tray_ref, "update_icon"
        ):
            self._tray_ref.update_icon("sending")

        self._worker = SendWorker(self.settings, params)
        self._worker.progress.connect(
            lambda cur, tot, msg: self._status(
                f"📤 {msg} ({cur}/{tot})", "warning"
            )
        )
        self._worker.finished.connect(self._send_done)
        self._worker.error.connect(self._send_err)
        self._worker.start()
        return True

    def _confirm_send(self, params: Dict[str, Any], total: int) -> bool:
        if SendConfirmDialog is not None:
            try:
                dialog = SendConfirmDialog(
                    self, params, self._style
                )  # type: ignore[misc]
                action = dialog.show()
                if action == "preview":
                    self.select_tab("preview")
                    return False
                if action == "send":
                    # v5.0 – hämta dialogens val (kvittocheckboxen)
                    try:
                        params.update(dialog.result_params())
                    except Exception:
                        log.debug(
                            "result_params() saknas – behåller standard",
                            exc_info=True,
                        )
                    return True
                return False
            except Exception:
                log.warning(
                    "SendConfirmDialog kunde inte användas, "
                    "fallback till QMessageBox",
                    exc_info=True,
                )

        image_count = sum(1 for path in self._attachments if _is_image(path))
        file_count = len(self._attachments) - image_count
        reply = QMessageBox.question(
            self,
            "📤 Bekräfta sändning",
            f"Skicka e-post nu?\n\n"
            f"Till: {len(params['recipients_to'])}\n"
            "Varje mottagare får ett eget mejl, utan kopiefält.\n"
            f"Standardmottagare: {', '.join(params.get('default_bcc', [])) or '–'}\n"
            f"Totalt: {total}\n\n"
            f"Ämne: {params['subject'] or '(tomt)'}\n"
            f"Mall: {params['template_name']}\n"
            f"Bilagor: {len(self._attachments)} st"
            + (
                f" ({image_count} bilder, {file_count} övriga filer)"
                if self._attachments
                else ""
            )
            + (
                "\nFritext: Ja (placeras ovan signaturen)"
                if params.get("free_text")
                else "\nFritext: Nej"
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return reply == QMessageBox.StandardButton.Yes

    @pyqtSlot(object)
    def _send_done(self, result: SendResult) -> None:
        try:
            self._handle_send_done(result)
        finally:
            self._release_send_lock()

    def _handle_send_done(self, result: SendResult) -> None:
        # (#F64) En etapp i massutskicket bokförs i kön i stället för att
        # tömma formuläret och påstå att allt är klart.
        if getattr(self, "_mass_sending", False):
            self._mass_sending = False
            if self._mass_batch_finished(result):
                return
        success = bool(getattr(result, "success", False))

        if self._tray_ref is not None and hasattr(
            self._tray_ref, "update_icon"
        ):
            self._tray_ref.update_icon(
                "success" if success else "error"
            )

        if success:
            total = int(getattr(result, "total_recipients", 0) or 0)
            if bool(self._last_send_params.get("test_mode")):
                test_email = str(
                    self._last_send_params.get("test_recipient") or ""
                )
                self._status(
                    f"🧪 Testmail skickat till {test_email}", "success"
                )
                QMessageBox.information(
                    self,
                    tr("send.test_done_title"),
                    tr("send.test_done_text", email=test_email),
                )
                return
            self._status(f"✅ Skickat till {total} mottagare!", "success")
            self.bus.publish(
                "mail.sent",
                {
                    "subject": getattr(result, "subject", ""),
                    "count": total,
                },
            )
            self._append_send_history(result)
            self._save_recent_recipients()
            # Rensa ALLA fält INNAN dialogen visas (v4.9) – när
            # användaren stänger "✅ Klart" är formuläret redan tomt.
            if self.settings.get("clear_form_after_send", True):
                self._reset_form_after_send()
                self.bus.publish("ui.form_reset", {"source": "send_success"})
            try:
                self._discard_sent_draft()
            except Exception:
                log.exception("Kunde inte rensa skickat utkast")
            QMessageBox.information(
                self,
                "✅ Klart",
                f"E-post skickad!\nMottagare: {total}\n"
                f"Tid: {getattr(result, 'elapsed_seconds', 0):.1f}s",
            )
        else:
            errors = list(getattr(result, "errors", []) or [])
            message = errors[0] if errors else "Okänt fel"
            self._status("❌ Misslyckades", "error")
            self.bus.publish("mail.failed", {"error": message})
            QMessageBox.critical(
                self,
                "Sändningsfel",
                "\n".join(errors) if errors else "Okänt fel",
            )

    @pyqtSlot(str)
    def _send_err(self, message: str) -> None:
        try:
            self._handle_send_err(message)
        finally:
            self._release_send_lock()

    def _handle_send_err(self, message: str) -> None:
        # (#F64) Ett fel i en etapp pausar kön – inget skickas vidare i tysthet.
        if getattr(self, "_mass_sending", False):
            self._mass_sending = False
            self._mass_batch_failed(message)
            return
        if self._tray_ref is not None and hasattr(
            self._tray_ref, "update_icon"
        ):
            self._tray_ref.update_icon("error")
        self._status("❌ Kritiskt fel", "error")
        self.bus.publish("mail.failed", {"error": message})
        QMessageBox.critical(self, "Kritiskt fel", message)

    def _save_recent_recipients(self) -> None:
        if not self.settings.get("save_last_recipients", True):
            return
        add_recent = getattr(self.settings, "add_recent_recipient", None)
        if not callable(add_recent):
            return
        for email in (
            self._list_items(self._to_list) + self._list_items(self._bcc_list)
        ):
            try:
                add_recent(email, "")
            except Exception:
                log.debug(
                    "Kunde inte spara senaste mottagare: %s",
                    email, exc_info=True,
                )

    def _reset_form_after_send(self) -> None:
        """Rensa ALLA fält efter lyckad sändning (formulärrensning).

        v4.7: tömmer även ämnesraden och visar tydlig status i fönstret.
        Mallval + malltext behålls (spec) – allt inmatat töms.
        """
        self.settings.set("replacements_values", {})
        self.settings.set("no_vin_checked", False)
        if self._no_vin_cb is not None:
            try:
                self._no_vin_cb.blockSignals(True)
                self._no_vin_cb.setChecked(False)
            finally:
                self._no_vin_cb.blockSignals(False)

        # Platshållarfält (v4.7: duck-typad – fungerar för alla widgettyper;
        # QComboBox måste tömmas via setCurrentText, ALDRIG clear() som
        # raderar dropdown-alternativen)
        for key, widget in self._ph_inputs.items():
            try:
                widget.blockSignals(True)
                if hasattr(widget, "setCurrentText"):
                    widget.setCurrentText("")
                elif hasattr(widget, "clear"):
                    widget.clear()
                if str(key).lower() == "vin" and isinstance(widget, QLineEdit):
                    widget.setEnabled(True)
            except Exception:
                log.debug("Kunde inte rensa fält %r", widget, exc_info=True)
            finally:
                try:
                    widget.blockSignals(False)
                except Exception:
                    log.debug("undantag ignorerat", exc_info=True)

        # (v5.6) Dropdown-placeholders återställs till första alternativet
        # – glastyp (::ruta::) ska vara FÖRINSTÄLLD på "Vindruta" efter
        # rensning, men användaren kan alltid välja i dropdown-menyn.
        default_values: Dict[str, str] = {}
        for key, widget in self._ph_inputs.items():
            options = PLACEHOLDER_DROPDOWNS.get(key.lower())
            if not options:
                continue
            try:
                widget.blockSignals(True)
                if hasattr(widget, "setCurrentText"):
                    widget.setCurrentText(options[0])
                default_values[key] = options[0]
            except Exception:
                log.debug(
                    "Kunde inte förinställa dropdown '%s'", key,
                    exc_info=True,
                )
            finally:
                try:
                    widget.blockSignals(False)
                except Exception:
                    log.debug("undantag ignorerat", exc_info=True)
        if default_values:
            self.settings.set("replacements_values", default_values)

        # Ämnesrad (v4.7 – inget från förra mailet får ligga kvar)
        self._subject.blockSignals(True)
        self._subject.clear()
        self._subject.blockSignals(False)

        # Fritext, bilagor, mottagare
        self._free_edit.clear()
        self._clr_att()
        self._to_list.clear()
        self._bcc_list.clear()

        # Standard-Bcc + arkivkopia laddas in igen (ska alltid finnas)
        self._load_default_recipients()

        self._update_en_only_placeholder_visibility()
        self._update_ph_status()
        self._refresh_preview()
        self._status("🧹 Formuläret rensades efter sändning", "info")

    # ────────────────────────────────────────────────────────────────
    # Hjälpmetoder
    # ────────────────────────────────────────────────────────────────

    def _save_tpl(self) -> None:
        if not self._last_tpl:
            QMessageBox.warning(self, "Ingen mall", "Välj en mall först.")
            return
        try:
            suffix = self._last_tpl.suffix.lower()
            if suffix == ".docx":
                # DOCX-mallar sparas via create_template (v4.6) –
                # aldrig som rå text (skulle korrumpera filen).
                from script.templates import create_template

                create_template(
                    self._last_tpl,
                    self._subject.text(),
                    self._editor.toPlainText(),
                    overwrite=True,
                )
            else:
                self._last_tpl.write_text(
                    f"ÄMNE: {self._subject.text()}\n\n"
                    f"INNEHÅLL:\n{self._editor.toPlainText()}",
                    encoding="utf-8",
                )
            self._status(f"💾 Sparad: {self._last_tpl.name}", "success")
        except Exception as exc:
            log.error("Spara mall misslyckades", exc_info=True)
            self._status(f"❌ {exc}", "error")

    def _open_tpl_dir(self) -> None:
        self._explorer(
            self._base_dir() / str(self.settings.get("template_dir", "Mallar"))
        )

    _publishes_window_shown = True

    def _restore_geo(self) -> None:
        from PyQt6.QtCore import QPoint, QRect
        from PyQt6.QtGui import QGuiApplication
        from ui.screen_fit import bounded_geometry

        geometry = str(self.settings.get("window_geometry", "") or "").strip()
        if geometry:
            match = re.fullmatch(
                r"(\d+)x(\d+)(?:\+?([+-]\d+)\+?([+-]\d+))?", geometry
            )
            if match:
                try:
                    w = max(480, int(match.group(1)))
                    h = max(360, int(match.group(2)))
                    x_str, y_str = match.group(3), match.group(4)
                    if x_str is not None and y_str is not None:
                        x, y = int(x_str), int(y_str)
                        if abs(x) < 16000 and abs(y) < 16000:
                            candidate = QRect(x, y, w, h)
                            screen = (
                                QGuiApplication.screenAt(candidate.center())
                                or self.screen()
                                or QGuiApplication.primaryScreen()
                            )
                            if screen is not None:
                                candidate = bounded_geometry(
                                    candidate, screen.availableGeometry()
                                )
                            self.resize(candidate.width(), candidate.height())
                            self.move(candidate.topLeft())
                            self._reflow_step2_attachments(self.width())
                            return
                        # Windows minimerad koordinat (-32000,-32000): behåll w/h men centrera
                        x_str, y_str = None, None
                    if x_str is None or y_str is None:
                        screen = self.screen() or QGuiApplication.primaryScreen()
                        if screen is not None:
                            area = screen.availableGeometry()
                            w = min(w, max(480, area.width() - 24))
                            h = min(h, max(360, area.height() - 24))
                            self.resize(w, h)
                            self.move(
                                QPoint(
                                    area.x() + max(0, (area.width() - w) // 2),
                                    area.y() + max(0, (area.height() - h) // 2),
                                )
                            )
                        else:
                            self.resize(w, h)
                        self._reflow_step2_attachments(self.width())
                        return
                except Exception:
                    log.debug(
                        "Kunde inte återställa geometri: %s",
                        geometry, exc_info=True,
                    )
        screen = self.screen() or QGuiApplication.primaryScreen()
        area = screen.availableGeometry() if screen is not None else None
        if area is not None:
            # Starta i max tillgänglig skärmhöjd (ovanför aktivitetsfältet) med skärmanpassad bredd
            w = min(
                area.width(),
                max(min(1040, area.width()), min(1600, int(area.width() * 0.94))),
            )
            h = area.height()
            self.resize(w, h)
            self.move(
                QPoint(
                    area.x() + max(0, (area.width() - w) // 2),
                    area.y(),
                )
            )
        else:
            self.resize(1280, 920)
        self._reflow_step2_attachments(self.width())

    def save_geometry(self) -> None:
        """Spara giltig normalfönstergeometri (aldrig Windows -32000 minimerat läge)."""
        geo = (
            self.normalGeometry()
            if (self.isMinimized() or self.isMaximized())
            else self.geometry()
        )
        w, h, x, y = geo.width(), geo.height(), geo.x(), geo.y()
        if w >= 320 and h >= 220 and abs(x) < 16000 and abs(y) < 16000:
            self.settings.set("window_geometry", f"{w}x{h}{x:+d}{y:+d}")

    # ────────────────────────────────────────────────────────────────
    # Luft i layouten (#F63)
    # ────────────────────────────────────────────────────────────────

    def _air_level_now(self) -> str:
        """Vilken luftnivå som gäller just nu (fönster + textskala + inställning)."""
        from ui import spacing

        try:
            enabled = bool(self.settings.get("airy_layout", True))
        except Exception:
            enabled = True
        return spacing.air_level(
            self.width(),
            self.height(),
            self.settings.get("text_scale", 100),
            enabled=enabled,
        )

    def _in_send_flow(self, widget: Any, send_tab: Any = None) -> bool:
        """Ligger widgeten i skickaflödet? Där sätts aldrig någon extra luft.

        Skickaflödet ska vara kompakt – annars tvingas scroll fram på små
        skärmar (kravet från BUILD 2026102375 gäller fortfarande).
        """
        if send_tab is None:
            return False
        # (2026102412) En layout är inte en widget: ``isAncestorOf`` kräver en
        # QWidget. Fråga i stället layoutens ägande widget – annars kastade
        # anropet TypeError och felet hamnade i den samlade felloggen.
        target = widget
        if not isinstance(target, QWidget):
            # En layout (t.ex. QFormLayout) är inte en widget – fråga i stället
            # widgeten som äger layouten.
            target = widget.parentWidget() if hasattr(widget, "parentWidget") else None
        if not isinstance(target, QWidget):
            return False
        if target is send_tab:
            return True
        try:
            return bool(send_tab.isAncestorOf(target))
        except RuntimeError:
            # Qt-objektet hann tas bort under ombyggnaden. Ingen spårning här:
            # det är ett förväntat läge, inte ett fel att åtgärda.
            log.debug("Widgeten är borttagen – hoppar över luft")
            return True  # hellre för lite luft än scroll i skickaflödet

    def _apply_air_spacing(self, *, force: bool = False) -> str:
        """Sätt marginaler och radavstånd enligt avståndsskalan (#F63).

        Ett enda ställe i stället för magiska tal i varje byggmetod: ytterkant,
        formulärrader och kort får samma luft, och nivån växlar automatiskt när
        fönstret blir större eller textskalan ändras. Skickaflödet lämnas
        medvetet kompakt – det ska aldrig tvinga fram scroll.
        """
        from ui import spacing

        level = self._air_level_now()
        if not force and level == getattr(self, "_air_level", ""):
            return level
        scale = spacing.metrics(level)
        try:
            central = self.centralWidget()
            layout = central.layout() if central is not None else None
            if layout is not None:
                # Ytterkanten hålls måttlig: den ramar in hela fönstret och
                # får inte stjäla plats från skickaflödet.
                page = min(int(scale["page"]), 12)
                layout.setContentsMargins(page, page, page, page)
                layout.setSpacing(min(int(scale["section"]), 10))
            send_tab = getattr(self, "_send_wizard_tab", None)
            for form in self.findChildren(QFormLayout):
                if self._in_send_flow(form, send_tab):
                    continue
                form.setVerticalSpacing(int(scale["row"]))
                form.setHorizontalSpacing(int(scale["label_gap"]))
                form.setFieldGrowthPolicy(
                    QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
                )
            for group in self.findChildren(QGroupBox):
                if self._in_send_flow(group, send_tab):
                    continue
                box = group.layout()
                if box is None:
                    continue
                box.setContentsMargins(*spacing.group_margins(scale))
                if hasattr(box, "setSpacing"):
                    box.setSpacing(int(scale["row"]))
            self._air_level = level
            log.debug(
                "Luftig layout: %s (%sx%s, textskala %s %%)",
                level,
                self.width(),
                self.height(),
                self.settings.get("text_scale", 100),
            )
        except Exception:
            log.debug("Kunde inte sätta luftig layout", exc_info=True)
        return level

    def _on_airy_layout_toggled(self, checked: bool) -> None:
        """Slå luften av/på direkt – ingen omstart behövs."""
        try:
            self.settings.set("airy_layout", bool(checked))
        except Exception:
            log.debug("Kunde inte spara luftig layout", exc_info=True)
        level = self._apply_air_spacing(force=True)
        try:
            from ui import spacing

            self._status(f"Layout: {spacing.describe(level)}", "info")
        except Exception:
            log.debug("Kunde inte visa layoutstatus", exc_info=True)

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        super().resizeEvent(event)
        try:
            self._reflow_step2_attachments(self.width())
        except Exception:
            log.debug("resizeEvent reflow misslyckades", exc_info=True)
        # (#F63) Nivån byts bara när fönstret korsar en tröskel – annars räcker
        # den luft som redan är satt.
        try:
            if self._air_level_now() != getattr(self, "_air_level", ""):
                QTimer.singleShot(0, self._apply_air_spacing)
        except Exception:
            log.debug("resizeEvent luft misslyckades", exc_info=True)

    def _explorer(self, path: Any) -> None:
        """Öppna en fil eller mapp i systemets eget program.

        ``os.startfile`` är genvägen på Windows men kan misslyckas (t.ex.
        när filen just skapats eller saknar filassociation). Vi faller då
        tillbaka på Qt:s egen öppning i stället för att ge upp – det är
        skillnaden mellan "kunde inte öppna felloggen" och en öppnad fil.
        """
        target = Path(path)
        if target.suffix and not target.exists():
            # En loggfil som inte hunnit skapas ska ändå gå att öppna –
            # hellre en tom fil än beskedet att den inte finns.
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch(exist_ok=True)
            except OSError:
                log.debug("Kunde inte skapa %s före öppning", target, exc_info=True)
        resolved = str(target.resolve())
        try:
            if platform.system() == "Windows":
                os.startfile(resolved)  # type: ignore[attr-defined]
            elif platform.system() == "Darwin":
                subprocess.run(["open", resolved], check=False)
            else:
                subprocess.run(["xdg-open", resolved], check=False)
            return
        except Exception:
            log.warning("Kunde inte öppna: %s", resolved, exc_info=True)
        try:
            from PyQt6.QtCore import QUrl

            if QDesktopServices.openUrl(QUrl.fromLocalFile(resolved)):
                return
        except Exception:
            log.debug("Qt kunde inte öppna %s", resolved, exc_info=True)

    def show(self) -> None:  # type: ignore[override]
        # Synkronisera både Qt och Win32 HWND (tvingar fram SW_SHOWNORMAL/SW_RESTORE
        # även när Starta EmailApp.vbs startat pythonw med SW_HIDE -> SW_SHOWDEFAULT).
        from core.window_focus import ensure_qwidget_shown

        ensure_qwidget_shown(self)
        self.bus.publish("ui.window_shown", {})
        from core.open_errors import notify_subsystem_recovered
        notify_subsystem_recovered(self._base_dir(), ("tray_window",))
        # (v5.4) Uppdatering funnen medan appen låg i trayen? Fråga nu.
        if self._pending_update_info is not None:
            QTimer.singleShot(400, self._maybe_prompt_pending_update)

    def hide(self) -> None:  # type: ignore[override]
        from core.window_focus import ensure_qwidget_hidden

        ensure_qwidget_hidden(self)
        self.bus.publish("ui.window_hidden", {})

    def _can_hide_to_tray(self) -> bool:
        """True bara om en synlig tray-ikon finns att återställa från."""
        tray = getattr(self, "_tray_ref", None)
        if tray is None:
            return False
        icon = getattr(tray, "_tray", None)
        if icon is None:
            return False
        try:
            from PyQt6.QtWidgets import QSystemTrayIcon
            return bool(icon.isVisible() and QSystemTrayIcon.isSystemTrayAvailable())
        except Exception:
            return False

    def _minimize_to_tray(self) -> None:
        """Dölj minimerat fönster till trayen (körs uppskjutet)."""
        try:
            if getattr(self, "_restoring_from_tray", False):
                return
            if not self.isMinimized():
                return  # användaren hann återställa fönstret
            if not bool(self.settings.get("minimize_to_tray", True)):
                return
            if not self._can_hide_to_tray():
                return
            self.hide()
            log.debug("Fönstret minimerades till trayen.")
        except Exception:
            log.debug("Kunde inte minimera till tray", exc_info=True)

    def changeEvent(self, event: Any) -> None:  # noqa: N802
        super().changeEvent(event)
        try:
            if (
                event is not None
                and event.type() == QEvent.Type.WindowStateChange
                and not getattr(self, "_restoring_from_tray", False)
                and self.isMinimized()
                and bool(self.settings.get("minimize_to_tray", True))
                and self._can_hide_to_tray()
            ):
                # Uppskjutet: låt Qt avsluta minimeringsövergången först
                QTimer.singleShot(0, self._minimize_to_tray)
        except Exception:
            log.debug("changeEvent/minimize_to_tray fel", exc_info=True)

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        self._save_draft_at_exit()
        if getattr(self, "_restarting_for_relaunch", False) is True:
            # Omstart är redan beställd (uppdatering, språkbyte, återställning):
            # släpp igenom stängningen så att ny instans kan startas.
            try:
                self.save_geometry()
            except Exception:
                log.debug("undantag ignorerat", exc_info=True)
            event.accept()
            return
        if self.settings.get("close_to_tray", True):
            event.ignore()
            if self._can_hide_to_tray():
                self.hide()
            else:
                self.showMinimized()
            return

        if self._tray_ref is not None and hasattr(
            self._tray_ref, "_do_quit"
        ):
            try:
                event.ignore()
                self._tray_ref._do_quit()
                return
            except Exception:
                log.warning("tray._do_quit() misslyckades", exc_info=True)

        self.save_geometry()
        self.bus.publish("app.shutdown", {"reason": "close"})
        event.accept()


__all__ = [
    "MainWindow",
    "SendWorker",
    "PLACEHOLDER_DROPDOWNS",
    "AttachmentDropListWidget",
    "EN_ONLY_PLACEHOLDERS",
    "vin_required_missing",
]
