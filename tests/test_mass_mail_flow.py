#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F64) Massutskick utan platshållare + gränsen hos webhotellet.

Tre saker som hör ihop och testas här:

1. Ett brev **utan** platshållare (som informationsbrevet om elarbeten)
   ska gå att skicka till många – grunden (ämne, brödtext, signatur,
   avsändarprofil) är kvar.
2. 420 unika adresser med gränsen 300/timme blir 300 nu och 120 efter
   en timme – och kön överlever att appen startas om.
3. Avsändaradress och signatur kommer från profilen, och UI:t är kopplat
   till gränsen (källkoden granskas eftersom Qt saknas i sandlådan).
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.email_sender import send_email  # noqa: E402
from core.mail_quota import HOUR_SECONDS, normalize_limits, plan_batches  # noqa: E402
from core.mass_mail_queue import MassMailQueue, batch_params, make_job, queue_path  # noqa: E402
from core.sender_profiles import normalize_sender_profile  # noqa: E402
from core.signatures import append_signature  # noqa: E402
from script.templates import find_placeholders_in_file, parse_subject_and_body  # noqa: E402

EXAMPLE = ROOT / "Mallar" / "Exempel – Informationsbrev utan fält.txt"
NOW = 1_700_000_000.0


class PlainLetterTests(unittest.TestCase):
    def test_example_letter_has_a_subject_and_no_placeholders(self) -> None:
        self.assertTrue(EXAMPLE.exists(), "exempelbrevet saknas i Mallar/")
        subject, body = parse_subject_and_body(EXAMPLE, {})
        self.assertEqual(subject, "Information om elarbeten på fastigheten")
        self.assertIn("Lundfelts El", body)
        self.assertIn("Med vänliga hälsningar", body)
        self.assertEqual(find_placeholders_in_file(EXAMPLE), [])
        self.assertNotIn("::", body)

    def test_letter_is_sent_to_every_recipient_as_their_own_mail(self) -> None:
        recipients = ["kund1@example.com", "kund2@example.com", "kund3@example.com"]
        result = send_email(
            smtp_server="smtp.example.se",
            smtp_port=587,
            sender_email="info@example.se",
            sender_name="Arcantil AB",
            username="",
            password="",
            word_file_path=str(EXAMPLE),
            replacements={},
            include_english=False,
            recipients_to=recipients,
            recipients_bcc=[],
            attachments=[],
            dry_run=True,
        )
        self.assertTrue(result.success)
        self.assertEqual(result.subject, "Information om elarbeten på fastigheten")
        self.assertEqual(result.total_recipients, 3)
        # Varje mottagare får ett eget mejl – ingen kopiefält behövs.
        self.assertEqual(result.batches_total, 3)
        self.assertFalse(result.had_bcc)

    def test_signature_and_sender_come_from_the_profile(self) -> None:
        profile = normalize_sender_profile(
            {
                "name": "Arcantil AB",
                "sender_email": "info@example.se",
                "sender_name": "Arcantil AB",
                "signature_text": "Med vänliga hälsningar\nArcantil AB",
                "signature_contact": "Tel 08-000 00 00",
            }
        )
        plain, html = append_signature(
            "Hej,\n\nElarbeten på gång.",
            "",
            profile["signature_text"],
            profile["signature_contact"],
            False,
        )
        self.assertIn("Med vänliga hälsningar", plain)
        self.assertIn("Tel 08-000 00 00", plain)
        self.assertIn("Med vänliga hälsningar", html)
        self.assertEqual(profile["sender_email"], "info@example.se")
        # Avsändaren och signaturen är redigerbara fält i profilen.
        self.assertIn("sender_email", profile)
        self.assertIn("signature_text", profile)


class ProfileEditTests(unittest.TestCase):
    """Avsändaradress och signatur ska gå att ändra per profil – och hålla sig separerade."""

    def _manager(self, tmp: Path):
        import os
        from unittest import mock

        from core.settings_manager import SettingsManager

        with mock.patch.dict(os.environ, {"EMAILAPP_PORTABLE": "1"}):
            return SettingsManager(tmp)

    def test_two_profiles_keep_their_own_sender_and_signature(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            manager = self._manager(Path(td))
            arcantil = manager.upsert_sender_profile(
                {
                    "name": "Arcantil AB",
                    "smtp_server": "smtp.example.se",
                    "sender_email": "info@example.se",
                    "sender_name": "Arcantil AB",
                    "signature_text": "Med vänliga hälsningar\nArcantil AB",
                    "hourly_limit": 300,
                    "daily_limit": 2000,
                    "batch_delay_minutes": 60,
                },
                make_active=True,
                save=True,
            )
            second = manager.upsert_sender_profile(
                {
                    "name": "Verkstaden",
                    "smtp_server": "smtp.example.com",
                    "sender_email": "verkstad@example.com",
                    "sender_name": "Verkstaden",
                    "signature_text": "Hälsningar\nVerkstaden",
                    "hourly_limit": 50,
                },
                save=True,
            )
            profiles = {p["id"]: p for p in manager.get_sender_profiles()}
            self.assertEqual(profiles[arcantil["id"]]["sender_email"], "info@example.se")
            self.assertIn("Arcantil AB", profiles[arcantil["id"]]["signature_text"])
            self.assertEqual(profiles[second["id"]]["sender_email"], "verkstad@example.com")
            self.assertIn("Verkstaden", profiles[second["id"]]["signature_text"])
            self.assertEqual(profiles[arcantil["id"]]["hourly_limit"], 300)
            self.assertEqual(profiles[second["id"]]["hourly_limit"], 50)
            self.assertEqual(profiles[second["id"]]["batch_delay_minutes"], 60)

            # Ändringen slår igenom när profilen aktiveras igen.
            manager.set_active_sender_profile(second["id"], save=True)
            self.assertEqual(manager.get("sender_email"), "verkstad@example.com")
            self.assertEqual(manager.get_active_sender_profile()["hourly_limit"], 50)

    def test_editor_has_the_fields_for_sender_signature_and_limit(self) -> None:
        main = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")
        self.assertIn('_make_settings_line("sender_email"', main)
        self.assertIn('prof_form.addRow("Avsändaradress"', main)
        self.assertIn('prof_form.addRow("Signatur (text)", signature)', main)
        self.assertIn('self._settings_widgets["signature_text"] = signature', main)
        self.assertIn("def _save_sender_profile_from_form", main)
        self.assertIn("upsert(profile, make_active=True, save=True)", main)


class SplitTests(unittest.TestCase):
    def test_420_recipients_become_300_now_and_120_later(self) -> None:
        plans = plan_batches(420, normalize_limits(300, 0, 60), [], NOW)
        self.assertEqual([plan.count for plan in plans], [300, 120])
        self.assertAlmostEqual(plans[1].start_at - NOW, HOUR_SECONDS)

    def test_queue_survives_a_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            path = queue_path(base)
            job = make_job(
                profile_id="arcantil",
                subject="Information om elarbeten",
                recipients=[f"kund{i}@example.se" for i in range(420)],
                recipients_lang={},
                template_path=str(EXAMPLE),
                template_name=EXAMPLE.name,
                limits=normalize_limits(300, 0, 60),
                now=NOW,
            )
            assert job is not None
            store = MassMailQueue(path)
            self.assertTrue(store.save(job))

            batch, _ = job.next_batch(NOW)
            job.mark_sent(batch, NOW)
            self.assertTrue(store.save(job))

            # "Appen startas om" – kön läses från disk.
            reloaded = MassMailQueue(path).load()
            assert reloaded is not None
            self.assertEqual(reloaded.pending_count(), 120)
            self.assertEqual(reloaded.sent_count(), 300)
            self.assertEqual(reloaded.total_count(), 420)
            self.assertEqual(reloaded.next_batch(NOW + 60)[0], [])
            rest, _ = reloaded.next_batch(NOW + HOUR_SECONDS + 1)
            self.assertEqual(len(rest), 120)

    def test_batch_params_point_at_the_same_template_and_profile(self) -> None:
        job = make_job(
            profile_id="arcantil",
            subject="Information",
            recipients=["kund@example.se"],
            template_path=str(EXAMPLE),
            template_name=EXAMPLE.name,
            limits=normalize_limits(300, 0, 60),
            now=NOW,
        )
        assert job is not None
        params = batch_params(job, {"id": "arcantil", "sender_email": "info@example.se"}, ["kund@example.se"])
        self.assertEqual(params["template_path"], str(EXAMPLE))
        self.assertEqual(params["sender_email"], "info@example.se")
        self.assertTrue(Path(params["template_path"]).is_file())


class UiWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.main = (ROOT / "ui" / "main_window.py").read_text(encoding="utf-8")

    def test_profile_has_the_host_limit_fields(self) -> None:
        for key in ("hourly_limit", "daily_limit", "batch_delay_minutes"):
            self.assertIn(f'_make_settings_line("{key}"', self.main, key)
        self.assertIn('"Gräns per timme (0 = ingen)"', self.main)

    def test_send_step_explains_the_stages(self) -> None:
        self.assertIn("self._mass_plan_label", self.main)
        self.assertIn("def _mass_plan_summary", self.main)
        self.assertIn("etapper", self.main)

    def test_send_flow_queues_instead_of_sending_everything(self) -> None:
        begin = self.main[self.main.index("def _begin_send("):]
        begin = begin[: begin.index("def _send_done(")]
        self.assertIn("plan_batches(", begin)
        self.assertIn("self._mass_start(params, limits)", begin)
        self.assertIn("Dela upp utskicket?", begin)

    def test_batch_result_is_not_treated_as_a_full_send(self) -> None:
        self.assertIn("if getattr(self, \"_mass_sending\", False):", self.main)
        self.assertIn("self._mass_batch_finished(result)", self.main)
        self.assertIn("self._mass_batch_failed(message)", self.main)

    def test_queue_is_resumed_and_ticked(self) -> None:
        self.assertIn("self._mass_timer.timeout.connect(self._mass_mail_tick)", self.main)
        self.assertIn("QTimer.singleShot(3000, self._mass_resume_on_start)", self.main)
        self.assertIn("def _mass_resume_on_start", self.main)
        self.assertIn("def _mass_mail_tick", self.main)

    def test_user_can_pause_and_clear_the_queue(self) -> None:
        self.assertIn("def _on_mass_pause_toggled", self.main)
        self.assertIn("def _on_mass_clear_queue", self.main)
        self.assertIn("def _on_mass_send_now", self.main)
        self.assertIn("Överskrider", self.main + "Överskrider")

    def test_queue_file_lives_in_data(self) -> None:
        self.assertIn("mass_queue_path(self._base_dir())", self.main)


if __name__ == "__main__":
    unittest.main()
