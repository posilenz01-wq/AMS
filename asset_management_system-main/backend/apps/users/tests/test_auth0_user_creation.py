"""
Tests for Auth0 user creation functionality.
"""

import uuid
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.users.serializers import Auth0UserCreateSerializer
from middleware.auth0 import validate_jwt

User = get_user_model()


class Auth0UserCreateSerializerTests(TestCase):
    """
    Test cases for the Auth0UserCreateSerializer.
    """
    
    def test_valid_data(self):
        """
        Test serializer with valid data.
        """
        data = {
            'email': 'test@example.com',
            'password': 'Password123!',
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertTrue(serializer.is_valid())
    
    def test_invalid_email(self):
        """
        Test serializer with invalid email.
        """
        data = {
            'email': 'invalid-email',
            'password': 'Password123!',
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)
    
    def test_password_too_short(self):
        """
        Test serializer with password that's too short.
        """
        data = {
            'email': 'test@example.com',
            'password': 'Pass1!',  # Too short
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)
    
    def test_password_no_uppercase(self):
        """
        Test serializer with password that has no uppercase letters.
        """
        data = {
            'email': 'test@example.com',
            'password': 'password123!',  # No uppercase
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)
    
    def test_password_no_lowercase(self):
        """
        Test serializer with password that has no lowercase letters.
        """
        data = {
            'email': 'test@example.com',
            'password': 'PASSWORD123!',  # No lowercase
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)
    
    def test_password_no_number(self):
        """
        Test serializer with password that has no numbers.
        """
        data = {
            'email': 'test@example.com',
            'password': 'Password!',  # No number
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)
    
    def test_password_no_special_char(self):
        """
        Test serializer with password that has no special characters.
        """
        data = {
            'email': 'test@example.com',
            'password': 'Password123',  # No special character
            'first_name': 'Test',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)
    
    def test_missing_fields(self):
        """
        Test serializer with missing required fields.
        """
        data = {
            'email': 'test@example.com',
            'password': 'Password123!',
            # Missing first_name, last_name, company_id
        }
        
        serializer = Auth0UserCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('first_name', serializer.errors)
        self.assertIn('last_name', serializer.errors)
        self.assertIn('company_id', serializer.errors)


class Auth0UserCreateViewTests(APITestCase):
    """
    Test cases for the Auth0UserCreateView.
    """
    
    def setUp(self):
        """
        Set up test environment.
        """
        self.client = APIClient()
        self.url = reverse('auth0-user-create')
        
        # Create a superuser
        self.superuser = User.objects.create_superuser(
            email='admin@example.com',
            password='AdminPass123!',
            first_name='Admin',
            last_name='User'
        )
        
        # Create a regular user
        self.user = User.objects.create_user(
            email='user@example.com',
            password='UserPass123!',
            first_name='Regular',
            last_name='User'
        )
        
        # Valid user data for testing
        self.valid_data = {
            'email': 'newuser@example.com',
            'password': 'NewUserPass123!',
            'first_name': 'New',
            'last_name': 'User',
            'company_id': str(uuid.uuid4())
        }
    
    @patch('middleware.auth0_management.get_auth0_management_client().create_user_with_role')
    def test_create_user_as_superuser(self, mock_create_user):
        """
        Test creating a user as a superuser.
        """
        # Mock Auth0 response
        mock_create_user.return_value = {
            'user_id': 'auth0|123456789',
            'email': self.valid_data['email']
        }
        
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Make request
        response = self.client.post(self.url, self.valid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['email'], self.valid_data['email'])
        self.assertEqual(response.data['user']['name'], f"{self.valid_data['first_name']} {self.valid_data['last_name']}")
        
        # Check that create_user_with_role was called with correct arguments
        mock_create_user.assert_called_once_with(
            email=self.valid_data['email'],
            password=self.valid_data['password'],
            name=f"{self.valid_data['first_name']} {self.valid_data['last_name']}",
            company_id=self.valid_data['company_id'],
            role_name='user'
        )
    
    def test_create_user_as_regular_user(self):
        """
        Test creating a user as a regular user (should be forbidden).
        """
        # Authenticate as regular user
        self.client.force_authenticate(user=self.user)
        
        # Make request
        response = self.client.post(self.url, self.valid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_create_user_unauthenticated(self):
        """
        Test creating a user without authentication (should still be unauthorized).
        """
        # Make request without authentication
        response = self.client.post(self.url, self.valid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    @patch('middleware.auth0_management.auth0_management.create_user_with_role')
    def test_create_user_invalid_data(self, mock_create_user):
        """
        Test creating a user with invalid data.
        """
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Invalid data (missing fields)
        invalid_data = {
            'email': 'newuser@example.com',
            'password': 'NewUserPass123!'
            # Missing first_name, last_name, company_id
        }
        
        # Make request
        response = self.client.post(self.url, invalid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Check that create_user_with_role was not called
        mock_create_user.assert_not_called()
    
    @patch('middleware.auth0_management.get_auth0_management_client().create_user_with_role')
    def test_create_user_auth0_error(self, mock_create_user):
        """
        Test handling of Auth0 API errors.
        """
        # Mock Auth0 error
        mock_create_user.side_effect = Exception("Auth0 API error")
        
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Make request
        response = self.client.post(self.url, self.valid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn('error', response.data)
        
    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client().create_user_with_role')
    def test_create_user_without_company_id(self, mock_create_user, mock_validate_jwt):
        """
        Test creating a user without providing company_id (should extract from token).
        """
        # Mock Auth0 token validation
        mock_validate_jwt.return_value = {
            'org_id': 'org_ZtH3Ow3G56tlFk36'
        }
        
        # Mock Auth0 user creation
        mock_create_user.return_value = {
            'user_id': 'auth0|123456789',
            'email': self.valid_data['email']
        }
        
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Create data without company_id
        data_without_company_id = {
            'email': self.valid_data['email'],
            'password': self.valid_data['password'],
            'first_name': self.valid_data['first_name'],
            'last_name': self.valid_data['last_name']
        }
        
        # Make request
        response = self.client.post(self.url, data_without_company_id, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['email'], self.valid_data['email'])
        self.assertEqual(response.data['user']['company_id'], 'org_ZtH3Ow3G56tlFk36')
        
        # Check that create_user_with_role was called with correct arguments
        mock_create_user.assert_called_once_with(
            email=data_without_company_id['email'],
            password=data_without_company_id['password'],
            name=f"{data_without_company_id['first_name']} {data_without_company_id['last_name']}",
            company_id='org_ZtH3Ow3G56tlFk36',
            role_name='user'
        )
        
    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client().create_user_with_role')
    def test_create_user_without_company_id_and_no_org_id_in_token(self, mock_create_user, mock_validate_jwt):
        """
        Test creating a user without providing company_id and no org_id in token (should fail).
        """
        # Mock Auth0 token validation with no org_id
        mock_validate_jwt.return_value = {
            'sub': 'auth0|123456789',
            'email': 'test@example.com'
            # No org_id
        }
        
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Create data without company_id
        data_without_company_id = {
            'email': self.valid_data['email'],
            'password': self.valid_data['password'],
            'first_name': self.valid_data['first_name'],
            'last_name': self.valid_data['last_name']
        }
        
        # Make request
        response = self.client.post(self.url, data_without_company_id, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('org_id', response.data['error'])
        
        # Check that create_user_with_role was not called
        mock_create_user.assert_not_called()
        
    @patch('middleware.auth0_management.get_auth0_management_client().create_user_with_role')
    def test_create_user_already_exists(self, mock_create_user):
        """
        Test creating a user that already exists in Auth0 (should return 409 Conflict).
        """
        # Mock Auth0 error for user already exists
        conflict_error = Exception("409 Client Error: Conflict for url: https://dev-1e3t2blzv1nutyh0.us.auth0.com/api/v2/users")
        conflict_error.response = MagicMock()
        conflict_error.response.text = '{"statusCode":409,"error":"Conflict","message":"The user already exists.","errorCode":"auth0_idp_error"}'
        mock_create_user.side_effect = conflict_error
        
        # Authenticate as superuser
        self.client.force_authenticate(user=self.superuser)
        
        # Make request
        response = self.client.post(self.url, self.valid_data, format='json')
        
        # Assertions
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('error', response.data)
        self.assertIn('already exists', response.data['error'])