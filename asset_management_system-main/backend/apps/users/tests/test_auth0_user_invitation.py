"""
Tests for Auth0 user invitation functionality.
"""

import json
import unittest
from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model

User = get_user_model()


class Auth0UserInvitationTests(APITestCase):
    """
    Test cases for Auth0 user invitation functionality.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a superadmin user for testing
        self.superadmin = User.objects.create_user(
            username='superadmin',
            email='superadmin@example.com',
            password='Password123!',
            is_staff=True,
            is_superuser=True
        )
        
        # Create a regular user for testing permission restrictions
        self.regular_user = User.objects.create_user(
            username='regular',
            email='regular@example.com',
            password='Password123!'
        )
        
        # URL for the invitation endpoint
        self.url = reverse('auth0-user-invite')
        
        # Valid invitation data
        self.valid_invitation_data = {
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'phone_number': '+919876543210',
            'company_id': '123e4567-e89b-12d3-a456-426614174000'
        }
        
        # Mock JWT token payload with org_id
        self.mock_jwt_payload = {
            'sub': 'auth0|123456789',
            'org_id': '123e4567-e89b-12d3-a456-426614174000'
        }
        
        # Mock Auth0 invitation response
        self.mock_invitation_response = {
            'id': 'inv_123456789',
            'invitation_url': 'https://auth0.com/invite/123456789',
            'invitee': {
                'email': 'newuser@example.com'
            },
            'inviter': {
                'name': 'superadmin@example.com'
            },
            'organization_id': '123e4567-e89b-12d3-a456-426614174000'
        }
    
    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.invite_user_to_org')
    def test_invite_user_with_company_id(self, mock_invite_user, mock_validate_jwt):
        """
        Test inviting a user with company_id in the request.
        """
        # Set up mocks
        mock_invite_user.return_value = self.mock_invitation_response
        
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(self.valid_invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], self.valid_invitation_data['email'])
        self.assertEqual(response.data['org_id'], self.valid_invitation_data['company_id'])
        self.assertIn('invitation_url', response.data)
        self.assertIn('message', response.data)
        
        # Check that the invite_user_to_org method was called with correct arguments
        mock_invite_user.assert_called_once_with(
            email=self.valid_invitation_data['email'],
            name=f"{self.valid_invitation_data['first_name']} {self.valid_invitation_data['last_name']}",
            org_id=self.valid_invitation_data['company_id'],
            inviter_email=self.superadmin.email,
            role_name='user'
        )
        
        # Validate that JWT validation was not called (since company_id was provided)
        mock_validate_jwt.assert_not_called()
    
    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.invite_user_to_org')
    def test_invite_user_with_token_org_id(self, mock_invite_user, mock_validate_jwt):
        """
        Test inviting a user with org_id from the JWT token.
        """
        # Set up mocks
        mock_invite_user.return_value = self.mock_invitation_response
        mock_validate_jwt.return_value = self.mock_jwt_payload
        
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Remove company_id from request data
        invitation_data = self.valid_invitation_data.copy()
        invitation_data.pop('company_id')
        
        # Add Authorization header with mock token
        self.client.credentials(HTTP_AUTHORIZATION='Bearer mock_token')
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], invitation_data['email'])
        self.assertEqual(response.data['org_id'], self.mock_jwt_payload['org_id'])
        self.assertIn('invitation_url', response.data)
        self.assertIn('message', response.data)
        
        # Check that the invite_user_to_org method was called with correct arguments
        mock_invite_user.assert_called_once_with(
            email=invitation_data['email'],
            name=f"{invitation_data['first_name']} {invitation_data['last_name']}",
            org_id=self.mock_jwt_payload['org_id'],
            inviter_email=self.superadmin.email,
            role_name='user'
        )
        
        # Validate that JWT validation was called
        mock_validate_jwt.assert_called_once_with('mock_token')
    
    @patch('middleware.auth0.validate_jwt')
    def test_invite_user_missing_org_id(self, mock_validate_jwt):
        """
        Test inviting a user without company_id and with a token missing org_id.
        """
        # Set up mocks
        mock_validate_jwt.return_value = {}  # Empty payload without org_id
        
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Remove company_id from request data
        invitation_data = self.valid_invitation_data.copy()
        invitation_data.pop('company_id')
        
        # Add Authorization header with mock token
        self.client.credentials(HTTP_AUTHORIZATION='Bearer mock_token')
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'org_id missing in token')
    
    def test_invite_user_no_auth_header(self):
        """
        Test inviting a user without company_id and without Authorization header.
        """
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Remove company_id from request data
        invitation_data = self.valid_invitation_data.copy()
        invitation_data.pop('company_id')
        
        # Send invitation request without Authorization header
        response = self.client.post(
            self.url,
            data=json.dumps(invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'Authorization token required')
    
    def test_invite_user_invalid_data(self):
        """
        Test inviting a user with invalid data.
        """
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Invalid data (missing required fields)
        invalid_data = {
            'email': 'invalid-email'  # Invalid email format
        }
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(invalid_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('first_name', response.data)
        self.assertIn('last_name', response.data)
    
    def test_invite_user_unauthorized(self):
        """
        Test that non-superadmin users cannot invite users.
        """
        # Authenticate as regular user
        self.client.force_authenticate(user=self.regular_user)
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(self.valid_invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    @patch('middleware.auth0_management.Auth0ManagementClient.invite_user_to_org')
    def test_invite_user_already_exists(self, mock_invite_user):
        """
        Test inviting a user that already exists.
        """
        # Set up mock to raise a 409 Conflict error
        mock_response = MagicMock()
        mock_response.status_code = 409
        mock_response.text = '{"error": "The user already exists"}'
        mock_invite_user.side_effect = Exception("409 Client Error: Conflict")
        
        # Authenticate as superadmin
        self.client.force_authenticate(user=self.superadmin)
        
        # Send invitation request
        response = self.client.post(
            self.url,
            data=json.dumps(self.valid_invitation_data),
            content_type='application/json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('error', response.data)
        self.assertIn('already exists', response.data['error'])