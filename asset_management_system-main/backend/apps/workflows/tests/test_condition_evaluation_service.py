"""
Pytest tests for ConditionEvaluationService.

Tests the field-type routing logic: the service must delegate to the correct
per-type service (TextService / NumericService / DropdownService / DateService)
based on the FieldType returned by FieldService.get_field_type().

All field-type resolution is mocked so tests remain DB-free and independent
of the concrete entity/field schema.
"""

import pytest
from unittest.mock import MagicMock, patch

from apps.workflows.condition_config import FieldType
from apps.workflows.enums import ConditionOperator, EntityType
from apps.workflows.services.condition_evaluation_service import ConditionEvaluationService


# ── helpers ───────────────────────────────────────────────────────────────────

def make_condition(field_name="name", operator=ConditionOperator.EQUALS, field_value="test"):
    """Return a mock condition object."""
    cond = MagicMock()
    cond.field_name = field_name
    cond.operator = operator
    cond.field_value = field_value
    cond.workflow_template.entity_type = EntityType.ASSET
    return cond


# ── evaluate_conditions (list) ────────────────────────────────────────────────

class TestEvaluateConditionsList:

    def test_empty_conditions_list_returns_true(self):
        """An empty conditions list is treated as satisfied; returns (True, [])."""
        ok, details = ConditionEvaluationService.evaluate_conditions([], {})
        assert ok is True
        assert details == []

    def test_none_conditions_returns_true(self):
        """Passing None as the conditions argument is treated as satisfied; returns True."""
        ok, details = ConditionEvaluationService.evaluate_conditions(None, {})
        assert ok is True

    @patch(
        "apps.workflows.services.field_service.FieldService.get_field_type",
        return_value=FieldType.TEXT,
    )
    @patch(
        "apps.workflows.services.condition_evaluation_service.TextService.evaluate_condition",
        return_value=True,
    )
    def test_all_conditions_met_returns_true(self, mock_text, mock_type):
        """When all conditions evaluate to True the overall result is True and all detail entries are included."""
        cond1 = make_condition("name", ConditionOperator.EQUALS, "test")
        cond2 = make_condition("code", ConditionOperator.CONTAINS, "T")
        ok, details = ConditionEvaluationService.evaluate_conditions(
            [cond1, cond2], {"name": "test", "code": "T1"}
        )
        assert ok is True
        assert len(details) == 2

    @patch(
        "apps.workflows.services.field_service.FieldService.get_field_type",
        return_value=FieldType.TEXT,
    )
    @patch(
        "apps.workflows.services.condition_evaluation_service.TextService.evaluate_condition",
        side_effect=[True, False],
    )
    def test_one_failed_condition_returns_false(self, mock_text, mock_type):
        """When any condition evaluates to False the overall result is False."""
        cond1 = make_condition("name", ConditionOperator.EQUALS, "test")
        cond2 = make_condition("code", ConditionOperator.EQUALS, "X")
        ok, details = ConditionEvaluationService.evaluate_conditions(
            [cond1, cond2], {"name": "test", "code": "Y"}
        )
        assert ok is False

    @patch(
        "apps.workflows.services.field_service.FieldService.get_field_type",
        return_value=FieldType.TEXT,
    )
    @patch(
        "apps.workflows.services.condition_evaluation_service.TextService.evaluate_condition",
        return_value=True,
    )
    def test_details_contain_condition_id_and_result(self, mock_text, mock_type):
        """Each detail entry contains 'result' and 'field_name' keys for the evaluated condition."""
        cond = make_condition()
        ok, details = ConditionEvaluationService.evaluate_conditions([cond], {"name": "test"})
        assert details[0]["result"] is True
        assert "field_name" in details[0]


# ── evaluate_condition (single) – type routing ────────────────────────────────

class TestEvaluateConditionRouting:
    """Ensure the correct service is called for each FieldType."""

    @patch("apps.workflows.services.field_service.FieldService.get_field_type", return_value=FieldType.TEXT)
    @patch("apps.workflows.services.condition_evaluation_service.TextService.evaluate_condition", return_value=True)
    def test_routes_to_text_service(self, mock_text, mock_type):
        """A TEXT field_type delegates evaluation to TextService."""
        cond = make_condition()
        result = ConditionEvaluationService.evaluate_condition(cond, {"name": "test"})
        assert result is True
        mock_text.assert_called_once()

    @patch("apps.workflows.services.field_service.FieldService.get_field_type", return_value=FieldType.NUMBER)
    @patch("apps.workflows.services.condition_evaluation_service.NumericService.evaluate_condition", return_value=True)
    def test_routes_to_numeric_service(self, mock_numeric, mock_type):
        """A NUMBER field_type delegates evaluation to NumericService."""
        cond = make_condition("cost", ConditionOperator.GREATER_THAN, "100")
        result = ConditionEvaluationService.evaluate_condition(cond, {"cost": "200"})
        assert result is True
        mock_numeric.assert_called_once()

    @patch("apps.workflows.services.field_service.FieldService.get_field_type", return_value=FieldType.DROPDOWN)
    @patch("apps.workflows.services.condition_evaluation_service.DropdownService.evaluate_condition", return_value=True)
    def test_routes_to_dropdown_service(self, mock_dropdown, mock_type):
        """A DROPDOWN field_type delegates evaluation to DropdownService."""
        cond = make_condition("status", ConditionOperator.EQUALS, "active")
        result = ConditionEvaluationService.evaluate_condition(cond, {"status": "active"})
        assert result is True
        mock_dropdown.assert_called_once()

    @patch("apps.workflows.services.field_service.FieldService.get_field_type", return_value=FieldType.DATE)
    @patch("apps.workflows.services.condition_evaluation_service.DateService.evaluate_condition", return_value=False)
    def test_routes_to_date_service(self, mock_date, mock_type):
        """A DATE field_type delegates evaluation to DateService."""
        cond = make_condition("created_at", ConditionOperator.GREATER_THAN, "2025-01-01")
        result = ConditionEvaluationService.evaluate_condition(
            cond, {"created_at": "2024-01-01"}
        )
        assert result is False
        mock_date.assert_called_once()

    @patch("apps.workflows.services.field_service.FieldService.get_field_type", return_value=None)
    def test_unknown_field_type_returns_false(self, mock_type):
        """When FieldService.get_field_type() returns None the evaluation returns False."""
        cond = make_condition("unknown_field")
        result = ConditionEvaluationService.evaluate_condition(cond, {"unknown_field": "v"})
        assert result is False

    @patch(
        "apps.workflows.services.field_service.FieldService.get_field_type",
        return_value="unsupported_type",
    )
    def test_unsupported_field_type_returns_false(self, mock_type):
        """When FieldService.get_field_type() returns an unregistered type string, evaluation returns False."""
        cond = make_condition("custom_field")
        result = ConditionEvaluationService.evaluate_condition(cond, {"custom_field": "v"})
        assert result is False
