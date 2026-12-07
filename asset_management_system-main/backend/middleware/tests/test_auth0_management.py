"""
Tests for Auth0 Management API client.
"""

import unittest
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.core.cache import cache
from middleware.auth0_management import Auth0ManagementClient


class Auth0ManagementClientTests(TestCase):
    """
    Test cases for Auth0ManagementClient.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Clear cache before each test
        cache.clear()
        
        # Create Auth0ManagementClient instance
        self.client = Auth0ManagementClient()
        
        # Set required attributes
        self.client.domain = 'test-domain.auth0.com'
        self.client.client_id = 'test-client-id'
        self.client.client_secret = 'test-client-secret'
        self.client.audience = f'https://{self.client.domain}/api/v2/'
        
        # Test user data
        self.test_email = 'test@example.com'
        self.test_password = 'Password123!'
        self.test_name = 'Test User'
        self.test_company_id = '123e4567-e89b-12d3-a456-426614174000'
        self.test_user_id = 'auth0|123456789'
        self.test_role_id = 'rol_123456789'
        self.test_role_name = 'user'
        self.test_connection_id = 'con_123456789'
        
        # Mock responses
        self.mock_token_response = {
            'access_token': 'test-access-token',
            'expires_in': 86400
        }
        
        self.mock_user_response = {
            'user_id': self.test_user_id,
            'email': self.test_email,
            'name': self.test_name
        }
        
        self.mock_roles_response = [
            {
                'id': self.test_role_id,
                'name': self.test_role_name
            }
        ]
        
        self.mock_connections_response = [
            {
                'id': self.test_connection_id,
                'name': 'Username-Password-Authentication'
            }
        ]
        
        self.mock_invitation_response = {
            'id': 'inv_123456789',
            'invitation_url': 'https://auth0.com/invite/123456789',
            'invitee': {
                'email': self.test_email
            },
            'inviter': {
                'name': 'admin@example.com'
            },
            'organization_id': self.test_company_id
        }
    
    @patch('requests.post')
    def test_get_token(self, mock_post):
        """
        Test getting an access token.
        """
        # Set up mock
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_token_response
        mock_post.return_value = mock_response
        
        # Call method
        token = self.client.get_token()
        
        # Check result
        self.assertEqual(token, self.mock_token_response['access_token'])
        
        # Check that the token was cached
        cached_token = cache.get(self.client.TOKEN_CACHE_KEY)
        self.assertEqual(cached_token, self.mock_token_response['access_token'])
        
        # Check that the request was made with the correct parameters
        mock_post.assert_called_once_with(
            f'https://{self.client.domain}/oauth/token',
            json={
                'client_id': self.client.client_id,
                'client_secret': self.client.client_secret,
                'audience': self.client.audience,
                'grant_type': 'client_credentials'
            },
            headers={'Content-Type': 'application/json'}
        )
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.post')
    def test_create_user(self, mock_post, mock_get_token):
        """
        Test creating a user.
        """
        # Set up mocks
        mock_get_token.return_value = self.mock_token_response['access_token']
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_user_response
        mock_post.return_value = mock_response
        
        # Call method
        user = self.client.create_user(
            self.test_email,
            self.test_password,
            self.test_name,
            self.test_company_id
        )
        
        # Check result
        self.assertEqual(user, self.mock_user_response)
        
        # Check that the request was made with the correct parameters
        mock_post.assert_called_once_with(
            f'{self.client.audience}users',
            json={
                'email': self.test_email,
                'password': self.test_password,
                'name': self.test_name,
                'connection': 'Username-Password-Authentication',
                'app_metadata': {
                    'company_id': self.test_company_id
                }
            },
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.mock_token_response["access_token"]}'
            }
        )
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.get')
    def test_get_role_id(self, mock_get, mock_get_token):
        """
        Test getting a role ID by name.
        """
        # Set up mocks
        mock_get_token.return_value = self.mock_token_response['access_token']
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_roles_response
        mock_get.return_value = mock_response
        
        # Call method
        role_id = self.client.get_role_id(self.test_role_name)
        
        # Check result
        self.assertEqual(role_id, self.test_role_id)
        
        # Check that the request was made with the correct parameters
        mock_get.assert_called_once_with(
            f'{self.client.audience}roles',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.mock_token_response["access_token"]}'
            }
        )
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.post')
    def test_assign_role(self, mock_post, mock_get_token):
        """
        Test assigning a role to a user.
        """
        # Set up mocks
        mock_get_token.return_value = self.mock_token_response['access_token']
        mock_response = MagicMock()
        mock_post.return_value = mock_response
        
        # Call method
        result = self.client.assign_role(self.test_user_id, self.test_role_id)
        
        # Check result
        self.assertTrue(result)
        
        # Check that the request was made with the correct parameters
        mock_post.assert_called_once_with(
            f'{self.client.audience}users/{self.test_user_id}/roles',
            json={'roles': [self.test_role_id]},
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.mock_token_response["access_token"]}'
            }
        )
    
    @patch('middleware.auth0_management.Auth0ManagementClient.create_user')
    @patch('middleware.auth0_management.Auth0ManagementClient.get_role_id')
    @patch('middleware.auth0_management.Auth0ManagementClient.assign_role')
    def test_create_user_with_role(self, mock_assign_role, mock_get_role_id, mock_create_user):
        """
        Test creating a user with a role.
        """
        # Set up mocks
        mock_create_user.return_value = self.mock_user_response
        mock_get_role_id.return_value = self.test_role_id
        mock_assign_role.return_value = True
        
        # Call method
        user = self.client.create_user_with_role(
            self.test_email,
            self.test_password,
            self.test_name,
            self.test_company_id,
            self.test_role_name
        )
        
        # Check result
        self.assertEqual(user, self.mock_user_response)
        
        # Check that the methods were called with the correct parameters
        mock_create_user.assert_called_once_with(
            self.test_email,
            self.test_password,
            self.test_name,
            self.test_company_id
        )
        mock_get_role_id.assert_called_once_with(self.test_role_name)
        mock_assign_role.assert_called_once_with(self.test_user_id, self.test_role_id)
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('middleware.auth0_management.Auth0ManagementClient.get_role_id')
    @patch('middleware.auth0_management.Auth0ManagementClient._get_connection_id')
    @patch('requests.post')
    def test_invite_user_to_org(self, mock_post, mock_get_connection_id, mock_get_role_id, mock_get_token):
        """
        Test inviting a user to an organization.
        """
        # Set up mocks
        mock_get_token.return_value = self.mock_token_response['access_token']
        mock_get_role_id.return_value = self.test_role_id
        mock_get_connection_id.return_value = self.test_connection_id
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_invitation_response
        mock_post.return_value = mock_response
        
        # Call method
        invitation = self.client.invite_user_to_org(
            self.test_email,
            self.test_name,
            self.test_company_id,
            'admin@example.com',
            self.test_role_name
        )
        
        # Check result
        self.assertEqual(invitation, self.mock_invitation_response)
        
        # Check that the methods were called with the correct parameters
        mock_get_token.assert_called_once()
        mock_get_role_id.assert_called_once_with(self.test_role_name)
        mock_get_connection_id.assert_called_once_with('Username-Password-Authentication')
        
        # Check that the request was made with the correct parameters
        mock_post.assert_called_once_with(
            f'{self.client.audience}organizations/{self.test_company_id}/invitations',
            json={
                'invitee': {
                    'email': self.test_email
                },
                'inviter': {
                    'name': 'admin@example.com'
                },
                'client_id': getattr(self.client, 'client_id', None),
                'connection_id': self.test_connection_id,
                'roles': [self.test_role_id],
                'send_invitation_email': True
            },
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.mock_token_response["access_token"]}'
            }
        )
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.get')
    def test_get_connection_id(self, mock_get, mock_get_token):
        """
        Test getting a connection ID by name.
        """
        # Set up mocks
        mock_get_token.return_value = self.mock_token_response['access_token']
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_connections_response
        mock_get.return_value = mock_response
        
        # Call method
        connection_id = self.client._get_connection_id('Username-Password-Authentication')
        
        # Check result
        self.assertEqual(connection_id, self.test_connection_id)
        
        # Check that the request was made with the correct parameters
        mock_get.assert_called_once_with(
            f'{self.client.audience}connections',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.mock_token_response["access_token"]}'
            }
        )