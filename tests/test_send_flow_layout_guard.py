#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F66) Regressionsprov för ``isAncestorOf(QFormLayout)``.

Felet som låg i den aktiva felloggen (18 gånger, 2026-12-15):

    File "ui/main_window.py", line 10769, in _in_send_flow
    TypeError: isAncestorOf(self, child: Self, /): argument 1 has
    unexpected type 'QFormLayout'

``_apply_air_spacing`` skickar in **layouter** (``findChildren(QFormLayout)``)
till ``_in_send_flow``, men ``QWidget.isAncestorOf`` kräver en widget. Det
kastade inte bara ett fel – det avbröt hela luftberäkningen, så formulärraderna
fick aldrig sin luft och felet upprepades vid varje storleksändring.

Här plockas funktionen ut ur ``ui/main_window.py`` med ``ast`` och körs mot
falska Qt-objekt. Då testas beteendet (inte bara texten i filen) trots att
PyQt6 inte går att importera i sandlådan.
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "ui" / "main_window.py"


class _FakeWidget:
    """Minsta möjliga QWidget – bara det ``_in_send_flow`` rör."""

    def __init__(self, name: str = "widget") -> None:
        self.name = name

    def __repr__(self) -> str:  # pragma: no cover - bara felsökning
        return f"<{self.name}>"


class _FakeLayout:
    """Minsta möjliga QFormLayout: en layout, alltså *inte* en widget."""

    def __init__(self, owner=None) -> None:
        self._owner = owner

    def parentWidget(self):
        return self._owner


class _LayoutWithoutParent:
    """Layout som redan kopplats loss – ingen ``parentWidget`` kvar."""


class _FakeSendTab(_FakeWidget):
    def __init__(self) -> None:
        super().__init__("send_tab")
        self.descendants: set[_FakeWidget] = set()

    def isAncestorOf(self, child) -> bool:  # noqa: N802 - Qt-namn
        # Exakt det beteende som gav TypeError i skarpt läge:
        if not isinstance(child, _FakeWidget):
            raise TypeError(
                "isAncestorOf(self, child: Self, /): argument 1 has "
                f"unexpected type '{type(child).__name__}'"
            )
        return child in self.descendants


class _Log:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def debug(self, message, *args, **kwargs) -> None:
        self.messages.append(str(message))


def _load_in_send_flow():
    """Hämta ``MainWindow._in_send_flow`` som en fristående funktion."""
    tree = ast.parse(SOURCE_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "MainWindow":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "_in_send_flow":
                    function = item
                    break
            else:  # pragma: no cover - skyddar mot att metoden döps om
                raise AssertionError("_in_send_flow saknas i MainWindow")
            break
    else:  # pragma: no cover
        raise AssertionError("MainWindow saknas i ui/main_window.py")

    # Typannoteringar (Any, QWidget) ska inte behöva importeras.
    for arg in function.args.args + function.args.kwonlyargs:
        arg.annotation = None
    if function.args.vararg is None:
        pass
    function.returns = None
    function.decorator_list = []
    module = ast.Module(body=[function], type_ignores=[])
    ast.fix_missing_locations(module)
    code = compile(module, str(SOURCE_PATH), "exec")

    log = _Log()
    namespace = {"QWidget": _FakeWidget, "log": log}
    exec(code, namespace)  # noqa: S102 - testets hela poäng
    return namespace["_in_send_flow"], log


class SendFlowLayoutGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.in_send_flow, cls.log = _load_in_send_flow()

    def setUp(self) -> None:
        self.send_tab = _FakeSendTab()
        self.inside = _FakeWidget("inne")
        self.outside = _FakeWidget("ute")
        self.send_tab.descendants.add(self.inside)

    # ── själva buggen ────────────────────────────────────────────
    def test_form_layout_does_not_raise(self) -> None:
        layout = _FakeLayout(self.outside)
        self.assertFalse(self.in_send_flow(layout, self.send_tab))

    def test_form_layout_owned_by_send_tab_is_in_send_flow(self) -> None:
        layout = _FakeLayout(self.send_tab)
        self.assertTrue(self.in_send_flow(layout, self.send_tab))

    def test_form_layout_owned_by_widget_inside_send_tab(self) -> None:
        layout = _FakeLayout(self.inside)
        self.assertTrue(self.in_send_flow(layout, self.send_tab))

    def test_detached_layout_is_not_in_send_flow(self) -> None:
        self.assertFalse(self.in_send_flow(_LayoutWithoutParent(), self.send_tab))

    def test_layout_with_none_owner_is_not_in_send_flow(self) -> None:
        self.assertFalse(self.in_send_flow(_FakeLayout(None), self.send_tab))

    # ── widgetar fungerar som förut ──────────────────────────────
    def test_plain_widget_inside_send_tab(self) -> None:
        self.assertTrue(self.in_send_flow(self.inside, self.send_tab))

    def test_plain_widget_outside_send_tab(self) -> None:
        self.assertFalse(self.in_send_flow(self.outside, self.send_tab))

    def test_send_tab_itself_counts_as_send_flow(self) -> None:
        self.assertTrue(self.in_send_flow(self.send_tab, self.send_tab))

    def test_missing_send_tab_is_never_send_flow(self) -> None:
        self.assertFalse(self.in_send_flow(self.inside, None))

    # ── borttagna Qt-objekt ──────────────────────────────────────
    def test_deleted_widget_falls_back_to_compact(self) -> None:
        class _Deleted(_FakeWidget):
            def __repr__(self):  # pragma: no cover
                return "<deleted>"

        tab = _FakeSendTab()

        def boom(child):  # noqa: ANN001 - teststub
            raise RuntimeError("wrapped C/C++ object has been deleted")

        tab.isAncestorOf = boom  # type: ignore[assignment]
        self.assertTrue(self.in_send_flow(_FakeWidget("kvar"), tab))
        self.assertTrue(self.log.messages, "undantaget ska lämna ett spår")

    def test_no_traceback_is_logged_for_expected_cases(self) -> None:
        """Ett förväntat läge ska inte hamna i felloggen som ett fel."""
        before = len(self.log.messages)
        self.assertFalse(self.in_send_flow(_FakeLayout(self.outside), self.send_tab))
        self.assertEqual(len(self.log.messages), before)


class SendFlowSourceTests(unittest.TestCase):
    """Texter i källkoden som gör buggen synlig för nästa läsare."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE_PATH.read_text(encoding="utf-8")

    def test_guard_uses_the_owning_widget(self) -> None:
        self.assertIn("target = widget.parentWidget() if hasattr(widget, \"parentWidget\")", self.source)
        self.assertIn("send_tab.isAncestorOf(target)", self.source)

    def test_layout_comment_explains_why(self) -> None:
        self.assertIn("En layout (t.ex. QFormLayout) är inte en widget", self.source)

    def test_send_flow_has_no_traceback_logging(self) -> None:
        body = self.source[
            self.source.index("def _in_send_flow("): self.source.index("def _apply_air_spacing(")
        ]
        self.assertNotIn("exc_info=True", body, "förväntat läge ska inte ge spårning i felloggen")

    def test_layouts_are_still_passed_in_by_the_caller(self) -> None:
        """Kontraktet: layout-iterationen är kvar, skyddet sitter i metoden."""
        self.assertIn("for form in self.findChildren(QFormLayout):", self.source)
        self.assertIn("if self._in_send_flow(form, send_tab):", self.source)


if __name__ == "__main__":
    unittest.main()
