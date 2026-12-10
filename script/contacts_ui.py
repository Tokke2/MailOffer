#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
script/contacts_ui.py – Kontakter & Grupper för EmailApp (PyQt6)

Version: 4.6 – LÄGG TILL ALLA VISADE KONTAKTER I TO/BCC

ÄNDRINGAR mot v4.5:
- ✅ Knappar "➕ Lägg till alla visade" / "➕ Alla visade → Bcc" i
    kontaktfliken – lägger till ALLA kontakter som för närvarande
    visas (sök + kategori + språkfilter gäller) med ett klick
- ✅ refresh_list() sparar self._last_visible (filtrerade kontakter)
    så att _push_all() vet exakt vilka som visas

ÄNDRINGAR mot v4.4:

ÄNDRINGAR mot v4.4:
- ✅ NATURLIG SORTERING (_natural_key): "Kund 2" kommer före "Kund 10",
    "Vindruta 3" före "Vindruta 12" – siffror sorteras numeriskt, inte
    bokstavligt. Gäller Namn, E-post, Företag, Kategorier.
- ✅ SVENSK ORDNING: lower-case-sortering ger å/ä/ö sist (Åberg efter
    Zetterlund) – korrekt svensk alfabetisk ordning.
- ✅ SORTERA MED KOLUMNKLICK: klicka på rubriken (👤 Namn, 📧 E-post,
    🏢 Företag, 🌐 Språk, 📁 Kategorier) → sortera stigande; klicka igen
    → fallande. Pil-indikator visas i rubriken. Dropdownen synkas.
- ✅ SPRÅKFILTER: ny dropdown "🌐 Språk" – (Alla) / 🇸🇪 SV / 🇬🇧 EN.
    Kombinera med kategori-filtret och sökningen.
- ✅ SMARTARE SPRÅKSORTERING: "Språk (SV först)" / "Språk (EN först)"
    ersätter de gamla "Språk (A-Ö)/(Ö-A)" – tydligare.
- ✅ SAMMANFATTNING: visar antal per språk (SV n · EN n) + filter +
    sortering – snabb överblick.

ÄNDRINGAR mot v4.3:
- ✅ Contact får fältet `language` ("sv"/"en", default "sv") – vilket
    språk mottagaren ska få mailet på
    * Spara: "language": "en" skrivs bara när avvikande (kompakt,
      bakåtkompatibelt JSON)
    * to_dict/from_dict/__post_init__ normaliserar till "sv"/"en"
- ✅ _ContactEditDialog: dropdown "🌐 Språk" (🇸🇪 Svenska / 🇬🇧 Engelska)
    * Sätts vid ny kontakt, förifylld vid redigering
    * Spara via store.upsert(..., language=...)
- ✅ ContactsTab: ny kolumn "🌐 Språk" (🇸🇪 SV / 🇬🇧 EN) + sorteringslägen
    "Språk (A-Ö)" / "Språk (Ö-A)"
- ✅ CSV: export inkluderar "language"-kolumn, import läser den
- ✅ ContactStore.upsert/update hanterar language

Fixar mot v4.2:
- ✅ Korrupt markdown/inklistringssyntax borttagen
  (__init__, __all__, __eq__, __hash__, __future__, log.info,
   self.email, self.name, self.company, self.group, contact.email,
   other.email, item.data, x.email, existing.name,
   _EMAIL_RE, _HAS_EMAIL_VALIDATOR, _ext_validate,
   _ContactEditDialog, _build_ui, _collect_categories, _on_save,
   _create_empty_file, _save_locked, _bind_events, _apply_theme,
   _update_sel_label, _selected_contacts, _get_selected_emails,
   _sorted_contacts, _show_context_menu, _add_contact,
   _edit_selected, _delete_selected, _push_selected, _import_csv,
   _export_csv, self.by_group, self._store.search, dialog.show,
   contact.to_dict, data_path.read_text, QMessageBox.StandardButton.No,
   "namn@example.com", <b>...</b>, &, <, >)
- ✅ SyntaxError fixad: itemDoubleClicked använde "lambda *item,* col:"
  → "lambda item, col:"
- ✅ EventBus-prenumeration med LAMBDAS fixad → bundna metoder
    * v4.2 använde lambda i subscribe() – weakrefs gör att de GC:as
      direkt och kontakter/UI-events ALDRIG nådde fliken
    * Nu: self._on_contacts_updated / self._on_theme_changed (bundna
      metoder lever så länge fliken lever)
- ✅ SNABBARE: reload() med mtime-cache
    * showEvent laddar om kontakter från disk VARJE gång fliken visas
    * Nu: endast om filen ändrats sedan senaste läsningen
- ✅ SNABBARE: kategori-dropdown byggs endast om kategorierna ändrats
- ✅ SNABBARE: setUniformRowHeights(True) – färre layout-beräkningar
- ✅ QAbstractItemView.SelectionMode.ExtendedSelection (explicit enum)
- ✅ show() för _ContactEditDialog behåller API:et men dokumenteras

Klasser:
- Contact:             Dataclass (stabil modell)
- ContactStore:        Persistenslager (ingen UI-kod)
- ContactsTab:         QWidget för kontaktfliken
- _ContactEditDialog:  QDialog för ny/redigera kontakt

Mål med denna version:
- enklare att lägga till / redigera / ta bort kontakter
- sökning medan man skriver
- filtrering per kategori
- sortering på namn / e-post / företag / kategori
- stigande och fallande sortering (A-Ö / Ö-A)
- högerklicksmeny på kontakter
- kontakter laddas om när fliken visas
- on_add_to-callback för att lägga markerade kontakter i To/Bcc
- tydligare status/sammanfattning i fliken

REGLER:
- Ingen Tkinter-kod
- StyleEngine för färger om tillgänglig
- QDialog.exec() för modal visning
- QTimer.singleShot() för EventBus-callbacks
- Ingen CC-specifik UI-logik i ny kod

FIL: script/contacts_ui.py
"""

from __future__ import annotations

# stdlib
import csv
import json
import logging
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# PyQt6
from PyQt6.QtCore import QSize, QTimer, Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

# core
from core.email_lists import (
    ParsedEmailList,
    format_email_list_text,
    parse_email_list_text,
    read_email_list_file,
    safe_txt_filename,
)
from core.event_bus import EventBus
from core import contact_history
from core.undo_slot import DEFAULT_WINDOW_SECONDS, UndoSlot
from core.addressbook_pin import PinStore
from core.i18n import tr

# ui
from ui.styles import StyleEngine, get_colors

log = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# (v4.5) Naturlig sorteringsnyckel – siffror sorteras numeriskt:
# "Kund 2" före "Kund 10", "Vindruta 3" före "Vindruta 12".
def _natural_key(text: Any) -> List[Any]:
    parts = re.split(r"(\d+)", str(text or "").lower())
    key: List[Any] = []
    for part in parts:
        if part.isdigit():
            key.append((1, int(part)))
        else:
            key.append((0, part))
    return key

try:
    from email_validator import (  # type: ignore
        EmailNotValidError,
        validate_email as _ext_validate,
    )
    _HAS_EMAIL_VALIDATOR = True
except ImportError:
    _HAS_EMAIL_VALIDATOR = False
    _ext_validate = None  # type: ignore[assignment]
    EmailNotValidError = Exception


# ═══════════════════════════════════════════════════════════════════════════
# Validering
# ═══════════════════════════════════════════════════════════════════════════

def validate_email_address(email: str) -> bool:
    """Validera e-postadress via email-validator eller regex-fallback."""
    if not email or not isinstance(email, str):
        return False
    candidate = email.strip()
    if _HAS_EMAIL_VALIDATOR:
        try:
            _ext_validate(candidate, check_deliverability=False)
            return True
        except EmailNotValidError:
            return False
    return bool(_EMAIL_RE.match(candidate))


# ═══════════════════════════════════════════════════════════════════════════
# Contact dataclass
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class Contact:
    """Representerar en kontakt i adressboken."""

    email: str
    name: str = ""
    company: str = ""
    group: str = ""
    # (v4.4) "sv"/"en" – vilken språkversion kontakten ska få
    language: str = "sv"
    categories: List[str] = field(default_factory=list)
    # (#F57) Fri anteckning, t.ex. "Ring alltid innan order".
    note: str = ""

    def __post_init__(self) -> None:
        self.email = self.email.strip().lower()
        self.name = self.name.strip()
        self.company = self.company.strip()
        self.group = self.group.strip()
        self.language = (
            "en"
            if str(self.language or "sv").strip().lower() == "en"
            else "sv"
        )
        self.categories = [
            category.strip()
            for category in self.categories
            if category.strip()
        ]
        if self.group and self.group not in self.categories:
            self.categories.append(self.group)

    def normalize(self) -> "Contact":
        self.__post_init__()
        return self

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {"email": self.email}
        if self.name:
            data["name"] = self.name
        if self.company:
            data["company"] = self.company
        if self.group:
            data["group"] = self.group
        # (v4.4) language sparas bara när avvikande (default = sv)
        if self.language == "en":
            data["language"] = "en"
        if self.categories:
            data["categories"] = self.categories
        # (#F57) Anteckningen sparas bara när den är ifylld.
        if self.note:
            data["note"] = self.note
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Contact":
        categories = list(data.get("categories", []))
        group = data.get("group") or ""
        if group and group not in categories:
            categories.append(group)
        return cls(
            email=data.get("email", ""),
            name=data.get("name", ""),
            company=data.get("company", ""),
            group=group,
            language=data.get("language", "sv"),
            categories=categories,
            note=str(data.get("note") or ""),
        )

    def display_name(self) -> str:
        return f"{self.name} <{self.email}>" if self.name else self.email

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Contact):
            return NotImplemented
        return self.email == other.email

    def __hash__(self) -> int:
        return hash(self.email)


# ═══════════════════════════════════════════════════════════════════════════
# ContactStore (ingen UI-kod)
# ═══════════════════════════════════════════════════════════════════════════

class ContactStore:
    """Hanterar persistens för kontakter.

    JSON-format:
        {"contacts": [{email, name, company, group, categories}]}

    Stöder även äldre email-keyed dict-format vid läsning men sparar alltid i
    unified format.
    """

    # (#F24) Hur länge en borttagning kan ångras (logiken bor i core/undo_slot.py
    # så att den kan testas utan Qt).
    UNDO_WINDOW_SECONDS = DEFAULT_WINDOW_SECONDS

    def __init__(
        self,
        data_path: Path,
        event_bus: Optional[EventBus] = None,
        pin_store: Optional[PinStore] = None,
    ) -> None:
        self._data_path = Path(data_path)
        self._bus = event_bus
        self._lock = threading.RLock()
        self._undo = UndoSlot(self.UNDO_WINDOW_SECONDS)
        self._contacts: Dict[str, Contact] = {}
        # (F42) Administratörens PIN-kod skyddar add/delete. Ingen kod satt
        # = inget skydd, precis som tidigare.
        # Skapas först vid behov (se ``pin``-propertyn).
        self._pin = pin_store
        self._load()

    # ── PIN-skydd (F42) ────────────────────────────────────────────────
    @property
    def pin(self):
        """PIN-butiken – skapas först när den behövs."""
        if self._pin is None:
            self._pin = self._make_pin_store()
        return self._pin

    def _make_pin_store(self):
        """Ladda PIN-butiken sent, så att klassen kan testas isolerat."""
        try:
            try:
                from core.addressbook_pin import PinStore as _PinStore
            except Exception:  # pragma: no cover - paketet saknas
                from addressbook_pin import PinStore as _PinStore  # type: ignore
            parent = self._data_path.parent
            base = parent.parent if parent.name == "adresslistor" else parent
            return _PinStore(base)
        except Exception:  # pragma: no cover - aldrig krascha på PIN-skydd
            return None

    # ── (#F24) Ångra borttagning ────────────────────────────────────────
    def _remember_undo(self, contact: Contact) -> None:
        """Kom ihåg senaste borttagningen så att den kan ångras."""
        self._undo.remember(contact)

    def pending_undo(self) -> Optional[Contact]:
        """Kontakten som kan ångras just nu, annars None."""
        return self._undo.peek()

    def undo_delete(self) -> Optional[Contact]:
        """Lägg tillbaka den senast borttagna kontakten (#F24).

        Returnerar kontakten som återställdes, annars None om tidsfönstret
        gått ut eller inget väntar. Ingen PIN krävs – det är en återställning
        av något användaren själv just tagit bort.
        """
        contact = self._undo.take()
        if contact is None:
            return None
        with self._lock:
            self._contacts[contact.email] = contact
            self._save_locked()
        self._publish("undo")
        log.info("ContactStore: återställde %s", contact.email)
        return contact

    def _pin_gate(self, action: str, pin: object = "") -> Tuple[bool, str]:
        """Släpp igenom om inget skydd finns, annars kräv rätt kod."""
        store = self.pin
        if store is None:
            return True, ""
        return store.require(action, pin)

    def pin_required(self) -> bool:
        store = self.pin
        return bool(store is not None and store.enabled)

    def check_pin(self, action: str, pin: object = "") -> Tuple[bool, str]:
        """Får ``action`` ("add"/"delete") utföras just nu?"""
        return self._pin_gate(action, pin)

    def rotate_pin(self, new_pin: str, current_pin: str = "") -> Tuple[bool, str]:
        store = self.pin
        if store is None:
            return False, "PIN-skyddet är inte tillgängligt."
        return store.set_pin(new_pin, current_pin=current_pin)

    def clear_pin(self, current_pin: str = "") -> Tuple[bool, str]:
        store = self.pin
        if store is None:
            return False, "PIN-skyddet är inte tillgängligt."
        return store.clear(current_pin=current_pin)

    @property
    def path(self) -> Path:
        return self._data_path

    def _load(self) -> None:
        with self._lock:
            self._contacts = {}

        if not self._data_path.exists():
            log.warning("ContactStore: %s saknas", self._data_path)
            self._create_empty_file()
            return

        try:
            data = json.loads(
                self._data_path.read_text(encoding="utf-8-sig")
            )
            items: List[Any] = []

            if isinstance(data, dict):
                if "contacts" in data and isinstance(data["contacts"], list):
                    items = data["contacts"]
                else:
                    log.info("ContactStore: konverterar gammalt format")
                    for email, values in data.items():
                        if isinstance(values, dict):
                            item = dict(values)
                            item["email"] = email
                            items.append(item)
                        elif isinstance(values, str):
                            items.append({"email": email})
            elif isinstance(data, list):
                items = data

            count = 0
            with self._lock:
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    email = str(item.get("email", "")).strip().lower()
                    if not email:
                        continue
                    try:
                        contact = Contact.from_dict(item)
                        self._contacts[contact.email] = contact
                        count += 1
                    except Exception as exc:
                        log.warning("ContactStore: hoppar: %s", exc)

            log.info("ContactStore: %d kontakter", count)

            # Spara om vid legacy-format
            if isinstance(data, dict) and "contacts" not in data and items:
                self._save_locked()
        except json.JSONDecodeError as exc:
            log.error("ContactStore JSON-fel: %s", exc)
        except Exception:
            log.exception("ContactStore: läsfel %s", self._data_path)

    def _create_empty_file(self) -> None:
        try:
            self._data_path.parent.mkdir(parents=True, exist_ok=True)
            self._data_path.write_text(
                json.dumps({"contacts": []}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            log.exception("ContactStore: kunde inte skapa fil")

    def _save_locked(self) -> bool:
        try:
            self._data_path.parent.mkdir(parents=True, exist_ok=True)
            ordered = sorted(
                self._contacts.values(),
                key=lambda c: (c.name or c.email).lower(),
            )
            tmp = self._data_path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(
                    {
                        "contacts": [
                            contact.to_dict() for contact in ordered
                        ]
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            tmp.replace(self._data_path)
            return True
        except Exception:
            log.exception("ContactStore: sparfel")
            return False

    def save(self) -> None:
        with self._lock:
            self._save_locked()
        log.info("ContactStore: sparade %d", len(self._contacts))

    def reload(self) -> None:
        self._load()
        self._publish("reload")

    def add(self, contact: Contact, pin: object = "") -> bool:
        if not self._pin_gate("add", pin)[0]:
            log.warning("ContactStore: tillägg blockerat av PIN-skydd")
            return False
        contact.normalize()
        with self._lock:
            if contact.email in self._contacts:
                return False
            self._contacts[contact.email] = contact
            self._save_locked()
        self._publish("add")
        return True

    def upsert(
        self,
        email: str,
        name: str = "",
        company: str = "",
        group: str = "",
        language: str = "sv",
        categories: Optional[List[str]] = None,
        note: str = "",
        pin: object = "",
        _pin_checked: bool = False,
    ) -> Contact:
        if not _pin_checked and self.pin_required():
            # Nya adresser kräver PIN; en ren uppdatering av en befintlig
            # kontakt (namn/företag/språk) gör det inte.
            known = email.strip().lower() in self._contacts
            if not known and not self._pin_gate("add", pin)[0]:
                raise PermissionError("PIN-kod krävs för att lägga till adresser.")
        cats = list(categories) if categories else []
        if group and group not in cats:
            cats.append(group)
        # (#F57) Behåll en befintlig anteckning om ingen ny skickas med,
        # så att en enkel namnändring inte raderar den.
        if not note:
            with self._lock:
                existing = self._contacts.get(email.strip().lower())
            note = getattr(existing, "note", "") if existing else ""
        contact = Contact(
            email=email,
            name=name,
            company=company,
            group=group,
            language=language,
            categories=cats,
            note=note,
        )
        with self._lock:
            self._contacts[contact.email] = contact
            self._save_locked()
        self._publish("upsert")
        return contact

    def update(self, email: str, **kwargs: Any) -> Optional[Contact]:
        normalized = email.strip().lower()
        with self._lock:
            contact = self._contacts.get(normalized)
            if contact is None:
                return None
            for key, value in kwargs.items():
                if hasattr(contact, key):
                    setattr(contact, key, value)
            contact.__post_init__()
            self._save_locked()
        self._publish("update")
        return contact

    def merge_duplicates(self, emails, primary_email):
        """Explicit user-approved merge, with backup and rollback on save failure."""
        import copy
        import uuid
        from core.compose_helpers import merge_contact_rows, contact_duplicate_groups
        keys = list(dict.fromkeys(str(email).strip().lower() for email in emails))
        primary_email = primary_email.strip().lower()
        with self._lock:
            if primary_email not in keys or len(keys) < 2 or any(key not in self._contacts for key in keys):
                raise ValueError("Kontakterna har ändrats. Sök efter dubbletter igen.")
            rows = [self._contacts[key].to_dict() for key in keys]
            if not any(len(group) == len(rows) for group in contact_duplicate_groups(rows)):
                raise ValueError("Kontakterna är inte längre samma föreslagna grupp.")
            before = copy.deepcopy(self._contacts)
            backup = self._data_path.with_name(self._data_path.stem + '-merge-backup-' + uuid.uuid4().hex + '.json')
            backup.write_bytes(self._data_path.read_bytes())
            primary = self._contacts[primary_email].to_dict()
            merged = Contact.from_dict(merge_contact_rows(primary, rows))
            for key in keys:
                del self._contacts[key]
            self._contacts[primary_email] = merged
            if not self._save_locked():
                self._contacts = before
                raise OSError("Kontakterna kunde inte sparas. Originalet och säkerhetskopian behålls.")
        self._publish("merge")
        return backup

    def delete(self, email: str, pin: object = "") -> bool:
        if not self._pin_gate("delete", pin)[0]:
            log.warning("ContactStore: borttagning blockerad av PIN-skydd")
            return False
        normalized = email.strip().lower()
        with self._lock:
            contact = self._contacts.get(normalized)
            if contact is None:
                return False
            del self._contacts[normalized]
            self._save_locked()
        # (#F24) Spara undantaget EFTER att filen skrivits, så att ett fel
        # inte ger ett "ångra" som pekar på något som aldrig togs bort.
        self._remember_undo(contact)
        self._publish("delete")
        return True

    def get(self, email: str) -> Optional[Contact]:
        with self._lock:
            return self._contacts.get(email.strip().lower())

    def all(self) -> List[Contact]:
        with self._lock:
            return list(self._contacts.values())

    def count(self) -> int:
        with self._lock:
            return len(self._contacts)

    def search(self, query: str) -> List[Contact]:
        needle = query.lower().strip()
        if not needle:
            return self.all()
        with self._lock:
            return [
                contact
                for contact in self._contacts.values()
                if needle in contact.email
                or needle in (contact.name or "").lower()
                or needle in (contact.company or "").lower()
                # (#F57) Anteckningen ska gå att söka på.
                or needle in (getattr(contact, "note", "") or "").lower()
                or any(
                    needle in category.lower()
                    for category in contact.categories
                )
            ]

    def by_group(self, group: str) -> List[Contact]:
        with self._lock:
            return [
                contact
                for contact in self._contacts.values()
                if group in contact.categories
            ]

    def by_category(self, category: str) -> List[Contact]:
        return self.by_group(category)

    def categories(self) -> Set[str]:
        result: Set[str] = set()
        with self._lock:
            for contact in self._contacts.values():
                result.update(contact.categories)
        result.discard("")
        return result

    def grouped_by_category(self) -> Dict[str, List[Contact]]:
        result: Dict[str, List[Contact]] = {}
        with self._lock:
            for contact in self._contacts.values():
                cats = [
                    value for value in contact.categories if value
                ] or ["Okategoriserad"]
                for category in cats:
                    result.setdefault(category, []).append(contact)
        for category in result:
            result[category].sort(
                key=lambda c: (c.name or c.email).lower()
            )
        return result

    def _import_parsed_email_list(
        self,
        parsed: ParsedEmailList,
        *,
        category: str = "",
        default_language: str = "sv",
        pin: object = "",
    ) -> Dict[str, int]:
        """Slå ihop en tolkad e-postlista med adressboken och spara en gång.

        (F42) Med PIN-skydd på: nya adresser hoppas över med en räknare i
        ``stats["locked"]`` i stället för att importen avbryts. Befintliga
        kontakter får fortfarande uppdaterad kategori/språk.
        """
        stats = {
            "added": 0,
            "updated": 0,
            "invalid": int(parsed.invalid),
            "duplicates": int(parsed.duplicates),
            "locked": 0,
        }
        forced_category = str(category or "").strip()
        fallback_language = (
            "en" if str(default_language or "sv").strip().lower() == "en" else "sv"
        )
        changed = False

        with self._lock:
            for parsed_contact in parsed.contacts:
                email = str(parsed_contact.email or "").strip().lower()
                if not email or not validate_email_address(email):
                    stats["invalid"] += 1
                    continue

                existing = self._contacts.get(email)
                categories: List[str] = []
                category_sources = (
                    list(existing.categories) if existing else [],
                    list(parsed_contact.categories),
                    [forced_category] if forced_category else [],
                )
                for values in category_sources:
                    for value in values:
                        category_value = str(value or "").strip()
                        if category_value and category_value not in categories:
                            categories.append(category_value)

                name = parsed_contact.name or (existing.name if existing else "")
                company = parsed_contact.company or (
                    existing.company if existing else ""
                )
                language = parsed_contact.language or (
                    existing.language if existing else fallback_language
                )
                group = (
                    existing.group
                    if existing and existing.group
                    else (
                        forced_category
                        or (
                            parsed_contact.categories[0]
                            if parsed_contact.categories
                            else ""
                        )
                    )
                )
                merged = Contact(
                    email=email,
                    name=name,
                    company=company,
                    group=group,
                    language=language,
                    categories=categories,
                )

                if existing is None:
                    if self.pin_required() and not self._pin_gate("add", pin)[0]:
                        stats["locked"] += 1
                        continue
                    self._contacts[email] = merged
                    stats["added"] += 1
                    changed = True
                elif merged.to_dict() != existing.to_dict():
                    self._contacts[email] = merged
                    stats["updated"] += 1
                    changed = True
                else:
                    stats["duplicates"] += 1

            if changed:
                self._save_locked()

        self._publish("import_email_list")
        return stats

    def import_email_list_text(
        self,
        text: str,
        *,
        category: str = "",
        default_language: str = "sv",
        pin: object = "",
    ) -> Dict[str, int]:
        """Importera inklistrad text/CSV/Excel-rader till adressboken."""
        return self._import_parsed_email_list(
            parse_email_list_text(text),
            category=category,
            default_language=default_language,
            pin=pin,
        )

    def import_email_list(
        self,
        path: str,
        *,
        category: str = "",
        default_language: str = "sv",
        pin: object = "",
    ) -> Dict[str, int]:
        """Importera en .txt/.csv/.tsv-fil med adresser och metadata."""
        return self._import_parsed_email_list(
            read_email_list_file(path),
            category=category,
            default_language=default_language,
            pin=pin,
        )

    def import_csv(self, path: str, encoding: str = "utf-8") -> Dict[str, int]:
        """Bakåtkompatibelt namn – numera samma flexibla listimport."""
        return self.import_email_list(path)

    def export_csv(self, path: str, encoding: str = "utf-8") -> None:
        with open(path, "w", newline="", encoding=encoding) as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "email", "name", "company", "group", "language",
                    "categories", "note",
                ]
            )
            for contact in sorted(self.all(), key=lambda x: x.email):
                writer.writerow(
                    [
                        contact.email,
                        contact.name,
                        contact.company,
                        contact.group,
                        contact.language,
                        "; ".join(contact.categories),
                        # (#F57)
                        getattr(contact, "note", "") or "",
                    ]
                )

    def export_category_txt(
        self, path: str, category: str, encoding: str = "utf-8"
    ) -> int:
        """Exportera en kategori som semikolonseparerad .txt-lista."""
        wanted = str(category or "").strip()
        emails = sorted(
            {
                contact.email
                for contact in self.by_group(wanted)
                if validate_email_address(contact.email)
            },
            key=lambda value: value.lower(),
        )
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            format_email_list_text(emails), encoding=encoding, newline="\n"
        )
        return len(emails)

    def export_categories_txt(
        self, directory: str, encoding: str = "utf-8"
    ) -> Dict[str, int]:
        """Exportera alla kategorier till en .txt-fil per kategori."""
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=True)
        counts: Dict[str, int] = {}
        used_names = set()
        for category in sorted(self.categories(), key=lambda value: value.lower()):
            filename = safe_txt_filename(category)
            stem = Path(filename).stem
            candidate = filename
            suffix = 2
            while candidate.lower() in used_names:
                candidate = f"{stem}-{suffix}.txt"
                suffix += 1
            used_names.add(candidate.lower())
            counts[category] = self.export_category_txt(
                str(folder / candidate), category, encoding=encoding
            )
        return counts

    def clear(self) -> None:
        with self._lock:
            self._contacts.clear()
            self._save_locked()
        self._publish("clear")

    def _publish(self, action: str) -> None:
        if self._bus:
            try:
                self._bus.publish(
                    "contacts.updated",
                    {"count": self.count(), "action": action},
                )
            except Exception:
                log.exception("ContactStore: EventBus-fel")


# ═══════════════════════════════════════════════════════════════════════════
# _ContactEditDialog (PyQt6)
# ═══════════════════════════════════════════════════════════════════════════

class _ContactEditDialog(QDialog):
    """Intern dialog för att lägga till / redigera kontakt."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        store: Optional[ContactStore] = None,
        theme_engine: Optional[StyleEngine] = None,
        edit_contact: Optional[Contact] = None,
        pin: object = "",
    ) -> None:
        super().__init__(parent)
        self._store = store
        self._style = theme_engine
        self._edit = edit_contact
        # (F42) PIN-koden som redan godkänts av anroparen.
        self._pin = pin
        self._result: Optional[Contact] = None
        self._checks: Dict[str, QCheckBox] = {}

        is_edit = edit_contact is not None
        self.setWindowTitle("✏️ Redigera kontakt" if is_edit else "➕ Ny kontakt")
        self.setModal(True)
        # Bredare dialog: e-post, namn, företag och kategorier ska synas i
        # sin helhet utan att fält eller kryssrutor klipps.
        self.setMinimumWidth(520)
        self.resize(560, 520)

        self._build_ui()
        if is_edit and edit_contact is not None:
            self._prefill(edit_contact)

    def _c(self) -> Dict[str, str]:
        if self._style:
            return self._style.get_colors()
        return get_colors("dark")

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        # Luft mellan raderna (2026-11-24): inget fält ska kännas trångt.
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        def _field_label(text: str, *, required: bool = False) -> QLabel:
            widget = QLabel(
                f"<b>{text}</b>" if required else text
            )
            widget.setMinimumHeight(18)
            return widget

        layout.addWidget(_field_label("✉️ E-post (krävs):", required=True))
        self._email = QLineEdit()
        self._email.setPlaceholderText("namn@example.com")
        self._email.setMinimumHeight(32)
        self._email.setClearButtonEnabled(True)
        layout.addWidget(self._email)

        layout.addWidget(_field_label("👤 Namn:"))
        self._name = QLineEdit()
        self._name.setPlaceholderText("För- och efternamn")
        self._name.setMinimumHeight(32)
        self._name.setClearButtonEnabled(True)
        layout.addWidget(self._name)

        layout.addWidget(_field_label("🏢 Företag:"))
        self._company = QLineEdit()
        self._company.setPlaceholderText("Företagets namn")
        self._company.setMinimumHeight(32)
        self._company.setClearButtonEnabled(True)
        layout.addWidget(self._company)

        # (v4.4) Språk per kontakt – vilken version mailet ska få
        layout.addWidget(_field_label("🌐 Språk (mail-språk för denna kontakt):"))
        self._lang_combo = QComboBox()
        self._lang_combo.addItem("🇸🇪 Svenska (SV)", "sv")
        self._lang_combo.addItem("🇬🇧 Engelska (EN)", "en")
        self._lang_combo.setMinimumHeight(32)
        layout.addWidget(self._lang_combo)

        cat_box = QGroupBox("🏷️ Kategorier")
        cat_layout = QGridLayout(cat_box)
        cat_layout.setContentsMargins(12, 10, 12, 10)
        cat_layout.setHorizontalSpacing(18)
        cat_layout.setVerticalSpacing(8)

        existing = sorted(self._store.categories()) if self._store else []
        col = 0
        row = 0
        for category in existing:
            checkbox = QCheckBox(category)
            checkbox.setMinimumHeight(24)
            cat_layout.addWidget(checkbox, row, col)
            self._checks[category] = checkbox
            col += 1
            if col >= 3:
                col = 0
                row += 1
        layout.addWidget(cat_box)

        layout.addWidget(QLabel("Ny kategori (kommaseparera flera):"))
        self._new_cat = QLineEdit()
        self._new_cat.setPlaceholderText("t.ex. Kund, Partner")
        self._new_cat.setMinimumHeight(32)
        self._new_cat.setClearButtonEnabled(True)
        layout.addWidget(self._new_cat)

        # (#F57) Fri anteckning – syns som rad i adressboken och som
        # verktygstips i mottagarlistan.
        layout.addWidget(_field_label("📝 Anteckning:"))
        self._note = QLineEdit()
        self._note.setPlaceholderText(
            "t.ex. Ring alltid innan order · svarar bara före 14"
        )
        self._note.setMinimumHeight(32)
        self._note.setClearButtonEnabled(True)
        self._note.setToolTip(
            "Anteckningen visas i adressboken och som verktygstips "
            "när adressen är mottagare."
        )
        layout.addWidget(self._note)

        # (#F58) Kontaktens historik – bara vid redigering av en
        # befintlig kontakt, och bara om det finns något att visa.
        self._history_box = self._build_history_box()
        if self._history_box is not None:
            layout.addWidget(self._history_box)

        layout.addStretch(1)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_save = QPushButton("💾 Spara")
        btn_save.setProperty("cssClass", "success")
        btn_save.setMinimumHeight(34)
        btn_save.setMinimumWidth(130)
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_save)

        btn_cancel = QPushButton("❌ Avbryt")
        btn_cancel.setProperty("cssClass", "danger")
        btn_cancel.setMinimumHeight(34)
        btn_cancel.setMinimumWidth(130)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

    def _send_history_rows(self) -> List[Dict[str, Any]]:
        """Läs sändhistoriken om den finns – fel får aldrig stoppa dialogen."""
        reader = getattr(self.parent(), "_load_history", None)
        if not callable(reader):
            return []
        try:
            rows = reader()
        except Exception:
            log.debug("Kunde inte läsa sändhistorik", exc_info=True)
            return []
        return rows if isinstance(rows, list) else []

    def _build_history_box(self) -> Optional[QGroupBox]:
        """Bygg historikrutan (#F58) eller returnera None om den är tom."""
        if self._edit is None or not getattr(self._edit, "email", ""):
            return None
        rows = contact_history.rows_for(
            self._edit.email, self._send_history_rows()
        )
        box = QGroupBox("📜 Senaste utskick till den här adressen")
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(12, 10, 12, 10)
        box_layout.setSpacing(6)
        head = QLabel(contact_history.summary(rows))
        head.setWordWrap(True)
        box_layout.addWidget(head)
        for row in rows:
            mark = "✅" if row.get("skickat") else "⚠️"
            text = f"{mark}  {row.get('datum') or '—'}  ·  {row.get('amne')}"
            line = QLabel(text)
            line.setWordWrap(True)
            line.setToolTip(
                f"Skickat: {row.get('datum') or '—'}\n"
                f"Ämne: {row.get('amne')}\n"
                f"Sekunder: {row.get('sekunder', 0):.0f}"
            )
            box_layout.addWidget(line)
        return box

    def _prefill(self, contact: Contact) -> None:
        self._email.setText(contact.email)
        self._email.setReadOnly(True)
        self._name.setText(contact.name)
        self._company.setText(contact.company)
        # (v4.4) Förifyll språkvalet vid redigering
        try:
            idx = self._lang_combo.findData(contact.language)
            self._lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        for category, checkbox in self._checks.items():
            checkbox.setChecked(category in contact.categories)
        # (#F57)
        self._note.setText(getattr(contact, "note", "") or "")

    def _collect_categories(self) -> List[str]:
        categories = [
            category
            for category, checkbox in self._checks.items()
            if checkbox.isChecked()
        ]
        for part in self._new_cat.text().split(","):
            part = part.strip()
            if part and part not in categories:
                categories.append(part)
        return categories

    def _on_save(self) -> None:
        email = self._email.text().strip()
        if not email:
            QMessageBox.warning(self, "E-post saknas", "Ange en e-postadress.")
            return
        if not validate_email_address(email):
            QMessageBox.warning(
                self,
                "Ogiltig e-post",
                f"'{email}' är inte en giltig adress.",
            )
            return

        categories = self._collect_categories()
        # (v4.4) Språkval från dropdownen
        try:
            language = str(self._lang_combo.currentData() or "sv")
        except Exception:
            language = "sv"
        if self._store:
            try:
                self._result = self._store.upsert(
                    email=email,
                    name=self._name.text().strip(),
                    company=self._company.text().strip(),
                    language=language,
                    categories=categories,
                    note=self._note.text().strip(),
                    pin=self._pin,
                )
            except PermissionError as exc:
                QMessageBox.warning(self, "🔒 PIN-kod krävs", str(exc))
                return
        log.info(
            "_ContactEditDialog: sparade %s språk=%s kategorier=%s",
            email, language, categories,
        )
        self.accept()

    def show(self) -> Optional[Contact]:
        """
        Visa dialog modalt och returnera resultatet.

        (API-kompatibilitet: kör exec() och returnerar Contact eller None.
        Anropas enbart från applikationskod – Qt:s interna show-anrop
        påverkas inte, då QWidget.show() inte är en virtuell metod.)
        """
        self.exec()
        return self._result


class _PasteEmailListDialog(QDialog):
    """Klistra in en hel e-postlista och spara den som kategori/lista."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("emaillist.paste_contacts_title"))
        self.setModal(True)
        self.resize(720, 560)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        self._list_name_edit = QLineEdit()
        self._list_name_edit.setPlaceholderText(
            tr("emaillist.list_name_placeholder")
        )
        form.addRow(tr("emaillist.list_name_label"), self._list_name_edit)

        self._language_combo = QComboBox()
        self._language_combo.addItem("🇸🇪 Svenska (SV)", "sv")
        self._language_combo.addItem("🇬🇧 Engelska (EN)", "en")
        form.addRow(tr("emaillist.language_label"), self._language_combo)
        layout.addLayout(form)

        layout.addWidget(QLabel(f"<b>{tr('emaillist.text_label')}</b>"))
        self._text_edit = QPlainTextEdit()
        self._text_edit.setPlaceholderText(tr("emaillist.text_placeholder"))
        self._text_edit.setMinimumHeight(260)
        layout.addWidget(self._text_edit, stretch=1)

        hint = QLabel(tr("emaillist.hint"))
        hint.setWordWrap(True)
        hint.setProperty("cssClass", "subtext")
        layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        import_button = buttons.addButton(
            tr("emaillist.import_action"),
            QDialogButtonBox.ButtonRole.AcceptRole,
        )
        import_button.setProperty("cssClass", "success")
        import_button.setDefault(True)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._text_edit.toPlainText().strip():
            QMessageBox.warning(
                self,
                tr("emaillist.paste_contacts_title"),
                tr("emaillist.empty_text"),
            )
            return
        if not parse_email_list_text(self._text_edit.toPlainText()).emails:
            QMessageBox.warning(
                self,
                tr("emaillist.paste_contacts_title"),
                tr("emaillist.no_valid"),
            )
            return
        self.accept()

    def list_name(self) -> str:
        return self._list_name_edit.text().strip()

    def language(self) -> str:
        return str(self._language_combo.currentData() or "sv")

    def text(self) -> str:
        return self._text_edit.toPlainText()


# ═══════════════════════════════════════════════════════════════════════════
# ContactsTab (PyQt6)
# ═══════════════════════════════════════════════════════════════════════════

class ContactsTab(QWidget):
    """Kontakter-tab som QWidget.

    Förbättringar i denna version (v4.5):
    - sortera med kolumnklick (rubrik → stigande/fallande, pil-indikator)
    - naturlig sortering ("Kund 2" före "Kund 10"), svensk å/ä/ö-ordning
    - språkfilter (Alla / SV / EN) + kategori-filter + sök
    - reload med mtime-cache när fliken visas
    - högerklicksmeny för snabb CRUD och Lägg till mottagare/Bcc
    """

    # (v4.5) Kolumn → dropdown-lägen för header-klick-sortering
    _HEADER_SORT_MAP: Dict[int, Tuple[str, str, str]] = {
        0: ("Namn", "Namn (A-Ö)", "Namn (Ö-A)"),
        1: ("E-post", "E-post (A-Ö)", "E-post (Ö-A)"),
        2: ("Företag", "Företag (A-Ö)", "Företag (Ö-A)"),
        3: ("Språk", "Språk (SV först)", "Språk (EN först)"),
        4: ("Kategori", "Kategori (A-Ö)", "Kategori (Ö-A)"),
        # (#F57) Anteckning – sorterbar som de andra kolumnerna.
        5: ("Anteckning", "Anteckning (A-Ö)", "Anteckning (Ö-A)"),
    }

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        store: Optional[ContactStore] = None,
        event_bus: Optional[EventBus] = None,
        on_add_to: Optional[Callable[[List[str], str], None]] = None,
        theme_engine: Optional[StyleEngine] = None,
    ) -> None:
        super().__init__(parent)
        self._store = store
        self._bus = event_bus
        self._on_add_to = on_add_to
        self._style = theme_engine
        self._last_mtime: float = -1.0
        self._cached_categories: List[str] = []

        self._build_ui()
        self._bind_events()
        self.refresh_list()

    def _c(self) -> Dict[str, str]:
        if self._style:
            return self._style.get_colors()
        return get_colors("dark")

    # ── UI-byggnad ──────────────────────────────────────────────────────
    def _review_duplicates(self):
        from core.compose_helpers import contact_duplicate_groups, merge_contact_rows
        groups = contact_duplicate_groups([contact.to_dict() for contact in self._store.all()])
        if not groups:
            QMessageBox.information(self, "Kontaktdubbletter", "Inga förslag hittades. Sökningen kräver samma namn och företag. E-postadresser är redan unika i adressboken.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Granska möjliga kontaktdubbletter")
        layout = QVBoxLayout(dialog)
        info = QLabel("Förslagen är inte säkra identitetsmatchningar. Välj grupp och den adress som ska behållas. Övriga adresser tas bort ur adressboken, inte ur historik eller utkast. Primärkontaktens språk behålls; kategorier förenas. Säkerhetskopia skapas före ändring.")
        info.setWordWrap(True)
        layout.addWidget(info)
        group_combo = QComboBox()
        for rows in groups:
            group_combo.addItem(f"{rows[0].get('name')} — {rows[0].get('company')} ({len(rows)} adresser)")
        primary_combo = QComboBox()
        preview = QPlainTextEdit()
        preview.setReadOnly(True)
        layout.addWidget(group_combo)
        layout.addWidget(QLabel("Adress att behålla:"))
        layout.addWidget(primary_combo)
        layout.addWidget(preview)
        def show_preview():
            import json
            rows = groups[group_combo.currentIndex()]
            index = primary_combo.currentIndex()
            if index >= 0:
                preview.setPlainText(json.dumps({"före": rows, "efter": merge_contact_rows(rows[index], rows)}, ensure_ascii=False, indent=2))
        def choose_group():
            primary_combo.blockSignals(True)
            primary_combo.clear()
            primary_combo.addItems([row['email'] for row in groups[group_combo.currentIndex()]])
            primary_combo.blockSignals(False)
            show_preview()
        group_combo.currentIndexChanged.connect(choose_group)
        primary_combo.currentIndexChanged.connect(show_preview)
        choose_group()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        merge = buttons.addButton("Slå ihop vald grupp…", QDialogButtonBox.ButtonRole.ActionRole)
        def confirm():
            rows = groups[group_combo.currentIndex()]
            primary = primary_combo.currentText()
            removed = ', '.join(row['email'] for row in rows if row['email'] != primary)
            if QMessageBox.question(dialog, "Bekräfta sammanslagning", f"Behåll {primary}. Ta bort {removed} ur adressboken?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            try:
                backup = self._store.merge_duplicates([row['email'] for row in rows], primary)
                self.refresh_list()
                QMessageBox.information(dialog, "Sammanslaget", f"Säkerhetskopia: {backup}")
                dialog.accept()
            except Exception as exc:
                QMessageBox.warning(dialog, "Sammanslagning misslyckades", str(exc))
        merge.clicked.connect(confirm)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(700, 550)
        dialog.exec()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        # Luftigt: kontaktlistan ska aldrig kännas trång (2026-11-24).
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        from ui.responsive import WrapLayout

        # Sök & filter & sortering – wrapping så att inget trycks ihop när
        # fönstret är smalt. Etiketterna får egen minsta bredd.
        def _label(text: str) -> QLabel:
            widget = QLabel(text)
            widget.setMinimumWidth(widget.sizeHint().width() + 4)
            return widget

        filter_row = WrapLayout()
        filter_row.setSpacing(8)

        filter_row.addWidget(_label("🔍 Sök:"))
        self._search = QLineEdit()
        self._search.setPlaceholderText("Sök namn, e-post eller företag…")
        self._search.setMinimumWidth(240)
        self._search.setMinimumHeight(32)
        self._search.setClearButtonEnabled(True)
        self._search.setToolTip("Sök i namn, e-post och företag")
        self._search.textChanged.connect(self.refresh_list)
        filter_row.addWidget(self._search)

        filter_row.addWidget(_label("📁 Kategori:"))
        self._group_cb = QComboBox()
        self._group_cb.addItem("(Alla)")
        self._group_cb.setMinimumWidth(150)
        self._group_cb.setMinimumHeight(32)
        self._group_cb.setToolTip("Visa bara kontakter i en kategori")
        self._group_cb.currentTextChanged.connect(self.refresh_list)
        filter_row.addWidget(self._group_cb)

        # (v4.5) Språkfilter – knyter an till språk per kontakt (SV/EN)
        filter_row.addWidget(_label("🌐 Språk:"))
        self._lang_filter_cb = QComboBox()
        self._lang_filter_cb.addItem("(Alla)")
        self._lang_filter_cb.addItem("🇸🇪 SV")
        self._lang_filter_cb.addItem("🇬🇧 EN")
        self._lang_filter_cb.setMinimumWidth(110)
        self._lang_filter_cb.setMinimumHeight(32)
        self._lang_filter_cb.setToolTip("Visa bara SV- eller EN-kontakter")
        self._lang_filter_cb.currentTextChanged.connect(self.refresh_list)
        filter_row.addWidget(self._lang_filter_cb)

        filter_row.addWidget(_label("↕ Sortera:"))
        self._sort_cb = QComboBox()
        self._sort_cb.addItems([
            "Namn (A-Ö)",
            "Namn (Ö-A)",
            "E-post (A-Ö)",
            "E-post (Ö-A)",
            "Företag (A-Ö)",
            "Företag (Ö-A)",
            "Kategori (A-Ö)",
            "Kategori (Ö-A)",
            # (#F57)
            "Anteckning (A-Ö)",
            "Anteckning (Ö-A)",
            # (v4.5) Smartare språksortering: SV först / EN först
            "Språk (SV först)",
            "Språk (EN först)",
        ])
        self._sort_cb.setMinimumWidth(160)
        self._sort_cb.setMinimumHeight(32)
        self._sort_cb.setToolTip("Sorteringsordning i listan")
        self._sort_cb.currentTextChanged.connect(self.refresh_list)
        filter_row.addWidget(self._sort_cb)

        btn_refresh = QPushButton("🔄 Uppdatera")
        btn_refresh.setMinimumHeight(32)
        btn_refresh.setToolTip("Läs om adressboken från disken")
        btn_refresh.clicked.connect(self.reload)
        filter_row.addWidget(btn_refresh)

        layout.addLayout(filter_row)

        # Huvudyta
        splitter = QSplitter(Qt.Orientation.Vertical)

        self._tree = QTreeWidget()
        self._tree.setColumnCount(6)
        self._tree.setHeaderLabels([
            "👤 Namn", "📧 E-post", "🏢 Företag", "🌐 Språk",
            "📁 Kategorier", "📝 Anteckning",
        ])
        self._tree.setAlternatingRowColors(True)
        # Högre rader: namn, e-post och företag ska gå att läsa utan att
        # raderna känns ihopklämda (2026-11-24).
        self._tree.setUniformRowHeights(True)
        self._tree.setIconSize(QSize(22, 22))
        self._tree.setMinimumHeight(220)
        try:
            self._tree.setStyleSheet("QTreeWidget::item { padding: 6px 4px; }")
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        self._tree.setTextElideMode(Qt.TextElideMode.ElideRight)
        self._tree.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        self._tree.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        self._tree.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self._tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self._tree.customContextMenuRequested.connect(
            self._show_context_menu
        )
        # (v4.5+) Klick på kolumnrubrik → sortera; dra rubrik i sidled → flytta kolumn
        self._tree.header().setStretchLastSection(True)
        self._tree.header().setMinimumSectionSize(84)
        self._tree.header().setResizeContentsPrecision(200)
        self._tree.header().setSectionsMovable(True)
        self._tree.header().setSectionsClickable(True)
        self._tree.header().setSortIndicatorShown(True)
        self._tree.header().sectionClicked.connect(self._on_header_clicked)
        self._tree.header().setToolTip(
            "Klicka på en rubrik för att sortera – dra en rubrik i sidled "
            "för att flytta kolumnen"
        )
        self._tree.itemDoubleClicked.connect(
            lambda item, col: self._edit_selected()
        )
        self._tree.itemSelectionChanged.connect(self._update_sel_label)
        splitter.addWidget(self._tree)

        info_box = QGroupBox("Åtgärder")
        info_layout = QVBoxLayout(info_box)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setSpacing(10)

        from ui.responsive import WrapLayout
        crud_row = WrapLayout()
        for text, callback, css_class in [
            ("➕ Ny", self._add_contact, "success"),
            ("✏️ Redigera", self._edit_selected, "accent"),
            ("🗑️ Ta bort", self._delete_selected, "danger"),
            ("🔎 Granska dubbletter", self._review_duplicates, "accent"),
            # (F42) Administratörens PIN-kod för att lägga till/ta bort.
            ("🔒 PIN-skydd", self._manage_pin, "purple"),
        ]:
            button = QPushButton(text)
            button.setProperty("cssClass", css_class)
            button.setMinimumHeight(32)
            button.clicked.connect(callback)
            crud_row.addWidget(button)
        # (#F24) Ångra – syns bara när en borttagning kan återställas.
        self._btn_undo = self._make_undo_button()
        crud_row.addWidget(self._btn_undo)
        crud_row.addStretch()
        info_layout.addLayout(crud_row)

        csv_row = WrapLayout()
        btn_import = QPushButton(tr("emaillist.import_btn"))
        btn_import.clicked.connect(self._import_csv)
        csv_row.addWidget(btn_import)

        btn_paste = QPushButton(tr("emaillist.paste_btn"))
        btn_paste.clicked.connect(self._paste_email_list)
        csv_row.addWidget(btn_paste)

        btn_export = QPushButton("📤 Exportera CSV")
        btn_export.clicked.connect(self._export_csv)
        csv_row.addWidget(btn_export)

        # (F43) Tryckvänlig kontaktlista som PDF – helt lokalt.
        btn_pdf = QPushButton("📄 Exportera PDF")
        btn_pdf.setToolTip("Tryckvänlig kontaktlista för pärmen (skapas lokalt)")
        btn_pdf.clicked.connect(self._export_pdf)
        csv_row.addWidget(btn_pdf)

        btn_export_category = QPushButton(tr("emaillist.export_category_btn"))
        btn_export_category.clicked.connect(self._export_category_txt)
        csv_row.addWidget(btn_export_category)
        info_layout.addLayout(csv_row)

        push_row = WrapLayout()
        push_row.addWidget(QLabel("Markerade kontakter:"))

        btn_to = QPushButton("📬 Lägg till mottagare")
        btn_to.setProperty("cssClass", "accent")
        btn_to.clicked.connect(lambda: self._push_selected("to"))
        push_row.addWidget(btn_to)

        btn_bcc = QPushButton("Äldre mottagarknapp")
        btn_bcc.hide()
        btn_bcc.clicked.connect(lambda: self._push_selected("bcc"))
        push_row.addWidget(btn_bcc)

        # (v4.6) Lägg till ALLA visade kontakter (sök/filter gäller)
        btn_all_to = QPushButton("➕ Lägg till alla visade")
        btn_all_to.setProperty("cssClass", "accent")
        btn_all_to.clicked.connect(lambda: self._push_all("to"))
        push_row.addWidget(btn_all_to)

        btn_all_bcc = QPushButton("Äldre mottagarknapp")
        btn_all_bcc.hide()
        btn_all_bcc.setProperty("cssClass", "purple")
        btn_all_bcc.clicked.connect(lambda: self._push_all("bcc"))
        push_row.addWidget(btn_all_bcc)

        self._sel_label = QLabel("")
        self._sel_label.setProperty("cssClass", "subtext")
        push_row.addWidget(self._sel_label)
        info_layout.addLayout(push_row)

        # (F42) Tydlig rad när adressboken är PIN-skyddad.
        self._pin_badge = QLabel("")
        self._pin_badge.setProperty("cssClass", "subtext")
        self._pin_badge.setWordWrap(True)
        self._pin_badge.setVisible(False)
        info_layout.addWidget(self._pin_badge)

        self._summary = QLabel("")
        self._summary.setProperty("cssClass", "subtext")
        self._summary.setWordWrap(True)
        info_layout.addWidget(self._summary)

        splitter.addWidget(info_box)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)

        layout.addWidget(splitter, stretch=1)

    # ── EventBus (v4.3: bundna metoder – lambdas GC:as av weakrefs) ────
    def _bind_events(self) -> None:
        if not self._bus:
            return
        try:
            self._bus.subscribe("contacts.updated", self._on_contacts_updated)
            self._bus.subscribe("ui.theme_changed", self._on_theme_changed)
        except Exception:
            log.exception("ContactsTab: subscribe")

    def _on_contacts_updated(self, data: Optional[Dict[str, Any]] = None) -> None:
        QTimer.singleShot(0, self.refresh_list)

    def _on_theme_changed(self, data: Optional[Dict[str, Any]] = None) -> None:
        QTimer.singleShot(0, self._apply_theme)

    def _apply_theme(self) -> None:
        """Tema ändrat – QSS appliceras globalt, ingen extra åtgärd krävs."""
        self._update_sel_label()

    # ── Hjälpmetoder ────────────────────────────────────────────────────
    def _update_sel_label(self) -> None:
        count = len(self._tree.selectedItems())
        self._sel_label.setText(f"{count} markerade" if count > 0 else "")

    def _selected_contacts(self) -> List[Contact]:
        if not self._store:
            return []
        contacts: List[Contact] = []
        seen: Set[str] = set()
        for item in self._tree.selectedItems():
            email = item.data(1, Qt.ItemDataRole.UserRole) or item.data(
                0, Qt.ItemDataRole.UserRole
            )
            if not email:
                continue
            key = str(email).strip().lower()
            if key in seen:
                continue
            seen.add(key)
            contact = self._store.get(key)
            if contact:
                contacts.append(contact)
        return contacts

    def _get_selected_emails(self) -> List[str]:
        return [contact.email for contact in self._selected_contacts()]

    def _sorted_contacts(self, contacts: List[Contact]) -> List[Contact]:
        """(v4.5) Naturlig + svensk sortering: siffror numeriskt,
        å/ä/ö sist, tomma fält faller till e-post/zzz."""
        mode = self._sort_cb.currentText()
        reverse = ("Ö-A" in mode) or ("EN först" in mode)
        if mode.startswith("E-post"):
            return sorted(
                contacts,
                key=lambda c: (
                    _natural_key(c.email),
                    _natural_key(c.name or c.email),
                ),
                reverse=reverse,
            )
        if mode.startswith("Anteckning"):
            return sorted(
                contacts,
                key=lambda c: (
                    _natural_key(getattr(c, "note", "") or "zzz"),
                    _natural_key(c.name or c.email),
                ),
                reverse=reverse,
            )
        if mode.startswith("Företag"):
            return sorted(
                contacts,
                key=lambda c: (
                    _natural_key(c.company or "zzz"),
                    _natural_key(c.name or c.email),
                ),
                reverse=reverse,
            )
        if mode.startswith("Kategori"):
            return sorted(
                contacts,
                key=lambda c: (
                    _natural_key(
                        c.categories[0] if c.categories else "zzz"
                    ),
                    _natural_key(c.name or c.email),
                ),
                reverse=reverse,
            )
        if mode.startswith("Språk"):
            # "SV först" → sv=0/en=1 · "EN först" → en=0/sv=1.
            # Namnen sorteras alltid stigande inom gruppen.
            en_first = "EN först" in mode
            return sorted(
                contacts,
                key=lambda c: (
                    0 if (c.language == "en") == en_first else 1,
                    _natural_key(c.name or c.email),
                ),
            )
        # Namn (default) – svensk ordning: lower + naturlig
        return sorted(
            contacts,
            key=lambda c: (
                _natural_key(c.name or c.email),
                _natural_key(c.email),
            ),
            reverse=reverse,
        )

    # (v4.5) Header-klick → sortera kolumnen (igen = byt riktning)
    def _on_header_clicked(self, column: int) -> None:
        entry = self._HEADER_SORT_MAP.get(column)
        if not entry:
            return
        current = self._sort_cb.currentText()
        asc_text, desc_text = entry[1], entry[2]
        if current in (asc_text, desc_text):
            target = desc_text if current == asc_text else asc_text
        else:
            target = asc_text
        self._sort_cb.blockSignals(True)
        index = self._sort_cb.findText(target)
        self._sort_cb.setCurrentIndex(index if index >= 0 else 0)
        self._sort_cb.blockSignals(False)
        self.refresh_list()

    def _update_sort_indicator(self) -> None:
        """(v4.5) Visa pil i rubriken för aktuell sorteringskolumn."""
        mode = self._sort_cb.currentText()
        for column, entry in self._HEADER_SORT_MAP.items():
            if mode == entry[1]:
                self._tree.header().setSortIndicator(
                    column, Qt.SortOrder.AscendingOrder
                )
                return
            if mode == entry[2]:
                self._tree.header().setSortIndicator(
                    column, Qt.SortOrder.DescendingOrder
                )
                return

    # ── Reload / refresh (v4.3: mtime-cache) ────────────────────────────
    def reload(self) -> None:
        if self._store:
            try:
                p = self._store.path
                mtime = p.stat().st_mtime if p.exists() else 0.0
                if mtime != self._last_mtime:
                    self._last_mtime = mtime
                    self._store.reload()
            except Exception:
                log.exception("ContactsTab.reload()")
        self.refresh_list()

    def showEvent(self, event: Any) -> None:  # noqa: N802
        """Ladda om adressboken när fliken visas (endast om fil ändrats)."""
        try:
            self.reload()
        except Exception:
            log.debug("showEvent reload misslyckades", exc_info=True)
        super().showEvent(event)

    # ── Uppdatera lista ─────────────────────────────────────────────────
    def refresh_list(self) -> None:
        """Uppdatera kontaktlistan utifrån sök + kategori + sortering."""
        if not self._store:
            return
        self._update_pin_badge()

        query = self._search.text().strip()
        category = self._group_cb.currentText()
        # (v4.5) Språkfilter: (Alla) / SV / EN
        lang_filter = self._lang_filter_cb.currentText()
        contacts = self._store.search(query) if query else self._store.all()
        if category and category != "(Alla)":
            contacts = [
                contact
                for contact in contacts
                if category in contact.categories
            ]
        if lang_filter == "🇸🇪 SV":
            contacts = [
                contact for contact in contacts
                if contact.language != "en"
            ]
        elif lang_filter == "🇬🇧 EN":
            contacts = [
                contact for contact in contacts
                if contact.language == "en"
            ]

        contacts = self._sorted_contacts(contacts)

        # Uppdatera kategori-dropdown endast om kategorierna ändrats (v4.3)
        categories = sorted(
            self._store.categories(), key=lambda value: value.lower()
        )
        if categories != self._cached_categories:
            self._cached_categories = categories
            current = self._group_cb.currentText()
            self._group_cb.blockSignals(True)
            self._group_cb.clear()
            self._group_cb.addItem("(Alla)")
            self._group_cb.addItems(categories)
            if current in categories:
                self._group_cb.setCurrentText(current)
            else:
                self._group_cb.setCurrentIndex(0)
            self._group_cb.blockSignals(False)

        self._tree.setUpdatesEnabled(False)
        try:
            self._tree.clear()
            rows: List[QTreeWidgetItem] = []
            for contact in contacts:
                cols = [
                    contact.name or "",
                    contact.email,
                    contact.company or "",
                    # (v4.4) Språk-kolumn
                    ("🇬🇧 EN" if contact.language == "en" else "🇸🇪 SV"),
                    "; ".join(contact.categories),
                    # (#F57) Anteckningen som egen rad.
                    getattr(contact, "note", "") or "",
                ]
                item = QTreeWidgetItem(cols)
                item.setData(0, Qt.ItemDataRole.UserRole, contact.email)
                item.setData(1, Qt.ItemDataRole.UserRole, contact.email)
                for col_idx, col_val in enumerate(cols):
                    if col_val:
                        item.setToolTip(col_idx, col_val)
                rows.append(item)
            if rows:
                self._tree.addTopLevelItems(rows)

            for col_idx, max_w in (
                (0, 240), (1, 290), (2, 220), (3, 110), (5, 260)
            ):
                self._tree.resizeColumnToContents(col_idx)
                if self._tree.columnWidth(col_idx) > max_w:
                    self._tree.setColumnWidth(col_idx, max_w)
        finally:
            self._tree.setUpdatesEnabled(True)

        # (v4.6) Spara de visade kontakterna för "Lägg till alla visade"
        self._last_visible = list(contacts)

        # (v4.5) Pil-indikator + sammanfattning med språkfördelning
        self._update_sort_indicator()

        current_sort = self._sort_cb.currentText()
        current_group = self._group_cb.currentText() or "(Alla)"
        current_lang = self._lang_filter_cb.currentText() or "(Alla)"
        all_contacts = self._store.all()
        sv_count = sum(1 for c in all_contacts if c.language != "en")
        en_count = len(all_contacts) - sv_count
        self._summary.setText(
            f"📒 {len(contacts)} kontakt(er) visas · "
            f"{self._store.count()} totalt · "
            f"🌐 SV {sv_count} · EN {en_count} · "
            f"Filter: {current_group} / {current_lang} · "
            f"Sortering: {current_sort}"
        )
        self._update_sel_label()

    # ── Kontextmeny ─────────────────────────────────────────────────────
    def _show_context_menu(self, pos: Any) -> None:
        item = self._tree.itemAt(pos)
        if item is not None and not item.isSelected():
            self._tree.setCurrentItem(item)
            item.setSelected(True)

        menu = QMenu(self)
        act_to = QAction("📬 Lägg till mottagare", self)
        act_bcc = QAction("Äldre mottagarval", self)
        act_bcc.setVisible(False)
        act_edit = QAction("✏️ Redigera", self)
        act_delete = QAction("🗑️ Ta bort", self)
        act_copy = QAction("📋 Kopiera e-post", self)
        act_copy_display = QAction("📋 Kopiera namn + e-post", self)

        menu.addAction(act_to)
        menu.addAction(act_bcc)
        menu.addSeparator()
        menu.addAction(act_edit)
        menu.addAction(act_delete)
        menu.addSeparator()
        menu.addAction(act_copy)
        menu.addAction(act_copy_display)

        chosen = menu.exec(self._tree.viewport().mapToGlobal(pos))
        if chosen == act_to:
            self._push_selected("to")
        elif chosen == act_bcc:
            self._push_selected("bcc")
        elif chosen == act_edit:
            self._edit_selected()
        elif chosen == act_delete:
            self._delete_selected()
        elif chosen == act_copy:
            emails = self._get_selected_emails()
            if emails:
                QApplication.clipboard().setText("\n".join(emails))
                QMessageBox.information(
                    self,
                    "Kopierat",
                    f"{len(emails)} adress(er) kopierade.",
                )
        elif chosen == act_copy_display:
            contacts = self._selected_contacts()
            if contacts:
                lines = [contact.display_name() for contact in contacts]
                QApplication.clipboard().setText("\n".join(lines))
                QMessageBox.information(
                    self,
                    "Kopierat",
                    f"{len(lines)} kontakt(er) kopierade.",
                )

    # ── CRUD ────────────────────────────────────────────────────────────
    def _manage_pin(self) -> None:
        """(F42) Sätt, byt eller ta bort PIN-skyddet för adressboken."""
        if not self._store:
            return
        from ui.addressbook_lock import PinSettingsDialog

        PinSettingsDialog(self._store.pin, self).exec()
        self._update_pin_badge()

    def _ask_pin(self, action: str) -> Optional[str]:
        """Fråga efter PIN-koden när skyddet är på. None = avbrutet."""
        if not self._store or not self._store.pin_required():
            return ""
        from ui.addressbook_lock import PinDialog

        return PinDialog.ask(self._store.pin, action, self)

    def _update_pin_badge(self) -> None:
        """Visa i sammanfattningen om adressboken är PIN-skyddad."""
        if not hasattr(self, "_pin_badge") or not self._store:
            return
        try:
            protected = self._store.pin_required()
        except Exception:
            protected = False
        self._pin_badge.setText(
            "🔒 Adressboken är PIN-skyddad (krävs för att lägga till/ta bort)."
            if protected
            else ""
        )
        self._pin_badge.setVisible(bool(protected))

    def _add_contact(self) -> None:
        pin = self._ask_pin("add")
        if pin is None:
            return
        dialog = _ContactEditDialog(self, self._store, self._style, pin=pin)
        result = dialog.show()
        if result:
            self.refresh_list()

    def _edit_selected(self) -> None:
        contacts = self._selected_contacts()
        if not contacts:
            return
        contact = contacts[0]
        dialog = _ContactEditDialog(
            self, self._store, self._style, edit_contact=contact
        )
        result = dialog.show()
        if result:
            self.refresh_list()

    def _make_undo_button(self) -> "QPushButton":
        """(#F24) Knapp som bara syns när en borttagning kan ångras."""
        button = QPushButton("↩️ Ångra borttagning")
        button.setMinimumHeight(32)
        button.setToolTip(
            "Lägg tillbaka den kontakt du just tog bort (går att ångra i 30 sekunder)"
        )
        button.clicked.connect(self._undo_delete)
        button.setVisible(False)
        return button

    def _refresh_undo_button(self) -> None:
        """Visa/dölj Ångra-knappen utifrån om något väntar på återställning."""
        button = getattr(self, "_btn_undo", None)
        if button is None or self._store is None:
            return
        try:
            pending = self._store.pending_undo()
        except Exception:
            pending = None
        button.setVisible(pending is not None)
        if pending is not None:
            button.setText(f"↩️ Ångra borttagning av {pending.email}")
            button.setAccessibleName(
                f"Ångra borttagning av {pending.email}"
            )

    def _undo_delete(self) -> None:
        """(#F24) Lägg tillbaka senast borttagna kontakt."""
        if self._store is None:
            return
        contact = self._store.undo_delete()
        self.refresh_list()
        if contact is not None:
            self._status_message(f"↩️ {contact.email} återställd")
        self._refresh_undo_button()

    def _status_message(self, text: str) -> None:
        """Skriv en rad i sammanfattningen om det finns någon sådan."""
        label = getattr(self, "_summary_label", None) or getattr(
            self, "_pin_badge", None
        )
        if label is not None:
            label.setText(text)
            label.setVisible(True)

    def _delete_selected(self) -> None:
        emails = self._get_selected_emails()
        if not emails:
            return
        pin = self._ask_pin("delete")
        if pin is None:
            return
        count = len(emails)
        message = (
            f"Ta bort '{emails[0]}'?"
            if count == 1
            else f"Ta bort {count} kontakter?"
        )
        reply = QMessageBox.question(
            self,
            "Bekräfta",
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        if self._store:
            for email in emails:
                self._store.delete(email, pin=pin)
        self.refresh_list()
        self._refresh_undo_button()  # (#F24)

    def _push_all(self, target: str) -> None:
        """(v4.6) Skicka ALLA visade kontakter (sök/filter gäller)."""
        if not self._on_add_to:
            QMessageBox.warning(
                self,
                "Ej tillgängligt",
                "Ingen callback för att lägga till mottagare.",
            )
            return
        contacts = list(getattr(self, "_last_visible", []) or [])
        if not contacts:
            QMessageBox.warning(
                self, "Ingen vald", "Inga kontakter visas att lägga till."
            )
            return
        emails = [contact.email for contact in contacts]
        self._on_add_to(emails, target)
        QMessageBox.information(
            self,
            "✅ Tillagt",
            f"{len(emails)} kontakt(er) lades till i {target.upper()} "
            f"(alla visade).",
        )

    def _push_selected(self, target: str) -> None:
        """Skicka markerade kontakter till To/Bcc via callback."""
        if not self._on_add_to:
            QMessageBox.warning(
                self,
                "Ej tillgängligt",
                "Ingen callback för att lägga till mottagare.",
            )
            return
        emails = self._get_selected_emails()
        if not emails:
            QMessageBox.warning(
                self, "Ingen vald", "Markera minst en kontakt."
            )
            return
        self._on_add_to(emails, target)
        QMessageBox.information(
            self,
            "✅ Tillagt",
            f"{len(emails)} kontakt(er) lades till i {target.upper()}.",
        )

    def _show_import_stats(self, stats: Dict[str, int]) -> None:
        QMessageBox.information(
            self,
            tr("emaillist.done_title"),
            tr(
                "emaillist.contacts_stats",
                added=int(stats.get("added", 0)),
                updated=int(stats.get("updated", 0)),
                duplicates=int(stats.get("duplicates", 0)),
                invalid=int(stats.get("invalid", 0)),
            ),
        )

    def _focus_imported_category(self, category: str) -> None:
        """Visa den importerade listan direkt via kategorifiltret."""
        self.refresh_list()
        wanted = str(category or "").strip()
        if not wanted:
            return
        index = self._group_cb.findText(wanted)
        if index >= 0:
            self._group_cb.setCurrentIndex(index)

    @staticmethod
    def _resolve_import_category(path: str, category: str) -> str:
        """Kategori för en filimport: angivet namn, annars filnamnet."""
        return (
            str(category or "").strip()
            or Path(path).stem.strip()
            or tr("emaillist.default_category")
        )

    def _import_csv(self) -> None:
        """Importera TXT/CSV/TSV och spara adresserna under ett listnamn."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("emaillist.file_title"),
            "",
            tr("emaillist.file_filter"),
        )
        if not path or not self._store:
            return

        category, ok = QInputDialog.getText(
            self,
            tr("emaillist.file_title"),
            tr("emaillist.category_prompt"),
            text=Path(path).stem,
        )
        if not ok:
            return
        # Alla adresser i filen ska bli en egen kategori/lista.
        category = self._resolve_import_category(path, category)

        try:
            import_method = getattr(self._store, "import_email_list", None)
            if callable(import_method):
                stats = import_method(path, category=category)
            else:
                stats = self._store.import_csv(path)
        except Exception as exc:
            QMessageBox.critical(
                self, tr("emaillist.failed_title"), str(exc)
            )
            return

        self._focus_imported_category(category)
        self._show_import_stats(stats)

    def _paste_email_list(self) -> None:
        """Klistra in adresser eller hela rader kopierade från Excel/CSV."""
        if not self._store:
            return
        dialog = _PasteEmailListDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            stats = self._store.import_email_list_text(
                dialog.text(),
                category=dialog.list_name(),
                default_language=dialog.language(),
            )
        except Exception as exc:
            QMessageBox.critical(
                self, tr("emaillist.failed_title"), str(exc)
            )
            return
        self._focus_imported_category(dialog.list_name())
        self._show_import_stats(stats)

    def _export_one_category_txt(self, path: str, category: str) -> int:
        """Exportera en kategori via store-API eller lokal fallback."""
        export_method = getattr(self._store, "export_category_txt", None)
        if callable(export_method):
            return int(export_method(path, category))
        contacts = []
        if self._store is not None and hasattr(self._store, "by_group"):
            contacts = self._store.by_group(category)
        emails = sorted(
            {
                contact.email
                for contact in contacts
                if validate_email_address(getattr(contact, "email", ""))
            },
            key=lambda value: value.lower(),
        )
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            format_email_list_text(emails), encoding="utf-8", newline="\n"
        )
        return len(emails)

    def _export_category_txt(self) -> None:
        """Välj kategori och exportera adresserna som semikolon-.txt."""
        if not self._store:
            return
        try:
            categories = sorted(
                self._store.categories(), key=lambda value: value.lower()
            )
        except Exception:
            categories = []
        if not categories:
            QMessageBox.information(
                self,
                tr("emaillist.export_category_title"),
                tr("emaillist.no_categories"),
            )
            return

        all_label = tr("emaillist.export_all_categories")
        choices = [*categories, all_label]
        current = self._group_cb.currentText().strip()
        current_index = choices.index(current) if current in choices else 0
        selected, ok = QInputDialog.getItem(
            self,
            tr("emaillist.export_category_title"),
            tr("emaillist.export_category_label"),
            choices,
            current_index,
            False,
        )
        if not ok:
            return

        try:
            if selected == all_label:
                directory = QFileDialog.getExistingDirectory(
                    self, tr("emaillist.export_folder_title"), ""
                )
                if not directory:
                    return
                export_all = getattr(
                    self._store, "export_categories_txt", None
                )
                if callable(export_all):
                    counts = export_all(directory)
                else:
                    counts = {}
                    used_names = set()
                    folder = Path(directory)
                    for category in categories:
                        filename = safe_txt_filename(category)
                        stem = Path(filename).stem
                        candidate = filename
                        suffix = 2
                        while candidate.lower() in used_names:
                            candidate = f"{stem}-{suffix}.txt"
                            suffix += 1
                        used_names.add(candidate.lower())
                        counts[category] = self._export_one_category_txt(
                            str(folder / candidate), category
                        )
                files = sum(1 for count in counts.values() if count > 0)
                total = sum(int(count) for count in counts.values())
                QMessageBox.information(
                    self,
                    tr("emaillist.export_done_title"),
                    tr(
                        "emaillist.export_categories_saved",
                        files=files,
                        count=total,
                        folder=str(Path(directory)),
                    ),
                )
                return

            category = str(selected).strip()
            path, _ = QFileDialog.getSaveFileName(
                self,
                tr("emaillist.export_category_title"),
                safe_txt_filename(category),
                tr("emaillist.export_txt_filter"),
            )
            if not path:
                return
            if not path.lower().endswith(".txt"):
                path += ".txt"
            count = self._export_one_category_txt(path, category)
            QMessageBox.information(
                self,
                tr("emaillist.export_done_title"),
                tr(
                    "emaillist.export_category_saved",
                    count=count,
                    category=category,
                    filename=Path(path).name,
                ),
            )
        except Exception as exc:
            QMessageBox.critical(
                self, tr("emaillist.export_failed_title"), str(exc)
            )

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportera kontakter",
            "",
            "CSV-filer (*.csv);;Alla filer (*.*)",
        )
        if not path or not self._store:
            return
        try:
            self._store.export_csv(path)
            QMessageBox.information(
                self,
                "✅ Export klar",
                f"Kontakter exporterade till {Path(path).name}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "❌ Export misslyckades", str(exc))

    def _export_pdf(self) -> None:
        """(F43) Skriv en tryckvänlig kontaktlista som PDF, helt lokalt."""
        if not self._store:
            return
        from core.contact_pdf import PdfUnavailable, write_contacts_pdf

        contacts = list(getattr(self, "_last_visible", []) or [])
        if not contacts:
            contacts = self._store.all()
        if not contacts:
            QMessageBox.information(
                self, "📄 Exportera PDF", "Det finns inga kontakter att skriva ut."
            )
            return
        category = self._group_cb.currentText() if hasattr(self, "_group_cb") else ""
        if category in ("", "(Alla)"):
            category = "Alla kontakter"
        try:
            suggested = str(Path.home() / f"Kontakter – {category}.pdf")
        except Exception:
            suggested = f"Kontakter – {category}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Spara kontaktlista som PDF", suggested, "PDF-filer (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            target = write_contacts_pdf(path, contacts, category=category)
        except PdfUnavailable as exc:
            QMessageBox.warning(
                self,
                "📄 Exportera PDF",
                "PDF-skrivaren är inte tillgänglig i den här installationen.\n"
                f"({exc})",
            )
            return
        except Exception as exc:
            QMessageBox.critical(self, "📄 Exportera PDF", f"Kunde inte skapa PDF:en:\n{exc}")
            log.exception("PDF-export misslyckades")
            return
        # Ingen egen statusrad finns i fliken – använd sammanfattningen.
        try:
            self._summary.setText(f"📄 Kontaktlistan sparades: {target}")
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
        QMessageBox.information(
            self, "📄 Exportera PDF", f"Kontaktlistan sparades:\n{target}"
        )

    def list_all(self) -> List[Contact]:
        """Returnera alla kontakter – för extern användning."""
        return self._store.all() if self._store else []


# ═══════════════════════════════════════════════════════════════════════════
# Publikt API
# ═══════════════════════════════════════════════════════════════════════════

__all__ = [
    "Contact",
    "ContactStore",
    "ContactsTab",
    "validate_email_address",
]
