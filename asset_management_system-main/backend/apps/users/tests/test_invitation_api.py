"""
Tests for the invitation API.
"""

import json
from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.company.models import Company
from apps.users.models import Role, UserRoleAssignment
from apps.users.services.invitation_service import generate_temporary_token

User = get_user_model()

class InvitationAPITestCase(TestCase):
    """
    Test case for the invitation API.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create company
        self.company = Company.objects.create(
            name="Test Company",
            description="Test Company Description",
            organization_id="test-org-id"
        )
        
        # Create member role
        self.member_role = Role.objects.create(
            name="Member",
            description="Member Role",
            company=self.company,
            role_type="member"
        )
        
        # Create user with invitation
        self.user = User.objects.create(
            email="test@example.com",
            username="test@example.com",
            first_name="Test",
            last_name="User",
            is_active=False,
            company=self.company,
            auth0_invitation_id="test_token",
            invitation_sent_at=timezone.now()
        )
        
        # Create expired invitation user
        expired_date = timezone.now() - timedelta(days=8)
        self.expired_user = User.objects.create(
            email="expired@example.com",
            username="expired@example.com",
            first_name="Expired",
            last_name="User",
            is_active=False,
            company=self.company,
            auth0_invitation_id="expired_token",
            invitation_sent_at=expired_date
        )
        
        # Create accepted invitation user
        self.accepted_user = User.objects.create(
            email="accepted@example.com",
            username="accepted@example.com",
            first_name="Accepted",
            last_name="User",
            is_active=True,
            company=self.company,
            auth0_invitation_id="accepted_token",
            invitation_sent_at=timezone.now(),
            invitation_accepted_at=timezone.now()
        )
        
        # Create API client
        self.client = APIClient()
    
    def test_validate_invitation_success(self):
        """
        Test successful invitation validation.
        """
        url = reverse('validate-invitation')  # This will now point to /api/auth0/validate-invitation/
        data = {
            'invitation': 'test_token',
            'organization': str(self.company.id)
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['userEmail'], 'test@example.com')
        self.assertEqual(response.data['orgName'], 'Test Company')
        self.assertIn('tempToken', response.data)
        self.assertEqual(response.data['expiresIn'], 900)
    
    def test_validate_invitation_expired(self):
        """
        Test expired invitation validation.
        """
        url = reverse('validate-invitation')  # This will now point to /api/auth0/validate-invitation/
        data = {
            'invitation': 'expired_token',
            'organization': str(self.company.id)
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Invitation has expired')
    
    def test_validate_invitation_already_used(self):
        """
        Test already used invitation validation.
        """
        url = reverse('validate-invitation')  # This will now point to /api/auth0/validate-invitation/
        data = {
            'invitation': 'accepted_token',
            'organization': str(self.company.id)
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Invitation has already been used')
    
    def test_validate_invitation_not_found(self):
        """
        Test not found invitation validation.
        """
        url = reverse('validate-invitation')  # This will now point to /api/auth0/validate-invitation/
        data = {
            'invitation': 'nonexistent_token',
            'organization': str(self.company.id)
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Invitation not found')
    
    def test_setup_password_success(self):
        """
        Test successful password setup.
        """
        # Generate temporary token
        temp_token = generate_temporary_token(self.user)
        
        url = reverse('setup-password')  # This will now point to /api/auth0/setup-password/
        data = {
            'password': 'TestPassword123!'
        }
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {temp_token}')
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['message'], 'Password setup successful')
        self.assertIn('accessToken', response.data)
        self.assertEqual(response.data['user']['email'], 'test@example.com')
        
        # Verify user is now active
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertIsNotNone(self.user.invitation_accepted_at)
        
        # Verify user has Member role
        has_member_role = UserRoleAssignment.objects.filter(
            user=self.user,
            role=self.member_role
        ).exists()
        self.assertTrue(has_member_role)
    
    def test_setup_password_invalid_token(self):
        """
        Test password setup with invalid token.
        """
        url = reverse('setup-password')  # This will now point to /api/auth0/setup-password/
        data = {
            'password': 'TestPassword123!'
        }
        
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid_token')
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Invalid or expired token')
    
    def test_setup_password_weak_password(self):
        """
        Test password setup with weak password.
        """
        # Generate temporary token
        temp_token = generate_temporary_token(self.user)
        
        url = reverse('setup-password')  # This will now point to /api/auth0/setup-password/
        data = {
            'password': 'weak'
        }
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {temp_token}')
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Invalid password format')
        self.assertIn('errors', response.data)
        self.assertIn('password', response.data['errors'])
        
        # Verify user is still inactive
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
        self.assertIsNone(self.user.invitation_accepted_at)
    
    def tearDown(self):
        """
        Clean up after tests.
        """
        # Clear cache
        cache.clear()