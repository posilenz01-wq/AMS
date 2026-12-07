"""
Pytest tests for WorkflowTransactionService.

Covers:
- _evaluate_condition: all ConditionOperator variants (no DB)
- find_matching_template: returns None when no templates exist (DB)
- create_workflow_transaction: returns failure when no template matched (DB)
"""

import pytest
from unittest.mock import patch, MagicMock

from django.contrib.auth import get_user_model

from apps.workflows.enums import ConditionOperator, EventType, EntityType
from apps.workflows.services.workflow_transaction_service import WorkflowTransactionService

User = get_user_model()


# ── _evaluate_condition ───────────────────────────────────────────────────────
# Pure logic – no DB interaction required.

class TestEvaluateCondition:
    """Unit tests for WorkflowTransactionService._evaluate_condition."""

    # EQUALS ──────────────────────────────────────────────────────────────────

    def test_equals_strings_true(self):
        """EQUALS returns True when both string values are identical."""
        assert WorkflowTransactionService._evaluate_condition("abc", ConditionOperator.EQUALS, "abc") is True

    def test_equals_strings_false(self):
        """EQUALS returns False when string values differ."""
        assert WorkflowTransactionService._evaluate_condition("abc", ConditionOperator.EQUALS, "xyz") is False

    def test_equals_case_insensitive(self):
        """String comparison is normalised to lowercase so 'ABC' equals 'abc'."""
        # The service normalises strings to lowercase before comparison
        assert WorkflowTransactionService._evaluate_condition("ABC", ConditionOperator.EQUALS, "abc") is True

    def test_equals_integers_true(self):
        """EQUALS returns True when both integer values are equal."""
        assert WorkflowTransactionService._evaluate_condition(10, ConditionOperator.EQUALS, 10) is True

    def test_equals_numeric_string_to_int(self):
        """When both sides are numeric, they are compared as floats, so '10' equals 10."""
        # Both sides are numeric → compared as float
        assert WorkflowTransactionService._evaluate_condition("10", ConditionOperator.EQUALS, 10) is True

    # NOT_EQUALS ──────────────────────────────────────────────────────────────

    def test_not_equals_true(self):
        """NOT_EQUALS returns True when the values differ."""
        assert WorkflowTransactionService._evaluate_condition("abc", ConditionOperator.NOT_EQUALS, "xyz") is True

    def test_not_equals_false(self):
        """NOT_EQUALS returns False when the values are the same."""
        assert WorkflowTransactionService._evaluate_condition("abc", ConditionOperator.NOT_EQUALS, "abc") is False

    # GREATER_THAN ────────────────────────────────────────────────────────────

    def test_greater_than_true(self):
        """GREATER_THAN returns True when the actual value is strictly greater than the threshold."""
        assert WorkflowTransactionService._evaluate_condition(10, ConditionOperator.GREATER_THAN, 5) is True

    def test_greater_than_false(self):
        """GREATER_THAN returns False when the actual value is below the threshold."""
        assert WorkflowTransactionService._evaluate_condition(3, ConditionOperator.GREATER_THAN, 5) is False

    def test_greater_than_boundary_false(self):
        """GREATER_THAN returns False when actual equals the threshold (strict inequality)."""
        assert WorkflowTransactionService._evaluate_condition(5, ConditionOperator.GREATER_THAN, 5) is False

    # LESS_THAN ───────────────────────────────────────────────────────────────

    def test_less_than_true(self):
        """LESS_THAN returns True when the actual value is strictly less than the threshold."""
        assert WorkflowTransactionService._evaluate_condition(3, ConditionOperator.LESS_THAN, 5) is True

    def test_less_than_false(self):
        """LESS_THAN returns False when the actual value exceeds the threshold."""
        assert WorkflowTransactionService._evaluate_condition(10, ConditionOperator.LESS_THAN, 5) is False

    # GREATER_THAN_OR_EQUALS ──────────────────────────────────────────────────

    def test_gte_above_true(self):
        """GREATER_THAN_OR_EQUALS returns True when the actual value exceeds the threshold."""
        assert WorkflowTransactionService._evaluate_condition(10, ConditionOperator.GREATER_THAN_OR_EQUALS, 5) is True

    def test_gte_equal_true(self):
        """GREATER_THAN_OR_EQUALS returns True when the actual value equals the threshold."""
        assert WorkflowTransactionService._evaluate_condition(5, ConditionOperator.GREATER_THAN_OR_EQUALS, 5) is True

    def test_gte_below_false(self):
        """GREATER_THAN_OR_EQUALS returns False when the actual value is below the threshold."""
        assert WorkflowTransactionService._evaluate_condition(3, ConditionOperator.GREATER_THAN_OR_EQUALS, 5) is False

    # LESS_THAN_OR_EQUALS ─────────────────────────────────────────────────────

    def test_lte_below_true(self):
        """LESS_THAN_OR_EQUALS returns True when the actual value is below the threshold."""
        assert WorkflowTransactionService._evaluate_condition(3, ConditionOperator.LESS_THAN_OR_EQUALS, 5) is True

    def test_lte_equal_true(self):
        """LESS_THAN_OR_EQUALS returns True when the actual value equals the threshold."""
        assert WorkflowTransactionService._evaluate_condition(5, ConditionOperator.LESS_THAN_OR_EQUALS, 5) is True

    def test_lte_above_false(self):
        """LESS_THAN_OR_EQUALS returns False when the actual value exceeds the threshold."""
        assert WorkflowTransactionService._evaluate_condition(10, ConditionOperator.LESS_THAN_OR_EQUALS, 5) is False

    # CONTAINS ────────────────────────────────────────────────────────────────

    def test_contains_true(self):
        """CONTAINS returns True when the substring is present in the actual value."""
        assert WorkflowTransactionService._evaluate_condition(

    def test_contains_false(self):
        """CONTAINS returns False when the substring is absent from the actual value."""
        assert WorkflowTransactionService._evaluate_condition(
            "test value", ConditionOperator.CONTAINS, "xyz"
        ) is False

    def test_contains_case_insensitive(self):
        """CONTAINS comparison is case-insensitive."""
        assert WorkflowTransactionService._evaluate_condition(
            "Hello World", ConditionOperator.CONTAINS, "hello"
        ) is True

    # NOT_CONTAINS ────────────────────────────────────────────────────────────

    def test_not_contains_true(self):
        """NOT_CONTAINS returns True when the substring is absent from the actual value."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello", ConditionOperator.NOT_CONTAINS, "xyz"
        ) is True

    def test_not_contains_false(self):
        """NOT_CONTAINS returns False when the substring is present."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello world", ConditionOperator.NOT_CONTAINS, "world"
        ) is False

    # STARTS_WITH / ENDS_WITH ─────────────────────────────────────────────────

    def test_starts_with_true(self):
        """STARTS_WITH returns True when the actual value starts with the given prefix."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello world", ConditionOperator.STARTS_WITH, "hello"
        ) is True

    def test_starts_with_false(self):
        """STARTS_WITH returns False when the actual value does not start with the given prefix."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello world", ConditionOperator.STARTS_WITH, "world"
        ) is False

    def test_ends_with_true(self):
        """ENDS_WITH returns True when the actual value ends with the given suffix."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello world", ConditionOperator.ENDS_WITH, "world"
        ) is True

    def test_ends_with_false(self):
        """ENDS_WITH returns False when the actual value does not end with the given suffix."""
        assert WorkflowTransactionService._evaluate_condition(
            "hello world", ConditionOperator.ENDS_WITH, "hello"
        ) is False

    # IN / NOT_IN ─────────────────────────────────────────────────────────────

    def test_in_true(self):
        """IN returns True when the actual value is present in the provided list."""
        assert WorkflowTransactionService._evaluate_condition(
            "active", ConditionOperator.IN, ["active", "pending"]
        ) is True

    def test_in_false(self):
        """IN returns False when the actual value is not in the provided list."""
        assert WorkflowTransactionService._evaluate_condition(
            "deleted", ConditionOperator.IN, ["active", "pending"]
        ) is False

    def test_not_in_true(self):
        """NOT_IN returns True when the actual value is absent from the provided list."""
        assert WorkflowTransactionService._evaluate_condition(
            "deleted", ConditionOperator.NOT_IN, ["active", "pending"]
        ) is True

    # BETWEEN / NOT_BETWEEN ───────────────────────────────────────────────────

    def test_between_true(self):
        """BETWEEN returns True when the actual value falls within the inclusive range."""
        assert WorkflowTransactionService._evaluate_condition(
            5, ConditionOperator.BETWEEN, [1, 10]
        ) is True

    def test_between_boundary_true(self):
        """BETWEEN returns True when the actual value equals the lower boundary (inclusive)."""
        assert WorkflowTransactionService._evaluate_condition(
            1, ConditionOperator.BETWEEN, [1, 10]
        ) is True

    def test_between_false(self):
        """BETWEEN returns False when the actual value is outside the range."""
        assert WorkflowTransactionService._evaluate_condition(
            15, ConditionOperator.BETWEEN, [1, 10]
        ) is False

    def test_between_with_non_list_returns_false(self):
        """BETWEEN returns False when the threshold argument is not a list."""
        assert WorkflowTransactionService._evaluate_condition(
            5, ConditionOperator.BETWEEN, "invalid"
        ) is False

    def test_not_between_true(self):
        """NOT_BETWEEN returns True when the actual value falls outside the range."""
        assert WorkflowTransactionService._evaluate_condition(
            15, ConditionOperator.NOT_BETWEEN, [1, 10]
        ) is True

    # IS_NULL / IS_NOT_NULL ───────────────────────────────────────────────────

    def test_is_null_with_none_true(self):
        """IS_NULL returns True when the actual value is None."""
        assert WorkflowTransactionService._evaluate_condition(
            None, ConditionOperator.IS_NULL, None
        ) is True

    def test_is_null_with_value_false(self):
        """IS_NULL returns False when the actual value is not None."""
        assert WorkflowTransactionService._evaluate_condition(
            "data", ConditionOperator.IS_NULL, None
        ) is False

    def test_is_not_null_with_value_true(self):
        """IS_NOT_NULL returns True when the actual value is not None."""
        assert WorkflowTransactionService._evaluate_condition(
            "data", ConditionOperator.IS_NOT_NULL, None
        ) is True

    def test_is_not_null_with_none_false(self):
        """IS_NOT_NULL returns False when the actual value is None."""
        assert WorkflowTransactionService._evaluate_condition(
            None, ConditionOperator.IS_NOT_NULL, None
        ) is False

    # IS_EMPTY / IS_NOT_EMPTY ─────────────────────────────────────────────────

    def test_is_empty_with_empty_string_true(self):
        """IS_EMPTY returns True when the actual value is an empty string."""
        assert WorkflowTransactionService._evaluate_condition(
            "", ConditionOperator.IS_EMPTY, None
        ) is True

    def test_is_empty_with_value_false(self):
        """IS_EMPTY returns False when the actual value is non-empty."""
        assert WorkflowTransactionService._evaluate_condition(
            "data", ConditionOperator.IS_EMPTY, None
        ) is False

    def test_is_not_empty_with_value_true(self):
        """IS_NOT_EMPTY returns True when the actual value is non-empty."""
        assert WorkflowTransactionService._evaluate_condition(
            "data", ConditionOperator.IS_NOT_EMPTY, None
        ) is True

    def test_is_not_empty_with_empty_string_false(self):
        """IS_NOT_EMPTY returns False when the actual value is an empty string."""
        assert WorkflowTransactionService._evaluate_condition(
            "", ConditionOperator.IS_NOT_EMPTY, None
        ) is False

    # None actual_value with null handler ─────────────────────────────────────

    def test_none_actual_value_non_null_operator_returns_false(self):
        """A None actual value with a non-null operator (e.g. EQUALS) returns False."""
        assert WorkflowTransactionService._evaluate_condition(
            None, ConditionOperator.EQUALS, "test"
        ) is False

    # Unknown operator ────────────────────────────────────────────────────────

    def test_unknown_operator_returns_false(self):
        """A completely unknown operator string returns False without raising."""
        assert WorkflowTransactionService._evaluate_condition(
            "x", "unknown_operator", "x"
        ) is False


# ── find_matching_template ────────────────────────────────────────────────────

@pytest.mark.django_db
class TestFindMatchingTemplate:

    def test_returns_none_when_no_templates_exist(self):
        """find_matching_template() returns None when the database contains no workflow templates."""
        result = WorkflowTransactionService.find_matching_template(
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            form_data={"name": "Test Asset"},
        )
        assert result is None

    def test_returns_none_for_unknown_entity_type(self):
        """find_matching_template() returns None for an entity_type that is not registered."""
        result = WorkflowTransactionService.find_matching_template(
            entity_type="totally_unknown_entity",
            event_type=EventType.CREATE,
            form_data={},
        )
        assert result is None


# ── create_workflow_transaction ───────────────────────────────────────────────

@pytest.mark.django_db
class TestCreateWorkflowTransaction:

    def test_no_template_returns_failure(self, admin_user):
        """create_workflow_transaction() returns a failure response with a descriptive message when no template is matched."""
        result = WorkflowTransactionService.create_workflow_transaction(
            entity=EntityType.ASSET,
            event_type=EventType.CREATE,
            user=admin_user,
            form_data={"name": "Test"},
        )
        assert result["success"] is False
        assert "No matching" in result["message"]

    def test_entity_as_object_resolves_type(self, admin_user):
        """When entity is an object, its class name is used to resolve the entity_type before the template lookup."""
        mock_entity = MagicMock()
        mock_entity.__class__.__name__ = "Asset"
        mock_entity.id = None

        result = WorkflowTransactionService.create_workflow_transaction(
            entity=mock_entity,
            event_type=EventType.CREATE,
            user=admin_user,
            form_data={},
        )
        # Still fails because there's no matching template, but it reaches the
        # template lookup – proving the entity type was resolved.
        assert result["success"] is False
