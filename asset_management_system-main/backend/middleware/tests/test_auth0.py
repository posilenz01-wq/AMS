import os
import unittest
from unittest.mock import patch, MagicMock

from django.test import RequestFactory
from django.contrib.auth import get_user_model

from middleware.auth0 import get_auth0_user_from_request

User = get_user_model()


class Auth0MiddlewareTests(unittest.TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.default_company_id = "321cedb2-2511-4358-8326-95e47f4b483d"
        
        # Create a mock user
        self.user = MagicMock()
        self.user.company_id = None
        self.user.save = MagicMock()
        
        # Create a mock User.objects
        self.mock_user_objects = MagicMock()
        self.mock_user_objects.get_or_create.return_value = (self.user, True)

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0.User')
    def test_default_company_id_when_not_in_token(self, mock_user_model, mock_validate_jwt):
        """Test that default company_id is used when not present in token"""
        # Set up mocks
        mock_user_model.objects = self.mock_user_objects
        
        # Mock the JWT payload without company_id
        mock_validate_jwt.return_value = {
            'sub': 'auth0|123456789',
            'email': 'test@example.com',
            'given_name': 'Test',
            'family_name': 'User'
        }
        
        # Create a request with an auth header
        request = self.factory.get('/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer fake_token'
        
        # Call the function
        with patch.dict(os.environ, {'COMPANY_UUID': self.default_company_id}):
            user = get_auth0_user_from_request(request)
        
        # Assert that company_id was set to the default value
        self.assertEqual(request.company_id, self.default_company_id)
        
        # Assert that the user was created with the default company_id
        mock_user_objects = mock_user_model.objects
        _, kwargs = mock_user_objects.get_or_create.call_args
        self.assertEqual(kwargs['defaults']['company_id'], self.default_company_id)

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0.User')
    def test_company_id_from_token_is_used(self, mock_user_model, mock_validate_jwt):
        """Test that company_id from token is used when present"""
        # Set up mocks
        mock_user_model.objects = self.mock_user_objects
        
        # Mock the JWT payload with company_id
        token_company_id = "different-company-id"
        mock_validate_jwt.return_value = {
            'sub': 'auth0|123456789',
            'email': 'test@example.com',
            'given_name': 'Test',
            'family_name': 'User',
            'company_id': token_company_id
        }
        
        # Create a request with an auth header
        request = self.factory.get('/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer fake_token'
        
        # Call the function
        with patch.dict(os.environ, {'COMPANY_UUID': self.default_company_id}):
            user = get_auth0_user_from_request(request)
        
        # Assert that company_id was set to the value from the token
        self.assertEqual(request.company_id, token_company_id)
        
        # Assert that the user was created with the company_id from the token
        mock_user_objects = mock_user_model.objects
        _, kwargs = mock_user_objects.get_or_create.call_args
        self.assertEqual(kwargs['defaults']['company_id'], token_company_id)