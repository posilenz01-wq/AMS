"""
API view tests for RoleStatusVisibilityView.destroy (VAMSG-1776).

DELETE /api/v1/users/roles/<role_id>/statuses/<status_id>/ used to return 500
(NameError: company_id) on every call and never removed the status.
"""

import uuid
from unittest.mock import patch

import pytest
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.master.models import AssetStatus
from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.testing import TEST_TENANT_DB_ALIAS, TEST_TENANT_ID
from apps.users.models import Role, RoleStatusVisibility
from apps.users.role_views import RoleStatusVisibilityView

LAST_STATUS_MESSAGE = "Cannot remove the last visible status. At least one status must be visible."


@pytest.fixture(autouse=True)
def _active_test_tenant():
    """Re-activate the test tenant: other test modules' teardown (clear_current_company_id)
    also drops the session-wide tenant id, which would break DB routing here."""
    with tenant_context(TEST_TENANT_ID):
        yield


@pytest.fixture
def company_ctx(db):
    from apps.company.models import Company

    # Not using set/clear_current_company_id: clearing also drops the
    # session-wide test tenant id, breaking every later test's DB routing.
    return Company.objects.get_or_create(
        id=TEST_TENANT_ID, defaults={"name": "Test Company"}
    )[0]


@pytest.fixture
def role(company_ctx):
    return Role.objects.create(company=company_ctx, name="Test-1776")


@pytest.fixture
def active_status(company_ctx):
    return AssetStatus.objects.create(company=company_ctx, name="Active")


@pytest.fixture
def in_repair_status(company_ctx):
    return AssetStatus.objects.create(company=company_ctx, name="In Repair")


def _make_visible(role, asset_status):
    return RoleStatusVisibility.objects.create(role=role, status=asset_status, company=role.company)


def _remove_status(user, role_id, status_id):
    """Call RoleStatusVisibilityView.destroy directly, bypassing RBAC (not under test here)."""
    request = APIRequestFactory().delete(f"/api/v1/users/roles/{role_id}/statuses/{status_id}/")
    force_authenticate(request, user=user)
    view = RoleStatusVisibilityView.as_view({"delete": "destroy"})
    with patch.object(RoleStatusVisibilityView, "permission_classes", []):
        return view(request, role_id=str(role_id), status_id=str(status_id))


@pytest.mark.django_db(databases=["default", TEST_TENANT_DB_ALIAS])
class TestRoleStatusVisibilityDestroy:
    """VAMSG-1776: removing a visible status from a role always returned 500."""

    def test_remove_one_of_several_statuses_returns_204(
        self, admin_user, role, active_status, in_repair_status
    ):
        _make_visible(role, active_status)
        _make_visible(role, in_repair_status)

        response = _remove_status(admin_user, role.id, active_status.id)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not response.data
        remaining = RoleStatusVisibility.objects.filter(role=role)
        assert list(remaining.values_list("status_id", flat=True)) == [in_repair_status.id]

    def test_remove_last_status_returns_400_and_keeps_it(self, admin_user, role, active_status):
        _make_visible(role, active_status)

        response = _remove_status(admin_user, role.id, active_status.id)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert str(response.data["detail"]) == LAST_STATUS_MESSAGE
        assert RoleStatusVisibility.objects.filter(role=role, status=active_status).exists()

    def test_removal_is_logged_with_audit_fields(
        self, admin_user, company_ctx, role, active_status, in_repair_status
    ):
        _make_visible(role, active_status)
        _make_visible(role, in_repair_status)

        with patch("apps.users.role_views.logger") as mock_logger:
            response = _remove_status(admin_user, role.id, active_status.id)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        mock_logger.info.assert_called_once()
        args, kwargs = mock_logger.info.call_args
        assert args[0] == "Status removed from role: Test-1776"
        assert kwargs["extra"] == {
            "role_id": str(role.id),
            "company_id": str(company_ctx.id),
            "status_id": str(active_status.id),
            "removed_by": admin_user.email,
            "action": "role_status_remove",
        }

    def test_unknown_role_returns_404(self, admin_user, role, active_status, in_repair_status):
        _make_visible(role, active_status)
        _make_visible(role, in_repair_status)

        response = _remove_status(admin_user, uuid.uuid4(), active_status.id)

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert RoleStatusVisibility.objects.filter(role=role).count() == 2

    def test_status_not_assigned_to_role_returns_404(
        self, admin_user, role, active_status, in_repair_status
    ):
        _make_visible(role, active_status)

        response = _remove_status(admin_user, role.id, in_repair_status.id)

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert RoleStatusVisibility.objects.filter(role=role).count() == 1
