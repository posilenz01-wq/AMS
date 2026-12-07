"""
Tests for the Auth0UserTokenView.
"""

from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.users.models import Role, Permission, RolePermission, UserRoleAssignment

User = get_user_model()

class Auth0UserTokenViewTestCase(APITestCase):
    """
    Test case for the Auth0UserTokenView.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a test user
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpassword',
            first_name='Test',
            last_name='User',
            is_active=True,
            auth0_user_id='auth0|123456789'
        )
        
        # Create a test company
        from apps.company.models import Company
        self.company = Company.objects.create(
            name='Test Company',
            display_name='Test Company Display'
        )
        
        # Set the user's company
        self.user.company = self.company
        self.user.save()
        
        # Create a test role
        self.role = Role.objects.create(
            name='Test Role',
            description='Test Role Description',
            company=self.company,
            is_system_role=False,
            role_type='custom'
        )
        
        # Create test permissions
        self.view_asset_permission = Permission.objects.create(
            name='View Asset',
            description='View Asset Permission',
            action='view',
            entity_type='asset'
        )
        
        self.edit_asset_permission = Permission.objects.create(
            name='Edit Asset',
            description='Edit Asset Permission',
            action='edit',
            entity_type='asset'
        )
        
        # Assign permissions to role
        RolePermission.objects.create(
            role=self.role,
            permission=self.view_asset_permission,
            company=self.company
        )
        
        RolePermission.objects.create(
            role=self.role,
            permission=self.edit_asset_permission,
            company=self.company
        )
        
        # Assign role to user
        UserRoleAssignment.objects.create(
            user=self.user,
            role=self.role
        )
        
        # URL for the token endpoint
        self.url = reverse('auth0-user-token')
        
        # Mock JWT token payload
        self.mock_jwt_payload = {
            'sub': 'auth0|123456789',
            'email': 'test@example.com',
            'org_id': str(self.company.id)
        }
    
    @patch('middleware.auth0.validate_jwt')
    def test_get_user_token_success(self, mock_validate_jwt):
        """
        Test successful retrieval of user token.
        """
        # Set up mocks
        mock_validate_jwt.return_value = self.mock_jwt_payload
        
        # Add Authorization header with mock token
        self.client.credentials(HTTP_AUTHORIZATION='Bearer mock_token')
        
        # Make the request
        response = self.client.get(self.url)
        
        # Check response status
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check response data
        self.assertIn('user', response.data)
        self.assertIn('roles', response.data)
        self.assertIn('permissions', response.data)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertEqual(response.data['token_type'], 'Bearer')
        
        # Check user data
        self.assertEqual(response.data['user']['id'], str(self.user.id))
        self.assertEqual(response.data['user']['email'], 'test@example.com')
        
        # Check roles
        self.assertIn('Test Role', response.data['roles'])
        
        # Check permissions
        permissions = response.data['permissions']
        self.assertEqual(len(permissions), 2)
        
        # Check that the permissions contain the expected actions and entity types
        permission_keys = set(f"{p['action']}_{p['entity_type']}" for p in permissions)
        self.assertIn('view_asset', permission_keys)
        self.assertIn('edit_asset', permission_keys)
        
        # Validate that JWT validation was called
        mock_validate_jwt.assert_called_once_with('mock_token')
    
    @patch('middleware.auth0.validate_jwt')
    def test_get_user_token_user_not_found(self, mock_validate_jwt):
        """
        Test error handling when user is not found.
        """
        # Set up mocks with a non-existent user
        mock_validate_jwt.return_value = {
            'sub': 'auth0|nonexistent',
            'email': 'nonexistent@example.com'
        }
        
        # Add Authorization header with mock token
        self.client.credentials(HTTP_AUTHORIZATION='Bearer mock_token')
        
        # Make the request
        response = self.client.get(self.url)
        
        # Check response status
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        
        # Check error message
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'User not found in local database')
    
    def test_get_user_token_no_auth_header(self):
        """
        Test error handling when no authorization header is provided.
        """
        # Make the request without authentication
        response = self.client.get(self.url)
        
        # Check response status
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Check error message
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'No authentication token provided')
    
    @patch('middleware.auth0.validate_jwt')
    def test_get_user_token_invalid_token(self, mock_validate_jwt):
        """
        Test error handling when an invalid token is provided.
        """
        # Set up mocks to raise an exception
        mock_validate_jwt.side_effect = Exception('Invalid token')
        
        # Add Authorization header with mock token
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid_token')
        
        # Make the request
        response = self.client.get(self.url)
        
        # Check response status
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Check error message
        self.assertIn('error', response.data)
        self.assertIn('Invalid authentication token', response.data['error'])