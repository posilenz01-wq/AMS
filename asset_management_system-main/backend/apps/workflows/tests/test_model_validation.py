"""
Pytest tests for model-level validation (clean() methods).

Covers:
- WorkflowTemplate.clean(): duplicate name/event_type/entity_type combination
- ApprovalLevel.clean(): approval_mode requirements, approval_type requirements,
  duplicate level
- ApprovalDelegation.clean(): same delegator/delegate, end before start,
  overlapping active delegations
- ApprovalEscalation.clean(): SLA breach requires value+unit, at least one
  escalation target required
"""

import pytest
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.workflows.enums import (
    ApprovalMode,
    ApprovalType,
    DelegationStatus,
    EntityType,
    EscalationTrigger,
    EventType,
    SLATimeUnit,
    WorkflowPriority,
)
from apps.workflows.models import (
    ApprovalDelegation,
    ApprovalEscalation,
    ApprovalLevel,
    WorkflowTemplate,
)


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def user(db, django_user_model):
    return django_user_model.objects.create_user(
        email="test@example.com",
        password="pass1234",
        first_name="Test",
        last_name="User",
    )


@pytest.fixture
def another_user(db, django_user_model):
    return django_user_model.objects.create_user(
        email="other@example.com",
        password="pass1234",
        first_name="Other",
        last_name="User",
    )


@pytest.fixture
def workflow_template(db):
    return WorkflowTemplate.objects.create(
        name="Test Workflow",
        entity_type=EntityType.ASSET,
        event_type=EventType.CREATE,
        priority=WorkflowPriority.MEDIUM,
    )


@pytest.fixture
def approval_level(db, workflow_template):
    return ApprovalLevel.objects.create(
        workflow_template=workflow_template,
        level=1,
        approval_mode=ApprovalMode.USER_ROLE,
        user_role="manager-role-id",
    )


# ── WorkflowTemplate.clean() ──────────────────────────────────────────────────

@pytest.mark.django_db
class TestWorkflowTemplateClean:

    def test_new_template_is_valid(self):
        """A new WorkflowTemplate with a unique name/entity_type/event_type combination passes clean() without raising."""
        template = WorkflowTemplate(
            name="New Workflow",
            entity_type=EntityType.ASSET,
            event_type=EventType.CREATE,
        )
        # Should not raise
        template.clean()

    def test_duplicate_name_event_entity_raises(self, workflow_template):
        """clean() raises ValidationError when name, entity_type, and event_type all match an existing template."""
        duplicate = WorkflowTemplate(
            name=workflow_template.name,
            entity_type=workflow_template.entity_type,
            event_type=workflow_template.event_type,
        )
        with pytest.raises(ValidationError) as exc_info:
            duplicate.clean()
        assert "name" in exc_info.value.message_dict

    def test_same_name_different_entity_type_is_valid(self, workflow_template):
        """Duplicate name with a different entity_type is not a conflict and passes clean()."""
        other = WorkflowTemplate(
            name=workflow_template.name,
            entity_type=EntityType.LOCATION,  # different entity_type
            event_type=workflow_template.event_type,
        )
        other.clean()  # Should not raise

    def test_same_name_different_event_type_is_valid(self, workflow_template):
        """Duplicate name with a different event_type is not a conflict and passes clean()."""
        other = WorkflowTemplate(
            name=workflow_template.name,
            entity_type=workflow_template.entity_type,
            event_type=EventType.UPDATE,  # different event_type
        )
        other.clean()  # Should not raise

    def test_updating_own_record_does_not_raise(self, workflow_template):
        """Saving an existing template (same PK) must not trigger the duplicate-name validation error."""
        # Updating an existing template should not trigger duplicate error
        workflow_template.description = "Updated description"
        workflow_template.clean()  # Should not raise


# ── ApprovalLevel.clean() ─────────────────────────────────────────────────────

@pytest.mark.django_db
class TestApprovalLevelClean:

    def test_user_role_mode_without_role_raises(self, workflow_template):
        """USER_ROLE approval_mode without a user_role value raises ValidationError on 'user_role'."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.USER_ROLE,
            user_role=None,  # missing
        )
        with pytest.raises(ValidationError) as exc_info:
            level.clean()
        assert "user_role" in exc_info.value.message_dict

    def test_user_role_mode_with_role_is_valid(self, workflow_template):
        """USER_ROLE approval_mode with a user_role value passes clean() without raising."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="some-role-id",
        )
        level.clean()  # Should not raise

    def test_specific_user_mode_without_user_raises(self, workflow_template):
        """SPECIFIC_USER approval_mode without a specific_user raises ValidationError on 'specific_user'."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=None,
        )
        with pytest.raises(ValidationError) as exc_info:
            level.clean()
        assert "specific_user" in exc_info.value.message_dict

    def test_duplicate_specific_user_in_same_workflow_raises(self, workflow_template, user):
        """Reusing the same specific_user in another approval level of the same workflow raises ValidationError."""
        ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=1,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=user,
        )
        duplicate = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.SPECIFIC_USER,
            specific_user=user,
        )

        with pytest.raises(ValidationError) as exc_info:
            duplicate.clean()

        assert "specific_user" in exc_info.value.message_dict

    def test_reporting_hierarchy_mode_without_level_raises(self, workflow_template):
        """REPORTING_HIERARCHY approval_mode without a reporting_level raises ValidationError on 'reporting_level'."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.REPORTING_HIERARCHY,
            reporting_level=None,
        )
        with pytest.raises(ValidationError) as exc_info:
            level.clean()
        assert "reporting_level" in exc_info.value.message_dict

    def test_parallel_type_without_approvers_count_raises(self, workflow_template):
        """PARALLEL approval_type without parallel_approvers_required raises ValidationError on that field."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="role-id",
            approval_type=ApprovalType.PARALLEL,
            parallel_approvers_required=None,
        )
        with pytest.raises(ValidationError) as exc_info:
            level.clean()
        assert "parallel_approvers_required" in exc_info.value.message_dict

    def test_parallel_type_with_approvers_count_is_valid(self, workflow_template):
        """PARALLEL approval_type with parallel_approvers_required set passes clean() without raising."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="role-id",
            approval_type=ApprovalType.PARALLEL,
            parallel_approvers_required=2,
        )
        level.clean()  # Should not raise

    def test_conditional_type_missing_field_raises(self, workflow_template):
        """CONDITIONAL approval_type without a conditional_field raises ValidationError on 'conditional_field'."""
        level = ApprovalLevel(
            workflow_template=workflow_template,
            level=2,
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="role-id",
            approval_type=ApprovalType.CONDITIONAL,
            conditional_field=None,  # missing
            conditional_operator="equals",
            conditional_value="test",
        )
        with pytest.raises(ValidationError) as exc_info:
            level.clean()
        assert "conditional_field" in exc_info.value.message_dict

    def test_duplicate_level_number_raises(self, workflow_template, approval_level):
        """Creating an ApprovalLevel with a level number already used in the same template raises ValidationError on 'level'."""
        # approval_level fixture already created level=1 on workflow_template
        duplicate = ApprovalLevel(
            workflow_template=workflow_template,
            level=1,  # duplicate
            approval_mode=ApprovalMode.USER_ROLE,
            user_role="role-id",
        )
        with pytest.raises(ValidationError) as exc_info:
            duplicate.clean()
        assert "level" in exc_info.value.message_dict


# ── ApprovalDelegation.clean() ────────────────────────────────────────────────

@pytest.mark.django_db
class TestApprovalDelegationClean:

    def test_same_user_as_delegator_and_delegate_raises(self, user):
        """Setting the same user as both delegator and delegate raises ValidationError on 'delegate'."""
        delegation = ApprovalDelegation(
            delegator=user,
            delegate=user,  # same user
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=1),
            status=DelegationStatus.SCHEDULED,
        )
        with pytest.raises(ValidationError) as exc_info:
            delegation.clean()
        assert "delegate" in exc_info.value.message_dict

    def test_end_before_start_raises(self, user, another_user):
        """An end_date that precedes start_date raises ValidationError on 'end_date'."""
        delegation = ApprovalDelegation(
            delegator=user,
            delegate=another_user,
            start_date=timezone.now() + timedelta(days=2),
            end_date=timezone.now() + timedelta(days=1),  # before start
            status=DelegationStatus.SCHEDULED,
        )
        with pytest.raises(ValidationError) as exc_info:
            delegation.clean()
        assert "end_date" in exc_info.value.message_dict

    def test_valid_delegation_does_not_raise(self, user, another_user):
        """A delegation with distinct users and a valid date range passes clean() without raising."""
        delegation = ApprovalDelegation(
            delegator=user,
            delegate=another_user,
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=7),
            status=DelegationStatus.SCHEDULED,
        )
        delegation.clean()  # Should not raise

    def test_overlapping_active_delegation_raises(self, db, user, another_user):
        """A new delegation whose date range overlaps an existing ACTIVE delegation raises ValidationError."""
        # Create an existing active delegation
        ApprovalDelegation.objects.create(
            delegator=user,
            delegate=another_user,
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=10),
            status=DelegationStatus.ACTIVE,
        )

        # Attempt to create an overlapping scheduled delegation
        overlap = ApprovalDelegation(
            delegator=user,
            delegate=another_user,
            start_date=timezone.now() + timedelta(days=5),
            end_date=timezone.now() + timedelta(days=15),
            status=DelegationStatus.SCHEDULED,
        )
        with pytest.raises(ValidationError):
            overlap.clean()


# ── ApprovalEscalation.clean() ────────────────────────────────────────────────

@pytest.mark.django_db
class TestApprovalEscalationClean:

    def test_sla_breach_missing_sla_value_raises(self, approval_level):
        """SLA_BREACH trigger without escalation_sla_value raises ValidationError on 'escalation_sla_value'."""
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.SLA_BREACH,
            escalation_sla_value=None,  # missing
            escalation_sla_unit=SLATimeUnit.HOURS,
            escalate_to_reporting_level=1,
        )
        with pytest.raises(ValidationError) as exc_info:
            esc.clean()
        assert "escalation_sla_value" in exc_info.value.message_dict

    def test_sla_breach_missing_sla_unit_raises(self, approval_level):
        """SLA_BREACH trigger without escalation_sla_unit raises ValidationError on 'escalation_sla_value'."""
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.SLA_BREACH,
            escalation_sla_value=24,
            escalation_sla_unit=None,  # missing
            escalate_to_reporting_level=1,
        )
        with pytest.raises(ValidationError) as exc_info:
            esc.clean()
        assert "escalation_sla_value" in exc_info.value.message_dict

    def test_no_escalation_target_raises(self, approval_level):
        """An escalation without any target (user, role, or reporting level) raises ValidationError on 'escalate_to_user'."""
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.SLA_BREACH,
            escalation_sla_value=24,
            escalation_sla_unit=SLATimeUnit.HOURS,
            escalate_to_user=None,
            escalate_to_role=None,
            escalate_to_reporting_level=None,
        )
        with pytest.raises(ValidationError) as exc_info:
            esc.clean()
        assert "escalate_to_user" in exc_info.value.message_dict

    def test_valid_escalation_does_not_raise(self, approval_level):
        """A fully configured SLA_BREACH escalation with all required fields passes clean() without raising."""
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.SLA_BREACH,
            escalation_sla_value=24,
            escalation_sla_unit=SLATimeUnit.HOURS,
            escalate_to_reporting_level=1,
        )
        esc.clean()  # Should not raise

    def test_manual_trigger_without_sla_and_target_raises(self, approval_level):
        """MANUAL trigger with no escalation target raises ValidationError regardless of SLA fields."""
        # No target → should raise regardless of trigger type
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.MANUAL,
            escalate_to_user=None,
            escalate_to_role=None,
            escalate_to_reporting_level=None,
        )
        with pytest.raises(ValidationError):
            esc.clean()

    def test_manual_trigger_with_role_target_is_valid(self, approval_level):
        """MANUAL trigger with a role target is valid and passes clean() without raising."""
        esc = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=EscalationTrigger.MANUAL,
            escalate_to_role="supervisor",
        )
        esc.clean()  # Should not raise
