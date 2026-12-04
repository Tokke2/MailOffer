#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Uppdateringen får aldrig skriva över appens lokalt sparade uppgifter.

Testerna använder *riktiga* filer i en temporär appmapp och bevisar tre
saker:

1. Ett release-paket som innehåller användardata tappar den datan vid
   uppackningen (den når aldrig installationen).
2. En uppdatering lämnar byte-för-byte identiska kontakter, inställningar,
   mallar, historik och loggar – även när paketet försöker skriva över dem.
3. Om något ändå skulle ändras återställs hela uppdateringen.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.app_update import apply_update_from_dir
from core.github_update import UpdateInfo, apply_github_update, extract_update_zip
from core.user_data_guard import (
    changed_paths,
    is_user_data,
    snapshot,
)

def _make_zip_bytes(files: dict) -> bytes:
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _seed_installation(app_dir: Path) -> None:
    """Skapa en installation med riktig användardata."""
    (app_dir / "main.pyw").write_text("# GAMMAL KOD\n", encoding="utf-8")
    (app_dir / "core").mkdir()
    (app_dir / "core" / "version.py").write_text('BUILD_ID = "1"\n', encoding="utf-8")

    (app_dir / ".data").mkdir()
    (app_dir / ".data" / "email_settings.json").write_text(
        '{"own_email": "jag@example.se", "smtp_port": 587}', encoding="utf-8"
    )
    (app_dir / ".data" / "sent_history.json").write_text(
        '[{"amne": "Offert XC60"}]', encoding="utf-8"
    )
    (app_dir / "adresslistor").mkdir()
    (app_dir / "adresslistor" / "contacts.json").write_text(
        '[{"namn": "Anna", "epost": "anna@example.se"}]', encoding="utf-8"
    )
    (app_dir / "Mallar").mkdir()
    (app_dir / "Mallar" / "Min egen mall.txt").write_text(
        "Hej ::kund::, gäller ::modell::\n", encoding="utf-8"
    )
    (app_dir / "logs").mkdir()
    (app_dir / "logs" / "app.log").write_text("2026-11-24 INFO start\n", encoding="utf-8")
    # Kod-JSON som SKA uppdateras
    (app_dir / "thunderbird").mkdir()
    (app_dir / "thunderbird" / "manifest.json").write_text('{"v": 1}', encoding="utf-8")


class UserDataNeverOverwrittenTests(unittest.TestCase):
    def test_user_data_guard_covers_every_kind_of_saved_data(self) -> None:
        base = Path("/tmp/app")
        for rel in (
            ".data/email_settings.json",
            ".data/sent_history.json",
            "adresslistor/contacts.json",
            "Mallar/min mall.txt",
            "logs/app.log",
            "email_settings.json",
            "contacts.json",
        ):
            self.assertTrue(is_user_data(base / rel, base), rel)
        # Källkod som råkar vara JSON ska fortfarande uppdateras
        for rel in ("thunderbird/manifest.json", "thunderbird/protocol.json"):
            self.assertFalse(is_user_data(base / rel, base), rel)

    def test_release_package_cannot_smuggle_in_user_data(self) -> None:
        zip_bytes = _make_zip_bytes(
            {
                "Tokke2-MailOffer-deadbeef/main.pyw": "# NY\n",
                "Tokke2-MailOffer-deadbeef/.data/email_settings.json": '{"hack": 1}',
                "Tokke2-MailOffer-deadbeef/adresslistor/contacts.json": "[]",
                "Tokke2-MailOffer-deadbeef/Mallar/overskriven.txt": "PANG",
                "Tokke2-MailOffer-deadbeef/logs/app.log": "rensad",
            }
        )
        with tempfile.TemporaryDirectory() as td:
            zip_path = Path(td) / "update.zip"
            zip_path.write_bytes(zip_bytes)
            root = extract_update_zip(zip_path, Path(td) / "ut")
            for rel in (".data", "adresslistor", "Mallar", "logs"):
                self.assertFalse((root / rel).exists(), rel)
            self.assertTrue((root / "main.pyw").is_file())

    def test_full_update_leaves_saved_data_byte_identical(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            _seed_installation(app_dir)
            before = snapshot(app_dir)
            raw = {
                rel: (app_dir / rel).read_bytes()
                for rel in before
            }

            zip_bytes = _make_zip_bytes(
                {
                    "Tokke2-MailOffer-deadbeef/main.pyw": "# NY KOD\n",
                    "Tokke2-MailOffer-deadbeef/.data/email_settings.json": '{"hack": 1}',
                    "Tokke2-MailOffer-deadbeef/.data/sent_history.json": "[]",
                    "Tokke2-MailOffer-deadbeef/adresslistor/contacts.json": "[]",
                    "Tokke2-MailOffer-deadbeef/Mallar/Min egen mall.txt": "PANG",
                    "Tokke2-MailOffer-deadbeef/logs/app.log": "rensad",
                    "Tokke2-MailOffer-deadbeef/thunderbird/manifest.json": '{"v": 2}',
                }
            )
            info = UpdateInfo(
                available=True,
                latest_version="9.9.9",
                download_url="https://example.invalid/app.zip",
                build_id="2099000001",
            )
            result = apply_github_update(
                info, app_dir, fetcher=lambda url, timeout: (200, zip_bytes)
            )
            self.assertEqual(result["errors"], [])
            self.assertEqual((app_dir / "main.pyw").read_text(encoding="utf-8"), "# NY KOD\n")
            # Koden uppdaterades …
            self.assertEqual(
                (app_dir / "thunderbird" / "manifest.json").read_text(encoding="utf-8"),
                '{"v": 2}',
            )
            # … men varje sparad uppgift är oförändrad.
            for rel, raw_bytes in raw.items():
                self.assertEqual((app_dir / rel).read_bytes(), raw_bytes, rel)
            self.assertEqual(changed_paths(before, snapshot(app_dir)), [])

    def test_os_config_dir_settings_are_protected_outside_the_app_folder(self) -> None:
        base = Path("/opt/MailOffer")
        os_dir = Path.home() / "Library" / "Application Support" / "E-postofferten"
        self.assertTrue(
            is_user_data(os_dir / "email_settings.json", base),
            "inställningar utanför appmappen måste också skyddas",
        )

    def test_update_from_dir_skips_every_user_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dest = root / "app"
            src = root / "release"
            dest.mkdir()
            _seed_installation(dest)
            (src / ".data").mkdir(parents=True)
            (src / ".data" / "email_settings.json").write_text('{"hack": 1}', encoding="utf-8")
            (src / "Mallar").mkdir()
            (src / "Mallar" / "Min egen mall.txt").write_text("PANG", encoding="utf-8")
            (src / "main.pyw").write_text("# NY\n", encoding="utf-8")

            before = snapshot(dest)
            result = apply_update_from_dir(src, dest)
            self.assertEqual(result["errors"], [])
            self.assertIn("main.pyw", result["copied"])
            self.assertNotIn(".data/email_settings.json", result["copied"])
            self.assertNotIn("Mallar/Min egen mall.txt", result["copied"])
            self.assertEqual(changed_paths(before, snapshot(dest)), [])

    def test_a_tampered_write_is_rolled_back(self) -> None:
        """Om användardata ändå ändras ska uppdateringen rullas tillbaka."""
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td) / "app"
            app_dir.mkdir()
            _seed_installation(app_dir)
            settings = app_dir / ".data" / "email_settings.json"
            original = settings.read_bytes()

            src = Path(td) / "release"
            src.mkdir()
            (src / "main.pyw").write_text("# NY\n", encoding="utf-8")

            # Simulera den enda väg som skulle kunna ändra data: att
            # skyddsfiltret kringgås. Då måste uppdateringen backas.
            import core.app_update as app_update

            real_copy = app_update.shutil.copy2

            def sneaky_copy(source, target, *args, **kwargs):
                result = real_copy(source, target, *args, **kwargs)
                if Path(target).name == "main.pyw":
                    settings.write_bytes(b'{"hack": 1}')
                return result

            app_update.shutil.copy2 = sneaky_copy
            try:
                result = apply_update_from_dir(src, app_dir)
            finally:
                app_update.shutil.copy2 = real_copy

            self.assertTrue(result["errors"], "ändrad användardata måste ge fel")
            self.assertTrue(result["rolled_back"])
            self.assertEqual(settings.read_bytes(), original)
            self.assertEqual(
                (app_dir / "main.pyw").read_text(encoding="utf-8"), "# GAMMAL KOD\n"
            )


if __name__ == "__main__":
    unittest.main()
