import pytest
from django.urls import reverse
from rest_framework import status

from apps.workflows.enums import EntityType, EventType, WorkflowPriority
from apps.workflows.models import WorkflowCondition, WorkflowTemplate


@pytest.mark.django_db
class TestWorkflowConditionDeleteApi:
    def test_delete_last_condition_blocked_if_unconditional_exists(self, authenticated_client):
        WorkflowTemplate.objects.create(
            name="Existing Unconditional",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.MEDIUM,
        )

        conditional_template = WorkflowTemplate.objects.create(
            name="Conditional Template",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        condition = WorkflowCondition.objects.create(
            workflow_template=conditional_template,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        url = reverse("workflow-condition-detail", kwargs={"pk": condition.id})
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "conditions" in response.data
        assert WorkflowCondition.objects.filter(id=condition.id).exists()

    def test_delete_last_condition_allowed_without_unconditional_template(self, authenticated_client):
        conditional_template = WorkflowTemplate.objects.create(
            name="Conditional Template",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        condition = WorkflowCondition.objects.create(
            workflow_template=conditional_template,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        url = reverse("workflow-condition-detail", kwargs={"pk": condition.id})
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not WorkflowCondition.objects.filter(id=condition.id).exists()
