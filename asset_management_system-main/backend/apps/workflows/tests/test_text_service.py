"""
Pytest tests for TextService – validation and condition evaluation.

Covers:
- validate_text_value: None, non-string, max length, restricted chars,
  custom bounds
- evaluate_condition: all supported operators, case sensitivity,
  whitespace trimming, missing field, unsupported operator
"""

import pytest
from apps.workflows.models import WorkflowCondition, ConditionOperator
from apps.workflows.services.text_service import TextService


# ── helpers ───────────────────────────────────────────────────────────────────

def make_condition(
    field_name: str = "title",
    operator: str = ConditionOperator.EQUALS,
    field_value=None,
) -> WorkflowCondition:
    """Return an unsaved WorkflowCondition (no FK needed for unit tests)."""
    return WorkflowCondition(
        field_name=field_name,
        operator=operator,
        field_value=field_value,
    )


# ── validate_text_value ────────────────────────────────────────────────────────

class TestTextServiceValidate:

    def test_none_is_valid(self):
        """None is treated as an absent value and passes validation."""
        ok, err = TextService.validate_text_value(None)
        assert ok is True
        assert err is None

    def test_valid_string(self):
        """A plain alphanumeric string passes validation."""
        ok, err = TextService.validate_text_value("Valid text")
        assert ok is True
        assert err is None

    def test_empty_string_is_valid(self):
        """An empty string passes validation."""
        ok, err = TextService.validate_text_value("")
        assert ok is True

    def test_non_string_is_invalid(self):
        """A non-string (e.g. integer) fails validation with a 'string' error."""
        ok, err = TextService.validate_text_value(123)
        assert ok is False
        assert "string" in str(err).lower()

    def test_non_string_list_is_invalid(self):
        """A list value fails validation."""
        ok, err = TextService.validate_text_value(["a", "b"])
        assert ok is False

    def test_exceeds_default_max_length(self):
        """A string longer than MAX_TEXT_LENGTH fails validation with a 'maximum length' message."""
        long_text = "x" * (TextService.MAX_TEXT_LENGTH + 1)
        ok, err = TextService.validate_text_value(long_text)
        assert ok is False
        assert "maximum length" in str(err).lower()

    def test_exact_max_length_is_valid(self):
        """A string exactly at MAX_TEXT_LENGTH passes validation."""
        text = "x" * TextService.MAX_TEXT_LENGTH
        ok, err = TextService.validate_text_value(text)
        assert ok is True

    def test_restricted_char_less_than(self):
        """A string containing '<' fails validation with a 'restricted character' message."""
        ok, err = TextService.validate_text_value("bad<text")
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_restricted_char_greater_than(self):
        """A string containing '>' fails validation with a 'restricted character' message."""
        ok, err = TextService.validate_text_value("bad>text")
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_restricted_char_ampersand(self):
        """A string containing '&' fails validation with a 'restricted character' message."""
        ok, err = TextService.validate_text_value("Tom & Jerry")
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_restricted_char_double_quote(self):
        """A string containing '"' fails validation with a 'restricted character' message."""
        ok, err = TextService.validate_text_value('He said "hello"')
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_restricted_char_single_quote(self):
        """A string containing \"'\" fails validation with a 'restricted character' message."""
        ok, err = TextService.validate_text_value("it's fine")
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_custom_max_length_over_limit(self):
        """A string exceeding a custom max_length fails validation."""
        ok, err = TextService.validate_text_value("Text", max_length=3)
        assert ok is False
        assert "maximum length" in str(err).lower()

    def test_custom_max_length_at_boundary(self):
        """A string exactly at a custom max_length passes validation."""
        ok, err = TextService.validate_text_value("abc", max_length=3)
        assert ok is True

    def test_custom_restricted_chars_match(self):
        """A string containing a custom restricted character fails validation."""
        ok, err = TextService.validate_text_value(
            "email@example.com", restricted_chars=["@"]
        )
        assert ok is False
        assert "restricted character" in str(err).lower()

    def test_custom_restricted_chars_no_match(self):
        """A string not containing any custom restricted character passes validation."""
        ok, err = TextService.validate_text_value("simple text", restricted_chars=["@"])
        assert ok is True

    def test_none_restricted_chars_falls_back_to_default(self):
        """Passing restricted_chars=None falls back to the default set (which includes '<')."""
        # Default restricted chars include '<'
        ok, err = TextService.validate_text_value("<tag>", restricted_chars=None)
        assert ok is False


# ── evaluate_condition ─────────────────────────────────────────────────────────

class TestTextServiceEvaluateCondition:

    # EQUALS ──────────────────────────────────────────────────────────────────

    def test_equals_match(self):
        """EQUALS returns True when the field value matches the condition value."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is True

    def test_equals_no_match(self):
        """EQUALS returns False when the field value differs from the condition value."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"title": "world"}) is False

    def test_equals_case_insensitive_by_default(self):
        """EQUALS comparison is case-insensitive by default."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="Hello")
        assert TextService.evaluate_condition(cond, {"title": "HELLO"}) is True

    def test_equals_case_sensitive_no_match(self):
        """EQUALS with case_sensitive=True distinguishes upper/lowercase."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="Hello")
        assert (
            TextService.evaluate_condition(cond, {"title": "HELLO"}, case_sensitive=True)
            is False
        )

    def test_equals_trim_whitespace_by_default(self):
        """EQUALS trims leading/trailing whitespace from the field value by default."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"title": "  hello  "}) is True

    def test_equals_no_trim_whitespace(self):
        """EQUALS with trim_whitespace=False does not strip surrounding spaces."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="hello")
        assert (
            TextService.evaluate_condition(
                cond, {"title": "  hello  "}, trim_whitespace=False
            )
            is False
        )

    # NOT_EQUALS ──────────────────────────────────────────────────────────────

    def test_not_equals_different_value(self):
        """NOT_EQUALS returns True when the field value differs from the condition value."""
        cond = make_condition(operator=ConditionOperator.NOT_EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"title": "world"}) is True

    def test_not_equals_same_value(self):
        """NOT_EQUALS returns False when field value matches the condition value."""
        cond = make_condition(operator=ConditionOperator.NOT_EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is False

    # CONTAINS ────────────────────────────────────────────────────────────────

    def test_contains_match(self):
        """CONTAINS returns True when the substring is present in the field value."""
        cond = make_condition(operator=ConditionOperator.CONTAINS, field_value="ell")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is True

    def test_contains_no_match(self):
        """CONTAINS returns False when the substring is absent."""
        cond = make_condition(operator=ConditionOperator.CONTAINS, field_value="xyz")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is False

    def test_contains_case_insensitive(self):
        """CONTAINS comparison is case-insensitive."""
        cond = make_condition(operator=ConditionOperator.CONTAINS, field_value="HELL")
        assert TextService.evaluate_condition(cond, {"title": "hello world"}) is True

    # STARTS_WITH ─────────────────────────────────────────────────────────────

    def test_starts_with_match(self):
        """STARTS_WITH returns True when the field value begins with the given prefix."""
        cond = make_condition(operator=ConditionOperator.STARTS_WITH, field_value="hel")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is True

    def test_starts_with_no_match(self):
        """STARTS_WITH returns False when the field value does not begin with the given prefix."""
        cond = make_condition(operator=ConditionOperator.STARTS_WITH, field_value="xyz")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is False

    # ENDS_WITH ───────────────────────────────────────────────────────────────

    def test_ends_with_match(self):
        """ENDS_WITH returns True when the field value ends with the given suffix."""
        cond = make_condition(operator=ConditionOperator.ENDS_WITH, field_value="llo")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is True

    def test_ends_with_no_match(self):
        """ENDS_WITH returns False when the field value does not end with the given suffix."""
        cond = make_condition(operator=ConditionOperator.ENDS_WITH, field_value="xyz")
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is False

    # IS_EMPTY ────────────────────────────────────────────────────────────────

    def test_is_empty_with_empty_string(self):
        """IS_EMPTY returns True when the field value is an empty string."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": ""}) is True

    def test_is_empty_with_none_value(self):
        """IS_EMPTY returns True when the field value is None."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": None}) is True

    def test_is_empty_with_non_empty_value(self):
        """IS_EMPTY returns False when the field value has content."""
        cond = make_condition(operator=ConditionOperator.IS_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is False

    # IS_NOT_EMPTY ────────────────────────────────────────────────────────────

    def test_is_not_empty_with_value(self):
        """IS_NOT_EMPTY returns True when the field value has content."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": "hello"}) is True

    def test_is_not_empty_with_empty_string(self):
        """IS_NOT_EMPTY returns False when the field value is an empty string."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": ""}) is False

    def test_is_not_empty_with_none(self):
        """IS_NOT_EMPTY returns False when the field value is None."""
        cond = make_condition(operator=ConditionOperator.IS_NOT_EMPTY)
        assert TextService.evaluate_condition(cond, {"title": None}) is False

    # edge cases ──────────────────────────────────────────────────────────────

    def test_missing_field_returns_false(self):
        """Returns False when the condition's field_name is absent from form_data."""
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value="hello")
        assert TextService.evaluate_condition(cond, {"other_field": "hello"}) is False

    def test_unsupported_numeric_operator_returns_false(self):
        """A numeric-only operator (e.g. GREATER_THAN) applied to a text field returns False."""
        cond = make_condition(operator=ConditionOperator.GREATER_THAN, field_value="5")
        assert TextService.evaluate_condition(cond, {"title": "10"}) is False

    def test_unsupported_between_operator_returns_false(self):
        """BETWEEN operator applied to a text field returns False."""
        cond = make_condition(operator=ConditionOperator.BETWEEN, field_value=["a", "z"])
        assert TextService.evaluate_condition(cond, {"title": "m"}) is False

    def test_none_field_value_treated_as_empty_compare(self):
        """A None condition field_value is treated as an empty string for comparison purposes."""
        # field_value is None → condition value becomes ""
        # field "title" has value "test" which is not empty → EQUALS "" should be False
        cond = make_condition(operator=ConditionOperator.EQUALS, field_value=None)
        assert TextService.evaluate_condition(cond, {"title": "test"}) is False
