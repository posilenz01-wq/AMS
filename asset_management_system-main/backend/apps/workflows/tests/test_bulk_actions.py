"""
Pytest tests for bulk approval / rejection of approval tasks (VAMSG-1781) – no DB required (mock objects).

Covers:
- ApprovalActionService.bulk_approve_tasks / bulk_reject_tasks: one transaction per task, a failed
  task does not block the others, failure reasons, duplicate IDs
- ApprovalTaskBulkApproveSerializer / ApprovalTaskBulkRejectSerializer: ids, 25-task limit, required reason
- ApprovalTaskBulkApproveView / ApprovalTaskBulkRejectView: URLs, not one request-wide transaction,
  more than 25 tasks returns 400
- ApprovalTaskService.get_approval_tasks_for_user: users only see tasks they can act on
"""

import uuid
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.urls import resolve
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.workflows.api.serializers.approval_task_serializers import (
    BULK_ACTION_MAX_TASKS,
    ApprovalTaskBulkApproveSerializer,
    ApprovalTaskBulkRejectSerializer,
)
from apps.workflows.api.views.approval_tasks import ApprovalTaskBulkApproveView, ApprovalTaskBulkRejectView
from apps.workflows.services.approval_action_service import ApprovalActionService
from apps.workflows.services.approval_task_service import ApprovalTaskService

SERVICE = "apps.workflows.services.approval_action_service"
TASK_SERVICE = "apps.workflows.services.approval_task_service"

# (bulk service method, single-task method it runs for every task)
BULK_ACTIONS = [
    pytest.param("bulk_approve_tasks", "approve_task", id="approve"),
    pytest.param("bulk_reject_tasks", "reject_task", id="reject"),
]


# ── helpers ───────────────────────────────────────────────────────────────────

def run_bulk(bulk_method, single_method, task_ids, outcomes, transaction_ids=None, comments="Checked"):
    """
    Run a bulk action with the DB layer mocked out.

    outcomes: one entry per single-task call, in order: an exception to raise,
    or the transaction ID of the task that succeeded.
    Returns (result, single-task mock, transaction module mock, user).
    """
    user = MagicMock()
    outcomes = list(outcomes)

    def fake_single_action(task_id, **kwargs):
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return {
            "success": True,
            "message": "Done.",
            "task_id": task_id,
            "workflow_transaction_id": uuid.uuid4(),
            "transaction_id": outcome,
            "status": "in_progress",
            "status_display": "In Progress",
        }

    with patch(f"{SERVICE}.ApprovalTask") as task_model, \
            patch(f"{SERVICE}.transaction") as transaction_module, \
            patch.object(ApprovalActionService, single_method, side_effect=fake_single_action) as single_action:
        task_model.objects.filter.return_value.values_list.return_value = list((transaction_ids or {}).items())
        result = getattr(ApprovalActionService, bulk_method)(task_ids, user, comments=comments)
    return result, single_action, transaction_module, user


# ── bulk_approve_tasks / bulk_reject_tasks ────────────────────────────────────

@pytest.mark.parametrize("bulk_method, single_method", BULK_ACTIONS)
class TestBulkActions:

    def test_all_selected_tasks_succeed(self, bulk_method, single_method):
        first, second = uuid.uuid4(), uuid.uuid4()

        result, single_action, _, user = run_bulk(bulk_method, single_method, [first, second], ["WF1", "WF2"])

        assert (result["succeeded_count"], result["failed_count"]) == (2, 0)
        assert result["succeeded"] == [
            {"task_id": first, "transaction_id": "WF1", "status": "in_progress", "status_display": "In Progress"},
            {"task_id": second, "transaction_id": "WF2", "status": "in_progress", "status_display": "In Progress"},
        ]
        assert result["failed"] == []
        # The one comment / rejection reason is passed to every task
        assert [call.kwargs for call in single_action.call_args_list] == [
            {"task_id": task_id, "user": user, "comments": "Checked", "ip_address": None, "user_agent": None}
            for task_id in (first, second)
        ]

    def test_single_task(self, bulk_method, single_method):
        result, single_action, _, _ = run_bulk(bulk_method, single_method, [uuid.uuid4()], ["WF1"])

        single_action.assert_called_once()
        assert result["succeeded_count"] == 1

    def test_failed_task_does_not_block_the_others(self, bulk_method, single_method):
        """The 2nd task fails: the 1st and 3rd still succeed, the 2nd is reported with its reason."""
        first, second, third = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

        result, single_action, _, _ = run_bulk(
            bulk_method, single_method,
            [first, second, third],
            ["WF1", ValidationError("This task has already been completed."), "WF3"],
            transaction_ids={first: "WF1", second: "WF2", third: "WF3"},
        )

        assert single_action.call_count == 3
        assert [task["task_id"] for task in result["succeeded"]] == [first, third]
        assert result["failed"] == [{
            "task_id": second,
            "transaction_id": "WF2",
            "reason": "This task has already been completed.",
        }]
        assert (result["succeeded_count"], result["failed_count"]) == (2, 1)

    def test_each_task_runs_in_its_own_transaction(self, bulk_method, single_method):
        """One atomic block per task; only the failed task's block exits with the error (rolled back)."""
        _, _, transaction_module, _ = run_bulk(
            bulk_method, single_method,
            [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()],
            ["WF1", ValidationError("You do not have permission."), "WF3"],
        )

        assert transaction_module.atomic.call_count == 3
        exits = transaction_module.atomic.return_value.__exit__.call_args_list
        assert [call.args[0] for call in exits] == [None, ValidationError, None]

    def test_drf_error_detail_becomes_the_reason(self, bulk_method, single_method):
        """DRF validation errors (e.g. raised while the change is applied to the entity) become the reason."""
        result, _, _, _ = run_bulk(
            bulk_method, single_method,
            [uuid.uuid4()], [DRFValidationError({"name": ["Asset with this name already exists."]})],
        )

        assert result["failed"][0]["reason"] == "Asset with this name already exists."

    def test_unexpected_error_is_logged_and_reported_without_details(self, bulk_method, single_method):
        with patch(f"{SERVICE}.logger") as logger:
            result, _, _, _ = run_bulk(bulk_method, single_method, [uuid.uuid4()], [RuntimeError("connection reset")])

        assert result["failed"][0]["reason"] == "Unexpected error while processing this task."
        logger.exception.assert_called_once()

    def test_unknown_task_is_reported_without_transaction_id(self, bulk_method, single_method):
        task_id = uuid.uuid4()

        result, _, _, _ = run_bulk(bulk_method, single_method, [task_id], [ValidationError("Approval task not found.")])

        assert result["failed"] == [{"task_id": task_id, "transaction_id": None, "reason": "Approval task not found."}]

    def test_duplicate_ids_are_processed_once(self, bulk_method, single_method):
        task_id = uuid.uuid4()

        result, single_action, _, _ = run_bulk(bulk_method, single_method, [task_id, task_id], ["WF1"])

        single_action.assert_called_once()
        assert result["succeeded_count"] == 1


# ── serializers ───────────────────────────────────────────────────────────────

class TestApprovalTaskBulkApproveSerializer:

    def test_valid_payload(self):
        ids = [uuid.uuid4(), uuid.uuid4()]
        serializer = ApprovalTaskBulkApproveSerializer(data={"ids": [str(i) for i in ids], "comments": "OK"})
        assert serializer.is_valid(), serializer.errors
        assert serializer.validated_data["ids"] == ids
        assert serializer.validated_data["comments"] == "OK"

    def test_comments_are_optional(self):
        serializer = ApprovalTaskBulkApproveSerializer(data={"ids": [str(uuid.uuid4())]})
        assert serializer.is_valid(), serializer.errors

    def test_ids_are_required(self):
        serializer = ApprovalTaskBulkApproveSerializer(data={"comments": "OK"})
        assert not serializer.is_valid()
        assert "ids" in serializer.errors

    def test_empty_selection_is_rejected(self):
        serializer = ApprovalTaskBulkApproveSerializer(data={"ids": []})
        assert not serializer.is_valid()
        assert "ids" in serializer.errors

    def test_invalid_id_is_rejected(self):
        assert not ApprovalTaskBulkApproveSerializer(data={"ids": ["not-a-uuid"]}).is_valid()

    def test_selection_is_capped_at_25_tasks(self):
        """The cap is shared with the frontend (BULK_ACTION_MAX_TASKS in config/constants.ts)."""
        assert BULK_ACTION_MAX_TASKS == 25

    def test_selection_size_is_limited(self):
        too_many = [str(uuid.uuid4()) for _ in range(BULK_ACTION_MAX_TASKS + 1)]
        serializer = ApprovalTaskBulkApproveSerializer(data={"ids": too_many})
        assert not serializer.is_valid()
        assert serializer.errors["ids"] == ["You can select up to 25 tasks at a time."]
        assert ApprovalTaskBulkApproveSerializer(data={"ids": too_many[:BULK_ACTION_MAX_TASKS]}).is_valid()


class TestApprovalTaskBulkRejectSerializer:

    def test_rejection_reason_is_required(self):
        serializer = ApprovalTaskBulkRejectSerializer(data={"ids": [str(uuid.uuid4())]})
        assert not serializer.is_valid()
        assert serializer.errors["comments"] == ["Comments are required for rejection."]

    def test_blank_rejection_reason_is_rejected(self):
        serializer = ApprovalTaskBulkRejectSerializer(data={"ids": [str(uuid.uuid4())], "comments": "   "})
        assert not serializer.is_valid()
        assert serializer.errors["comments"] == ["Comments are required for rejection."]

    def test_valid_payload(self):
        serializer = ApprovalTaskBulkRejectSerializer(
            data={"ids": [str(uuid.uuid4())], "comments": " Duplicate request "}
        )
        assert serializer.is_valid(), serializer.errors
        assert serializer.validated_data["comments"] == "Duplicate request"

    def test_selection_rules_match_bulk_approve(self):
        too_many = [str(uuid.uuid4()) for _ in range(BULK_ACTION_MAX_TASKS + 1)]
        assert not ApprovalTaskBulkRejectSerializer(data={"ids": [], "comments": "No"}).is_valid()
        assert not ApprovalTaskBulkRejectSerializer(data={"ids": too_many, "comments": "No"}).is_valid()
        assert ApprovalTaskBulkRejectSerializer(
            data={"ids": too_many[:BULK_ACTION_MAX_TASKS], "comments": "No"}
        ).is_valid()


# ── views ─────────────────────────────────────────────────────────────────────

class TestBulkActionViews:

    @pytest.mark.parametrize("url, view_class", [
        ("/api/v1/workflows/approval-tasks/bulk-approve/", ApprovalTaskBulkApproveView),
        ("/api/v1/workflows/approval-tasks/bulk-reject/", ApprovalTaskBulkRejectView),
    ])
    def test_urls(self, url, view_class):
        assert resolve(url).func.view_class is view_class

    @pytest.mark.parametrize("view_class", [ApprovalTaskBulkApproveView, ApprovalTaskBulkRejectView])
    def test_view_is_not_one_request_wide_transaction(self, view_class):
        """@transaction.atomic on post() would roll back every task when one task fails."""
        assert not hasattr(view_class.post, "__wrapped__")

    @pytest.mark.parametrize("url, view_class, service_method", [
        ("/api/v1/workflows/approval-tasks/bulk-approve/", ApprovalTaskBulkApproveView, "bulk_approve_tasks"),
        ("/api/v1/workflows/approval-tasks/bulk-reject/", ApprovalTaskBulkRejectView, "bulk_reject_tasks"),
    ])
    def test_more_than_25_tasks_returns_400(self, url, view_class, service_method):
        """A request over the cap is refused up front: no task is approved / rejected."""
        too_many = [str(uuid.uuid4()) for _ in range(BULK_ACTION_MAX_TASKS + 1)]
        response, bulk_action = self._post(url, view_class, service_method, {"ids": too_many, "comments": "No"})

        assert response.status_code == 400
        assert response.data["ids"] == ["You can select up to 25 tasks at a time."]
        bulk_action.assert_not_called()

    @pytest.mark.parametrize("url, view_class, service_method", [
        ("/api/v1/workflows/approval-tasks/bulk-approve/", ApprovalTaskBulkApproveView, "bulk_approve_tasks"),
        ("/api/v1/workflows/approval-tasks/bulk-reject/", ApprovalTaskBulkRejectView, "bulk_reject_tasks"),
    ])
    def test_25_tasks_are_accepted(self, url, view_class, service_method):
        ids = [str(uuid.uuid4()) for _ in range(BULK_ACTION_MAX_TASKS)]
        response, bulk_action = self._post(url, view_class, service_method, {"ids": ids, "comments": "No"})

        assert response.status_code == 200
        bulk_action.assert_called_once()
        assert bulk_action.call_args.kwargs["task_ids"] == [uuid.UUID(i) for i in ids]

    @staticmethod
    def _post(url, view_class, service_method, payload):
        """POST to a bulk view with an authenticated user; the service layer (DB) is mocked out."""
        request = APIRequestFactory().post(url, payload, format="json")
        force_authenticate(request, user=MagicMock(is_authenticated=True))
        result = {"succeeded_count": 0, "failed_count": 0, "succeeded": [], "failed": []}
        with patch.object(ApprovalActionService, service_method, return_value=result) as bulk_action:
            response = view_class.as_view()(request)
        return response, bulk_action


# ── task visibility ───────────────────────────────────────────────────────────

class TestApprovalTaskVisibility:
    """Users only see the tasks they can act on (assignee, role holder, or Override task permission)."""

    def test_override_permission_sees_all_tasks(self):
        with patch(f"{TASK_SERVICE}.ApprovalTask") as task_model:
            ApprovalTaskService.get_approval_tasks_for_user(MagicMock(), role_ids=["role-1"], has_override_permission=True)
        task_model.objects.all.assert_called_once()
        task_model.objects.filter.assert_not_called()

    def test_without_override_only_own_and_role_tasks_are_visible(self):
        """An Admin / Approver role alone no longer shows other users' tasks."""
        user = MagicMock()
        with patch(f"{TASK_SERVICE}.ApprovalTask") as task_model:
            ApprovalTaskService.get_approval_tasks_for_user(user, role_ids=["role-1"], has_override_permission=False)
        task_model.objects.all.assert_not_called()
        task_model.objects.filter.assert_called_once_with(
            Q(assigned_to_user=user) | Q(assigned_to_role__in=["role-1"])
        )

    def test_status_filter_is_applied(self):
        user = MagicMock()
        with patch(f"{TASK_SERVICE}.ApprovalTask") as task_model:
            ApprovalTaskService.get_approval_tasks_for_user(user, status="pending", role_ids=None)
        task_model.objects.filter.assert_called_once_with(Q(assigned_to_user=user) & Q(status="pending"))

    def test_admin_and_approver_flags_are_no_longer_accepted(self):
        with pytest.raises(TypeError):
            ApprovalTaskService.get_approval_tasks_for_user(MagicMock(), has_admin_role=True)
