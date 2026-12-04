#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Release-manifestet är enda sanningen för vad som får publiceras."""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path, PurePosixPath
from unittest import mock

from core.release_manifest import (
    MANIFEST_NAME,
    build_manifest,
    collect_release_files,
    find_forbidden,
    is_release_member,
    read_manifest,
    release_stats,
    verify_tree_against_manifest,
    write_manifest,
)


class ReleaseMemberRulesTests(unittest.TestCase):
    def test_code_files_are_members(self) -> None:
        for rel in (
            "main.pyw",
            "core/version.py",
            "ui/main_window.py",
            "thunderbird/manifest.json",
            "tryck/E-postofferten-farg.svg",
        ):
            with self.subTest(rel=rel):
                self.assertTrue(is_release_member(PurePosixPath(rel)))

    def test_user_data_and_caches_are_never_members(self) -> None:
        for rel in (
            "Mallar/offert.txt",
            "adresslistor/contacts.json",
            "logs/app.log",
            ".data/update_cache/x.zip",
            "email_settings.json",
            "sent_history.json",
            "__pycache__/core.cpython-311.pyc",
            ".venv/bin/python",
            "core/version.py.bak",
        ):
            with self.subTest(rel=rel):
                self.assertFalse(is_release_member(PurePosixPath(rel)))

    def test_binaries_and_secrets_are_not_members(self) -> None:
        for rel in ("MailOffer.exe", "core/key.pem", "deploy/id_rsa"):
            with self.subTest(rel=rel):
                self.assertFalse(is_release_member(PurePosixPath(rel)))


class ManifestRoundtripTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.root / "core").mkdir()
        (self.root / "main.pyw").write_text("print('hej')\n", encoding="utf-8")
        (self.root / "core" / "version.py").write_text('BUILD_ID = "1"\n', encoding="utf-8")
        # Användardata som ALDRIG ska med.
        (self.root / "Mallar").mkdir()
        (self.root / "Mallar" / "offert.txt").write_text("hemlig\n", encoding="utf-8")
        (self.root / "logs").mkdir()
        (self.root / "logs" / "app.log").write_text("logg\n", encoding="utf-8")

    def test_collect_skips_user_data(self) -> None:
        files = {p.relative_to(self.root).as_posix() for p in collect_release_files(self.root)}
        self.assertIn("main.pyw", files)
        self.assertIn("core/version.py", files)
        self.assertFalse(any(f.startswith(("Mallar/", "logs/")) for f in files))

    def test_manifest_detects_tampering(self) -> None:
        manifest = build_manifest(self.root, build_id="123")
        missing, mismatched, extra = verify_tree_against_manifest(self.root, manifest)
        self.assertEqual((missing, mismatched, extra), ([], [], []))

        (self.root / "core" / "version.py").write_text('BUILD_ID = "2"\n', encoding="utf-8")
        missing, mismatched, extra = verify_tree_against_manifest(self.root, manifest)
        self.assertEqual(mismatched, ["core/version.py"])

    def test_manifest_detects_missing_and_extra_files(self) -> None:
        manifest = build_manifest(self.root, build_id="123")
        (self.root / "main.pyw").unlink()
        (self.root / "core" / "smyg.py").write_text("x = 1\n", encoding="utf-8")
        missing, mismatched, extra = verify_tree_against_manifest(self.root, manifest)
        self.assertEqual(missing, ["main.pyw"])
        self.assertIn("core/smyg.py", extra)

    def test_manifest_write_and_read(self) -> None:
        manifest = build_manifest(self.root, build_id="123", version="1.0.0")
        path = write_manifest(self.root / MANIFEST_NAME, manifest)
        self.assertTrue(path.is_file())
        loaded = read_manifest(path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["build_id"], "123")
        self.assertEqual(loaded["file_count"], manifest["file_count"])

    def test_broken_manifest_is_rejected(self) -> None:
        path = self.root / MANIFEST_NAME
        path.write_text("{ inte json", encoding="utf-8")
        self.assertIsNone(read_manifest(path))
        path.write_text(json.dumps({"manifest_version": 99, "files": {"a": {}}}), encoding="utf-8")
        self.assertIsNone(read_manifest(path))

    def test_stats_and_forbidden(self) -> None:
        stats = release_stats(self.root)
        self.assertEqual(stats["forbidden"], [])
        self.assertGreaterEqual(stats["count"], 2)
        (self.root / "core" / "evil.exe").write_bytes(b"MZ")
        forbidden = find_forbidden(collect_release_files(self.root), self.root)
        self.assertEqual(forbidden, [])  # .exe är redan utesluten ur paketet
        (self.root / "core" / "secret.pem").write_text("nyckel", encoding="utf-8")
        stats = release_stats(self.root)
        self.assertEqual(stats["forbidden"], [])


class BundleTests(unittest.TestCase):
    def test_bundle_contains_manifest_and_no_user_data(self) -> None:
        from tools.sync_latest_release import build_release_bundle

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "app"
            (root / "core").mkdir(parents=True)
            (root / "Mallar").mkdir(parents=True)
            (root / "main.pyw").write_text("print(1)\n", encoding="utf-8")
            (root / "core" / "version.py").write_text('BUILD_ID = "1"\n', encoding="utf-8")
            (root / "Mallar" / "egen.txt").write_text("användardata", encoding="utf-8")

            out = Path(folder) / "out"
            zip_path, manifest_path = build_release_bundle(
                root, build_id="999", version="1.0.0", sha="a" * 40, out_dir=out
            )
            self.assertTrue(zip_path.is_file())
            self.assertTrue(manifest_path.is_file())
            self.assertTrue((out / "MailOffer-999.zip.sha256").is_file())
            with zipfile.ZipFile(zip_path) as archive:
                names = set(archive.namelist())
            self.assertIn("main.pyw", names)
            self.assertIn(MANIFEST_NAME, names)
            self.assertNotIn("Mallar/egen.txt", names)


class AssetPruneTests(unittest.TestCase):
    def test_old_zips_are_pruned_but_manifest_kept(self) -> None:
        from tools.sync_latest_release import upload_release_assets

        calls = []
        deleted = []

        def caller(method, endpoint, payload=None):
            calls.append((method, endpoint))
            if method == "GET":
                return [
                    {"id": 1, "name": "MailOffer-2026102376.zip"},
                    {"id": 2, "name": "RELEASE-MANIFEST.json"},
                ]
            if method == "DELETE":
                deleted.append(endpoint)
            return {}

        with tempfile.TemporaryDirectory() as folder:
            new_zip = Path(folder) / "MailOffer-2026102377.zip"
            new_zip.write_bytes(b"PK")
            manifest = Path(folder) / "RELEASE-MANIFEST.json"
            manifest.write_text("{}", encoding="utf-8")
            with mock.patch(
                "tools.sync_latest_release._upload_asset_gh", lambda *a, **k: None
            ):
                uploads = upload_release_assets(
                    caller, "o/r", 5, [new_zip, manifest], prune_stale_zips=True
                )

        # Gamla zip-filen tas bort; manifestet laddas upp sist (efter zipen).
        self.assertIn("repos/o/r/releases/assets/1", deleted)
        self.assertEqual(uploads[-1], "RELEASE-MANIFEST.json")
        self.assertEqual(
            sorted(uploads), ["MailOffer-2026102377.zip", "RELEASE-MANIFEST.json"]
        )


if __name__ == "__main__":
    unittest.main()
