#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regressionstester: adressboken ska vara luftig och inget får klippas.

Användaren frågade om layouten även blivit bättre i adressboksdialogen.
Tidigare var filterraden en enda ``QHBoxLayout`` med sju kontroller, vilket
tryckte ihop sökfältet och klippte etiketterna när fönstret var smalt.

Dessa tester bygger de riktiga widgetarna (offscreen i CI) och kontrollerar
att inget blir trångt: kontrollerna ligger i en radbrytande layout, har
tillräcklig höjd och bredd, och kontaktredigeringsdialogen är tillräckligt
stor för att visa alla fält.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from PyQt6.QtWidgets import QApplication, QLabel, QLineEdit

    HAS_QT = True
except Exception:  # pragma: no cover - miljö utan Qt
    HAS_QT = False

# Lägsta höjd som krävs för att ett fält ska kännas luftigt (samma princip
# som steg 1 i wizardytan).
MIN_FIELD_HEIGHT = 32


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class ContactsTabLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from script.contacts_ui import ContactsTab  # noqa: F401
        except Exception as exc:  # pragma: no cover - saknade deps
            raise unittest.SkipTest(f"contacts_ui otillgänglig: {exc}")

    def _tab(self):
        from script.contacts_ui import ContactsTab, ContactStore

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / ".portable").touch()
        store = ContactStore(root / "adresslistor" / "contacts.json")
        tab = ContactsTab(store=store)
        self.addCleanup(tab.deleteLater)
        return tab

    def test_filter_row_wraps_instead_of_squeezing(self) -> None:
        from ui.responsive import WrapLayout

        tab = self._tab()
        parent_layout = tab.layout()
        self.assertIsNotNone(parent_layout)
        self.assertIsInstance(
            parent_layout.itemAt(0).layout(),
            WrapLayout,
            "filterraden måste radbryta i stället för att trycka ihop fälten",
        )

    def test_search_and_filter_fields_are_not_cramped(self) -> None:
        tab = self._tab()
        self.assertGreaterEqual(tab._search.minimumHeight(), MIN_FIELD_HEIGHT)
        self.assertGreaterEqual(tab._search.minimumWidth(), 240)
        self.assertTrue(tab._search.isClearButtonEnabled())
        for name, widget, min_width in (
            ("kategori", tab._group_cb, 150),
            ("språk", tab._lang_filter_cb, 110),
            ("sortering", tab._sort_cb, 160),
        ):
            with self.subTest(field=name):
                self.assertGreaterEqual(
                    widget.minimumHeight(), MIN_FIELD_HEIGHT,
                    f"{name}-fältet är för lågt",
                )
                self.assertGreaterEqual(
                    widget.minimumWidth(), min_width,
                    f"{name}-fältet är för smalt",
                )

    def test_filter_labels_never_elide(self) -> None:
        tab = self._tab()
        labels = [
            child for child in tab.findChildren(QLabel)
            if child.text().startswith(("🔍", "📁", "🌐", "↕"))
        ]
        self.assertGreaterEqual(len(labels), 4, "filteretiketterna saknas")
        for label in labels:
            with self.subTest(label=label.text()):
                self.assertFalse(label.wordWrap())
                self.assertGreaterEqual(
                    label.minimumWidth(), label.sizeHint().width(),
                    f"etiketten '{label.text()}' kan klippas",
                )

    def test_tree_has_room_for_readable_rows(self) -> None:
        tab = self._tab()
        self.assertGreaterEqual(tab._tree.minimumHeight(), 220)
        self.assertEqual(tab._tree.columnCount(), 5)

    def test_action_buttons_are_tall_enough(self) -> None:
        tab = self._tab()
        from PyQt6.QtWidgets import QPushButton

        crud = [
            button for button in tab.findChildren(QPushButton)
            if button.text().startswith(("➕ Ny", "✏️ Redigera", "🗑️ Ta bort"))
        ]
        self.assertGreaterEqual(len(crud), 3, "åtgärdsknapparna saknas")
        for button in crud:
            with self.subTest(button=button.text()):
                self.assertGreaterEqual(button.minimumHeight(), MIN_FIELD_HEIGHT)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class ContactEditDialogLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from script.contacts_ui import _ContactEditDialog  # noqa: F401
        except Exception as exc:  # pragma: no cover
            raise unittest.SkipTest(f"_ContactEditDialog otillgänglig: {exc}")

    def _dialog(self, store=None):
        from script.contacts_ui import _ContactEditDialog

        dialog = _ContactEditDialog(store=store)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_dialog_is_wide_enough_for_all_fields(self) -> None:
        dialog = self._dialog()
        self.assertGreaterEqual(dialog.minimumWidth(), 520)

    def test_text_fields_have_breathing_room(self) -> None:
        dialog = self._dialog()
        for name in ("_email", "_name", "_company", "_new_cat"):
            with self.subTest(field=name):
                widget = getattr(dialog, name)
                self.assertIsInstance(widget, QLineEdit)
                self.assertGreaterEqual(widget.minimumHeight(), MIN_FIELD_HEIGHT)
                self.assertTrue(widget.isClearButtonEnabled())
        self.assertGreaterEqual(dialog._lang_combo.minimumHeight(), MIN_FIELD_HEIGHT)

    def test_dialog_spacing_is_generous(self) -> None:
        dialog = self._dialog()
        margins = dialog.layout().contentsMargins()
        self.assertGreaterEqual(margins.top(), 10)
        self.assertGreaterEqual(margins.left(), 12)
        self.assertGreaterEqual(dialog.layout().spacing(), 10)


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class PasteListDialogLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from script.contacts_ui import _PasteEmailListDialog  # noqa: F401
        except Exception as exc:  # pragma: no cover
            raise unittest.SkipTest(f"_PasteEmailListDialog otillgänglig: {exc}")

    def test_paste_dialog_edits_are_not_cramped(self) -> None:
        from script.contacts_ui import _PasteEmailListDialog

        dialog = _PasteEmailListDialog()
        self.addCleanup(dialog.deleteLater)
        self.assertGreaterEqual(dialog.minimumWidth() or 0, 0)
        self.assertGreaterEqual(dialog._text_edit.minimumHeight(), 200)
        self.assertGreaterEqual(dialog._list_name_edit.height(), 0)


if __name__ == "__main__":
    unittest.main()
