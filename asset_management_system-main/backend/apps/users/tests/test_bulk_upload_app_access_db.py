"""
VAMSG-1780 (DB-backed): user bulk upload with portal / non-portal rows, run
against the tenant test database so real saves (including
save(update_fields=...)) are exercised, not mocks.

Covers:
- Excel cell (Yes / No / blank) → parser → Auth0UserInviteSerializer →
  _bulk_create_users → rows in the DB, in invite and direct mode.
- Resend Invitation refusing profile-only users.
- Profile-only users left out of approval-task recipients, the reassign
  candidate list, and the audit-executor picker.

Run with --ds=settings.test (the pytest.ini default). IdP calls are never
made: the invite / provisioning Celery tasks are patched and only their
queued calls are asserted.
"""

from unittest.mock import patch

import pytest
from django.conf import settings
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test - run with --ds=settings.test",
        allow_module_level=True,
    )

from apps.bulk_uploads import tasks as bu_tasks  # noqa: E402
from apps.company.models import Company  # noqa: E402
from apps.core.company_context import company_context  # noqa: E402
from apps.core.enums import PermissionAction, PermissionEntityType  # noqa: E402
from apps.multi_tenancy.enums import UserCreationMode  # noqa: E402
from apps.multi_tenancy.testing import (  # noqa: E402
    TEST_TENANT_DB_ALIAS,
    TEST_TENANT_ID,
    TenantAPITestCase,
    TenantTestCase,
)
from apps.users.models import Permission, Role, RolePermission, User, UserRoleAssignment  # noqa: E402
from apps.users.serializers import Auth0UserInviteSerializer  # noqa: E402
from apps.users.tests.test_bulk_upload_app_access import excel_row, parse_filled_template  # noqa: E402
from apps.workflows.services.approval_task_service import ApprovalTaskService  # noqa: E402
from middleware.auth0_management import Auth0ManagementClient  # noqa: E402

MODE_PATH = "apps.multi_tenancy.helper.get_user_creation_mode"


def _local_only_idp_client():
    # _create_local_invite_user only touches the local DB; skip __init__,
    # which would set up the real Auth0 management API client.
    return Auth0ManagementClient.__new__(Auth0ManagementClient)


class BulkCreateUsersFromExcelTests(TenantTestCase):
    """The whole create path for an uploaded Users file, minus the IdP."""

    def setUp(self):
        super().setUp()
        self.company = Company.objects.create(
            id=TEST_TENANT_ID, name="Test Company", organization_id="org_test_1780"
        )
        self.role = Role.objects.create(name="Bulk Role", company=self.company)
        self.admin = User.objects.create_user(
            email="bulk.admin@example.com", password="x", first_name="Bulk", last_name="Admin"
        )

    def _upload(self, rows, mode):
        """Parse `rows` from a real template, validate, then create — like
        process_bulk_upload_task, with the role name already resolved to its id."""
        records = parse_filled_template(rows)
        for record in records:
            record["role"] = str(self.role.id)

        with company_context(str(self.company.id)), patch(MODE_PATH, return_value=mode):
            serializers = [Auth0UserInviteSerializer(data=record) for record in records]
            for serializer in serializers:
                self.assertTrue(serializer.is_valid(), serializer.errors)

            with patch.object(bu_tasks, "get_management_client", return_value=_local_only_idp_client()), \
                    patch("apps.users.tasks.send_user_invite_task") as invite_task, \
                    patch("apps.users.tasks.provision_bulk_user_task") as provision_task:
                with self.captureOnCommitCallbacks(using=TEST_TENANT_DB_ALIAS) as on_commit:
                    created, errors = bu_tasks._bulk_create_users(serializers, self.admin, self.company.id)
                    # Nothing may reach the IdP before the tenant rows commit.
                    invite_task.delay.assert_not_called()
                    provision_task.delay.assert_not_called()
                for callback in on_commit:  # the tenant transaction "commits"
                    callback()

        self.assertEqual(errors, [])
        self.assertEqual(created, len(rows))
        return invite_task, provision_task

    @staticmethod
    def _user(n):
        return User.objects.get(email=f"bulk.row{n}@example.com")

    def test_invite_mode_yes_no_blank(self):
        invite_task, provision_task = self._upload(
            [excel_row(1, "Yes"), excel_row(2, "No"), excel_row(3, None), excel_row(4, " no ")],
            UserCreationMode.INVITE.value,
        )

        for n in (2, 4):  # profile-only
            with self.subTest(row=n):
                user = self._user(n)
                self.assertFalse(user.has_app_access)
                self.assertTrue(user.is_active)  # still offered in "Assigned To" pickers
                self.assertIsNone(user.invite_status)
                self.assertIsNone(user.invitation_sent_at)
                self.assertEqual(user.password, "")  # no password stored

        for n in (1, 3):  # portal ("Yes" and blank)
            with self.subTest(row=n):
                user = self._user(n)
                self.assertTrue(user.has_app_access)
                self.assertFalse(user.is_active)
                self.assertEqual(user.invite_status, User.InviteStatus.PENDING_INVITE)
                self.assertIsNotNone(user.invitation_sent_at)

        for n in (1, 2, 3, 4):  # Position saved, blank Reporting Manager accepted, role assigned
            with self.subTest(row=n):
                user = self._user(n)
                self.assertEqual(user.position, "Tester")
                self.assertIsNone(user.reporting_manager_id)
                self.assertTrue(UserRoleAssignment.objects.filter(user=user, role=self.role).exists())

        invited = {call.kwargs["user_id"] for call in invite_task.delay.call_args_list}
        self.assertEqual(invited, {str(self._user(1).id), str(self._user(3).id)})
        provision_task.delay.assert_not_called()

    def test_direct_mode_ignores_password_on_no_rows(self):
        invite_task, provision_task = self._upload(
            [
                excel_row(1, "Yes", Password="Secret123!"),
                excel_row(2, "No", Password="Secret123!"),
            ],
            UserCreationMode.DIRECT.value,
        )

        portal, profile_only = self._user(1), self._user(2)
        self.assertTrue(portal.is_active)
        self.assertTrue(portal.check_password("Secret123!"))
        self.assertEqual(portal.invite_status, User.InviteStatus.INVITE_SENT)

        self.assertFalse(profile_only.has_app_access)
        self.assertTrue(profile_only.is_active)
        self.assertFalse(profile_only.check_password("Secret123!"))  # row password ignored
        self.assertEqual(profile_only.password, "")
        self.assertIsNone(profile_only.invitation_sent_at)

        provisioned = [call.kwargs["user_id"] for call in provision_task.delay.call_args_list]
        self.assertEqual(provisioned, [str(portal.id)])
        invite_task.delay.assert_not_called()


@patch("apps.users.views.ResendUserInvitationView.permission_classes", [AllowAny])
class ResendInvitationNonPortalTests(TenantAPITestCase):
    """POST /users/<id>/resend-invitation/ for a profile-only user."""

    def setUp(self):
        super().setUp()
        self.company = Company.objects.create(
            id=TEST_TENANT_ID, name="Test Company", organization_id="org_test_1780"
        )
        self.admin = User.objects.create_user(
            email="resend.admin@example.com", password="x", first_name="Resend", last_name="Admin"
        )

    def _resend(self, user):
        from apps.users.views import ResendUserInvitationView

        request = APIRequestFactory().post(f"/api/v1/users/{user.id}/resend-invitation/")
        force_authenticate(request, user=self.admin)
        with patch("apps.users.views.is_onprem", return_value=False), \
                patch("apps.users.views.get_auth0_management_client") as auth0_factory:
            auth0_factory.return_value.resend_invitation.return_value = {}
            response = ResendUserInvitationView.as_view()(request, user_id=user.id)
        return response, auth0_factory

    def test_profile_only_user_is_refused(self):
        # invitation_sent_at set, like profile-only users created before this fix.
        user = User.objects.create_user(
            email="np.legacy@example.com", password=None, first_name="Np", last_name="Legacy",
            has_app_access=False, is_active=True, invitation_sent_at=timezone.now(), company=self.company,
        )

        response, auth0_factory = self._resend(user)

        self.assertEqual(response.status_code, 400)
        self.assertIn("no application access", str(response.data))
        auth0_factory.assert_not_called()

    def test_portal_user_with_pending_invite_is_resent(self):
        user = User.objects.create_user(
            email="portal.pending@example.com", password=None, first_name="Portal", last_name="Pending",
            is_active=False, invitation_sent_at=timezone.now(), company=self.company,
        )

        response, auth0_factory = self._resend(user)

        self.assertEqual(response.status_code, 200)
        auth0_factory.return_value.resend_invitation.assert_called_once()


class ProfileOnlyUsersAreNotTaskActorsTests(TenantAPITestCase):
    """Profile-only users are active, but can't log in to act on a task."""

    def setUp(self):
        super().setUp()
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Test Company")
        self.portal = self._user("portal.actor@example.com", has_app_access=True)
        self.profile_only = self._user("np.actor@example.com", has_app_access=False)

    def _user(self, email, has_app_access):
        return User.objects.create_user(
            email=email, password=None, first_name="Actor", last_name="User",
            has_app_access=has_app_access, is_active=True, company=self.company,
        )

    def _role_for_both(self, **role_fields):
        role = Role.objects.create(company=self.company, **role_fields)
        for user in (self.portal, self.profile_only):
            UserRoleAssignment.objects.create(user=user, role=role)
        return role

    def test_role_task_recipients(self):
        role = self._role_for_both(name="Approvers")

        self.assertEqual(list(ApprovalTaskService.get_role_users(role.id)), [self.portal])
        self.assertEqual(list(ApprovalTaskService.get_role_users(role.name)), [self.portal])

    def test_reassign_candidates(self):
        # New companies no longer get an Owner system role (VAMSG-1798), but existing
        # tenants still have one and get_override_task_users() still honours it.
        self._role_for_both(name="Owner", is_system_role=True, role_type="owner")

        self.assertEqual(list(ApprovalTaskService.get_override_task_users()), [self.portal])

    def test_audit_executor_picker(self):
        from apps.schedule.views import ActivityViewSet

        role = self._role_for_both(name="Auditors")
        permission = Permission.objects.create(
            name="Execute Audit task (test)",
            action=PermissionAction.EXECUTE.value,
            entity_type=PermissionEntityType.AUDIT_TASK.value,
        )
        RolePermission.objects.create(role=role, permission=permission, company=self.company)

        request = APIRequestFactory().get("/api/v1/schedule/activities/executable_users/", {"dropdown": "true"})
        force_authenticate(request, user=self.portal)
        with patch.object(ActivityViewSet, "permission_classes", [AllowAny]), \
                company_context(str(self.company.id)):
            response = ActivityViewSet.as_view({"get": "executable_users"})(request)

        self.assertEqual(response.status_code, 200)
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        self.assertEqual([str(row["id"]) for row in rows], [str(self.portal.id)])
