"""
Pytest tests for workflow serializer validation.

Covers:
- WorkflowTemplateSerializer:
    - validate_entity_type: valid, invalid, blank
    - validate_event_type: valid, invalid, blank
    - validate (cross-field): priority choices, duplicate unconditional
      workflow detection
- ApprovalLevelSerializer:
    - validate: approval_mode-specific required fields
      (user_role, specific_user, reporting_level)
"""

import pytest
from django.contrib.auth import get_user_model

from apps.workflows.enums import (
    ApprovalMode,
    ApprovalType,
    EntityType,
    EventType,
    WorkflowPriority,
)
from apps.workflows.models import ApprovalLevel, WorkflowCondition, WorkflowTemplate
from apps.workflows.serializers import ApprovalLevelSerializer, WorkflowConditionSerializer, WorkflowTemplateSerializer

User = get_user_model()


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def user(db, django_user_model):
    return django_user_model.objects.create_user(
        email="serializer_test@example.com",
        password="pass1234",
        first_name="Ser",
        last_name="Test",
    )


@pytest.fixture
def workflow_template(db):
    return WorkflowTemplate.objects.create(
        name="Existing Workflow",
        entity_type=EntityType.ASSET,
        event_type=EventType.CREATE,
        priority=WorkflowPriority.MEDIUM,
    )


def make_workflow_data(**kwargs):
    """Return a minimal valid payload for WorkflowTemplateSerializer."""
    base = {
        "name": "Test Workflow",
        "entity_type": EntityType.ASSET,
        "event_type": EventType.CREATE,
        "priority": WorkflowPriority.MEDIUM,
    }
    base.update(kwargs)
    return base


# ── WorkflowTemplateSerializer ────────────────────────────────────────────────

@pytest.mark.django_db
class TestWorkflowTemplateSerializerEntityType:

    def test_valid_entity_type_passes(self):
        """A recognised entity_type value passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(entity_type=EntityType.ASSET))
        assert s.is_valid(), s.errors

    def test_invalid_entity_type_fails(self):
        """An unrecognised entity_type string causes serializer validation to fail with an 'entity_type' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(entity_type="invalid_entity"))
        assert not s.is_valid()
        assert "entity_type" in s.errors

    def test_blank_entity_type_fails(self):
        """A blank entity_type causes serializer validation to fail with an 'entity_type' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(entity_type=""))
        assert not s.is_valid()
        assert "entity_type" in s.errors

    def test_all_valid_entity_types_pass(self):
        """Every value defined in EntityType passes serializer validation."""
        for et in EntityType.values:
            data = make_workflow_data(
                name=f"Workflow_{et}",
                entity_type=et,
                event_type=EventType.CREATE,
            )
            s = WorkflowTemplateSerializer(data=data)
            assert s.is_valid(), f"entity_type={et!r} failed: {s.errors}"


@pytest.mark.django_db
class TestWorkflowTemplateSerializerEventType:

    def test_valid_event_type_passes(self):
        """A recognised event_type value passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(event_type=EventType.CREATE))
        assert s.is_valid(), s.errors

    def test_invalid_event_type_fails(self):
        """An unrecognised event_type string causes serializer validation to fail with an 'event_type' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(event_type="unknown_event"))
        assert not s.is_valid()
        assert "event_type" in s.errors

    def test_blank_event_type_fails(self):
        """A blank event_type causes serializer validation to fail with an 'event_type' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(event_type=""))
        assert not s.is_valid()
        assert "event_type" in s.errors

    def test_update_event_type_passes(self):
        """EventType.UPDATE is a recognised value and passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(event_type=EventType.UPDATE))
        assert s.is_valid(), s.errors

    def test_delete_event_type_passes(self):
        """EventType.DELETE is a recognised value and passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(event_type=EventType.DELETE))
        assert s.is_valid(), s.errors


@pytest.mark.django_db
class TestWorkflowTemplateSerializerPriority:

    def test_valid_priority_low(self):
        """WorkflowPriority.LOW is a valid priority value and passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(priority=WorkflowPriority.LOW))
        assert s.is_valid(), s.errors

    def test_valid_priority_critical(self):
        """WorkflowPriority.CRITICAL is a valid priority value and passes serializer validation."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(priority=WorkflowPriority.CRITICAL))
        assert s.is_valid(), s.errors

    def test_invalid_priority_string_fails(self):
        """A non-numeric priority string causes validation to fail with a 'priority' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(priority="urgent"))
        assert not s.is_valid()
        assert "priority" in s.errors

    def test_invalid_priority_out_of_range_fails(self):
        """A numeric priority outside the allowed choices causes validation to fail with a 'priority' error."""
        s = WorkflowTemplateSerializer(data=make_workflow_data(priority=99))
        assert not s.is_valid()
        assert "priority" in s.errors

    def test_numeric_string_priority_is_coerced(self):
        """The string \"2\" is coerced to integer 2 (MEDIUM) and passes serializer validation."""
        # "2" → 2 (MEDIUM) → valid
        s = WorkflowTemplateSerializer(data=make_workflow_data(priority="2"))
        assert s.is_valid(), s.errors


@pytest.mark.django_db
class TestWorkflowTemplateSerializerDuplicateValidation:

    def test_unconditional_workflow_already_exists_fails(self, workflow_template):
        """A second unconditional workflow for the same entity_type/event_type combination fails serializer validation."""
        s = WorkflowTemplateSerializer(
            data={
                "name": "Another Workflow",
                "entity_type": workflow_template.entity_type,
                "event_type": workflow_template.event_type,
                "priority": WorkflowPriority.HIGH,
            }
        )
        assert not s.is_valid()
        # The serializer raises on "entity_type" or "conditions" key
        assert "entity_type" in s.errors or "conditions" in s.errors or "__all__" in s.errors

    def test_different_entity_type_does_not_conflict(self, workflow_template):
        """A workflow with the same name and event_type but a different entity_type passes validation."""
        s = WorkflowTemplateSerializer(
            data={
                "name": "No Conflict",
                "entity_type": EntityType.LOCATION,  # different
                "event_type": workflow_template.event_type,
                "priority": WorkflowPriority.MEDIUM,
            }
        )
        assert s.is_valid(), s.errors

    def test_different_event_type_does_not_conflict(self, workflow_template):
        """A workflow with the same entity_type but a different event_type passes validation."""
        s = WorkflowTemplateSerializer(
            data={
                "name": "No Conflict 2",
                "entity_type": workflow_template.entity_type,
                "event_type": EventType.DELETE,  # different
                "priority": WorkflowPriority.MEDIUM,
            }
        )
        assert s.is_valid(), s.errors

    def test_duplicate_unconditional_detected_with_existing_conditional_present(self, workflow_template):
        """A new unconditional workflow is blocked if any existing unconditional already exists."""
        # Existing fixture workflow_template is unconditional (no conditions).
        # Add one conditional workflow in the same combination to ensure
        # unconditional detection remains correct when mixed data exists.
        conditional = WorkflowTemplate.objects.create(
            name="Existing Conditional",
            entity_type=workflow_template.entity_type,
            event_type=workflow_template.event_type,
            priority=WorkflowPriority.HIGH,
        )
        WorkflowCondition.objects.create(
            workflow_template=conditional,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        s = WorkflowTemplateSerializer(
            data={
                "name": "Another Unconditional",
                "entity_type": workflow_template.entity_type,
                "event_type": workflow_template.event_type,
                "priority": WorkflowPriority.MEDIUM,
                "conditions": [],
            }
        )
        assert not s.is_valid()
        assert "entity_type" in s.errors

    def test_duplicate_condition_field_in_payload_fails(self):
        """A workflow template cannot contain duplicate field_name entries in conditions payload."""
        s = WorkflowTemplateSerializer(
            data={
                "name": "Duplicate Field Workflow",
                "entity_type": EntityType.ASSET,
                "event_type": EventType.CREATE,
                "priority": WorkflowPriority.MEDIUM,
                "conditions": [
                    {
                        "field_name": "name",
                        "operator": "equals",
                        "value": "a",
                        "field_value": "a",
                    },
                    {
                        "field_name": "name",
                        "operator": "not_equals",
                        "value": "b",
                        "field_value": "b",
                    },
                ],
            }
        )

        assert not s.is_valid()
        assert "conditions" in s.errors

    def test_update_dropping_all_conditions_fails_when_unconditional_exists(self):
        """Dropping all conditions during update is blocked if another unconditional template already exists for the same combination."""
        WorkflowTemplate.objects.create(
            name="Existing Unconditional",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.MEDIUM,
        )

        conditional = WorkflowTemplate.objects.create(
            name="Conditional To Update",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        WorkflowCondition.objects.create(
            workflow_template=conditional,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        serializer = WorkflowTemplateSerializer(
            instance=conditional,
            data={"conditions": []},
            partial=True,
        )

        assert not serializer.is_valid()
        assert "conditions" in serializer.errors

    def test_update_without_conditions_payload_is_allowed(self):
        """Updating other fields without a conditions payload does not trigger drop-all validation."""
        WorkflowTemplate.objects.create(
            name="Existing Unconditional",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.MEDIUM,
        )

        conditional = WorkflowTemplate.objects.create(
            name="Conditional Template",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        WorkflowCondition.objects.create(
            workflow_template=conditional,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        serializer = WorkflowTemplateSerializer(
            instance=conditional,
            data={"name": "Conditional Template Renamed"},
            partial=True,
        )

        assert serializer.is_valid(), serializer.errors


@pytest.mark.django_db
class TestWorkflowConditionSerializerValidation:

    def test_duplicate_field_name_for_same_template_fails(self, workflow_template):
        """Same field_name cannot be reused in the same workflow template."""
        WorkflowCondition.objects.create(
            workflow_template=workflow_template,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        serializer = WorkflowConditionSerializer(
            data={
                "workflow_template": workflow_template.id,
                "field_name": "name",
                "operator": "not_equals",
                "value": "xyz",
                "field_value": "xyz",
            }
        )

        assert not serializer.is_valid()
        assert "field_name" in serializer.errors

    def test_same_field_name_for_different_template_passes(self, workflow_template):
        """Same field_name is allowed across different workflow templates."""
        WorkflowCondition.objects.create(
            workflow_template=workflow_template,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        other_template = WorkflowTemplate.objects.create(
            name="Other Template",
            entity_type=workflow_template.entity_type,
            event_type=workflow_template.event_type,
            priority=WorkflowPriority.HIGH,
        )

        serializer = WorkflowConditionSerializer(
            data={
                "workflow_template": other_template.id,
                "field_name": "name",
                "operator": "equals",
                "value": "xyz",
                "field_value": "xyz",
            }
        )

        assert serializer.is_valid(), serializer.errors

    def test_add_condition_fails_when_combination_duplicates_peer_template(self):
        """Adding a condition is blocked when it makes the condition set identical to another template with same entity/event."""
        template_a = WorkflowTemplate.objects.create(
            name="Template A",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        WorkflowCondition.objects.create(
            workflow_template=template_a,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )
        WorkflowCondition.objects.create(
            workflow_template=template_a,
            field_name="description",
            operator="equals",
            value="laptop",
            field_value="laptop",
        )

        template_b = WorkflowTemplate.objects.create(
            name="Template B",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.MEDIUM,
        )
        WorkflowCondition.objects.create(
            workflow_template=template_b,
            field_name="description",
            operator="equals",
            value="laptop",
            field_value="laptop",
        )

        serializer = WorkflowConditionSerializer(
            data={
                "workflow_template": template_b.id,
                "field_name": "name",
                "operator": "equals",
                "value": "abc",
                "field_value": "abc",
            }
        )

        assert not serializer.is_valid()
        assert "conditions" in serializer.errors

    def test_add_condition_allowed_when_entity_or_event_differs(self):
        """Same condition set is allowed when templates are not in the same entity/event combination."""
        template_asset_create = WorkflowTemplate.objects.create(
            name="Asset Create Template",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
            priority=WorkflowPriority.HIGH,
        )
        WorkflowCondition.objects.create(
            workflow_template=template_asset_create,
            field_name="name",
            operator="equals",
            value="abc",
            field_value="abc",
        )

        template_asset_update = WorkflowTemplate.objects.create(
            name="Asset Update Template",
            entity_type=EntityType.ASSET,
            event_type=EventType.UPDATE,
            priority=WorkflowPriority.MEDIUM,
        )

        serializer = WorkflowConditionSerializer(
            data={
                "workflow_template": template_asset_update.id,
                "field_name": "name",
                "operator": "equals",
                "value": "abc",
                "field_value": "abc",
            }
        )

        assert serializer.is_valid(), serializer.errors


# ── ApprovalLevelSerializer ───────────────────────────────────────────────────

class TestApprovalLevelSerializerValidation:
    """
    ApprovalLevelSerializer.validate() tests; no DB needed for field-level
    validation checks via .is_valid().
    """

    def _make_serializer(self, **overrides):
        base = {
            "level": 1,
            "approval_mode": ApprovalMode.USER_ROLE,
            "approval_type": ApprovalType.SEQUENTIAL,
            "user_role": "some-role-id",
        }
        base.update(overrides)
        return ApprovalLevelSerializer(data=base)

    def test_user_role_mode_with_role_is_valid(self):
        """USER_ROLE mode with a user_role provided does not produce a 'user_role' error."""
        s = self._make_serializer(approval_mode=ApprovalMode.USER_ROLE, user_role="role-id")
        # is_valid() may still fail on FK constraints, so we only check the
        # validate() logic by inspecting the validated data or error keys
        s.is_valid()
        assert "user_role" not in s.errors

    def test_user_role_mode_without_role_fails(self):
        """USER_ROLE mode without a user_role produces a 'user_role' validation error."""
        s = self._make_serializer(
            approval_mode=ApprovalMode.USER_ROLE, user_role=None
        )
        s.is_valid()
        assert "user_role" in s.errors

    def test_specific_user_mode_without_user_fails(self):
        """SPECIFIC_USER mode without a specific_user produces a 'specific_user' validation error."""
        s = self._make_serializer(
            approval_mode=ApprovalMode.SPECIFIC_USER, user_role=None, specific_user=None
        )
        s.is_valid()
        assert "specific_user" in s.errors

    def test_reporting_hierarchy_mode_without_level_fails(self):
        """REPORTING_HIERARCHY mode without a reporting_level produces a 'reporting_level' validation error."""
        s = self._make_serializer(
            approval_mode=ApprovalMode.REPORTING_HIERARCHY,
            user_role=None,
            reporting_level=None,
        )
        s.is_valid()
        assert "reporting_level" in s.errors

    def test_sequential_type_no_extra_fields_required(self):
        """SEQUENTIAL approval_type does not require parallel_approvers_required; no error is raised for that field."""
        s = self._make_serializer(
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="role-id",
            approval_type=ApprovalType.SEQUENTIAL,
        )
        s.is_valid()
        # Should not fail due to missing parallel_approvers_required
        assert "parallel_approvers_required" not in s.errors

    @pytest.mark.django_db
    def test_duplicate_specific_user_in_same_workflow_fails(self, workflow_template, user):
        """SPECIFIC_USER may only appear once per workflow template for the same user."""
        ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=1,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=user,
        )

        serializer = ApprovalLevelSerializer(
            data={
                "level": 2,
                "approval_mode": ApprovalMode.SPECIFIC_USER,
                "approval_type": ApprovalType.SEQUENTIAL,
                "specific_user": str(user.id),
            },
            context={"workflow_template": workflow_template},
        )

        serializer.is_valid()

        assert "specific_user" in serializer.errors
