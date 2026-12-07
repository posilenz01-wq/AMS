import uuid
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import User
from apps.company.models import Company

class Auth0InviteTests(TestCase):
    """
    Test cases for Auth0 user invitation functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        # Create a test company
        self.company = Company.objects.create(
            name="Test Company",
            organization_id="org_test123"
        )
        
        # Create a test user
        self.user = User.objects.create_user(
            email="admin@example.com",
            password="TestPassword123!",
            first_name="Admin",
            last_name="User",
            company=self.company,
            is_active=True
        )
        
        # Set up API client
        self.client = APIClient()
        
        # URL for the invite endpoint
        self.invite_url = reverse('auth0-user-invite')
        
        # Valid invitation data
        self.valid_invite_data = {
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'phone_number': '+919876543210'
        }
        
        # Mock JWT token payload
        self.mock_token_payload = {
            'sub': 'auth0|123456',
            'email': 'admin@example.com',
            'org_id': 'org_test123'
        }
        
        # Mock Auth0 invitation response
        self.mock_invitation_response = {
            'id': 'inv_123456',
            'invitation_url': 'https://auth0.com/invite/123456',
            'invitee': {
                'email': 'newuser@example.com'
            },
            'inviter': {
                'name': 'Admin User'
            },
            'local_user_id': str(uuid.uuid4())
        }

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client')
    def test_invite_user_success(self, mock_get_auth0_client, mock_validate_jwt):
        """Test successful user invitation."""
        # Mock JWT validation
        mock_validate_jwt.return_value = self.mock_token_payload
        
        # Mock Auth0 client
        mock_auth0_client = MagicMock()
        mock_auth0_client.invite_user_to_org.return_value = self.mock_invitation_response
        mock_get_auth0_client.return_value = mock_auth0_client
        
        # Authenticate the client
        self.client.force_authenticate(user=self.user)
        
        # Send invitation request
        response = self.client.post(
            self.invite_url,
            self.valid_invite_data,
            format='json',
            HTTP_AUTHORIZATION=f'Bearer fake_token'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], self.valid_invite_data['email'])
        self.assertEqual(response.data['message'], 'Invitation sent successfully')
        self.assertEqual(response.data['org_id'], 'org_test123')
        
        # Verify Auth0 client was called with correct parameters
        mock_auth0_client.invite_user_to_org.assert_called_once_with(
            email=self.valid_invite_data['email'],
            name=f"{self.valid_invite_data['first_name']} {self.valid_invite_data['last_name']}",
            org_id='org_test123',
            inviter_email=self.user.email,
            role_name='user',
            first_name=self.valid_invite_data['first_name'],
            last_name=self.valid_invite_data['last_name']
        )

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client')
    def test_invite_user_with_company_id(self, mock_get_auth0_client, mock_validate_jwt):
        """Test user invitation with company_id in request."""
        # Mock JWT validation
        mock_validate_jwt.return_value = self.mock_token_payload
        
        # Mock Auth0 client
        mock_auth0_client = MagicMock()
        mock_auth0_client.invite_user_to_org.return_value = self.mock_invitation_response
        mock_get_auth0_client.return_value = mock_auth0_client
        
        # Authenticate the client
        self.client.force_authenticate(user=self.user)
        
        # Create invitation data with company_id
        invite_data_with_company = self.valid_invite_data.copy()
        invite_data_with_company['company_id'] = str(self.company.id)
        
        # Send invitation request
        response = self.client.post(
            self.invite_url,
            invite_data_with_company,
            format='json',
            HTTP_AUTHORIZATION=f'Bearer fake_token'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Verify Auth0 client was called with company_id
        mock_auth0_client.invite_user_to_org.assert_called_once_with(
            email=self.valid_invite_data['email'],
            name=f"{self.valid_invite_data['first_name']} {self.valid_invite_data['last_name']}",
            org_id=str(self.company.id),
            inviter_email=self.user.email,
            role_name='user',
            first_name=self.valid_invite_data['first_name'],
            last_name=self.valid_invite_data['last_name']
        )

    @patch('middleware.auth0.validate_jwt')
    def test_invite_user_unauthenticated(self, mock_validate_jwt):
        """Test invitation attempt without authentication."""
        # Don't authenticate the client
        
        # Send invitation request
        response = self.client.post(
            self.invite_url,
            self.valid_invite_data,
            format='json'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client')
    def test_invite_user_invalid_data(self, mock_get_auth0_client, mock_validate_jwt):
        """Test invitation with invalid data."""
        # Mock JWT validation
        mock_validate_jwt.return_value = self.mock_token_payload
        
        # Authenticate the client
        self.client.force_authenticate(user=self.user)
        
        # Create invalid invitation data (missing required fields)
        invalid_data = {
            'email': 'newuser@example.com'
            # Missing first_name and last_name
        }
        
        # Send invitation request
        response = self.client.post(
            self.invite_url,
            invalid_data,
            format='json',
            HTTP_AUTHORIZATION=f'Bearer fake_token'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Verify Auth0 client was not called
        mock_get_auth0_client.assert_not_called()

    @patch('middleware.auth0.validate_jwt')
    @patch('middleware.auth0_management.get_auth0_management_client')
    def test_invite_user_conflict(self, mock_get_auth0_client, mock_validate_jwt):
        """Test invitation for user that already exists."""
        # Mock JWT validation
        mock_validate_jwt.return_value = self.mock_token_payload
        
        # Mock Auth0 client to raise conflict error
        mock_auth0_client = MagicMock()
        mock_auth0_client.invite_user_to_org.side_effect = Exception("409 Client Error: Conflict")
        mock_get_auth0_client.return_value = mock_auth0_client
        
        # Authenticate the client
        self.client.force_authenticate(user=self.user)
        
        # Send invitation request
        response = self.client.post(
            self.invite_url,
            self.valid_invite_data,
            format='json',
            HTTP_AUTHORIZATION=f'Bearer fake_token'
        )
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('already exists', response.data['error'])