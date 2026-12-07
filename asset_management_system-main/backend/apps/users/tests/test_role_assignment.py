"""
Tests for the role assignment API.
"""

import uuid
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import User, Role, UserRoleAssignment
from apps.company.models import Company


class UserRoleAssignmentTests(APITestCase):
    """
    Test cases for the user role assignment API.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            description="Test Company Description"
        )
        
        # Create a user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            company=self.company
        )
        
        # Create another user to assign roles to
        self.target_user = User.objects.create_user(
            email="target@example.com",
            password="targetpassword",
            first_name="Target",
            last_name="User",
            company=self.company
        )
        
        # Create a role
        self.role = Role.objects.create(
            name="Test Role",
            description="Test Role Description",
            company=self.company,
            is_system_role=False,
            role_type="custom"
        )
        
        # Authenticate the user
        self.client.force_authenticate(user=self.user)
        
        # URL for assigning a role to a user
        self.url = reverse(
            'user-role-assignment',
            kwargs={
                'company_id': self.company.id,
                'user_id': self.target_user.id
            }
        )

    def test_assign_role_to_user(self):
        """
        Test assigning a role to a user.
        """
        # Data for the request
        data = {
            'role_id': str(self.role.id)
        }
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user'], str(self.target_user.id))
        self.assertEqual(response.data['role'], str(self.role.id))
        
        # Check that the role was assigned to the user
        self.assertTrue(
            UserRoleAssignment.objects.filter(
                user=self.target_user,
                role=self.role
            ).exists()
        )

    def test_assign_nonexistent_role(self):
        """
        Test assigning a nonexistent role to a user.
        """
        # Data for the request with a nonexistent role ID
        data = {
            'role_id': str(uuid.uuid4())
        }
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        
        # Check that no role was assigned to the user
        self.assertFalse(
            UserRoleAssignment.objects.filter(
                user=self.target_user
            ).exists()
        )

    def test_assign_role_from_different_company(self):
        """
        Test assigning a role from a different company to a user.
        """
        # Create another company
        other_company = Company.objects.create(
            name="Other Company",
            description="Other Company Description"
        )
        
        # Create a role in the other company
        other_role = Role.objects.create(
            name="Other Role",
            description="Other Role Description",
            company=other_company,
            is_system_role=False,
            role_type="custom"
        )
        
        # Data for the request
        data = {
            'role_id': str(other_role.id)
        }
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        
        # Check that no role was assigned to the user
        self.assertFalse(
            UserRoleAssignment.objects.filter(
                user=self.target_user
            ).exists()
        )

    def test_assign_role_to_nonexistent_user(self):
        """
        Test assigning a role to a nonexistent user.
        """
        # URL for assigning a role to a nonexistent user
        url = reverse(
            'user-role-assignment',
            kwargs={
                'company_id': self.company.id,
                'user_id': uuid.uuid4()
            }
        )
        
        # Data for the request
        data = {
            'role_id': str(self.role.id)
        }
        
        # Make the request
        response = self.client.post(url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_assign_role_to_user_from_different_company(self):
        """
        Test assigning a role to a user from a different company.
        """
        # Create another company
        other_company = Company.objects.create(
            name="Other Company",
            description="Other Company Description"
        )
        
        # Create a user in the other company
        other_user = User.objects.create_user(
            email="other@example.com",
            password="otherpassword",
            first_name="Other",
            last_name="User",
            company=other_company
        )
        
        # URL for assigning a role to a user from a different company
        url = reverse(
            'user-role-assignment',
            kwargs={
                'company_id': self.company.id,
                'user_id': other_user.id
            }
        )
        
        # Data for the request
        data = {
            'role_id': str(self.role.id)
        }
        
        # Make the request
        response = self.client.post(url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        
        # Check that no role was assigned to the user
        self.assertFalse(
            UserRoleAssignment.objects.filter(
                user=other_user
            ).exists()
        )

    def test_assign_same_role_twice(self):
        """
        Test assigning the same role to a user twice.
        """
        # Assign the role to the user
        UserRoleAssignment.objects.create(
            user=self.target_user,
            role=self.role
        )
        
        # Data for the request
        data = {
            'role_id': str(self.role.id)
        }
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Check that the role was assigned to the user only once
        self.assertEqual(
            UserRoleAssignment.objects.filter(
                user=self.target_user,
                role=self.role
            ).count(),
            1
        )

    def test_missing_role_id(self):
        """
        Test assigning a role to a user without providing a role ID.
        """
        # Data for the request without a role ID
        data = {}
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Check that no role was assigned to the user
        self.assertFalse(
            UserRoleAssignment.objects.filter(
                user=self.target_user
            ).exists()
        )

    def test_invalid_role_id(self):
        """
        Test assigning a role to a user with an invalid role ID.
        """
        # Data for the request with an invalid role ID
        data = {
            'role_id': 'invalid-uuid'
        }
        
        # Make the request
        response = self.client.post(self.url, data, format='json')
        
        # Check the response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Check that no role was assigned to the user
        self.assertFalse(
            UserRoleAssignment.objects.filter(
                user=self.target_user
            ).exists()
        )