#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(#F64) Kvotberäkningen för massutskick – ren logik, ingen Qt.

Exemplet från beställningen: webhotellet tar 300 mejl per timme och
listan har 420 unika adresser → 300 skickas nu, 120 en timme senare.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import mail_quota  # noqa: E402
from core.mail_quota import (  # noqa: E402
    DAY_SECONDS,
    HOUR_SECONDS,
    MAX_DELAY_MINUTES,
    MAX_LIMIT,
    QuotaLimits,
    first_batch_size,
    limits_from_profile,
    needs_queue,
    next_allowed_time,
    normalize_limits,
    plan_batches,
    remaining_quota,
    used_in_window,
)

NOW = 1_700_000_000.0


class NormalizeTests(unittest.TestCase):
    def test_values_are_clamped(self) -> None:
        limits = normalize_limits("300", "2000", "60")
        self.assertEqual((limits.hourly, limits.daily, limits.delay_minutes), (300, 2000, 60))
        self.assertEqual(normalize_limits(-5, -1, -30).hourly, 0)
        self.assertEqual(normalize_limits(10**9, 0, 10**5).hourly, MAX_LIMIT)
        self.assertEqual(normalize_limits(0, 0, 10**5).delay_minutes, MAX_DELAY_MINUTES)

    def test_garbage_does_not_raise(self) -> None:
        limits = normalize_limits(None, "abc", "", )
        self.assertEqual((limits.hourly, limits.daily), (0, 0))
        self.assertEqual(limits.delay_minutes, mail_quota.DEFAULT_DELAY_MINUTES)
        self.assertEqual(normalize_limits("12,5", "  ", "30").hourly, 12)

    def test_defaults_and_activity(self) -> None:
        self.assertFalse(QuotaLimits().active())
        self.assertFalse(QuotaLimits(hourly=0, daily=0).active())
        self.assertTrue(QuotaLimits(hourly=300).active())
        self.assertTrue(QuotaLimits(daily=2000).active())

    def test_describe_is_readable(self) -> None:
        self.assertEqual(QuotaLimits(hourly=300, daily=2000).describe(), "300/timme · 2000/dygn")
        self.assertEqual(QuotaLimits().describe(), "ingen gräns")

    def test_profile_roundtrip(self) -> None:
        limits = limits_from_profile({"hourly_limit": 300, "daily_limit": 0, "batch_delay_minutes": 30})
        self.assertEqual(limits.hourly, 300)
        self.assertEqual(limits.delay_minutes, 30)
        self.assertEqual(limits_from_profile(None), mail_quota.NO_LIMITS)
        self.assertEqual(limits_from_profile({}).hourly, 0)


class WindowTests(unittest.TestCase):
    def test_sliding_hour_counts_only_last_hour(self) -> None:
        times = [NOW - 4000, NOW - 100, NOW - 10]
        self.assertEqual(used_in_window(times, NOW, HOUR_SECONDS), 2)
        self.assertEqual(used_in_window(times, NOW, DAY_SECONDS), 3)
        self.assertEqual(used_in_window([], NOW), 0)
        self.assertEqual(used_in_window(["trasigt", None], NOW), 0)

    def test_remaining_quota(self) -> None:
        limits = normalize_limits(300, 2000, 60)
        self.assertEqual(remaining_quota(limits, [], NOW), 300)
        sent = [NOW - 60] * 300
        self.assertEqual(remaining_quota(limits, sent, NOW), 0)

    def test_remaining_uses_the_tightest_limit(self) -> None:
        limits = normalize_limits(300, 100, 60)
        self.assertEqual(remaining_quota(limits, [NOW - 5] * 90, NOW), 10)
        self.assertEqual(
            remaining_quota(mail_quota.NO_LIMITS, [NOW] * 500, NOW), mail_quota.MAX_LIMIT
        )

    def test_next_allowed_time_when_quota_is_free(self) -> None:
        self.assertEqual(next_allowed_time(normalize_limits(300), [], NOW), NOW)

    def test_next_allowed_time_waits_for_the_oldest_send(self) -> None:
        limits = normalize_limits(2, 0, 60)
        times = [NOW - 3500, NOW - 100]
        # Först när den äldsta sändningen lämnar timfönstret finns plats igen.
        self.assertAlmostEqual(
            next_allowed_time(limits, times, NOW), (NOW - 3500) + HOUR_SECONDS
        )

    def test_daily_limit_blocks_a_whole_day(self) -> None:
        limits = normalize_limits(0, 2, 60)
        times = [NOW - 86390, NOW - 5]
        self.assertAlmostEqual(
            next_allowed_time(limits, times, NOW), (NOW - 86390) + DAY_SECONDS
        )


class PlanTests(unittest.TestCase):
    def test_no_limit_sends_everything_at_once(self) -> None:
        plans = plan_batches(420, mail_quota.NO_LIMITS, [], NOW)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0].count, 420)
        self.assertEqual(plans[0].start_at, NOW)
        self.assertFalse(needs_queue(420, mail_quota.NO_LIMITS, [], NOW))

    def test_420_recipients_with_300_per_hour(self) -> None:
        """Beställningens exempel: 300 nu, resten en timme senare."""
        limits = normalize_limits(300, 0, 60)
        plans = plan_batches(420, limits, [], NOW)
        self.assertEqual([plan.count for plan in plans], [300, 120])
        self.assertEqual(plans[0].start_at, NOW)
        self.assertAlmostEqual(plans[1].start_at - NOW, HOUR_SECONDS)
        self.assertTrue(needs_queue(420, limits, [], NOW))
        self.assertEqual(first_batch_size(420, limits, [], NOW), 300)

    def test_delay_is_a_lower_bound(self) -> None:
        """Kortare väntetid än timkvoten kräver får inte spränga gränsen."""
        limits = normalize_limits(300, 0, 10)
        plans = plan_batches(600, limits, [], NOW)
        self.assertEqual([plan.count for plan in plans], [300, 300])
        self.assertAlmostEqual(plans[1].start_at - NOW, HOUR_SECONDS)

    def test_longer_delay_wins(self) -> None:
        limits = normalize_limits(300, 0, 90)
        plans = plan_batches(420, limits, [], NOW)
        self.assertAlmostEqual(plans[1].start_at - NOW, 90 * 60)

    def test_several_hours(self) -> None:
        limits = normalize_limits(100, 0, 60)
        plans = plan_batches(250, limits, [], NOW)
        self.assertEqual([plan.count for plan in plans], [100, 100, 50])
        self.assertAlmostEqual(plans[2].start_at - NOW, 2 * HOUR_SECONDS)

    def test_daily_limit_caps_the_total(self) -> None:
        limits = normalize_limits(0, 50, 60)
        plans = plan_batches(120, limits, [], NOW)
        self.assertEqual([plan.count for plan in plans], [50, 50, 20])
        self.assertAlmostEqual(plans[1].start_at - NOW, DAY_SECONDS)

    def test_already_sent_hour_reduces_the_first_batch(self) -> None:
        limits = normalize_limits(300, 0, 60)
        times = [NOW - 30] * 120
        self.assertEqual(first_batch_size(420, limits, times, NOW), 180)

    def test_quota_already_used_gives_zero_first_batch(self) -> None:
        limits = normalize_limits(300, 0, 60)
        times = [NOW - 30] * 300
        self.assertEqual(first_batch_size(10, limits, times, NOW), 0)
        plans = plan_batches(10, limits, times, NOW)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0].count, 10)
        self.assertGreater(plans[0].start_at, NOW)

    def test_never_loses_or_duplicates_recipients(self) -> None:
        limits = normalize_limits(7, 0, 5)
        plans = plan_batches(100, limits, [], NOW)
        self.assertEqual(sum(plan.count for plan in plans), 100)
        self.assertTrue(all(plan.count > 0 for plan in plans))

    def test_empty_and_broken_totals(self) -> None:
        limits = normalize_limits(300, 0, 60)
        self.assertEqual(plan_batches(0, limits, [], NOW), [])
        self.assertEqual(plan_batches(-5, limits, [], NOW), [])
        self.assertEqual(plan_batches("abc", limits, [], NOW), [])

    def test_plan_is_deterministic(self) -> None:
        limits = normalize_limits(300, 2000, 60)
        first = plan_batches(1000, limits, [], NOW)
        second = plan_batches(1000, limits, [], NOW)
        self.assertEqual([(p.start_at, p.count) for p in first],
                         [(p.start_at, p.count) for p in second])


if __name__ == "__main__":
    unittest.main()
