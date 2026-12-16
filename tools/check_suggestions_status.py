#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vilka förslag i docs/forslagslogg.md är redan byggda i koden?

Används innan en ny förslagsomgång skrivs, så att listan inte föreslår
något som redan finns. Verktyget gissar inte: varje förslag har en lista
med *signaturer* (funktionsnamn, inställningsnycklar, widgetnamn) som
måste finnas i källkoden för att förslaget ska räknas som byggt.

Körning:
    python tools/check_suggestions_status.py            # tabell
    python tools/check_suggestions_status.py --built    # bara byggda
    python tools/check_suggestions_status.py --json     # maskinläsbart

Ett förslag räknas som BYGGT när **alla** dess signaturer hittas i koden.
Annars är det ÖPPET – och då är det ärligt att föreslå det igen.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "docs" / "forslagslogg.md"
SOURCE_DIRS = ("ui", "core", "script", "tools")

# id -> (kort rubrik, [signaturer som måste finnas i källkoden])
SUGGESTIONS: dict[str, tuple[str, list[str]]] = {
    "F51": ("Textskala 85–150 %", ["def set_text_scale", "def scale_qss_fonts"]),
    "F52": ("Sökfält i Inställningar", ["settings_search", "_filter_settings"]),
    "F53": ("Platshållar-räknare i Steg 1", ["_update_ph_status", "uppgifter ifyllda"]),
    "F54": ("Favoritmallar (★)", ["favorite_templates", "_toggle_favorite_template"]),
    "F55": ("Levande bilagsmätare", ["_attachment_size_label", "_update_attachment_size"]),
    "F56": ("Kopiera utskicket som text", ["copy_compose_as_text"]),
    "F57": ("Anteckning per kontakt", ["_contact_note_for", "note: str"]),
    "F58": ("Kontaktens historik i kortet", ["contact_history", "_build_history_box"]),
    "F59": ("Läsbara namn på ikonknappar", ["setAccessibleName", "setAccessibleDescription"]),
    "F60": ("Ämnesförslag från historiken", ["subject_suggestions", "_refresh_subject_suggestions"]),
    "F61": ("Kopiera hela loggtexten", ["build_dump", "copy_all_logs"]),
    "F62": ("Verifierad omstart + autostartstest", ["verify_pending_relaunch", "start_watchdog", "_test_autostart"]),
    "F66": (
        "Loggdisciplin: dagens loggar + alla öppna fel, lagad autostart",
        ["keep_open_errors", "ensure_autostart", "launch_chain_report"],
    ),
    # Tidigare omgångar – kontrolleras också, så listan hålls ärlig.
    "F24": ("Ångra i kontaktboken", ["undo_delete", "UndoSlot"]),
    "F38": ("Export/import av inställningar", ["settings_transfer", "_export_settings_ui"]),
    "F43": ("Adressbok som PDF", ["def write_contacts_pdf"]),
    "F44": ("Kontroll av e-postläckor i release", ["find_email_leaks"]),
}


# Verktyget får aldrig räkna sig själv: signaturerna nedan står ju i den här
# filen, och då skulle varje förslag se "byggt" ut. Det var precis det felet
# som gjorde att första versionen svarade 14 byggda av 14.
SELF = Path(__file__).resolve()


def _source_text() -> str:
    """All relevant källkod som en enda sträng (snabb och enkel sökning)."""
    chunks: list[str] = []
    for folder in SOURCE_DIRS:
        for path in sorted((ROOT / folder).rglob("*.py")):
            if path.resolve() == SELF:
                continue
            try:
                chunks.append(path.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
    return "\n".join(chunks)


def evaluate(suggestions=SUGGESTIONS) -> list[dict]:
    haystack = _source_text()
    results = []
    for key, (title, needles) in suggestions.items():
        missing = [needle for needle in needles if needle not in haystack]
        results.append(
            {
                "id": key,
                "title": title,
                "built": not missing,
                "missing": missing,
            }
        )
    return results


def logged_ids() -> list[str]:
    """Alla id som faktiskt står i loggen – så att listan inte glider isär."""
    if not LOG.exists():
        return []
    return re.findall(r"`#(F\d{2})`", LOG.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built", action="store_true", help="Visa bara byggda förslag.")
    parser.add_argument("--open", action="store_true", help="Visa bara öppna förslag.")
    parser.add_argument("--json", action="store_true", help="Skriv JSON.")
    args = parser.parse_args(argv)

    results = evaluate()
    if args.built:
        results = [row for row in results if row["built"]]
    if args.open:
        results = [row for row in results if not row["built"]]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    if not results:
        print("Inga förslag matchade filtret.")
        return 0

    width = max(len(row["id"]) for row in results)
    print(f"{'id':<{width + 1}} {'status':8} förslag")
    print("-" * 74)
    for row in results:
        status = "BYGGT" if row["built"] else "öppet"
        title = row["title"]
        if row["built"]:
            print(f"#{row['id']:<{width}} {status:8} {title}")
        else:
            print(f"#{row['id']:<{width}} {status:8} {title}  (saknas: {', '.join(row['missing'])})")

    built = sum(1 for row in results if row["built"])
    print("-" * 74)
    print(f"{built} byggda · {len(results) - built} öppna")

    missing_in_log = sorted(set(SUGGESTIONS) - set(logged_ids()))
    if missing_in_log:
        print(f"Varning: id som saknas i docs/forslagslogg.md: {', '.join(missing_in_log)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
