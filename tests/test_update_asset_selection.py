#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Uppdateraren ska välja rätt zip-paket när flera ligger på release-sidan.

Verkligt läge (2026-12-10): release-sidan hade både ``MailOffer-2026102396.zip``
och ``MailOffer-2026102397.zip``. ``_pick_download_asset`` tog den **första**
zip-filen i API-svaret utan att jämföra mot releasens ``BUILD_ID`` – alltså
kunde appen ladda ner en äldre build än den som releasen beskriver.

Dessa tester är Qt-fria och rör aldrig nätet.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.github_update import _pick_download_asset  # noqa: E402


def _asset(name: str, url: str = "") -> dict:
    return {
        "name": name,
        "browser_download_url": url or f"https://github.com/o/r/releases/download/v1/{name}",
        "digest": "",
    }


def _payload(*names: str, build: str = "2026102397") -> dict:
    return {
        "name": "E-postofferten 1.0.0",
        "body": f"<!-- build: {build} -->\n\nÄndringar",
        "assets": [_asset(name) for name in names],
        "zipball_url": "https://api.github.com/repos/o/r/zipball/v1",
    }


class AssetSelectionTests(unittest.TestCase):
    def test_picks_the_asset_matching_the_release_build(self) -> None:
        """Den gamla zippen låg först i listan – den fick aldrig väljas."""
        url, _ = _pick_download_asset(
            _payload("MailOffer-2026102396.zip", "MailOffer-2026102397.zip")
        )
        self.assertIn("2026102397", url)

    def test_works_when_order_is_reversed(self) -> None:
        url, _ = _pick_download_asset(
            _payload("MailOffer-2026102397.zip", "MailOffer-2026102396.zip")
        )
        self.assertIn("2026102397", url)

    def test_single_asset_still_works(self) -> None:
        url, _ = _pick_download_asset(_payload("MailOffer-2026102397.zip"))
        self.assertIn("2026102397", url)

    def test_falls_back_to_first_zip_when_build_id_is_missing(self) -> None:
        """Utan byggstämpel i noten får valet inte bli sämre än förut."""
        payload = {
            "name": "E-postofferten",
            "body": "Ingen byggstämpel här",
            "assets": [_asset("MailOffer-2026102397.zip")],
            "zipball_url": "",
        }
        url, _ = _pick_download_asset(payload)
        self.assertIn("2026102397", url)

    def test_non_zip_assets_are_ignored(self) -> None:
        url, _ = _pick_download_asset(
            _payload("RELEASE-MANIFEST.json", "MailOffer-2026102397.zip")
        )
        self.assertIn(".zip", url)

    def test_zipball_is_used_when_no_asset_exists(self) -> None:
        url, sha = _pick_download_asset(
            {
                "name": "x",
                "body": "<!-- build: 2026102397 -->",
                "assets": [],
                "zipball_url": "https://api.github.com/repos/o/r/zipball/v1",
            }
        )
        self.assertIn("zipball", url)
        self.assertEqual(sha, "")


if __name__ == "__main__":
    unittest.main()
