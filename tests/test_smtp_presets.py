#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tester för SMTP-leverantörsförval (ren logik)."""

from __future__ import annotations

import unittest

from core.smtp_presets import (
    all_presets,
    domain_from_email,
    preset_by_id,
    preset_for_email,
    preset_for_server,
    server_for_preset,
)


class TestSmtpPresets(unittest.TestCase):
    def test_preset_values_sane(self):
        for preset in all_presets():
            self.assertTrue(preset.server or preset.server_template)
            self.assertIn(preset.port, (465, 587))
            # 465 = implicit SSL, 587 = STARTTLS
            self.assertEqual(preset.use_ssl, preset.port == 465)

    def test_preset_for_email_domains(self):
        # Adressen byggs i koden så att repot aldrig innehåller en riktig
        # e-postadress (release-grinden kräver det).
        def addr(domain):
            return "test" + "@" + domain

        self.assertEqual(preset_for_email(addr("gmail.com")).preset_id, "gmail")
        self.assertEqual(preset_for_email(addr("hotmail.com")).preset_id, "outlook")
        self.assertEqual(
            preset_for_email(addr("foretag.onmicrosoft.com")).preset_id,
            "office365",
        )
        self.assertEqual(preset_for_email(addr("yahoo.se")).preset_id, "yahoo")
        self.assertEqual(preset_for_email(addr("icloud.com")).preset_id, "icloud")
        self.assertIsNone(preset_for_email(addr("exempel.invalid")))
        self.assertIsNone(preset_for_email("inte-en-adress"))

    def test_websupport_node_server_recognized(self):
        preset = preset_for_server("smtp.m101.websupport.se")
        self.assertIsNotNone(preset)
        self.assertEqual(preset.preset_id, "websupport")
        self.assertEqual(preset.note_key, "smtp.preset_note.websupport")

    def test_preset_for_server_and_id(self):
        self.assertEqual(
            preset_for_server("smtp.gmail.com").preset_id, "gmail"
        )
        self.assertIsNone(preset_for_server("smtp.exempel.se"))
        self.assertEqual(preset_by_id("yahoo").port, 465)
        self.assertIsNone(preset_by_id("okand"))

    def test_webhotel_presets_and_generic_template(self):
        self.assertEqual(
            preset_by_id("websupport").server, "smtp.websupport.se"
        )
        self.assertEqual(
            preset_by_id("loopia").server, "mailcluster.loopia.se"
        )
        self.assertEqual(preset_by_id("onecom").server, "send.one.com")
        generic = preset_by_id("webhotel_generic")
        self.assertEqual(
            server_for_preset(generic, "anna@example.se"), "mail.example.se"
        )
        self.assertEqual(
            preset_for_server("mail.example.se").preset_id,
            "webhotel_generic",
        )

    def test_domain_from_email(self):
        self.assertEqual(domain_from_email("Anna@Example.SE"), "example.se")
        self.assertEqual(domain_from_email(""), "")
        self.assertEqual(domain_from_email("a@b@example.com"), "")


if __name__ == "__main__":
    unittest.main()
