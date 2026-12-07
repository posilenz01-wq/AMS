"""
Tests for SSO authentication functionality.
"""

import json
import jwt
import uuid
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from django.conf import settings
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import User, Role, UserRoleAssignment
from apps.company.models import Company
from middleware.auth0_management import get_auth0_management_client

class SSOAuthenticationTestCase(TestCase):
    """
    Test case for SSO authentication functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            organization_id="org_123456789",
            is_active=True
        )
        
        # Create a Member role
        self.member_role = Role.objects.create(
            name="Member",
            company=self.company,
            role_type="member"
        )
        
        # Create a regular user
        self.regular_user = User.objects.create(
            email="regular@example.com",
            username="regular@example.com",
            first_name="Regular",
            last_name="User",
            auth0_user_id="auth0|123456789",
            company=self.company,
            is_active=True
        )
        
        # Assign Member role to regular user
        UserRoleAssignment.objects.create(
            user=self.regular_user,
            role=self.member_role
        )
        
        # Create an SSO user
        self.sso_user = User.objects.create(
            email="sso@example.com",
            username="sso@example.com",
            first_name="SSO",
            last_name="User",
            auth0_user_id="waad|Azure-NR-AD|3971e5b8-f9b8-4d26-a945-c3ab8668d0ac",
            company=self.company,
            is_active=True
        )
        
        # Assign Member role to SSO user
        UserRoleAssignment.objects.create(
            user=self.sso_user,
            role=self.member_role
        )
        
        # Set up API client
        self.client = APIClient()
    
    def create_token(self, user_id, email, org_id=None, is_sso=False):
        """
        Create a JWT token for testing.
        
        Args:
            user_id: The Auth0 user ID.
            email: The user's email.
            org_id: The organization ID.
            is_sso: Whether this is an SSO user.
            
        Returns:
            str: The JWT token.
        """
        # Set expiration time
        now = timezone.now()
        exp = now + timezone.timedelta(hours=1)
        
        # Create payload
        payload = {
            'sub': user_id,
            'email': email,
            'exp': int(exp.timestamp()),
            'iat': int(now.timestamp()),
            'name': f"{email.split('@')[0].title()} User",
        }
        
        if org_id:
            payload['org_id'] = org_id
        
        # Add SSO-specific claims if needed
        if is_sso:
            payload['given_name'] = email.split('@')[0].title()
            payload['family_name'] = "User"
        
        # Create token
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
        return token
    
    @patch('middleware.auth0.validate_jwt')
    def test_regular_user_authentication(self, mock_validate_jwt):
        """Test authentication for a regular user."""
        # Mock the validate_jwt function
        token = self.create_token(
            user_id=self.regular_user.auth0_user_id,
            email=self.regular_user.email,
            org_id=self.company.organization_id
        )
        
        # Set up the mock to return a payload
        mock_validate_jwt.return_value = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=['HS256'],
            options={'verify_exp': False}
        )
        
        # Make request to the Auth0 user endpoint with the correct URL
        response = self.client.get(
            '/api/v1/users/auth0/me/',
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )
        
        # Check response
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['user']['email'], self.regular_user.email)
        self.assertEqual(data['user']['id'], str(self.regular_user.id))
    
    @patch('middleware.auth0.validate_jwt')
    def test_existing_sso_user_authentication(self, mock_validate_jwt):
        """Test authentication for an existing SSO user."""
        # Mock the validate_jwt function
        token = self.create_token(
            user_id=self.sso_user.auth0_user_id,
            email=self.sso_user.email,
            org_id=self.company.organization_id,
            is_sso=True
        )
        
        # Set up the mock to return a payload
        mock_validate_jwt.return_value = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=['HS256'],
            options={'verify_exp': False}
        )
        
        # Make request to the Auth0 user endpoint with the correct URL
        response = self.client.get(
            '/api/v1/users/auth0/me/',
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )
        
        # Check response
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['user']['email'], self.sso_user.email)
        self.assertEqual(data['user']['id'], str(self.sso_user.id))
    
    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.get_user_by_id')
    def test_new_sso_user_authentication(self, mock_get_user_by_id, mock_validate_jwt):
        """Test authentication for a new SSO user."""
        # Create a new SSO user ID and email
        new_sso_user_id = "waad|Azure-NR-AD|" + str(uuid.uuid4())
        new_sso_email = "new-sso@example.com"
        
        # Mock the validate_jwt function
        token = self.create_token(
            user_id=new_sso_user_id,
            email=new_sso_email,
            org_id=self.company.organization_id,
            is_sso=True
        )
        
        # Set up the mock to return a payload
        mock_validate_jwt.return_value = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=['HS256'],
            options={'verify_exp': False}
        )
        
        # Mock the Auth0 Management API response
        mock_get_user_by_id.return_value = {
            'email': new_sso_email,
            'name': 'New SSO User',
            'given_name': 'New',
            'family_name': 'SSO User'
        }
        
        # Make request to the Auth0 user endpoint with the correct URL
        response = self.client.get(
            '/api/v1/users/auth0/me/',
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )
        
        # Check response
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['user']['email'], new_sso_email)
        
        # Verify that a new user was created
        self.assertTrue(User.objects.filter(email=new_sso_email).exists())
        new_user = User.objects.get(email=new_sso_email)
        self.assertEqual(new_user.auth0_user_id, new_sso_user_id)
        
        # Verify that the Member role was assigned
        self.assertTrue(UserRoleAssignment.objects.filter(
            user=new_user,
            role=self.member_role
        ).exists())