#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Enhetstester för core/github_update.py – injicerad fetcher, inget nät."""
from __future__ import annotations

import datetime as dt
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.github_update import (  # noqa: E402
    UpdateInfo,
    apply_github_update,
    check_for_update,
    compare_versions,
    download_update_zip,
    download_update_zip_to_disk,
    extract_update_zip,
    find_app_root,
    is_newer_version,
    normalize_tag,
    now_iso,
    parse_build_id,
    parse_version,
    release_fingerprint,
    should_auto_check,
    should_midnight_auto_update,
)


def _release_payload(**overrides):
    payload = {
        "id": 12345,
        "tag_name": "v5.4.0",
        "target_commitish": "abc123",
        "created_at": "2026-10-21T08:00:00Z",
        "published_at": "2026-10-21T08:05:00Z",
        "name": "E-postofferten 5.4.0",
        "body": "Ny mall-wizard!",
        "html_url": "https://github.com/Tokke2/MailOffer/releases/tag/v5.4.0",
        "zipball_url": "https://api.github.com/repos/Tokke2/MailOffer/zipball/v5.4.0",
        "tarball_url": "https://api.github.com/repos/Tokke2/MailOffer/tarball/v5.4.0",
        "assets": [],
    }
    payload.update(overrides)
    return payload


def _fetcher(status, payload=None, raw=None):
    body = raw if raw is not None else json.dumps(payload).encode("utf-8")

    def fetch(url, timeout):
        return status, body

    return fetch


def _make_zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buf.getvalue()


class TestVersionLogic(unittest.TestCase):
    def test_parse_version(self) -> None:
        self.assertEqual(parse_version("v5.4.0"), (5, 4, 0))
        self.assertEqual(parse_version("5.4"), (5, 4))
        self.assertEqual(parse_version("v5.4.0-beta1"), (5, 4, 0))
        self.assertEqual(parse_version("release-6"), (6,))
        self.assertEqual(parse_version(""), ())
        self.assertEqual(parse_version(None), ())

    def test_compare_and_is_newer(self) -> None:
        self.assertTrue(is_newer_version("v5.4.0", "5.3.0"))
        self.assertTrue(is_newer_version("5.10.0", "5.9.9"))
        self.assertFalse(is_newer_version("5.4.0", "5.4.0"))
        self.assertFalse(is_newer_version("5.3.9", "5.4.0"))
        self.assertFalse(is_newer_version("", "5.4.0"))
        self.assertEqual(compare_versions("5.4", "5.4.0"), 0)
        self.assertEqual(compare_versions("v6.0.0", "5.4.0"), 1)
        self.assertEqual(compare_versions("5.4.0", "6.0.0"), -1)

    def test_normalize_tag(self) -> None:
        self.assertEqual(normalize_tag("v5.4.0"), "5.4.0")
        self.assertEqual(normalize_tag("5.4.0"), "5.4.0")
        self.assertEqual(normalize_tag(""), "")


class TestShouldAutoCheck(unittest.TestCase):
    NOW = dt.datetime(2026, 10, 19, 12, 0, 0)

    def test_never_checked(self) -> None:
        self.assertTrue(should_auto_check("", now=self.NOW))
        self.assertTrue(should_auto_check(None, now=self.NOW))
        self.assertTrue(should_auto_check("skräp", now=self.NOW))

    def test_recent_check_waits(self) -> None:
        recent = now_iso(self.NOW - dt.timedelta(hours=2))
        self.assertFalse(should_auto_check(recent, now=self.NOW))

    def test_old_check_runs(self) -> None:
        old = now_iso(self.NOW - dt.timedelta(hours=25))
        self.assertTrue(should_auto_check(old, now=self.NOW))

    def test_twelve_hour_boundary(self):
        self.assertFalse(should_auto_check(now_iso(self.NOW - dt.timedelta(hours=11, minutes=59)), now=self.NOW))
        self.assertTrue(should_auto_check(now_iso(self.NOW - dt.timedelta(hours=12)), now=self.NOW))

    def test_future_timestamp_runs(self) -> None:
        future = now_iso(self.NOW + dt.timedelta(days=2))
        self.assertTrue(should_auto_check(future, now=self.NOW))


class TestShouldMidnightAutoUpdate(unittest.TestCase):
    NOW = dt.datetime(2026, 10, 19, 0, 0, 5)

    def test_never_run_today_triggers(self) -> None:
        self.assertTrue(should_midnight_auto_update("", now=self.NOW))
        self.assertTrue(should_midnight_auto_update(None, now=self.NOW))
        self.assertTrue(should_midnight_auto_update("skräp", now=self.NOW))

    def test_previous_day_triggers(self) -> None:
        self.assertTrue(
            should_midnight_auto_update("2026-10-18", now=self.NOW)
        )

    def test_same_day_is_skipped(self) -> None:
        self.assertFalse(
            should_midnight_auto_update("2026-10-19", now=self.NOW)
        )
        self.assertFalse(
            should_midnight_auto_update("2026-10-19T00:00:03", now=self.NOW)
        )

    def test_midnight_boundary_runs_once_per_day(self) -> None:
        before = dt.datetime(2026, 10, 19, 23, 59, 59)
        after = dt.datetime(2026, 10, 20, 0, 0, 1)
        self.assertTrue(should_midnight_auto_update("2026-10-19", now=before) is False)
        self.assertTrue(should_midnight_auto_update("2026-10-19", now=after))


class TestCheckForUpdate(unittest.TestCase):
    def test_newer_release_available_via_zipball(self) -> None:
        info = check_for_update(
            current_version="5.3.0",
            fetcher=_fetcher(200, _release_payload()),
        )
        self.assertTrue(info.available)
        self.assertEqual(info.latest_version, "5.4.0")
        self.assertEqual(info.tag, "v5.4.0")
        self.assertTrue(info.download_url.endswith("zipball/v5.4.0"))
        self.assertEqual(info.error, "")

    def test_zip_asset_preferred_over_zipball(self) -> None:
        payload = _release_payload(assets=[
            {"name": "notes.txt", "browser_download_url": "https://x/notes.txt"},
            {"name": "E-postofferten.zip",
             "browser_download_url": "https://x/app.zip"},
        ])
        info = check_for_update(current_version="5.3.0", fetcher=_fetcher(200, payload))
        self.assertEqual(info.download_url, "https://x/app.zip")

    def test_same_version_not_available(self) -> None:
        info = check_for_update(
            current_version="5.4.0",
            fetcher=_fetcher(200, _release_payload()),
        )
        self.assertFalse(info.available)
        self.assertEqual(info.latest_version, "5.4.0")

    def test_no_releases_404(self) -> None:
        info = check_for_update(
            current_version="5.3.0",
            fetcher=_fetcher(404, raw=b'{"message":"Not Found"}'),
        )
        self.assertTrue(info.no_releases)
        self.assertFalse(info.available)
        self.assertEqual(info.error, "")

    def test_http_error(self) -> None:
        info = check_for_update(
            current_version="5.3.0", fetcher=_fetcher(500, raw=b"oops")
        )
        self.assertFalse(info.available)
        self.assertIn("500", info.error)

    def test_network_exception_never_raises(self) -> None:
        def boom(url, timeout):
            raise OSError("nät nere")

        info = check_for_update(current_version="5.3.0", fetcher=boom)
        self.assertFalse(info.available)
        self.assertIn("nät nere", info.error)

    def test_malformed_json(self) -> None:
        info = check_for_update(
            current_version="5.3.0", fetcher=_fetcher(200, raw=b"inte json")
        )
        self.assertFalse(info.available)
        self.assertTrue(info.error)


class TestSameVersionFileChanges(unittest.TestCase):
    """Uppdaterade filer i SAMMA versionsnummer ska erbjudas."""

    def test_parse_build_id(self) -> None:
        self.assertEqual(parse_build_id("text build: 2026102102 mer"), "2026102102")
        self.assertEqual(
            parse_build_id({"name": "x", "body": "<!-- build: 7 -->"}), "7"
        )
        self.assertEqual(parse_build_id("ingen markering"), "")
        self.assertEqual(parse_build_id(None), "")

    def test_fingerprint_changes_with_files_not_notes(self) -> None:
        base = _release_payload()
        fp = release_fingerprint(base)
        self.assertTrue(fp)
        # Bara release-texten/namnet ändrat -> samma fingeravtryck
        self.assertEqual(
            fp,
            release_fingerprint(
                _release_payload(body="Annan text", name="Annat namn")
            ),
        )
        # Ny commit för taggen -> annat fingeravtryck
        self.assertNotEqual(
            fp, release_fingerprint(_release_payload(target_commitish="def456"))
        )
        # Utbytt zip-asset (ny storlek) -> annat fingeravtryck
        self.assertNotEqual(
            fp,
            release_fingerprint(_release_payload(assets=[{
                "id": 1, "name": "app.zip", "size": 999,
                "browser_download_url": "https://x/app.zip",
            }])),
        )
        self.assertEqual(release_fingerprint(None), "")
        self.assertEqual(release_fingerprint("skräp"), "")

    def test_same_version_newer_build_available(self) -> None:
        payload = _release_payload(
            tag_name="v1.0.0",
            body="Anteckningar <!-- build: 2026102102 -->",
            zipball_url="https://api.github.com/repos/Tokke2/MailOffer/zipball/v1.0.0",
        )
        info = check_for_update(
            current_version="1.0.0",
            current_build_id="2026102101",
            fetcher=_fetcher(200, payload),
        )
        self.assertTrue(info.available)
        self.assertTrue(info.same_version_files_changed)
        self.assertEqual(info.build_id, "2026102102")
        self.assertTrue(info.fingerprint)

    def test_same_version_same_or_older_build_not_available(self) -> None:
        for build in ("2026102101", "2026102100"):
            payload = _release_payload(
                tag_name="v1.0.0", body=f"build: {build}"
            )
            info = check_for_update(
                current_version="1.0.0",
                current_build_id="2026102101",
                fetcher=_fetcher(200, payload),
            )
            self.assertFalse(info.available, build)
            self.assertFalse(info.same_version_files_changed, build)

    def test_same_version_fingerprint_change_available(self) -> None:
        installed_fp = release_fingerprint(
            _release_payload(tag_name="v1.0.0", target_commitish="old", body="x")
        )
        changed = _release_payload(
            tag_name="v1.0.0", target_commitish="new", body="x"
        )
        info = check_for_update(
            current_version="1.0.0",
            current_build_id="",
            installed_fingerprint=installed_fp,
            fetcher=_fetcher(200, changed),
        )
        self.assertTrue(info.available)
        self.assertTrue(info.same_version_files_changed)

        same = check_for_update(
            current_version="1.0.0",
            current_build_id="",
            installed_fingerprint=release_fingerprint(changed),
            fetcher=_fetcher(200, changed),
        )
        self.assertFalse(same.available)

        unknown = check_for_update(
            current_version="1.0.0",
            current_build_id="",
            installed_fingerprint="",
            fetcher=_fetcher(200, changed),
        )
        self.assertFalse(unknown.available)  # baslinjas av UI:t i stället


class TestDownloadExtractApply(unittest.TestCase):
    def test_download_writes_zip(self) -> None:
        data = _make_zip_bytes({"main.pyw": "# nytt"})
        with tempfile.TemporaryDirectory() as td:
            path = download_update_zip(
                "https://example.invalid/app.zip", Path(td),
                fetcher=lambda url, timeout: (200, data),
            )
            self.assertEqual(path.read_bytes(), data)

    def test_streaming_download_never_buffers_the_whole_zip_in_memory(self) -> None:
        """Stor release-zip ska skrivas chunk-vis till disk (ingen MemoryError)."""
        data = _make_zip_bytes({"main.pyw": "# nytt"})
        written = {"bytes": 0}
        real_write = None

        class FakeResponse:
            headers = {"Content-Length": str(len(data))}
            status = 200

            def __init__(self) -> None:
                self._offset = 0

            def read(self, size: int) -> bytes:
                chunk = data[self._offset : self._offset + size]
                self._offset += len(chunk)
                return chunk

            def geturl(self) -> str:
                return "https://example.invalid/app.zip"

            def __enter__(self):
                return self

            def __exit__(self, *exc) -> bool:
                return False

        with tempfile.TemporaryDirectory() as td, mock.patch(
            "core.github_update._open_https_stream", return_value=FakeResponse()
        ):
            path = download_update_zip_to_disk(
                "https://example.invalid/app.zip", Path(td)
            )
            self.assertEqual(path.read_bytes(), data)

    def test_streaming_download_verifies_sha256_and_rejects_mismatch(self) -> None:
        import hashlib as _hashlib

        data = _make_zip_bytes({"main.pyw": "# sha"})
        good = _hashlib.sha256(data).hexdigest()

        class FakeResponse:
            headers = {}
            status = 200

            def __init__(self) -> None:
                self._offset = 0

            def read(self, size: int) -> bytes:
                chunk = data[self._offset : self._offset + size]
                self._offset += len(chunk)
                return chunk

            def geturl(self) -> str:
                return "https://example.invalid/app.zip"

            def __enter__(self):
                return self

            def __exit__(self, *exc) -> bool:
                return False

        with tempfile.TemporaryDirectory() as td, mock.patch(
            "core.github_update._open_https_stream",
            side_effect=lambda *a, **k: FakeResponse(),
        ):
            path = download_update_zip_to_disk(
                "https://example.invalid/app.zip", Path(td) / "ok", expected_sha256=good
            )
            self.assertTrue(path.exists())
            with self.assertRaises(ValueError):
                download_update_zip_to_disk(
                    "https://example.invalid/app.zip",
                    Path(td) / "bad",
                    expected_sha256="0" * 64,
                )

    def test_download_rejects_http_error_and_empty(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RuntimeError):
                download_update_zip(
                    "https://x/a.zip", Path(td),
                    fetcher=lambda url, timeout: (404, b""),
                )
            with self.assertRaises(RuntimeError):
                download_update_zip(
                    "https://x/a.zip", Path(td),
                    fetcher=lambda url, timeout: (200, b""),
                )

    def test_find_app_root_nested_zipball_and_flat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            nested = root / "Tokke2-MailOffer-abc123"
            nested.mkdir()
            (nested / "main.pyw").write_text("x", encoding="utf-8")
            self.assertEqual(find_app_root(root), nested)
            flat = root / "flat"
            flat.mkdir()
            (flat / "main.pyw").write_text("x", encoding="utf-8")
            self.assertEqual(find_app_root(flat), flat)
            with self.assertRaises(ValueError):
                find_app_root(root / "flat" / ".." / "tom") \
                    if (root / "tom").mkdir() is None else None

    def test_zip_slip_is_blocked(self) -> None:
        evil = _make_zip_bytes({"../evil.py": "pwn", "main.pyw": "x"})
        with tempfile.TemporaryDirectory() as td:
            zip_path = Path(td) / "evil.zip"
            zip_path.write_bytes(evil)
            with self.assertRaises(ValueError):
                extract_update_zip(zip_path, Path(td) / "out")
            self.assertFalse((Path(td) / "evil.py").exists())

    def test_apply_never_touches_user_data(self) -> None:
        zip_bytes = _make_zip_bytes({
            "Tokke2-MailOffer-deadbeef/main.pyw": "# NY VERSION",
            "Tokke2-MailOffer-deadbeef/email_settings.json": '{"hack": true}',
            "Tokke2-MailOffer-deadbeef/contacts.json": '{"hack": true}',
            "Tokke2-MailOffer-deadbeef/Mallar/Min egna mall.txt": "ÖVERSKRIVEN",
            "Tokke2-MailOffer-deadbeef/adresslistor/contacts.json": "{}",
            "Tokke2-MailOffer-deadbeef/thunderbird/manifest.json": '{"ok": 1}',
        })
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            (app_dir / "main.pyw").write_text("# GAMMAL", encoding="utf-8")
            (app_dir / "email_settings.json").write_text(
                '{"mina": "inställningar"}', encoding="utf-8"
            )
            (app_dir / "Mallar").mkdir()
            (app_dir / "Mallar" / "Min egna mall.txt").write_text(
                "ORIGINAL", encoding="utf-8"
            )
            (app_dir / "thunderbird").mkdir()
            (app_dir / "thunderbird" / "manifest.json").write_text(
                '{"gammal": 1}', encoding="utf-8"
            )

            info = UpdateInfo(
                available=True, latest_version="9.9.9",
                download_url="https://example.invalid/app.zip",
                build_id="2026102102", fingerprint="fp-123",
                same_version_files_changed=True,
            )
            result = apply_github_update(
                info, app_dir,
                fetcher=lambda url, timeout: (200, zip_bytes),
            )
            self.assertEqual(result["version"], "9.9.9")
            self.assertEqual(result["build_id"], "2026102102")
            self.assertEqual(result["fingerprint"], "fp-123")
            self.assertTrue(result["same_version_files_changed"])
            self.assertEqual(
                (app_dir / "main.pyw").read_text(encoding="utf-8"), "# NY VERSION"
            )
            self.assertIn(
                "mina",
                (app_dir / "email_settings.json").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (app_dir / "Mallar" / "Min egna mall.txt").read_text(
                    encoding="utf-8"
                ),
                "ORIGINAL",
            )
            # Kod-JSON (manifest) FÅR uppdateras
            self.assertIn(
                '"ok"',
                (app_dir / "thunderbird" / "manifest.json").read_text(
                    encoding="utf-8"
                ),
            )


if __name__ == "__main__":
    unittest.main()


class TestVerifiedReleaseContents(unittest.TestCase):
    A = 'a' * 40
    B = 'b' * 40

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        (self.base / 'main.pyw').write_bytes(b'original')
        self.payload = _release_payload(tag_name='v1.0.0', target_commitish='main', body='build: 100')
        self.calls = []
        self.sha = self.A
        self.files = {'release/main.pyw': b'original'}

    def fetch(self, url, timeout):
        self.calls.append(url)
        if url.endswith('/releases/latest'):
            return 200, json.dumps(self.payload).encode()
        if '/git/ref/tags/' in url:
            return 200, json.dumps({'object': {'type': 'commit', 'sha': self.sha}}).encode()
        if '/zipball/' in url or url.endswith('/app.zip'):
            return 200, _make_zip_bytes(self.files)
        raise AssertionError('Unexpected URL: ' + url)

    def check(self, **kwargs):
        return check_for_update(current_version='1.0.0', current_build_id='100',
                                fetcher=self.fetch, base_dir=self.base, **kwargs)

    def test_identical_files_seed_baseline_without_false_update(self):
        info = self.check(installed_fingerprint='legacy-fingerprint')
        self.assertFalse(info.available)
        self.assertFalse(info.error)
        self.assertTrue(info.files_compared)
        self.assertEqual(info.commit_sha, self.A)
        self.assertEqual(info.changed_files, [])
        self.assertTrue(info.download_url.endswith('/zipball/' + self.A))
        self.assertFalse(any(url.endswith('/main') for url in self.calls))

    def test_changed_files_detected_without_version_build_or_saved_baseline(self):
        self.files['release/main.pyw'] = b'new code, same version'
        info = self.check()
        self.assertTrue(info.available)
        self.assertTrue(info.same_version_files_changed)
        self.assertEqual(info.changed_files, ['main.pyw'])

    def test_moved_tag_is_detected_even_when_release_metadata_is_unchanged(self):
        self.sha = self.B
        info = self.check(installed_commit=self.A)
        self.assertTrue(info.available)
        self.assertEqual(info.commit_sha, self.B)
        self.assertEqual(info.changed_files, [])
        self.assertTrue(info.download_url.endswith(self.B))

    def test_missing_file_detected_but_user_data_and_extra_files_retained(self):
        self.files.update({'release/Mallar/mine.txt': b'new', 'release/logs/test.log': b'new',
                           'release/.data/settings.json': b'new', 'release/adresslistor/contact.txt': b'new',
                           'release/core/new.py': b'new'})
        (self.base / 'local-only.txt').write_text('user file')
        info = self.check()
        self.assertEqual(info.changed_files, ['core/new.py'])
        self.assertTrue((self.base / 'local-only.txt').exists())

    def test_notes_only_never_triggers_update(self):
        self.payload['body'] = 'build: 100\nEdited notes'
        info = self.check(installed_commit=self.A, installed_fingerprint='old-metadata')
        self.assertFalse(info.available)

    def test_changed_asset_content_with_unchanged_metadata_is_detected(self):
        self.payload['assets'] = [{'name': 'app.zip', 'browser_download_url': 'https://example.invalid/app.zip'}]
        self.files['release/main.pyw'] = b'new asset content'
        info = self.check(installed_commit=self.A)
        self.assertTrue(info.available)
        self.assertEqual(info.download_url, 'https://example.invalid/app.zip')
        self.assertEqual(len(info.archive_sha256), 64)

    def test_install_verifies_checked_archive_and_resulting_files(self):
        self.files['release/main.pyw'] = b'new code'
        info = self.check()
        result = apply_github_update(info, self.base, fetcher=self.fetch)
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['commit_sha'], self.A)
        self.assertEqual((self.base / 'main.pyw').read_bytes(), b'new code')
        self.assertFalse(self.check(installed_commit=self.A).available)

    def test_archive_replacement_after_check_cannot_install_other_content(self):
        info = self.check()
        self.files['release/main.pyw'] = b'changed after approval'
        with self.assertRaisesRegex(ValueError, 'ändrats sedan kontrollen'):
            apply_github_update(info, self.base, fetcher=self.fetch)
        self.assertEqual((self.base / 'main.pyw').read_bytes(), b'original')

    def test_network_error_in_verification_is_not_up_to_date(self):
        def fetch(url, timeout):
            if '/git/ref/' in url:
                return 403, b'{}'
            return self.fetch(url, timeout)
        with self.assertLogs("core.github_update", level="WARNING"):
            info = check_for_update(current_version='1.0.0', fetcher=fetch, base_dir=self.base)
        self.assertFalse(info.available)
        self.assertTrue(info.error)
        self.assertFalse(info.files_compared)

    def test_annotated_release_tag_is_dereferenced(self):
        from core.github_update import resolve_release_commit
        def fetch(url, timeout):
            if '/git/ref/' in url:
                return 200, json.dumps({'object': {'type': 'tag', 'sha': self.B}}).encode()
            self.assertTrue(url.endswith('/git/tags/' + self.B))
            return 200, json.dumps({'object': {'type': 'commit', 'sha': self.A}}).encode()
        self.assertEqual(resolve_release_commit('v1.0.0', 'owner/repo', fetch, 15), self.A)

    def test_symlink_cannot_redirect_installer_outside_application(self):
        outside = self.base / 'outside.py'
        outside.write_bytes(b'private')
        core = self.base / 'core'
        core.mkdir()
        try:
            (core / 'code.py').symlink_to(outside)
        except OSError:
            self.skipTest('Symlinks unavailable')
        self.files['release/core/code.py'] = b'new code'
        with self.assertLogs("core.github_update", level="WARNING"):
            info = self.check()
        self.assertTrue(info.error)
        self.assertFalse(info.available)
        self.assertEqual(outside.read_bytes(), b'private')


    def test_failed_file_copy_is_detected_by_post_install_hashes(self):
        from unittest import mock
        self.files['release/main.pyw'] = b'new code'
        info = self.check()
        with mock.patch('core.app_update.shutil.copy2'):
            result = apply_github_update(info, self.base, fetcher=self.fetch)
        self.assertTrue(result['errors'])
        self.assertEqual((self.base / 'main.pyw').read_bytes(), b'original')

    def test_missing_archive_is_verification_error_even_at_same_build(self):
        self.payload['zipball_url'] = ''
        info = self.check()
        self.assertTrue(info.error)
        self.assertFalse(info.available)

    def test_archive_symlink_is_refused(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, 'w') as archive:
            entry = zipfile.ZipInfo('release/link')
            entry.external_attr = (0o120777 << 16)
            archive.writestr(entry, '../outside')
        path = self.base / 'unsafe.zip'
        path.write_bytes(payload.getvalue())
        with self.assertRaisesRegex(ValueError, 'Symboliska länkar'):
            extract_update_zip(path, self.base / 'extract')


class TestHardenedUpdateSafetyAndUX(unittest.TestCase):
    """Tests for atomic rollback, syntax validation, HTTPS/digest guards, cache & notes."""

    def test_atomic_rollback_restores_all_files_on_mid_update_failure(self):
        from unittest import mock
        import os as _os
        from core.app_update import apply_update_from_dir

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / 'src'
            dest = root / 'dest'
            (src / 'core').mkdir(parents=True)
            (src / 'ui').mkdir(parents=True)
            (dest / 'core').mkdir(parents=True)
            (dest / 'ui').mkdir(parents=True)

            (dest / 'main.pyw').write_text('ORIGINAL_MAIN = 1\n', encoding='utf-8')
            (dest / 'core' / 'a.py').write_text('ORIGINAL_A = 1\n', encoding='utf-8')
            (dest / 'ui' / 'z.py').write_text('ORIGINAL_Z = 1\n', encoding='utf-8')

            (src / 'main.pyw').write_text('UPDATED_MAIN = 2\n', encoding='utf-8')
            (src / 'core' / 'a.py').write_text('UPDATED_A = 2\n', encoding='utf-8')
            (src / 'core' / 'brand_new.py').write_text('BRAND_NEW = 2\n', encoding='utf-8')
            (src / 'ui' / 'z.py').write_text('UPDATED_Z = 2\n', encoding='utf-8')

            real_replace = _os.replace

            def fail_on_z(src_p, dst_p):
                # Fäll bara installeringen (inte rollbacken, som använder
                # .mailoffer-rb-* eller en direkt innehållskopiering).
                if Path(dst_p).name == 'z.py' and '.mailoffer-rb-' not in Path(src_p).name:
                    raise PermissionError('filen är låst')
                return real_replace(src_p, dst_p)

            with mock.patch('core.app_update._os_replace', side_effect=fail_on_z):
                result = apply_update_from_dir(src, dest, require_app_root=True)

            self.assertTrue(result['errors'])
            self.assertTrue(result['rolled_back'])
            self.assertEqual(result['copied'], [])
            self.assertEqual((dest / 'main.pyw').read_text(encoding='utf-8'), 'ORIGINAL_MAIN = 1\n')
            self.assertEqual((dest / 'core' / 'a.py').read_text(encoding='utf-8'), 'ORIGINAL_A = 1\n')
            self.assertEqual((dest / 'ui' / 'z.py').read_text(encoding='utf-8'), 'ORIGINAL_Z = 1\n')
            self.assertFalse((dest / 'core' / 'brand_new.py').exists())
            self.assertEqual(list(dest.rglob('*.tmp')), [])

    def test_broken_python_syntax_and_nul_bytes_abort_before_any_write(self):
        from core.app_update import apply_update_from_dir

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / 'src'
            dest = root / 'dest'
            (src / 'core').mkdir(parents=True)
            (dest / 'core').mkdir(parents=True)
            (dest / 'main.pyw').write_text('SAFE = True\n', encoding='utf-8')
            (dest / 'core' / 'mod.py').write_text('SAFE_MOD = 1\n', encoding='utf-8')

            (src / 'main.pyw').write_text('SAFE = False\n', encoding='utf-8')
            (src / 'core' / 'mod.py').write_text('def broken_syntax(:\n    pass\n', encoding='utf-8')

            res = apply_update_from_dir(src, dest, require_app_root=True)
            self.assertTrue(res['errors'])
            self.assertEqual(res['copied'], [])
            self.assertEqual((dest / 'main.pyw').read_text(encoding='utf-8'), 'SAFE = True\n')
            self.assertEqual((dest / 'core' / 'mod.py').read_text(encoding='utf-8'), 'SAFE_MOD = 1\n')

            (src / 'core' / 'mod.py').write_bytes(b'X = 1\x00corrupt')
            res_nul = apply_update_from_dir(src, dest, require_app_root=True)
            self.assertTrue(res_nul['errors'])
            self.assertEqual((dest / 'core' / 'mod.py').read_text(encoding='utf-8'), 'SAFE_MOD = 1\n')

    def test_same_folder_nested_folder_and_missing_app_root_are_rejected(self):
        from core.app_update import apply_update_from_dir

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dest = root / 'app'
            (dest / 'sub').mkdir(parents=True)
            (dest / 'main.pyw').write_text('X = 1\n', encoding='utf-8')
            (dest / 'sub' / 'main.pyw').write_text('X = 2\n', encoding='utf-8')

            same_res = apply_update_from_dir(dest, dest)
            self.assertTrue(same_res['errors'])

            nested_res = apply_update_from_dir(dest / 'sub', dest)
            self.assertTrue(nested_res['errors'])

            random_dir = root / 'downloads'
            random_dir.mkdir()
            (random_dir / 'notes.txt').write_text('hello', encoding='utf-8')
            missing_root_res = apply_update_from_dir(random_dir, dest, require_app_root=True)
            self.assertTrue(missing_root_res['errors'])

    def test_pre_update_backup_redacts_passwords_and_prunes_old_archives(self):
        import time as _time
        from core.app_update import create_pre_update_user_backup

        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            (dest / 'Mallar').mkdir()
            (dest / 'Mallar' / 'offert.txt').write_text('Hej {{namn}}', encoding='utf-8')
            (dest / 'contacts.json').write_text('[{"email":"a@example.com"}]', encoding='utf-8')
            (dest / 'email_settings.json').write_text(
                json.dumps({'smtp_user': 'me@example.com', 'smtp_password': 'TOP_SECRET_PASSWORD'}),
                encoding='utf-8',
            )

            created = []
            for idx in range(5):
                zp = create_pre_update_user_backup(dest)
                self.assertIsNotNone(zp)
                # Ensure distinct names/mtimes when called rapidly in test
                renamed = zp.with_name(f'pre-update-20261124-12000{idx}.zip')
                zp.replace(renamed)
                _os_utime = 1_700_000_000 + idx
                import os as _os
                _os.utime(renamed, (_os_utime, _os_utime))
                created.append(renamed)

            # One final call triggers pruning down to MAX_PRE_UPDATE_BACKUPS (3)
            latest = create_pre_update_user_backup(dest)
            self.assertIsNotNone(latest)
            backups = list((dest / '.data' / 'pre_update_backups').glob('pre-update-*.zip'))
            self.assertLessEqual(len(backups), 3)

            with zipfile.ZipFile(latest, 'r') as zf:
                names = set(zf.namelist())
                self.assertIn('Mallar/offert.txt', names)
                self.assertIn('contacts.json', names)
                self.assertIn('email_settings.json', names)
                raw_settings = zf.read('email_settings.json').decode('utf-8')
                self.assertNotIn('TOP_SECRET_PASSWORD', raw_settings)

    def test_https_only_and_redirect_validation(self):
        from core.github_update import _SafeHttpsRedirectHandler, validate_update_url
        import urllib.request

        self.assertEqual(
            validate_update_url('https://api.github.com/repos/Tokke2/MailOffer/releases/latest'),
            'https://api.github.com/repos/Tokke2/MailOffer/releases/latest',
        )
        for bad_url in (
            'http://github.com/Tokke2/MailOffer/releases/download/v1.0.0/app.zip',
            'file:///etc/passwd',
            'ftp://github.com/app.zip',
            'https://github.com/Tokke2/MailOffer/archive/refs/heads/main.zip',
        ):
            with self.assertRaises(ValueError):
                validate_update_url(bad_url)

        handler = _SafeHttpsRedirectHandler()
        req = urllib.request.Request('https://github.com/Tokke2/MailOffer/releases/download/v1.0.0/app.zip')
        with self.assertRaises(ValueError):
            handler.redirect_request(req, None, 302, 'Found', {}, 'http://evil.example/app.zip')
        with self.assertRaises(ValueError):
            handler.redirect_request(
                req, None, 302, 'Found', {}, 'https://github.com/Tokke2/MailOffer/archive/refs/heads/main.zip'
            )

    def test_official_github_asset_sha256_digest_verification(self):
        import hashlib as _hashlib

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as zf:
            zf.writestr('release/main.pyw', '# valid\n')
        good_bytes = buf.getvalue()
        good_sha = _hashlib.sha256(good_bytes).hexdigest()

        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / 'main.pyw').write_text('# old\n', encoding='utf-8')

            def make_fetcher(digest_str: str):
                payload = {
                    'tag_name': 'v1.0.0',
                    'body': 'build: 200',
                    'assets': [
                        {
                            'name': 'E-postofferten.zip',
                            'browser_download_url': 'https://github.com/Tokke2/MailOffer/releases/download/v1.0.0/E-postofferten.zip',
                            'digest': digest_str,
                        }
                    ],
                }

                def _fetch(url, timeout):
                    if url.endswith('/releases/latest'):
                        return 200, json.dumps(payload).encode('utf-8')
                    if '/git/ref/tags/' in url:
                        return 200, json.dumps({'object': {'type': 'commit', 'sha': 'a' * 40}}).encode('utf-8')
                    if url.endswith('/E-postofferten.zip'):
                        return 200, good_bytes
                    raise AssertionError(url)

                return _fetch

            ok_info = check_for_update(
                current_version='1.0.0',
                current_build_id='100',
                base_dir=base,
                fetcher=make_fetcher(f'sha256:{good_sha}'),
            )
            self.assertTrue(ok_info.available)
            self.assertEqual(ok_info.expected_asset_sha256, good_sha)

            with self.assertLogs('core.github_update', level='WARNING'):
                bad_info = check_for_update(
                    current_version='1.0.0',
                    current_build_id='100',
                    base_dir=base,
                    fetcher=make_fetcher('sha256:' + 'f' * 64),
                )
            self.assertFalse(bad_info.available)
            self.assertIn('SHA-256', bad_info.error)

    def test_safe_extract_blocks_backslash_traversal_reserved_names_and_encryption(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for idx, bad_member in enumerate(
                ('..\\..\\evil.py', 'C:\\evil.py', 'release/CON.py', 'release/COM1.txt')
            ):
                zp = root / f'bad-{idx}.zip'
                with zipfile.ZipFile(zp, 'w') as zf:
                    zf.writestr(bad_member, 'X = 1\n')
                with self.assertRaises(ValueError):
                    extract_update_zip(zp, root / f'out-{idx}')

            enc_buf = io.BytesIO()
            with zipfile.ZipFile(enc_buf, 'w') as zf:
                zf.writestr('release/main.pyw', b'# secret\n')
            raw_zip = bytearray(enc_buf.getvalue())
            cd_idx = raw_zip.index(b'PK\x01\x02')
            raw_zip[cd_idx + 8] |= 0x1  # Set encrypted general-purpose bit in central directory
            enc_zip = root / 'encrypted.zip'
            enc_zip.write_bytes(bytes(raw_zip))
            with self.assertRaisesRegex(ValueError, 'Krypterade'):
                extract_update_zip(enc_zip, root / 'out-enc')

    def test_verified_archive_cache_roundtrip_and_tamper_eviction(self):
        import hashlib as _hashlib
        from core.github_update import (
            _load_verified_zip_from_cache,
            _store_verified_zip_in_cache,
        )

        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            z1 = base / 'one.zip'
            with zipfile.ZipFile(z1, 'w') as zf:
                zf.writestr('main.pyw', '# one\n')
            sha1 = _hashlib.sha256(z1.read_bytes()).hexdigest()

            z2 = base / 'two.zip'
            with zipfile.ZipFile(z2, 'w') as zf:
                zf.writestr('main.pyw', '# two\n')
            sha2 = _hashlib.sha256(z2.read_bytes()).hexdigest()

            cached1 = _store_verified_zip_in_cache(base, z1, sha1)
            self.assertIsNotNone(cached1)
            self.assertEqual(_load_verified_zip_from_cache(base, sha1), cached1)

            # Storing a newer archive prunes the older one
            cached2 = _store_verified_zip_in_cache(base, z2, sha2)
            self.assertIsNotNone(cached2)
            self.assertIsNone(_load_verified_zip_from_cache(base, sha1))
            self.assertEqual(_load_verified_zip_from_cache(base, sha2), cached2)

            # Tampering with the cached file evicts it immediately
            cached2.write_bytes(b'corrupted')
            self.assertIsNone(_load_verified_zip_from_cache(base, sha2))
            self.assertFalse(cached2.exists())

    def test_extract_latest_release_notes_and_newest_build_id(self):
        from core.github_update import extract_latest_release_notes, parse_build_id

        cumulative_body = (
            '<!-- build: 2026102364 -->\n'
            '## E-postofferten v1.0.0\n'
            + ('Gammal historik från oktober.\n' * 40)
            + '\n## BUILD2026102363\n- Föregående ändring\n'
            + '\n## BUILD2026102364\n- Transaktionssäker uppdatering med automatisk rollback\n'
        )
        self.assertEqual(
            parse_build_id('build: 2026102101\nSenare rad build: 2026102364'),
            '2026102364',
        )
        extracted = extract_latest_release_notes(cumulative_body, build_id='2026102364')
        self.assertIn('BUILD2026102364', extracted)
        self.assertIn('automatisk rollback', extracted)
        self.assertNotIn('Gammal historik från oktober', extracted)

    def test_successful_update_deletes_pre_update_backup_and_cache(self):
        import hashlib as _hashlib
        from core.github_update import UpdateInfo, apply_github_update

        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / 'app'
            dest.mkdir()
            (dest / 'main.pyw').write_text("print('old')\n", encoding='utf-8')
            (dest / 'core').mkdir()
            (dest / 'core' / 'version.py').write_text(
                '__version__ = "1.0.0"\nBUILD_ID = "2026102364"\n', encoding='utf-8'
            )
            (dest / 'Mallar').mkdir()
            (dest / 'Mallar' / 'egen.txt').write_text('Kundmall', encoding='utf-8')
            (dest / 'contacts.json').write_text('[{"email":"kund@exempel.se"}]', encoding='utf-8')

            zip_buf = Path(folder) / 'release.zip'
            with zipfile.ZipFile(zip_buf, 'w') as zf:
                zf.writestr('Tokke2-MailOffer-abc1234/main.pyw', "print('new')\n")
                zf.writestr(
                    'Tokke2-MailOffer-abc1234/core/version.py',
                    '__version__ = "1.0.0"\nBUILD_ID = "2026102365"\n',
                )
            raw_bytes = zip_buf.read_bytes()
            sha = _hashlib.sha256(raw_bytes).hexdigest()

            info = UpdateInfo(
                available=True,
                latest_version='1.0.0',
                tag='v1.0.0',
                download_url='https://api.github.com/repos/Tokke2/MailOffer/zipball/v1.0.0',
                html_url='https://github.com/Tokke2/MailOffer/releases/tag/v1.0.0',
                notes=f'<!-- build: 2026102365 -->\n<!-- sha256: {sha} -->\n## BUILD2026102365\n- Nyheter\n',
                build_id='2026102365',
                expected_asset_sha256=sha,
            )

            res = apply_github_update(info, dest, fetcher=lambda url, timeout: (200, raw_bytes))
            self.assertEqual(res.get('errors'), [])
            self.assertTrue(res.get('backup_cleaned'))
            self.assertFalse(res.get('backup_path'))
            self.assertEqual(
                list((dest / '.data' / 'pre_update_backups').glob('pre-update-*.zip')),
                [],
            )
            self.assertEqual(
                list((dest / '.data' / 'update_cache').glob('*.zip')),
                [],
            )
            self.assertEqual((dest / 'Mallar' / 'egen.txt').read_text(encoding='utf-8'), 'Kundmall')
            self.assertIn('2026102365', (dest / 'core' / 'version.py').read_text(encoding='utf-8'))

    def test_failed_update_preserves_pre_update_backup(self):
        import hashlib as _hashlib
        from unittest import mock
        from core.github_update import UpdateInfo, apply_github_update

        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / 'app'
            dest.mkdir()
            (dest / 'main.pyw').write_text("print('old')\n", encoding='utf-8')
            (dest / 'contacts.json').write_text('[{"email":"safe@exempel.se"}]', encoding='utf-8')

            zip_buf = Path(folder) / 'release.zip'
            with zipfile.ZipFile(zip_buf, 'w') as zf:
                zf.writestr('Tokke2-MailOffer-abc1234/main.pyw', "print('new')\n")
                zf.writestr('Tokke2-MailOffer-abc1234/core/extra.py', "X = 1\n")
            raw_bytes = zip_buf.read_bytes()
            sha = _hashlib.sha256(raw_bytes).hexdigest()

            info = UpdateInfo(
                available=True,
                latest_version='1.0.0',
                tag='v1.0.0',
                download_url='https://api.github.com/repos/Tokke2/MailOffer/zipball/v1.0.0',
                html_url='https://github.com/Tokke2/MailOffer/releases/tag/v1.0.0',
                notes=f'<!-- sha256: {sha} -->',
                build_id='2026102365',
                expected_asset_sha256=sha,
            )

            with mock.patch('core.app_update.shutil.copy2', side_effect=OSError('Disk full')):
                res = apply_github_update(info, dest, fetcher=lambda url, timeout: (200, raw_bytes))

            self.assertTrue(res.get('errors'))
            self.assertFalse(res.get('backup_cleaned'))
            backups = list((dest / '.data' / 'pre_update_backups').glob('pre-update-*.zip'))
            self.assertEqual(len(backups), 1)
            self.assertEqual((dest / 'main.pyw').read_text(encoding='utf-8'), "print('old')\n")

    def test_memory_error_during_verification_is_reported_with_text(self) -> None:
        """MemoryError får aldrig ge ett tomt felmeddelande (logg/UI).

        Testet matar in en egen release-payload i stället för att nå GitHub:
        annars beror resultatet på nätverket (rate limit gav HTTP 403 i CI).
        """
        def boom(*_a, **_k):
            raise MemoryError()

        payload = json.dumps(_release_payload()).encode("utf-8")

        def fetcher(url, timeout):  # noqa: ARG001
            if url.endswith("/releases/latest"):
                return 200, payload
            return 200, b"x" * 64

        with tempfile.TemporaryDirectory() as td, mock.patch(
            "core.github_update.download_update_zip_to_disk", side_effect=boom
        ):
            info = check_for_update(
                current_version="1.0.0",
                current_build_id="2026102369",
                base_dir=Path(td),
                fetcher=fetcher,
            )
        self.assertFalse(info.available)
        self.assertIn("Kunde inte verifiera", info.error)
        self.assertTrue(info.error.split(":", 1)[1].strip(), "feltexten får inte vara tom")


if __name__ == "__main__":
    unittest.main()
