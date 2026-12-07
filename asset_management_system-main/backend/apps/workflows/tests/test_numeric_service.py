"""
Pytest tests for NumericService – validation, Decimal conversion,
and condition evaluation.

Covers:
- validate_numeric_value: None, valid int/float/Decimal/string, boundary
  values, too many decimal places, invalid string, custom min/max/precision
- convert_to_decimal: int, string, float, None, whitespace stripping,
  invalid input
- evaluate_condition: all numeric operators, IS_EMPTY/IS_NOT_EMPTY,
  missing field, non-numeric values
"""

import pytest
from decimal import Decimal

from apps.workflows.models import WorkflowCondition, ConditionOperator
from apps.workflows.services.numeric_service import NumericService


# ── helpers ───────────────────────────────────────────────────────────────────

def make_condition(
    field_name: str = "cost",
    operator: str = ConditionOperator.EQUALS,
    field_value=None,
) -> WorkflowCondition:
    """Return an unsaved WorkflowCondition for unit-test purposes."""
    return WorkflowCondition(
        field_name=field_name,
        operator=operator,
        field_value=field_value,
    )


# ── validate_numeric_value ─────────────────────────────────────────────────────

class TestNumericServiceValidate:

    def test_none_is_valid(self):
        """None is treated as an absent (optional) value and passes validation."""
        ok, err = NumericService.validate_numeric_value(None)
        assert ok is True and err is None

    def test_valid_integer(self):
        """A plain integer within range passes validation."""
        ok, err = NumericService.validate_numeric_value(100)
        assert ok is True and err is None

    def test_valid_decimal_string(self):
        """A decimal string within range passes validation."""
        ok, err = NumericService.validate_numeric_value("123.45")
        assert ok is True and err is None

    def test_valid_negative(self):
        """A negative integer within range passes validation."""
        ok, err = NumericService.validate_numeric_value(-999)
        assert ok is True

    def test_valid_zero(self):
        """Zero is a valid numeric value."""
        ok, err = NumericService.validate_numeric_value(0)
        assert ok is True

    def test_boundary_max_is_valid(self):
        """The exact MAX_VALUE boundary passes validation."""
        ok, err = NumericService.validate_numeric_value(NumericService.MAX_VALUE)
        assert ok is True

    def test_boundary_min_is_valid(self):
        """The exact MIN_VALUE boundary passes validation."""
        ok, err = NumericService.validate_numeric_value(NumericService.MIN_VALUE)
        assert ok is True

    def test_exceeds_max_value(self):
        """A value one above MAX_VALUE fails validation with an 'at most' message."""
        ok, err = NumericService.validate_numeric_value(NumericService.MAX_VALUE + 1)
        assert ok is False
        assert "at most" in str(err).lower()

    def test_below_min_value(self):
        """A value one below MIN_VALUE fails validation with an 'at least' message."""
        ok, err = NumericService.validate_numeric_value(NumericService.MIN_VALUE - 1)
        assert ok is False
        assert "at least" in str(err).lower()

    def test_exactly_max_decimal_places_is_valid(self):
        """A decimal value with exactly MAX_DECIMAL_PLACES places passes validation."""
        value = "1." + "2" * NumericService.MAX_DECIMAL_PLACES
        ok, err = NumericService.validate_numeric_value(value)
        assert ok is True

    def test_too_many_decimal_places(self):
        """A value with more than MAX_DECIMAL_PLACES decimal places fails validation."""
        value = "1." + "2" * (NumericService.MAX_DECIMAL_PLACES + 1)
        ok, err = NumericService.validate_numeric_value(value)
        assert ok is False
        assert "decimal places" in str(err).lower()

    def test_invalid_string(self):
        """A non-numeric string fails validation with a 'valid number' message."""
        ok, err = NumericService.validate_numeric_value("not-a-number")
        assert ok is False
        assert "valid number" in str(err).lower()

    def test_custom_min_below_boundary(self):
        """A value below a custom min_value fails validation."""
        ok, err = NumericService.validate_numeric_value(5, min_value=10)
        assert ok is False
        assert "at least" in str(err).lower()

    def test_custom_min_exactly_at_boundary(self):
        """A value exactly at a custom min_value boundary passes validation."""
        ok, err = NumericService.validate_numeric_value(10, min_value=10)
        assert ok is True

    def test_custom_max_above_boundary(self):
        """A value above a custom max_value fails validation."""
        ok, err = NumericService.validate_numeric_value(50, max_value=20)
        assert ok is False
        assert "at most" in str(err).lower()

    def test_custom_max_exactly_at_boundary(self):
        """A value exactly at a custom max_value boundary passes validation."""
        ok, err = NumericService.validate_numeric_value(20, max_value=20)
        assert ok is True

    def test_custom_decimal_places_exceeded(self):
        """Exceeding a custom max_decimal_places limit fails validation."""
        ok, err = NumericService.validate_numeric_value("1.234", max_decimal_places=2)
        assert ok is False
        assert "decimal places" in str(err).lower()

    def test_custom_decimal_places_at_boundary(self):
        """A value exactly at the custom max_decimal_places boundary passes validation."""
        ok, err = NumericService.validate_numeric_value("1.23", max_decimal_places=2)
        assert ok is True

    def test_integer_string_is_valid(self):
        """An integer represented as a string passes validation."""
        ok, err = NumericService.validate_numeric_value("42")
        assert ok is True

    def test_float_value(self):
        """A Python float within range passes validation."""
        ok, err = NumericService.validate_numeric_value(3.14)
        assert ok is True


# ── convert_to_decimal ─────────────────────────────────────────────────────────

class TestNumericServiceConvertToDecimal:

    def test_integer(self):
        """An integer is converted to the equivalent Decimal."""
        assert NumericService.convert_to_decimal(100) == Decimal("100")

    def test_string(self):
        """A numeric string is converted to the equivalent Decimal."""
        assert NumericService.convert_to_decimal("123.45") == Decimal("123.45")

    def test_float(self):
        """A float is converted via its string representation and equals the expected Decimal."""
        # Float → string → Decimal; compare against string-parsed value
        result = NumericService.convert_to_decimal(1.5)
        assert result == Decimal("1.5")

    def test_none_returns_none(self):
        """None input returns None (no conversion attempted)."""
        assert NumericService.convert_to_decimal(None) is None

    def test_invalid_string_returns_none(self):
        """An unparseable string returns None instead of raising."""
        assert NumericService.convert_to_decimal("not-a-number") is None

    def test_whitespace_stripped(self):
        """Leading/trailing whitespace is stripped before conversion."""
        assert NumericService.convert_to_decimal("  99.9  ") == Decimal("99.9")

    def test_zero_string(self):
        """The string '0' converts to Decimal('0')."""
        assert NumericService.convert_to_decimal("0") == Decimal("0")

    def test_negative_string(self):
        """A negative numeric string converts to the correct Decimal."""
        assert NumericService.convert_to_decimal("-50") == Decimal("-50")

    def test_decimal_precision_preserved(self):
        """High-precision decimal strings retain all significant digits after conversion."""
        assert NumericService.convert_to_decimal("0.000001") == Decimal("0.000001")


# ── evaluate_condition ─────────────────────────────────────────────────────────

class TestNumericServiceEvaluateCondition:

    # EQUALS ──────────────────────────────────────────────────────────────────

    def test_equals_match_string(self):
        """EQUALS returns True when both string representations resolve to the same Decimal."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is True

    def test_equals_match_int(self):
        """EQUALS returns True when an integer field value matches a string condition value of the same number."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": 100}) is True

    def test_equals_no_match(self):
        """EQUALS returns False when the field value differs from the condition value."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "200"}) is False

    def test_equals_decimal_precision(self):
        """EQUALS handles decimal precision correctly (99.99 == 99.99)."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="99.99")
        assert NumericService.evaluate_condition(cond, {"cost": "99.99"}) is True

    # NOT_EQUALS ──────────────────────────────────────────────────────────────

    def test_not_equals_true(self):
        """NOT_EQUALS returns True when the field value differs from the condition value."""
        cond = make_condition(operator=ConditionOperator.NOT_EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "200"}) is True

    def test_not_equals_false(self):
        """NOT_EQUALS returns False when the field value matches the condition value."""
        cond = make_condition(operator=ConditionOperator.NOT_EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False

    # GREATER_THAN ────────────────────────────────────────────────────────────

    def test_greater_than_true(self):
        """GREATER_THAN returns True when the field value is strictly above the threshold."""
        cond = make_condition(operator=ConditionOperator.GREATER_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "150"}) is True

    def test_greater_than_false_below(self):
        """GREATER_THAN returns False when the field value is below the threshold."""
        cond = make_condition(operator=ConditionOperator.GREATER_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "50"}) is False

    def test_greater_than_boundary_is_false(self):
        """GREATER_THAN returns False when the field value equals the threshold (strict inequality)."""
        cond = make_condition(operator=ConditionOperator.GREATER_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False

    # LESS_THAN ───────────────────────────────────────────────────────────────

    def test_less_than_true(self):
        """LESS_THAN returns True when the field value is strictly below the threshold."""
        cond = make_condition(operator=ConditionOperator.LESS_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "50"}) is True

    def test_less_than_false_above(self):
        """LESS_THAN returns False when the field value exceeds the threshold."""
        cond = make_condition(operator=ConditionOperator.LESS_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "150"}) is False

    def test_less_than_boundary_is_false(self):
        """LESS_THAN returns False when the field value equals the threshold (strict inequality)."""
        cond = make_condition(operator=ConditionOperator.LESS_THAN, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False

    # GREATER_THAN_OR_EQUALS ──────────────────────────────────────────────────

    def test_gte_above_boundary(self):
        """GREATER_THAN_OR_EQUALS returns True when the field value is above the threshold."""
        cond = make_condition(
            operator=ConditionOperator.GREATER_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "150"}) is True

    def test_gte_at_boundary(self):
        """GREATER_THAN_OR_EQUALS returns True when the field value equals the threshold."""
        cond = make_condition(
            operator=ConditionOperator.GREATER_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is True

    def test_gte_below_boundary(self):
        """GREATER_THAN_OR_EQUALS returns False when the field value is below the threshold."""
        cond = make_condition(
            operator=ConditionOperator.GREATER_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "50"}) is False

    # LESS_THAN_OR_EQUALS ─────────────────────────────────────────────────────

    def test_lte_below_boundary(self):
        """LESS_THAN_OR_EQUALS returns True when the field value is below the threshold."""
        cond = make_condition(
            operator=ConditionOperator.LESS_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "50"}) is True

    def test_lte_at_boundary(self):
        """LESS_THAN_OR_EQUALS returns True when the field value equals the threshold."""
        cond = make_condition(
            operator=ConditionOperator.LESS_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is True

    def test_lte_above_boundary(self):
        """LESS_THAN_OR_EQUALS returns False when the field value exceeds the threshold."""
        cond = make_condition(
            operator=ConditionOperator.LESS_THAN_OR_EQUALS, field_value="100"
        )
        assert NumericService.evaluate_condition(cond, {"cost": "150"}) is False

    # IS_EMPTY / IS_NOT_EMPTY ─────────────────────────────────────────────────

    def test_is_empty_with_empty_string(self):
        """IS_EMPTY returns True when the field value is an empty string."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": ""}) is True

    def test_is_empty_with_none(self):
        """IS_EMPTY returns True when the field value is None."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": None}) is True

    def test_is_empty_with_value(self):
        """IS_EMPTY returns False when the field value is a non-empty number."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False

    def test_is_not_empty_with_value(self):
        """IS_NOT_EMPTY returns True when the field value is a non-empty number."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": "50"}) is True

    def test_is_not_empty_with_empty_string(self):
        """IS_NOT_EMPTY returns False when the field value is an empty string."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": ""}) is False

    def test_is_not_empty_with_none(self):
        """IS_NOT_EMPTY returns False when the field value is None."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert NumericService.evaluate_condition(cond, {"cost": None}) is False

    # edge cases ──────────────────────────────────────────────────────────────

    def test_missing_field_returns_false(self):
        """Returns False when the condition's field_name is absent from form_data."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"other": "100"}) is False

    def test_non_numeric_field_value_returns_false(self):
        """Returns False when the field value in form_data cannot be parsed as a number."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="100")
        assert NumericService.evaluate_condition(cond, {"cost": "not-a-number"}) is False

    def test_non_numeric_condition_value_returns_false(self):
        """Returns False when the condition's field_value itself cannot be parsed as a number."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="not-a-number")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False

    def test_unsupported_text_operator_returns_false(self):
        """A text-only operator (e.g. CONTAINS) applied to a numeric field returns False."""
        cond = make_condition(operator=ConditionOperator.CONTAINS, field_value="10")
        assert NumericService.evaluate_condition(cond, {"cost": "100"}) is False
