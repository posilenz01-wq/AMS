"""
Tests for the admin-triggered password reset (ResetUserPasswordView) and the
ResendUserInvitationView on-prem guard / NameError regression fix.
"""

from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.company.models import Company
from apps.users.models import User


class ResetUserPasswordAPITestCase(TestCase):
    """Test cases for POST /users/<id>/reset-password/."""

    def setUp(self):
        self.company = Company.objects.create(
            name="Test Company",
            organization_id="org_test123",
        )

        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="User",
            company=self.company,
            is_active=True,
        )

        # Direct-creation user: has a password-based IdP account, never invited.
        self.direct_user = User.objects.create_user(
            email="direct@example.com",
            password="OldPassword123!",
            first_name="Direct",
            last_name="User",
            company=self.company,
            is_active=True,
            auth0_user_id="auth0|direct123",
        )

        # Invite-mode user who already accepted their invitation.
        self.registered_invite_user = User.objects.create_user(
            email="registered@example.com",
            password="OldPassword123!",
            first_name="Registered",
            last_name="User",
            company=self.company,
            is_active=True,
            auth0_user_id="auth0|registered123",
            invitation_sent_at=timezone.now(),
            invitation_accepted_at=timezone.now(),
        )

        # Invite-mode user with a pending invitation (no password yet).
        self.pending_user = User.objects.create_user(
            email="pending@example.com",
            first_name="Pending",
            last_name="User",
            company=self.company,
            is_active=False,
            invitation_sent_at=timezone.now(),
        )

        # User with no IdP account at all (e.g. has_app_access=False profile).
        self.no_idp_user = User.objects.create_user(
            email="noidp@example.com",
            first_name="NoIdp",
            last_name="User",
            company=self.company,
            is_active=True,
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def _url(self, user):
        return reverse('user-reset-password', kwargs={'user_id': user.id})

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_direct_creation_user(self, mock_get_client, mock_is_onprem):
        mock_is_onprem.return_value = False
        mock_idp_client = MagicMock()
        mock_get_client.return_value = mock_idp_client

        response = self.client.post(self._url(self.direct_user))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], self.direct_user.email)
        self.assertEqual(response.data['organization'], self.company.name)
        new_password = response.data['password']
        self.assertTrue(new_password)
        self.assertNotEqual(new_password, "OldPassword123!")

        mock_idp_client.reset_password.assert_called_once_with(
            "auth0|direct123", new_password
        )

        self.direct_user.refresh_from_db()
        self.assertTrue(self.direct_user.check_password(new_password))

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_registered_invite_user(self, mock_get_client, mock_is_onprem):
        """An invite-mode user who already accepted their invite can also be reset."""
        mock_is_onprem.return_value = False
        mock_idp_client = MagicMock()
        mock_get_client.return_value = mock_idp_client

        response = self.client.post(self._url(self.registered_invite_user))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_idp_client.reset_password.assert_called_once()

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_pending_invite_rejected(self, mock_get_client, mock_is_onprem):
        mock_is_onprem.return_value = False

        response = self.client.post(self._url(self.pending_user))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        mock_get_client.return_value.reset_password.assert_not_called()

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_no_idp_account_rejected(self, mock_get_client, mock_is_onprem):
        mock_is_onprem.return_value = False

        response = self.client.post(self._url(self.no_idp_user))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        mock_get_client.return_value.reset_password.assert_not_called()

    @patch('apps.users.views.resolve_idp_pk')
    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_onprem_uses_idp_reference(
        self, mock_get_client, mock_is_onprem, mock_resolve_idp_pk
    ):
        """On-prem must reset via the Authentik integer pk, not the uuid subject."""
        mock_is_onprem.return_value = True
        mock_resolve_idp_pk.return_value = 42
        mock_idp_client = MagicMock()
        mock_get_client.return_value = mock_idp_client

        response = self.client.post(self._url(self.direct_user))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        called_id = mock_idp_client.reset_password.call_args[0][0]
        self.assertEqual(called_id, 42)

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_management_client')
    def test_reset_password_idp_failure_leaves_local_password_unchanged(
        self, mock_get_client, mock_is_onprem
    ):
        mock_is_onprem.return_value = False
        mock_idp_client = MagicMock()
        mock_idp_client.reset_password.side_effect = Exception("IdP unreachable")
        mock_get_client.return_value = mock_idp_client

        response = self.client.post(self._url(self.direct_user))

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

        self.direct_user.refresh_from_db()
        self.assertTrue(self.direct_user.check_password("OldPassword123!"))

    def test_reset_password_unauthenticated(self):
        anon_client = APIClient()
        response = anon_client.post(self._url(self.direct_user))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ResendInvitationRegressionTestCase(TestCase):
    """
    Regression coverage for ResendUserInvitationView, which previously called
    get_auth0_management_client() without importing it (a live NameError on
    every invocation), and now also guards against being called on-prem
    (Authentik has no invitation flow).
    """

    def setUp(self):
        self.company = Company.objects.create(
            name="Test Company",
            organization_id="org_test123",
        )
        self.admin = User.objects.create_user(
            email="admin2@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="User",
            company=self.company,
            is_active=True,
        )
        self.pending_user = User.objects.create_user(
            email="pending2@example.com",
            first_name="Pending",
            last_name="User",
            company=self.company,
            is_active=False,
            invitation_sent_at=timezone.now(),
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def _url(self, user):
        return reverse('user-resend-invitation', kwargs={'user_id': user.id})

    @patch('apps.users.views.is_onprem')
    @patch('apps.users.views.get_auth0_management_client')
    def test_resend_invitation_succeeds_on_cloud(self, mock_get_auth0_client, mock_is_onprem):
        mock_is_onprem.return_value = False
        mock_auth0_client = MagicMock()
        mock_auth0_client.resend_invitation.return_value = {
            'invitation_url': 'https://auth0.com/invite/abc',
            'local_user_id': str(self.pending_user.id),
        }
        mock_get_auth0_client.return_value = mock_auth0_client

        response = self.client.post(self._url(self.pending_user))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_auth0_client.resend_invitation.assert_called_once()

    @patch('apps.users.views.is_onprem')
    def test_resend_invitation_blocked_onprem(self, mock_is_onprem):
        mock_is_onprem.return_value = True

        response = self.client.post(self._url(self.pending_user))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
