#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F64) Utskottskön – den ska tåla att appen stängs och aldrig läcka lösenord."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.mail_quota import HOUR_SECONDS, normalize_limits  # noqa: E402
from core.mass_mail_queue import (  # noqa: E402
    MassMailJob,
    MassMailQueue,
    QUEUE_FILENAME,
    batch_params,
    job_from_params,
    make_job,
    queue_path,
    sanitize_for_queue,
    unique_recipients,
)

NOW = 1_700_000_000.0


def _recipients(count: int):
    return [f"kund{i}@example.se" for i in range(count)]


class RecipientTests(unittest.TestCase):
    def test_duplicates_are_removed_case_insensitively(self) -> None:
        values = ["A@Example.se", "a@example.se", "", "  ", "b@example.se", None]
        self.assertEqual(unique_recipients(values), ["A@Example.se", "b@example.se"])

    def test_order_is_kept(self) -> None:
        self.assertEqual(unique_recipients(["c@example.se", "a@example.se"]),
                         ["c@example.se", "a@example.se"])


class JobTests(unittest.TestCase):
    def test_420_recipients_are_sent_in_two_stages(self) -> None:
        job = make_job(
            profile_id="arcantil",
            subject="Information om elarbeten",
            recipients=_recipients(420),
            limits=normalize_limits(300, 0, 60),
            now=NOW,
        )
        assert job is not None
        batch, following = job.next_batch(NOW)
        self.assertEqual(len(batch), 300)
        self.assertAlmostEqual(following - NOW, HOUR_SECONDS)
        job.mark_sent(batch, NOW)
        self.assertEqual(job.progress_text(), "300/420 skickade (71 %), 120 kvar")
        self.assertEqual(job.next_batch(NOW + 60)[0], [])
        rest, following = job.next_batch(NOW + HOUR_SECONDS + 1)
        self.assertEqual(len(rest), 120)
        self.assertEqual(following, 0.0)
        job.mark_sent(rest, NOW + HOUR_SECONDS + 1)
        self.assertTrue(job.done())

    def test_job_without_limits_sends_everything(self) -> None:
        job = make_job(
            profile_id="p", subject="S", recipients=_recipients(5), now=NOW
        )
        assert job is not None
        batch, following = job.next_batch(NOW)
        self.assertEqual(len(batch), 5)
        self.assertEqual(following, 0.0)

    def test_paused_job_sends_nothing(self) -> None:
        job = make_job(profile_id="p", subject="S", recipients=_recipients(3), now=NOW)
        assert job is not None
        job.paused = True
        self.assertEqual(job.next_batch(NOW), ([], 0.0))
        self.assertEqual(job.next_due(NOW), 0.0)
        job.paused = False
        self.assertEqual(len(job.next_batch(NOW)[0]), 3)

    def test_failed_recipients_are_not_retried_automatically(self) -> None:
        job = make_job(profile_id="p", subject="S", recipients=_recipients(2), now=NOW)
        assert job is not None
        job.mark_failed(["kund0@example.se"], "550 okänd mottagare")
        self.assertEqual(job.pending(), ["kund1@example.se"])
        self.assertEqual(job.failed_count(), 1)
        self.assertEqual(job.failed["kund0@example.se"], "550 okänd mottagare")

    def test_send_times_drive_the_quota(self) -> None:
        job = make_job(
            profile_id="p",
            subject="S",
            recipients=_recipients(10),
            limits=normalize_limits(5, 0, 60),
            now=NOW,
        )
        assert job is not None
        batch, _ = job.next_batch(NOW)
        job.mark_sent(batch, NOW)
        self.assertEqual(job.pending_count(), 5)
        self.assertEqual(len(job.send_times), 5)

    def test_limits_are_stored_and_normalized(self) -> None:
        job = make_job(
            profile_id="p",
            subject="S",
            recipients=_recipients(1),
            limits=normalize_limits("300", "0", "45"),
            now=NOW,
        )
        assert job is not None
        self.assertEqual(job.limits().hourly, 300)
        self.assertEqual(job.limits().delay_minutes, 45)

    def test_empty_recipient_list_gives_no_job(self) -> None:
        self.assertIsNone(make_job(profile_id="p", subject="S", recipients=[]))
        self.assertIsNone(make_job(profile_id="p", subject="S", recipients=["", "  "]))


class SerializationTests(unittest.TestCase):
    def test_roundtrip_keeps_everything_needed(self) -> None:
        job = make_job(
            profile_id="arcantil",
            subject="Information",
            recipients=_recipients(3),
            recipients_lang={"kund0@example.se": "en"},
            template_path="Mallar/brev.txt",
            template_name="brev.txt",
            free_text="Fritext",
            attachments=["bilaga.pdf"],
            replacements={"ort": "Kista"},
            include_english=True,
            limits=normalize_limits(2, 0, 60),
            now=NOW,
        )
        assert job is not None
        job.mark_sent(["kund0@example.se"], NOW)
        restored = MassMailJob.from_dict(json.loads(json.dumps(job.to_dict())))
        assert restored is not None
        self.assertEqual(restored.job_id, job.job_id)
        self.assertEqual(restored.subject, "Information")
        self.assertEqual(restored.recipients, job.recipients)
        self.assertEqual(restored.recipients_lang["kund0@example.se"], "en")
        self.assertEqual(restored.attachments, ["bilaga.pdf"])
        self.assertEqual(restored.replacements, {"ort": "Kista"})
        self.assertEqual(restored.sent_count(), 1)
        self.assertEqual(restored.limits().hourly, 2)
        self.assertTrue(restored.include_english)

    def test_archive_copy_survives_the_roundtrip(self) -> None:
        """Arkivkopian ska följa med varje etapp, precis som vid en vanlig sändning."""
        job = make_job(
            profile_id="p",
            subject="S",
            recipients=_recipients(2),
            default_bcc=["arkiv@example.se"],
            now=NOW,
        )
        assert job is not None
        restored = MassMailJob.from_dict(json.loads(json.dumps(job.to_dict())))
        assert restored is not None
        self.assertEqual(restored.default_bcc, ["arkiv@example.se"])
        params = batch_params(restored, {"id": "p"}, ["kund0@example.se"])
        self.assertEqual(params["default_bcc"], ["arkiv@example.se"])

    def test_no_credentials_are_written(self) -> None:
        """Kön får aldrig innehålla lösenord – den kan läsas av vem som helst."""
        params = {
            "recipients_to": ["kund@example.se"],
            "recipients_to_lang": {},
            "subject": "S",
            "template_path": "mall.txt",
            "sender_profile_id": "arcantil",
            "sender_profile": {"id": "arcantil", "password": "hemligt"},
            "password": "hemligt",
        }
        safe = sanitize_for_queue(params)
        job = job_from_params(safe, normalize_limits(300, 0, 60), now=NOW)
        assert job is not None
        dumped = json.dumps(job.to_dict(), ensure_ascii=False)
        self.assertNotIn("hemligt", dumped)
        self.assertNotIn("password", dumped.lower())

    def test_broken_json_gives_none(self) -> None:
        self.assertIsNone(MassMailJob.from_dict(None))
        self.assertIsNone(MassMailJob.from_dict("trasigt"))
        self.assertIsNone(MassMailJob.from_dict({"recipients": []}))
        broken = MassMailJob.from_dict({"recipients": ["a@example.se"], "hourly": "x"})
        assert broken is not None
        self.assertEqual(broken.limits().hourly, 0)


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.path = queue_path(self.base)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_path_is_inside_data(self) -> None:
        self.assertEqual(self.path, self.base / ".data" / QUEUE_FILENAME)

    def test_save_load_clear(self) -> None:
        job = make_job(profile_id="p", subject="S", recipients=_recipients(3), now=NOW)
        assert job is not None
        store = MassMailQueue(self.path)
        self.assertIsNone(store.load())
        self.assertTrue(store.save(job))
        self.assertTrue(self.path.exists())
        loaded = store.load()
        assert loaded is not None
        self.assertEqual(loaded.pending_count(), 3)
        store.clear()
        self.assertIsNone(store.load())
        self.assertFalse(self.path.exists())

    def test_corrupt_file_is_ignored(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("{inte json", encoding="utf-8")
        self.assertIsNone(MassMailQueue(self.path).load())

    def test_save_never_leaves_a_half_file(self) -> None:
        job = make_job(profile_id="p", subject="S", recipients=_recipients(2), now=NOW)
        assert job is not None
        store = MassMailQueue(self.path)
        self.assertTrue(store.save(job))
        leftovers = [p for p in self.path.parent.iterdir() if p.name.endswith(".tmp")]
        self.assertEqual(leftovers, [])


class BatchParamsTests(unittest.TestCase):
    def test_batch_params_carry_the_profile_and_only_the_batch(self) -> None:
        job = make_job(
            profile_id="arcantil",
            subject="Information",
            recipients=_recipients(4),
            recipients_lang={"kund1@example.se": "en"},
            template_path="Mallar/brev.txt",
            template_name="brev.txt",
            replacements={"ort": "Kista"},
            include_english=True,
            limits=normalize_limits(2, 0, 60),
            now=NOW,
        )
        assert job is not None
        profile = {
            "id": "arcantil",
            "name": "Arcantil AB",
            "sender_email": "info@example.se",
            "sender_name": "Arcantil AB",
            "signature_text": "Med vänliga hälsningar\nArcantil AB",
            "password": "hemligt",
        }
        params = batch_params(job, profile, ["kund1@example.se", "kund2@example.se"])
        self.assertEqual(params["recipients_to"], ["kund1@example.se", "kund2@example.se"])
        self.assertEqual(params["recipients_to_lang"], {"kund1@example.se": "en", "kund2@example.se": "sv"})
        self.assertEqual(params["sender_profile"]["sender_email"], "info@example.se")
        self.assertEqual(
            params["sender_profile"]["signature_text"],
            "Med vänliga hälsningar\nArcantil AB",
        )
        self.assertEqual(params["replacements"], {"ort": "Kista"})
        self.assertEqual(params["template_path"], "Mallar/brev.txt")
        self.assertTrue(params["mass_mail_batch"])
        self.assertFalse(params["test_mode"])

    def test_batch_params_without_profile_still_work(self) -> None:
        job = make_job(profile_id="p", subject="S", recipients=_recipients(1), now=NOW)
        assert job is not None
        params = batch_params(job, None, ["kund0@example.se"])
        self.assertEqual(params["sender_profile"], {})
        self.assertEqual(params["recipients_to"], ["kund0@example.se"])


if __name__ == "__main__":
    unittest.main()
