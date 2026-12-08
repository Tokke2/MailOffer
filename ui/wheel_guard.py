#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ui/wheel_guard.py – Mushjulsskydd för EmailApp (PyQt6)

Version: 3.1 – MUSHJULET STYR ALDRIG EN RULLGARDINSMENY (GLASTYP)
               OCH INTE HELLER OMARKERADE TEXTFÄLT

Beteende:
  - Alla textfält (QLineEdit, QTextEdit, QPlainTextEdit, QTextBrowser) samt
    övriga värdekänsliga inmatningsfält (QSpinBox, QDoubleSpinBox,
    QDateEdit, QTimeEdit, QDateTimeEdit, QSlider, QDial) ignoreras vid
    mushjulsskroll så länge de INTE är specifikt markerade.
  - När ett sådant omarkerat fält skrollas över skickas skrollningen vidare
    till närmaste skrollbara sidbehållare (QScrollArea) så att sidan rullar
    vidare utan att fastna i textfält eller råka ändra rullmenyval.
  - **Rullgardinsmenyer styrs ALDRIG av mushjulet** – inte ens efter ett
    klick och inte ens med listan öppen. Valet görs med klick i listan
    eller med piltangenterna; hjulet skrollar alltid sidan i stället, så
    att glastypen inte kan ändras av misstag när man scrollar.
  - Textfält som användaren klickat i fungerar som vanligt: hjulet
    skrollar fältets eget innehåll.
  - Vänsterklick på passiv sidbakgrund (kort, etikett utan länk/buddy,
    skrollyta) avmarkerar fokuserat textfält/rullmeny, och pågående
    sidskroll utanför ett markerat fält hindrar fältet från att kapa
    skrollningen när det glider in under muspekaren.

Installeras av main.pyw (steg 9.6) och MainWindow (idempotent).

FIL: ui/wheel_guard.py
"""

from __future__ import annotations

import logging
import time
from typing import Optional

try:
    from PyQt6.QtCore import QEvent, QObject, Qt
    from PyQt6.QtGui import QWindow
    from PyQt6.QtWidgets import (
        QAbstractButton,
        QAbstractItemView,
        QAbstractScrollArea,
        QAbstractSlider,
        QAbstractSpinBox,
        QApplication,
        QComboBox,
        QDial,
        QFrame,
        QGroupBox,
        QLabel,
        QLineEdit,
        QMenu,
        QMenuBar,
        QPlainTextEdit,
        QScrollArea,
        QScrollBar,
        QTabBar,
        QTextBrowser,
        QTextEdit,
        QToolBar,
        QWidget,
    )

    HAS_QT = True
except Exception:  # pragma: no cover - miljö utan libGL/QtWidgets
    HAS_QT = False
    QObject = object  # type: ignore[misc,assignment]
    QEvent = None  # type: ignore[assignment]
    Qt = None  # type: ignore[assignment]
    QWindow = ()  # type: ignore[assignment]
    QAbstractScrollArea = ()  # type: ignore[assignment]
    QApplication = None  # type: ignore[assignment]

log = logging.getLogger(__name__)

# Antal pixlar som skrollas per standardsteg (120 angleDelta ≈ 40 px)
_WHEEL_STEP_PX = 40

# Tidsfönster (sekunder) under vilket en aktiv sidskroll som startats utanför
# ett fokuserat fält inte kapas om fältet glider in under muspekaren.
_PAGE_SCROLL_GRACE_S = 0.35

# Ett VÄRDEfält (rullmeny, spinnruta, reglage) får bara ändra sitt värde med
# mushjulet om användaren nyss klickat på det (eller har listan öppen).
# Detta stoppar klassikern "glastypen snurrar när man scrollar sidan".
_INPUT_GRACE_S = 1.2

# Klasser vars mushjul ALDRIG får ändra ett värde utan att användaren först
# klickat på dem. QAbstractItemView (listor/träd) ingår sedan v3.0 – annars
# kunde en lista under muspekaren "äta" skrollningen så att sidan stod still.
_GUARDED_CLASS_NAMES = frozenset(
    {
        "QComboBox",
        "ClickableComboBox",
        "QAbstractItemView",
        "QListWidget",
        "QTreeWidget",
        "QTableWidget",
        "QListView",
        "QTreeView",
        "QTableView",
        "QColumnView",
        "QLineEdit",
        "QTextEdit",
        "QPlainTextEdit",
        "QTextBrowser",
        "QDial",
        "QSpinBox",
        "QDoubleSpinBox",
        "QDateTimeEdit",
        "QTimeEdit",
        "QDateEdit",
        "QSlider",
    }
)

_TEXT_FIELD_CLASS_NAMES = frozenset(
    {
        "QLineEdit",
        "QTextEdit",
        "QPlainTextEdit",
        "QTextBrowser",
    }
)

_guard_instance: Optional[object] = None


class _WheelGuard(QObject):  # type: ignore[misc]
    """Globalt event-filter: ignorera omarkerade textfält & rullmenyer vid skroll."""

    def __init__(self, parent: Optional[object] = None) -> None:
        if HAS_QT:
            super().__init__(parent)  # type: ignore[arg-type]
        self._page_scroll_until: float = 0.0
        # id(kontroll) -> monotonic-tid för senaste klick (styr värdefält).
        self._recent_inputs: dict = {}

    def eventFilter(self, obj: object, event: object) -> bool:  # noqa: N802 - Qt API
        if event is None:
            return False
        try:
            etype = event.type()
        except Exception:
            return False

        if HAS_QT:
            wheel_type = QEvent.Type.Wheel
            press_type = QEvent.Type.MouseButtonPress
        else:
            wheel_type = 31  # QEvent::Wheel
            press_type = 2   # QEvent::MouseButtonPress

        if etype == wheel_type:
            try:
                return self._handle_wheel(obj, event)
            except Exception:
                log.debug("wheel_guard: fel vid mushjulshantering", exc_info=True)
                return False

        if etype == press_type:
            try:
                return self._handle_mouse_press(obj, event)
            except Exception:
                log.debug("wheel_guard: fel vid klickhantering", exc_info=True)
                return False

        return False

    def _handle_wheel(self, obj: object, event: object) -> bool:
        """Hantera mushjulshändelse. True = konsumera (fältet ignoreras).

        Regler (v3.1):
        * Rullgardinsmenyer (glastyp m.fl.) ändrar ALDRIG val av mushjulet
          – varken efter klick eller med öppen lista. Skrollen går alltid
          vidare till sidan; valet görs med klick eller piltangenter.
        * Övriga värdefält (spinnrutor, reglage) ändrar ALDRIG värde av
          mushjulet – bara av ett nyss gjort klick.
        * Textfält som användaren själv klickat i får skrolla sitt eget
          innehåll; är innehållet redan i toppen/botten går skrollen vidare
          till sidan (ingen "död" skroll).
        * Allt annat (tomma ytor, etiketter, listor) skickar skrollen till
          närmaste skrollbara behållare.
        """
        # Hoppa över QWindow-nivån så att QWidgetWindow levererar till rätt QWidget.
        if HAS_QT and isinstance(obj, QWindow):
            return False

        target = obj if self._is_widget_like(obj) else self._widget_under_cursor(event)
        if target is None:
            return False

        control = self._resolve_guarded_widget(target)
        now = time.monotonic()
        delta_y, delta_x = self._extract_deltas(event)

        if control is None:
            # Användaren skrollar direkt på sidan/listan utanför textfält/rullmeny.
            # Markera att en sidskroll pågår så att ett fält som glider in under
            # muspekaren inte kapar skrollningen.
            focused = self._focused_guarded_widget()
            if focused is not None and not self._cursor_inside_widget(focused, event):
                self._page_scroll_until = now + _PAGE_SCROLL_GRACE_S
            return False

        self._ensure_no_wheel_focus(control)

        # 1) Rullgardinsmeny (även med öppen lista): mushjulet får ALDRIG
        #    byta val. Annars ändras glastypen av misstag när sidan scrollas
        #    och pekaren glider över fältet. Skrollen går till sidan i
        #    stället – valet görs med klick eller piltangenter.
        if self._is_combo_control(control):
            self._forward_wheel(control, event, delta_y, delta_x, now)
            return True
        if self._is_combo_popup_open(control) or self._in_popup(control):
            return False

        # 2) Övriga värdefält (spinnruta, reglage): bara ett nyss gjort klick
        #    får styra värdet.
        if self._is_value_control(control):
            if self._recent_input(control, now):
                return False
            self._forward_wheel(control, event, delta_y, delta_x, now)
            return True

        # 3) Textfält som användaren själv klickat i (eller fokuserat via Tab)
        #    får skrolla sitt eget innehåll – men bara om det finns mer att
        #    skrolla; annars går skrollen vidare till sidan.
        if self._is_specifically_selected(control, now=now):
            can_scroll = self._can_scroll_self(control, delta_y, delta_x)
            if can_scroll is not False:
                # Fältet äger sin egen skroll (eller så kan det inte avgöras).
                return False
            # Fältet står redan i toppen/botten – låt sidan ta över.
            self._forward_wheel(control, event, delta_y, delta_x, now)
            return True

        # 4) Omarkerat textfält: ignorera fältet, skrolla sidan.
        if now < self._page_scroll_until:
            self._page_scroll_until = now + _PAGE_SCROLL_GRACE_S
        self._forward_wheel(control, event, delta_y, delta_x, now)
        return True

    def _forward_wheel(
        self,
        control: object,
        event: object,
        delta_y: int,
        delta_x: int,
        now: float,
    ) -> None:
        """Skicka skrollen vidare till närmaste skrollbara behållare."""
        scroll_area = self._find_scroll_area(control, event)
        if scroll_area is None:
            return
        # Om behållaren redan står i toppen/botten går skrollen vidare uppåt
        # i hierarkin i stället för att bli en "död" skroll.
        if not self._can_scroll_in_direction(scroll_area, delta_y, delta_x):
            outer = self._find_scroll_area(scroll_area, event)
            if outer is not None and outer is not scroll_area:
                scroll_area = outer
        self._scroll_area(scroll_area, event)
        self._page_scroll_until = now + _PAGE_SCROLL_GRACE_S

    def _handle_mouse_press(self, obj: object, event: object) -> bool:
        """Avmarkera fokuserat textfält/rullmeny vid vänsterklick på passiv bakgrund."""
        if HAS_QT and isinstance(obj, QWindow):
            return False

        self._page_scroll_until = 0.0

        try:
            button = event.button()
        except Exception:
            return False

        left_btn = Qt.MouseButton.LeftButton if HAS_QT else 1
        if button != left_btn:
            return False

        # Ett klick på ett värdefält (t.ex. glastyp-rullmenyn) är användarens
        # explicita val: först då får mushjulet ändra värdet – och bara en
        # kort stund framåt (_INPUT_GRACE_S).
        try:
            control = self._resolve_guarded_widget(obj)
        except Exception:
            control = None
        if control is not None and not self._is_combo_control(control) and self._is_value_control(control):
            now = time.monotonic()
            # Bara det senast klickade fältet får styras av hjulet.
            self._recent_inputs.clear()
            self._recent_inputs[id(control)] = now
        else:
            # Ett klick utanför värdefältet avmarkerar dem direkt – annars
            # skulle glastypen fortfarande kunna snurra strax efteråt.
            self._recent_inputs.clear()

        if not self._is_passive_background(obj):
            return False

        focused = self._focused_guarded_widget()
        if focused is None:
            return False

        try:
            if HAS_QT and isinstance(obj, QWidget) and isinstance(focused, QWidget):
                if obj.window() is not focused.window():
                    return False
            focus_leaf = QApplication.focusWidget() if (HAS_QT and QApplication is not None) else focused
            if focus_leaf is not None:
                focus_leaf.clearFocus()
            focused.clearFocus()
        except Exception:
            pass
        return False

    @staticmethod
    def _is_widget_like(obj: object) -> bool:
        if obj is None:
            return False
        if HAS_QT and isinstance(obj, QWidget):
            return True
        return type(obj).__name__ in _GUARDED_CLASS_NAMES or hasattr(obj, "parent")

    @staticmethod
    def _widget_under_cursor(event: object) -> Optional[object]:
        if QApplication is None:
            return None
        try:
            point = event.globalPosition().toPoint()
        except Exception:
            return None
        try:
            return QApplication.widgetAt(point)
        except Exception:
            return None

    @classmethod
    def _is_sensitive(cls, widget: object) -> bool:
        """True för alla rullmenyer, textfält och värdekänsliga inmatningsfält."""
        if widget is None:
            return False
        name = type(widget).__name__
        if name in _GUARDED_CLASS_NAMES:
            return True
        if not HAS_QT:
            return False
        try:
            if isinstance(
                widget,
                (
                    QComboBox,
                    QLineEdit,
                    QTextEdit,
                    QPlainTextEdit,
                    QTextBrowser,
                    QAbstractSpinBox,
                    QDial,
                ),
            ):
                return True
            if isinstance(widget, QAbstractSlider) and not isinstance(
                widget, QScrollBar
            ):
                return True
            # Listor/träd/tabeller: mushjulet får inte byta radval i förbigående.
            if isinstance(widget, QAbstractItemView):
                return True
        except Exception:
            pass
        return False

    @staticmethod
    def _is_text_scroll_widget(widget: object) -> bool:
        """True om widgeten själv är ett flerradigt textfält (ej sidans QScrollArea)."""
        if widget is None:
            return False
        if type(widget).__name__ in _TEXT_FIELD_CLASS_NAMES:
            return True
        if HAS_QT:
            try:
                return isinstance(widget, (QTextEdit, QPlainTextEdit, QTextBrowser))
            except Exception:
                return False
        return False

    @staticmethod
    def _is_page_scroll_container(widget: object) -> bool:
        """True för en yttre skrollbehållare (QScrollArea) men INTE ett textfält."""
        if widget is None:
            return False
        if type(widget).__name__ in ("QScrollArea", "DummyScrollArea"):
            return True
        if HAS_QT:
            try:
                if isinstance(widget, QScrollArea):
                    return True
                if isinstance(widget, QAbstractScrollArea) and not isinstance(
                    widget, (QTextEdit, QPlainTextEdit, QTextBrowser, QAbstractItemView)
                ):
                    return True
            except Exception:
                return False
        return False

    @classmethod
    def _resolve_guarded_widget(cls, widget: object) -> Optional[object]:
        """Hitta yttersta skyddade kontroll (t.ex. ClickableComboBox eller QTextEdit
        när händelsen träffar dess inre lineEdit() eller viewport()).
        """
        current = widget
        found: Optional[object] = None
        for _ in range(8):
            if current is None:
                break
            if cls._is_page_scroll_container(current):
                break
            if cls._is_sensitive(current):
                found = current
            try:
                parent = current.parent()
            except Exception:
                break
            if parent is current:
                break
            current = parent
        return found

    @staticmethod
    def _is_combo_control(widget: object) -> bool:
        """True för rullgardinsmenyer – de får aldrig styras av mushjulet."""
        if widget is None:
            return False
        if type(widget).__name__ in ("QComboBox", "ClickableComboBox"):
            return True
        if not HAS_QT:
            return False
        try:
            return isinstance(widget, QComboBox)
        except Exception:
            return False

    @classmethod
    def _is_value_control(cls, widget: object) -> bool:
        """True för fält där mushjulet *ändrar ett värde* (combo/spin/slider/dial)."""
        if widget is None:
            return False
        # Klassnamn fungerar även i miljöer utan Qt (tester/stubbar).
        if type(widget).__name__ in (
            "QComboBox",
            "ClickableComboBox",
            "QSpinBox",
            "QDoubleSpinBox",
            "QSlider",
            "QDial",
        ):
            return True
        if not HAS_QT:
            return False
        try:
            if isinstance(widget, QComboBox):
                return True
            if isinstance(widget, (QAbstractSpinBox, QDial)):
                return True
            if isinstance(widget, QAbstractSlider) and not isinstance(
                widget, QScrollBar
            ):
                return True
        except Exception:
            pass
        return False

    @classmethod
    def _in_popup(cls, widget: object) -> bool:
        """True om widgeten *syns* i en popup (t.ex. en öppen rullmenylista).

        En QComboBox bär alltid med sig en osynlig vy (combo.view()) som har
        popup-flaggan – den får aldrig räknas som en öppen lista, för då
        skulle hjul över glastyp-fältet gå rakt in i Qt och byta värde.
        """
        if not HAS_QT:
            return False
        current = widget
        for _ in range(12):
            if current is None:
                return False
            try:
                if isinstance(current, QWidget) and current.isWindow():
                    if not current.isVisible():
                        return False
                    # Fönstertypen ligger i de låga bitarna – en vanlig
                    # QWidget-flagga (0x8) får inte tolkas som popup.
                    kind = int(current.windowFlags()) & int(
                        Qt.WindowType.WindowType_Mask
                    )
                    return kind == int(Qt.WindowType.Popup)
            except Exception:
                return False
            try:
                current = current.parentWidget()
            except Exception:
                return False
        return False

    def _recent_input(self, control: object, now: float) -> bool:
        """True om användaren klickat på fältet inom ``_INPUT_GRACE_S``."""
        stamp = self._recent_inputs.get(id(control))
        if stamp is None:
            return False
        if now - stamp > _INPUT_GRACE_S:
            self._recent_inputs.pop(id(control), None)
            return False
        return True

    @staticmethod
    def _can_scroll_self(
        widget: object, delta_y: int, delta_x: int
    ) -> Optional[bool]:
        """True/False om *widgeten själv* kan skrolla i mushjulets riktning.

        ``None`` betyder "kan inte avgöras" (t.ex. en teststubbe utan
        skrollister) – då lämnas händelsen vidare orörd till Qt.
        """
        has_bar = False
        try:
            vbar = widget.verticalScrollBar()  # type: ignore[attr-defined]
            has_bar = vbar is not None
        except Exception:
            vbar = None
        try:
            hbar = widget.horizontalScrollBar()  # type: ignore[attr-defined]
            has_bar = has_bar or hbar is not None
        except Exception:
            hbar = None
        if not has_bar:
            return None
        try:
            if delta_y < 0 and vbar is not None and vbar.value() < vbar.maximum():
                return True
            if delta_y > 0 and vbar is not None and vbar.value() > vbar.minimum():
                return True
            if delta_x < 0 and hbar is not None and hbar.value() < hbar.maximum():
                return True
            if delta_x > 0 and hbar is not None and hbar.value() > hbar.minimum():
                return True
        except Exception:
            return False
        return False

    @staticmethod
    def _is_combo_popup_open(control: object) -> bool:
        is_combo = type(control).__name__ in ("QComboBox", "ClickableComboBox")
        if HAS_QT and not is_combo:
            try:
                is_combo = isinstance(control, QComboBox)
            except Exception:
                is_combo = False
        if not is_combo:
            return False
        try:
            view = control.view()  # type: ignore[attr-defined]
            return bool(view is not None and view.isVisible())
        except Exception:
            return False

    def _is_specifically_selected(
        self, control: object, *, now: Optional[float] = None
    ) -> bool:
        """True endast om fältet/rullmenyn är specifikt markerad av användaren."""
        try:
            if hasattr(control, "isEnabled") and not control.isEnabled():  # type: ignore[attr-defined]
                return False
        except Exception:
            return False

        # En rullgardinsmeny blir aldrig markerad för mushjulet – varken av
        # klick eller av en öppen lista. Valet görs med klick/piltangenter.
        if self._is_combo_control(control):
            return False

        ts = time.monotonic() if now is None else now
        if ts < self._page_scroll_until:
            return False

        try:
            if hasattr(control, "hasFocus") and control.hasFocus():  # type: ignore[attr-defined]
                return True
        except Exception:
            pass

        # Sammansatta kontroller: redigerbar QComboBox/ClickableComboBox, QSpinBox, QTextEdit
        for sub_attr in ("lineEdit", "viewport"):
            try:
                getter = getattr(control, sub_attr, None)
                sub = getter() if callable(getter) else None
                if sub is not None and hasattr(sub, "hasFocus") and sub.hasFocus():
                    return True
            except Exception:
                pass

        return False

    @staticmethod
    def _ensure_no_wheel_focus(control: object) -> None:
        """Förhindra att Qt ger fokus automatiskt enbart av mushjulet (WheelFocus)."""
        if not HAS_QT:
            return
        targets = [control]
        try:
            getter = getattr(control, "lineEdit", None)
            sub = getter() if callable(getter) else None
            if sub is not None:
                targets.append(sub)
        except Exception:
            pass
        for item in targets:
            try:
                if (
                    isinstance(item, QWidget)
                    and item.focusPolicy() == Qt.FocusPolicy.WheelFocus
                ):
                    item.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            except Exception:
                pass

    @classmethod
    def _focused_guarded_widget(cls) -> Optional[object]:
        if not HAS_QT or QApplication is None:
            return None
        try:
            fw = QApplication.focusWidget()
        except Exception:
            return None
        if fw is None:
            return None
        return cls._resolve_guarded_widget(fw)

    @staticmethod
    def _cursor_inside_widget(widget: object, event: object) -> bool:
        if not HAS_QT or not isinstance(widget, QWidget):
            return False
        try:
            gpos = event.globalPosition().toPoint()  # type: ignore[attr-defined]
            local = widget.mapFromGlobal(gpos)
            return bool(widget.rect().contains(local))
        except Exception:
            return False

    @classmethod
    def _is_passive_background(cls, obj: object) -> bool:
        """True om klicket skedde på passiv bakgrund (kort/ram/etikett/skrollyta)."""
        if obj is None:
            return False
        if not HAS_QT:
            return type(obj).__name__ in ("QFrame", "QWidget", "QScrollArea", "DummyBackground")
        if not isinstance(obj, QWidget):
            return False

        current: Optional[QWidget] = obj
        for _ in range(8):
            if current is None:
                break
            if isinstance(current, QScrollArea):
                return True
            if cls._is_sensitive(current):
                return False
            if isinstance(
                current,
                (
                    QAbstractButton,
                    QAbstractItemView,
                    QScrollBar,
                    QTabBar,
                    QMenu,
                    QMenuBar,
                    QToolBar,
                ),
            ):
                return False
            if isinstance(current, QGroupBox) and current.isCheckable():
                return False
            if isinstance(current, QLabel):
                if current.buddy() is not None:
                    return False
                flags = current.textInteractionFlags()
                if flags & Qt.TextInteractionFlag.TextSelectableByMouse:
                    return False
                if "<a " in (current.text() or "").lower():
                    return False
            elif not isinstance(current, (QFrame, QGroupBox)):
                # Vanlig QWidget med aktivt ClickFocus behandlas som interaktiv kontroll
                if current.focusPolicy() & Qt.FocusPolicy.ClickFocus:
                    return False
            if current.isWindow():
                break
            current = current.parentWidget()
        return True

    @classmethod
    def _find_scroll_area(
        cls, widget: object, event: Optional[object] = None
    ) -> Optional[object]:
        """Hitta lämplig föräldra-QScrollArea ovanför `widget` (max 40 nivåer).

        Om nästlade skrollområden finns väljs i första hand det innersta som
        faktiskt kan skrolla vidare i mushjulets riktning, annars det närmaste.
        """
        delta_y, delta_x = cls._extract_deltas(event)
        current = widget
        fallback: Optional[object] = None
        for _ in range(40):
            try:
                current = current.parent()  # type: ignore[attr-defined]
            except Exception:
                break
            if current is None:
                break
            if cls._is_text_scroll_widget(current):
                continue
            if cls._is_page_scroll_container(current) or (
                not HAS_QT and hasattr(current, "verticalScrollBar")
            ):
                if fallback is None:
                    fallback = current
                if cls._can_scroll_in_direction(current, delta_y, delta_x):
                    return current
        return fallback

    @staticmethod
    def _extract_deltas(event: Optional[object]) -> tuple[int, int]:
        if event is None:
            return (0, 0)
        try:
            delta = event.angleDelta()  # type: ignore[attr-defined]
            dy, dx = int(delta.y()), int(delta.x())
            if dy or dx:
                return (dy, dx)
        except Exception:
            pass
        try:
            pdelta = event.pixelDelta()  # type: ignore[attr-defined]
            return (int(pdelta.y()), int(pdelta.x()))
        except Exception:
            return (0, 0)

    @staticmethod
    def _can_scroll_in_direction(
        scroll_area: object, delta_y: int, delta_x: int
    ) -> bool:
        try:
            if delta_y != 0:
                vbar = scroll_area.verticalScrollBar()  # type: ignore[attr-defined]
                if vbar is not None:
                    val = vbar.value()
                    if delta_y < 0 and val < vbar.maximum():
                        return True
                    if delta_y > 0 and val > vbar.minimum():
                        return True
            if delta_x != 0:
                hbar = scroll_area.horizontalScrollBar()  # type: ignore[attr-defined]
                if hbar is not None:
                    val = hbar.value()
                    if delta_x < 0 and val < hbar.maximum():
                        return True
                    if delta_x > 0 and val > hbar.minimum():
                        return True
        except Exception:
            pass
        return False

    @classmethod
    def _scroll_pixels(cls, angle_delta: int) -> int:
        if angle_delta == 0:
            return 0
        px = round((angle_delta / 120.0) * _WHEEL_STEP_PX)
        if px == 0:
            return 1 if angle_delta > 0 else -1
        return px

    @classmethod
    def _scroll_area(cls, scroll_area: object, event: object) -> None:
        """Skrolla skrollområdet symmetriskt i mushjulets riktning."""
        angle_y = angle_x = 0
        pixel_y = pixel_x = 0
        try:
            delta = event.angleDelta()  # type: ignore[attr-defined]
            angle_y = int(delta.y())
            angle_x = int(delta.x())
        except Exception:
            pass
        if not angle_y and not angle_x:
            try:
                pdelta = event.pixelDelta()  # type: ignore[attr-defined]
                pixel_y = int(pdelta.y())
                pixel_x = int(pdelta.x())
            except Exception:
                return

        if angle_y or pixel_y:
            try:
                vbar = scroll_area.verticalScrollBar()  # type: ignore[attr-defined]
            except Exception:
                vbar = None
            if vbar is not None:
                step = cls._scroll_pixels(angle_y) if angle_y else pixel_y
                vbar.setValue(vbar.value() - step)
                return

        if angle_x or pixel_x:
            try:
                hbar = scroll_area.horizontalScrollBar()  # type: ignore[attr-defined]
            except Exception:
                hbar = None
            if hbar is not None:
                step = cls._scroll_pixels(angle_x) if angle_x else pixel_x
                hbar.setValue(hbar.value() - step)


def install_wheel_guard(app: Optional[object] = None) -> bool:
    """Installera mushjulsskyddet på applikationen (idempotent)."""
    global _guard_instance
    if _guard_instance is not None:
        return True
    if app is None and HAS_QT and QApplication is not None:
        app = QApplication.instance()
    if app is None:
        return False
    _guard_instance = _WheelGuard(app)
    app.installEventFilter(_guard_instance)  # type: ignore[attr-defined]
    log.debug("Mushjulsskydd installerat (wheel guard v2.0).")
    return True


def wheel_guard_installed() -> bool:
    """True om skyddet redan är installerat."""
    return _guard_instance is not None


def reset_wheel_guard() -> None:
    """Avregistrera och rensa instansen (används i tester)."""
    global _guard_instance
    if _guard_instance is not None and HAS_QT and QApplication is not None:
        try:
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(_guard_instance)  # type: ignore[arg-type]
        except Exception:
            pass
    _guard_instance = None


__all__ = [
    "install_wheel_guard",
    "wheel_guard_installed",
    "reset_wheel_guard",
    "_WheelGuard",
    "_WHEEL_STEP_PX",
]
