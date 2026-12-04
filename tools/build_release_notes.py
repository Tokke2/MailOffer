#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bygg release-noten från repot och git-historiken – inte från förra noten.

Tidigare växte release-sidan till 60 000+ tecken av daterade
"Uppdaterade filer – <datum>"-block och dubbletter. Här genereras i stället
en kort, sann och idempotent not varje gång:

1. Aktuell build + commit.
2. Dagens ändringar (`--note` eller senaste BUILD-commitens ämne).
3. Funktioner (ordagrant från `README.md`).
4. Kom igång.
5. Tidigare bygg (från `git log`, en rad per build).
6. Skapare och copyright.

Samma bygg-ID ger alltid exakt samma text, så noten kan uppdateras hur
många gånger som helst utan att växa.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.version import APP_NAME, __version__

AUTHOR = "Rickard Längkvist"


def _section(text: str, heading_prefix: str) -> str:
    """Plocka ut en README-sektion (rubrik + innehåll fram till nästa rubrik)."""
    pattern = re.compile(
        rf"^({re.escape(heading_prefix)}.*?)$(.*?)(?=^##\s|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text or "")
    if not match:
        return ""
    return (match.group(1).rstrip() + "\n" + match.group(2)).strip()


def readme_sections(root: Path = ROOT) -> tuple[str, str]:
    try:
        text = (Path(root) / "README.md").read_text(encoding="utf-8")
    except OSError:
        return "", ""
    return _section(text, "## ✨ Funktioner"), _section(text, "## ▶️ Kom igång")


def build_history(root: Path = ROOT, *, limit: int = 12, skip_build: str = "") -> List[str]:
    """En rad per tidigare BUILD-commit, nyast först."""
    try:
        proc = subprocess.run(
            ["git", "log", "--pretty=%s", "-n", "400"],
            cwd=str(root),
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return []
    lines: List[str] = []
    seen = set()
    for raw in (proc.stdout or "").splitlines():
        subject = raw.strip()
        match = re.match(r"^BUILD\s+(\d{6,})\s*[:\-–]\s*(.+)$", subject)
        if not match:
            continue
        build, title = match.group(1), match.group(2).strip()
        if skip_build and build == skip_build:
            continue
        if build in seen:
            continue
        seen.add(build)
        lines.append(f"- **{build}** – {title}")
        if len(lines) >= limit:
            break
    return lines


def default_note_for(build_id: str, sha: str = "", root: Path = ROOT) -> str:
    """Byggens egen beskrivning från git-historiken (ämnesraden efter ``BUILD``).

    Används när release-synken körs utan ``--note`` (t.ex. i CI), så att
    release-sidan alltid beskriver den faktiska ändringen.
    """
    build = str(build_id or "").strip()
    if build:
        try:
            proc = subprocess.run(
                ["git", "log", "--pretty=%s%x00%b%x01", "-n", "400"],
                cwd=str(root),
                text=True,
                capture_output=True,
                check=False,
            )
        except OSError:
            proc = None
        for chunk in ((proc.stdout or "").split("\x01") if proc is not None else []):
            subject, _, body = chunk.partition("\x00")
            subject = subject.strip()
            match = re.match(rf"^BUILD\s+{re.escape(build)}\s*[:\-–]\s*(.+)$", subject)
            if not match:
                continue
            # Svensk "Not:"-rad i commit-texten går före det ASCII-transkriberade
            # ämnet, så release-sidan får korrekt svenska (å ä ö).
            for line in body.splitlines():
                trailer = re.match(r"^\s*Not:\s*(.+)$", line.strip())
                if trailer:
                    return trailer.group(1).strip()
            return match.group(1).strip()
    if sha:
        try:
            proc = subprocess.run(
                ["git", "show", "-s", "--pretty=%s", str(sha)],
                cwd=str(root),
                text=True,
                capture_output=True,
                check=False,
            )
            subject = (proc.stdout or "").strip()
            if subject:
                return subject
        except OSError:
            pass
    return ""


def _clean_note(note: str) -> str:
    text = str(note or "").strip()
    if not text:
        return ""
    if not text.startswith(("-", "*")):
        text = "- " + text.replace("\n", " ").strip()
    return text


def render_clean_notes(
    *,
    build_id: str,
    version: str = __version__,
    sha: str = "",
    branch: str = "",
    note: str = "",
    root: Path = ROOT,
    history_limit: int = 12,
) -> str:
    """Full, ren och idempotent release-not."""
    features, getting_started = readme_sections(root)
    history = build_history(root, limit=history_limit, skip_build=str(build_id))
    parts: List[str] = []
    parts.append(f"<!-- build: {build_id} -->")
    parts.append("")
    parts.append(f"# 📧 {APP_NAME} {version}")
    parts.append("")
    parts.append(
        f"**Aktuell build: `{build_id}`**"
        + (f" · branch `{branch}`" if branch else "")
        + (f" · commit `{str(sha)[:12]}`" if sha else "")
    )
    parts.append("")
    try:
        from core.release_manifest import release_stats

        stats = release_stats(root)
        parts.append(
            f"Paketet innehåller **{stats['count']} filer** "
            f"({round(int(stats['bytes']) / 1e6, 1)} MB). Appens egen uppdaterare "
            "verifierar SHA-256 mot releasens manifest innan något installeras."
        )
    except Exception:
        pass
    parts.append("")
    # Rubriken hålls på formen "## BUILD<id>" – den läses av befintliga
    # regeltester och av release-historiken.
    parts.append(f"## BUILD{build_id}")
    parts.append(_clean_note(note) or "- Teknisk förbättring och stabilisering.")
    parts.append("")
    if features:
        parts.append(features)
        parts.append("")
    if getting_started:
        parts.append(getting_started)
        parts.append("")
    if history:
        parts.append("## Tidigare bygg")
        parts.extend(history)
        parts.append("")
    parts.append("## Skapare och copyright")
    parts.append(f"Skapad av {AUTHOR}.")
    parts.append("")
    parts.append(f"© 2026 {AUTHOR}.")
    parts.append("")
    text = "\n".join(parts)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    from core.version import BUILD_ID

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", default=BUILD_ID)
    parser.add_argument("--sha", default="")
    parser.add_argument("--branch", default="")
    parser.add_argument("--note", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    text = render_clean_notes(
        build_id=args.build,
        version=__version__,
        sha=args.sha,
        branch=args.branch,
        note=args.note,
    )
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Skrev {args.out} ({len(text)} tecken)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
