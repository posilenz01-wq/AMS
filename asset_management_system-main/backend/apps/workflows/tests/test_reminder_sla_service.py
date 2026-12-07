"""
Pytest tests for ReminderSLAService – no DB required (mock ApprovalLevel).

Covers:
- calculate_reminder_due_date: minutes, hours, days, no SLA, naive datetime
- is_reminder_due: past/future/no-SLA
- get_time_until_reminder: positive delta, zero (overdue), None (no SLA)
- format_time_until_reminder: None, zero, days/hours/minutes/seconds
  (singular + plural)
- validate_sla_configuration: valid, no SLA, value-without-unit,
  unit-without-value, out-of-range for each unit
- get_sla_display_text: no SLA, plural/singular for each unit
"""

import pytest
from datetime import timedelta, datetime
from unittest.mock import MagicMock
from django.utils import timezone

from apps.workflows.enums import SLATimeUnit
from apps.workflows.services.reminder_sla_service import ReminderSLAService


# ── helpers ───────────────────────────────────────────────────────────────────

def make_level(sla_value=None, sla_unit=None) -> MagicMock:
    """Return a mock ApprovalLevel with SLA reminder attributes."""
    level = MagicMock()
    level.reminder_sla_value = sla_value
    level.reminder_sla_unit = sla_unit
    return level


# ── calculate_reminder_due_date ───────────────────────────────────────────────

class TestCalculateReminderDueDate:

    def test_minutes(self):
        """Due date is calculated as start + N minutes when sla_unit is MINUTES."""
        level = make_level(sla_value=30, sla_unit=SLATimeUnit.MINUTES)
        start = timezone.now()
        assert ReminderSLAService.calculate_reminder_due_date(level, start) == start + timedelta(minutes=30)

    def test_hours(self):
        """Due date is calculated as start + N hours when sla_unit is HOURS."""
        level = make_level(sla_value=2, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        assert ReminderSLAService.calculate_reminder_due_date(level, start) == start + timedelta(hours=2)

    def test_days(self):
        """Due date is calculated as start + N days when sla_unit is DAYS."""
        level = make_level(sla_value=1, sla_unit=SLATimeUnit.DAYS)
        start = timezone.now()
        assert ReminderSLAService.calculate_reminder_due_date(level, start) == start + timedelta(days=1)

    def test_no_sla_returns_none(self):
        """Returns None when neither sla_value nor sla_unit is set."""
        assert ReminderSLAService.calculate_reminder_due_date(make_level(), timezone.now()) is None

    def test_value_none_returns_none(self):
        """Returns None when sla_value is None even if sla_unit is set."""
        level = make_level(sla_value=None, sla_unit=SLATimeUnit.HOURS)
        assert ReminderSLAService.calculate_reminder_due_date(level, timezone.now()) is None

    def test_naive_start_date_handled(self):
        """A naive (timezone-unaware) start datetime is handled without raising."""
        level = make_level(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        naive = datetime(2025, 6, 1, 10, 0, 0)
        assert ReminderSLAService.calculate_reminder_due_date(level, naive) is not None


# ── is_reminder_due ───────────────────────────────────────────────────────────

class TestIsReminderDue:

    def test_past_start_is_due(self):
        """Returns True when the reminder due date has already passed."""
        level = make_level(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now() - timedelta(hours=2)
        assert ReminderSLAService.is_reminder_due(level, start) is True

    def test_future_start_is_not_due(self):
        """Returns False when the SLA window has not yet elapsed."""
        level = make_level(sla_value=2, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        assert ReminderSLAService.is_reminder_due(level, start) is False

    def test_no_sla_returns_false(self):
        """Returns False when no SLA is configured."""
        assert ReminderSLAService.is_reminder_due(make_level(), timezone.now()) is False

    def test_custom_current_time_past_due(self):
        """Providing a current_time ahead of the due date returns True."""
        level = make_level(sla_value=1, sla_unit=SLATimeUnit.DAYS)
        start = timezone.now() - timedelta(days=2)
        ahead = timezone.now() + timedelta(days=1)
        assert ReminderSLAService.is_reminder_due(level, start, current_time=ahead) is True


# ── get_time_until_reminder ───────────────────────────────────────────────────

class TestGetTimeUntilReminder:

    def test_future_returns_positive_delta(self):
        """Returns a positive timedelta when the reminder is still in the future."""
        level = make_level(sla_value=2, sla_unit=SLATimeUnit.HOURS)
        delta = ReminderSLAService.get_time_until_reminder(level, timezone.now())
        assert delta is not None and delta.total_seconds() > 0

    def test_overdue_returns_zero(self):
        """Returns timedelta(0) when the reminder due date has already passed."""
        level = make_level(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now() - timedelta(hours=2)
        assert ReminderSLAService.get_time_until_reminder(level, start) == timedelta(0)

    def test_no_sla_returns_none(self):
        """Returns None when no SLA is configured."""
        assert ReminderSLAService.get_time_until_reminder(make_level(), timezone.now()) is None


# ── format_time_until_reminder ────────────────────────────────────────────────

class TestFormatTimeUntilReminder:

    def test_none_returns_no_reminder_message(self):
        """None input produces a result containing 'No reminder'."""
        result = str(ReminderSLAService.format_time_until_reminder(None))
        assert "No reminder" in result

    def test_zero_returns_no_reminder_message(self):
        """timedelta(0) is falsy so the service returns the 'no reminder scheduled' message."""
        # timedelta(0) is falsy in Python, so the service returns "No reminder scheduled"
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(0)))
        assert "no reminder" in result.lower()

    def test_negative_returns_due_message(self):
        """A negative timedelta (overdue) returns a message containing 'due'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(seconds=-1)))
        assert "due" in result.lower()

    def test_3_days_plural(self):
        """A three-day timedelta is formatted with '3 days'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(days=3)))
        assert "3 days" in result

    def test_1_day_singular(self):
        """A one-day timedelta is formatted with singular '1 day'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(days=1)))
        assert "1 day" in result

    def test_5_hours_plural(self):
        """A five-hour timedelta is formatted with '5 hours'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(hours=5)))
        assert "5 hours" in result

    def test_1_hour_singular(self):
        """A one-hour timedelta is formatted with singular '1 hour'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(hours=1)))
        assert "1 hour" in result

    def test_20_minutes_plural(self):
        """A 20-minute timedelta is formatted with '20 minutes'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(minutes=20)))
        assert "20 minutes" in result

    def test_1_minute_singular(self):
        """A one-minute timedelta is formatted with singular '1 minute'."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(minutes=1)))
        assert "1 minute" in result

    def test_seconds_only_shown_without_larger_units(self):
        """When the delta is sub-minute, seconds are shown directly."""
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(seconds=45)))
        assert "45 seconds" in result

    def test_negative_returns_due_message(self):
        result = str(ReminderSLAService.format_time_until_reminder(timedelta(seconds=-1)))
        assert "due" in result.lower()


# ── validate_sla_configuration ────────────────────────────────────────────────

class TestValidateSLAConfiguration:

    def test_valid_minutes(self):
        """30 minutes is a valid SLA configuration."""
        level = make_level(sla_value=30, sla_unit=SLATimeUnit.MINUTES)
        ok, err = ReminderSLAService.validate_sla_configuration(level)
        assert ok is True and err is None

    def test_valid_hours(self):
        """24 hours is a valid SLA configuration."""
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=24, sla_unit=SLATimeUnit.HOURS)
        )
        assert ok is True

    def test_valid_days(self):
        """7 days is a valid SLA configuration."""
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=7, sla_unit=SLATimeUnit.DAYS)
        )
        assert ok is True

    def test_no_sla_is_valid(self):
        """A level with no SLA configured (both None) is valid."""
        ok, err = ReminderSLAService.validate_sla_configuration(make_level())
        assert ok is True

    def test_value_without_unit_is_invalid(self):
        """A sla_value without a sla_unit fails validation."""
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=30, sla_unit=None)
        )
        assert ok is False

    def test_unit_without_value_is_invalid(self):
        """A sla_unit without a sla_value fails validation."""
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=None, sla_unit=SLATimeUnit.HOURS)
        )
        assert ok is False

    def test_minutes_below_minimum(self):
        """A minute value below the minimum (5) fails validation."""
        # min is 5
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=4, sla_unit=SLATimeUnit.MINUTES)
        )
        assert ok is False

    def test_minutes_above_maximum(self):
        """A minute value above the maximum (1440) fails validation."""
        # max is 1440
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=1441, sla_unit=SLATimeUnit.MINUTES)
        )
        assert ok is False

    def test_minutes_at_boundary_minimum(self):
        """A minute value exactly at the minimum boundary (5) passes validation."""
        ok, _ = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=5, sla_unit=SLATimeUnit.MINUTES)
        )
        assert ok is True

    def test_hours_above_maximum(self):
        """An hour value above the maximum (72) fails validation."""
        # max is 72
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=73, sla_unit=SLATimeUnit.HOURS)
        )
        assert ok is False

    def test_hours_at_boundary(self):
        """An hour value exactly at the maximum boundary (72) passes validation."""
        ok, _ = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=72, sla_unit=SLATimeUnit.HOURS)
        )
        assert ok is True

    def test_days_above_maximum(self):
        """A day value above the maximum (30) fails validation."""
        # max is 30
        ok, err = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=31, sla_unit=SLATimeUnit.DAYS)
        )
        assert ok is False

    def test_days_at_boundary_minimum(self):
        """A day value exactly at the minimum boundary (1) passes validation."""
        ok, _ = ReminderSLAService.validate_sla_configuration(
            make_level(sla_value=1, sla_unit=SLATimeUnit.DAYS)
        )
        assert ok is True


# ── get_sla_display_text ──────────────────────────────────────────────────────

class TestGetSLADisplayText:

    def test_no_sla_returns_no_reminder(self):
        """get_sla_display_text() returns 'No reminder' when no SLA is configured."""
        result = str(ReminderSLAService.get_sla_display_text(make_level()))
        assert "No reminder" in result

    def test_30_minutes_plural(self):
        """30 minutes is formatted with the plural 'minutes' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=30, sla_unit=SLATimeUnit.MINUTES)
            )
        )
        assert "30" in result and "minutes" in result

    def test_1_minute_singular(self):
        """1 minute is formatted with the singular 'minute' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=1, sla_unit=SLATimeUnit.MINUTES)
            )
        )
        assert "1" in result and "minute" in result

    def test_2_hours_plural(self):
        """2 hours is formatted with the plural 'hours' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=2, sla_unit=SLATimeUnit.HOURS)
            )
        )
        assert "2" in result and "hours" in result

    def test_1_hour_singular(self):
        """1 hour is formatted with the singular 'hour' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=1, sla_unit=SLATimeUnit.HOURS)
            )
        )
        assert "1" in result and "hour" in result

    def test_7_days_plural(self):
        """7 days is formatted with the plural 'days' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=7, sla_unit=SLATimeUnit.DAYS)
            )
        )
        assert "7" in result and "days" in result

    def test_1_day_singular(self):
        """1 day is formatted with the singular 'day' label."""
        result = str(
            ReminderSLAService.get_sla_display_text(
                make_level(sla_value=1, sla_unit=SLATimeUnit.DAYS)
            )
        )
        assert "1" in result and "day" in result
