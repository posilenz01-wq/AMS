import pytest

from apps.workflows.enums import ApprovalMode, EntityType, EventType, WorkflowPriority
from apps.workflows.models import ApprovalLevel, WorkflowTemplate
from apps.workflows.services.approval_service import ApprovalService


@pytest.fixture
def workflow_template(db):
    return WorkflowTemplate.objects.create(
        name="Approval Service Workflow",
        entity_type=EntityType.ASSET,
        event_type=EventType.CREATE,
        priority=WorkflowPriority.MEDIUM,
    )


@pytest.fixture
def specific_user(db, django_user_model):
    return django_user_model.objects.create_user(
        email="approver@example.com",
        password="pass1234",
        first_name="Specific",
        last_name="Approver",
    )


@pytest.mark.django_db
class TestApprovalService:
    def test_specific_user_level_returns_configured_user(self, workflow_template, specific_user):
        level = ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=1,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=specific_user,
        )

        approvers = ApprovalService.get_approvers_for_level(level)

        assert approvers == [specific_user]

    def test_get_next_approval_level_uses_level_field(self, workflow_template, specific_user):
        first_level = ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=1,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=specific_user,
        )
        next_user = type(specific_user).objects.create_user(
            email="next-approver@example.com",
            password="pass1234",
            first_name="Next",
            last_name="Approver",
        )
        second_level = ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=next_user,
        )

        next_level = ApprovalService.get_next_approval_level(workflow_template, first_level)

        assert next_level == second_level
        assert ApprovalService.get_approvers_for_level(second_level) == [next_user]