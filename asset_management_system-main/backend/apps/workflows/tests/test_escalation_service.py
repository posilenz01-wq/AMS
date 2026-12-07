"""
Pytest tests for EscalationService – no DB required (mock objects).

Covers:
- calculate_escalation_due_date: minutes, hours, days, no SLA, naive datetime
- is_escalation_due: past/future/no-SLA/custom current_time
- get_time_until_escalation: positive delta, zero (overdue), None (no SLA)
- format_time_until_escalation: None, zero, days, hours, minutes, seconds singular/plural
- validate_escalation_configuration: valid, missing target, SLA value/unit
  missing, out-of-range minutes/hours/days, manual trigger without SLA
"""

import pytest
from datetime import timedelta, datetime
from typing import Optional
from unittest.mock import MagicMock
from django.utils import timezone

from apps.workflows.enums import EscalationTrigger, SLATimeUnit
from apps.workflows.services.escalation_service import EscalationService


# ── helpers ───────────────────────────────────────────────────────────────────

def make_escalation(
    trigger: str = EscalationTrigger.SLA_BREACH,
    sla_value: Optional[int] = 24,
    sla_unit: Optional[str] = SLATimeUnit.HOURS,
    escalate_to_user: Optional[object] = None,
    escalate_to_role: Optional[str] = None,
    escalate_to_reporting_level: Optional[int] = 1,
) -> MagicMock:
    """Return a MagicMock that satisfies EscalationService method signatures."""
    esc = MagicMock()
    esc.escalation_trigger = trigger
    esc.escalation_sla_value = sla_value
    esc.escalation_sla_unit = sla_unit
    esc.escalate_to_user = escalate_to_user
    esc.escalate_to_role = escalate_to_role
    esc.escalate_to_reporting_level = escalate_to_reporting_level
    esc.get_escalation_trigger_display.return_value = trigger
    esc.get_escalation_sla_unit_display.return_value = sla_unit
    return esc


# ── calculate_escalation_due_date ─────────────────────────────────────────────

class TestCalculateEscalationDueDate:

    def test_hours(self):
        """Due date is calculated as start + N hours when sla_unit is HOURS."""
        esc = make_escalation(sla_value=2, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        assert EscalationService.calculate_escalation_due_date(esc, start) == start + timedelta(hours=2)

    def test_minutes(self):
        """Due date is calculated as start + N minutes when sla_unit is MINUTES."""
        esc = make_escalation(sla_value=30, sla_unit=SLATimeUnit.MINUTES)
        start = timezone.now()
        assert EscalationService.calculate_escalation_due_date(esc, start) == start + timedelta(minutes=30)

    def test_days(self):
        """Due date is calculated as start + N days when sla_unit is DAYS."""
        esc = make_escalation(sla_value=3, sla_unit=SLATimeUnit.DAYS)
        start = timezone.now()
        assert EscalationService.calculate_escalation_due_date(esc, start) == start + timedelta(days=3)

    def test_no_sla_value_returns_none(self):
        """Returns None when escalation_sla_value is not set."""
        esc = make_escalation(sla_value=None, sla_unit=SLATimeUnit.HOURS)
        assert EscalationService.calculate_escalation_due_date(esc, timezone.now()) is None

    def test_no_sla_unit_returns_none(self):
        """Returns None when escalation_sla_unit is not set."""
        esc = make_escalation(sla_value=24, sla_unit=None)
        assert EscalationService.calculate_escalation_due_date(esc, timezone.now()) is None

    def test_naive_start_date_is_handled(self):
        """A naive (timezone-unaware) start datetime is handled without raising."""
        esc = make_escalation(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        naive = datetime(2025, 1, 1, 12, 0, 0)
        due = EscalationService.calculate_escalation_due_date(esc, naive)
        assert due is not None

    def test_single_minute(self):
        """A one-minute SLA produces a due date exactly one minute after start."""
        esc = make_escalation(sla_value=1, sla_unit=SLATimeUnit.MINUTES)
        start = timezone.now()
        assert EscalationService.calculate_escalation_due_date(esc, start) == start + timedelta(minutes=1)


# ── is_escalation_due ─────────────────────────────────────────────────────────

class TestIsEscalationDue:

    def test_past_start_is_due(self):
        """Returns True when the SLA due date has already passed."""
        esc = make_escalation(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now() - timedelta(hours=2)
        assert EscalationService.is_escalation_due(esc, start) is True

    def test_future_start_is_not_due(self):
        """Returns False when the SLA window has not yet elapsed."""
        esc = make_escalation(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        assert EscalationService.is_escalation_due(esc, start) is False

    def test_no_sla_returns_false(self):
        """Returns False when both sla_value and sla_unit are None (no SLA configured)."""
        esc = make_escalation(sla_value=None, sla_unit=None)
        assert EscalationService.is_escalation_due(esc, timezone.now()) is False

    def test_custom_current_time_in_future_is_due(self):
        """Providing a current_time ahead of the due date returns True."""
        esc = make_escalation(sla_value=24, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now() - timedelta(hours=25)
        future_now = timezone.now() + timedelta(hours=1)
        assert EscalationService.is_escalation_due(esc, start, current_time=future_now) is True

    def test_custom_current_time_in_past_is_not_due(self):
        """Providing a current_time before the due date returns False."""
        esc = make_escalation(sla_value=24, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        early_now = timezone.now() - timedelta(hours=1)
        assert EscalationService.is_escalation_due(esc, start, current_time=early_now) is False


# ── get_time_until_escalation ─────────────────────────────────────────────────

class TestGetTimeUntilEscalation:

    def test_future_escalation_returns_positive_delta(self):
        """Returns a positive timedelta when the escalation is still in the future."""
        esc = make_escalation(sla_value=2, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now()
        delta = EscalationService.get_time_until_escalation(esc, start)
        assert delta is not None
        assert delta.total_seconds() > 0

    def test_overdue_escalation_returns_zero(self):
        """Returns timedelta(0) when the escalation due date has already passed."""
        esc = make_escalation(sla_value=1, sla_unit=SLATimeUnit.HOURS)
        start = timezone.now() - timedelta(hours=2)
        delta = EscalationService.get_time_until_escalation(esc, start)
        assert delta == timedelta(0)

    def test_no_sla_returns_none(self):
        """Returns None when no SLA is configured."""
        esc = make_escalation(sla_value=None, sla_unit=None)
        assert EscalationService.get_time_until_escalation(esc, timezone.now()) is None

    def test_days_based_escalation(self):
        """A days-based SLA produces a remaining timedelta with the correct number of days."""
        esc = make_escalation(sla_value=7, sla_unit=SLATimeUnit.DAYS)
        start = timezone.now()
        # Pass current_time=start to eliminate timing drift between test and service
        delta = EscalationService.get_time_until_escalation(esc, start, current_time=start)
        assert delta is not None
        assert delta.days == 7


# ── format_time_until_escalation ─────────────────────────────────────────────

class TestFormatTimeUntilEscalation:

    def test_none_returns_no_escalation_scheduled(self):
        """None input should produce a result containing 'No escalation scheduled'."""
        result = str(EscalationService.format_time_until_escalation(None))
        assert "No escalation scheduled" in result

    def test_zero_returns_no_escalation_message(self):
        """timedelta(0) is falsy so the service returns the 'no escalation scheduled' message."""
        # timedelta(0) is falsy in Python, so the service returns "No escalation scheduled"
        result = str(EscalationService.format_time_until_escalation(timedelta(0)))
        assert "no escalation" in result.lower()

    def test_negative_returns_due_message(self):
        """A negative timedelta (overdue) returns a message containing 'due'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(seconds=-1)))
        assert "due" in result.lower()

    def test_2_days_format(self):
        """A two-day timedelta is formatted with '2 days'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(days=2)))
        assert "2 days" in result

    def test_1_day_singular(self):
        """A one-day timedelta is formatted with singular '1 day'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(days=1)))
        assert "1 day" in result

    def test_3_hours_format(self):
        """A three-hour timedelta is formatted with '3 hours'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(hours=3)))
        assert "3 hours" in result

    def test_1_hour_singular(self):
        """A one-hour timedelta is formatted with singular '1 hour'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(hours=1)))
        assert "1 hour" in result

    def test_45_minutes_format(self):
        """A 45-minute timedelta is formatted with '45 minutes'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(minutes=45)))
        assert "45 minutes" in result

    def test_1_minute_singular(self):
        """A one-minute timedelta is formatted with singular '1 minute'."""
        result = str(EscalationService.format_time_until_escalation(timedelta(minutes=1)))
        assert "1 minute" in result

    def test_seconds_shown_only_when_no_larger_units(self):
        """When the delta is sub-minute, seconds are shown directly."""
        result = str(EscalationService.format_time_until_escalation(timedelta(seconds=30)))
        assert "30 seconds" in result

    def test_days_and_hours_combined(self):
        """A mixed timedelta of days and hours includes both units in the formatted output."""
        result = str(EscalationService.format_time_until_escalation(timedelta(days=1, hours=2)))
        assert "1 day" in result
        assert "2 hours" in result


# ── validate_escalation_configuration ────────────────────────────────────────

class TestValidateEscalationConfiguration:

    def test_valid_sla_breach_with_reporting_level(self):
        """A valid SLA_BREACH escalation with a reporting_level target passes validation."""
        esc = make_escalation(sla_value=30, sla_unit=SLATimeUnit.MINUTES, escalate_to_reporting_level=1)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is True and err is None

    def test_valid_sla_breach_with_role(self):
        """A valid SLA_BREACH escalation with a role target passes validation."""
        esc = make_escalation(
            sla_value=24, sla_unit=SLATimeUnit.HOURS,
            escalate_to_role="manager",
            escalate_to_reporting_level=None,
        )
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is True

    def test_no_target_specified_is_invalid(self):
        """An escalation with no target (user, role, or reporting level) fails validation."""
        esc = make_escalation(
            escalate_to_user=None,
            escalate_to_role=None,
            escalate_to_reporting_level=None,
        )
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False
        assert "target" in str(err).lower()

    def test_sla_breach_missing_sla_value_is_invalid(self):
        """SLA_BREACH trigger without escalation_sla_value fails validation."""
        esc = make_escalation(sla_value=None, sla_unit=SLATimeUnit.HOURS)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_sla_breach_missing_sla_unit_is_invalid(self):
        """SLA_BREACH trigger without escalation_sla_unit fails validation."""
        esc = make_escalation(sla_value=24, sla_unit=None)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_manual_trigger_no_sla_is_valid(self):
        """MANUAL trigger does not require SLA fields; a role target alone is sufficient."""
        esc = make_escalation(
            trigger=EscalationTrigger.MANUAL,
            sla_value=None,
            sla_unit=None,
            escalate_to_role="supervisor",
            escalate_to_reporting_level=None,
        )
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is True

    def test_rejection_trigger_no_sla_is_valid(self):
        """REJECTION trigger does not require SLA fields; a role target alone is sufficient."""
        esc = make_escalation(
            trigger=EscalationTrigger.REJECTION,
            sla_value=None,
            sla_unit=None,
            escalate_to_role="manager",
            escalate_to_reporting_level=None,
        )
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is True

    def test_minutes_below_minimum_is_invalid(self):
        """An SLA value below the minimum allowed minutes (5) fails validation."""
        # min is 5 minutes
        esc = make_escalation(sla_value=4, sla_unit=SLATimeUnit.MINUTES)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_minutes_above_maximum_is_invalid(self):
        """An SLA value above the maximum allowed minutes (1440) fails validation."""
        # max is 1440 minutes
        esc = make_escalation(sla_value=1441, sla_unit=SLATimeUnit.MINUTES)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_hours_above_maximum_is_invalid(self):
        """An SLA value above the maximum allowed hours (72) fails validation."""
        # max is 72 hours
        esc = make_escalation(sla_value=73, sla_unit=SLATimeUnit.HOURS)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_days_above_maximum_is_invalid(self):
        """An SLA value above the maximum allowed days (30) fails validation."""
        # max is 30 days
        esc = make_escalation(sla_value=31, sla_unit=SLATimeUnit.DAYS)
        ok, err = EscalationService.validate_escalation_configuration(esc)
        assert ok is False

    def test_minutes_at_boundary_minimum_is_valid(self):
        """An SLA value exactly at the minimum boundary (5 minutes) passes validation."""
        esc = make_escalation(sla_value=5, sla_unit=SLATimeUnit.MINUTES)
        ok, _ = EscalationService.validate_escalation_configuration(esc)
        assert ok is True

    def test_days_at_boundary_maximum_is_valid(self):
        """An SLA value exactly at the maximum boundary (30 days) passes validation."""
        esc = make_escalation(sla_value=30, sla_unit=SLATimeUnit.DAYS)
        ok, _ = EscalationService.validate_escalation_configuration(esc)
        assert ok is True
