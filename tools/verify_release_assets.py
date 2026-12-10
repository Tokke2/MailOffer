#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kontrollera att releasen verkligen har ett paket + manifest.

Körs efter publicering (och av "Reparera release-paket"). Utan den här
kontrollen kan en release ligga som ``Latest`` helt utan nedladdningsbart
zip-paket – och då kan appens uppdaterare inte hämta något alls, utan att
något test säger till.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
DEFAULT_REPO = "Tokke2/MailOffer"


def _token() -> str:
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()


def _get(url: str, token: str) -> dict:
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "MailOffer-ReleaseVerify/1.0")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def current_build_id() -> str:
    try:
        from core.version import BUILD_ID

        return str(BUILD_ID or "").strip()
    except Exception:
        text = (ROOT / "core" / "version.py").read_text(encoding="utf-8")
        match = re.search(r'BUILD_ID\s*=\s*"([^"]+)"', text)
        return match.group(1) if match else ""


def check(repo: str = DEFAULT_REPO, expect_build: str = "") -> list[str]:
    """Returnera en lista med problem. Tom lista = allt är bra."""
    problems: list[str] = []
    token = _token()
    try:
        release = _get(f"{API}/repos/{repo}/releases/latest", token)
    except urllib.error.HTTPError as exc:
        return [f"kunde inte läsa senaste release: HTTP {exc.code}"]
    except Exception as exc:
        return [f"kunde inte läsa senaste release: {exc}"]

    assets = [str(a.get("name") or "") for a in release.get("assets") or []]
    if not any(name.lower().endswith(".zip") for name in assets):
        problems.append("releasen saknar zip-paket – appen kan inte uppdatera")
    if "RELEASE-MANIFEST.json" not in assets:
        problems.append("releasen saknar RELEASE-MANIFEST.json")

    expected = expect_build or current_build_id()
    expected_zip = f"MailOffer-{expected}.zip"
    zips = [name for name in assets if name.lower().endswith(".zip")]
    if expected and zips:
        if expected_zip not in assets:
            problems.append(
                f"releasen saknar {expected_zip} (har: {', '.join(assets) or 'inget'})"
            )
        # Flera zip-paket betyder att städningen inte kört. Det går att leva
        # med (uppdateraren väljer rätt via BUILD_ID), men det förvirrar och
        # gör release-sidan dubbelt så stor.
        if len(zips) > 1:
            problems.append(
                f"releasen har {len(zips)} zip-paket ({', '.join(zips)}) – bara "
                f"{expected_zip} ska ligga kvar"
            )
    return problems


def main() -> int:
    problems = check()
    if problems:
        for problem in problems:
            print(f"FEL: {problem}")
        return 1
    print(f"Release OK: paket och manifest finns för build {current_build_id()}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
