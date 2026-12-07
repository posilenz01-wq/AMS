"""
Tests for the UserRolesView API.
"""

import uuid
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import User, Role, UserRoleAssignment
from apps.company.models import Company


class UserRolesViewTests(APITestCase):
    """
    Test cases for the UserRolesView API.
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
        
        # Create target user to get roles for
        self.target_user = User.objects.create_user(
            email="target@example.com",
            password="targetpassword",
            first_name="Target",
            last_name="User",
            company=self.company
        )
        
        # Create roles
        self.role1 = Role.objects.create(
            name="Test Role 1",
            description="Test Role 1 Description",
            company=self.company,
            is_system_role=False,
            role_type="custom"
        )
        
        self.role2 = Role.objects.create(
            name="Test Role 2",
            description="Test Role 2 Description",
            company=self.company,
            is_system_role=False,
            role_type="custom"
        )
        
        # Assign roles to target user
        UserRoleAssignment.objects.create(user=self.target_user, role=self.role1)
        UserRoleAssignment.objects.create(user=self.target_user, role=self.role2)
        
        # Authenticate the user
        self.client.force_authenticate(user=self.user)
        
        # URL for getting user roles
        self.url = reverse('user-roles', kwargs={'user_id': self.target_user.id})

    def test_get_user_roles_success(self):
        """
        Test successfully getting roles for a user.
        """
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
        # Check that both roles are returned
        role_names = [role['name'] for role in response.data]
        self.assertIn('Test Role 1', role_names)
        self.assertIn('Test Role 2', role_names)

    def test_get_user_roles_nonexistent_user(self):
        """
        Test getting roles for a nonexistent user.
        """
        url = reverse('user-roles', kwargs={'user_id': uuid.uuid4()})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_user_roles_different_company(self):
        """
        Test getting roles for a user from a different company.
        """
        # Create another company and user
        other_company = Company.objects.create(
            name="Other Company",
            description="Other Company Description"
        )
        
        other_user = User.objects.create_user(
            email="other@example.com",
            password="otherpassword",
            first_name="Other",
            last_name="User",
            company=other_company
        )
        
        url = reverse('user-roles', kwargs={'user_id': other_user.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_user_roles_no_roles(self):
        """
        Test getting roles for a user with no assigned roles.
        """
        # Create user with no roles
        user_no_roles = User.objects.create_user(
            email="noroles@example.com",
            password="password",
            first_name="No",
            last_name="Roles",
            company=self.company
        )
        
        url = reverse('user-roles', kwargs={'user_id': user_no_roles.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)