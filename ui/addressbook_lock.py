#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PIN-skydd för adressboken – dialog (förslag #F42).

Dialogen gör tre saker:

* **Sätt PIN** (första gången) eller **byt PIN** (kräver nuvarande kod).
* **Ta bort skyddet** (kräver nuvarande kod).
* **Lås upp en åtgärd** – frågas automatiskt när någon vill lägga till eller
  ta bort en adress medan skyddet är på.

Själva logiken (hashning, väntetid, lagring) bor i
:mod:`core.addressbook_pin`, så den kan testas utan Qt.

FIL: ui/addressbook_lock.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core.addressbook_pin import PinStore

log = logging.getLogger(__name__)


class PinDialog(QDialog):
    """Fråga efter PIN-koden innan en skyddad åtgärd utförs."""

    def __init__(self, pin_store: PinStore, action: str = "add", parent=None) -> None:
        super().__init__(parent)
        self._store = pin_store
        self._action = str(action or "add")
        verb = "lägga till" if self._action == "add" else "ta bort"
        self.setWindowTitle("🔒 PIN-kod krävs")
        self.setModal(True)
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        info = QLabel(f"Adressboken är PIN-skyddad.\nAnge PIN-koden för att {verb} adresser.")
        info.setWordWrap(True)
        layout.addWidget(info)

        self._input = QLineEdit()
        self._input.setEchoMode(QLineEdit.EchoMode.Password)
        self._input.setPlaceholderText("PIN-kod")
        self._input.setMaxLength(12)
        self._input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._input)

        self._error = QLabel("")
        self._error.setProperty("cssClass", "danger")
        self._error.setWordWrap(True)
        layout.addWidget(self._error)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._input.returnPressed.connect(self._on_accept)
        self._entered_pin = ""

    def _on_accept(self) -> None:
        pin = self._input.text().strip()
        if not pin:
            self._error.setText("Ange PIN-koden.")
            return
        ok, message = self._store.require(self._action, pin)
        if ok:
            self._entered_pin = pin
            self.accept()
            return
        self._error.setText(message)
        self._input.clear()
        self._input.setFocus()

    @classmethod
    def ask(cls, pin_store: PinStore, action: str, parent=None) -> Optional[str]:
        """Visa dialogen och returnera PIN-koden, eller None om den avbröts."""
        dialog = cls(pin_store, action=action, parent=parent)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog._entered_pin
        return None


class PinSettingsDialog(QDialog):
    """Sätt, byt eller ta bort PIN-skyddet för adressboken."""

    def __init__(self, pin_store: PinStore, parent=None) -> None:
        super().__init__(parent)
        self._store = pin_store
        self.setWindowTitle("🔒 PIN-skydd för adressboken")
        self.setModal(True)
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self._status = QLabel(pin_store.describe())
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

        self._current = QLineEdit()
        self._current.setEchoMode(QLineEdit.EchoMode.Password)
        self._current.setMaxLength(12)
        self._current.setPlaceholderText("Nuvarande PIN (om ett skydd finns)")
        layout.addWidget(self._current)

        self._new = QLineEdit()
        self._new.setEchoMode(QLineEdit.EchoMode.Password)
        self._new.setMaxLength(12)
        self._new.setPlaceholderText("Ny PIN, 4–12 siffror")
        layout.addWidget(self._new)

        self._repeat = QLineEdit()
        self._repeat.setEchoMode(QLineEdit.EchoMode.Password)
        self._repeat.setMaxLength(12)
        self._repeat.setPlaceholderText("Upprepa ny PIN")
        layout.addWidget(self._repeat)

        self._error = QLabel("")
        self._error.setProperty("cssClass", "danger")
        self._error.setWordWrap(True)
        layout.addWidget(self._error)

        buttons = QDialogButtonBox()
        save_button = buttons.addButton("💾 Spara PIN", QDialogButtonBox.ButtonRole.AcceptRole)
        remove_button = buttons.addButton(
            "🔓 Ta bort skyddet", QDialogButtonBox.ButtonRole.DestructiveRole
        )
        close_button = buttons.addButton("Stäng", QDialogButtonBox.ButtonRole.RejectRole)
        save_button.clicked.connect(self._save)
        remove_button.clicked.connect(self._remove)
        close_button.clicked.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self) -> None:
        new = self._new.text().strip()
        if new != self._repeat.text().strip():
            self._error.setText("PIN-koderna stämmer inte överens.")
            return
        ok, message = self._store.set_pin(new, current_pin=self._current.text().strip())
        if not ok:
            self._error.setText(message)
            return
        self._error.setText("")
        self._status.setText(self._store.describe())
        QMessageBox.information(self, "PIN-skydd", message)
        self.accept()

    def _remove(self) -> None:
        ok, message = self._store.clear(current_pin=self._current.text().strip())
        if not ok:
            self._error.setText(message)
            return
        self._error.setText("")
        self._status.setText(self._store.describe())
        QMessageBox.information(self, "PIN-skydd", message)
        self.accept()


__all__ = ["PinDialog", "PinSettingsDialog"]
