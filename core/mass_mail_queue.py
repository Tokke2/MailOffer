#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Utskottskö för massutskick som tål att appen stängs – utan Qt.

Ett massutskick som delas upp av webhotellets kvot (se
``core.mail_quota``) får inte gå förlorat för att datorn stängs av
mellan två etapper. Kön ligger därför i ``.data/mass-mail-queue.json``
och innehåller **aldrig lösenord**: vid sändning läses profilen om ur
inställningarna, så kvoten kan fortsätta även nästa dag.

Kön håller reda på:

* vilka mottagare som är kvar (unika, i inskriven ordning),
* vilka som fått mejlet respektive misslyckats,
* när sändningarna gjordes (för tim-/dygnsfönstret),
* om användaren pausat kön.

FIL: core/mass_mail_queue.py
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from core.mail_quota import (
    QuotaLimits,
    next_allowed_time,
    normalize_limits,
    plan_batches,
    remaining_quota,
)

log = logging.getLogger(__name__)

QUEUE_FILENAME = "mass-mail-queue.json"
QUEUE_VERSION = 1
MAX_RECIPIENTS = 20000


def queue_path(base_dir: Any) -> Path:
    """Sökvägen till köfilen (skapas inte här)."""
    return Path(base_dir) / ".data" / QUEUE_FILENAME


def unique_recipients(values: Iterable[Any]) -> List[str]:
    """Unika adresser, skiftlägesoberoende, i den ordning de skrevs in."""
    result: List[str] = []
    seen = set()
    for value in values or ():
        email = str(value or "").strip()
        if not email:
            continue
        key = email.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(email)
    return result[:MAX_RECIPIENTS]


@dataclass
class MassMailJob:
    """Ett pågående massutskick som skickas i etapper."""

    job_id: str
    created_at: float
    profile_id: str = ""
    subject: str = ""
    template_path: str = ""
    template_name: str = ""
    free_text: str = ""
    attachments: List[str] = field(default_factory=list)
    replacements: Dict[str, str] = field(default_factory=dict)
    recipients: List[str] = field(default_factory=list)
    recipients_lang: Dict[str, str] = field(default_factory=dict)
    include_english: bool = False
    default_bcc: List[str] = field(default_factory=list)
    hourly: int = 0
    daily: int = 0
    delay_minutes: int = 60
    send_times: List[float] = field(default_factory=list)
    sent: Dict[str, float] = field(default_factory=dict)
    failed: Dict[str, str] = field(default_factory=dict)
    paused: bool = False

    # ── Läge ───────────────────────────────────────────────────────
    def limits(self) -> QuotaLimits:
        return normalize_limits(self.hourly, self.daily, self.delay_minutes)

    def pending(self) -> List[str]:
        """Mottagare som varken fått mejlet eller misslyckats."""
        done = {str(key).casefold() for key in list(self.sent) + list(self.failed)}
        return [email for email in self.recipients if email.casefold() not in done]

    def pending_count(self) -> int:
        return len(self.pending())

    def sent_count(self) -> int:
        return len(self.sent)

    def failed_count(self) -> int:
        return len(self.failed)

    def total_count(self) -> int:
        return len(self.recipients)

    def done(self) -> bool:
        return self.pending_count() == 0

    def progress_text(self) -> str:
        total = self.total_count()
        sent = self.sent_count()
        percent = int(round(100.0 * sent / total)) if total else 100
        return f"{sent}/{total} skickade ({percent} %), {self.pending_count()} kvar"

    # ── Bokföring ──────────────────────────────────────────────────
    def mark_sent(self, emails: Iterable[Any], now: Optional[float] = None) -> int:
        """Markera mejl som skickade och räkna dem i kvotfönstret."""
        moment = time.time() if now is None else float(now)
        marked = 0
        for email in emails or ():
            value = str(email or "").strip()
            if not value:
                continue
            self.sent[value] = moment
            self.send_times.append(moment)
            self.failed.pop(value, None)
            marked += 1
        if len(self.send_times) > 5000:
            # Bara de senaste dygnen behövs för kvotfönstret.
            cutoff = moment - 86400 * 2
            self.send_times = [item for item in self.send_times if item >= cutoff]
        return marked

    def mark_failed(
        self, emails: Iterable[Any], reason: str, now: Optional[float] = None
    ) -> int:
        del now  # tidsstämpeln behövs inte, men signaturen är symmetrisk
        marked = 0
        text = str(reason or "").strip() or "okänt fel"
        for email in emails or ():
            value = str(email or "").strip()
            if not value:
                continue
            self.failed[value] = text
            self.sent.pop(value, None)
            marked += 1
        return marked

    # ── Etapplanering ──────────────────────────────────────────────
    def next_batch(
        self, now: Optional[float] = None
    ) -> Tuple[List[str], float]:
        """Nästa etapp och när den tidigast får skickas.

        Returnerar ``([], 0)`` när kön är pausad eller klar. Andra
        elementet är tiden för etappen *efter* den som returneras – 0
        betyder att inget mer återstår.
        """
        moment = time.time() if now is None else float(now)
        pending = self.pending()
        if not pending or self.paused:
            return [], 0.0
        limits = self.limits()
        free = remaining_quota(limits, self.send_times, moment)
        if free <= 0:
            return [], next_allowed_time(limits, self.send_times, moment)
        batch = pending[:free]
        rest = pending[free:]
        following = 0.0
        if rest:
            plans = plan_batches(len(rest), limits, self.send_times + [moment] * len(batch), moment)
            following = plans[0].start_at if plans else 0.0
        return batch, following

    def next_due(self, now: Optional[float] = None) -> float:
        """När kön vill skicka nästa gång (0 = inget kvar)."""
        moment = time.time() if now is None else float(now)
        pending = self.pending()
        if not pending or self.paused:
            return 0.0
        limits = self.limits()
        return next_allowed_time(limits, self.send_times, moment)

    # ── Serialisering ──────────────────────────────────────────────
    def to_dict(self) -> Dict[str, Any]:
        """Endast data som behövs för att fortsätta – aldrig kontouppgifter."""
        return {
            "version": QUEUE_VERSION,
            "job_id": self.job_id,
            "created_at": self.created_at,
            "profile_id": self.profile_id,
            "subject": self.subject,
            "template_path": self.template_path,
            "template_name": self.template_name,
            "free_text": self.free_text,
            "attachments": list(self.attachments),
            "replacements": dict(self.replacements),
            "recipients": list(self.recipients),
            "recipients_lang": dict(self.recipients_lang),
            "include_english": bool(self.include_english),
            "default_bcc": list(self.default_bcc),
            "hourly": int(self.hourly),
            "daily": int(self.daily),
            "delay_minutes": int(self.delay_minutes),
            "send_times": list(self.send_times),
            "sent": dict(self.sent),
            "failed": dict(self.failed),
            "paused": bool(self.paused),
        }

    @classmethod
    def from_dict(cls, raw: Any) -> Optional["MassMailJob"]:
        """Bygg en jobb av lagrad JSON – trasig data ger ``None``."""
        if not isinstance(raw, Mapping):
            return None
        recipients = unique_recipients(raw.get("recipients") or [])
        if not recipients:
            return None
        try:
            created = float(raw.get("created_at") or 0.0)
        except (TypeError, ValueError):
            created = 0.0
        job = cls(
            job_id=str(raw.get("job_id") or uuid.uuid4().hex[:12]),
            created_at=created,
            profile_id=str(raw.get("profile_id") or ""),
            subject=str(raw.get("subject") or ""),
            template_path=str(raw.get("template_path") or ""),
            template_name=str(raw.get("template_name") or ""),
            free_text=str(raw.get("free_text") or ""),
            attachments=[str(item) for item in (raw.get("attachments") or []) if str(item or "").strip()],
            replacements={
                str(key): str(value)
                for key, value in dict(raw.get("replacements") or {}).items()
            },
            recipients=recipients,
            recipients_lang={
                str(key): ("en" if str(value).lower() == "en" else "sv")
                for key, value in dict(raw.get("recipients_lang") or {}).items()
            },
            include_english=bool(raw.get("include_english")),
            default_bcc=[
                str(item)
                for item in (raw.get("default_bcc") or [])
                if str(item or "").strip()
            ],
            hourly=int(normalize_limits(raw.get("hourly")).hourly),
            daily=int(normalize_limits(raw.get("daily")).daily),
            delay_minutes=int(
                normalize_limits(
                    0, 0, raw.get("delay_minutes", 60)
                ).delay_minutes
            ),
            send_times=[
                float(item)
                for item in (raw.get("send_times") or [])
                if isinstance(item, (int, float)) and float(item) > 0
            ],
            sent={
                str(key): float(value)
                for key, value in dict(raw.get("sent") or {}).items()
                if isinstance(value, (int, float))
            },
            failed={
                str(key): str(value)
                for key, value in dict(raw.get("failed") or {}).items()
            },
            paused=bool(raw.get("paused")),
        )
        return job


class MassMailQueue:
    """Läs/skriv kön på disk – atomiskt och utan att kasta vid trasig fil."""

    def __init__(self, path: Any) -> None:
        self.path = Path(path)

    def load(self) -> Optional[MassMailJob]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            log.warning("Kunde inte läsa massutskickskön %s", self.path, exc_info=True)
            return None
        job = MassMailJob.from_dict(raw)
        if job is None:
            log.warning("Massutskickskön %s innehöll inget giltigt jobb", self.path)
        return job

    def save(self, job: Optional[MassMailJob]) -> bool:
        if job is None:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(job.to_dict(), ensure_ascii=False, indent=2)
            handle = tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=str(self.path.parent),
                prefix=self.path.name + ".",
                suffix=".tmp",
                delete=False,
            )
            try:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                handle.close()
            os.replace(handle.name, self.path)
            return True
        except OSError:
            log.warning("Kunde inte spara massutskickskön %s", self.path, exc_info=True)
            return False

    def clear(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            log.debug("Massutskickskön fanns inte att ta bort: %s", self.path)
        except OSError:
            log.warning("Kunde inte ta bort massutskickskön %s", self.path, exc_info=True)


def make_job(
    *,
    profile_id: str,
    subject: str,
    recipients: Iterable[Any],
    recipients_lang: Optional[Mapping[str, Any]] = None,
    template_path: str = "",
    template_name: str = "",
    free_text: str = "",
    attachments: Optional[Iterable[Any]] = None,
    replacements: Optional[Mapping[str, Any]] = None,
    include_english: bool = False,
    default_bcc: Optional[Iterable[Any]] = None,
    limits: Optional[QuotaLimits] = None,
    now: Optional[float] = None,
) -> Optional[MassMailJob]:
    """Skapa en kö-post av det användaren just bekräftade."""
    emails = unique_recipients(recipients)
    if not emails:
        return None
    quota = limits or QuotaLimits()
    return MassMailJob(
        job_id=uuid.uuid4().hex[:12],
        created_at=time.time() if now is None else float(now),
        profile_id=str(profile_id or ""),
        subject=str(subject or ""),
        template_path=str(template_path or ""),
        template_name=str(template_name or ""),
        free_text=str(free_text or ""),
        attachments=[str(item) for item in (attachments or ()) if str(item or "").strip()],
        replacements={str(k): str(v) for k, v in dict(replacements or {}).items()},
        recipients=emails,
        recipients_lang={
            str(key): ("en" if str(value).lower() == "en" else "sv")
            for key, value in dict(recipients_lang or {}).items()
        },
        include_english=bool(include_english),
        default_bcc=[str(item) for item in (default_bcc or ()) if str(item or "").strip()],
        hourly=quota.hourly,
        daily=quota.daily,
        delay_minutes=quota.delay_minutes,
    )


def job_from_params(
    params: Mapping[str, Any],
    limits: QuotaLimits,
    *,
    now: Optional[float] = None,
) -> Optional[MassMailJob]:
    """Bygg kön av insamlade sändparametrar (utan lösenord)."""
    recipients = list(params.get("recipients_to") or []) + list(
        params.get("recipients_bcc") or []
    )
    lang = dict(params.get("recipients_to_lang") or {})
    lang.update(dict(params.get("recipients_bcc_lang") or {}))
    return make_job(
        profile_id=str(params.get("sender_profile_id") or ""),
        subject=str(params.get("subject") or ""),
        recipients=recipients,
        recipients_lang=lang,
        template_path=str(params.get("template_path") or ""),
        template_name=str(params.get("template_name") or ""),
        free_text=str(params.get("free_text") or ""),
        attachments=list(params.get("attachments") or []),
        replacements=dict(params.get("replacements") or {}),
        include_english=bool(params.get("include_english")),
        default_bcc=list(params.get("default_bcc") or []),
        limits=limits,
        now=now,
    )


def batch_params(
    job: MassMailJob,
    profile: Optional[Mapping[str, Any]],
    emails: Sequence[str],
) -> Dict[str, Any]:
    """Sändparametrar för en etapp – profilen läses färsk vid varje etapp."""
    profile_dict: Dict[str, Any] = dict(profile or {})
    lang = {
        email: ("en" if str(job.recipients_lang.get(email, "sv")).lower() == "en" else "sv")
        for email in emails
    }
    return {
        "recipients_to": list(emails),
        "recipients_bcc": [],
        "recipients_to_lang": lang,
        "recipients_bcc_lang": {},
        "subject": job.subject,
        "template_path": job.template_path,
        "template_name": job.template_name,
        "replacements": dict(job.replacements),
        "include_english": bool(job.include_english),
        "language": "both" if job.include_english else "sv",
        "free_text": job.free_text,
        "attachments": list(job.attachments),
        "sender_profile": profile_dict,
        "sender_profile_id": str(profile_dict.get("id") or job.profile_id or ""),
        "sender_profile_name": str(profile_dict.get("name") or ""),
        "sender_email": str(profile_dict.get("sender_email") or ""),
        "sender_name": str(profile_dict.get("sender_name") or ""),
        "own_email": str(profile_dict.get("own_email") or ""),
        "default_bcc": list(job.default_bcc),
        "test_mode": False,
        "test_recipient": "",
        "request_receipts": False,
        "no_vin": False,
        "placeholders_missing": [],
        "warnings": [],
        "mass_mail_batch": True,
    }


def sanitize_for_queue(params: Mapping[str, Any]) -> Dict[str, Any]:
    """Kopia av parametrar som är säker att skriva till disk (inget lösenord)."""
    safe = dict(params or {})
    profile = safe.get("sender_profile")
    if isinstance(profile, Mapping):
        copy = dict(profile)
        copy.pop("password", None)
        safe["sender_profile"] = copy
    safe.pop("password", None)
    return safe


__all__ = [
    "MAX_RECIPIENTS",
    "MassMailJob",
    "MassMailQueue",
    "QUEUE_FILENAME",
    "QUEUE_VERSION",
    "batch_params",
    "job_from_params",
    "make_job",
    "queue_path",
    "sanitize_for_queue",
    "unique_recipients",
]
