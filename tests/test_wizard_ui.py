#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offscreen-tester för mall-wizarden + donationsdialogen (PyQt6).

Hopppas över automatiskt om PyQt6 inte kan importeras (t.ex. i ren
CI utan Qt). På Windows/utvecklingsmaskiner körs de headless via
QT_QPA_PLATFORM=offscreen.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from PyQt6.QtWidgets import QApplication

    HAS_QT = True
except Exception:  # pragma: no cover - beror på miljön
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class TestTemplateWizardUi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])

    def _make_wizard(self, tmp: Path, **kwargs):
        from ui.template_wizard import TemplateWizard

        wizard = TemplateWizard(
            None, templates_dir=tmp / "Mallar",
            translate_func=lambda text: text + " [translated]",
            **kwargs,
        )
        wizard.show()
        self.app.processEvents()
        return wizard

    def test_create_txt_template_end_to_end(self) -> None:
        from script.templates import list_placeholders, parse_subject_and_body

        with tempfile.TemporaryDirectory() as td:
            wizard = self._make_wizard(Path(td))
            wizard._name_edit.setText("UI-testmall")
            self.assertEqual(wizard._filename(), "UI-testmall.txt")
            self.assertTrue(wizard.validateCurrentPage())
            wizard.next()  # SV-sidan – exemplet laddas
            self.app.processEvents()
            self.assertIn("::ruta::", wizard._subject_edit.text())
            self.assertTrue(wizard.validateCurrentPage())
            wizard.next()  # EN-sidan
            self.app.processEvents()
            self.assertTrue(wizard._include_en.isChecked())
            self.assertTrue(wizard.validateCurrentPage())
            wizard.next()  # Förhandsgranskning
            self.app.processEvents()
            self.assertIn("Vindruta", wizard._preview_sv.toPlainText())
            self.assertIn("YV1UZ", wizard._preview_en.toPlainText())
            wizard.next()  # Spara
            self.app.processEvents()
            wizard.accept()
            self.assertIsNotNone(wizard.created_path)
            self.assertTrue(wizard.created_path.exists())
            self.assertIn("vin", list_placeholders(wizard.created_path))
            _s, sv = parse_subject_and_body(
                wizard.created_path, {"modell": "V70"}, keep_unknown=True
            )
            self.assertNotIn("VIN", sv)
            _s2, en = parse_subject_and_body(
                wizard.created_path, {"modell": "V70"},
                include_english=True, keep_unknown=True,
            )
            self.assertIn("VIN: ::vin::", en)
            wizard.close()

    def test_validation_blocks_empty_name(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wizard = self._make_wizard(Path(td))
            wizard._name_edit.setText("???")  # saneras till tomt
            # QMessageBox.warning skulle blocka – stubba den i testet
            import ui.template_wizard as wiz_mod

            original = wiz_mod.QMessageBox.warning
            wiz_mod.QMessageBox.warning = staticmethod(lambda *a, **k: None)
            try:
                self.assertFalse(wizard.validateCurrentPage())
            finally:
                wiz_mod.QMessageBox.warning = original
            wizard.close()

    def test_blank_start_gives_empty_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wizard = self._make_wizard(Path(td))
            wizard._radio_blank.setChecked(True)
            wizard._name_edit.setText("Tom")
            wizard.next()
            self.app.processEvents()
            self.assertEqual(wizard._subject_edit.text(), "")
            self.assertEqual(wizard._sv_body_edit.toPlainText(), "")
            wizard.close()


@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class TestDonateDialogUi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])

    def test_dialog_with_and_without_url(self) -> None:
        from ui.donate import DonateDialog

        dialog = DonateDialog(None, donation_url="ko-fi.com/exempel")
        self.assertEqual(dialog._url, "https://ko-fi.com/tokke2")
        dialog._copy_url()
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            self.assertEqual(clipboard.text(), "https://ko-fi.com/tokke2")
        dialog.close()

        # Tomma inställningar -> inbyggda standardlänkar (ägarens riktiga)
        empty = DonateDialog(None, donation_url="")
        self.assertEqual(empty._url, "https://ko-fi.com/tokke2")
        self.assertEqual(empty._paypal_url, "https://paypal.me/Rickard3dPrint")
        self.assertEqual(empty._swish_payload, "C0721817177;50;E-postofferten;6")
        empty.close()

    def test_dialog_paypal_and_swish(self) -> None:
        from ui.donate import DonateDialog

        dialog = DonateDialog(
            None, paypal_url="mittnamn", swish_number="070-123 45 67"
        )
        self.assertEqual(dialog._paypal_url, "https://paypal.me/Rickard3dPrint")
        self.assertEqual(dialog._swish_payload, "C0721817177;50;E-postofferten;6")
        self.assertEqual(dialog._swish_number, "0721817177")
        dialog.close()




@unittest.skipUnless(HAS_QT, "PyQt6 saknas – hoppar UI-tester")
class TestUpdateDeferralUi(unittest.TestCase):
    """Tyst autosökning, manuell installation och säker tyst omstart."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv[:1])
        try:
            from ui.main_window import MainWindow  # noqa: F401
        except Exception as exc:  # saknade deps i lätt miljö
            raise unittest.SkipTest(f"MainWindow otillgänglig: {exc}")

    def _make_window(self):
        import tempfile

        from core.event_bus import EventBus
        from core.recovery_manager import RecoveryManager
        from core.settings_manager import SettingsManager
        from ui.main_window import MainWindow

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / ".portable").touch()
        settings = SettingsManager(Path(tmp.name))
        settings.set("auto_update_check", False)
        settings.set("ui_language", "sv")
        settings.set("close_to_tray", False)
        bus = EventBus()
        win = MainWindow(settings, bus, RecoveryManager(bus))
        self.addCleanup(win.close)
        return win

    @staticmethod
    def _info():
        from core.github_update import UpdateInfo

        return UpdateInfo(
            available=True,
            latest_version="9.9.9",
            tag="v9.9.9",
            download_url="https://example.invalid/x.zip",
        )

    def test_tray_defers_prompt_until_shown(self) -> None:
        win = self._make_window()
        self.assertFalse(win.isVisible())
        prompted: list = []
        win._prompt_update_install = lambda info: prompted.append(info)  # type: ignore[method-assign]
        notices: list = []

        class FakeTray:
            def show_notification(self, title, message):
                notices.append((title, message))

        win._tray_ref = FakeTray()
        info = self._info()
        win._update_check_manual = False
        win._on_update_checked(info)
        self.assertEqual(prompted, [])                 # ingen modal i tray-läge
        self.assertEqual(len(notices), 0)              # ingen tray-notis
        self.assertIs(win._pending_update_info, info)  # information finns kvar för manuell kontroll
        win.show()
        QApplication.processEvents()
        win._maybe_prompt_pending_update()  # samma anrop som timern i show()
        # Frågan väntar till fönstret syns – men den kommer, annars kan
        # uppdateringen ligga kvar oinstallerad för alltid.
        self.assertEqual(prompted, [info])
        win._maybe_prompt_pending_update()
        self.assertEqual(prompted, [info], "frågan fick inte upprepas")

    def test_same_version_check_baselines_fingerprint(self) -> None:
        from core.github_update import UpdateInfo
        from core.version import __version__

        win = self._make_window()
        info = UpdateInfo(
            available=False,
            latest_version=__version__,
            tag="v" + __version__,
            download_url="https://example.invalid/x.zip",
            fingerprint="fp-aktuell",
        )
        win._update_check_manual = False
        win._on_update_checked(info)
        self.assertEqual(
            win.settings.get("installed_release_fingerprint"), "fp-aktuell"
        )

    def test_verified_matching_release_remembers_actual_commit(self):
        from core.github_update import UpdateInfo
        from core.version import __version__
        win = self._make_window()
        info = UpdateInfo(latest_version=__version__, fingerprint="verified", files_compared=True, commit_sha="a" * 40)
        win._update_check_manual = False
        win._on_update_checked(info)
        self.assertEqual(win.settings.get("installed_release_commit"), "a" * 40)
        info.error = "verification failed"
        info.commit_sha = "b" * 40
        win._on_update_checked(info)
        self.assertEqual(win.settings.get("installed_release_commit"), "a" * 40)

    def test_import_images_waits_while_hidden_or_sending(self):
        win = self._make_window()
        with mock.patch("core.mail_images.pending_requests") as pending:
            win._poll_mail_images()
            pending.assert_not_called()
            with mock.patch.object(win, "isVisible", return_value=True):
                win._send_busy = True
                win._poll_mail_images()
                pending.assert_not_called()
                win._send_busy = False

    def test_import_images_confirmation_adds_only_after_approval(self):
        import base64
        from core.mail_images import queue_images, pending_requests
        from PyQt6.QtWidgets import QDialog
        win = self._make_window()
        queue_images(win._base_dir(), [{"name": "test.png", "data": base64.b64encode(b"\x89PNG\r\n\x1a\nexample").decode()}])
        with mock.patch.object(win, "isVisible", return_value=True), mock.patch.object(win, "isMinimized", return_value=False), mock.patch("ui.main_window.QApplication.activeModalWidget", return_value=None), mock.patch.object(QDialog, "exec", return_value=QDialog.DialogCode.Accepted), mock.patch.object(win, "_add_attachment_paths") as add:
            win._poll_mail_images()
            add.assert_called_once()
            self.assertEqual(len(add.call_args.args[0]), 1)
        self.assertEqual(pending_requests(win._base_dir()), [])

    def test_combined_error_log_button_opens_collected_file(self):
        win = self._make_window()
        path = win._base_dir() / "logs/errors.log"
        with mock.patch("core.diagnostics.collect_errors", return_value=path) as collect, mock.patch.object(win, "_explorer") as open_file:
            win._open_combined_errors()
            collect.assert_called_with(win._base_dir())
            open_file.assert_called_once_with(path)

    def test_update_worker_passes_installation_and_commit_to_real_file_check(self):
        from ui.main_window import UpdateWorker
        from core.github_update import UpdateInfo
        win = self._make_window()
        worker = UpdateWorker("check", base_dir=win._base_dir(), installed_commit="a" * 40)
        with mock.patch("core.github_update.check_for_update", return_value=UpdateInfo()) as check:
            worker.run()
            self.assertEqual(check.call_args.kwargs["base_dir"], win._base_dir())
            self.assertEqual(check.call_args.kwargs["installed_commit"], "a" * 40)

    def test_same_version_files_changed_flow(self) -> None:
        from core.github_update import UpdateInfo
        from core.version import __version__

        win = self._make_window()
        win.settings.set("installed_release_fingerprint", "fp-gammal")
        prompted: list = []
        win._prompt_update_install = lambda info: prompted.append(info)  # type: ignore[method-assign]
        info = UpdateInfo(
            available=True,
            latest_version=__version__,
            tag="v" + __version__,
            download_url="https://example.invalid/x.zip",
            fingerprint="fp-ny",
            same_version_files_changed=True,
        )
        win._update_check_manual = True
        win._on_update_checked(info)
        self.assertEqual(prompted, [info])
        # Fingeravtrycket skrivs INTE över förrän uppdateringen installerats
        self.assertEqual(
            win.settings.get("installed_release_fingerprint"), "fp-gammal"
        )

        import ui.main_window as main_mod

        with mock.patch.object(win, "_finish_update_restart") as restart, mock.patch.object(main_mod.QMessageBox, "question", side_effect=AssertionError("No restart question")):
            win._on_update_installed(
                {"copied": ["main.pyw"], "errors": [], "fingerprint": "fp-ny"}
            )
            restart.assert_called_once()
        self.assertEqual(
            win.settings.get("installed_release_fingerprint"), "fp-ny"
        )

    def test_template_bcc_switch_does_not_pollute_manual_recipients(self):
        win = self._make_window()
        win.settings.set("default_bcc", ["global@example.com"])
        win.settings.set("template_bcc_rules", {"A.txt": ["a@example.com"], "B.txt": ["b@example.com"]})
        win._last_tpl = Path("A.txt")
        first = win._gather_send_params()
        self.assertIn("a@example.com", first["recipients_to"])
        self.assertIn("global@example.com", first["default_bcc"])
        win._last_tpl = Path("B.txt")
        second = win._gather_send_params()
        self.assertIn("b@example.com", second["recipients_to"])
        self.assertNotIn("a@example.com", second["recipients_to"])
        self.assertNotIn("a@example.com", second["recipients_bcc"])
        win._last_tpl = None
        self.assertEqual(win._gather_send_params()["default_bcc"], ["global@example.com"])

    def test_template_bcc_label_and_archive_deduplication(self):
        win = self._make_window()
        win.settings.set("default_bcc", ["a@example.com"])
        win.settings.set("template_bcc_rules", {"A.txt": ["A@example.com", "b@example.com"]})
        win._last_tpl = Path("A.txt")
        self.assertEqual(win._default_bcc_with_archive({"archive_copy_email": "b@example.com"}), ["a@example.com", "b@example.com"])
        win._refresh_template_bcc_label()
        self.assertIn("b@example.com", win._template_bcc_label.text())
        win._last_tpl = None
        win._refresh_template_bcc_label()
        self.assertEqual(win._template_bcc_label.text(), "")

    def test_send_locks_before_preflight_and_blocks_reentry(self):
        win = self._make_window()
        label = win.btn_send.text()
        def prepare(*args):
            self.assertTrue(win._send_busy)
            self.assertFalse(win.btn_send.isEnabled())
            self.assertFalse(win._btn_send_step.isEnabled())
            self.assertIn("⏳", win.btn_send.text())
            win._send()  # Simulate a shortcut during a nested modal event loop.
            return False
        with mock.patch.object(win, "_begin_send", side_effect=prepare) as begin:
            win._send()
            begin.assert_called_once()
        self.assertFalse(win._send_busy)
        self.assertTrue(win.btn_send.isEnabled())
        self.assertEqual(win.btn_send.text(), label)

    def test_send_start_exception_unlocks_buttons(self):
        win = self._make_window()
        with mock.patch.object(win, "_begin_send", side_effect=RuntimeError("start failed")), mock.patch("ui.main_window.QMessageBox.critical"):
            win._send()
        self.assertFalse(win._send_busy)
        self.assertTrue(win.btn_send.isEnabled())

    def test_send_lock_held_until_worker_and_result_handling_finish(self):
        win = self._make_window()
        with mock.patch.object(win, "_begin_send", return_value=True):
            win._send()
        self.assertTrue(win._send_busy)
        with mock.patch.object(win, "_handle_send_done") as done:
            win._send_done(mock.Mock())
            done.assert_called_once()
        self.assertFalse(win._send_busy)
        self.assertTrue(win.btn_send.isEnabled())

    def test_registration_warning_is_in_preflight(self):
        win = self._make_window()
        params = win._gather_send_params()
        params["replacements"] = {"reg": "abc-123"}
        with mock.patch.object(win, "_load_history", return_value=[{"replacements": {"reg": "ABC123"}}]):
            report = win._preflight_report(params)
        self.assertIn(("registration_duplicate", {"reg": "ABC123", "count": 1}), report.warnings)

    def test_registration_warning_no_cancels_without_worker(self):
        from types import SimpleNamespace
        from PyQt6.QtWidgets import QMessageBox
        win = self._make_window()
        params = win._gather_send_params()
        params.update(recipients_to=["a@example.com"], recipients_bcc=[], include_english=False)
        report = SimpleNamespace(total=1, blockers=[], warnings=[("registration_duplicate", {"reg": "ABC123", "count": 1})])
        with mock.patch.object(win, "_gather_send_params", return_value=params), mock.patch.object(win, "_preflight_report", return_value=report), mock.patch.object(win, "_format_preflight_text", return_value="warning"), mock.patch("ui.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.No), mock.patch("ui.main_window.SendWorker") as worker, mock.patch.object(win, "_confirm_send") as confirm:
            win._send()
            worker.assert_not_called()
            confirm.assert_not_called()
        self.assertFalse(win._send_busy)
        self.assertTrue(win.btn_send.isEnabled())

    def test_cache_cleanup_timer_and_manual_smart_filter(self):
        win = self._make_window()
        self.assertTrue(win._cache_cleanup_timer.isActive())
        self.assertEqual(win._cache_cleanup_timer.interval(), 600_000)
        with mock.patch("core.smart_cache.run_due_cleanup", return_value={"removed": 1, "bytes": 20, "errors": 0}) as clean:
            win._run_cache_cleanup(manual=True)
            clean.assert_called_once_with(win._base_dir(), win.settings, force=True)

    def test_cache_cleanup_waits_for_sending_and_install(self):
        win = self._make_window()
        with mock.patch("core.smart_cache.run_due_cleanup") as clean:
            worker = mock.Mock()
            worker.isRunning.return_value = True
            win._worker = worker
            win._run_cache_cleanup()
            clean.assert_not_called()
            win._worker = None
            win._update_install_active = True
            win._run_cache_cleanup()
            clean.assert_not_called()
            win._update_install_active = False

    def test_periodic_timer_and_quiet_visible_check(self):
        """Tyst sökning visar ingen statusrad – men frågan ställs när fönstret syns.

        Tidigare lämnades en tyst funnen uppdatering oinstallerad för alltid
        (den frågades bara om sökningen var manuell). Nu får användaren en
        fråga – en gång – i stället för en uppdatering som aldrig kommer.
        """
        win = self._make_window()
        self.assertTrue(win._update_schedule.isActive())
        self.assertEqual(win._update_schedule.interval(), 60_000)
        win.show()
        with mock.patch.object(win, "_prompt_update_install") as prompt, mock.patch.object(win, "_notify_update_via_tray") as notify:
            win._update_check_manual = False
            win._pending_update_prompted = False
            win._on_update_checked(self._info())
            notify.assert_not_called()          # ingen tray-notis med synligt fönster
            prompt.assert_not_called()          # ingen dialog direkt i sökningen
            win._maybe_prompt_pending_update()
            self.assertEqual(prompt.call_count, 1)
            win._maybe_prompt_pending_update()
            self.assertEqual(prompt.call_count, 1)  # aldrig i en loop

    def test_midnight_auto_update_installs_silently(self) -> None:
        """00:00-regeln: hittad uppdatering installeras tyst, utan dialog."""
        win = self._make_window()
        calls: list = []
        win._install_update = lambda info, silent=False: calls.append((info, silent))  # type: ignore[method-assign]
        win._prompt_update_install = lambda info: calls.append("prompt")  # type: ignore[method-assign]
        win._update_check_manual = False
        win._update_check_auto_install = True
        with mock.patch.object(
            win, "_status"
        ):
            win._on_update_checked(self._info())
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], True)
        self.assertFalse(win._update_check_auto_install)

    def test_midnight_schedule_sets_daily_date_and_auto_install(self) -> None:
        from core.github_update import now_iso

        win = self._make_window()
        win.settings.set("auto_update_check", True)
        win.settings.set("auto_midnight_update", True)
        win.settings.set("last_midnight_auto_update_date", "")
        win.settings.set("last_update_check", now_iso())  # 12h-regeln pausad
        checked: list = []
        win._check_updates = lambda manual=True, auto_install=False: checked.append(  # type: ignore[method-assign]
            (manual, auto_install)
        )
        win._maybe_auto_check_update()
        self.assertEqual(checked, [(False, True)])
        # Samma dygn → ingen ny nattkörning; 12-timmarsregeln tar över
        # och får aldrig sätta auto_install=True.
        win._maybe_auto_check_update()
        # Varken nattkörning eller 12-timmarskörning ska starta nu.
        self.assertEqual(checked, [(False, True)])
        self.assertTrue(win.settings.get("last_midnight_auto_update_date"))

    def test_midnight_auto_update_can_be_disabled(self) -> None:
        win = self._make_window()
        win.settings.set("auto_update_check", True)
        win.settings.set("auto_midnight_update", False)
        win.settings.set("last_update_check", "")
        checked: list = []
        win._check_updates = lambda manual=True, auto_install=False: checked.append(  # type: ignore[method-assign]
            (manual, auto_install)
        )
        win._maybe_auto_check_update()
        self.assertEqual(checked, [(False, False)])

    def test_midnight_install_failure_stays_modal_free(self) -> None:
        win = self._make_window()
        import ui.main_window as main_mod

        win._update_install_silent = True
        with mock.patch.object(win, "_status") as status, mock.patch.object(
            main_mod.QMessageBox, "warning", side_effect=AssertionError("modal")
        ):
            win._on_update_failed("nätverkstimeout")
        status.assert_called_once()
        self.assertFalse(win._update_install_silent)

    def test_restart_is_never_stopped_by_close_to_tray(self) -> None:
        """Automatisk omstart efter uppdatering får inte fastna i brickan."""
        from PyQt6.QtGui import QCloseEvent

        win = self._make_window()
        win.settings.set("close_to_tray", True)  # standardläget
        with mock.patch.object(win, "save_geometry"), mock.patch.object(
            win, "_save_draft_at_exit"
        ), mock.patch("ui.main_window.QApplication.instance") as instance:
            instance.return_value = mock.Mock()
            win._restart_app()
            instance.return_value.exit.assert_called_once_with(0)
        event = QCloseEvent()
        event.ignore()
        win.closeEvent(event)
        self.assertTrue(event.isAccepted(), "omstart måste släppas igenom")

    def test_update_finishes_with_automatic_restart(self) -> None:
        win = self._make_window()
        win.settings.set("auto_restart_after_update", True)
        win.settings.set("close_to_tray", True)
        with mock.patch.object(win, "_finish_update_restart") as restart:
            win._on_update_installed(
                {"copied": ["main.pyw"], "errors": [], "fingerprint": "fp-1"}
            )
            restart.assert_called_once()

    def test_update_can_skip_restart_when_disabled(self) -> None:
        win = self._make_window()
        win.settings.set("auto_restart_after_update", False)
        with mock.patch.object(win, "_restart_app") as restart, mock.patch.object(
            win, "_status"
        ), mock.patch("core.update_session.save_session"):
            win._finish_update_restart()
            restart.assert_not_called()

    def test_log_maintenance_timer_and_three_active_files(self) -> None:
        win = self._make_window()
        self.assertTrue(win._log_maintenance_timer.isActive())
        self.assertEqual(win._log_maintenance_timer.interval(), 3_600_000)
        logs = win._base_dir() / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "app.log.1").write_text("gammal", encoding="utf-8")
        with mock.patch("ui.main_window.log") as log_mock:
            win._run_daily_log_maintenance()
        self.assertFalse((logs / "app.log.1").exists())
        from core.daily_logs import MAX_ACTIVE_LOG_FILES, active_log_file_count

        self.assertLessEqual(active_log_file_count(logs), MAX_ACTIVE_LOG_FILES)

    def test_settings_has_midnight_auto_update_checkbox(self) -> None:
        win = self._make_window()
        checkbox = win._settings_widgets.get("auto_midnight_update")
        self.assertIsNotNone(checkbox)
        self.assertTrue(checkbox.isChecked())

    def test_silent_restart_saves_and_restores_compose_state(self):
        win = self._make_window()
        win._free_edit.setPlainText("Unsent text")
        win._editor.setPlainText("Unsent body")
        win._add_recipient("to", email="draft@example.com", show_warning=False, lang="en")
        path = win._update_session_path()
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        with mock.patch.dict(os.environ, {}, clear=False), mock.patch.object(win, "_restart_app") as restart:
            win._finish_update_restart()
            restart.assert_called_once()
        self.assertNotIn("password", path.read_text())
        win._free_edit.clear()
        win._to_list.clear()
        win._restore_update_session()
        self.assertEqual(win._free_edit.toPlainText(), "Unsent text")
        self.assertIn("draft@example.com", win._list_items(win._to_list))
        self.assertFalse(path.exists())

    def test_restart_waits_for_active_send(self):
        win = self._make_window()
        worker = mock.Mock()
        worker.isRunning.return_value = True
        win._worker = worker
        with mock.patch("ui.main_window.QTimer.singleShot") as later, mock.patch.object(win, "_restart_app") as restart:
            win._finish_update_restart()
            restart.assert_not_called()
            later.assert_called_once()
        win._worker = None

    def test_restart_survives_a_failed_session_save(self):
        """(#F62/#F66) Arbetsläget är en bekvämlighet – uppdateringen är kravet.

        Tidigare krävde testet motsatsen (att en misslyckad sparning skulle
        stoppa omstarten), vilket lämnade användaren med gammal kod i minnet.
        Nu ska omstarten ske ändå, och felet ska synas i loggen.
        """
        win = self._make_window()
        win.settings.set("auto_restart_after_update", True)
        with mock.patch(
            "core.update_session.save_session", side_effect=OSError("disk full")
        ), mock.patch.object(win, "_restart_app") as restart, mock.patch(
            "ui.main_window.log"
        ) as log_mock:
            win._finish_update_restart()
            restart.assert_called_once_with(reason="update")
            self.assertTrue(
                any(
                    "arbetsläget" in str(call.args[0]).lower()
                    for call in log_mock.exception.call_args_list
                ),
                "det misslyckade sessionsparandet ska loggas",
            )

    def test_partial_update_does_not_restart(self):
        """Delvis uppdatering ska visa felet – men aldrig starta om.

        (#F66) Testet öppnade tidigare en *riktig* modal dialog (bara
        ``QMessageBox`` var patchad), och på Windows hängde sig därför hela
        testsviten i 15 minuter. Nu patchas den väg som faktiskt används.
        """
        win = self._make_window()
        shown: list = []
        with mock.patch.object(
            win, "_show_update_failure", side_effect=shown.append
        ) as failure, mock.patch.object(win, "_finish_update_restart") as restart:
            win._on_update_installed(
                {"copied": ["a.py"], "errors": ["locked file"], "fingerprint": "not-installed"}
            )
            restart.assert_not_called()
            failure.assert_called_once()
        self.assertIn("locked file", shown[0])
        self.assertNotEqual(win.settings.get("installed_release_fingerprint"), "not-installed")

    def test_manual_check_prompts_immediately(self) -> None:
        win = self._make_window()
        prompted: list = []
        win._prompt_update_install = lambda info: prompted.append(info)  # type: ignore[method-assign]
        info = self._info()
        win._update_check_manual = True
        win._on_update_checked(info)
        self.assertEqual(prompted, [info])

    def test_silent_restart_preserves_no_vin_and_pending_banner_updates(self) -> None:
        from core.github_update import UpdateInfo
        from core.version import __version__

        win = self._make_window()
        win._on_no_vin_toggled(True)
        if win._no_vin_cb is not None:
            win._no_vin_cb.setChecked(True)
        path = win._update_session_path()
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        with mock.patch.dict(os.environ, {}, clear=False), mock.patch.object(win, "_restart_app") as restart:
            win._finish_update_restart()
            restart.assert_called_once()
        win._on_no_vin_toggled(False)
        if win._no_vin_cb is not None:
            win._no_vin_cb.setChecked(False)
        self.assertFalse(win._is_no_vin_checked())
        win._restore_update_session()
        self.assertTrue(win._is_no_vin_checked())

        # Pending update banner shows when silent check finds an update and hides once cleared
        info = self._info()
        win._update_check_manual = False
        win._on_update_checked(info)
        self.assertFalse(win._pending_update_frame.isHidden())
        win._on_update_checked(UpdateInfo(available=False, latest_version=__version__))
        self.assertTrue(win._pending_update_frame.isHidden())

    def test_settings_has_dedicated_profiles_subtab_and_max_height_startup(self) -> None:
        from PyQt6.QtGui import QGuiApplication

        win = self._make_window()
        self.assertEqual(win._settings_subtabs.count(), 4)
        self.assertEqual(win._settings_subtabs.tabText(0), "Avsändarprofiler")

        win.settings.set("window_geometry", "")
        win._restore_geo()
        screen = win.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            self.assertEqual(win.height(), screen.availableGeometry().height())

    def test_template_wizard_has_ruta_glass_type_dropdown(self) -> None:
        import tempfile
        from pathlib import Path
        from script.templates import PLACEHOLDER_DROPDOWNS
        from ui.template_wizard import TemplateWizard, _PlaceholderDropdown

        with tempfile.TemporaryDirectory() as tmp:
            wiz = TemplateWizard(None, templates_dir=Path(tmp) / "Mallar")
            self.addCleanup(wiz.close)
            expected = PLACEHOLDER_DROPDOWNS["ruta"]
            self.assertEqual(wiz._ruta_quick_combo.count(), len(expected))
            wiz._subject_edit.setText("Offert ::ruta::")
            wiz._refresh_preview_page()
            self.assertIsInstance(wiz._test_inputs.get("ruta"), _PlaceholderDropdown)
            wiz._test_inputs["ruta"].setText("Bakruta")
            self.assertIn("Bakruta", wiz._preview_sv.toPlainText())

    def test_tables_support_column_sorting_and_moving_and_preserve_history_index(self) -> None:
        from PyQt6.QtCore import Qt

        win = self._make_window()
        table = win._history_table
        self.assertTrue(table.isSortingEnabled())
        self.assertTrue(table.horizontalHeader().sectionsMovable())

        if getattr(win, "_contacts_tab", None) is not None and hasattr(win._contacts_tab, "_tree"):
            self.assertTrue(win._contacts_tab._tree.header().sectionsMovable())

        rows = [
            {"timestamp": "2026-11-24T08:00:00", "subject": "Zebra", "template": "A.txt", "to": ["a@example.com"], "bcc": [], "attachments": [], "success": True},
            {"timestamp": "2026-11-24T09:00:00", "subject": "Alfa", "template": "B.txt", "to": ["b@example.com", "c@example.com"], "bcc": [], "attachments": ["x.jpg"], "success": True},
        ]
        win._save_history(rows)
        win._refresh_history()
        # Sort ascending by Ämne (col 1): "Alfa" (row_idx 0 in reversed list) vs "Zebra" (row_idx 1)
        table.sortItems(1, Qt.SortOrder.DescendingOrder)
        # Visual row 0 is now "Zebra", which is index 1 in self._history_rows
        table.horizontalHeader().moveSection(1, 0)
        table.selectRow(0)
        table.setCurrentCell(0, 0)
        resolved_idx = win._history_current_row()
        self.assertEqual(win._history_rows[resolved_idx]["subject"], "Zebra")

    def test_resolve_all_open_errors_removes_from_active_error_log(self) -> None:
        from core.open_errors import open_issues, record_error

        win = self._make_window()
        logs_dir = win._base_dir() / "logs"
        record_error(logs_dir, "app.log", "2026-11-24 10:00:00 | ERROR | Testfel som sedan fixats")
        self.assertGreaterEqual(len(open_issues(logs_dir)), 1)
        self.assertTrue((logs_dir / "errors.log").read_text(encoding="utf-8").strip())

        cleared = win._resolve_all_open_errors(confirm=False)
        self.assertGreaterEqual(cleared, 1)
        self.assertEqual(open_issues(logs_dir), [])
        self.assertEqual((logs_dir / "errors.log").read_text(encoding="utf-8").strip(), "")


if __name__ == "__main__":
    unittest.main()
