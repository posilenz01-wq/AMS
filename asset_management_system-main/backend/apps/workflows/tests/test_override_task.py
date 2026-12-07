"""
Pytest tests for the "Override task" feature (VAMSG-1605) – no DB required (mock objects).

Covers:
- get_all_entitlements: override only for workflow
- get_screens_permissions_for_user: override_workflow_scr screen code for the frontend
- has_override_task_permission: unauthenticated user, permission lookup
- ApprovalActionService._can_user_approve_task: assignee, role holder, override user, other user
- ApprovalActionService.reassign_task: validation, user / role reassignment, history record, notification
- ApprovalTaskReassignSerializer: exactly one of user / role, reason required
- HasWorkflowViewPermission: Override task works without View Workflow
- Reassignment only to users with the Override task permission
"""

import uuid
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError

from apps.core.enums import (
    PermissionAction,
    PermissionEntityType,
    get_all_entitlements,
)
from apps.users.services.user_service import get_screens_permissions_for_user
from apps.workflows.api.serializers.approval_task_serializers import ApprovalTaskReassignSerializer
from apps.workflows.enums import ApprovalMode
from apps.workflows.models_transaction import ApprovalStatus
from apps.workflows.permissions import HasWorkflowViewPermission, has_override_task_permission
from apps.workflows.services.approval_action_service import ApprovalActionService

SERVICE = "apps.workflows.services.approval_action_service"
OVERRIDE_USERS = "apps.workflows.services.approval_task_service.ApprovalTaskService.get_override_task_users"
ROLE_USERS = "apps.workflows.services.approval_task_service.ApprovalTaskService.get_role_users"


# ── helpers ───────────────────────────────────────────────────────────────────

def make_user(first_name="John", last_name="Doe", roles=()):
    user = MagicMock()
    user.id = uuid.uuid4()
    user.first_name = first_name
    user.last_name = last_name
    user.email = f"{first_name.lower()}@example.com"
    user.company_id = None
    user.is_authenticated = True
    user.has_role.side_effect = lambda role: role in roles
    return user


def make_task(assigned_to_user=None, assigned_to_role=None, status=ApprovalStatus.PENDING):
    task = MagicMock()
    task.id = uuid.uuid4()
    task.status = status
    task.assigned_to_user = assigned_to_user
    task.assigned_to_user_id = assigned_to_user.id if assigned_to_user else None
    task.assigned_to_role = assigned_to_role
    task.approval_level.level = 1
    task.approval_level.id = uuid.uuid4()
    task.approval_level.approval_mode = ApprovalMode.USER_ROLE if assigned_to_role else ApprovalMode.SPECIFIC_USER
    task.workflow_transaction.company_id = None
    return task


def make_role(name="Finance"):
    role = MagicMock()
    role.id = uuid.uuid4()
    role.name = name
    role.company_id = None
    return role


def role_members(*users):
    members = MagicMock()
    members.exists.return_value = bool(users)
    members.__iter__.return_value = iter(users)
    return members


def reassign(task, user, new_user=None, reason="Approver on leave", has_override=False,
             new_user_has_override=True, role=None, members=None, notify_error=None, role_found=True):
    """Run reassign_task with the DB layer mocked out; returns (result, history_create, notify)."""
    with patch(f"{SERVICE}.ApprovalTask") as task_model, \
            patch(f"{SERVICE}.User") as user_model, \
            patch(f"{SERVICE}.WorkflowTransactionHistory") as history_model, \
            patch(f"{SERVICE}.has_override_task_permission", return_value=has_override), \
            patch(OVERRIDE_USERS) as override_users, \
            patch(ROLE_USERS, return_value=members if members is not None else role_members()), \
            patch("apps.users.models.Role") as role_model, \
            patch("apps.notifications.services.NotificationService._notify_task_assignment",
                  side_effect=notify_error) as notify:
        override_users.return_value.filter.return_value.exists.return_value = new_user_has_override
        task_model.objects.get.return_value = task
        user_model.DoesNotExist = type("DoesNotExist", (Exception,), {})
        user_model.objects.get.return_value = new_user
        role_model.objects.filter.return_value.first.return_value = role if role_found else None
        # Call the undecorated function so no tenant DB transaction is needed
        func = ApprovalActionService.__dict__["reassign_task"].__func__
        func = getattr(func, "__wrapped__", func)
        result = func(
            ApprovalActionService, task.id, user, reason,
            assigned_to_user_id=new_user.id if new_user else None,
            assigned_to_role_id=role.id if role else None,
        )
        return result, history_model.objects.create, notify


# ── entitlements ──────────────────────────────────────────────────────────────

class TestOverrideEntitlement:

    def test_override_is_only_available_for_workflow(self):
        """The override action is offered for the workflow entity and nothing else."""
        override_entities = [entity for entity, action in get_all_entitlements() if action == PermissionAction.OVERRIDE]
        assert override_entities == [PermissionEntityType.WORKFLOW]

    def test_workflow_view_is_still_available(self):
        assert (PermissionEntityType.WORKFLOW, PermissionAction.VIEW) in get_all_entitlements()

    def test_screen_code_for_frontend(self):
        assert "override_workflow_scr" in get_screens_permissions_for_user([("override", "workflow")])

    def test_override_alone_opens_workflow_screens(self):
        """Override task without View Workflow still shows Approval Tasks / Workflow Transactions."""
        screens = get_screens_permissions_for_user([("override", "workflow")])
        assert "view_workflow_scr" in screens
        assert "workflow_mgmt_menu" in screens

    def test_view_workflow_alone_does_not_grant_override(self):
        assert "override_workflow_scr" not in get_screens_permissions_for_user([("view", "workflow")])


# ── has_override_task_permission ──────────────────────────────────────────────

class TestHasOverrideTaskPermission:

    def test_unauthenticated_user_has_no_permission(self):
        user = MagicMock(is_authenticated=False)
        assert has_override_task_permission(user) is False
        user.has_permission.assert_not_called()

    def test_checks_override_workflow_permission(self):
        user = MagicMock(is_authenticated=True)
        user.has_permission.return_value = True
        with patch("apps.workflows.permissions.get_current_company_id", return_value="company-1"):
            assert has_override_task_permission(user) is True
        user.has_permission.assert_called_once_with("company-1", "override", "workflow")


# ── HasWorkflowViewPermission ─────────────────────────────────────────────────

class TestHasWorkflowViewPermission:

    def test_override_user_without_view_workflow_is_allowed(self):
        request, view = MagicMock(), MagicMock()
        with patch("apps.workflows.permissions.has_override_task_permission", return_value=True), \
                patch("apps.core.permissions.role_permissions.HasEntityPermission.has_permission",
                      return_value=False) as view_check:
            assert HasWorkflowViewPermission().has_permission(request, view) is True
        view_check.assert_not_called()

    def test_without_override_falls_back_to_view_workflow(self):
        request, view = MagicMock(), MagicMock()
        with patch("apps.workflows.permissions.has_override_task_permission", return_value=False), \
                patch("apps.core.permissions.role_permissions.HasEntityPermission.has_permission",
                      return_value=False):
            assert HasWorkflowViewPermission().has_permission(request, view) is False


# ── _can_user_approve_task────────────────────────────────────────────────────

class TestCanUserApproveTask:

    def test_assigned_user_can_act(self):
        user = make_user()
        with patch(f"{SERVICE}.has_override_task_permission", return_value=False):
            assert ApprovalActionService._can_user_approve_task(make_task(assigned_to_user=user), user) is True

    def test_role_holder_can_act(self):
        user = make_user(roles=("role-1",))
        with patch(f"{SERVICE}.has_override_task_permission", return_value=False):
            assert ApprovalActionService._can_user_approve_task(make_task(assigned_to_role="role-1"), user) is True

    def test_override_user_can_act_on_any_task(self):
        task = make_task(assigned_to_user=make_user())
        with patch(f"{SERVICE}.has_override_task_permission", return_value=True):
            assert ApprovalActionService._can_user_approve_task(task, make_user("Mary")) is True

    def test_other_user_without_override_cannot_act(self):
        task = make_task(assigned_to_user=make_user())
        with patch(f"{SERVICE}.has_override_task_permission", return_value=False):
            assert ApprovalActionService._can_user_approve_task(task, make_user("Mary")) is False


# ── reassign_task ─────────────────────────────────────────────────────────────

class TestReassignUserTask:

    def test_override_user_reassigns_user_task(self):
        """An override user moves John's task to Mary and the change is recorded in history."""
        john, mary, admin = make_user("John"), make_user("Mary"), make_user("Admin")
        task = make_task(assigned_to_user=john)

        result, history_create, notify = reassign(task, admin, mary, has_override=True)

        assert task.assigned_to_user is mary
        assert task.assigned_to_role is None
        task.save.assert_called_once()
        assert result["assigned_to_user"] == mary.id

        history = history_create.call_args.kwargs
        assert history["action_type"] == "reassignment"
        assert history["user"] is admin
        assert history["comments"] == "Approver on leave"
        assert history["metadata"]["previous_assignee"] == {"type": "user", "id": str(john.id), "name": "John Doe"}
        assert history["metadata"]["new_assignee"] == {"type": "user", "id": str(mary.id), "name": "Mary Doe"}
        assert history["metadata"]["is_override"] is True
        notify.assert_called_once_with(task, mary)

    def test_assignee_reassigns_without_override(self):
        john, mary = make_user("John"), make_user("Mary")
        task = make_task(assigned_to_user=john)

        _, history_create, _ = reassign(task, john, mary, has_override=False)

        assert task.assigned_to_user is mary
        assert history_create.call_args.kwargs["metadata"]["is_override"] is False

    def test_user_task_cannot_go_to_a_role(self):
        task = make_task(assigned_to_user=make_user("John"))
        with pytest.raises(ValidationError):
            reassign(task, make_user("Admin"), role=make_role(), members=role_members(make_user("Mary")), has_override=True)
        task.save.assert_not_called()

    def test_reason_is_required(self):
        john = make_user("John")
        with pytest.raises(ValidationError):
            reassign(make_task(assigned_to_user=john), john, make_user("Mary"), reason="  ")

    def test_only_pending_tasks_can_be_reassigned(self):
        john = make_user("John")
        task = make_task(assigned_to_user=john, status=ApprovalStatus.APPROVED)
        with pytest.raises(ValidationError):
            reassign(task, john, make_user("Mary"))
        task.save.assert_not_called()

    def test_other_user_without_override_cannot_reassign(self):
        task = make_task(assigned_to_user=make_user("John"))
        with pytest.raises(ValidationError):
            reassign(task, make_user("Peter"), make_user("Mary"), has_override=False)
        task.save.assert_not_called()

    def test_cannot_reassign_to_current_assignee(self):
        john = make_user("John")
        task = make_task(assigned_to_user=john)
        with pytest.raises(ValidationError):
            reassign(task, make_user("Admin"), john, has_override=True)
        task.save.assert_not_called()

    def test_cannot_reassign_to_user_without_override(self):
        """Users without the Override task permission are not valid reassignment targets."""
        task = make_task(assigned_to_user=make_user("John"))
        with pytest.raises(ValidationError):
            reassign(task, make_user("Admin"), make_user("Kiran"), has_override=True, new_user_has_override=False)
        task.save.assert_not_called()

    def test_failed_notification_does_not_block_reassignment(self):
        mary = make_user("Mary")
        task = make_task(assigned_to_user=make_user("John"))
        result, _, _ = reassign(task, make_user("Admin"), mary, has_override=True, notify_error=RuntimeError("mail down"))
        assert result["success"] is True
        assert task.assigned_to_user is mary


class TestReassignRoleTask:

    def test_role_task_is_reassigned_to_a_role(self):
        """A role task moves to another role (stored as the role ID) and every member is notified."""
        finance_id, admin = str(uuid.uuid4()), make_user("Admin")
        task = make_task(assigned_to_role=finance_id)
        hr, priya, ravi = make_role("HR"), make_user("Priya"), make_user("Ravi")

        result, history_create, notify = reassign(task, admin, role=hr, members=role_members(priya, ravi), has_override=True)

        assert task.assigned_to_role == str(hr.id)
        assert task.assigned_to_user is None
        task.save.assert_called_once()
        assert result["assigned_to_role"] == str(hr.id)
        metadata = history_create.call_args.kwargs["metadata"]
        assert metadata["new_assignee"] == {"type": "role", "id": str(hr.id), "name": "HR"}
        assert metadata["previous_assignee"]["type"] == "role"
        assert [c.args for c in notify.call_args_list] == [(task, priya), (task, ravi)]

    def test_role_with_no_users_is_rejected(self):
        task = make_task(assigned_to_role=str(uuid.uuid4()))
        with pytest.raises(ValidationError, match="no users"):
            reassign(task, make_user("Admin"), role=make_role("Empty"), members=role_members(), has_override=True)
        task.save.assert_not_called()

    def test_unknown_role_is_rejected(self):
        task = make_task(assigned_to_role=str(uuid.uuid4()))
        with pytest.raises(ValidationError, match="not found"):
            reassign(task, make_user("Admin"), role=make_role(), role_found=False, has_override=True)
        task.save.assert_not_called()

    def test_cannot_reassign_to_current_role(self):
        hr = make_role("HR")
        task = make_task(assigned_to_role=str(hr.id))
        with pytest.raises(ValidationError):
            reassign(task, make_user("Admin"), role=hr, members=role_members(make_user("Priya")), has_override=True)
        task.save.assert_not_called()

    def test_cannot_reassign_to_current_role_stored_by_name(self):
        """Older tasks store the role name; the same-role check must still catch it."""
        hr = make_role("HR")
        task = make_task(assigned_to_role="HR")
        with pytest.raises(ValidationError, match="already assigned"):
            reassign(task, make_user("Admin"), role=hr, members=role_members(make_user("Priya")), has_override=True)
        task.save.assert_not_called()

    def test_role_task_cannot_go_to_a_user(self):
        task = make_task(assigned_to_role=str(uuid.uuid4()))
        with pytest.raises(ValidationError):
            reassign(task, make_user("Admin"), make_user("Mary"), has_override=True)
        task.save.assert_not_called()


# ── serializer ────────────────────────────────────────────────────────────────

class TestApprovalTaskReassignSerializer:

    def test_reason_is_required(self):
        serializer = ApprovalTaskReassignSerializer(data={"assigned_to_user": str(uuid.uuid4())})
        assert not serializer.is_valid()
        assert "reason" in serializer.errors

    def test_neither_user_nor_role_is_rejected(self):
        serializer = ApprovalTaskReassignSerializer(data={"reason": "On leave"})
        assert not serializer.is_valid()

    def test_both_user_and_role_is_rejected(self):
        serializer = ApprovalTaskReassignSerializer(
            data={"assigned_to_user": str(uuid.uuid4()), "assigned_to_role": str(uuid.uuid4()), "reason": "On leave"}
        )
        assert not serializer.is_valid()

    def test_valid_user_payload(self):
        user_id = uuid.uuid4()
        serializer = ApprovalTaskReassignSerializer(data={"assigned_to_user": str(user_id), "reason": " On leave "})
        assert serializer.is_valid(), serializer.errors
        assert serializer.validated_data["assigned_to_user"] == user_id
        assert serializer.validated_data["reason"] == "On leave"

    def test_valid_role_payload(self):
        role_id = uuid.uuid4()
        serializer = ApprovalTaskReassignSerializer(data={"assigned_to_role": str(role_id), "reason": "On leave"})
        assert serializer.is_valid(), serializer.errors
        assert serializer.validated_data["assigned_to_role"] == role_id
