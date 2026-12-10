#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Release-uppladdningen får aldrig lämna release-sidan utan paket.

Verkligt fel (BUILD 2026102395): ``upload_release_assets`` raderade det gamla
zip-paketet **innan** det nya laddats upp. När nätverket föll mitt i stod
release-sidan helt tom – och eftersom releasen är ``Latest`` kunde appens
uppdaterare inte längre hämta något paket alls.

Rätt ordning är: ladda upp allt nytt först, radera det gamla sedan.
Dessa tester använder en låtsad API-anropare och behöver varken nätverk
eller GitHub-inloggning.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for entry in (str(ROOT), str(TOOLS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import sync_latest_release as sync  # noqa: E402


class FakeCaller:
    """Låtsad GitHub-API:are som bokför alla anrop i ordning."""

    def __init__(self, existing: list[dict] | None = None) -> None:
        self.calls: list[tuple[str, str]] = []
        self.existing = existing or []

    def __call__(self, method: str, path: str, body) -> list[dict]:
        self.calls.append((method, path))
        if method == "GET" and path.endswith("/assets?per_page=100"):
            return self.existing
        return []

    def deletes(self) -> list[str]:
        return [path for method, path in self.calls if method == "DELETE"]


class UploadOrderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(_temp_dir()))
        self.zip_path = self.tmp / "MailOffer-2026102395.zip"
        self.zip_path.write_bytes(b"PK\x03\x04zip")
        self.manifest_path = self.tmp / "RELEASE-MANIFEST.json"
        self.manifest_path.write_text("{}", encoding="utf-8")
        self.paths = [self.zip_path, self.manifest_path]

    def _run(self, caller, uploader):
        original = (sync._upload_asset_http, sync._upload_asset_gh)
        sync._upload_asset_http = uploader
        sync._upload_asset_gh = uploader
        self.addCleanup(lambda: setattr(sync, "_upload_asset_http", original[0]))
        self.addCleanup(lambda: setattr(sync, "_upload_asset_gh", original[1]))
        return sync.upload_release_assets(caller, "o/r", 1, self.paths, token="t")

    def test_old_zip_is_removed_only_after_new_upload(self) -> None:
        """Hela poängen: radering får bara ske efter lyckad uppladdning."""
        order: list[str] = []

        def uploader(token, repo, release_id, path):
            order.append(f"upload:{Path(path).name}")
            return 111

        caller = FakeCaller(
            existing=[{"name": "MailOffer-2026102394.zip", "id": 42}]
        )
        original_delete = caller.__call__

        def tracking(method, path, body):
            if method == "DELETE":
                order.append(f"delete:{path}")
            return original_delete(method, path, body)

        result = self._run(tracking, uploader)
        self.assertEqual(
            result, ["MailOffer-2026102395.zip", "RELEASE-MANIFEST.json"]
        )
        uploads = [step for step in order if step.startswith("upload:")]
        deletes = [step for step in order if step.startswith("delete:")]
        self.assertEqual(len(uploads), 2)
        self.assertTrue(deletes, "det gamla zip-paketet ska städas bort")
        # Varje radering måste komma efter den sista uppladdningen.
        last_upload = max(order.index(step) for step in uploads)
        for step in deletes:
            self.assertGreater(
                order.index(step),
                last_upload,
                "ett gammalt paket raderades innan det nya fanns uppe",
            )

    def test_failed_upload_keeps_the_old_assets(self) -> None:
        """Nätfel mitt i får inte radera något alls."""
        def broken(token, repo, release_id, path):
            raise OSError("EOF")

        caller = FakeCaller(
            existing=[{"name": "MailOffer-2026102394.zip", "id": 42}]
        )
        with self.assertRaises(OSError):
            self._run(caller, broken)
        self.assertEqual(
            caller.deletes(), [], "gamla paket raderades trots att uppladdningen föll"
        )

    def test_manifest_is_uploaded_last(self) -> None:
        """Manifestet ska beskriva det zip som redan ligger uppe."""
        uploaded: list[str] = []

        def uploader(token, repo, release_id, path):
            uploaded.append(Path(path).name)
            return 7

        self._run(FakeCaller(), uploader)
        self.assertEqual(uploaded[-1], "RELEASE-MANIFEST.json")

    def test_uploaders_return_an_asset_id(self) -> None:
        """Utan id kan den gamla filen inte skiljas från den nya."""
        import inspect

        for func in (sync._upload_asset_http, sync._upload_asset_gh):
            source = inspect.getsource(func)
            self.assertIn("return int(", source)
            self.assertIn('"id"', source)

    def test_manifest_that_already_exists_is_never_deleted(self) -> None:
        """422 already_exists → id 0 → det BEFINTLIGA id:t får inte raderas.

        Verkligt fel (BUILD 2026102401): manifestet låg redan uppe, fick id 0
        och raderades som "gammal fil". Releasen stod då utan checksummor.
        """
        def uploader(token, repo, release_id, path):
            return 0  # filen fanns redan

        caller = FakeCaller(
            existing=[
                {"name": "RELEASE-MANIFEST.json", "id": 900},
                {"name": "MailOffer-2026102400.zip", "id": 901},
            ]
        )
        self._run(caller, uploader)
        deletes = " ".join(caller.deletes())
        self.assertNotIn("900", deletes, "manifestet raderades")
        self.assertIn("901", deletes, "det gamla zip-paketet ska städas bort")

    def test_fresh_zip_is_kept(self) -> None:
        """Det nyss uppladdade paketet får inte städas bort som 'gammalt'."""
        def uploader(token, repo, release_id, path):
            return 777

        caller = FakeCaller(existing=[{"name": "MailOffer-2026102399.zip", "id": 555}])
        self._run(caller, uploader)
        deletes = " ".join(caller.deletes())
        self.assertNotIn("777", deletes)
        self.assertIn("555", deletes)

    def test_only_stale_zips_are_pruned(self) -> None:
        def uploader(token, repo, release_id, path):
            return 500

        caller = FakeCaller(
            existing=[
                {"name": "MailOffer-2026102000.zip", "id": 11},
                {"name": "andra-filen.txt", "id": 12},
            ]
        )
        self._run(caller, uploader)
        deletes = " ".join(caller.deletes())
        self.assertIn("11", deletes, "ett gammalt zip-paket ska bort")
        self.assertNotIn("12", deletes, "andra tillgångar får inte röras")


def _temp_dir():
    import tempfile

    return tempfile.TemporaryDirectory()


class UploadFailureMustBeLoudTests(unittest.TestCase):
    """Ett misslyckat paket får inte rapporteras som en lyckad synk.

    Verkligt fel: ``main()`` lade uppladdningen i ``except Exception`` och
    skrev bara en VARNING, sedan ``return 0``. Resultatet blev exit 0, ingen
    städning av gamla zip-paket och en release som kunde stå tom – utan att
    någon CI-körning blev röd.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (ROOT / "tools" / "sync_latest_release.py").read_text(encoding="utf-8")

    def test_main_returns_nonzero_when_upload_fails(self) -> None:
        self.assertIn("upload_failed = True", self.source)
        self.assertIn("return 3", self.source)

    def test_upload_is_not_wrapped_in_a_silent_except(self) -> None:
        """Får inte längre sväljas med enbart en VARNING-rad."""
        self.assertNotIn("VARNING: kunde inte ladda upp release-paketet", self.source)

    def test_workflow_verifies_the_assets_after_upload(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "repair-release.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("tools/verify_release_assets.py", workflow)

    def test_existing_asset_is_treated_as_success(self) -> None:
        """422 already_exists = filen ligger redan uppe, inte ett fel.

        Utan detta föll hela synken (exit 3) när samma build publicerades om,
        trots att paketet låg på plats – och då städades aldrig gamla zip.
        """
        self.assertIn("already_exists", self.source)
        self.assertIn("return 0", self.source)

    def test_failure_is_written_to_the_step_summary(self) -> None:
        self.assertIn("_write_step_summary", self.source)
        self.assertIn("GITHUB_STEP_SUMMARY", self.source)


if __name__ == "__main__":
    unittest.main()
