"""
VAMSG-1798: a new company gets only two system roles:
  - Admin: given to the first user (the admin created with the tenant).
  - Member: given to users who sign in through SSO.
Owner and User are no longer created. Invited users get the role selected in
the invite form; there is no default role, and the role is mandatory in the
backend too (single invite, direct creation, bulk upload, workflow approval).

Run with `--ds=settings.test` (tenant test database).
"""

from unittest.mock import patch

import pytest
from django.conf import settings

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test (TEST_TENANT_ID not defined) - run with --ds=settings.test",
        allow_module_level=True,
    )

import uuid  # noqa: E402

from django.core.exceptions import ValidationError  # noqa: E402

from apps.company.models import Company  # noqa: E402
from apps.multi_tenancy.testing import TEST_TENANT_ID, TenantTestCase  # noqa: E402
from apps.users.models import Permission, Role, RolePermission, User, UserRoleAssignment  # noqa: E402
from apps.users.serializers import Auth0UserInviteSerializer  # noqa: E402
from apps.users.services.invitation_service import complete_user_invitation  # noqa: E402
from apps.users.services.sso_service import SSOService  # noqa: E402
from apps.users.workflow_handlers import UserWorkflowHandler  # noqa: E402


class SystemRolesTestBase(TenantTestCase):

    def setUp(self):
        super().setUp()
        # Permissions must exist before the company, as on a real tenant
        # (create_system_roles copies them onto the new roles).
        self.view_asset, _ = Permission.objects.get_or_create(
            action="view", entity_type="asset", defaults={"name": "view_asset"})
        self.edit_asset, _ = Permission.objects.get_or_create(
            action="edit", entity_type="asset", defaults={"name": "edit_asset"})
        self.delete_asset, _ = Permission.objects.get_or_create(
            action="delete", entity_type="asset", defaults={"name": "delete_asset"})
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Roles Co", organization_id="org_roles")

    def system_roles(self):
        return Role.objects.filter(company=self.company, is_system_role=True)

    def add_legacy_roles(self):
        """Owner and User system roles, as created for companies before VAMSG-1798."""
        Role.objects.create(name="Owner", description="Full access to all system features and data",
                            company=self.company, is_system_role=True, role_type="owner")
        Role.objects.create(name="User", description="Standard user role with basic permissions",
                            company=self.company, is_system_role=True, role_type="member")

    def new_user(self, email):
        return User.objects.create(email=email, username=email, first_name="New", last_name="User",
                                   company=self.company, is_active=True)

    def role_names(self, user):
        return list(UserRoleAssignment.objects.filter(user=user).values_list("role__name", flat=True))


class CreateSystemRolesTests(SystemRolesTestBase):

    def test_new_company_gets_only_admin_and_member_roles(self):
        self.assertEqual(sorted(self.system_roles().values_list("name", flat=True)), ["Admin", "Member"])

    def test_owner_and_user_roles_are_not_created(self):
        roles = Role.objects.filter(company=self.company)
        self.assertFalse(roles.filter(name__in=["Owner", "User"]).exists())
        self.assertFalse(roles.filter(role_type="owner").exists())

    def test_role_types(self):
        types = dict(self.system_roles().values_list("name", "role_type"))
        self.assertEqual(types, {"Admin": "admin", "Member": "member"})

    def test_admin_role_gets_every_permission(self):
        admin = self.system_roles().get(name="Admin")
        granted = set(RolePermission.objects.filter(role=admin).values_list("permission_id", flat=True))
        self.assertEqual(granted, set(Permission.objects.values_list("id", flat=True)))

    def test_member_role_gets_view_permissions_and_asset_edit_only(self):
        member = self.system_roles().get(name="Member")
        granted = set(RolePermission.objects.filter(role=member).values_list("permission_id", flat=True))
        expected = set(Permission.objects.filter(action="view").values_list("id", flat=True)) | {self.edit_asset.id}
        self.assertEqual(granted, expected)
        self.assertNotIn(self.delete_asset.id, granted)

    def test_saving_an_existing_company_creates_no_roles(self):
        self.company.description = "updated"
        self.company.save()
        self.assertEqual(self.system_roles().count(), 2)


class SsoUserRoleTests(SystemRolesTestBase):

    def test_sso_user_gets_member_role(self):
        user = self.new_user("sso.new@example.com")

        self.assertTrue(SSOService.assign_member_role(user, self.company))

        self.assertEqual(self.role_names(user), ["Member"])

    def test_sso_user_gets_member_not_user_in_company_with_old_roles(self):
        self.add_legacy_roles()
        user = self.new_user("sso.legacy@example.com")

        self.assertTrue(SSOService.assign_member_role(user, self.company))

        self.assertEqual(self.role_names(user), ["Member"])

    def test_sso_assignment_is_not_duplicated(self):
        user = self.new_user("sso.twice@example.com")

        SSOService.assign_member_role(user, self.company)
        self.assertTrue(SSOService.assign_member_role(user, self.company))

        self.assertEqual(self.role_names(user), ["Member"])

    def test_no_role_is_assigned_when_member_role_is_missing(self):
        self.system_roles().filter(name="Member").delete()
        user = self.new_user("sso.norole@example.com")

        with self.assertLogs("apps", level="ERROR") as logs:
            self.assertFalse(SSOService.assign_member_role(user, self.company))

        self.assertEqual(self.role_names(user), [])
        self.assertTrue(any("Member role not found" in line for line in logs.output))

    def test_a_custom_role_named_member_is_never_used(self):
        self.system_roles().filter(name="Member").delete()
        Role.objects.create(name="member", company=self.company, is_system_role=False, role_type="custom")
        user = self.new_user("sso.custom@example.com")

        with self.assertLogs("apps", level="ERROR"):
            self.assertFalse(SSOService.assign_member_role(user, self.company))

        self.assertEqual(self.role_names(user), [])


class SsoUserCreationTests(SystemRolesTestBase):
    """SSOService.create_sso_user: first SSO login (Auth0 SSO on cloud, Authentik auto-provision on-prem)."""

    def create(self, email, org_id="org_roles"):
        return SSOService.create_sso_user(
            auth0_user_id=f"sso|{email}", email=email, first_name="Sso", last_name="User", org_id=org_id)

    def test_new_sso_user_gets_member_role(self):
        user = self.create("sso.first@example.com")

        self.assertEqual(str(user.company_id), str(self.company.id))
        self.assertEqual(self.role_names(user), ["Member"])

    def test_error_logged_when_member_role_cannot_be_assigned(self):
        self.system_roles().filter(name="Member").delete()

        with self.assertLogs("apps", level="ERROR") as logs:
            user = self.create("sso.nomember@example.com")

        self.assertEqual(self.role_names(user), [])
        self.assertTrue(any("was created without a role" in line for line in logs.output))

    def test_error_logged_when_company_is_not_found(self):
        with self.assertLogs("apps", level="ERROR") as logs:
            user = self.create("sso.nocompany@example.com", org_id="org_does_not_exist")

        self.assertIsNone(user.company)
        self.assertEqual(self.role_names(user), [])
        self.assertTrue(any("created without a company" in line for line in logs.output))


class InviteRoleRequiredTests(SystemRolesTestBase):
    """Auth0UserInviteSerializer is used by single invite, direct creation and bulk upload."""

    def data(self, **overrides):
        # has_app_access=False skips the org's invite/direct mode check, which is not under test here.
        return {"email": "new.user@example.com", "first_name": "New", "last_name": "User",
                "phone_number": "+919876543210", "has_app_access": False, **overrides}

    def role_errors(self, **overrides):
        serializer = Auth0UserInviteSerializer(data=self.data(**overrides))
        serializer.is_valid()
        return serializer.errors.get("role")

    def test_role_is_required(self):
        self.assertEqual(self.role_errors(), ["Role is required."])

    def test_null_role_is_rejected(self):  # blank bulk-upload cell
        self.assertEqual(self.role_errors(role=None), ["Role is required."])

    def test_blank_role_is_rejected(self):
        self.assertEqual(self.role_errors(role="  "), ["Role is required."])

    def test_unknown_role_is_rejected(self):
        self.assertEqual(self.role_errors(role=str(uuid.uuid4())), ["Invalid Role ID."])
        self.assertEqual(self.role_errors(role="not-a-uuid"), ["Invalid Role ID."])

    def test_inactive_role_is_rejected(self):
        role = Role.objects.create(name="Old Role", company=self.company, role_type="custom", is_active=False)
        self.assertEqual(self.role_errors(role=str(role.id)), ["The selected role is inactive."])

    def test_valid_role_is_accepted(self):
        member = self.system_roles().get(name="Member")
        serializer = Auth0UserInviteSerializer(data=self.data(role=str(member.id)))

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_bulk_upload_template_marks_role_as_required(self):
        self.assertTrue(User.get_bu_field_mappings()["role"].is_mandatory)

    def test_user_creation_without_role_is_refused(self):
        # Safety net for workflow approvals submitted before role was required.
        form_data = {"email": "old.request@example.com", "first_name": "Old", "last_name": "Request",
                     "company": str(self.company.id), "has_app_access": False}

        with self.assertRaisesMessage(ValidationError, "Role is required."):
            UserWorkflowHandler._create_user_entity(form_data, user=None)

        self.assertFalse(User.objects.filter(email="old.request@example.com").exists())

    def test_mode_mismatch_error_reaches_the_caller(self):
        # Regression: a local `_` variable used to shadow gettext in
        # _create_user_entity, turning this message into an UnboundLocalError.
        from apps.multi_tenancy.enums import UserCreationMode

        member = self.system_roles().get(name="Member")
        form_data = {"email": "mode@example.com", "first_name": "Mode", "last_name": "Check",
                     "company": str(self.company.id), "role": str(member.id), "password": "Secret123!"}

        with patch("apps.multi_tenancy.helper.get_user_creation_mode", return_value=UserCreationMode.INVITE):
            with self.assertRaisesMessage(ValidationError, "Direct user creation is not enabled"):
                UserWorkflowHandler._create_user_entity(form_data, user=None)


class InvitationRoleTests(SystemRolesTestBase):

    @patch("apps.users.services.invitation_service.provision_idp_account", return_value=True)
    def test_accepted_invitation_without_role_gets_no_default_role(self, mock_provision):
        user = self.new_user("invitee@example.com")

        _, error = complete_user_invitation(user, "TestPassword123!")

        self.assertIsNone(error)
        self.assertEqual(self.role_names(user), [])
        mock_provision.assert_called_once_with(user, "TestPassword123!")

    @patch("apps.users.services.invitation_service.provision_idp_account", return_value=True)
    def test_accepted_invitation_keeps_role_chosen_at_invite(self, mock_provision):
        admin = self.system_roles().get(name="Admin")
        user = self.new_user("invited.admin@example.com")
        UserRoleAssignment.objects.create(user=user, role=admin)

        complete_user_invitation(user, "TestPassword123!")

        self.assertEqual(self.role_names(user), ["Admin"])
