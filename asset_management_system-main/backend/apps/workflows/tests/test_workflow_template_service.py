"""
Pytest tests for WorkflowTemplateService fallback matching.
"""

import pytest

from apps.workflows.enums import EntityType, EventType, ConditionOperator, WorkflowPriority
from apps.workflows.models import WorkflowTemplate, WorkflowRoleAssignment, WorkflowCondition, ApprovalLevel
from apps.workflows.services.workflow_template_service import WorkflowTemplateService


@pytest.mark.django_db
class TestWorkflowTemplateServiceFallback:

    def _make_template(self, *, name: str, priority: int, conditional: bool):
        template = WorkflowTemplate.objects.create(
            name=name,
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=priority,
        )

        # Required for template to be considered by matching logic.
        WorkflowRoleAssignment.objects.create(
            workflow_template=template,
            role="test-role",
        )
        ApprovalLevel.objects.create(
            workflow_template=template,
            level=1,
            approval_mode="user_role",
            approval_type="sequential",
            user_role="test-role",
        )

        if conditional:
            WorkflowCondition.objects.create(
                workflow_template=template,
                field_name="name",
                operator=ConditionOperator.EQUALS,
                value="expected",
                field_value="expected",
            )

        return template

    def test_returns_unconditional_when_no_conditions_match(self, admin_user):
        unconditional = self._make_template(
            name="Unconditional Fallback",
            priority=WorkflowPriority.LOW,
            conditional=False,
        )
        self._make_template(
            name="Conditional No Match",
            priority=WorkflowPriority.HIGH,
            conditional=True,
        )

        matches = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            user=admin_user,
            form_data={"name": "not-expected"},
        )

        assert len(matches) == 1
        assert str(matches[0]["id"]) == str(unconditional.id)

    def test_prefers_conditional_when_condition_matches(self, admin_user):
        self._make_template(
            name="Unconditional Fallback",
            priority=WorkflowPriority.CRITICAL,
            conditional=False,
        )
        conditional = self._make_template(
            name="Conditional Match",
            priority=WorkflowPriority.LOW,
            conditional=True,
        )

        matches = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            user=admin_user,
            form_data={"name": "expected"},
        )

        assert len(matches) == 1
        assert str(matches[0]["id"]) == str(conditional.id)

    def test_unconditional_fallback_uses_highest_priority(self, admin_user):
        high = self._make_template(
            name="Unconditional High",
            priority=WorkflowPriority.CRITICAL,
            conditional=False,
        )
        self._make_template(
            name="Unconditional Low",
            priority=WorkflowPriority.LOW,
            conditional=False,
        )

        matches = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            user=admin_user,
            form_data={"name": "no-conditional-match"},
        )

        assert len(matches) == 1
        assert str(matches[0]["id"]) == str(high.id)
