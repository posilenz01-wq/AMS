"""
VAMSG-1780: user bulk upload — portal / non-portal users, optional Reporting
Manager, and Position being saved.

Mock-based (SimpleTestCase, no DB access) so it runs without a tenant database.
The DB-backed counterpart is test_bulk_upload_app_access_db.py.
"""

import io
import os
import tempfile
import uuid
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase
from openpyxl import load_workbook
from rest_framework.exceptions import ValidationError

from apps.bulk_uploads import services as bu_services
from apps.bulk_uploads.enums import BUFieldType
from apps.multi_tenancy.enums import UserCreationMode
from apps.users.models import User
from apps.users.serializers import Auth0UserInviteSerializer


BASE_ROW = {
    "email": "bulk.user@example.com",
    "first_name": "Bulk",
    "last_name": "User",
    "phone_number": "+919876500001",
    # Role is mandatory for every row (VAMSG-1798); the Role lookup is mocked below.
    "role": str(uuid.uuid4()),
}


class UserBulkTemplateMappingTests(SimpleTestCase):
    """The Users create template gets an optional "Application Access" Yes/No column."""

    def _mappings(self):
        with patch(
            "apps.core.utils.model_mapper.BUModelFieldMapper.get_entity_cf_field_mapping",
            return_value={},
        ):
            return User.get_bu_field_mappings()

    def test_application_access_column_is_optional_yes_no(self):
        cfg = self._mappings()["has_app_access"]

        self.assertEqual(cfg.excel_header, "Application Access")
        self.assertEqual(cfg.field_type, BUFieldType.BOOLEAN)
        self.assertFalse(cfg.is_mandatory)

    def test_position_and_reporting_manager_columns_kept(self):
        mappings = self._mappings()

        self.assertIn("position", mappings)
        self.assertIn("reporting_manager", mappings)

    def test_application_access_not_in_update_template(self):
        self.assertIn("has_app_access", User.get_bu_update_field_exclusions())

    def test_application_access_documents_blank_means_yes(self):
        help_text = self._mappings()["has_app_access"].help_text

        self.assertIn("Blank = Yes", help_text)
        self.assertIn("No = profile only", help_text)


@patch("apps.users.serializers.User")
@patch("apps.core.company_context.get_current_company_id", return_value=None)
class InviteSerializerBulkRowTests(SimpleTestCase):
    """Auth0UserInviteSerializer validates every bulk-upload user row."""

    def _validate(self, mock_user, **overrides):
        mock_user.objects.filter.return_value.first.return_value = None  # email not taken
        mock_user.objects.filter.return_value.exists.return_value = False  # employee id not taken
        with patch("apps.users.serializers.Role") as mock_role:
            mock_role.objects.filter.return_value.first.return_value = MagicMock(is_active=True)  # role exists
            serializer = Auth0UserInviteSerializer(data={**BASE_ROW, **overrides})
            return serializer.is_valid(), serializer

    def test_blank_role_cell_is_rejected(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, role=None)

        self.assertFalse(valid)
        self.assertEqual(serializer.errors["role"], ["Role is required."])

    def test_missing_role_column_is_rejected(self, _company_id, mock_user):
        mock_user.objects.filter.return_value.first.return_value = None
        mock_user.objects.filter.return_value.exists.return_value = False
        row = {k: v for k, v in BASE_ROW.items() if k != "role"}
        serializer = Auth0UserInviteSerializer(data=row)

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors["role"], ["Role is required."])

    def test_blank_reporting_manager_is_accepted(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, reporting_manager=None)

        self.assertTrue(valid, serializer.errors)
        self.assertIsNone(serializer.validated_data["reporting_manager"])

    def test_position_is_kept(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, position="Tester")

        self.assertTrue(valid, serializer.errors)
        self.assertEqual(serializer.validated_data["position"], "Tester")

    def test_blank_position_is_accepted(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, position=None)

        self.assertTrue(valid, serializer.errors)

    def test_blank_application_access_means_portal_user(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, has_app_access=None)

        self.assertTrue(valid, serializer.errors)
        self.assertIs(serializer.validated_data["has_app_access"], True)

    def test_missing_application_access_means_portal_user(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user)

        self.assertTrue(valid, serializer.errors)
        self.assertIs(serializer.validated_data["has_app_access"], True)

    def test_application_access_no_is_kept(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, has_app_access=False)

        self.assertTrue(valid, serializer.errors)
        self.assertIs(serializer.validated_data["has_app_access"], False)

    def test_invalid_application_access_gets_a_clear_message(self, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, has_app_access="Maybe")

        self.assertFalse(valid)
        self.assertEqual(serializer.errors["has_app_access"], ["Application Access must be Yes or No."])

    @patch("apps.multi_tenancy.helper.get_user_creation_mode", return_value=UserCreationMode.DIRECT)
    def test_non_portal_row_needs_no_password_in_direct_mode(self, mode, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, has_app_access=False)

        self.assertTrue(valid, serializer.errors)
        mode.assert_not_called()  # validate() returns early: the org mode is irrelevant

    @patch("apps.multi_tenancy.helper.get_user_creation_mode", return_value=UserCreationMode.DIRECT)
    def test_portal_row_still_needs_password_in_direct_mode(self, _mode, _company_id, mock_user):
        valid, serializer = self._validate(mock_user, has_app_access=True)

        self.assertFalse(valid)
        self.assertIn("password", serializer.errors)


class BulkCreateUsersTests(SimpleTestCase):
    """_bulk_create_users creates portal and non-portal users from validated rows."""

    def _run(self, rows, mode=UserCreationMode.INVITE):
        from apps.bulk_uploads import tasks

        batch = [MagicMock(validated_data={**BASE_ROW, **row}) for row in rows]
        local_users = [MagicMock(is_active=False, invite_status=None) for _ in rows]
        idp_client = MagicMock()
        idp_client._create_local_invite_user.side_effect = [(u, True) for u in local_users]
        on_commit_callbacks = []
        mock_transaction = MagicMock()
        mock_transaction.on_commit.side_effect = lambda func, using=None: on_commit_callbacks.append(func)

        with patch.object(tasks, "Company") as mock_company, \
                patch.object(tasks, "get_management_client", return_value=idp_client), \
                patch.object(tasks, "transaction", mock_transaction), \
                patch.object(tasks, "get_current_tenant_db_alias", return_value="tenant_test"), \
                patch("apps.multi_tenancy.helper.get_user_creation_mode", return_value=mode), \
                patch("apps.users.tasks.send_user_invite_task") as invite_task, \
                patch("apps.users.tasks.provision_bulk_user_task") as provision_task:
            mock_company.objects.get.return_value.organization_id = "org_test"
            created, errors = tasks._bulk_create_users(batch, MagicMock(email="admin@example.com"), "company-1")
            for callback in on_commit_callbacks:
                callback()

        return created, errors, local_users, idp_client, invite_task, provision_task

    def test_non_portal_row_gets_no_login_and_no_invite(self):
        created, errors, (local_user,), _, invite_task, provision_task = self._run(
            [{"has_app_access": False}]
        )

        self.assertEqual((created, errors), (1, []))
        self.assertIs(local_user.has_app_access, False)
        self.assertIs(local_user.is_active, True)
        self.assertIsNone(local_user.invitation_sent_at)  # no invite was sent
        local_user.save.assert_called_once_with(
            update_fields=["has_app_access", "is_active", "invitation_sent_at"]
        )
        local_user.set_password.assert_not_called()
        invite_task.delay.assert_not_called()
        provision_task.delay.assert_not_called()

    def test_portal_row_is_still_invited(self):
        created, errors, (local_user,), _, invite_task, _ = self._run([{"has_app_access": True}])

        self.assertEqual((created, errors), (1, []))
        self.assertEqual(local_user.invite_status, User.InviteStatus.PENDING_INVITE)
        invite_task.delay.assert_called_once()
        self.assertEqual(invite_task.delay.call_args.kwargs["user_id"], str(local_user.id))

    def test_mixed_file_invites_only_portal_rows(self):
        created, errors, (portal, non_portal), _, invite_task, _ = self._run(
            [{"has_app_access": True}, {"has_app_access": False, "email": "np@example.com"}]
        )

        self.assertEqual((created, errors), (2, []))
        invite_task.delay.assert_called_once()
        self.assertEqual(invite_task.delay.call_args.kwargs["user_id"], str(portal.id))
        self.assertIs(non_portal.has_app_access, False)

    def test_non_portal_row_in_direct_mode_ignores_password(self):
        created, _, (local_user,), _, _, provision_task = self._run(
            [{"has_app_access": False, "password": "Secret123!"}], mode=UserCreationMode.DIRECT
        )

        self.assertEqual(created, 1)
        local_user.set_password.assert_not_called()
        provision_task.delay.assert_not_called()

    def test_position_and_blank_reporting_manager_are_passed_on(self):
        _, _, _, idp_client, _, _ = self._run([{"position": "Tester", "reporting_manager": None}])

        kwargs = idp_client._create_local_invite_user.call_args.kwargs
        self.assertEqual(kwargs["position"], "Tester")
        self.assertIsNone(kwargs["reporting_manager_id"])


class CreateLocalInviteUserPositionTests(SimpleTestCase):
    """_create_local_invite_user (shared by Auth0 and Authentik) saves Position."""

    def _defaults_for(self, **kwargs):
        from middleware.auth0_management import Auth0ManagementClient

        client = Auth0ManagementClient.__new__(Auth0ManagementClient)  # skip Auth0 setup in __init__
        mock_user_model = MagicMock()
        mock_user_model.objects.get_or_create.return_value = (MagicMock(), False)

        with patch("django.contrib.auth.get_user_model", return_value=mock_user_model):
            client._create_local_invite_user(
                email="bulk.user@example.com", first_name="Bulk", last_name="User", **kwargs
            )

        return mock_user_model.objects.get_or_create.call_args.kwargs["defaults"]

    def test_position_is_saved(self):
        self.assertEqual(self._defaults_for(position="Tester")["position"], "Tester")

    def test_blank_position_saved_as_empty_string(self):
        self.assertEqual(self._defaults_for(position=None)["position"], "")
        self.assertEqual(self._defaults_for()["position"], "")


# ── Template → Excel → parser → serializer (review: end-to-end parse test) ─────

CF_PATCH = "apps.core.utils.model_mapper.BUModelFieldMapper.get_entity_cf_field_mapping"
APP_ACCESS_HEADER = "Application Access"


def _template_bytes(update=False, password=False):
    """The real Users template, minus the DB-backed dropdown lists. The
    Password column depends on the org's user_creation_mode, so it is added
    only when asked for (as for a direct-creation org)."""
    from apps.bulk_uploads.enums import BulkFieldConfig

    generate = (
        bu_services.generate_bulk_update_template if update
        else bu_services.generate_bulk_upload_template
    )
    password_field = (
        [BulkFieldConfig(field_name="password", field_type=BUFieldType.TEXT, is_mandatory=True)]
        if password else []
    )
    with patch(CF_PATCH, return_value={}), \
            patch.object(bu_services, "_setup_dropdowns"), \
            patch.object(bu_services, "_user_password_field", return_value=password_field):
        return generate(User, "user").content


def _data_sheet(workbook):
    return next(ws for ws in workbook.worksheets if ws.title != bu_services.LISTS_SHEET_NAME)


def _header_cells(ws):
    return {cell.value: cell for cell in ws[1] if cell.value}


class UserTemplateDocumentationTests(SimpleTestCase):
    """The downloaded template itself explains Yes / No / blank."""

    def test_create_template_header_note_explains_blank_means_yes(self):
        ws = _data_sheet(load_workbook(io.BytesIO(_template_bytes())))
        note = _header_cells(ws)[APP_ACCESS_HEADER].comment

        self.assertIsNotNone(note)
        self.assertIn("Blank = Yes", note.text)

    def test_create_template_cell_dropdown_shows_the_same_prompt(self):
        ws = _data_sheet(load_workbook(io.BytesIO(_template_bytes())))
        column = _header_cells(ws)[APP_ACCESS_HEADER].column_letter

        validation = next(
            dv for dv in ws.data_validations.dataValidation
            if str(dv.sqref).startswith(f"{column}2:")
        )
        self.assertEqual(validation.formula1, '"Yes,No"')
        self.assertTrue(validation.showInputMessage)
        self.assertEqual(validation.promptTitle, APP_ACCESS_HEADER)
        self.assertIn("Blank = Yes", validation.prompt)

    def test_update_template_has_no_application_access_column(self):
        ws = _data_sheet(load_workbook(io.BytesIO(_template_bytes(update=True))))

        self.assertNotIn(APP_ACCESS_HEADER, _header_cells(ws))


def parse_filled_template(rows):
    """Fill the real create template with `rows` (header → cell value), save
    it as .xlsx and run it through the bulk-upload parser."""
    from apps.bulk_uploads import tasks

    with_password = any("Password" in row for row in rows)
    workbook = load_workbook(io.BytesIO(_template_bytes(password=with_password)))
    ws = _data_sheet(workbook)
    headers = [cell.value for cell in ws[1]]
    for row in rows:
        ws.append([row.get(header) for header in headers])
    workbook.active = workbook.worksheets.index(ws)

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "users.xlsx")
        workbook.save(path)
        with patch(CF_PATCH, return_value={}):
            return tasks._new_parse_local_file(path, User, expected_template="create")


def excel_row(n, app_access, **extra):
    return {
        "First Name": "Bulk",
        "Last Name": f"Row{n}",
        "Email Address": f"bulk.row{n}@example.com",
        "Phone Number": f"+91987650{n:04d}",
        "Position": "Tester",
        "Employee Id": f"BU-{n}",
        APP_ACCESS_HEADER: app_access,
        **extra,
    }


@patch("apps.users.serializers.Role")
@patch("apps.users.serializers.User")
@patch("apps.core.company_context.get_current_company_id", return_value=None)
class ApplicationAccessExcelToSerializerTests(SimpleTestCase):
    """Excel cell → _new_parse_local_file's BOOLEAN coercion → Auth0UserInviteSerializer."""

    def _validated(self, mock_user, mock_role, cells):
        mock_user.objects.filter.return_value.first.return_value = None
        mock_user.objects.filter.return_value.exists.return_value = False
        mock_role.objects.filter.return_value.exists.return_value = True
        # Role is resolved from name to id before validation in the real task.
        role = str(uuid.uuid4())
        records = parse_filled_template(
            [excel_row(n, cell, Role=role) for n, cell in enumerate(cells, 1)]
        )
        self.assertEqual(len(records), len(cells))
        return [Auth0UserInviteSerializer(data=record) for record in records]

    def test_yes_no_and_blank_cells(self, _company_id, mock_user, mock_role):
        cells = ["Yes", "No", None, "  yes ", "NO", "   "]
        expected = [True, False, True, True, False, True]

        for cell, want, serializer in zip(cells, expected, self._validated(mock_user, mock_role, cells)):
            with self.subTest(cell=cell):
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertIs(serializer.validated_data["has_app_access"], want)
                self.assertEqual(serializer.validated_data["position"], "Tester")
                self.assertIsNone(serializer.validated_data["reporting_manager"])

    def test_other_values_fail_with_a_row_level_message(self, _company_id, mock_user, mock_role):
        cells = ["Maybe", "Y es", "N/A"]

        for cell, serializer in zip(cells, self._validated(mock_user, mock_role, cells)):
            with self.subTest(cell=cell):
                self.assertFalse(serializer.is_valid())
                self.assertEqual(
                    serializer.errors["has_app_access"], ["Application Access must be Yes or No."]
                )


class ResendInvitationGuardTests(SimpleTestCase):
    """A profile-only user must never be sent an IdP invitation (it would give them a login)."""

    def _post(self, user):
        from apps.users import views

        with patch.object(views, "get_object_or_404", return_value=user), \
                patch.object(views, "is_onprem", return_value=False), \
                patch.object(views, "get_auth0_management_client") as auth0_factory:
            try:
                return views.ResendUserInvitationView().post(MagicMock(), user_id="user-1"), auth0_factory
            except ValidationError as exc:
                return exc, auth0_factory

    def test_non_portal_user_is_rejected_before_any_auth0_call(self):
        # invitation_sent_at set, as on non-portal users created before this fix.
        user = MagicMock(has_app_access=False, invitation_sent_at="2026-11-01", invitation_accepted_at=None)

        result, auth0_factory = self._post(user)

        self.assertIsInstance(result, ValidationError)
        self.assertIn("no application access", str(result.detail))
        auth0_factory.assert_not_called()

    def test_portal_user_with_pending_invite_still_reaches_auth0(self):
        user = MagicMock(has_app_access=True, invitation_sent_at="2026-11-01", invitation_accepted_at=None)

        result, auth0_factory = self._post(user)

        auth0_factory.return_value.resend_invitation.assert_called_once_with(user)
        self.assertEqual(result.status_code, 200)
