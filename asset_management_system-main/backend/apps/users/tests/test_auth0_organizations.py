"""
Tests for Auth0 organization-related functionality.
"""

import json
from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from middleware.auth0_management import Auth0ManagementClient


class Auth0OrganizationListTests(APITestCase):
    """
    Test cases for the Auth0 organization list endpoint.
    """
    
    def setUp(self):
        """Set up test data and authentication."""
        # Mock authentication for testing
        self.client.credentials(HTTP_AUTHORIZATION='Bearer fake-token')
        
        # Create mock response data
        self.mock_organizations_response = {
            "start": 0,
            "limit": 10,
            "length": 2,
            "total": 2,
            "organizations": [
                {
                    "id": "org_123",
                    "name": "acme",
                    "display_name": "ACME Corp",
                    "branding": {},
                    "metadata": {}
                },
                {
                    "id": "org_456",
                    "name": "example",
                    "display_name": "Example Inc",
                    "branding": {},
                    "metadata": {}
                }
            ]
        }
    
    @patch('apps.users.api.views.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.list_organizations')
    def test_list_organizations_success(self, mock_list_organizations, mock_validate_jwt):
        """Test successful organization listing."""
        # Mock JWT validation
        mock_validate_jwt.return_value = {'sub': 'auth0|123', 'email': 'test@example.com'}
        
        # Mock Auth0 client response
        mock_list_organizations.return_value = self.mock_organizations_response
        
        # Make request to the endpoint
        url = reverse('auth0-organization-list')
        response = self.client.get(url)
        
        # Assert response status and data
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, self.mock_organizations_response)
        
        # Assert that the Auth0 client was called with correct parameters
        mock_list_organizations.assert_called_once_with(page=0, per_page=10)
    
    @patch('apps.users.api.views.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.list_organizations')
    def test_list_organizations_with_pagination(self, mock_list_organizations, mock_validate_jwt):
        """Test organization listing with custom pagination parameters."""
        # Mock JWT validation
        mock_validate_jwt.return_value = {'sub': 'auth0|123', 'email': 'test@example.com'}
        
        # Mock Auth0 client response
        mock_response = self.mock_organizations_response.copy()
        mock_response['start'] = 1
        mock_response['limit'] = 5
        mock_list_organizations.return_value = mock_response
        
        # Make request to the endpoint with pagination parameters
        url = reverse('auth0-organization-list')
        response = self.client.get(f"{url}?page=1&per_page=5")
        
        # Assert response status and data
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, mock_response)
        
        # Assert that the Auth0 client was called with correct parameters
        mock_list_organizations.assert_called_once_with(page=1, per_page=5)
    
    @patch('apps.users.api.views.validate_jwt')
    @patch('middleware.auth0_management.Auth0ManagementClient.list_organizations')
    def test_list_organizations_error(self, mock_list_organizations, mock_validate_jwt):
        """Test error handling when Auth0 API fails."""
        # Mock JWT validation
        mock_validate_jwt.return_value = {'sub': 'auth0|123', 'email': 'test@example.com'}
        
        # Mock Auth0 client to raise an exception
        mock_list_organizations.side_effect = Exception("Auth0 API error")
        
        # Make request to the endpoint
        url = reverse('auth0-organization-list')
        response = self.client.get(url)
        
        # Assert response status and error message
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.data, {"error": "Failed to list organizations from Auth0. Please try again later."})


class Auth0ManagementClientTests(APITestCase):
    """
    Test cases for the Auth0ManagementClient methods related to organizations.
    """
    
    def setUp(self):
        """Set up test data."""
        self.auth0_client = Auth0ManagementClient()
        
        # Create mock response data
        self.mock_organizations_response = {
            "start": 0,
            "limit": 10,
            "length": 2,
            "total": 2,
            "organizations": [
                {
                    "id": "org_123",
                    "name": "acme",
                    "display_name": "ACME Corp",
                    "branding": {},
                    "metadata": {}
                },
                {
                    "id": "org_456",
                    "name": "example",
                    "display_name": "Example Inc",
                    "branding": {},
                    "metadata": {}
                }
            ]
        }
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.get')
    def test_list_organizations(self, mock_requests_get, mock_get_token):
        """Test the list_organizations method."""
        # Mock token retrieval
        mock_get_token.return_value = 'fake-token'
        
        # Mock requests.get response
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_organizations_response
        mock_requests_get.return_value = mock_response
        
        # Call the method
        result = self.auth0_client.list_organizations(page=0, per_page=10)
        
        # Assert the result
        self.assertEqual(result, self.mock_organizations_response)
        
        # Assert that requests.get was called with correct parameters
        mock_requests_get.assert_called_once()
        args, kwargs = mock_requests_get.call_args
        self.assertTrue(args[0].endswith('organizations'))
        self.assertEqual(kwargs['params'], {'page': 0, 'per_page': 10})
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer fake-token')
    
    @patch('middleware.auth0_management.Auth0ManagementClient.get_token')
    @patch('requests.get')
    def test_list_organizations_validation(self, mock_requests_get, mock_get_token):
        """Test pagination parameter validation in list_organizations method."""
        # Mock token retrieval
        mock_get_token.return_value = 'fake-token'
        
        # Mock requests.get response
        mock_response = MagicMock()
        mock_response.json.return_value = self.mock_organizations_response
        mock_requests_get.return_value = mock_response
        
        # Call the method with invalid parameters (negative page, too large per_page)
        result = self.auth0_client.list_organizations(page=-1, per_page=200)
        
        # Assert that the parameters were corrected
        mock_requests_get.assert_called_once()
        args, kwargs = mock_requests_get.call_args
        self.assertEqual(kwargs['params'], {'page': 0, 'per_page': 100})