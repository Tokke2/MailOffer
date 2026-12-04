#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tryckvänlig kontaktlista som PDF – helt lokalt (förslag #F43).

Listan skrivs med Qt:s egen PDF-skrivare (``QPdfWriter``) och kräver
därför inget extra paket och ingen molntjänst. All text är oförändrad
användardata; funktionen läser bara kontakterna och rör dem aldrig.

Layouten är avsedd för pärmen i verkstaden:

* rubrik med listnamn/kategori och antal adresser
* två kolumner när det får plats (namn, e-post, språk)
* sidnummer och datum längst ned

FIL: core/contact_pdf.py
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

# A4 i punkter (72 dpi) – samma mått Qt använder för QPdfWriter.
A4_WIDTH_PT = 595
A4_HEIGHT_PT = 842
MARGIN_PT = 42
TITLE_PT = 15
BODY_PT = 9
LINE_GAP_PT = 13


class PdfUnavailable(RuntimeError):
    """Qt:s PDF-skrivare finns inte i den här miljön."""


def normalise_rows(contacts: Iterable) -> List[Tuple[str, str, str]]:
    """Gör om kontakter (dict eller objekt) till (namn, e-post, språk)."""
    rows: List[Tuple[str, str, str]] = []
    for contact in contacts:
        if isinstance(contact, dict):
            name = str(contact.get("name") or contact.get("namn") or "").strip()
            email = str(contact.get("email") or contact.get("epost") or "").strip()
            language = str(contact.get("language") or "sv").strip().lower()
        else:
            name = str(getattr(contact, "name", "") or "").strip()
            email = str(getattr(contact, "email", "") or "").strip()
            language = str(getattr(contact, "language", "sv") or "sv").strip().lower()
        if not email:
            continue
        rows.append((name or "—", email, "SV" if language == "sv" else "EN"))
    rows.sort(key=lambda row: (row[0].casefold(), row[1].casefold()))
    return rows


def split_columns(rows: Sequence[Tuple[str, str, str]]) -> Tuple[list, list]:
    """Dela listan i två jämnhöga kolumner (vänster först)."""
    if not rows:
        return [], []
    half = (len(rows) + 1) // 2
    return list(rows[:half]), list(rows[half:])


def header_lines(category: str, count: int, date_text: str = "") -> List[str]:
    """Rubrikrader för PDF:en (testbara utan Qt)."""
    title = category.strip() or "Alla kontakter"
    stamp = date_text or dt.date.today().isoformat()
    return [title, f"{count} adresser · {stamp}"]


def render_rows_text(rows: Sequence[Tuple[str, str, str]]) -> List[str]:
    """En rad per kontakt, används av testet och som text-fallback."""
    return [f"{name} <{email}> [{language}]" for name, email, language in rows]


def write_contacts_pdf(
    path: Path,
    contacts: Iterable,
    *,
    category: str = "",
    footer: str = "E-postofferten",
) -> Path:
    """Skriv kontaktlistan till ``path`` och returnera sökvägen."""
    try:
        from PyQt6.QtCore import QRect, Qt
        from PyQt6.QtGui import QFont, QPageSize, QPainter, QPdfWriter
    except Exception as exc:  # pragma: no cover - Qt saknas i testmiljön
        raise PdfUnavailable(str(exc)) from exc

    rows = normalise_rows(contacts)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    writer = QPdfWriter(str(target))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setResolution(72)
    writer.setTitle("Kontaktlista – E-postofferten")
    writer.setCreator("E-postofferten")

    painter = QPainter(writer)
    if not painter.isActive():
        raise PdfUnavailable("Kunde inte skapa PDF-filen.")
    try:
        title_font = QFont("Helvetica", TITLE_PT)
        title_font.setBold(True)
        body_font = QFont("Helvetica", BODY_PT)
        lines = header_lines(category, len(rows))

        page = 1
        x_left = MARGIN_PT
        column_width = (A4_WIDTH_PT - 2 * MARGIN_PT) // 2
        y_start = MARGIN_PT + 40

        def draw_header(painter, title: str, subtitle: str, page_no: int) -> None:
            painter.setFont(title_font)
            painter.drawText(
                QRect(MARGIN_PT, MARGIN_PT, A4_WIDTH_PT - 2 * MARGIN_PT, 24),
                int(Qt.AlignmentFlag.AlignLeft),
                title,
            )
            painter.setFont(QFont("Helvetica", BODY_PT))
            painter.drawText(
                QRect(MARGIN_PT, MARGIN_PT + 24, A4_WIDTH_PT - 2 * MARGIN_PT, 16),
                int(Qt.AlignmentFlag.AlignLeft),
                subtitle,
            )
            footer_text = f"{footer} · sida {page_no}"
            painter.drawText(
                QRect(MARGIN_PT, A4_HEIGHT_PT - MARGIN_PT, A4_WIDTH_PT - 2 * MARGIN_PT, 16),
                int(Qt.AlignmentFlag.AlignRight),
                footer_text,
            )

        draw_header(painter, lines[0], lines[1], page)
        painter.setFont(body_font)

        left, right = split_columns(rows)
        lines_per_page = max(1, (A4_HEIGHT_PT - y_start - MARGIN_PT - 20) // LINE_GAP_PT)
        index = 0
        while index < len(rows):
            chunk_left = left[index: index + lines_per_page] if index < len(left) else []
            chunk_right = (
                right[index: index + lines_per_page] if index < len(right) else []
            )
            for row_index, (name, email, language) in enumerate(chunk_left):
                y = y_start + row_index * LINE_GAP_PT
                painter.drawText(MARGIN_PT, y, f"{name}  ·  {email}  ·  {language}")
            for row_index, (name, email, language) in enumerate(chunk_right):
                y = y_start + row_index * LINE_GAP_PT
                painter.drawText(
                    x_left + column_width, y, f"{name}  ·  {email}  ·  {language}"
                )
            index += lines_per_page
            if index < len(rows):
                writer.newPage()
                page += 1
                painter.setFont(body_font)
                draw_header(painter, lines[0], lines[1], page)
    finally:
        painter.end()
    return target


__all__ = [
    "PdfUnavailable",
    "header_lines",
    "normalise_rows",
    "render_rows_text",
    "split_columns",
    "write_contacts_pdf",
]
